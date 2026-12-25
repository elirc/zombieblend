"""Pure-Python geometry kit for Midnight Midway weapons and props (no bpy needed).

Every primitive adds one CLOSED shell to a Geo. Faces are triangulated here, UVs point into a
strip atlas (see mm_tex.py) and each shell gets its texture direction from its own long axis.
Axes: +Z up, +Y forward (muzzle / usable front), +X right. 1 unit = 1 stud.
"""
import math
import numpy as np

RNG = np.random.default_rng(7)

# ---------------------------------------------------------------- transforms
def T(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m
def _rot(a, i, j):
    m = np.eye(4); c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    m[i, i] = c; m[i, j] = -s; m[j, i] = s; m[j, j] = c; return m
def Rx(a): return _rot(a, 1, 2)      # +a tips +Y up towards +Z
def Ry(a): return _rot(a, 2, 0)
def Rz(a): return _rot(a, 0, 1)
def S(x=1, y=1, z=1): return np.diag([x, y, z, 1.0])

def facing(n, up=(0, 0, 1), at=(0, 0, 0)):
    """Frame whose local +X looks along n and local +Z leans to up: lays an extrude() motif on any surface."""
    n = np.array(n, float); n /= np.linalg.norm(n); z = np.array(up, float); z = z - n * (z @ n); z /= np.linalg.norm(z)
    m = np.eye(4); m[:3, 0] = n; m[:3, 1] = np.cross(z, n); m[:3, 2] = z; m[:3, 3] = at; return m

# ---------------------------------------------------------------- 2D helpers
def area2(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
def ccw(p):
    p = [tuple(map(float, q)) for q in p]
    return p if area2(p) > 0 else p[::-1]

def inset(p, d):
    """Offset a CCW polygon inwards by d with mitred corners."""
    n = len(p); out = []
    for i in range(n):
        a, b, c = np.array(p[i - 1]), np.array(p[i]), np.array(p[(i + 1) % n])
        e1 = (b - a) / max(np.linalg.norm(b - a), 1e-9); e2 = (c - b) / max(np.linalg.norm(c - b), 1e-9)
        n1 = np.array([-e1[1], e1[0]]); n2 = np.array([-e2[1], e2[0]])
        m = n1 + n2; L = m @ m
        k = 2 * d / L if L > 0.35 else 2 * d / 0.35
        q = b + m * k
        out.append((float(q[0]), float(q[1])))
    return out

def earclip(p):
    """Triangulate a simple CCW polygon -> index triples."""
    n = len(p)
    if n == 3: return [(0, 1, 2)]
    idx = list(range(n)); tris = []
    def cross(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    guard = 0
    while len(idx) > 3:
        best = None; m = len(idx)
        for i in range(m):
            ia, ib, ic = idx[i - 1], idx[i], idx[(i + 1) % m]
            a, b, c = p[ia], p[ib], p[ic]
            cr = cross(a, b, c)
            if cr <= 1e-10: continue
            ok = True
            for j in idx:
                if j in (ia, ib, ic): continue
                q = p[j]
                if cross(a, b, q) >= -1e-10 and cross(b, c, q) >= -1e-10 and cross(c, a, q) >= -1e-10:
                    ok = False; break
            if not ok: continue
            # prefer well-shaped ears
            la = math.dist(a, b); lb = math.dist(b, c); lc = math.dist(c, a)
            q = cr / (la*la + lb*lb + lc*lc)
            if best is None or q > best[0]: best = (q, i, (ia, ib, ic))
        if best is None:
            # nearly collinear leftovers
            i = min(range(m), key=lambda i: abs(cross(p[idx[i-1]], p[idx[i]], p[idx[(i+1) % m]])))
            best = (0, i, (idx[i-1], idx[i], idx[(i+1) % m])); guard += 1
            if guard > n: raise ValueError("earclip failed")
        tris.append(best[2]); idx.pop(best[1])
    tris.append(tuple(idx)); return tris

def arc(cy, cz, r, a0, a1, n):
    return [(cy + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def star(n, R, r, phase=90):
    return [((R if i % 2 == 0 else r) * math.cos(math.radians(phase + 180 * i / n)), (R if i % 2 == 0 else r) * math.sin(math.radians(phase + 180 * i / n))) for i in range(2 * n)]
def ngon(n, R, phase=0, sy=1.0, sz=1.0):
    return [(R * sy * math.cos(math.radians(phase + 360 * i / n)), R * sz * math.sin(math.radians(phase + 360 * i / n))) for i in range(n)]
def rrect(w, h, c):
    """chamfered rectangle, 8 points, centred"""
    w, h = w / 2, h / 2
    return [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]
def oval(hw, hh, n=12, p=2.6, phase=0.5):
    """superellipse ring (x, z), n points; p=2 ellipse, larger = boxier"""
    out = []
    for i in range(n):
        a = 2 * math.pi * (i + phase) / n; c, s = math.cos(a), math.sin(a)
        out.append((hw * math.copysign(abs(c) ** (2 / p), c), hh * math.copysign(abs(s) ** (2 / p), s)))
    return out

# ---------------------------------------------------------------- Geo
class Geo:
    def __init__(self, atlas, name=""):
        self.atlas = atlas; self.name = name
        self.v = []; self.tri = []; self.uv = []; self.sm = []; self.shells = []

    # .... core
    def shell(self, verts, faces, mat, M=None, grain=None, smooth=50, decal=None, dens=64, emat=None, flipv=False, facev=False, tfun=None):
        """verts: local (x,y,z); faces: [(indices, tag)], tag '' = main, 'e' = worn edge, else a material name.
        decal: {'+x': cell} maps faces pointing that way to a whole atlas cell."""
        P = np.array(verts, float); faces = [(tuple(f), t) for f, t in faces]
        # outward orientation via signed volume
        vol = 0.0
        for f, _ in faces:
            for i in range(1, len(f) - 1):
                vol += np.dot(P[f[0]], np.cross(P[f[i]], P[f[i + 1]]))
        if M is None: M = np.eye(4)
        det = np.linalg.det(M[:3, :3])
        flip_geo = vol < 0
        if flip_geo: faces = [(f[::-1], t) for f, t in faces]
        lo, hi = P.min(0), P.max(0); span = np.maximum(hi - lo, 1e-6)
        L = "xyz".index(grain) if grain else int(np.argmax(span))
        # texel densities
        at = self.atlas
        oth = [a for a in range(3) if a != L]
        dv = 26.0 / max(min(span[oth[0]], span[oth[1]]), 1e-3)
        du = min(max(dens, min(dv / 3.0, 180)), (at.w - 6) / span[L])
        off = RNG.uniform(0, max(at.w - 6 - span[L] * du, 0)) + 3
        tris = []; uvs = []; norms = []
        for f, tag in faces:
            pts = P[list(f)]
            nrm = np.zeros(3)
            for i in range(len(f)):
                a, b = pts[i], pts[(i + 1) % len(f)]
                nrm += np.cross(a, b)
            ln = np.linalg.norm(nrm); nrm = nrm / ln if ln > 1e-12 else np.array([0, 0, 1.0])
            ax = int(np.argmax(np.abs(nrm) + np.array([1e-6, 0, 0]))); sgn = "+" if nrm[ax] >= 0 else "-"
            key = sgn + "xyz"[ax]
            fuv = []
            if decal and tag != 'e' and key in decal:
                x0, y0, x1, y1 = at.cells[decal[key]]
                if ax == 0: a, b = 1, 2
                elif ax == 1: a, b = 0, 2
                else: a, b = 0, 1
                mir = {'+x': False, '-x': True, '+y': True, '-y': False, '+z': False, '-z': True}[key]
                for p in pts:
                    s = (p[a] - lo[a]) / span[a]; t = (p[b] - lo[b]) / span[b]
                    if mir: s = 1 - s
                    fuv.append(at.px(x0 + 0.5 + s * (x1 - x0 - 1), y1 - 0.5 - t * (y1 - y0 - 1)))
            else:
                m = tag if tag not in ('', 'e') else (emat if (tag == 'e' and emat) else mat)
                y0, y1, e0, e1 = at.strips[m]
                if ax == L: U, V = oth
                else: U = L; V = [a for a in oth if a != ax][0]
                for p in pts:
                    if tag == 'e' and e1 > e0:
                        u = off + (p[L] - lo[L]) * du + (p[oth[0]] - lo[oth[0]]) * 11 + (p[oth[1]] - lo[oth[1]]) * 7
                        u = 3 + (u - 3) % (at.w - 6)
                        t = 0.5
                        fuv.append([u, None, t]); continue
                    u = off + (p[U] - lo[U]) * (du if U == L else min(du, (at.w - 6) / span[U]))
                    u = min(max(u, 2), at.w - 2)
                    t = (p[V] - lo[V]) / span[V]
                    if tfun is not None and ax != L: fuv.append(at.px(u, y1 - 1.0 - tfun(p) * (y1 - y0 - 2.0))); continue
                    if facev:                       # every face gets the full strip height (planks, staves)
                        c0, c1 = pts[:, V].min(), pts[:, V].max(); t = (p[V] - c0) / max(c1 - c0, 1e-6)
                        if flipv: t = 1 - t
                        fuv.append(at.px(u, y1 - 1.0 - t * (y1 - y0 - 2.0))); continue
                    if V != 2:                      # horizontal faces: fake light from above
                        if ax == 2: t = 0.62 + 0.30 * t if nrm[2] > 0 else 0.05 + 0.25 * t
                    if flipv: t = 1 - t
                    fuv.append(at.px(u, y1 - 1.0 - t * (y1 - y0 - 2.0)))
                if tag == 'e' and e1 > e0:
                    us = [q[0] for q in fuv]
                    if max(us) - min(us) > at.w * 0.5:   # do not wrap across the atlas
                        us = [u if u > at.w * 0.5 else at.w - 3 for u in us]
                    fuv = [at.px(u, 0.5 * (e0 + e1)) for u in us]
            # triangulate
            if len(f) == 3: loc = [(0, 1, 2)]
            elif len(f) == 4:
                d1 = np.linalg.norm(pts[0] - pts[2]); d2 = np.linalg.norm(pts[1] - pts[3])
                loc = [(0, 1, 2), (0, 2, 3)] if d1 <= d2 else [(0, 1, 3), (1, 2, 3)]
                # keep the diagonal inside concave quads
                def ok(tr):
                    return all(np.dot(np.cross(pts[t[1]] - pts[t[0]], pts[t[2]] - pts[t[0]]), nrm) > -1e-12 for t in tr)
                if not ok(loc): loc = [(0, 1, 3), (1, 2, 3)] if loc[0] == (0, 1, 2) else [(0, 1, 2), (0, 2, 3)]
            else:
                e1_ = pts[1] - pts[0]; k = 1
                while np.linalg.norm(e1_) < 1e-9: k += 1; e1_ = pts[k] - pts[0]
                e1_ /= np.linalg.norm(e1_); e2_ = np.cross(nrm, e1_)
                loc = earclip([(float((p - pts[0]) @ e1_), float((p - pts[0]) @ e2_)) for p in pts])
            for t in loc:
                tris.append(tuple(f[i] for i in t)); uvs.append(tuple(tuple(fuv[i]) for i in t)); norms.append(nrm)
        # every edge must be shared by exactly two triangles
        ed = {}
        for t in tris:
            for i in range(3):
                e = (t[i], t[(i + 1) % 3]); ed[e] = ed.get(e, 0) + 1
        for e, c in ed.items():
            if c != 1 or ed.get(e[::-1], 0) != 1: raise ValueError(f"{self.name}: edge used {c}x in shell mat={mat} at {P[e[0]]}, {P[e[1]]}")
        base = len(self.v)
        W = (M[:3, :3] @ P.T).T + M[:3, 3]
        self.v.extend(map(tuple, W))
        for t, u in zip(tris, uvs):
            if det < 0: t = t[::-1]; u = u[::-1]
            self.tri.append(tuple(i + base for i in t)); self.uv.append(u); self.sm.append(smooth)
        self.shells.append((mat, len(tris)))
        return self

    # .... primitives
    def extrude(self, prof, w, mat, ch=0.0, M=None, wf=None, x=0.0, rnd=1, **kw):
        """Side profile [(y,z)] pushed along X, width w centred on x, rims chamfered by ch (rnd steps, 2+ = rounded).
        wf(y,z) -> width multiplier per point for tapered shapes."""
        p = ccw(prof); n = len(p); f = []; V = []
        wf = wf or (lambda y, z: 1.0)
        hw = [w / 2 * wf(*q) for q in p]
        if ch > 0:
            cy = self._fit_inset(p, ch)
            if cy < 0.3 * ch: raise ValueError(f"{self.name}: chamfer {ch} only fits {cy:.4f} ({mat}) near {p[0]}")
            half = []
            for k in range(rnd + 1):
                a = math.pi / 2 * k / rnd; half.append((ch - ch * math.cos(a), inset(p, cy - cy * math.sin(a)) if k < rnd else p))
            for dx, q in half: V += [(x - h + dx, *a) for h, a in zip(hw, q)]
            for dx, q in half[::-1]: V += [(x + h - dx, *a) for h, a in zip(hw, q)]
            rim = ['e'] if rnd == 1 else [''] * (rnd - 1) + ['e']; tags = rim + [''] + rim[::-1]
        else:
            V = [(x - h, *a) for h, a in zip(hw, p)] + [(x + h, *a) for h, a in zip(hw, p)]; tags = ['']
        last = len(tags)
        for r, tag in enumerate(tags):
            for i in range(n):
                j = (i + 1) % n; f.append(((r*n+i, r*n+j, (r+1)*n+j, (r+1)*n+i), tag))
        f.append((tuple(range(n))[::-1], '')); f.append((tuple(last*n+i for i in range(n)), ''))
        return self.shell(V, f, mat, M, **kw)

    @staticmethod
    def _fit_inset(p, d):
        """largest in-plane inset <= d that flips no edge of the outline"""
        n = len(p)
        for k in range(20):
            q = inset(p, d)
            if all((q[(i+1) % n][0]-q[i][0]) * (p[(i+1) % n][0]-p[i][0]) + (q[(i+1) % n][1]-q[i][1]) * (p[(i+1) % n][1]-p[i][1]) > 1e-6 for i in range(n)): return d
            d *= 0.88
        return 0.0

    def box(self, c, s, mat, ch=0.0, M=None, full=False, **kw):
        """Box at centre c, size s. ch chamfers the X-facing rims; full=True chamfers all twelve edges."""
        c = np.array(c, float); h = np.array(s, float) / 2
        M2 = T(*c) if M is None else M @ T(*c)
        if not full or ch <= 0:
            return self.extrude([(-h[1], -h[2]), (h[1], -h[2]), (h[1], h[2]), (-h[1], h[2])], 2*h[0], mat, ch, M2, **kw)
        V = []; idx = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    for a in range(3):
                        p = [sx*(h[0]-ch), sy*(h[1]-ch), sz*(h[2]-ch)]; p[a] = (sx, sy, sz)[a]*h[a]
                        idx[(sx, sy, sz, a)] = len(V); V.append(p)
        f = []
        for a in range(3):
            b, d = [k for k in range(3) if k != a]
            for s_ in (-1, 1):
                q = []
                for sb, sd in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]; k[a] = s_; k[b] = sb; k[d] = sd; q.append(idx[(*k, a)])
                if (s_ > 0) == (a == 1): q = q[::-1]
                f.append((tuple(q), ''))
            for sb in (-1, 1):
                for sd in (-1, 1):
                    k0 = [0, 0, 0]; k0[b] = sb; k0[d] = sd; k1 = list(k0); k0[a] = -1; k1[a] = 1
                    q = (idx[(*k0, b)], idx[(*k1, b)], idx[(*k1, d)], idx[(*k0, d)])
                    f.append((self._orient(V, q), 'e'))
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    f.append((self._orient(V, tuple(idx[(sx, sy, sz, a)] for a in range(3))), 'e'))
        return self.shell(V, f, mat, M2, **kw)

    @staticmethod
    def _orient(V, q):
        P = np.array([V[i] for i in q]); n = np.cross(P[1]-P[0], P[2]-P[0])
        return q if np.dot(n, P.mean(0)) > 0 else q[::-1]

    def lathe(self, prof, mat, n=12, M=None, tags=None, phase=0.0, sx=1.0, sz=1.0, grain='y', smooth=50, **kw):
        """Surface of revolution round Y. prof: [(y, r)] from one end to the other; r=0 only at the ends."""
        V = []; rings = []
        for y, r in prof:
            if r < 1e-9: rings.append([len(V)]); V.append((0, y, 0))
            else:
                rings.append(list(range(len(V), len(V) + n)))
                for i in range(n):
                    a = 2 * math.pi * (i + phase) / n; V.append((r * sx * math.cos(a), y, r * sz * math.sin(a)))
        f = []; tags = tags or [''] * (len(prof) - 1)
        for k in range(len(rings) - 1):
            a, b, t = rings[k], rings[k + 1], tags[k]
            for i in range(n):
                j = (i + 1) % n
                if len(a) == 1: f.append(((a[0], b[i], b[j]), t))
                elif len(b) == 1: f.append(((a[i], b[0], a[j]), t))
                else: f.append(((a[i], b[i], b[j], a[j]), t))
        if len(rings[0]) > 1: f.append((tuple(rings[0]), tags[0] if tags[0] != 'e' else ''))
        if len(rings[-1]) > 1: f.append((tuple(rings[-1][::-1]), tags[-1] if tags[-1] != 'e' else ''))
        if grain == 'y': kw.setdefault('tfun', lambda p: 0.5 + math.atan2(p[2] / sz, abs(p[0]) / sx + 1e-9) / math.pi)   # wrap bottom to top on both sides
        return self.shell(V, f, mat, M, grain=grain, smooth=smooth, **kw)

    def cyl(self, y0, y1, r, mat, n=12, ch=0.0, M=None, r2=None, **kw):
        r2 = r if r2 is None else r2
        if ch > 0:
            return self.lathe([(y0, r-ch), (y0+ch, r), (y1-ch, r2), (y1, r2-ch)], mat, n, M, tags=['e', '', 'e'], **kw)
        return self.lathe([(y0, r), (y1, r2)], mat, n, M, **kw)

    def tube(self, y0, y1, ro, ri, mat, n=12, ch=0.012, depth=0.12, bore='dark', M=None, **kw):
        """Solid rod whose +Y end is bored out to depth."""
        return self.lathe([(y0, ro), (y1-ch, ro), (y1, ro-ch), (y1, ri), (y1-depth, ri*0.9), (y1-depth, 0)], mat, n, M,
                          tags=['', 'e', 'e', bore, bore], **kw)

    def loft(self, rings, mat, M=None, etags=None, ftag=None, caps=('', ''), **kw):
        """rings: list of equally long lists of (x,y,z), end to end."""
        n = len(rings[0]); V = [p for r in rings for p in r]; f = []
        for k in range(len(rings) - 1):
            t = etags[k] if etags else ''
            for i in range(n):
                j = (i + 1) % n; f.append(((k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i), (ftag(k, i) or t) if ftag else t))
        m = (len(rings) - 1) * n
        f.append((tuple(range(n))[::-1], caps[0])); f.append((tuple(m+i for i in range(n)), caps[1]))
        return self.shell(V, f, mat, M, **kw)

    def sweep(self, path, sec, mat, M=None, closed=False, scale=None, ref=(1, 0, 0), **kw):
        """Section [(a,b)] swept along a 3D path; a runs along ref (X), b along the path's side."""
        P = np.array(path, float); n = len(P); m = len(sec); rings = []
        sec = ccw(sec)
        for i in range(n):
            if closed: d0 = P[i] - P[i-1]; d1 = P[(i+1) % n] - P[i]
            else: d0 = P[i] - P[max(i-1, 0)]; d1 = P[min(i+1, n-1)] - P[i]
            if np.linalg.norm(d0) < 1e-9: d0 = d1
            if np.linalg.norm(d1) < 1e-9: d1 = d0
            d0 = d0 / np.linalg.norm(d0); d1 = d1 / np.linalg.norm(d1)
            t = d0 + d1; t = t / np.linalg.norm(t)
            r = np.array(ref, float); r = r - t * (r @ t); r /= np.linalg.norm(r)
            b = np.cross(t, r); k = 1 / max(math.sqrt(max((1 + d0 @ d1) / 2, 0)), 0.45)
            sc = scale[i] if scale else 1.0
            sa, sb = sc if isinstance(sc, (tuple, list)) else (sc, sc)
            rings.append([tuple(P[i] + r * a * sa + b * c * sb * k) for a, c in sec])
        if closed:
            V = [p for r in rings for p in r]
            f = [((k*m+i, k*m+(i+1) % m, ((k+1) % n)*m+(i+1) % m, ((k+1) % n)*m+i), '') for k in range(n) for i in range(m)]
            return self.shell(V, f, mat, M, **kw)
        return self.loft(rings, mat, M, **kw)

    def band(self, y0, y1, z0, z1, w, c, mat, e=0.012, z0b=None, z1b=None, x=0.0, **kw):
        """Strap round a stock or barrel: chamfered rectangle in XZ from y0 to y1, softened lips."""
        z0b = z0 if z0b is None else z0b; z1b = z1 if z1b is None else z1b; R = []
        for y, d in ((y0, e), (y0 + e, 0), (y1 - e, 0), (y1, e)):
            t = (y - y0) / (y1 - y0); a = z0 + (z0b - z0) * t; b = z1 + (z1b - z1) * t
            R.append([(x + px, y, (a + b) / 2 + pz) for px, pz in rrect(w - 2*d, b - a - 2*d, c)])
        return self.loft(R, mat, etags=['e', '', 'e'], grain='z', **kw)

    def ring(self, R, sec, mat, n=12, M=None, sy=1.0, sz=1.0, **kw):
        """Closed hoop in the YZ plane."""
        return self.sweep([(0, R*sy*math.cos(2*math.pi*i/n), R*sz*math.sin(2*math.pi*i/n)) for i in range(n)], sec, mat, M, closed=True, **kw)

    # .... results
    @property
    def ntri(self): return len(self.tri)
    def bounds(self):
        a = np.array(self.v); return a.min(0), a.max(0)

def corner_normals(g):
    """Face-area-weighted normals per triangle corner, split where faces differ by more than the shell's angle."""
    v = np.array(g.v); t = np.array(g.tri); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    u = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12); by = {}
    for i, tr in enumerate(g.tri):
        for a in tr: by.setdefault(a, []).append(i)
    N = np.zeros((len(t), 3, 3))
    for i, tr in enumerate(g.tri):
        cs = math.cos(math.radians(g.sm[i]))
        for k, a in enumerate(tr):
            js = [j for j in by[a] if u[i] @ u[j] >= cs - 1e-6]; s = fn[js].sum(0); N[i, k] = s / max(np.linalg.norm(s), 1e-12)
    return v, t, N

def closed_ok(g):
    """Every directed edge used once and matched by its reverse."""
    seen = {}
    for t in g.tri:
        for i in range(3):
            e = (t[i], t[(i+1) % 3]); seen[e] = seen.get(e, 0) + 1
    return all(c == 1 and seen.get((b, a), 0) == 1 for (a, b), c in seen.items())

def degenerate(g, eps=1e-9):
    v = np.array(g.v); t = np.array(g.tri)
    return int((np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) < eps).sum())

def shift(g, d):
    g.v = [tuple(np.array(p) + d) for p in g.v]
