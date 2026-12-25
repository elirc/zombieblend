"""Brush strokes in card: broad bent ribbons whose ends split into long slivers, painted with bristle marks that run along the stroke (plain numpy).
Blender axes, studs."""
from kit import *
from mesh import _poly_tris, Mesh

E = np.asarray
hx = lambda h: hexrgb(h)[None]
CREAM, PALE, INK, RED, DEEP = "#d9c99c", "#efe6cb", "#17130f", "#a3241b", "#4a0f0c"


def tint(P, h): return np.repeat(hx(h), len(P), 0).astype(F)
def on(d, s=.012): return np.clip(.5 - d / (2 * s), 0, 1)


def _nrm(P): P = E(P, float); c = P.mean(0); n = sum(np.cross(P[i - 1] - c, P[i] - c) for i in range(len(P))); return n / max(np.linalg.norm(n), 1e-12)


def shell(V, faces, thick):
    """Closed sheet from panels that share points.  thick: one number, or one per point.  -> mesh, whose first half of points is the front"""
    V = E(V, float); fn = [_nrm(V[list(f)]) for f in faces]; tr = []; near_ = [[] for _ in V]
    for f, n in zip(faces, fn):
        f = list(f); M = frame(n).astype(float); q = (V[f] - V[f].mean(0)) @ M[:, :2]
        for t in _poly_tris(q): t = [f[i] for i in t]; t = t if np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]) @ n > 0 else t[::-1]; tr.append(tuple(t))
        for i in f: near_[i].append(n)
    h = np.ones(len(V)) * thick / 2; O = np.zeros_like(V)
    for i, ns in enumerate(near_): m = np.mean(ns, 0); O[i] = m / max(np.linalg.norm(m), .5) * h[i]
    m = len(V); T = list(tr) + [(c + m, b + m, a + m) for a, b, c in tr]; has = {(a, b) for t in tr for a, b in zip(t, t[1:] + t[:1])}
    for a, b in sorted(has):
        if (b, a) not in has: T += [(a, a + m, b + m), (a, b + m, b)]
    return Mesh(np.concatenate([V + O, V - O]), T, False)


def smooth(keys, s):
    """Smooth curve through keys [(s, value or vector) ...], straight on beyond the ends."""
    x = E([k[0] for k in keys], float); y = E([np.atleast_1d(k[1]) for k in keys], float); n = len(x)
    if n == 1: return y[0]
    if n == 2: return y[0] + (y[1] - y[0]) * (s - x[0]) / (x[1] - x[0])
    m = np.gradient(y, x, axis=0); i = int(np.clip(np.searchsorted(x, s) - 1, 0, n - 2)); h = x[i + 1] - x[i]; u = (s - x[i]) / h
    if s <= x[0]: return y[0] + m[0] * (s - x[0])
    if s >= x[-1]: return y[-1] + m[-1] * (s - x[-1])
    return (2 * u ** 3 - 3 * u ** 2 + 1) * y[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (-2 * u ** 3 + 3 * u ** 2) * y[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1]


class Stroke:
    """path: [(x, y, z) ...] middle line, tips of the longest slivers included.  side: the direction across the stroke, one vector or one per path point.  width: half width, one or one per path point.
    arch: how far the edges bend away from the front (studs at the full width), same.  front: which way the painted side looks.
    body: (a, b) share of the length that is one whole ribbon; before a and after b it splits into slivers.  lanes: number of slivers.  long: (shortest, longest) sliver as a share of the rest of the length.  rows: panels along the whole part."""
    def __init__(self, path, side, width, front, arch=0.0, body=(0, .6), lanes=6, rows=5, long=(.45, 1), thick=.10, tip=.42, slant=.16, seed=0, bits=2, square=True, uneven=.35, mirror=False):
        P = [E(p, float) for p in path]; n = len(P); d = np.r_[0, np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])]; self.L = L = float(d[-1]); K = d / L; one = lambda q: [q] * n if np.ndim(q) == 0 else list(q)
        S = [E(side, float)] * n if np.ndim(side) == 1 else [E(q, float) for q in side]; ky = lambda v_: list(zip(K, v_)); W, A = ky(one(width)), ky(one(arch)); C, S = ky(P), ky(S); fr = E(front, float); self.front = fr; r = np.random.default_rng(seed)

        def X(s, t):
            c = smooth(C, s); g = smooth(C, s + .01) - smooth(C, s - .01); g /= np.linalg.norm(g); q = smooth(S, s); q = q - g * (q @ g); q /= np.linalg.norm(q); N = np.cross(g, q); N = N if N @ fr > 0 else -N; w = float(smooth(W, s)[0]); return c + q * w * t - N * float(smooth(A, s)[0]) * t * t, w
        self.X = X; a, b = body; e = np.linspace(-1, 1, lanes + 1); e[1:-1] += r.uniform(-uneven, uneven, lanes - 1) * (2 / lanes); V, ST, H, FA = [], [], [], []

        def p(s, t, h=1.0): x, w = X(s, t); V.append(x); ST.append((s * L, t * w)); H.append(thick * h); return len(V) - 1
        ss = np.linspace(a, b, rows + 1); grid = [[p(s, t) for t in e] for s in ss]
        for i in range(rows):
            for j in range(lanes): FA.append([grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]])
        for s0, s1, base, flip in ((b, 1.0, grid[-1], False), (a, 0.0, grid[0], True)):
            if abs(s1 - s0) < 1e-6: continue
            ls = r.uniform(long[0], long[1], lanes); ls[r.integers(lanes)] = long[1]; sl = slant * r.choice([-1, 1])
            for j in range(lanes):
                l0, r0 = base[j], base[j + 1]; c0, w0 = (e[j] + e[j + 1]) / 2, (e[j + 1] - e[j]) / 2; dr = r.uniform(-.5, .5) * w0
                for k in range(1, bits + 1):
                    u = k / bits; s = s0 + (s1 - s0) * ls[j] * u; w = w0 * (1 - (1 - tip) * u ** 1.25) * (.90 if k < bits else 1); c = c0 + dr * u; hh = 1 - .45 * u
                    if k == bits and tip * w0 < .02: q = p(s, c, hh); FA.append([l0, r0, q] if not flip else [r0, l0, q]); break
                    z = sl * r.uniform(.6, 1.4) * ls[j] * (s1 - s0) if k == bits else 0; l1, r1 = p(s - z, c - w, hh), p(s + z, c + w, hh); FA.append([l0, r0, r1, l1] if not flip else [r0, l0, l1, r1]); l0, r0 = l1, r1
        V = E(V); FA = [f if _nrm(V[f]) @ self._out(X, ST, L, f) > 0 else f[::-1] for f in FA]; self.V, self.ST, self.F = V, E(ST), FA; self.mesh = shell(V, FA, E(H))

    def _out(self, X, ST, L, f):
        s, t = E([ST[i] for i in f]).mean(0); s = s / L; w = X(s, 0)[1]; t = t / max(w, 1e-6); a = X(s + .01, t)[0] - X(s - .01, t)[0]; b = X(s, t + .02)[0] - X(s, t - .02)[0]; N = np.cross(a, b); g = X(s + .01, 0)[0] - X(s - .01, 0)[0]; q = X(s, .02)[0] - X(s, -.02)[0]; M = np.cross(g, q); return N * (1 if M @ self.front > 0 else -1)

    def where(self, P):
        """-> studs along the stroke, studs across, for points on it."""
        m = len(self.V); T = self.mesh.T; V = self.mesh.V.astype(F); A = np.concatenate([self.ST, self.ST]).astype(F); best = np.full(len(P), 9e9, F); out = np.zeros((len(P), 2), F)
        for t in T:
            a, b, c = V[t]; ab, ac = b - a, c - a; n = np.cross(ab, ac); nn = float(n @ n)
            if nn < 1e-14: continue
            w = P - a; u1 = (np.cross(w, ac) @ n) / nn; u2 = (np.cross(ab, w) @ n) / nn; k1, k2 = np.clip(u1, 0, 1), np.clip(u2, 0, 1); q = k1 + k2; q = np.maximum(q, 1); k1, k2 = k1 / q, k2 / q; e = w - k1[:, None] * ab - k2[:, None] * ac; d = (e * e).sum(1); i = d < best; best[i] = d[i]; out[i] = (A[t[0]] + k1[:, None] * (A[t[1]] - A[t[0]]) + k2[:, None] * (A[t[2]] - A[t[0]]))[i]
        return out[:, 0], out[:, 1]


# ---------------------------------------------------------------- paint
def hard(m, deg=34):
    V, T = m.V.astype(float), m.T; n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); own = {}
    for i, t in enumerate(T):
        for k in range(3): own.setdefault(tuple(sorted((int(t[k]), int(t[(k + 1) % 3])))), []).append((i, int(t[(k + 2) % 3])))
    out = []; c = math.cos(math.radians(deg))
    for (a, b), q in own.items():
        if len(q) == 2 and n[q[0][0]] @ n[q[1][0]] < c and (V[q[1][1]] - V[a]) @ n[q[0][0]] < 0: out.append((V[a], V[b]))
    return E(out, F).reshape(-1, 2, 3)


def near(P, segs, most=.4):
    d = np.full(len(P), most * most, F)
    for a, b in segs: e = b - a; w = P - a; t = np.clip(w @ e / max(float(e @ e), 1e-12), 0, 1); d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1))
    return np.sqrt(d)


def bristles(s, t, seed=0, k=1.0):
    """0..1 pattern of a dry brush: fine lines along s that wander a little and break up."""
    q = lambda a, b, i: np.stack([t * a + .35 * noise(np.stack([s * .5, t * .3, t * 0 + i], 1), 1.0, seed + i), s * b, t * 0 + 3.1 * i], 1)
    return .50 * noise(q(8 * k, .10, 1), 1.0, seed) + .30 * noise(q(19 * k, .22, 2), 1.0, seed + 1) + .20 * noise(q(3 * k, .5, 3), 1.0, seed + 2)


def brushed(st, ink=INK, paper=CREAM, load=((0, .95), (.5, .8), (1, .35)), seed=0, back=INK, rim=.035, k=1.0, edge=PALE):
    """Paint for a stroke.  load: how much ink the brush still carries along the length, 0 dry to 1 full."""
    segs = hard(st.mesh); half = len(st.V); sh = {tuple(np.round(x, 4)) for x in st.mesh.V[half:]}; Ls = st.L

    def paint(P, N, c):
        s, t = st.where(P); u = s / Ls; l = np.interp(u, [q[0] for q in load], [q[1] for q in load]).astype(F); b = bristles(s, t, seed, k); a = np.clip((l * 1.02 - .02 - _rank(b)) / .10 + .5, 0, 1); col = paper_(P, tint(P, paper), seed); wet = tint(P, ink) * (.86 + .34 * noise(np.stack([t * 5, s * .4, 0 * s], 1), 1.0, seed + 7))[:, None]
        col = mix(col, wet, a); n0 = _front(st, P); f = (N * n0).sum(1); col = mix(col, tint(P, back) * (.8 + .4 * noise(np.stack([t * 6, s * .5, 0 * s], 1), 1.0, seed + 9))[:, None], (f < -.3).astype(F))
        d = near(P, segs); return mix(col, hx(edge), on(d - rim * np.clip(2.2 * noise(P, 6, seed + 11) - .30, .12, 1.5), .014) * .92)
    return paint


def _rank(b): return np.clip((b - .30) / .40, 0, 1)                                        # the pattern spread over 0..1


def _front(st, P):
    """Front direction at points on a stroke: the normal of the nearest panel."""
    C = E([st.V[f].mean(0) for f in st.F], F); n = E([_nrm(st.V[f]) for f in st.F], F); i = np.concatenate([((P[a:a + 20000, None] - C[None]) ** 2).sum(2).argmin(1) for a in range(0, len(P), 20000)]) if len(P) else np.zeros(0, int); return n[i]


def paper_(P, col, seed=0, stain=.3): col = col * (.93 + .13 * fbm(P, 1.5, seed, 3))[:, None]; return mix(col, hx("#8d6b3a"), step(.60, .78, fbm(P, 1.2, seed + 12, 3)) * stain)


def washed(m, flow=(0, 1, 0), ink=INK, paper=CREAM, load=.7, seed=0, rim=.03, edge=PALE, k=1.0):
    """Paint for a solid piece: bristle marks along `flow`, worn edges."""
    f_ = unit(E(flow, F)); segs = hard(m, 24); A = unit(np.cross(f_, v(.2, .3, .93) if abs(f_[2]) < .8 else v(1, .1, .2))); B = np.cross(f_, A)

    def paint(P, N, c):
        s = P @ f_; t = P @ A + 1.37 * (P @ B); cap = np.abs(N @ f_) > .72; s, t = np.where(cap, P @ B, s), np.where(cap, P @ A, t); l = load(P, N) if callable(load) else load; b = bristles(s, t, seed, k); a = np.clip((l * 1.02 - .02 - _rank(b)) / .10 + .5, 0, 1); col = mix(paper_(P, tint(P, paper), seed), tint(P, ink) * (.86 + .34 * noise(P, 2.0, seed + 7))[:, None], a)
        return mix(col, hx(edge), on(near(P, segs) - rim * np.clip(2.2 * noise(P, 6, seed + 11) - .30, .12, 1.5), .014) * .9)
    return paint


def rings(R, cap=True): return mesh.loft([[tuple(p) for p in r] for r in R], cap)


def barrel(st, n=8, e=2.6):
    """Flat-sided body section: [(y, z, half width, half height[, top width share]) ...]"""
    out = []
    for q in st:
        y, z, rx, rz = q[:4]; tw = q[4] if len(q) > 4 else 1; r = []
        for i in range(n): a = 2 * math.pi * (i + .5) / n; c, s = math.cos(a), math.sin(a); x = math.copysign(abs(c) ** (2 / e), c); h = math.copysign(abs(s) ** (2 / e), s); r.append((x * rx * (tw if h > 0 else 1), y, z + h * rz))
        out.append(r)
    return rings(out)
