"""Hard-surface pieces: closed low-poly meshes with exact triangle counts and crisp edges (plain numpy).

Every function returns a Mesh.  Join them with +, move them with .at(position, R), copy them to the left with .flip().
Blender axes: +Z up, +Y forward, +X right.  For flat-ended shapes `a` and `b` are the two end points in studs.
Use these for boxes, plates, wheels, keys, rivets, springs, chains, teeth, candles; use sdf.py for soft bodies.
"""
import hashlib, math, tempfile, threading
from sdf import *


class Mesh:
    def __init__(self, V, T, fix=True):
        self.V = np.asarray(V, F).reshape(-1, 3); self.T = np.asarray(T, np.int64).reshape(-1, 3)
        if fix and len(self.T) and _vol(self.V, self.T) < 0: self.T = self.T[:, ::-1]

    def __add__(self, o):
        if not isinstance(o, Mesh): return self                # so sum([...]) works
        return Mesh(np.concatenate([self.V, o.V]), np.concatenate([self.T, o.T + len(self.V)]), False)
    __radd__ = __add__

    def at(self, c=(0, 0, 0), R=None, s=1.0):
        V = self.V * np.asarray(s, F); V = V if R is None else V @ np.asarray(R, F).T; return Mesh(V + np.asarray(c, F), self.T, False)

    def flip(self):
        """Mirror image across x = 0."""
        return Mesh(self.V * np.array([-1, 1, 1], F), self.T[:, ::-1], False)

    def spin(self, n, c=(0, 0, 0), axis=(0, 0, 1)):
        """n copies turned evenly round an axis through c."""
        M = frame(axis); return sum(((lambda R: self.at(np.asarray(c, F) - R @ np.asarray(c, F), R))(M @ rot(0, 0, 360 * i / n) @ M.T) for i in range(n)), None)

    @property
    def tris(self): return len(self.T)

    def __call__(self, P):
        """Signed distance to this mesh, so it can also be cut from or blended with sculpted shapes."""
        if not hasattr(self, "_f"): self._f = mesh_field(self.V, self.T)
        return self._f(P)


def _vol(V, T):
    return float(np.einsum("ij,ij->", V[T[:, 0]].astype(float), np.cross(V[T[:, 1]], V[T[:, 2]]).astype(float))) / 6


def _poly_tris(p):
    """Triangles of a simple 2D polygon (ear clipping)."""
    p = [tuple(map(float, q)) for q in p]; idx = list(range(len(p))); out = []
    if sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in idx) < 0: idx = idx[::-1]
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    while len(idx) > 3:
        best = None
        for i in range(len(idx)):
            A, B, C = idx[i - 1], idx[i], idx[(i + 1) % len(idx)]; c = cr(p[A], p[B], p[C])
            if c <= 1e-10 or any(cr(p[A], p[B], p[j]) >= -1e-10 and cr(p[B], p[C], p[j]) >= -1e-10 and cr(p[C], p[A], p[j]) >= -1e-10 for j in idx if j not in (A, B, C)): continue
            q = c / (math.dist(p[A], p[B]) ** 2 + math.dist(p[B], p[C]) ** 2 + math.dist(p[C], p[A]) ** 2)
            if best is None or q > best[0]: best = (q, i, (A, B, C))
        if best is None: i = min(range(len(idx)), key=lambda i: abs(cr(p[idx[i - 1]], p[idx[i]], p[idx[(i + 1) % len(idx)]]))); best = (0, i, (idx[i - 1], idx[i], idx[(i + 1) % len(idx)]))
        out.append(best[2]); idx.pop(best[1])
    return out + [tuple(idx)]


def loft(rings, caps=True):
    """Skin over rings (equally long lists of 3D points, end to end).  A ring of one point closes to a tip."""
    V, off, T = [], [], []
    for r in rings: off.append(len(V)); V += [tuple(map(float, p)) for p in r]
    n = max(len(r) for r in rings); vid = lambda k, i: off[k] + (i % n if len(rings[k]) > 1 else 0)
    for k in range(len(rings) - 1):
        for i in range(n):
            a, b, c, d = vid(k, i), vid(k, i + 1), vid(k + 1, i + 1), vid(k + 1, i)
            if len(rings[k]) == 1: T.append((a, c, d))
            elif len(rings[k + 1]) == 1: T.append((a, b, c))
            else: T += [(a, b, c), (a, c, d)] if math.dist(V[a], V[c]) <= math.dist(V[b], V[d]) else [(a, b, d), (b, c, d)]
    if caps:
        for k, rev in ((0, True), (len(rings) - 1, False)):
            if len(rings[k]) == 1: continue
            P = np.array(rings[k], float); nrm = sum(np.cross(P[i - 1] - P.mean(0), P[i] - P.mean(0)) for i in range(n)); M = frame(nrm if np.linalg.norm(nrm) > 1e-9 else (0, 0, 1)); q = (P - P.mean(0)) @ M[:, :2]
            for t in _poly_tris(q): t = t[::-1] if rev else t; T.append(tuple(off[k] + i for i in t))
    return Mesh(V, T)


def lathe(a, b, prof, n=12, front=(0, 1, 0), phase=.5):
    """Turned shape along a -> b.  prof: [(t 0..1 of the length, radius) ...]; radius 0 only at the ends."""
    a, b = np.asarray(a, float), np.asarray(b, float); M = frame(b - a, front); L = np.linalg.norm(b - a); R = []
    for t, r in prof:
        c = a + (b - a) * t; R.append([c] if r < 1e-9 else [c + M @ (r * math.cos(2 * math.pi * (i + phase) / n), r * math.sin(2 * math.pi * (i + phase) / n), 0) for i in range(n)])
    return loft(R)


def rod(a, b, r, r2=None, n=8, ch=0.0):
    """Cylinder or cone frustum from a to b; ch chamfers both rims."""
    r2 = r if r2 is None else r2; L = math.dist(a, b); c = min(ch / L, .45)
    return lathe(a, b, [(0, r - ch), (c, r), (1 - c, r2), (1, r2 - ch)] if ch > 0 else [(0, r), (1, r2)], n)


def spike(a, b, r, n=5):
    """Pointed cone: base centre a, tip b."""
    return lathe(a, b, [(0, r), (1, 0)], n)


def ball(c, r, n=8, m=4, R=None):
    """Low sphere or ellipsoid (r may be three radii)."""
    r = np.ones(3) * r; g = [[(0, 0, -1)]] + [[(math.sin(math.pi * k / m) * math.cos(2 * math.pi * (i + .5 * (k % 2)) / n), math.sin(math.pi * k / m) * math.sin(2 * math.pi * (i + .5 * (k % 2)) / n), -math.cos(math.pi * k / m)) for i in range(n)] for k in range(1, m)] + [[(0, 0, 1)]]
    return loft([[np.array(p) * r for p in q] for q in g]).at(c, R)


def box(c, size, ch=0.0, R=None, taper=1.0):
    """Box with full size `size`, all edges chamfered by ch; taper scales the top face."""
    x, y, z = (s / 2 for s in size)
    if ch <= 0: g = [[(sx * x * k, sy * y * k, h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for h, k in ((-z, 1), (z, taper))]; return loft(g).at(c, R)
    o = lambda h, i, k: [((x * k - i) * sx - ch * a * sx, (y * k - i) * sy - ch * (1 - a) * sy, h) for sx, sy, a in ((-1, -1, 0), (-1, -1, 1), (1, -1, 1), (1, -1, 0), (1, 1, 0), (1, 1, 1), (-1, 1, 1), (-1, 1, 0))]
    return loft([o(-z, ch * .9, 1), o(-z + ch, 0, 1), o(z - ch, 0, taper), o(z, ch * .9, taper)]).at(c, R)


def plate(pts, thick, c=(0, 0, 0), R=None, ch=0.0):
    """Cut-out: polygon pts [(x, z) ...] in the local XZ plane, `thick` along local Y.  ch bevels the front and back rims inwards."""
    pts = [tuple(p) for p in pts]; pts = pts if sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) > 0 else pts[::-1]; h = thick / 2; g = [[(x, -h, z) for x, z in pts], [(x, h, z) for x, z in pts]]
    if ch > 0: q = _inset(pts, ch); g = [[(x, -h, z) for x, z in q], [(x, -h + ch, z) for x, z in pts], [(x, h - ch, z) for x, z in pts], [(x, h, z) for x, z in q]]
    return loft(g).at(c, R)


def sheet(rows, thick=.08):
    """One bent sheet: a cloak, a sail, a bent plank, a fin.  rows: equally long lists of 3D points, a grid over the middle of the sheet.  thick: one number, or one per row (thin at a hem).
    Unlike a loft with caps it is made of strips, so the texture lies on it evenly."""
    P = np.array(rows, float); m, n = P.shape[:2]; assert m > 1 and n > 1, "mesh.sheet needs at least 2 rows of 2 points"
    dv = np.gradient(P, axis=0); du = np.gradient(P, axis=1); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); h = (np.ones(m) * thick)[:, None, None] / 2; V = np.concatenate([(P + N * h).reshape(-1, 3), (P - N * h).reshape(-1, 3)]); o = m * n; T = []
    for i in range(m - 1):
        for j in range(n - 1):
            a, b, c, d = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j; q = [(a, b, c), (a, c, d)] if np.linalg.norm(V[a] - V[c]) <= np.linalg.norm(V[b] - V[d]) else [(a, b, d), (b, c, d)]; T += q + [(z + o, y + o, x + o) for x, y, z in q]
    rim_ = [j for j in range(n)] + [i * n + n - 1 for i in range(1, m)] + [(m - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(m - 2, 0, -1)]
    for a, b in zip(rim_, rim_[1:] + rim_[:1]): T += [(a, a + o, b + o), (a, b + o, b)]
    return Mesh(V, T)


def _inset(p, d):
    out = []
    for i in range(len(p)):
        a, b, c = np.array(p[i - 1]), np.array(p[i]), np.array(p[(i + 1) % len(p)]); e1, e2 = (b - a) / max(np.linalg.norm(b - a), 1e-9), (c - b) / max(np.linalg.norm(c - b), 1e-9); m = np.array([-e1[1] - e2[1], e1[0] + e2[0]]); out.append(tuple(b + m * 2 * d / max(m @ m, .5)))
    return out


def ngon(n, r, phase=0.0):
    """Polygon points for plate / sweep sections."""
    return [(r * math.cos(2 * math.pi * i / n + math.radians(phase)), r * math.sin(2 * math.pi * i / n + math.radians(phase))) for i in range(n)]


def star(n, r1, r2, phase=90):
    return [((r1 if i % 2 == 0 else r2) * math.cos(math.pi * i / n + math.radians(phase)), (r1 if i % 2 == 0 else r2) * math.sin(math.pi * i / n + math.radians(phase))) for i in range(2 * n)]


def gear(n, r1, r2, duty=.5):
    """Gear outline: n teeth between radii r2 and r1."""
    o = []
    for i in range(n):
        for u, r in ((0, r2), (.12, r1), (duty, r1), (duty + .12, r2)): a = 2 * math.pi * (i + u) / n; o.append((r * math.cos(a), r * math.sin(a)))
    return o


def sweep(path, r, n=6, closed=False, sec=None, ref=(1, 0, 0), flat=1.0):
    """Tube along a 3D path; r is one radius or one per point.  sec: own section [(x, y) ...] of unit size.  flat squashes the second axis."""
    P = [np.array(p, float) for p in path]; m = len(P); rs = [r] * m if np.isscalar(r) else list(r); sec = sec or ngon(n, 1, 180 / n); R = []; x = np.array(ref, float)
    for i in range(m):
        d = P[(i + 1) % m] - P[i - 1] if closed or 0 < i < m - 1 else (P[1] - P[0] if i == 0 else P[-1] - P[-2]); d = d / max(np.linalg.norm(d), 1e-9); u = x - d * (x @ d)
        if np.linalg.norm(u) < 1e-3: u = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < .9 else np.array([1.0, 0, 0])
        u = u / np.linalg.norm(u); x = u; w = np.cross(d, u); R.append([P[i]] if rs[i] < 1e-9 else [P[i] + (u * a + w * b * flat) * rs[i] for a, b in sec])
    if not closed: return loft(R)
    k = len(sec); T = []
    best = min(range(k), key=lambda s: sum(math.dist(R[-1][(i + s) % k], R[0][i]) for i in range(k)))        # untwist the join
    for i in range(m):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k; s = best if i == m - 1 else 0
            c, d = ((i + 1) % m) * k + (j + 1 - s) % k, ((i + 1) % m) * k + (j - s) % k; T += [(a, b, c), (a, c, d)]
    return Mesh([p for q in R for p in q], T)


def ring(c, R1, r, axis=(0, 0, 1), n=12, m=5, squash=1.0):
    """Hoop of radius R1 and thickness r round an axis."""
    M = frame(axis); return sweep([np.asarray(c, float) + M @ (R1 * math.cos(2 * math.pi * i / n), R1 * squash * math.sin(2 * math.pi * i / n), 0) for i in range(n)], r, m, True, ref=axis)


def spring(a, b, R1, r, turns=5, per=8, m=4):
    """Coil spring from a to b.  About turns * per * m * 2 triangles."""
    a, b = np.asarray(a, float), np.asarray(b, float); M = frame(b - a); N = int(turns * per); return sweep([a + (b - a) * i / N + M @ (R1 * math.cos(2 * math.pi * i / per), R1 * math.sin(2 * math.pi * i / per), 0) for i in range(N + 1)], r, m, ref=b - a)


def bellows(a, b, r1, r2, folds=5, n=10):
    """Accordion neck or sleeve."""
    k = 2 * folds; return lathe(a, b, [(i / k, r1 if i % 2 else r2) for i in range(k + 1)], n)


def wheel(c, r, w, axis=(1, 0, 0), n=16, spokes=6, rim=.18, hub=.28):
    """Solid wheel with a raised rim, spokes and hub.  Turn it about `axis`."""
    A = np.asarray(axis, float); A = A / np.linalg.norm(A); c = np.asarray(c, float); M = frame(A); t = r * rim
    out = _band(c, A, r, r - t, w, n) + rod(c - A * w * .62, c + A * w * .62, r * hub, n=max(6, n // 2), ch=w * .1)
    for i in range(spokes): d = M @ (math.cos(2 * math.pi * i / spokes), math.sin(2 * math.pi * i / spokes), 0); out = out + rod(c + d * r * hub * .8, c + d * (r - t * .6), w * .30, w * .22, 5)
    return out


def _band(c, A, r1, r2, w, n):
    M = frame(A); g = [[c + A * h + M @ (q * math.cos(2 * math.pi * i / n), q * math.sin(2 * math.pi * i / n), 0) for i in range(n)] for h, q in ((-w / 2, r2), (-w / 2, r1), (w / 2, r1), (w / 2, r2))]; T = []
    for k in range(4):
        for i in range(n): a, b, e, d = k * n + i, k * n + (i + 1) % n, ((k + 1) % 4) * n + (i + 1) % n, ((k + 1) % 4) * n + i; T += [(a, b, e), (a, e, d)]
    return Mesh([p for q in g for p in q], T)


def link(c, along, side, L=.20, W=.12, r=.045, nu=8, nv=3, gap=0):
    """Chain link; gap > 0 (radians) leaves it snapped open."""
    c = np.asarray(c, F); a = unit(np.asarray(along, F)); s = np.asarray(side, F); s = unit(s - a * (s @ a)); n = np.cross(a, s); V, T = [], []
    ang = np.linspace(0, 2 * np.pi, nu, endpoint=False) if not gap else np.linspace(gap / 2, 2 * np.pi - gap / 2, nu)
    for u in ang:
        p = c + a * np.cos(u) * L + s * np.sin(u) * W; o = unit(a * np.cos(u) / L + s * np.sin(u) / W)
        for w in np.linspace(0, 2 * np.pi, nv, endpoint=False): V.append(p + o * np.cos(w) * r + n * np.sin(w) * r)
    for i in range(nu if not gap else nu - 1):
        j = (i + 1) % nu
        for k in range(nv): q = (k + 1) % nv; A, B, C, D = i * nv + k, j * nv + k, j * nv + q, i * nv + q; T += [(A, B, C), (A, C, D)]
    if gap: e = (nu - 1) * nv; T += [(0, k, k + 1) for k in range(1, nv - 1)] + [(e, e + k + 1, e + k) for k in range(1, nv - 1)]
    return Mesh(V, T)


def chain_links(pts, L=.2, W=.12, r=.045, broken=True, **kw):
    """Chain with one link at each point, each turned a quarter from the last; the last link is snapped open."""
    pts = [np.asarray(p, F) for p in pts]; out = None
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)] if len(pts) > 1 else v(0, 0, 1); s = v(1, 0, 0) if i % 2 == 0 else np.cross(d, [1, 0, 0]); s = s if np.linalg.norm(np.cross(s, d)) > 1e-4 else v(0, 1, 0)
        out = link(p, d, s, L, W, r, gap=1.6 if broken and i == len(pts) - 1 else 0, **kw) + out
    return out


def tooth(a, b, w, d=None):
    """Four-sided tooth from gum centre a to tip b, half width w and half depth d."""
    d = w if d is None else d; a, b = v(*a), v(*b); ax = b - a; s = np.cross(ax, [0, 1, 0]); s = unit(s if np.linalg.norm(s) > 1e-4 else v(1, 0, 0)); o = unit(np.cross(s, ax)); R = []
    for c, h, e in ((a, w, d), (b, w * .22, d * .22)): R.append([c + s * h * x + o * e * y for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return loft(R)


def teeth(rows):
    """rows: [(gum xyz, tip xyz, half width, half depth) ...]"""
    return sum((tooth(*q) for q in rows), None)


def candle(c, h, r, n=7, lean=(0, 0), wick=True):
    """Candle stub: melted lip, sunken top, wick.  Put a Glow_ flame above it with flame()."""
    c = np.asarray(c, float); t = c + (lean[0], lean[1], h); m = lathe(c, t, [(0, r * 1.18), (.18, r), (.90, r), (1, r * 1.08), (.96, r * .55)], n); return m + rod(t - (0, 0, h * .06), t + (0, 0, r * .75), r * .13, r * .10, 4) if wick else m


def flame(c, h, r, n=6, lean=(0, 0)):
    """Teardrop flame standing on c."""
    c = np.asarray(c, float); return lathe(c, c + (lean[0], lean[1], h), [(0, 0), (.10, r * .62), (.32, r), (.62, r * .58), (1, 0)], n)


def drip(p, drop, r, n=6, bead=1.45, lean=(0, 0)):
    """Hanging drop of wax, slime or water as a ready mesh: neck of radius r at p, fat end `drop` studs lower.  For drips too thin to sculpt.  Its top is sunk into the surface by r."""
    p = np.asarray(p, float); b = p + (lean[0], lean[1], -drop); q = min(r * bead * 1.6 / max(drop, 1e-6), .45); return lathe(b, p + (0, 0, r), [(0, 0), (q * .28, r * bead * .78), (q * .75, r * bead), (min(q * 1.9, .8), r * .78), (.93, r * 1.05), (1, r * 1.5)], n)


def rivet(p, n, r=.06, k=5):
    """Dome-headed rivet on a surface point p with normal n."""
    p, n = np.asarray(p, float), unit(np.asarray(n, float)); return lathe(p - n * r * .4, p + n * r * .75, [(0, r), (.45, r * .9), (1, 0)], k)


def barnacle(p, n, r=.12, h=.12, k=6, seed=0):
    """Volcano-shaped shell with a sunken mouth."""
    p, n = np.asarray(p, float), unit(np.asarray(n, float)); j = np.random.default_rng(seed).uniform(.85, 1.15, 3); a = p - n * .04; return lathe(a, p + n * h * j[0], [(0, r), (1, r * .52 * j[1]), (.62, r * .28)], k, phase=j[2])


def shard(a, b, r, n=5, seed=0):
    """Crystal or icicle: uneven faceted spike from a to b."""
    q = np.random.default_rng(seed).uniform(.8, 1.2, 3); return lathe(a, b, [(0, r * .85), (.28 * q[0], r * q[1]), (1, 0)], n, phase=q[2])


def plank(a, b, w, t, up=(0, 0, 1), split=0.0, seed=0, ch=0.0):
    """Board from a to b, width w, thickness t (along `up`), with ragged ends when split > 0."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); M = frame(b - a, up); q = np.random.default_rng(seed).uniform(0, split, 6); pts = [(-w / 2, q[0]), (0, q[1]), (w / 2, q[2]), (w / 2, L - q[3]), (0, L - q[4]), (-w / 2, L - q[5])] if split > 0 else [(-w / 2, 0), (w / 2, 0), (w / 2, L), (-w / 2, L)]
    return plate(pts, t, ch=ch).at(a, M)


# ---------------------------------------------------------------- distance to a mesh
def pieces(T, n):
    """Connected-piece label of every triangle."""
    lab = np.arange(n)
    while True:
        m = lab[T].min(1); new = lab.copy()
        for c in range(3): np.minimum.at(new, T[:, c], m)
        new = new[new]
        if (new == lab).all(): return lab[T[:, 0]]
        lab = new


def _tri_dist2(P, a, b, c):
    ab, ac, bc = b - a, c - a, c - b; ap, bp, cp = P - a, P - b, P - c; n = np.cross(ab, ac); nn = max(float(n @ n), 1e-14)
    seg = lambda q, e: (lambda r: (r * r).sum(1))(q - np.clip(q @ e / max(float(e @ e), 1e-14), 0, 1)[:, None] * e)
    d = np.minimum(np.minimum(seg(ap, ab), seg(ap, ac)), seg(bp, bc)); ins = (np.cross(ab, ap) @ n >= 0) & (np.cross(bc, bp) @ n >= 0) & (np.cross(-ac, cp) @ n >= 0); h = ap @ n; return np.where(ins, h * h / nn, d)


def inside_grid(V, T, lo, vox, n):
    """Which grid nodes lie inside a closed mesh (signed crossings along x)."""
    ax = [lo[i] + vox * np.arange(n[i]) for i in range(3)]; Y, Z = np.meshgrid(ax[1] + 1.7e-4, ax[2] + 2.3e-4, indexing="ij"); cnt = np.zeros(n, np.int16)
    for a, b, c in zip(*(V[T[:, i]].astype(float) for i in range(3))):
        j0, j1 = np.searchsorted(ax[1], [min(a[1], b[1], c[1]) - vox, max(a[1], b[1], c[1]) + vox]); k0, k1 = np.searchsorted(ax[2], [min(a[2], b[2], c[2]) - vox, max(a[2], b[2], c[2]) + vox])
        y, z = Y[j0:j1, k0:k1], Z[j0:j1, k0:k1]; d = (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])
        if abs(d) < 1e-12 or not y.size: continue
        u = ((y - a[1]) * (c[2] - a[2]) - (z - a[2]) * (c[1] - a[1])) / d; w = ((b[1] - a[1]) * (z - a[2]) - (b[2] - a[2]) * (y - a[1])) / d; m = (u >= 0) & (w >= 0) & (u + w <= 1)
        if not m.any(): continue
        x = a[0] + u * (b[0] - a[0]) + w * (c[0] - a[0]); jj, kk = np.nonzero(m); ii = np.clip(np.ceil((x[m] - lo[0]) / vox).astype(int), 0, n[0] - 1); np.add.at(cnt, (ii, jj + j0, kk + k0), 1 if d > 0 else -1)
    return np.cumsum(cnt, 0) != 0


def _grid(V, T):
    """Distance grid of one connected piece: exact near the surface, interpolated from exact values further out."""
    nodes = min(5000 + 420 * len(T), 130000); lo, hi = V.min(0), V.max(0); vox = max(float(np.prod(np.maximum(hi - lo, .06)) / nodes) ** (1 / 3), .008); pad = vox * 6; lo = lo - pad; r = 4; nc = np.ceil((hi + pad - lo) / (vox * r)).astype(int) + 1; n = (nc - 1) * r + 1
    A, B, C = (V[T[:, i]] for i in range(3)); sp = max(vox * 7, float(np.linalg.norm(hi - lo)) / 24); S = []                      # far field: nearest of many surface samples
    for a, b, c in zip(A, B, C):
        k = max(1, int(np.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / sp))); i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1)); m = i + j <= k; S.append(a + (b - a) * (i[m] / k)[:, None] + (c - a) * (j[m] / k)[:, None])
    S = np.unique(np.concatenate(S).round(2 if sp > .1 else 3), axis=0).astype(F); cp = np.stack(np.meshgrid(*[lo[i] + vox * r * np.arange(nc[i], dtype=F) for i in range(3)], indexing="ij"), -1).reshape(-1, 3).astype(F); s2 = (S * S).sum(1); far = np.empty(len(cp), F)
    for i in range(0, len(cp), 4000): q = cp[i:i + 4000]; far[i:i + 4000] = np.sqrt(np.maximum((q * q).sum(1)[:, None] + s2 - 2 * q @ S.T, 0).min(1))
    for a, b, c in zip(A, B, C):                                                                                                   # the samples only say which triangles are near: measure those
        m = (a + b + c) / 3; i = np.nonzero(length(cp - m) - max(np.linalg.norm(a - m), np.linalg.norm(b - m), np.linalg.norm(c - m)) < far)[0]
        if len(i): far[i] = np.minimum(far[i], np.sqrt(_tri_dist2(cp[i], a, b, c)))
    G = np.maximum(far, vox * .5).reshape(nc)
    for a in range(3):
        u = np.arange(n[a]) / r; i = np.minimum(u.astype(int), nc[a] - 2); t = (u - i).astype(F); sh = [1, 1, 1]; sh[a] = -1; t = t.reshape(sh); G = np.take(G, i, a) * (1 - t) + np.take(G, i + 1, a) * t
    N = np.full(n, 9e9, F); band = vox * 2.6                                                                                       # near field: exact
    for a, b, c in zip(A, B, C):
        i0 = np.maximum(np.floor((np.minimum(np.minimum(a, b), c) - band - lo) / vox).astype(int), 0); i1 = np.minimum(np.ceil((np.maximum(np.maximum(a, b), c) + band - lo) / vox).astype(int) + 1, n); I = np.stack(np.meshgrid(*[np.arange(i0[k], i1[k]) for k in range(3)], indexing="ij"), -1)
        w = I.reshape(-1, 3) * F(vox) + lo; nm = np.cross(b - a, c - a); m = np.abs((w - a) @ nm) < band * max(float(np.linalg.norm(nm)), 1e-9); d = np.full(len(w), 9e9, F)
        if m.any(): d[m] = _tri_dist2(w[m].astype(F), a, b, c)
        sl = tuple(slice(i0[k], i1[k]) for k in range(3)); N[sl] = np.minimum(N[sl], d.reshape(I.shape[:3]))
    N = np.sqrt(N); G = np.where(N < band, N, np.maximum(G, band)); return np.where(inside_grid(V, T, lo, vox, tuple(n)), -G, G).astype(F), lo.astype(F), F(vox)


CACHE = os.path.join(tempfile.gettempdir(), "mm_kit_cache")


def _trim(most=200e6):
    """Now and then: drop the oldest grids once the folder is over 200 MB."""
    if np.random.random() > .04: return
    fs = sorted((e.stat().st_mtime, e.stat().st_size, e.path) for e in os.scandir(CACHE)); total = sum(f[1] for f in fs)
    for _, size, f in fs:
        if total < most: break
        try: os.remove(f); total -= size
        except OSError: pass


def _cached_grid(V, T):
    """Grids are kept in the temp folder, so a mesh is only measured once."""
    p = os.path.join(CACHE, "m4_" + hashlib.sha1(np.round(V, 4).tobytes() + T.astype(np.int64).tobytes()).hexdigest() + ".npz")
    try:
        with np.load(p) as z: return z["G"], z["lo"], F(z["vox"])
    except Exception: pass
    g = _grid(V, T)
    try: os.makedirs(CACHE, exist_ok=True); q = "%s.%d.%d.npz" % (p, os.getpid(), threading.get_ident()); np.savez(q, G=g[0], lo=g[1], vox=g[2]); os.replace(q, p); _trim()
    except OSError: pass
    return g


def mesh_field(V, T):
    """Signed distance function of a closed triangle mesh: exact near the surface, within a few percent inside its box, a lower bound outside."""
    V = np.asarray(V, F); T = np.asarray(T); lab = pieces(T, len(V)); G = []
    for k in np.unique(lab): t = T[lab == k]; u, w = np.unique(t, return_inverse=True); G.append(_cached_grid(V[u], w.reshape(-1, 3)))
    G = [(g, lo, vox, lo + (np.array(g.shape) - 1) * vox) for g, lo, vox in G]

    def f(P):
        P = np.asarray(P, F); out = np.full(len(P), 9e9, F)
        for g, lo, vox, hi in G:
            e = length(P - np.clip(P, lo, hi)) * F(.95); m = np.nonzero(e < out)[0]
            if len(m): out[m] = np.minimum(out[m], e[m] + tri(g, lo, vox, P[m]))
        return out
    return f


def check(V, T):
    """-> list of faults: open edges, inside-out or flat pieces."""
    _, w = np.unique(np.round(V, 4), axis=0, return_inverse=True); q = w.ravel()[T]; e = np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]]), 1); _, n = np.unique(e, axis=0, return_counts=True); bad = []
    if (n != 2).any(): bad.append("%d open or shared edges" % (n != 2).sum())
    lab = pieces(T, len(V)); s = sum(_vol(V, T[lab == k]) <= 1e-9 for k in np.unique(lab)); a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    if s: bad.append("%d inside-out or empty pieces" % s)
    if (a < 1e-7).any(): bad.append("%d zero-area triangles" % (a < 1e-7).sum())
    return bad
