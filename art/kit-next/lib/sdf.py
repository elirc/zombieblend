"""Sculpting with distance functions (plain numpy, no Blender).

A shape is a function f(P): P is an (N, 3) array of points in Blender axes (1 unit = 1 stud, +Z up, the creature
faces +Y, its left is -X); it returns N distances, negative inside.  Combine shapes with smin (soft union), smax
(intersection) and sub (cut away).  Colours are (N, 3) sRGB arrays in 0..1.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")      # must come before numpy: threaded BLAS crashes on this PC when memory is short
import numpy as np

F = np.float32


def v(*a):
    return np.array(a, dtype=F)


# ---------------------------------------------------------------- combine
def smin(a, b, k=0.05):
    """Union of a and b with a soft fillet about k studs wide."""
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k=0.03):
    """Intersection with a rounded edge."""
    return -smin(-a, -b, k)


def sub(a, b, k=0.02):
    """a with b cut out of it."""
    return -smin(-a, b, k)


def union(k, *ds):
    d = ds[0]
    for e in ds[1:]: d = smin(d, e, k)
    return d


def onion(d, t):
    """Hollow skin of thickness 2t round a surface."""
    return np.abs(d) - t


def step(e0, e1, x):
    """Smooth 0..1 ramp from e0 to e1 (e0 > e1 gives a falling ramp)."""
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    if isinstance(a, np.ndarray) and a.ndim == 2 or isinstance(b, np.ndarray) and b.ndim == 2:
        t = np.asarray(t)[:, None] if np.ndim(t) == 1 else t
    return a + (b - a) * t


# ---------------------------------------------------------------- transforms
def rot(rx=0, ry=0, rz=0):
    """Rotation matrix, degrees, applied X, then Y, then Z.  Columns are the rotated axes."""
    a, b, c = np.radians([rx, ry, rz])
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return (Z @ Y @ X).astype(F)


def frame(along, front=(0, 1, 0)):
    """3x3 frame whose local +Z runs `along` and whose local +Y leans towards `front`."""
    z = np.asarray(along, float); z = z / np.linalg.norm(z); y = np.asarray(front, float); y = y - z * (y @ z)
    if np.linalg.norm(y) < 1e-3: y = np.array([0, 0, 1.0]) if abs(z[2]) < .9 else np.array([1.0, 0, 0]); y = y - z * (y @ z)
    y = y / np.linalg.norm(y); return np.stack([np.cross(y, z), y, z], 1).astype(F)


def local(P, c, R=None):
    """Points seen from a frame with origin c and rotation R."""
    q = P - np.asarray(c, F)
    return q if R is None else q @ R


def mir(P, s=1):
    """Reflect x when s is -1: write a limb for the right side and reuse it on the left."""
    return P if s > 0 else P * np.array([-1, 1, 1], F)


def sym(P):
    """Fold x so a shape written for the right side appears on both."""
    return np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1)


def polar(P, n, c=(0, 0, 0), R=None):
    """Repeat a shape n times round the local Z axis: write it near the local +X axis."""
    q = local(P, c, R); a = np.arctan2(q[:, 1], q[:, 0]); w = 2 * np.pi / n; a = (a + w / 2) % w - w / 2; r = np.hypot(q[:, 0], q[:, 1])
    return np.stack([r * np.cos(a), r * np.sin(a), q[:, 2]], 1).astype(F)


# ---------------------------------------------------------------- primitives
def length(q):
    return np.sqrt(np.einsum("ij,ij->i", q, q))


def sphere(P, c, r):
    return length(P - np.asarray(c, F)) - r


def ellipsoid(P, c, r, R=None):
    q = local(P, c, R); r = np.asarray(r, F)
    k0 = length(q / r); k1 = length(q / (r * r)) + 1e-6
    return np.where(k0 < 1e-3, -r.min(), k0 * (k0 - 1) / k1)


def capsule(P, a, b, ra, rb=None):
    """Rounded limb from a to b, radius ra to rb."""
    a, b = np.asarray(a, F), np.asarray(b, F); rb = ra if rb is None else rb; ab = b - a
    h = np.clip((P - a) @ ab / max(float(ab @ ab), 1e-9), 0, 1)
    return length(P - a - h[:, None] * ab) - (ra + (rb - ra) * h)


def chain(P, pts, rs, k=0.03):
    """Capsules through a list of points.  rs: one radius or one per point."""
    rs = [rs] * len(pts) if np.isscalar(rs) else rs; d = None
    for i in range(len(pts) - 1):
        e = capsule(P, pts[i], pts[i + 1], rs[i], rs[i + 1]); d = e if d is None else smin(d, e, k)
    return d


def spline(pts, n=4):
    """Smooth path through pts (Catmull-Rom), n steps per span."""
    p = np.asarray(pts, float); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); out = []
    for i in range(1, len(q) - 2):
        for t in np.arange(n) / n:
            a, b, c, d = q[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])


def curve(P, pts, rs, n=4, k=None, far=2.0):
    """Smoothly bent tube through pts: horns, tentacles, tails, roots, long drips.  rs: one radius or one per point; the thickness changes evenly along the way, so no joint shows.  (k is no longer needed.)
    The keyframe function with a similar name is motion.curve; asset scripts get it as `key`."""
    rs = [rs] * len(pts) if np.isscalar(rs) else rs; s = spline(pts, n).astype(F); A, D = s[:-1], s[1:] - s[:-1]; ok = (D * D).sum(1) > 1e-10; A, D = A[ok], D[ok]
    if not len(A): return sphere(P, pts[0], max(rs))
    LL = (D * D).sum(1); ln = np.sqrt(LL); S0 = np.r_[0, np.cumsum(ln)[:-1]]; S1 = np.r_[0, np.cumsum(length(s[1:] - s[:-1]))] + 1e-5 * np.arange(len(s)); pad = max(rs) + .05; lo, hi = s.min(0) - pad, s.max(0) + pad; away = length(P - np.clip(P, lo, hi)); out = (away + .05).astype(F); i = np.nonzero(away < far)[0]
    for a in range(0, len(i), 40000):
        m = i[a:a + 40000]; q = P[m][:, None, :] - A[None]; t = np.clip((q * D[None]).sum(2) / LL, 0, 1); d = np.sqrt(((q - t[..., None] * D[None]) ** 2).sum(2)); j = d.argmin(1); r = np.arange(len(m)); out[m] = d[r, j] - smooth_interp((S0[j] + t[r, j] * ln[j]).astype(F), S1[::n], np.asarray(rs, float))
    return out


def box(P, c, half, r=0.0, R=None):
    """Box with half sizes `half` and edge radius r."""
    q = np.abs(local(P, c, R)) - (np.asarray(half, F) - r)
    return length(np.maximum(q, 0)) + np.minimum(q.max(1), 0) - r


def cyl(P, a, b, rad, r=0.0, rb=None):
    """Flat-ended cylinder (or cone when rb is given) from a to b, edge rounding r."""
    a, b = np.asarray(a, F), np.asarray(b, F); ab = b - a; L = float(np.sqrt(ab @ ab)); u = ab / L; q = P - (a + b) / 2; y = q @ u
    x = length(q - y[:, None] * u); R_ = rad if rb is None else rad + (rb - rad) * np.clip(y / L + .5, 0, 1); dx, dy = x - (R_ - r), np.abs(y) - (L / 2 - r)
    return np.minimum(np.maximum(dx, dy), 0) + np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) - r


def torus(P, c, R1, r, R=None, squash=(1, 1)):
    """Ring in the local XY plane."""
    q = local(P, c, R); x = np.sqrt((q[:, 0] / squash[0]) ** 2 + (q[:, 1] / squash[1]) ** 2) - R1
    return np.sqrt(x * x + q[:, 2] ** 2) - r


def plane(P, c, n):
    """Half space on the side n points AWAY from: smax(d, plane(P, c, n)) keeps what is behind the plane."""
    n = np.asarray(n, F); return (P - np.asarray(c, F)) @ (n / np.linalg.norm(n))


def tube(P, prof, e=2.0):
    """Vertical loft.  prof rows: (z, centre x, centre y, radius x, radius y).  e > 2 is boxier.  Uncapped: end it with smax."""
    prof = np.asarray(sorted(prof), F); z = P[:, 2]; zs = prof[:, 0]; c = [smooth_interp(z, zs, prof[:, i]) for i in range(1, 5)]
    x, y = (P[:, 0] - c[0]) / c[2], (P[:, 1] - c[1]) / c[3]; k = (np.abs(x) ** e + np.abs(y) ** e + 1e-9) ** (1 / e)
    g = np.sqrt((x / c[2]) ** 2 + (y / c[3]) ** 2) / np.sqrt(x * x + y * y + 1e-9); return (k - 1) / np.maximum(g, 1e-3)


def cone_skirt(P, prof, lobes=0, depth=.1, phase=0):
    """Closed vertical body from a profile [(z, radius) ...], with optional folds (lobes round the hem, deeper towards the bottom)."""
    prof = sorted(prof); z0, z1 = prof[0][0], prof[-1][0]; z = P[:, 2]; r = smooth_interp(z, [p[0] for p in prof], [p[1] for p in prof]); q = np.hypot(P[:, 0], P[:, 1])
    if lobes: a = np.arctan2(P[:, 1], P[:, 0]); r = r * (1 + depth * np.clip((z1 - z) / (z1 - z0), 0, 1) * np.cos(lobes * a + phase + .7 * np.sin(2 * a)))
    return smax((q - r) * .85, np.maximum(z0 - z, z - z1), .06)


def poly2(q, pts):
    """Signed distance from 2D points q to a closed polygon."""
    pts = np.asarray(pts, F); d = np.full(len(q), 9e9, F); s = np.ones(len(q), F)
    for i in range(len(pts)):
        a, b = pts[i], pts[i - 1]; e = b - a; w = q - a; t = np.clip(w @ e / max(float(e @ e), 1e-9), 0, 1); r = w - t[:, None] * e; d = np.minimum(d, (r * r).sum(1))
        c1, c2, c3 = q[:, 1] >= a[1], q[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]; f = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3); s = np.where(f, -s, s)
    return s * np.sqrt(d)


def prism(P, pts, half, c=(0, 0, 0), R=None, r=.02):
    """Flat cut-out: polygon pts in the local XZ plane, `half` thick each way along local Y.  Good for signs, paper, blades, fins."""
    q = local(P, c, R); return smax(poly2(q[:, [0, 2]], pts), np.abs(q[:, 1]) - half, r)


def gem(P, c, r, n=16, seed=0, R=None):
    """Chunk with n flat cut faces inside an ellipsoid of radii r: ice, stone, folded paper."""
    rnd = np.random.default_rng(seed); N = rnd.normal(size=(n * 6, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); keep = [N[0]]      # spread the faces out
    while len(keep) < n: keep.append(N[np.argmin((N @ np.array(keep).T).max(1))])
    r = np.asarray(r, F); q = local(P, c, R); d = None
    for m in np.array(keep, F):
        h = float(np.linalg.norm(m * r)) * rnd.uniform(.80, .95); e = q @ m - h; d = e if d is None else np.maximum(d, e)
    return d


def helix(P, a, b, R1, r, turns=5, phase=0.0):
    """Coil spring from a to b."""
    a, b = np.asarray(a, F), np.asarray(b, F); L = float(np.linalg.norm(b - a)); M = frame(b - a); q = local(P, a, M); an = np.arctan2(q[:, 1], q[:, 0]) + phase; rr = np.hypot(q[:, 0], q[:, 1]); pitch = L / turns
    t = q[:, 2] / pitch - an / (2 * np.pi); t = np.clip(np.round(t), -np.ceil(turns), np.ceil(turns)); z = np.clip((t + an / (2 * np.pi)) * pitch, 0, L)
    return (np.sqrt((rr - R1) ** 2 + (q[:, 2] - z) ** 2) - r) * .8


def smooth_interp(x, xs, ys):
    """Monotone cubic interpolation, clamped at the ends."""
    xs, ys = np.asarray(xs, F), np.asarray(ys, F)
    if len(xs) == 1: return np.full_like(x, ys[0])
    h = np.diff(xs); d = np.diff(ys) / h; m = np.zeros(len(xs), F); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    xc = np.clip(x, xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, xc) - 1, 0, len(h) - 1); t = (xc - xs[i]) / h[i]; t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1]


# ---------------------------------------------------------------- noise
_T = np.random.default_rng(1307).random((64, 64, 64), dtype=F).ravel()


def noise(P, freq=1.0, seed=0):
    """Smooth random values in 0..1.  freq: features per stud (one number, or three to stretch them)."""
    q = P * np.asarray(freq, F) + np.array([seed * 7.31 + .5, seed * 3.77 + 9.2, seed * 5.13 + 4.7], F); f = np.floor(q); t = q - f; t = t * t * (3 - 2 * t); i = f.astype(np.int32)
    x0, x1 = (i[:, 0] & 63) << 12, ((i[:, 0] + 1) & 63) << 12; y0, y1 = (i[:, 1] & 63) << 6, ((i[:, 1] + 1) & 63) << 6; z0, z1 = i[:, 2] & 63, (i[:, 2] + 1) & 63; tx, ty, tz = t[:, 0], t[:, 1], t[:, 2]

    def lerpz(xy):
        a = _T.take(xy + z0); return a + (_T.take(xy + z1) - a) * tz
    a, b = lerpz(x0 + y0), lerpz(x0 + y1); a += (b - a) * ty; c, d = lerpz(x1 + y0), lerpz(x1 + y1); c += (d - c) * ty
    return a + (c - a) * tx


def fbm(P, freq=1.0, seed=0, oct=3):
    """Layered noise: blotches with finer detail."""
    f = np.asarray(freq, F); d, a, tot = 0, 1.0, 0.0
    for o in range(oct): d = d + a * noise(P, f * (2.03 ** o), seed + o * 17); tot += a; a *= 0.5
    return d / tot


def ridge(P, freq=1.0, seed=0, oct=2):
    """Thin winding lines: 1 on the line."""
    return 1 - np.abs(2 * fbm(P, freq, seed, oct) - 1)


def cells(P, freq=1.0, seed=0, jitter=.9):
    """Cell pattern -> (distance to the nearest centre, gap to the second nearest, random id 0..1).  Barnacles, scales, patches, cracks."""
    q = P * np.asarray(freq, F) + np.array([seed * 3.17, seed * 1.93, seed * 2.71], F); f = np.floor(q); t = (q - f).astype(F); i = f.astype(np.int32); d1 = np.full(len(P), 9, F); d2 = d1.copy(); cid = np.zeros(len(P), F)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            for oz in (-1, 0, 1):
                k = (((i[:, 0] + ox) & 63) << 12) + (((i[:, 1] + oy) & 63) << 6) + ((i[:, 2] + oz) & 63)
                x = ox + .5 + (_T.take(k) - .5) * jitter - t[:, 0]; y = oy + .5 + (_T.take((k + 7919) & 262143) - .5) * jitter - t[:, 1]; z = oz + .5 + (_T.take((k + 104729) & 262143) - .5) * jitter - t[:, 2]
                d = x * x + y * y + z * z; m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); cid = np.where(m, _T.take((k + 50021) & 262143), cid)
    d1, d2 = np.sqrt(d1), np.sqrt(d2); return d1, d2 - d1, cid


def lumps(P, seed=0, amp=0.03, freq=2.0):
    """Add to a distance for an uneven, hand-made surface."""
    return amp * (fbm(P, freq, seed, 2) - 0.5) * 2


# ---------------------------------------------------------------- colour
def hexrgb(h):
    if not isinstance(h, str): return np.asarray(h, F)
    h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def fillcol(P, h):
    return np.repeat(hexrgb(h)[None], len(P), 0)


# ---------------------------------------------------------------- working on a surface
def grad(f, P, h=0.004):
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], F); g = 0
    for e in k: g = g + e[None] * f(P + e * h)[:, None]
    return g / (4 * h)


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-8)


def snap(f, p, off=0.0):
    """Nearest point on the surface of f to p (off: lift above it)."""
    p = np.asarray(p, F).reshape(-1, 3); one = len(p) == 1
    for _ in range(12): g = grad(f, p, .01); p = p - g * ((f(p) - off) / np.maximum((g * g).sum(1), .3))[:, None] * .8
    return p[0] if one else p


def normal(f, p):
    return unit(grad(f, np.asarray(p, F).reshape(-1, 3), .02))[0]


def scatter(f, lo, hi, n, seed=0, where=None, gap=0.0):
    """n random points on the surface of f inside the box lo..hi -> (points, outward normals).  where(P, N) -> bool filters, gap keeps them apart."""
    rnd = np.random.default_rng(seed); lo, hi = np.asarray(lo, float), np.asarray(hi, float); P = (lo + (hi - lo) * rnd.random((max(n * 40, 800), 3))).astype(F)
    P = snap(f, P); N = unit(grad(f, P, .02)); ok = (np.abs(f(P)) < .02) & ((P > lo - .05) & (P < hi + .05)).all(1)
    if where is not None: ok &= np.asarray(where(P, N), bool)
    P, N = P[ok], N[ok]; keep = []
    for i in range(len(P)):
        if len(keep) == n: break
        if not keep or gap <= 0 or np.linalg.norm(P[keep] - P[i], axis=1).min() > gap: keep.append(i)
    return P[keep], N[keep]


def seg_sdf(segs, far=.35, k=0.0):
    """Fast distance to many tapered segments [(a, b, ra, rb) ...]; only a lower bound further than `far` away.
    k rounds the place where one run of segments meets another.  Segments that continue each other (b of one = a of the next) are never rounded: that made a bead at every joint.  For one smooth tube use curve."""
    follows = [i > 0 and bool(np.abs(np.asarray(segs[i][0], float) - np.asarray(segs[i - 1][1], float)).max() < 1e-4) for i in range(len(segs))]
    A = np.array([s[0] for s in segs], F); B = np.array([s[1] for s in segs], F); ra = np.array([s[2] for s in segs], F); rb = np.array([s[3] for s in segs], F); pad = max(ra.max(), rb.max()) + .05
    lo, hi = np.minimum(A, B).min(0) - pad, np.maximum(A, B).max(0) + pad

    def f(P):
        far_ = length(P - np.clip(P, lo, hi)); out = far_ + .05; m = far_ < far
        if m.any():
            d = None; Pm = P[m]
            run = None
            for a, b, x, y, on in zip(A, B, ra, rb, follows):
                if (a == b).all(): continue
                e = capsule(Pm, a, b, x, y)
                if on and run is not None: run = np.minimum(run, e); continue
                if run is not None: d = run if d is None else smin(d, run, k)
                run = e
            out[m] = run if d is None else smin(d, run, k)
        return out.astype(F)
    return f


def grow_lines(f, start, direction, n=6, step=.38, seed=0, branch=.45, r=.06, wander=.7):
    """Jagged branching line that hugs the surface of f: cracks, veins, roots, seams.  -> segments for seg_sdf"""
    rnd = np.random.default_rng(seed); segs = []

    def walk(p, d, n, r):
        p = snap(f, p)
        for i in range(n):
            nrm = normal(f, p); d2 = d + rnd.normal(size=3) * wander; d2 = d2 - nrm * (d2 @ nrm); d2 = d2 / max(np.linalg.norm(d2), 1e-6)
            q = snap(f, p + d2 * step * rnd.uniform(.7, 1.3)); r2 = r * (.86 if i < n - 1 else .35); segs.append((p, q, r, r2))
            if n - i > 2 and rnd.random() < branch:
                s_ = np.cross(nrm, d2) * rnd.choice([-1, 1]); walk(q, unit((d2 * .4 + s_)[None])[0], max(2, (n - i) // 2), r2 * .8)
            p, r = q, r2; d = d * .7 + d2 * .3
    walk(np.asarray(start, F), unit(np.asarray(direction, F)[None])[0], n, r); return segs


def drip_lines(f, starts, drop=1.0, r=.07, seed=0, step=.16, bead=1.5, hang=.3):
    """Runs of melted wax, slime or icicles: each starts on the surface of f, follows it downhill, then hangs free for `hang` studs and ends in a bead.
    -> segments for seg_sdf(…, k=.03).  Runs thinner than about .05 * scale break into shards when the mesh is reduced: make those with mesh.drip."""
    rnd = np.random.default_rng(seed); segs = []
    for s in np.asarray(starts, F).reshape(-1, 3):
        p = snap(f, s, r * .3); L = drop * rnd.uniform(.55, 1.25); gone = 0; r0 = r * rnd.uniform(.75, 1.25)
        while gone < L:
            nrm = normal(f, p); d = v(0, 0, -1) - nrm * -nrm[2]; m = float(np.linalg.norm(d))
            if m < .35 or nrm[2] < -.45: break                                  # underneath: let go of the surface
            q = snap(f, p + d / m * step + v(*(rnd.normal(size=3) * .02)), r * .3); segs.append((p, q, r0, r0 * .97)); p = q; r0 *= .97; gone += step
        q = p + v(0, 0, -hang * rnd.uniform(.5, 1.3)); segs.append((p, q, r0, r0 * .7)); segs.append((q, q + v(0, 0, -.02), r0 * bead * .8, r0 * bead * .8))
    return segs


# ---------------------------------------------------------------- grids
def chunked(f, P, n=200000):
    if len(P) <= n: return f(P)
    return np.concatenate([f(P[i:i + n]) for i in range(0, len(P), n)])


def bounds(f, lo, hi, st=.22):
    """Tight box round the zero surface of f inside lo..hi, found coarse to fine.  -> lo, hi or None if there is no surface"""
    lo, hi = np.asarray(lo, F), np.asarray(hi, F); h = st * 8; ax = [np.arange(lo[i] + h / 2, hi[i] + h, h, dtype=F) for i in range(3)]; C = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    while True:
        d = chunked(f, C); C = C[d < h * 1.25 + .02]
        if not len(C): return None
        if h <= st * 1.01: break
        h /= 2; o = np.array([[a, b, c] for a in (-.5, .5) for b in (-.5, .5) for c in (-.5, .5)], F) * h; C = (C[:, None] + o[None]).reshape(-1, 3)
    d = chunked(f, C); m = d < st * .9
    if not m.any(): return None
    return (C[m].min(0) - st * .7 - .05).astype(F), (C[m].max(0) + st * .7 + .05).astype(F)


def sample_grid(f, lo, hi, vox, ratio=4):
    """Distance grid, exact near the surface and interpolated elsewhere.  -> (grid, origin)"""
    lo, hi = np.asarray(lo, F), np.asarray(hi, F); cs = vox * ratio; nc = np.maximum(np.ceil((hi - lo) / cs).astype(int) + 1, 2); ax = [lo[i] + cs * np.arange(nc[i], dtype=F) for i in range(3)]
    G = chunked(f, np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3).astype(F)).reshape(nc); n = (nc - 1) * ratio + 1
    for a in range(3):
        u = np.arange(n[a]) / ratio; i = np.minimum(u.astype(int), nc[a] - 2); t = (u - i).astype(F); sh = [1, 1, 1]; sh[a] = -1; t = t.reshape(sh); G = np.take(G, i, a) * (1 - t) + np.take(G, i + 1, a) * t
    G = G.astype(F); m = np.abs(G) < cs * 1.15; I = np.argwhere(m); G[m] = chunked(f, (lo + I * vox).astype(F)); return G, lo


def tri(G, lo, vox, P):
    """Trilinear lookup, clamped outside."""
    q = (P - lo) / vox; n = np.array(G.shape); q = np.clip(q, 0, n - 1.001); i = q.astype(np.int32); t = (q - i).astype(F); g = G.ravel(); sy, sx = G.shape[2], G.shape[1] * G.shape[2]; b = i[:, 0] * sx + i[:, 1] * sy + i[:, 2]; z = t[:, 2]

    def lz(k):
        a = g.take(b + k); return a + (g.take(b + k + 1) - a) * z
    a = lz(0); a += (lz(sy) - a) * t[:, 1]; c = lz(sx); c += (lz(sx + sy) - c) * t[:, 1]; return a + (c - a) * t[:, 0]


def surface_nets(G, lo, vox):
    """Quick closed triangle mesh of a distance grid (plain numpy).  -> V, T with outward faces"""
    s = G < 0; c = np.zeros(tuple(np.array(G.shape) - 1), np.int8)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1): c += s[i:G.shape[0] - 1 + i, j:G.shape[1] - 1 + j, k:G.shape[2] - 1 + k]
    act = np.argwhere((c > 0) & (c < 8)); idx = np.full(c.shape, -1, np.int64); idx[tuple(act.T)] = np.arange(len(act)); acc = np.zeros((len(act), 3)); cnt = np.zeros(len(act))
    cor = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for a in cor:
        for ax in range(3):
            if a[ax]: continue
            b = list(a); b[ax] = 1; ga = G[tuple((act + a).T)]; gb = G[tuple((act + b).T)]; m = (ga < 0) != (gb < 0); t = ga[m] / (ga[m] - gb[m]); p = np.tile(np.array(a, float), (m.sum(), 1)); p[:, ax] += t; acc[m] += p; cnt[m] += 1
    V = lo + (act + acc / np.maximum(cnt, 1)[:, None]) * vox; T = []
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3; sl = [slice(None)] * 3; sl[ax] = slice(0, -1); sh = [slice(None)] * 3; sh[ax] = slice(1, None); e = np.argwhere(s[tuple(sl)] != s[tuple(sh)]); e = e[(e[:, u] > 0) & (e[:, w] > 0) & (e[:, u] < G.shape[u] - 1) & (e[:, w] < G.shape[w] - 1)]
        q = []
        for du, dw in ((1, 1), (0, 1), (0, 0), (1, 0)): p = e.copy(); p[:, u] -= du; p[:, w] -= dw; q.append(idx[tuple(p.T)])
        q = np.stack(q, 1); fl = ~s[tuple(e.T)]; q[fl] = q[fl][:, ::-1]; T += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    return V.astype(F), np.concatenate(T)
