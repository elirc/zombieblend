"""Blender side of the zombie pipeline: SDF sculpt -> closed low-poly part -> UV -> baked atlas -> GLB + JSON.
Used by 10_build.py, 20_verify.py, 30_render.py and 40_keyart.py."""
import bpy, bmesh, os, sys, json, time, struct
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from zsdf import *
import zcore
from zcore import RIG, PARTS, MAX_TRIS, TOTAL_TRIS, JOINTS

ART = os.path.dirname(HERE)
VARIANTS = ["carny", "clown", "patron"]


def out(*p):
    d = os.path.join(ART, *p)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    return d


# ------------------------------------------------------------------ meshing
def polygonise(group, part):
    """Closed quad mesh of the group's zero surface (OpenVDB), snapped onto the exact field."""
    import openvdb
    for k, fill in ((1, False), (1, True), (.96, True), (1.05, True), (.91, True), (1.09, True), (.87, True)):                 # touching surfaces can share an edge on an unlucky grid: fill the pinches, then try another spacing
        V, Q = _polygonise(group, part, group.voxel * k, openvdb, fill); q = np.unique(np.round(V, 4), axis=0, return_inverse=True)[1].ravel()[Q]; e = np.sort(np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)]), 1)
        if (np.unique(e, axis=0, return_counts=True)[1] == 2).all(): break
        print("%s/%s: shared edge at voxel %.4f" % (part.name, group.name, group.voxel * k))
    return V, Q


def _polygonise(group, part, vox, openvdb, fill):
    G, lo = sample_grid(group.sdf, part.lo, part.hi, vox)
    if fill: G, _ = fill_pinches(G, vox)
    assert (np.concatenate([G[0].ravel(), G[-1].ravel(), G[:, 0].ravel(), G[:, -1].ravel(), G[:, :, 0].ravel(), G[:, :, -1].ravel()]) > 0).all(), \
        "%s/%s touches the edge of its sampling box" % (part.name, group.name)
    g = openvdb.FloatGrid(1.0)
    g.copyFromArray(np.clip(G / vox, -3, 3).astype(np.float32))
    pts, quads = g.convertToQuads(isovalue=0.0)
    V = (np.asarray(pts, F) * vox + lo).astype(F); V0 = V.copy()
    for _ in range(2):
        d = group.sdf(V); gr = grad(group.sdf, V)
        V = V - gr * np.clip(d / np.maximum((gr * gr).sum(1), .2), -vox * .6, vox * .6)[:, None]
    return (unstick(V, V0) if fill else V), np.asarray(quads, np.int64)


def drop_specks(V, Q, keep=0.02):
    """Remove tiny floating islands (under 2% of the largest)."""
    n = len(V); lab = np.arange(n)
    while True:
        m = lab[Q].min(1); new = lab.copy()
        for c in range(4):
            np.minimum.at(new, Q[:, c], m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    f = lab[Q[:, 0]]; ids, inv, cnt = np.unique(f, return_inverse=True, return_counts=True)
    vol = 0                                             # sealed pockets between cloth and skin turn inside out: drop them
    for i, j, k in ((0, 1, 2), (0, 2, 3)):
        vol = vol + np.bincount(inv, np.einsum("ij,ij->i", V[Q[:, i]].astype(float), np.cross(V[Q[:, j]], V[Q[:, k]]).astype(float)), len(ids))
    big = cnt.argmax()
    good = ids[(cnt >= max(24, cnt.max() * keep)) & (np.sign(vol) == np.sign(vol[big]))]
    Q = Q[np.isin(f, good)]
    used = np.unique(Q); remap = np.zeros(n, int); remap[used] = np.arange(len(used))
    return V[used], remap[Q]


def drop_slivers(V, T):
    """Remove leftover islands with practically no volume (a decimated crumb can collapse to two back-to-back triangles)."""
    n = len(V); lab = np.arange(n)
    while True:
        m = lab[T].min(1); new = lab.copy()
        for c in range(3): np.minimum.at(new, T[:, c], m)
        new = new[new]
        if (new == lab).all(): break
        lab = new
    f = lab[T[:, 0]]; vol = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])) / 6; s = np.bincount(f, vol, minlength=n); k = np.bincount(f, minlength=n); ok = (np.abs(s) > 2e-5) & (k >= 4)
    if ok[f].all(): return V, T
    T = T[ok[f]]; used = np.unique(T); re_ = np.full(n, -1); re_[used] = np.arange(len(used)); return V[used], re_[T]


def edge_faults(me):
    """Edges that do not have exactly two faces."""
    ln = np.empty(len(me.loops), np.int32); me.loops.foreach_get("edge_index", ln)
    return int((np.bincount(ln, minlength=len(me.edges)) != 2).sum())


def weld_faults(me):
    """Edges that would stop having two faces once vertices within 0.0001 are welded (an exporter or importer may do that)."""
    v = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get("co", v); t = np.array([p.vertices[:] for p in me.polygons])
    _, w = np.unique(np.round(v.reshape(-1, 3), 4), axis=0, return_inverse=True); t = w.ravel()[t]; e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); _, c = np.unique(e, axis=0, return_counts=True); return int((c != 2).sum())


def signed_volume(V, T):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    return float(np.einsum("ij,ij->", a, np.cross(b, c)) / 6)


def decimated(name, V, Q, tris, focus=None):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], Q.tolist()); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    T0 = len(Q) * 2
    want = tris
    best = None
    for attempt in range(14):
        ob.modifiers.clear()
        if focus is not None:
            if not ob.vertex_groups:
                vg = ob.vertex_groups.new(name="keep")
                w = 1 - .8 * np.clip(focus(V), 0, 1)          # 0 would forbid collapsing
                for lv in range(11):
                    ids = np.nonzero(np.round(w * 10) == lv)[0]
                    if len(ids): vg.add(ids.tolist(), lv / 10, "REPLACE")
        md = ob.modifiers.new("dec", "DECIMATE"); md.ratio = want / T0; md.use_collapse_triangulate = True
        if focus is not None:
            md.vertex_group = "keep"; md.vertex_group_factor = 1.0
        dg = bpy.context.evaluated_depsgraph_get()
        m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
        bm = bmesh.new(); bm.from_mesh(m2)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bm.to_mesh(m2); bm.free(); m2.update()
        bad = edge_faults(m2) + weld_faults(m2) + sum(p.area < 1e-6 for p in m2.polygons); n = len(m2.polygons)
        if bad == 0 and n <= tris:
            best = m2; break
        want = int(want * (0.985 if bad else max(.6, tris / n * .995)))
    assert best is not None, "%s: could not get a watertight mesh in budget (faults %d, tris %d)" % (name, bad, n)
    if attempt > 2: print(name, 'needed', attempt + 1, 'attempts')
    v = np.empty(len(best.vertices) * 3, F); best.vertices.foreach_get("co", v)
    t = np.array([p.vertices[:] for p in best.polygons], np.int64)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.meshes.remove(best)
    return v.reshape(-1, 3), t


def build_part(part):
    """-> dict with verts, tris, per-loop normals, per-face group index."""
    VV, TT, NN, GG, n = [], [], [], [], 0
    for gi, g in enumerate(part.groups):
        if g.mesh is not None:
            V, T = g.mesh[0], np.asarray(g.mesh[1], np.int64)
        else:
            V, Q = g._poly
            V, Q = drop_specks(V, Q)
            tq = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
            if signed_volume(V, tq) < 0:
                Q = Q[:, ::-1]
            V, T = drop_slivers(*decimated(part.name + "_" + g.name, V, Q, g.tris, g.focus))
        if signed_volume(V, T) < 0:
            T = T[:, ::-1]
        fn = unit(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).astype(F))
        if g.mesh is not None and not g.smooth:
            ln = np.repeat(fn[:, None], 3, 1)
        else:
            # vertex normals: area-weighted average of faces within the crease angle, leaning on the sculpt
            sn = unit(grad(g.sdf, V, .02))
            ln = np.repeat(fn[:, None], 3, 1)
            cosc = np.cos(np.radians(g.crease))
            ar = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
            inc = [[] for _ in V]
            for fi, tr in enumerate(T):
                for q in tr: inc[q].append(fi)
            for fi, tr in enumerate(T):
                for c, q in enumerate(tr):
                    fs = np.array(inc[q]); ok = fs[fn[fs] @ fn[fi] > cosc]
                    a = (fn[ok] * ar[ok, None]).sum(0); a = a / max(np.linalg.norm(a), 1e-8)
                    if sn[q] @ fn[fi] > cosc: a = a + sn[q]
                    ln[fi, c] = a / max(np.linalg.norm(a), 1e-8)
        VV.append(V); TT.append(T + n); NN.append(ln); GG.append(np.full(len(T), gi)); n += len(V)
    return dict(part=part, V=np.concatenate(VV), T=np.concatenate(TT), N=np.concatenate(NN).astype(F), G=np.concatenate(GG))


def make_object(name, d):
    me = bpy.data.meshes.new(name)
    me.from_pydata(d["V"].tolist(), [], d["T"].tolist()); me.update()
    me.uv_layers.new(name="UVMap")
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ UV
def charts(V, T, G, limit=62.0):
    """Split a triangle mesh into few, compact, flat-projectable charts (region growing).  -> chart id per face."""
    import heapq
    n = len(T)
    cr = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).astype(float); ar = np.linalg.norm(cr, axis=1) / 2; fn = cr / np.maximum(ar * 2, 1e-12)[:, None]
    ed = {}
    for f, t in enumerate(T.tolist()):
        for k in range(3):
            a, b = t[k], t[(k + 1) % 3]; ed.setdefault((min(a, b), max(a, b)), []).append(f)
    adj = [[] for _ in range(n)]
    for (a, b), fs in ed.items():
        L = float(np.linalg.norm(V[a] - V[b]))
        for x in fs:
            for y in fs:
                if x != y: adj[x].append((y, L))
    ch = np.full(n, -1); axes = []

    def grow(cand, lim):
        cosl = np.cos(np.radians(lim))
        left = set(cand)
        while left:
            seed = max(left, key=lambda f: ar[f]); c = len(axes); N = fn[seed] * ar[seed]; axes.append(None)
            heap = [(0.0, seed)]
            members = []
            while heap:
                _, f = heapq.heappop(heap)
                if f not in left: continue
                ax = N / np.linalg.norm(N)
                if fn[f] @ ax < cosl: continue
                left.discard(f); ch[f] = c; members.append(f); N = N + fn[f] * ar[f]
                for g, L in adj[f]:
                    if g in left: heapq.heappush(heap, (1 - fn[g] @ ax - .15 * L, g))
            ax = N / np.linalg.norm(N); axes[c] = ax
            for f in members:                                # the average moved: drop faces it left behind
                if fn[f] @ ax < .12 and len(members) > 1: ch[f] = -1; left.add(f)
            if len(left) and all(ch[f] == -1 for f in members): ch[members[0]] = c; left.discard(members[0])
    grow(range(n), limit)
    for _ in range(4):                                       # fold crumbs into a neighbour that can see them
        cnt = np.bincount(ch, minlength=len(axes)); size = np.bincount(ch, ar, minlength=len(axes))
        for c in np.argsort(size):
            if cnt[c] == 0 or (cnt[c] > 5 and size[c] > .03): continue
            fs = np.nonzero(ch == c)[0]; share = {}
            for f in fs:
                for g, L in adj[f]:
                    if ch[g] != c: share[ch[g]] = share.get(ch[g], 0) + L
            for o in sorted(share, key=share.get, reverse=True):
                if (fn[fs] @ axes[o]).min() > .16: ch[fs] = o; break
    return ch, axes


def project(V, T, ch, axes):
    """Planar UVs per face corner in true studs; each chart rotated to a tight box."""
    uv = np.zeros((len(T), 3, 2), F); boxes = {}
    for c in np.unique(ch):
        fs = np.nonzero(ch == c)[0]; cr = np.cross(V[T[fs, 1]] - V[T[fs, 0]], V[T[fs, 2]] - V[T[fs, 0]]).sum(0); ax = cr / np.linalg.norm(cr)
        h = np.array([0, 0, 1.0]) if abs(ax[2]) < .9 else np.array([0, 1.0, 0])
        u = np.cross(h, ax); u /= np.linalg.norm(u); w = np.cross(ax, u)
        p = np.stack([V[T[fs]] @ u, V[T[fs]] @ w], -1)
        best = None
        for d in range(0, 90, 6):
            a = np.radians(d); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); q = p @ R; e = np.ptp(q.reshape(-1, 2), axis=0)
            if best is None or e.prod() < best[0]: best = (e.prod(), q)
        q = best[1]; q = q - q.reshape(-1, 2).min(0); uv[fs] = q; boxes[c] = q.reshape(-1, 2).max(0)
    return uv, boxes


def overlap_faces(uv, fs, res=48):
    """Faces that land on top of another face of the same chart."""
    q = uv[fs]; s = res / max(q.reshape(-1, 2).max(), 1e-6)
    own = np.full((res + 2, res + 2), -1); bad = set()
    for i, t in enumerate(q * s):
        x0, y0 = np.floor(t.min(0)).astype(int); x1, y1 = np.ceil(t.max(0)).astype(int)
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); a, b, c = t
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-6: continue
        w0 = ((b[1] - c[1]) * (X + .5 - c[0]) + (c[0] - b[0]) * (Y + .5 - c[1])) / den; w1 = ((c[1] - a[1]) * (X + .5 - c[0]) + (a[0] - c[0]) * (Y + .5 - c[1])) / den
        m = (w0 > .02) & (w1 > .02) & (1 - w0 - w1 > .02) & (X <= res) & (Y <= res)
        o = own[Y[m], X[m]]
        if (o >= 0).sum() >= 2: bad.add(i)
        else: own[Y[m], X[m]] = i
    return fs[list(bad)]


def shelf(sizes, W):
    """Skyline packing of boxes (tallest first) into width W.  -> positions, height"""
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i][1]); sky = [(0.0, 0.0, W)]; pos = [None] * len(sizes); H = 0
    for i in order:
        w, h = sizes[i]; best = None
        for k in range(len(sky)):
            x = sky[k][0]
            if x + w > W + 1e-9: break
            y = 0; j = k
            while j < len(sky) and sky[j][0] < x + w - 1e-9: y = max(y, sky[j][1]); j += 1
            if best is None or (y + h, x) < best[0]: best = ((y + h, x), x, y)
        if best is None: return None, 1e9
        _, x, y = best; pos[i] = (x, y); H = max(H, y + h); new = []
        for a, b, l in sky:
            if a + l <= x + 1e-9 or a >= x + w - 1e-9: new.append((a, b, l)); continue
            if a < x: new.append((a, b, x - a))
            if a + l > x + w: new.append((x + w, b, a + l - x - w))
        new.append((x, y + h, w)); sky = sorted(new)
    return pos, H


def unwrap(obs, data, weights, size, pad=2.0, limit=62.0):
    """One shared atlas for all parts; writes the UV layer."""
    items = []; store = {}
    for o in obs:
        d = data[o.name]; V, T = d["V"].astype(float), d["T"]
        ch, axes = charts(V, T, d["G"], limit)
        uv, boxes = project(V, T, ch, axes)
        for _ in range(3):
            nx = ch.max() + 1; moved = False
            for c in np.unique(ch):
                fs = np.nonzero(ch == c)[0]
                if len(fs) < 4: continue
                bad = overlap_faces(uv, fs)
                if len(bad): ch[bad] = nx; nx += 1; moved = True
            if not moved: break
            # a peeled set may be several islands; that is fine, they share one box
            uv, boxes = project(V, T, ch, axes)
        k = weights[o.name]
        ctr = V[T].mean(1).astype(F); part = d["part"]; ar = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
        buried = np.zeros(len(T)); capped = np.zeros(len(T))
        for gi, g in enumerate(part.groups):
            m = d["G"] == gi
            for gj, g2 in enumerate(part.groups):
                if gj != gi and not g2.name.startswith(("eye", "teeth")): buried[m] = np.maximum(buried[m], g2.sdf(ctr[m]) < -.012)
        for n2, d2 in data.items():
            if n2 != o.name:
                q = ((ctr > d2["part"].lo) & (ctr < d2["part"].hi)).all(1)
                if q.any(): capped[np.nonzero(q)[0]] = np.maximum(capped[q], d2["part"].sdf(ctr[q]) < -.03)
        for c in list(boxes):                                # surfaces nobody sees get few texels
            m = ch == c; w = ar[m] / ar[m].sum(); f = k * (.35 if (w * buried[m]).sum() > .7 else .55 if (w * np.maximum(buried, capped)[m]).sum() > .7 else 1)
            uv[m] *= f; boxes[c] = boxes[c] * f
        store[o.name] = (uv, ch)
        items += [(o.name, c, tuple(boxes[c])) for c in boxes]
    lo, hi = 4.0, 60.0
    def attempt(scale):
        sz = []
        for _, _, b in items:
            w, h = b[0] * scale + 2 * pad, b[1] * scale + 2 * pad; sz.append((h, w) if h < w else (w, h))
        return shelf(sz, size), sz
    area = sum(b[0] * b[1] for _, _, b in items); lo, hi = .2 * size / area ** .5, 1.05 * size / area ** .5
    for _ in range(12):
        mid = (lo + hi) / 2
        if attempt(mid)[0][1] <= size: lo = mid
        else: hi = mid
    (pos, H), sz = attempt(lo)
    for (n, c, b), (x, y) in zip(items, pos):
        uv, ch = store[n]; m = ch == c; q = uv[m] * lo
        if b[1] < b[0]: q = np.stack([b[1] * lo - q[..., 1], q[..., 0]], -1)
        uv[m] = (q + pad + np.array([x, y])) / size
    for o in obs: o.data.uv_layers[0].data.foreach_set("uv", store[o.name][0].astype(F).ravel())
    print("atlas: %d charts, %.0f px per stud (head %.0f)" % (len(items), lo, lo * max(w for n, w in weights.items() if n.startswith("Head"))))


# ------------------------------------------------------------------ bake
def raster(uv, size, grow=.6):
    """Texels touched by each UV triangle -> (texel index, tri index, barycentrics)."""
    I, Tn, B = [], [], []
    p = uv * size - .5
    for k in range(len(p)):
        a, b, c = p[k]
        x0, y0 = np.floor(p[k].min(0) - grow).astype(int); x1, y1 = np.ceil(p[k].max(0) + grow).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); X, Y = X.ravel(), Y.ravel()
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9: continue
        w0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
        w1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        w2 = 1 - w0 - w1
        # distance outside, in texels
        L = [np.hypot(*(c - b)), np.hypot(*(a - c)), np.hypot(*(b - a))]
        area = abs(den)
        o = np.maximum.reduce([-w0 * area / max(L[0], 1e-6), -w1 * area / max(L[1], 1e-6), -w2 * area / max(L[2], 1e-6)])
        m = o <= grow
        if not m.any(): continue
        W = np.stack([w0[m], w1[m], w2[m]], 1)
        I.append(Y[m] * size + X[m]); Tn.append(np.full(m.sum(), k)); B.append(np.column_stack([W, o[m]]))
    return np.concatenate(I), np.concatenate(Tn), np.concatenate(B).astype(F)


def bake(obs, data, size, light=.55):
    img = np.zeros((size * size, 3), F); cover = np.full(size * size, 9.0, F)

    def one(o):
        d = data[o.name]; part = d["part"]; me = o.data
        uv = np.empty(len(me.loops) * 2, F); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 3, 2)
        idx, tri_, bw = raster(uv, size)
        o_, order = bw[:, 3], np.lexsort((bw[:, 3], idx))
        idx, tri_, bw = idx[order], tri_[order], bw[order]
        keep = np.r_[True, idx[1:] != idx[:-1]]
        idx, tri_, bw = idx[keep], tri_[keep], bw[keep]
        w = np.clip(bw[:, :3], -.5, 1.5)
        P = np.einsum("ij,ijk->ik", w, d["V"][d["T"][tri_]]).astype(F)
        Nl = unit(np.einsum("ij,ijk->ik", w, d["N"][tri_]).astype(F))
        k_ = getattr(part, "scale", 1.0); fv = .02 * k_
        G, lo = sample_grid(part.sdf, part.lo, part.hi, fv)
        fld = lambda Q: tri(G, lo, fv, Q)
        col = np.zeros((len(P), 3), F)
        for gi, g in enumerate(part.groups):
            m = d["G"][tri_] == gi
            if not m.any(): continue
            p, nl = P[m], Nl[m]
            for _ in range(4):                          # slide along the normal on to the sculpted surface
                dd = g.sdf(p); p = p - nl * np.clip(dd, -.03 * k_, .03 * k_)[:, None]
            dd = g.sdf(p); p = np.where((np.abs(dd) < .015 * k_)[:, None], p, P[m])
            nh = unit(grad(g.sdf, p, .010 * k_))
            c = part.shade(p, nh, g.layers, fld)
            c = c * np.clip(1 + light * ((nh - nl) @ v(0, .45, .9)), .55, 1.45)[:, None]    # folds the mesh lost
            col[m] = c
        return idx, bw[:, 3], np.clip(col, 0, 1)
    with ThreadPoolExecutor(3) as ex:
        for idx, ov, col in ex.map(one, obs):
            m = ov < cover[idx]
            img[idx[m]] = col[m]; cover[idx[m]] = ov[m]
    done = (cover < 9).reshape(size, size); im = img.reshape(size, size, 3)
    fill = float((cover <= 0).mean())
    for _ in range(6):                                  # bleed past the seams
        acc = np.zeros_like(im); cnt = np.zeros((size, size, 1), F)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            acc += np.roll(im * done[..., None], (dy, dx), (0, 1)); cnt += np.roll(done, (dy, dx), (0, 1))[..., None]
        new = ~done & (cnt[..., 0] > 0)
        im[new] = (acc / np.maximum(cnt, 1))[new]; done |= new
    im[~done] = im[done].mean(0)
    return im, fill


def make_image(name, im, path):
    size = im.shape[0]
    i = bpy.data.images.new(name, size, size, alpha=False); i.colorspace_settings.name = "sRGB"
    px = np.ones((size, size, 4), F); px[..., :3] = im
    i.pixels.foreach_set(px.ravel()); i.update()
    i.filepath_raw = path; i.file_format = "PNG"; i.save(); i.pack()
    return i


def make_material(name, image):
    m = bpy.data.materials.new(name); nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .88; b.inputs["Metallic"].default_value = 0
    b.inputs["Specular IOR Level"].default_value = .25
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = image
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    m.use_backface_culling = True
    return m


# ------------------------------------------------------------------ contract checks
def check_boxes(name, lo, hi):
    """-> list of problems for one part against ARCHITECTURE.md 10.1"""
    c, s = (np.array(a) for a in RIG[name]); bad = []
    size, ctr = hi - lo, (hi + lo) / 2
    for a in range(3):
        if not .75 * s[a] - 1e-4 <= size[a] <= 1.25 * s[a] + 1e-4:
            bad.append("%s size %s %.3f outside %.3f..%.3f" % (name, "xyz"[a], size[a], .75 * s[a], 1.25 * s[a]))
        if abs(ctr[a] - c[a]) > .15 + 1e-4:
            bad.append("%s centre %s %.3f is %.3f from %.3f" % (name, "xyz"[a], ctr[a], ctr[a] - c[a], c[a]))
    return bad


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.unit_settings.system = "NONE"; s.unit_settings.scale_length = 1.0
    return s
