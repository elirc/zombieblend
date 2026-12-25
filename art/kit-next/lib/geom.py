"""Mesh processing shared by the build and the preview: cleaning, normals, texture layout, baking (plain numpy)."""
from concurrent.futures import ThreadPoolExecutor
from sdf import *

fine = strict = True        # wave-1 scripts carry their own patches for the old unwrap and look at these two names: they stand aside now
LIMIT = 60.0                # how far (degrees) a texture patch may bend away from its own flat plane while it grows
EDGE_ON = .24               # faces seen flatter than this (cosine) get a patch of their own: they would be a few smeared texels


def fill_pinches(G, vox, rounds=40):
    """Closes grid cells whose inside corners only touch across a diagonal (they would make edges with four faces)."""
    e = -.10 * vox; G = np.where(np.abs(G) < .10 * vox, np.where(G < 0, e, -e), G).astype(F); lo, hi = slice(None, -1), slice(1, None)
    for _ in range(rounds):
        n = 0
        for ax in ((0, 1), (0, 2), (1, 2)):
            ix = lambda p, q: tuple(p if i == ax[0] else q if i == ax[1] else slice(None) for i in range(3)); a, b, c, d = (G[ix(p, q)] < 0 for p, q in ((lo, lo), (hi, lo), (lo, hi), (hi, hi)))
            for m, f in ((a & d & ~b & ~c, (hi, lo)), (b & c & ~a & ~d, (lo, lo))):
                k = int(m.sum()); n += k
                if k: H = G[ix(*f)]; H[m] = e
        C = {(i, j, k): G[(hi if i else lo, hi if j else lo, hi if k else lo)] < 0 for i in (0, 1) for j in (0, 1) for k in (0, 1)}; cnt = sum(x.astype(np.int8) for x in C.values())
        for q in ((0, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0)):
            o = tuple(1 - x for x in q)
            for m, t in (((cnt == 2) & C[q] & C[o], (1 - q[0], q[1], q[2])), ((cnt == 6) & ~C[q] & ~C[o], q)):
                k = int(m.sum()); n += k
                if k: H = G[tuple(hi if x else lo for x in t)]; H[m] = e
        if not n: break
    return G


def unstick(V, V0, rounds=12):
    """Snapping can push neighbours in a sharp crease on to one point: move those part of the way back."""
    V = V.copy()
    for _ in range(rounds):
        m = np.zeros(len(V), bool)
        for off in (0, .5): _, w, c = np.unique(np.floor(V / 1e-3 + off).astype(np.int64), axis=0, return_inverse=True, return_counts=True); m |= c[w.ravel()] > 1
        if not m.any(): break
        V[m] += (V0[m] - V[m]) * .25
    return V


def labels(T, n):
    lab = np.arange(n)
    while True:
        m = lab[T].min(1); new = lab.copy()
        for c in range(T.shape[1]): np.minimum.at(new, T[:, c], m)
        new = new[new]
        if (new == lab).all(): return lab
        lab = new


def keep_faces(V, T, ok):
    T = T[ok]; used = np.unique(T); r = np.full(len(V), -1); r[used] = np.arange(len(used)); return V[used], r[T]


def drop_specks(V, Q, keep=.02):
    """Remove floating crumbs (under 2% of the largest piece) and sealed inner pockets."""
    f = labels(Q, len(V))[Q[:, 0]]; ids, inv, cnt = np.unique(f, return_inverse=True, return_counts=True); vol = 0
    for i, j, k in ((0, 1, 2), (0, 2, 3)): vol = vol + np.bincount(inv, np.einsum("ij,ij->i", V[Q[:, i]].astype(float), np.cross(V[Q[:, j]], V[Q[:, k]]).astype(float)), len(ids))
    b = cnt.argmax(); good = ids[(cnt >= max(24, cnt.max() * keep)) & (np.sign(vol) == np.sign(vol[b]))]; return keep_faces(V, Q, np.isin(f, good))


def drop_slivers(V, T):
    """Remove pieces with practically no volume."""
    n = len(V); f = labels(T, n)[T[:, 0]]; vol = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])) / 6; ok = (np.abs(np.bincount(f, vol, minlength=n)) > 2e-5) & (np.bincount(f, minlength=n) >= 4); return (V, T) if ok[f].all() else keep_faces(V, T, ok[f])


def volume(V, T): return float(np.einsum("ij,ij->", V[T[:, 0]].astype(float), np.cross(V[T[:, 1]], V[T[:, 2]]).astype(float)) / 6)


def corner_normals(V, T, crease=55, lean=None):
    """Normal for every triangle corner: area-weighted over the faces within `crease` degrees.  lean: sculpted normals per vertex to follow."""
    cr = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).astype(F); ar = np.linalg.norm(cr, axis=1); fn = cr / np.maximum(ar, 1e-12)[:, None]
    if crease <= 1: return np.repeat(fn[:, None], 3, 1)
    cosc = np.cos(np.radians(crease)); c = np.arange(T.size); vt = T.ravel(); o = np.argsort(vt, kind="stable"); s = vt[o]; st = np.searchsorted(s, s, "left"); en = np.searchsorted(s, s, "right"); m = en - st; a = np.repeat(np.arange(len(o)), m); off = np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m); b = np.repeat(st, m) + off
    ca, cb = o[a], o[b]; fa, fb = ca // 3, cb // 3; ok = (fn[fa] * fn[fb]).sum(1) > cosc; acc = np.zeros((T.size, 3), F)
    for i in range(3): acc[:, i] = np.bincount(ca[ok], (fn[fb[ok], i] * ar[fb[ok]]), minlength=T.size)
    acc = unit(acc)
    if lean is not None: L = lean[vt]; g = (L * fn[c // 3]).sum(1) > cosc; acc[g] = unit(acc[g] + L[g])
    return acc.reshape(-1, 3, 3)


# ---------------------------------------------------------------- texture layout
def charts(V, T, limit=LIMIT):
    """Split a triangle mesh into few, compact patches that can be laid flat.  -> patch of each face, axes"""
    import heapq
    n = len(T); cr = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).astype(float); ar = np.linalg.norm(cr, axis=1) / 2; fn = cr / np.maximum(ar * 2, 1e-12)[:, None]
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); fid = np.tile(np.arange(n), 3); o = np.lexsort((E[:, 1], E[:, 0])); E, fid = E[o], fid[o]; same = (E[1:] == E[:-1]).all(1); i = np.nonzero(same)[0]; ln = np.linalg.norm(V[E[i, 0]] - V[E[i, 1]], axis=1)
    adj = [[] for _ in range(n)]
    for x, y, L in zip(fid[i].tolist(), fid[i + 1].tolist(), ln.tolist()): adj[x].append((y, L)); adj[y].append((x, L))
    ch = np.full(n, -1); axes = []; cosl = float(np.cos(np.radians(limit))); fl = fn.tolist(); al = ar.tolist(); left = set(range(n)); order = np.argsort(-ar).tolist(); oi = 0
    while left:
        while order[oi] not in left: oi = (oi + 1) % n
        seed = order[oi]; c = len(axes); axes.append(None); a = al[seed]; N = [q * a for q in fl[seed]]; heap = [(0.0, seed)]; mem = []
        while heap:
            _, f = heapq.heappop(heap)
            if f not in left: continue
            l = (N[0] ** 2 + N[1] ** 2 + N[2] ** 2) ** .5 or 1e-12; g = fl[f]
            if (g[0] * N[0] + g[1] * N[1] + g[2] * N[2]) / l < cosl: continue
            left.discard(f); ch[f] = c; mem.append(f); a = al[f]; N = [N[k] + g[k] * a for k in range(3)]; l = (N[0] ** 2 + N[1] ** 2 + N[2] ** 2) ** .5 or 1e-12
            for q, L in adj[f]:
                if q in left: h = fl[q]; heapq.heappush(heap, (1 - (h[0] * N[0] + h[1] * N[1] + h[2] * N[2]) / l - .15 * L, q))
        ax = np.array(N) / max(np.linalg.norm(N), 1e-12); axes[c] = ax; back = [f for f in mem if fn[f] @ ax < EDGE_ON] if len(mem) > 1 else []
        if len(back) == len(mem): back = back[1:]
        for f in back: ch[f] = -1; left.add(f)
        if back: oi = 0
    for _ in range(4):                                                                   # fold crumbs into a neighbour that can see them
        cnt = np.bincount(ch, minlength=len(axes)); size = np.bincount(ch, ar, minlength=len(axes))
        for c in np.argsort(size):
            if cnt[c] == 0 or (cnt[c] > 5 and size[c] > .03): continue
            fs = np.nonzero(ch == c)[0]; share = {}
            for f in fs:
                for g, L in adj[f]:
                    if ch[g] != c: share[ch[g]] = share.get(ch[g], 0) + L
            for q in sorted(share, key=share.get, reverse=True):
                if (fn[fs] @ axes[q]).min() > EDGE_ON + .04: ch[fs] = q; break
    return ch, axes


def project(V, T, ch):
    """Flat texture coordinates in studs, each patch turned to a tight box."""
    uv = np.zeros((len(T), 3, 2), F); boxes = {}
    for c in np.unique(ch):
        fs = np.nonzero(ch == c)[0]; ax = np.cross(V[T[fs, 1]] - V[T[fs, 0]], V[T[fs, 2]] - V[T[fs, 0]]).sum(0); ax = ax / max(np.linalg.norm(ax), 1e-12); h = np.array([0, 0, 1.0]) if abs(ax[2]) < .9 else np.array([0, 1.0, 0]); u = np.cross(h, ax); u /= np.linalg.norm(u); w = np.cross(ax, u); p = np.stack([V[T[fs]] @ u, V[T[fs]] @ w], -1); best = None
        for d in range(0, 90, 6):
            a = np.radians(d); q = p @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); e = float(np.ptp(q.reshape(-1, 2), axis=0).prod())
            if best is None or e < best[0]: best = (e, q)
        q = best[1] - best[1].reshape(-1, 2).min(0); uv[fs] = q; boxes[c] = q.reshape(-1, 2).max(0)
    return uv, boxes


def overlap_faces(uv, fs, res=48):
    """Faces that land on top of another face of the same patch."""
    q = uv[fs]; s = res / max(q.reshape(-1, 2).max(), 1e-6); own = np.full((res + 2, res + 2), -1); bad = set()
    for i, t in enumerate(q * s):
        x0, y0 = np.floor(t.min(0)).astype(int); x1, y1 = np.ceil(t.max(0)).astype(int); X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); a, b, c = t; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-6: continue
        w0 = ((b[1] - c[1]) * (X + .5 - c[0]) + (c[0] - b[0]) * (Y + .5 - c[1])) / den; w1 = ((c[1] - a[1]) * (X + .5 - c[0]) + (a[0] - c[0]) * (Y + .5 - c[1])) / den; m = (w0 > .02) & (w1 > .02) & (1 - w0 - w1 > .02) & (X <= res) & (Y <= res); o = own[Y[m], X[m]]
        if (o >= 0).sum() >= 2: bad.add(i)
        else: own[Y[m], X[m]] = i
    return fs[sorted(bad)]


def _share(T, A, B, edges):
    """For face pairs A, B of one mesh: do they share a corner, and is there a face that touches both?"""
    a, b = T[A], T[B]; one = np.zeros(len(A), bool); two = one.copy(); n = int(T.max()) + 1
    for i in range(3):
        for j in range(3):
            one |= a[:, i] == b[:, j]; k = np.minimum(a[:, i], b[:, j]) * n + np.maximum(a[:, i], b[:, j]); q = np.minimum(np.searchsorted(edges, k), len(edges) - 1); two |= edges[q] == k
    return one, one | two


def conflicts(uv, V, T, size, texel, gap=1.0, count=False):
    """Pairs of faces that would fight over texels.  uv: (faces, 3, 2) in cells of a sheet of size (width, height), T: corner ids joined over the whole mesh, texel: studs per cell.
    Two faces fight when both cover the same cell, or when a cell within `gap` of one belongs to the other although they are not neighbours on the model.
    Places that are only a few cells apart on the model do not count: they have the same colour anyway.  count=True: -> number of cells fought over instead."""
    idx, t, bw = raster(uv / F(size[0]), size[0], gap, size[1]); r = np.lexsort((bw[:, 3], idx)); idx, t, bw = idx[r], t[r], bw[r]; first = np.r_[True, idx[1:] != idx[:-1]]; at = np.maximum.accumulate(np.where(first, np.arange(len(idx)), 0)); j = np.nonzero(~first)[0]; at = at[j]; none = 0 if count else np.zeros((0, 2), int)
    C = V[T].mean(1); R = np.linalg.norm(V[T] - C[:, None], axis=2).max(1); m = np.linalg.norm(C[t[j]] - C[t[at]], axis=1) + R[t[j]] + R[t[at]] > 3 * texel; j, at = j[m], at[m]
    if not len(j): return none
    pos = lambda i: np.einsum("ij,ijk->ik", np.clip(bw[i, :3], 0, 1), V[T[t[i]]]); d = np.linalg.norm(pos(j) - pos(at), axis=1) / texel; both = (d > 3) & (bw[j, 3] < -.02) & (bw[at, 3] < -.02); m = both | (d > gap / EDGE_ON); A, B, both = t[j[m]], t[at[m]], both[m]
    if not len(A): return none
    k, u = np.unique(np.minimum(A, B) * len(T) + np.maximum(A, B), return_inverse=True); both = np.bincount(u.ravel(), both, len(k)) > 0; P = np.stack([k // len(T), k % len(T)], 1); E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); edges = np.unique(E.min(1) * (int(T.max()) + 1) + E.max(1))
    one, near = _share(T, P[:, 0], P[:, 1], edges); bad = both | ~near; return int(len(np.unique(idx[j[m]][bad[u.ravel()]]))) if count else P[bad]


def texture_faults(ms, size):
    """Exported meshes {name: (V, T, N, uv)} -> {name: texels that two separate surfaces fight over}, texels claimed by two meshes"""
    out, own, twins = {}, np.full(size * size, -1), {}; between = 0
    for i, (n, (V, T, _, uv)) in enumerate(ms.items()):
        q, w = np.unique(np.round(V, 5), axis=0, return_inverse=True); W = w.ravel()[T]; u = uv[T].astype(F); e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) * size ** 2; a3 = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
        key = (len(T), tuple(np.round(u.reshape(-1, 2).min(0), 3)), tuple(np.round(u.reshape(-1, 2).max(0), 3)))
        if key in twins: continue                                                        # the mirrored copy shares its texture on purpose
        twins[key] = n; px = float(np.sqrt(a2.sum() / max(a3.sum(), 1e-9))); c = conflicts(u * F(size), q, W, (size, size), 1 / max(px, 1e-6), .6, True)
        if c: out[n] = c
        idx, _, bw = raster(u, size, 0.0); idx = np.unique(idx[bw[:, 3] < -.02]); o = own[idx]; between += int(((o >= 0) & (o != i)).sum()); own[idx] = i
    return out, between


def _cover(P):
    """Few faces that together take part in every pair."""
    out = []
    while len(P): k = int(np.bincount(P.ravel()).argmax()); out.append(k); P = P[(P != k).all(1)]
    return out


def split_off(T, ch, bad):
    """Give the faces `bad` patches of their own; those that touch along an edge and came from the same patch stay together."""
    bad = np.unique(np.asarray(bad, int)); t = T[bad]; E = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); f = np.tile(np.arange(len(bad)), 3); o = np.lexsort((E[:, 1], E[:, 0])); E, f = E[o], f[o]; m = (E[1:] == E[:-1]).all(1) & (ch[bad[f[1:]]] == ch[bad[f[:-1]]]); lab = np.arange(len(bad)); x, y = f[1:][m], f[:-1][m]
    while True:
        q = np.minimum(lab[x], lab[y]); new = lab.copy(); np.minimum.at(new, x, q); np.minimum.at(new, y, q); new = new[new]
        if (new == lab).all(): break
        lab = new
    ch = ch.copy(); ch[bad] = int(ch.max()) + 1 + np.unique(lab, return_inverse=True)[1].ravel(); return ch


def _strip(uv, ch, boxes, W=2048, pad=8):
    """All patches side by side on a scratch sheet.  -> uv in texels, (width, height)"""
    out = uv.copy(); x = y = pad; row = 0
    for c in sorted(boxes, key=lambda c: -boxes[c][1]):
        w, h = boxes[c]
        if x + w + pad > W: x = pad; y += row + pad; row = 0
        out[ch == c] += np.array([x, y], F); x += int(np.ceil(w)) + pad; row = max(row, int(np.ceil(h)))
    return out, (W, int(y + row + pad + 1))


U64 = np.uint64


def _masks(uv, ch, boxes, s, gap=1.0):
    """The texels every patch needs at s texels per stud, `gap` texels around it included.  -> {patch: bool array}; the patch itself starts `ceil(gap)` texels in"""
    p = int(np.ceil(gap)); q = uv * F(s); W = 4096; pos = {}; x = y = row = 0
    for c in sorted(boxes, key=lambda c: -boxes[c][1]):
        w, h = (int(np.ceil(float(b) * s + .001)) + 2 * p for b in boxes[c])
        if x + w > W: x = 0; y += row; row = 0
        pos[c] = (x, y, w, h); q[ch == c] += np.array([x + p, y + p], F); x += w; row = max(row, h)
    H = y + row; idx, _, bw = raster(q / F(W), W, gap, H); m = np.zeros(W * H, bool); m[idx[bw[:, 3] <= gap - 1e-4]] = True; m = m.reshape(H, W); return {c: m[y:y + h, x:x + w] for c, (x, y, w, h) in pos.items()}


def _turned(m, t):
    m = np.rot90(m) if t % 2 else m; return m[::-1, ::-1] if t >= 2 else m


def _slide(T, A, n):
    """T |= A moved n texels to the left, both as rows of bits, 64 to a word."""
    q, b = divmod(n, 64); w = A.shape[1]
    if q >= w: return
    if not b: T[:, :w - q] |= A[:, q:]; return
    T[:, :w - q] |= A[:, q:] >> U64(b)
    if q + 1 < w: T[:, :w - q - 1] |= A[:, q + 1:] << U64(64 - b)


def fit_together(M, size):
    """Places the patches M {key: bool array of the texels it needs} into a square atlas, large ones first, each in the turn and place where it ends lowest.
    Small patches go into the hollows and holes that the large ones leave.  -> {key: (turn, x, y)}, rows used; or None when they do not fit"""
    w = size // 64; O = np.zeros((size, w), U64); out = {}; top = 0; full = ~U64(0)
    for n_, c in enumerate(sorted(M, key=lambda c: -M[c].size)):
        best = None
        for t in range(4 if n_ < 60 else 2):                                             # upside down makes a difference for the large patches only
            m = _turned(M[c], t); h, n = m.shape
            if h > size or n > size: continue
            a = m.argmax(1); ln = np.where(m.any(1), n - m[:, ::-1].argmax(1) - a, 0); Y = min(top, size - h) + 1; bad = np.zeros((Y, w), U64); D = O[:Y + h - 1]; taken = {1: D}; k = 1        # taken[k]: one of the next k texels is in use
            while 2 * k <= ln.max(): D = D.copy(); _slide(D, taken[k], k); k *= 2; taken[k] = D
            for r in np.nonzero(ln)[0].tolist():
                L = int(ln[r]); p = 1 << (L.bit_length() - 1); d = taken[p][r:r + Y]; _slide(bad, d, int(a[r]))
                if L > p: _slide(bad, d, int(a[r]) + L - p)
            q, b = divmod(size - n + 1, 64)                                              # columns where it would stick out at the right
            if q < w: bad[:, q] |= ~((U64(1) << U64(b)) - U64(1)); bad[:, q + 1:] = full
            ok = bad != full; rows = ok.any(1)
            if not rows.any(): continue
            y = int(rows.argmax()); j = int(ok[y].argmax()); word = int(~bad[y, j]); x = j * 64 + (word & -word).bit_length() - 1
            if best is None or (y + h, x) < best[0]: best = ((y + h, x), t, x, y, a, ln)
        if best is None: return None
        _, t, x, y, a, ln = best; out[c] = (t, x, y); top = max(top, y + len(a))
        for r in np.nonzero(ln)[0].tolist():
            i, e = x + int(a[r]), x + int(a[r]) + int(ln[r])
            for k in range(i // 64, (e - 1) // 64 + 1): O[y + r, k] |= U64(((1 << min(e - 64 * k, 64)) - 1) & ~((1 << max(i - 64 * k, 0)) - 1))
    return out, top


def sharpness(ms, size):
    """Meshes {name: (V, T, N, uv per vertex or per face corner)} -> texels per stud: the median over the surface, and the share of the atlas in use.  The build and the check both print this."""
    dens, own = [], np.zeros(size * size, bool)
    for V, T, _, uv in ms.values():
        u = (uv if uv.ndim == 3 else uv[T]).astype(F); e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) * size ** 2; a3 = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); dens.append(np.stack([a2 / np.maximum(a3, 1e-9), a3], 1)); i, _, bw = raster(u, size, 0.0); own[i] = True
    d = np.concatenate(dens); o = np.argsort(d[:, 0]); return float(np.sqrt(d[o, 0][np.searchsorted(np.cumsum(d[o, 1]), d[:, 1].sum() / 2)])), float(own.mean())


def layout(data, size, limit=LIMIT, gap=1.0):
    """One shared atlas.  data: {name: dict(V, T, G, piece)}.  -> {name: uv (faces, 3, 2)}, number of patches
    Afterwards no texel is covered by two surfaces, and nothing within `gap` texels of a surface belongs to one that is not next to it on the model."""
    M = {}; fine_ = 2.0 if size <= 512 else 1.3                                          # cells per texel in the search for clashes
    for n, d in data.items():
        V, T, piece = d["V"].astype(float), d["T"], d["piece"]; ch, _ = charts(V, T, limit); ctr = V[T].mean(1).astype(F); ar = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); bur = np.zeros(len(T)); cap = np.zeros(len(T))
        for i, g in enumerate(piece.groups):
            m = d["G"] == i
            for j, g2 in enumerate(piece.groups):
                if i != j and m.any(): bur[m] = np.maximum(bur[m], g2.sdf(ctr[m]) < -.012)
        for n2, d2 in data.items():
            p2 = d2["piece"]
            if n2 != n:
                q = ((ctr > p2.lo) & (ctr < p2.hi)).all(1)
                if q.any(): cap[np.nonzero(q)[0]] = np.maximum(cap[q], p2.sdf(ctr[q]) < -.03)
        M[n] = dict(V=V, T=T, ch=ch, ar=ar, bur=bur, cap=np.maximum(bur, cap), k=piece.uv)

    def flat(q):                                                                         # patches laid flat; hidden surfaces get little texture
        uv, boxes = project(q["V"], q["T"], q["ch"])
        for c in boxes: m = q["ch"] == c; w = q["ar"][m] / max(q["ar"][m].sum(), 1e-9); f = q["k"] * (.35 if (w * q["bur"][m]).sum() > .7 else .55 if (w * q["cap"][m]).sum() > .7 else 1); uv[m] *= F(f); boxes[c] = boxes[c] * f
        q["uv"], q["boxes"] = uv, boxes

    def clean(q, s, rounds):                                                             # take surfaces that lie over or right beside each other apart
        for _ in range(rounds):
            k = fine_ * s; uv, z = _strip(q["uv"] * F(k), q["ch"], {c: b * k for c, b in q["boxes"].items()}); P = conflicts(uv, q["V"], q["T"], z, 1 / k, fine_ * gap); P = P[q["ch"][P[:, 0]] == q["ch"][P[:, 1]]]
            if not len(P): return False
            q["ch"] = split_off(q["T"], q["ch"], _cover(P)); flat(q)
        return True
    for q in M.values(): flat(q)
    total = lambda: sum(float(b[0] * b[1]) for q in M.values() for b in q["boxes"].values()); s = .96 * size / total() ** .5

    def place(s):                                                                        # -> places, rows used, texel patterns
        C = {(n, c): m for n, q in M.items() for c, m in _masks(q["uv"], q["ch"], q["boxes"], s, gap).items()}; r = fit_together(C, size); return r and (*r, C)
    for q in M.values(): clean(q, s, 16)
    lo, hi, best, tries = 0, 9e9, None, 0
    while tries < 9 or not best:                                                         # the largest scale that fits, to about 1%
        r = place(s); tries += 1; assert s > 1e-3, "the texture patches do not fit into the atlas"
        if r: lo, best = s, r; new = s * min((size / r[1]) ** .5, 1.25) if hi > 1e9 else (lo + hi) / 2
        else: hi = s; new = (lo + hi) / 2 if lo else s * .9
        new = min(new, (lo + hi) / 2) if hi < 1e9 else new
        if best and new < lo * 1.01: break
        s = new
    s = lo
    for again in range(6):                                                               # at the final scale a few more surfaces may lie too close to each other: take them apart and place everything anew
        if not sum([clean(q, s, 1) for q in M.values()]): break
        best = place(s)
        while not best: s *= .985; best = place(s)
    out = {n: np.empty((len(q["T"]), 3, 2), F) for n, q in M.items()}; pos, _, C = best; p = int(np.ceil(gap))
    for (n, c), (turn, x, y) in pos.items():
        m = M[n]["ch"] == c; u = M[n]["uv"][m] * F(s) + p; h, w = C[(n, c)].shape
        if turn % 2: u = np.stack([u[..., 1], w - u[..., 0]], -1); w, h = h, w
        if turn >= 2: u = np.array([w, h], F) - u
        out[n][m] = (u + np.array([x, y], F)) / size
    return out, len(pos)


# ---------------------------------------------------------------- baking
def raster(uv, size, grow=.6, high=None):
    """Texels touched by each triangle -> texel index, triangle, (three weights, distance).  high: rows, when the sheet is not square.
    Inside the triangle the distance is negative.  Outside, up to `grow` texels away, the weights are those of the nearest point of the triangle."""
    p = (uv * size - .5).astype(F); x0 = np.maximum(np.floor(p.min(1) - grow).astype(int), 0); x1 = np.minimum(np.ceil(p.max(1) + grow).astype(int), [size - 1, (high or size) - 1]); w = np.maximum(x1 - x0 + 1, 0); cnt = w[:, 0] * w[:, 1]; I, Tn, B = [], [], []; ks = np.nonzero(cnt > 0)[0]; ks = ks[np.argsort(cnt[ks])]; i = 0
    while i < len(ks):
        tot = np.cumsum(cnt[ks[i:i + 4000]]); m = max(1, int(np.searchsorted(tot, 600000))); k = ks[i:i + m]; i += m; c = cnt[k]; r = np.repeat(k, c); off = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c); X = x0[r, 0] + off % w[r, 0]; Y = x0[r, 1] + off // w[r, 0]; a, b, d = p[r, 0], p[r, 1], p[r, 2]; den = (b[:, 1] - d[:, 1]) * (a[:, 0] - d[:, 0]) + (d[:, 0] - b[:, 0]) * (a[:, 1] - d[:, 1]); den = np.where(np.abs(den) < 1e-9, 1e-9, den)
        w0 = ((b[:, 1] - d[:, 1]) * (X - d[:, 0]) + (d[:, 0] - b[:, 0]) * (Y - d[:, 1])) / den; w1 = ((d[:, 1] - a[:, 1]) * (X - d[:, 0]) + (a[:, 0] - d[:, 0]) * (Y - d[:, 1])) / den; w2 = 1 - w0 - w1; A = np.abs(den); L = [np.maximum(np.hypot(*(q - s).T), 1e-6) for q, s in ((d, b), (a, d), (b, a))]; o = np.maximum.reduce([-w0 * A / L[0], -w1 * A / L[1], -w2 * A / L[2]]); m = o <= grow; r, X, Y = r[m], X[m], Y[m]; W = np.column_stack([w0[m], w1[m], w2[m], o[m]]).astype(F)
        j = np.nonzero(W[:, 3] > 0)[0]
        if len(j):                                                                       # beyond a sharp corner the distance to the edge LINES is far too small: measure to the edges themselves
            q = np.stack([X[j], Y[j]], 1).astype(F); best = np.full(len(j), 9e9, F); bc = np.zeros((len(j), 3), F)
            for e0, e1 in ((0, 1), (1, 2), (2, 0)):
                s0, s1 = p[r[j], e0], p[r[j], e1]; e = s1 - s0; h = np.clip(((q - s0) * e).sum(1) / np.maximum((e * e).sum(1), 1e-9), 0, 1); dd = np.hypot(*(q - s0 - h[:, None] * e).T); n = dd < best; best[n] = dd[n]; bc[n] = 0; bc[n, e0] = 1 - h[n]; bc[n, e1] = h[n]
            W[j, :3] = bc; W[j, 3] = best; ok = np.ones(len(W), bool); ok[j] = best <= grow; r, X, Y, W = r[ok], X[ok], Y[ok], W[ok]
        I.append(Y * size + X); Tn.append(r); B.append(W)
    return np.concatenate(I), np.concatenate(Tn), np.concatenate(B)


def field_(f, lo, hi, step_):
    G, lo = sample_grid(f, lo, hi, step_); g = lambda Q: tri(G, lo, step_, Q); g.step = step_; return g


def bake(data, uvs, size, look, threads=3):
    """Paint the atlas from the sculpt.  data as in layout, plus N (corner normals).  -> image rows bottom-up, share of texels used"""
    img = np.zeros((size * size, 3), F); cover = np.full(size * size, 9.0, F)

    def one(n):
        d = data[n]; pc = d["piece"]; k = pc.scale; idx, t, bw = raster(uvs[n], size, 1.0); o = np.lexsort((bw[:, 3], idx)); idx, t, bw = idx[o], t[o], bw[o]; keep = np.r_[True, idx[1:] != idx[:-1]]; idx, t, bw = idx[keep], t[keep], bw[keep]; w = bw[:, :3]; P0 = np.einsum("ij,ijk->ik", w, d["V"][d["T"][t]]).astype(F); Nl = unit(np.einsum("ij,ijk->ik", w, d["N"][t]).astype(F))
        ext = float(np.prod(np.maximum(pc.hi - pc.lo, .1))); fv = max(.02 * k, (ext / 1.6e6) ** (1 / 3)); fld = field_(pc.sdf, pc.lo - .1 * k, pc.hi + .1 * k, fv); cast = field_(pc.cast, pc.lo - .1 * k, pc.hi + .1 * k, fv) if pc.quiet else fld; col = np.zeros((len(P0), 3), F)
        for i, g in enumerate(pc.groups):
            m = d["G"][t] == i
            if not m.any(): continue
            p, nl = P0[m], Nl[m]
            if g.mesh is None: p, nh, pc.far = on_sculpt(g.sdf, p, nl, k); r = np.clip(1 + look.relief * ((nh - nl) @ v(0, .45, .9)), .55, 1.45)
            else: nh = nl; r = None; pc.far = None
            c = pc.shade(p, nh, i, look, cast if g.shadow else fld); pc.far = None; col[m] = c if r is None else c * r[:, None]
        return idx, bw[:, 3], np.clip(col, 0, 1)
    with ThreadPoolExecutor(threads) as ex:
        for idx, ov, col in ex.map(one, list(data)): m = ov < cover[idx]; img[idx[m]] = col[m]; cover[idx[m]] = ov[m]
    done = (cover < 9).reshape(size, size); im = img.reshape(size, size, 3); full = float((cover <= 0).mean())
    for _ in range(6):                                                                   # bleed past the seams
        acc = np.zeros_like(im); cnt = np.zeros((size, size, 1), F)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): acc += np.roll(im * done[..., None], (dy, dx), (0, 1)); cnt += np.roll(done, (dy, dx), (0, 1))[..., None]
        new = ~done & (cnt[..., 0] > 0); im[new] = (acc / np.maximum(cnt, 1))[new]; done |= new
    im[~done] = im[done].mean(0); return im, full


def on_sculpt(f, p0, nl, k):
    """Moves points of the reduced mesh on to the sculpt f.  -> points, sculpted normals, 0..1 how far away the sculpt was.
    First along the mesh normal; what misses the sculpt that way (deep folds, thin ears) walks down the slope of f.  Where nothing is near, a face spans a gap."""
    p = p0; e = f(p)
    for _ in range(4): p = p - nl * np.clip(e, -.03 * k, .03 * k)[:, None]; e = f(p)
    j = np.nonzero(np.abs(e) > .006 * k)[0]
    if len(j):
        q = p0[j]; e = f(q)
        for _ in range(8): h = grad(f, q, .012 * k); q = q - h * np.clip(e / np.maximum((h * h).sum(1), .25), -.12 * k, .12 * k)[:, None]; e = f(q)
        p = p.copy(); ok = np.abs(e) < .03 * k; p[j] = np.where(ok[:, None], q, p0[j])
    away = np.zeros(len(p), F); away[j] = 1; away *= step(.07, .13, length(p - p0) / k)
    if len(j): away[j[~ok]] = 1
    n = unit(grad(f, p, .010 * k)); return p, np.where((away > .5)[:, None], nl, n), away


# ---------------------------------------------------------------- z-buffer pictures
def zbuffer(xy, z, T, W, H):
    """Nearest triangle for every pixel.  xy: vertex positions in pixels, z: depth (small = near).  -> triangle index (-1 = none), barycentrics"""
    p = xy[T].astype(F); x0 = np.maximum(np.ceil(p.min(1) - .5).astype(int), 0); x1 = np.minimum(np.floor(p.max(1) - .5).astype(int), [W - 1, H - 1]); w = np.maximum(x1 - x0 + 1, 0); cnt = w[:, 0] * w[:, 1] * ((p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0]) < 0); best = np.full(W * H, 9e9, F); who = np.full(W * H, -1); bc = np.zeros((W * H, 3), F); ks = np.nonzero(cnt > 0)[0]; ks = ks[np.argsort(cnt[ks])]; i = 0
    while i < len(ks):
        tot = np.cumsum(cnt[ks[i:i + 200000]]); m = max(1, int(np.searchsorted(tot, 1200000))); k = ks[i:i + m]; i += m; c = cnt[k]; r = np.repeat(k, c); off = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c); X = x0[r, 0] + off % w[r, 0]; Y = x0[r, 1] + off // w[r, 0]; a, b, d = p[r, 0], p[r, 1], p[r, 2]; den = (b[:, 1] - d[:, 1]) * (a[:, 0] - d[:, 0]) + (d[:, 0] - b[:, 0]) * (a[:, 1] - d[:, 1]); den = np.where(np.abs(den) < 1e-9, 1e-9, den); fx, fy = X + .5, Y + .5
        w0 = ((b[:, 1] - d[:, 1]) * (fx - d[:, 0]) + (d[:, 0] - b[:, 0]) * (fy - d[:, 1])) / den; w1 = ((d[:, 1] - a[:, 1]) * (fx - d[:, 0]) + (a[:, 0] - d[:, 0]) * (fy - d[:, 1])) / den; w2 = 1 - w0 - w1; m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4); r, w0, w1, w2 = r[m], w0[m], w1[m], w2[m]; q = (Y * W + X)[m]; zz = w0 * z[T[r, 0]] + w1 * z[T[r, 1]] + w2 * z[T[r, 2]]
        m = zz < best[q]; q, zz, r, w0, w1, w2 = q[m], zz[m], r[m], w0[m], w1[m], w2[m]; o = np.argsort(-zz); q = q[o]; best[q] = zz[o]; who[q] = r[o]; bc[q] = np.stack([w0, w1, w2], 1)[o]      # far to near, so the nearest is written last
    return who.reshape(H, W), bc.reshape(H, W, 3)
