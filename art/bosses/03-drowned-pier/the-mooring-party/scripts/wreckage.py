"""Small hard things the sea has left on The Mooring Party: rope, kelp, barnacles, iron fittings.  Blender axes, studs."""
from kit import *
import mesh as M

PI = math.pi
A = lambda *q: np.array(q, float)


def pipe(pts, rs, n=6, cap=True):
    """Rope or pipe with softly rounded ends."""
    P = [np.asarray(p, float) for p in pts]; rs = [rs] * len(P) if np.isscalar(rs) else list(rs)
    if cap: a, b = unit(P[0] - P[1]), unit(P[-1] - P[-2]); P = [P[0] + a * rs[0] * .5] + P + [P[-1] + b * rs[-1] * .5]; rs = [rs[0] * .55] + rs + [rs[-1] * .55]
    return M.sweep(P, rs, n)


def collar(a, d, r, w, n=8, k=.8):
    """Iron band or whipping round a shaft: a point on it, its direction, radius, width."""
    d = unit(np.asarray(d, float)); a = np.asarray(a, float); return M.lathe(a - d * w / 2, a + d * w / 2, [(0, r * k), (.28, r), (.72, r), (1, r * k)], n)


def weed(p, L, w, lean=(0, 0, 0), seed=0, n=3, face=0.0):
    """One hanging blade of kelp."""
    q = np.random.default_rng(seed); p = np.asarray(p, float); a = math.radians(face); sx = A(math.cos(a), math.sin(a), 0); sy = A(-math.sin(a), math.cos(a), 0); rows = []
    for i in range(n + 1):
        t = i / n; c = p + A(lean[0] * t, lean[1] * t, -L * t) + sy * .06 * L * math.sin(3.1 * t + q.uniform(0, 6)) * min(t * 2, 1); h = w / 2 * (.65 + .75 * math.sin(PI * min(t * .9 + .1, 1))) * (1 if i < n else .25); tw = sy * math.sin(4 * t + q.uniform(0, 2)) * h * .5; rows.append([c - sx * h - tw, c + sx * h + tw])
    return M.sheet(rows, [.07] * n + [.045])


def shells(at, seed=0, k=5):
    """Barnacles: [(point, normal, radius), ...]"""
    q = np.random.default_rng(seed); return sum((M.barnacle(p, n, r, r * q.uniform(.95, 1.5), k, seed + i) for i, (p, n, r) in enumerate(at)), None)


def crust(f, lo, hi, n, seed, r=(.10, .2), where=None, gap=.3):
    """Barnacles scattered over a sculpted shape."""
    P, N = scatter(f, lo, hi, n, seed, where, gap); q = np.random.default_rng(seed + 5); return shells([(p, m, q.uniform(*r)) for p, m in zip(P, N)], seed)


def strands(path, r, base="#8b7750", dark="#241a10", wet="#3f3a2a", pitch=.62, seed=0, closed=False):
    """Paint for one rope: three laid strands that wind round the path, dark wet hollows, a few green threads."""
    Q = [np.asarray(q, float) for q in path]; Q = Q + [Q[0]] if closed else Q; a, b = np.array(Q[:-1], F), np.array(Q[1:], F); d = b - a; L = np.linalg.norm(d, axis=1); s0 = np.concatenate([[0], np.cumsum(L)[:-1]]); d = d / L[:, None]

    def paint(P, N, c):
        best = np.full(len(P), 1e9, F); s = np.zeros(len(P), F); ang = np.zeros(len(P), F)
        for i in range(len(a)):
            q = P - a[i]; t = np.clip(q @ d[i], 0, L[i]); e = q - t[:, None] * d[i]; h = np.linalg.norm(e, axis=1); m = h < best; u = np.cross(d[i], v(.13, .21, .97) if abs(d[i][2]) < .8 else v(1, .1, 0)); u = u / np.linalg.norm(u); w = np.cross(d[i], u)
            best = np.where(m, h, best); s = np.where(m, s0[i] + t, s); ang = np.where(m, np.arctan2(e @ w, e @ u), ang)
        q = (s / (pitch * r / .25) + ang / (2 * PI)) * 1.0; q = q * 3 / 1.0; f = np.abs(q - np.floor(q) - .5) * 2; fib = q * 4 + .7 * noise(P, 5, seed + 1); fib = np.abs(fib - np.floor(fib) - .5) * 2
        col = fillcol(P, base) * (.72 + .42 * fbm(P, 2.4, seed, 3))[:, None]; col = col * (.88 + .20 * step(.15, .8, fib))[:, None]; col = mix(col, H(dark), step(.66, .97, f) * .92); col = mix(col, H("#c9b583"), step(.34, .0, f) * .32)
        col = mix(col, H(wet), step(.52, .72, fbm(P, 1.1, seed + 7, 3)) * .55); return mix(col, H("#47552c"), step(.60, .74, fbm(P, 1.7, seed + 11, 3)) * .55)
    return paint
