"""Signed-distance sculpting toolkit (pure numpy) shared by every zombie script.

All functions take P, an (N, 3) float32 array of points in Blender axes
(1 unit = 1 stud, +Z up, zombie faces +Y, its left is -X) and return (N,) distances,
negative inside.  Nothing in here needs Blender.
"""
import numpy as np

F = np.float32


def v(*a):
    return np.array(a, dtype=F)


# ---------------------------------------------------------------- combine
def smin(a, b, k=0.015):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k=0.015):
    return -smin(-a, -b, k)


def sub(a, b, k=0.0):
    """a minus b"""
    return -smin(-a, b, k)


def union(k, *ds):
    d = ds[0]
    for e in ds[1:]:
        d = smin(d, e, k)
    return d


def step(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    if isinstance(a, np.ndarray) and a.ndim == 2 or isinstance(b, np.ndarray) and b.ndim == 2:
        t = np.asarray(t)[:, None] if np.ndim(t) == 1 else t
    return a + (b - a) * t


# ---------------------------------------------------------------- transforms
def rot(rx=0, ry=0, rz=0):
    """Degrees.  Rotation matrix applied X, then Y, then Z (column vectors)."""
    a, b, c = np.radians([rx, ry, rz])
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return (Z @ Y @ X).astype(F)


def local(P, c, R=None):
    q = P - np.asarray(c, F)
    return q if R is None else q @ R      # (R^T q) for row vectors


# ---------------------------------------------------------------- primitives
def length(q):
    return np.sqrt(np.einsum("ij,ij->i", q, q))


def sphere(P, c, r):
    return length(P - np.asarray(c, F)) - r


def ellipsoid(P, c, r, R=None):
    q = local(P, c, R)
    r = np.asarray(r, F)
    k0 = length(q / r)
    k1 = length(q / (r * r)) + 1e-6
    return np.where(k0 < 1e-3, -r.min(), k0 * (k0 - 1) / k1)


def capsule(P, a, b, ra, rb=None):
    a, b = np.asarray(a, F), np.asarray(b, F)
    rb = ra if rb is None else rb
    ab = b - a
    h = np.clip((P - a) @ ab / (ab @ ab), 0, 1)
    return length(P - a - h[:, None] * ab) - (ra + (rb - ra) * h)


def chain(P, pts, rs, k=0.03):
    """Capsules through a list of points."""
    d = None
    for i in range(len(pts) - 1):
        e = capsule(P, pts[i], pts[i + 1], rs[i], rs[i + 1])
        d = e if d is None else smin(d, e, k)
    return d


def box(P, c, half, r=0.0, R=None):
    q = np.abs(local(P, c, R)) - (np.asarray(half, F) - r)
    return length(np.maximum(q, 0)) + np.minimum(q.max(1), 0) - r


def cyl(P, a, b, rad, r=0.0):
    """Capped cylinder from a to b, edge rounding r."""
    a, b = np.asarray(a, F), np.asarray(b, F)
    ab = b - a
    L = float(np.sqrt(ab @ ab))
    u = ab / L
    q = P - (a + b) / 2
    y = q @ u
    x = length(q - y[:, None] * u)
    dx, dy = x - (rad - r), np.abs(y) - (L / 2 - r)
    return np.minimum(np.maximum(dx, dy), 0) + np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) - r


def torus(P, c, R1, r, R=None, squash=(1, 1)):
    """Ring in the local XY plane."""
    q = local(P, c, R)
    x = np.sqrt((q[:, 0] / squash[0]) ** 2 + (q[:, 1] / squash[1]) ** 2) - R1
    return np.sqrt(x * x + q[:, 2] ** 2) - r


def tube(P, prof, e=2.0, axis_wobble=0.0):
    """Vertical loft.  prof rows: (z, cx, cy, rx, ry).  Superellipse exponent e.
    Uncapped: intersect with planes to end it."""
    prof = np.asarray(sorted(prof), F)
    z = P[:, 2]
    zs = prof[:, 0]
    c = [smooth_interp(z, zs, prof[:, i]) for i in range(1, 5)]
    x, y = (P[:, 0] - c[0]) / c[2], (P[:, 1] - c[1]) / c[3]
    k = (np.abs(x) ** e + np.abs(y) ** e + 1e-9) ** (1 / e)
    g = np.sqrt((x / c[2]) ** 2 + (y / c[3]) ** 2) / np.sqrt(x * x + y * y + 1e-9)
    return (k - 1) / np.maximum(g, 1e-3)


def smooth_interp(x, xs, ys):
    """Monotone cubic (Fritsch-Carlson style) interpolation, clamped at the ends."""
    xs, ys = np.asarray(xs, F), np.asarray(ys, F)
    if len(xs) == 1:
        return np.full_like(x, ys[0])
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros(len(xs), F)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1):
        m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    xc = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, xc) - 1, 0, len(h) - 1)
    t = (xc - xs[i]) / h[i]
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
            + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1])


# ---------------------------------------------------------------- noise
_T = np.random.default_rng(1307).random((64, 64, 64), dtype=F).ravel()      # periodic lattice


def noise(P, freq=1.0, seed=0):
    """Value noise in 0..1 (tricubic-faded lookup in a fixed random lattice)."""
    q = P * np.asarray(freq, F) + np.array([seed * 7.31 + .5, seed * 3.77 + 9.2, seed * 5.13 + 4.7], F)
    f = np.floor(q)
    t = q - f
    t = t * t * (3 - 2 * t)
    i = f.astype(np.int32)
    x0, x1 = (i[:, 0] & 63) << 12, ((i[:, 0] + 1) & 63) << 12
    y0, y1 = (i[:, 1] & 63) << 6, ((i[:, 1] + 1) & 63) << 6
    z0, z1 = i[:, 2] & 63, (i[:, 2] + 1) & 63
    tx, ty, tz = t[:, 0], t[:, 1], t[:, 2]

    def lerpz(xy):
        a = _T.take(xy + z0)
        return a + (_T.take(xy + z1) - a) * tz
    a, b = lerpz(x0 + y0), lerpz(x0 + y1)
    a += (b - a) * ty
    c, d = lerpz(x1 + y0), lerpz(x1 + y1)
    c += (d - c) * ty
    return a + (c - a) * tx


def fbm(P, freq=1.0, seed=0, oct=3):
    f = np.asarray(freq, F)
    d, a, tot = 0, 1.0, 0.0
    for o in range(oct):
        d = d + a * noise(P, f * (2.03 ** o), seed + o * 17)
        tot += a
        a *= 0.5
    return d / tot


def ridge(P, freq=1.0, seed=0, oct=2):
    """Thin ridged lines, 1 on the line."""
    return 1 - np.abs(2 * fbm(P, freq, seed, oct) - 1)


# ---------------------------------------------------------------- colour
def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def solid(P, h):
    return np.repeat(hexrgb(h)[None], len(P), 0) if isinstance(h, str) else np.repeat(np.asarray(h, F)[None], len(P), 0)


# ---------------------------------------------------------------- field helpers
def grad(f, P, h=0.004):
    """Unnormalised gradient by tetrahedron differences."""
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], F)
    g = 0
    for e in k:
        g = g + e[None] * f(P + e * h)[:, None]
    return g / (4 * h)


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-8)


def chunked(f, P, n=200000):
    if len(P) <= n:
        return f(P)
    return np.concatenate([f(P[i:i + n]) for i in range(0, len(P), n)])


def sample_grid(f, lo, hi, vox, ratio=4):
    """Distance grid, exact in a narrow band round the surface, interpolated elsewhere.
    Returns (grid nx*ny*nz, origin)."""
    lo, hi = np.asarray(lo, F), np.asarray(hi, F)
    cs = vox * ratio
    nc = np.ceil((hi - lo) / cs).astype(int) + 1
    ax = [lo[i] + cs * np.arange(nc[i], dtype=F) for i in range(3)]
    C = chunked(f, np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3).astype(F)).reshape(nc)
    n = (nc - 1) * ratio + 1
    G = C
    for a in range(3):                                   # linear upsample axis by axis
        u = np.arange(n[a]) / ratio
        i = np.minimum(u.astype(int), nc[a] - 2); t = (u - i).astype(F)
        sh = [1, 1, 1]; sh[a] = -1; t = t.reshape(sh)
        G = np.take(G, i, a) * (1 - t) + np.take(G, i + 1, a) * t
    G = G.astype(F)
    m = np.abs(G) < cs * 1.15
    I = np.argwhere(m)
    G[m] = chunked(f, (lo + I * vox).astype(F))
    return G, lo


def fill_pinches(G, vox, rounds=40):
    """Closes voxel cells whose inside corners only touch across a diagonal: those make edges shared by four faces."""
    e = -.10 * vox; n0 = 0; G = np.where(np.abs(G) < .10 * vox, np.where(G < 0, e, -e), G).astype(F)              # a value of (nearly) zero would put several mesh points on one grid node
    for _ in range(rounds):
        n = 0
        for ax in ((0, 1), (0, 2), (1, 2)):
            s = [slice(None)] * 3; lo, hi = slice(None, -1), slice(1, None); ix = lambda p, q: tuple(p if i == ax[0] else q if i == ax[1] else slice(None) for i in range(3))
            a, b, c, d = (G[ix(p, q)] < 0 for p, q in ((lo, lo), (hi, lo), (lo, hi), (hi, hi)))
            for m, fill in ((a & d & ~b & ~c, (hi, lo)), (b & c & ~a & ~d, (lo, lo))):
                k = int(m.sum()); n += k
                if k: H = G[ix(*fill)]; H[m] = e
        lo, hi = slice(None, -1), slice(1, None); C = {(i, j, k): G[(hi if i else lo, hi if j else lo, hi if k else lo)] < 0 for i in (0, 1) for j in (0, 1) for k in (0, 1)}; cnt = sum(x.astype(np.int8) for x in C.values())
        for q in ((0, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0)):                      # two opposite corners of a cube
            o = tuple(1 - x for x in q); near = (1 - q[0], q[1], q[2])
            for m, t in (((cnt == 2) & C[q] & C[o], near), ((cnt == 6) & ~C[q] & ~C[o], q)):
                k = int(m.sum()); n += k
                if k: H = G[tuple(hi if x else lo for x in t)]; H[m] = e
        n0 += n
        if not n: break
    return G, n0


def unstick(V, V0, rounds=12):
    """Snapping can push neighbours in a sharp crease on to one point: move such vertices part of the way back to where they came from."""
    V = V.copy()
    for _ in range(rounds):
        m = np.zeros(len(V), bool)
        for off in (0, .5):                                                          # two staggered grids, so near neighbours cannot hide in different cells
            _, w, c = np.unique(np.floor(V / 1e-3 + off).astype(np.int64), axis=0, return_inverse=True, return_counts=True); m |= c[w.ravel()] > 1
        if not m.any(): break
        V[m] += (V0[m] - V[m]) * .25
    return V


def tri(G, lo, vox, P):
    """Trilinear lookup, outside = clamped."""
    q = (P - lo) / vox
    n = np.array(G.shape)
    q = np.clip(q, 0, n - 1.001)
    i = q.astype(np.int32); t = (q - i).astype(F)
    g = G.ravel(); sy, sx = G.shape[2], G.shape[1] * G.shape[2]
    b = i[:, 0] * sx + i[:, 1] * sy + i[:, 2]
    z = t[:, 2]
    def lz(k):
        a = g.take(b + k); return a + (g.take(b + k + 1) - a) * z
    a = lz(0); a += (lz(sy) - a) * t[:, 1]
    c = lz(sx); c += (lz(sx + sy) - c) * t[:, 1]
    return a + (c - a) * t[:, 0]
