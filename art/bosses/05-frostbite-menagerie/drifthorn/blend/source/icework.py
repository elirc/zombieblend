"""Hard-surface pieces for the frozen bear: ice chunks, crystals, icicles and carved fur tufts (closed meshes, few triangles)."""
import numpy as np
import mesh
from mesh import Mesh
from sdf import unit, frame, scatter, snap, grad, F, rot

A = lambda *p: np.array(p, float)


def hull(P):
    """Convex hull of a few points as a closed mesh (points inside are dropped)."""
    P = np.asarray(P, float); n = len(P); c = P.mean(0); T = []
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                m = np.cross(P[j] - P[i], P[k] - P[i]); l = np.linalg.norm(m)
                if l < 1e-9: continue
                d = (P - P[i]) @ (m / l); d[[i, j, k]] = 0
                if (d <= 1e-7).all(): T.append((i, j, k))
                elif (d >= -1e-7).all(): T.append((i, k, j))
    used = sorted({q for t in T for q in t}); to = {q: a for a, q in enumerate(used)}
    return Mesh(P[used], [tuple(to[q] for q in t) for t in T])


def chunk(c, r, n=12, seed=0, R=None, z0=None):
    """A broken lump of ice: flat faces, hard corners.  r: half sizes.  z0: cut flat at this height."""
    q = np.random.default_rng(seed); i = np.arange(n) + .5; a = np.arccos(1 - 2 * i / n); b = np.pi * (1 + 5 ** .5) * i + q.uniform(0, 6.28); D = np.stack([np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)], 1)
    D = unit(D + q.normal(size=D.shape) * .16) * q.uniform(.82, 1.10, (n, 1)); P = D * A(*r) if np.ndim(r) else D * r; P = P @ (rot(*q.uniform(-180, 180, 3)) if R is None and not np.ndim(r) else np.eye(3) if R is None else np.asarray(R, float)).T + A(*c)
    if z0 is not None: P[:, 2] = np.where(P[:, 2] < z0 + .12, z0 + q.uniform(0, 1e-4, n), P[:, 2])
    return hull(P)


def crystal(a, b, r, n=5, seed=0, flat=1.0, tip=.72):
    """Long ice crystal: thick prism from a that ends in a slanted point at b."""
    q = np.random.default_rng(seed); a, b = A(*a), A(*b); M = frame(b - a, q.normal(size=3)); L = np.linalg.norm(b - a); R = []; ph = q.uniform(0, 6.28); w = q.uniform(.82, 1.18, n)
    for t, k, s in ((0, .80, 0), (.30, 1.0, 0), (tip, .74, .10)): R.append([a + (b - a) * t + M @ A(r * k * w[i] * np.cos(ph + 2 * np.pi * i / n), r * k * w[i] * flat * np.sin(ph + 2 * np.pi * i / n), s * L * np.cos(2 * np.pi * i / n)) for i in range(n)])
    return mesh.loft(R + [[b]])


def icicle(p, drop, r, lean=(0, 0), n=4, seed=0):
    """Hanging icicle: its thick end is sunk into the surface at p."""
    q = np.random.default_rng(seed).uniform(.8, 1.2, 3); p = A(*p); b = p + A(lean[0], lean[1], -drop); t = p + A(-lean[0], -lean[1], drop) / max(drop, 1e-6) * r * .8
    return mesh.lathe(b, t, [(0, 0), (.45 * q[0], r * .52 * q[1]), (.86, r), (1, r * .7)], n, phase=q[2])


def tuft(p, n, flow, L, w, d, lift=.35, bend=0.0):
    """Clump of frozen fur: a flat, pointed wedge lying along the surface, its tip standing off by lift * L.  6 triangles."""
    p, n = A(*p), unit(A(*n)); f = A(*flow); f = unit(f - n * (f @ n)); s = np.cross(n, f); o = p - n * d * .55 - f * L * .12; b = p + f * L + n * L * lift + s * bend * L
    up = unit(n * .9 + f * .45); return mesh.loft([[o - s * w - up * d * .5, o + s * w - up * d * .5, o + s * w * .55 + up * d, o - s * w * .55 + up * d], [b]])


def pelt(f, lo, hi, n, flow, L=.9, w=.32, d=.18, lift=.25, seed=0, where=None, gap=.5, vary=.35):
    """Tufts scattered over the surface of f inside a box.  flow(P) -> direction, or one direction."""
    P, N = scatter(f, lo, hi, n, seed, where, gap); q = np.random.default_rng(seed + 5); out = None
    for p, m in zip(P.astype(float), N.astype(float)):
        k = q.uniform(1 - vary, 1 + vary); g = flow(p) if callable(flow) else flow; t = tuft(p, m, g, L * k, w * k, d * k, lift * q.uniform(.5, 1.5), q.uniform(-.25, .25)); out = t + out
    return out


def fringe(f, pts, out_dir, L, w, d, flow, seed=0, lift=.3, vary=.4):
    """A row of tufts at given places (snapped on to the surface)."""
    q = np.random.default_rng(seed); r = None
    for p in pts:
        s = snap(f, p).astype(float); m = unit(grad(f, s.astype(F)[None], .02))[0].astype(float); k = q.uniform(1 - vary, 1 + vary); t = tuft(s, m, flow, L * k, w * k, d * k, lift * q.uniform(.6, 1.4), q.uniform(-.2, .2)); r = t + r
    return r


def join(ms):
    out = None
    for m in ms: out = m + out
    return out


def disc(c, ax, r, h, n=7):
    c, ax = A(*c), unit(A(*ax)); return mesh.lathe(c - ax * h, c + ax * h, [(0, r * .8), (.35, r), (.65, r), (1, r * .5)], n)


def ring_band(c, M, r0, r1, w, n=14):
    """Flat hoop round the local z axis of M: inner radius r0, outer r1, width w."""
    V, T = [], []
    for i in range(n):
        t = 2 * np.pi * i / n; e = A(np.cos(t), np.sin(t), 0)
        for r, z in ((r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)): V.append(A(*c) + M @ (e * r + A(0, 0, z)))
    for i in range(n):
        for k in range(4): a, b, d, e = i * 4 + k, i * 4 + (k + 1) % 4, ((i + 1) % n) * 4 + (k + 1) % 4, ((i + 1) % n) * 4 + k; T += [(a, e, d), (a, d, b)]
    m = Mesh(np.array(V), T); return m


def vein(f, p, d, n, step_, r, seed=0, wander=.75):
    """A jagged glowing crack that hugs the surface of f: a three-sided strip, thickest in the middle."""
    q = np.random.default_rng(seed); g = lambda p: unit(grad(f, np.asarray(p, F)[None], .03))[0].astype(float); p = snap(f, p).astype(float); d = unit(A(*d)); P = [p]
    for i in range(n): m = g(p); e = d + q.normal(size=3) * wander; e = unit(e - m * (e @ m)); p = snap(f, p + e * step_ * q.uniform(.7, 1.3)).astype(float); P.append(p)
    return mesh.sweep([a + g(a) * r * .15 for a in P], [0] + [r * (.55 + .45 * np.sin(np.pi * i / n)) for i in range(1, n)] + [0], 4)


def solid(ms):
    """Exact, fast distance to convex chunks: one function per chunk (the largest of its plane distances)."""
    out = []
    for m in ms:
        V, T = m.V.astype(float), np.asarray(m.T); n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); n = n / np.linalg.norm(n, axis=1, keepdims=True); h = (n * V[T[:, 0]]).sum(1); out.append((n.astype(F), h.astype(F)))
    return [lambda P, n=n, h=h: (P @ n.T - h).max(1) for n, h in out]


def seams(ms, wide=.9, sink=.10):
    """Light that leaks out where blocks of ice meet: a soft union fills the valleys between them, sunk a little so that nothing shows on the faces."""
    from sdf import smin
    fs = solid(ms)

    def f(P):
        d = fs[0](P)
        for g in fs[1:]: d = smin(d, g(P), wide)
        return d + sink
    return f


# ---------------------------------------------------------------- paint
def ice_paint(base="#9ccbe6", deep="#2a5f95", pale="#e6f3fa", seed=0):
    """Old thick ice: every cut face its own blue, white bruises and cracks, snow on what faces up."""
    from sdf import hexrgb, mix, step, fbm, noise, cells, v
    B, D, W = (hexrgb(x)[None] for x in (base, deep, pale))

    def paint(P, N, c):
        f = noise(N * 3.1 + 5, 1.0, seed + 1); t = np.clip(.62 * f + .34 * fbm(P, .55, seed, 3) + .16, 0, 1); col = mix(np.repeat(D, len(P), 0), B, step(.18, .62, t)); col = mix(col, W, step(.62, .86, t) * .55)
        _, gap, cid = cells(P * v(1, .8, .62), .52, seed + 7); col = col * (.84 + .30 * cid)[:, None]; col = mix(col, W, step(.050, .018, gap) * step(.30, .55, fbm(P, .8, seed + 5, 2)) * .9); col = mix(col, W, step(.60, .75, fbm(P, 1.1, seed + 9, 3)) * .30); col = mix(col, W, step(.45, .8, N[:, 2]) * step(.30, .55, fbm(P, 1.4, seed + 3, 3)) * .9)
        col = mix(col, hexrgb("#7f78cf")[None], step(.58, .80, fbm(P, .5, seed + 4, 2)) * .35); col = mix(col, D * .55, .5 * c["cav"]); return mix(col, hexrgb("#ffffff")[None], .85 * c["edge"])
    return paint


def rimed(paint, amount=.6, seed=0, low=None):
    """Hoarfrost over any paint: thick on what faces up, thin feathers on what faces the wind (forwards), none underneath.  low: more of it below this height."""
    from sdf import hexrgb, mix, step, fbm, noise

    def p(P, N, c):
        col = paint(P, N, c); n = fbm(P, 1.5, seed + 31, 4); up = step(.30, .85, N[:, 2]); wind = step(.4, 1, N[:, 1]) * .35; a = up + wind + (step(low + .8, low - .4, P[:, 2]) * .5 if low is not None else 0)
        m = step(.74 - .42 * amount, .90 - .42 * amount, n * .8 + .42 * a); shade = mix(hexrgb("#8fb0cf")[None], hexrgb("#e9f3fa")[None], step(.3, .7, fbm(P, 3.0, seed + 33, 2)))
        return mix(col, shade, np.clip(m * (.25 + .75 * np.clip(a, 0, 1)), 0, .95))
    return p
