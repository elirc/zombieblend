"""Folded paper for the Ink Show: closed low-poly folds, printed paints, two-bone arms and a paper chain that is thrown like a whip.
All places are in Blender axes (x to the creature's right, y forward, z up, studs) unless a comment says Roblox axes."""
from kit import *
import mesh as M
import motion
from rig import C_BR, axis_rot

A = lambda *a: np.array(a, float)
sn, cs, pi = np.sin, np.cos, np.pi
CREAM, PALE, BLACK, SOOT, RED, DEEP = "#e6dfcc", "#f4efe0", "#1c191a", "#302a2a", "#b0211c", "#5e1212"
Hx = lambda h: hexrgb(h)[None]


# ---------------------------------------------------------------- folds
def hull(*pts):
    """Convex paper solid through the points; every group of points in one plane becomes one facet."""
    P = np.array(pts, float); n = len(P); size = np.ptp(P, axis=0).max(); eps = 2e-4 * size + 1e-5; seen, T = set(), []
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                nr = np.cross(P[j] - P[i], P[k] - P[i]); L = np.linalg.norm(nr)
                if L < 1e-8: continue
                nr = nr / L; d = (P - P[i]) @ nr
                if d.max() > eps and d.min() < -eps: continue
                if d.max() > eps: nr = -nr
                on = [q for q in range(n) if abs(d[q]) <= eps]; key_ = frozenset(on)
                if key_ in seen: continue
                seen.add(key_); c = P[on].mean(0); u = P[on[0]] - c; u = u / np.linalg.norm(u); w = np.cross(nr, u); on.sort(key=lambda q: np.arctan2((P[q] - c) @ w, (P[q] - c) @ u))
                T += [(on[0], on[a], on[a + 1]) for a in range(1, len(on) - 1)]
    used = sorted({a for t in T for a in t}); m = {a: b for b, a in enumerate(used)}; return M.Mesh(P[used], [[m[a] for a in t] for t in T])


def blade(a, b, side, up, w, h, at=.35, under=.3):
    """Long folded spike from a to b: widest (w each side) at `at`, with a ridge h high above and a shallower one below."""
    a, b, s, u = (np.asarray(q, float) for q in (a, b, side, up)); d = unit(b - a); s = unit(s - d * (s @ d)); u = unit(u - d * (u @ d)); u = unit(u - s * (u @ s)); c = a + (b - a) * at; return hull(a, b, c + s * w, c - s * w, c + u * h, c - u * h * under)


def limb(rows, front=(0, 1, 0), n=4, phase=0.0):
    """Folded tube: rows of (centre, half width, half depth).  n=4 gives a diamond section with a crease down the front."""
    C = [np.asarray(r[0], float) for r in rows]; R = []
    for i, (c, w, d) in enumerate((np.asarray(r[0], float), r[1], r[2]) for r in rows):
        ax = unit(C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]); f = np.asarray(front, float); f = unit(f - ax * (f @ ax)); s = np.cross(f, ax); R.append([c + s * w * cs(2 * pi * (k + phase) / n) + f * d * sn(2 * pi * (k + phase) / n) for k in range(n)])
    return M.loft(R)


def rings(R, lids=True): return M.loft([[np.asarray(p, float) for p in r] for r in R], lids)


def card(pts, thick=.07):
    """Flat cut-out polygon given by its corners in space (any plane, any order round the edge)."""
    P = np.array(pts, float); c = P.mean(0); nr = sum(np.cross(P[i - 1] - c, P[i] - c) for i in range(len(P))); nr = unit(nr) * thick / 2; return M.loft([P - nr, P + nr])


def pleat(top, bottom, folds, d0, d1, out, thick=.06, steps=3, teeth=0.0, mid=None):
    """Fan fold.  top, bottom: functions u (0..1) -> point.  folds: number of zigzags.  d0, d1: how deep they are at the top and at the bottom.  out: which way the ridges point.  teeth: the valleys end that much shorter.  mid: function (u, t) -> offset, for a bent fan."""
    m = 2 * folds; out = unit(np.asarray(out, float)); rows = []
    for i in range(steps + 1):
        t = i / steps; r = []
        for j in range(m + 1):
            u = j / m; a, b = np.asarray(top(u), float), np.asarray(bottom(u), float); e = t * (1 - teeth * (j % 2 == 0)); p = a + (b - a) * e + out * (d0 + (d1 - d0) * t) * (1 if j % 2 else -1); r.append(p + (np.asarray(mid(u, e), float) if mid else 0))
        rows.append(r)
    return M.sheet(rows, thick)


def torn(a, b, down, long, n=5, jag=.5, thick=.06, seed=0, out=(0, 0, 0)):
    """A strip of paper that hangs from the line a..b in direction `down` and ends in n torn points of uneven length.  out: how far its lower half is pushed out."""
    a, b, w, o = (np.asarray(q, float) for q in (a, b, down, out)); rn = np.random.default_rng(seed + 11).random(2 * n + 1); m = 2 * n; top, mid, low = [], [], []
    for j in range(m + 1): p = a + (b - a) * j / m; e = long * (1 - jag * rn[j] * .6 if j % 2 else 1 - jag * (.55 + .45 * rn[j])); top.append(p); mid.append(p + w * long * .42 + o * .6); low.append(p + w * e + o)
    return M.sheet([top, mid, low], thick)


def shingles(place, rows, cols, size, thick=.05, seed=0):
    """Overlapping pointed paper scales.  place(u, v) -> (point, outward direction, downward direction) for u, v in 0..1; size: (width, length)."""
    g = None
    for i in range(rows):
        for j in range(cols - i % 2):
            u = (j + .5 + .5 * (i % 2)) / cols; p, o, d = (np.asarray(q, float) for q in place(u, i / max(rows - 1, 1))); o = unit(o); d = unit(d - o * (d @ o)); s = np.cross(d, o); w, l = size; q = p + o * (.05 + .012 * ((i + j) % 2)); k = d + o * .16; m = card([q - s * w * .5, q + s * w * .5, q + s * w * .46 + k * l * .60, q + k * l, q - s * w * .46 + k * l * .60], thick); g = m if g is None else g + m
    return g


def rosette(c, axis, r, folds=9, depth=.10, thick=.05, inner=.12):
    """A strip folded like a fan and closed to a disc."""
    B = np.asarray(frame(unit(np.asarray(axis, float))), float); n = 2 * folds; g = []
    for k, (rad, h) in enumerate(((inner, -thick), (r, -thick), (r, thick), (inner, thick))):
        for i in range(n): an = 2 * pi * i / n; z = (depth if i % 2 else -depth) * (1 if rad == r else .55); g.append(np.asarray(c, float) + B @ np.array([rad * cs(an) * (1.0 if i % 2 or rad != r else .93), rad * sn(an) * (1.0 if i % 2 or rad != r else .93), z + h]))
    T = []
    for k in range(4):
        for i in range(n): a, b, e, f = k * n + i, k * n + (i + 1) % n, ((k + 1) % 4) * n + (i + 1) % n, ((k + 1) % 4) * n + i; T += [(a, b, e), (a, e, f)]
    m = M.Mesh(np.array(g), T); return m if np.einsum("ij,ij->", m.V[m.T[:, 0]], np.cross(m.V[m.T[:, 1]], m.V[m.T[:, 2]])) > 0 else m.flip().flip() if False else M.Mesh(np.array(g), [t[::-1] for t in T])


def annulus(inner, outer, thick, up=(0, 0, 1)):
    """Flat ring between two equally long loops of points (a hat brim)."""
    I, O = np.array(inner, float), np.array(outer, float); n = len(I); h = np.asarray(up, float) * thick / 2; g = [I - h, O - h, O + h, I + h]; T = []
    for k in range(4):
        for i in range(n): a, b, c, d = k * n + i, k * n + (i + 1) % n, ((k + 1) % 4) * n + (i + 1) % n, ((k + 1) % 4) * n + i; T += [(a, b, c), (a, c, d)]
    return M.Mesh(np.concatenate(g), T)


def loop(p, q, side, r, w, t=.06, n=8, pinch=1.0):
    """One link of a paper chain: a strip bent into a loop round the stretch p..q.  side: the way the loop is wide; the strip itself is w broad."""
    p, q = np.asarray(p, float), np.asarray(q, float); d = unit(q - p); s = np.asarray(side, float); s = unit(s - d * (s @ d)); a = np.cross(d, s); c = (p + q) / 2; L = np.linalg.norm(q - p) / 2 + t; g = []
    for h, k in ((-w / 2, 0), (-w / 2, t), (w / 2, t), (w / 2, 0)):
        for i in range(n): an = 2 * pi * (i + .5) / n; x, y = cs(an), sn(an); f = 1 / cs(pi / n); g.append(c + d * (L - t + k) * x * f + s * (r - t + k) * y * pinch + a * h)
    T = []
    for k in range(4):
        for i in range(n): a_, b, e, f = k * n + i, k * n + (i + 1) % n, ((k + 1) % 4) * n + (i + 1) % n, ((k + 1) % 4) * n + i; T += [(a_, b, e), (a_, e, f)]
    return M.Mesh(g, T)


# ---------------------------------------------------------------- printed paper
KEY = unit(v(-.40, .55, .74))


def sharp(m, angle=13):
    """The folds and cut edges of a mesh: every edge at which it turns by more than `angle` degrees.  -> (starts, ends)"""
    w, ix = np.unique(np.round(m.V.astype(float), 4), axis=0, return_inverse=True); T = ix.ravel()[m.T]; n = np.cross(w[T[:, 1]] - w[T[:, 0]], w[T[:, 2]] - w[T[:, 0]]); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); d = {}
    for i, t in enumerate(T):
        for k in range(3): d.setdefault((min(t[k], t[k - 1]), max(t[k], t[k - 1])), []).append(i)
    e = [k for k, f in d.items() if len(f) != 2 or n[f[0]] @ n[f[1]] < np.cos(np.radians(angle))]; e = np.array(e or [(0, 0)]); return w[e[:, 0]].astype(F), w[e[:, 1]].astype(F)


def folded(paint, m, w=.045, core=PALE, fold=.95, line=0.0, seed=0):
    """Draws the folds of mesh m over a paint: the white core of the paper shows wherever it is bent or cut, now thin, now frayed.  line: a thin printed ink line that follows inside it."""
    if getattr(paint, "lit", 0) or w <= 0: return paint
    S, E = sharp(m); D = E - S; L2 = np.maximum((D * D).sum(1), 1e-9)

    def dist(P):
        out = np.full(len(P), 9, F)
        for a in range(0, len(P), 12000):
            q = P[a:a + 12000, None] - S[None]; t = np.clip((q * D[None]).sum(2) / L2, 0, 1); out[a:a + 12000] = np.sqrt(((q - t[..., None] * D[None]) ** 2).sum(2).min(1))
        return out

    def f(P, N, c):
        col = paint(P, N, c); d = dist(P); r = w * (.30 + 1.15 * noise(P, 2.6, seed + 71) + .9 * np.maximum(noise(P, 11, seed + 72) - .62, 0) * 2.6); lum = (.94 + .12 * noise(P, 9, seed + 73))[:, None]
        if line: col = mix(col, Hx(BLACK), step(w * 1.6 + line + .012, w * 1.6 + line - .012, d) * step(w * 1.6 - .01, w * 1.6 + .01, d) * .8)
        return mix(col, Hx(core) * lum, step(r + .010, r - .010, d) * fold)
    return f


def stock(base=CREAM, seed=0, tone=.17, aged=.5, core=None, fold=None):
    """Bare sheet of paper: every facet its own tone, a little stained."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.90 + .20 * fbm(P, .9, seed, 3))[:, None]; col = col * (1 + tone * (N @ KEY))[:, None]; col = mix(col, Hx("#80694a"), step(.58, .76, fbm(P, 1.3, seed + 5, 3)) * .22 * aged); return col * (.97 + .06 * noise(P, 26, seed + 2))[:, None]
    return paint


def printed(base, *ops, seed=0, worn=.5, **kw):
    """Paper with printing on it.  Each op is a function (P, N, c) -> (mask 0..1, colour).  The ink has worn off in places and never reaches the bare folds."""
    under = stock(base, seed, **kw)

    def paint(P, N, c):
        col = under(P, N, c); keep = 1 - worn * step(.60, .72, fbm(P, 2.1, seed + 31, 3)) * .85; lum = (.93 + .16 * fbm(P, 1.7, seed + 3, 2)) * (1 + .14 * (N @ KEY))
        for op in ops: m, h = op(P, N, c); own = isinstance(h, np.ndarray); col = mix(col, h if own else Hx(h) * lum[:, None], np.clip(m, 0, 1) * (1 if own else keep))
        return col
    return paint


def uv_(P, o, U, V): q = P - np.asarray(o, F); return q @ unit(np.asarray(U, F)), q @ unit(np.asarray(V, F))


def bands(o, d, w, col, duty=.5, soft=.012, fan=None):
    """Stripes across direction d, w studs apart.  fan: a point from which they spread instead of running parallel (then w is in degrees and d is the middle direction)."""
    d = unit(np.asarray(d, F)); o = np.asarray(o, F)

    def op(P, N, c): t = (P - o) @ d / w; x = np.abs((t % 1) - .5) * 2; return step(1 - duty - soft / w, 1 - duty + soft / w, x), col
    return op


def rays(o, U, V, n, col, r0=0.0, r1=99.0, turn=0.0):
    """Sunburst round o in the plane U, V."""
    def op(P, N, c): x, y = uv_(P, o, U, V); r = np.hypot(x, y); t = (np.arctan2(y, x) / (2 * pi) * n + turn) % 1; e = .012 * n / (2 * pi * np.maximum(r, .05)); return step(.25 + e, .25 - e, np.abs(t - .5)) * (r > r0) * (r < r1), col
    return op


def lozenge(o, U, V, a, b, col, soft=.03):
    """Harlequin check: diamonds a wide and b high."""
    def op(P, N, c): x, y = uv_(P, o, U, V); s = np.sin(pi * (x / a + y / b)) * np.sin(pi * (x / a - y / b)); return step(-soft * 3, soft * 3, s), col
    return op


def letters(o, U, V, rows, col, seed=0, wide=.72, x0=-99, x1=99):
    """Lines of big wood type that spell nothing.  rows: [(v of the foot of the line, height) ...]"""
    def op(P, N, c):
        x, y = uv_(P, o, U, V); m = np.zeros(len(P), F)
        for i, (v0, h) in enumerate(rows):
            w = h * wide; u = x / w + seed * 1.7 + i * 3.3; j = np.floor(u); f, g = u - j, (y - v0) / h; k = lambda s: noise(np.stack([j * .73 + s, j * 0 + i * 2.7 + seed, j * 0 + s], 1).astype(F), 1.0, 5 + s); a, b, gap = k(1), k(2), k(3)
            on = (f > .10) & (f < .90) & (g > 0) & (g < 1) & (gap > .24); mid = np.abs(f - .5) < .16
            cut = np.where(a < .40, mid & (g > .30), np.where(a < .55, mid & (np.abs(g - .5) < .32), np.where(a < .70, (f > .42) & (np.abs(g - .62) < .13), (np.abs(f - .5) > .20) & (np.abs(g - .5) < .22)))); cut = cut | ((b > .62) & (f > .5) & (g < .30) & (f < .72)); m = np.maximum(m, (on & ~cut) * 1.0)
        return m * (x > x0) * (x < x1), col
    return op


def rule(o, d, at, w, col):
    """Straight printed lines across direction d at the given distances from o."""
    d = unit(np.asarray(d, F)); at = np.atleast_1d(at)
    def op(P, N, c): t = (P - np.asarray(o, F)) @ d; return step(w * .5 + .015, w * .5 - .015, np.min([np.abs(t - a) for a in at], 0)), col
    return op


def half(o, d, col, soft=.015, jag=0.0, seed=0):
    """Everything on the side of o that d points to."""
    d = unit(np.asarray(d, F))
    def op(P, N, c): return step(-soft, soft, (P - np.asarray(o, F)) @ d + jag * (fbm(P, 5.5, seed, 3) - .5) * 2), col
    return op


def facing(d, col, at=.2):
    """Facets that look towards d: the other side of the sheet."""
    d = unit(np.asarray(d, F))
    def op(P, N, c): return step(at - .02, at + .02, N @ d), col
    return op


def ring_(o, U, V, r, w, col, side=0):
    def op(P, N, c): x, y = uv_(P, o, U, V); return step(w * .5 + .015, w * .5 - .015, np.abs(np.hypot(x, y) - r)) if side == 0 else step(r + .015, r - .015, np.hypot(x, y)), col
    return op


def star(o, U, V, r, col, n=5, turn=90, inner=.42):
    """Printed star with n points."""
    pts = np.array(mesh.star(n, r, r * inner, turn))
    def op(P, N, c): x, y = uv_(P, o, U, V); return step(.012, -.012, poly2(np.stack([x, y], 1).astype(F), pts)), col
    return op


def brush(a, b, w, col, dry=.5, seed=0, up=None, bend=0.0, start=.04, hairs=15):
    """One stroke of a wide dry brush from a to b: solid where it lands, split into hairs where it runs out."""
    a, b = np.asarray(a, F), np.asarray(b, F); L = float(np.linalg.norm(b - a)); d = (b - a) / L; s = unit(np.cross(d, np.asarray(up if up is not None else (.13, 1, .21), F)))

    def op(P, N, c):
        q = P - a; t = q @ d / L; x = (q @ s) / w + bend * (t - .5) ** 2 * 4 - bend; h = noise(np.stack([x * hairs * .5, t * 1.6 * L, x * 0 + seed], 1).astype(F), 1.0, seed); h2 = noise(np.stack([x * hairs * 1.3, t * 2.6 * L, x * 0 + seed + 3], 1).astype(F), 1.0, seed + 1); g = .62 * h + .38 * h2
        run = np.clip((t - (1 - dry)) / max(dry, 1e-3), 0, 1.4); edge_ = 1 - np.abs(x) - .22 * (noise(np.stack([t * 5 * L, x * 0, x * 0 + seed], 1).astype(F), 1.0, seed + 4) - .3); return step(-.02, .05, edge_) * step(-start - .05 * h, .0, t) * step(run * .85 - .06, run * .85 + .06, g + .06) * (t < 1.12), col
    return op


def dots(o, U, V, pitch, col, amount):
    """Halftone.  amount(P) -> 0..1, how dark it should look."""
    def op(P, N, c): x, y = uv_(P, o, U, V); a, b = (x + y) / pitch / 1.4142, (x - y) / pitch / 1.4142; r = np.hypot((a % 1) - .5, (b % 1) - .5); k = np.clip(amount(P), 0, 1) * .66; e = .02 / pitch; return step(k + e, k - e, r) * (k > .03), col
    return op


def pasted(o, U, V, poly, base, *ops, seed=0, jag=.10, edge=.055):
    """A torn piece of another bill stuck over this one: ragged white rim, its own colour and print, a thin shadow under it.  poly: corners in the plane U, V round o."""
    pts = np.array(poly, float)

    def op(P, N, c):
        x, y = uv_(P, o, U, V); d = poly2(np.stack([x, y], 1).astype(F), pts) + jag * (fbm(P, 2.4, seed + 1, 4) - .5) * 2; col = fillcol(P, base) * (.86 + .22 * fbm(P, 1.4, seed + 2, 2) + .14 * (N @ KEY))[:, None]
        for q in ops: m, h = q(P, N, c); col = mix(col, h if isinstance(h, np.ndarray) else Hx(h), m * (1 - .6 * step(.58, .7, fbm(P, 2.6, seed + 7, 2))))
        col = mix(col, Hx(PALE), step(-edge * (.5 + 1.3 * noise(P, 3.3, seed + 5)) - .012, -edge * (.5 + 1.3 * noise(P, 3.3, seed + 5)) + .012, d)); col = mix(col, Hx("#1a1210"), step(-.004, .012, d)); return step(.040, .022, d), col
    return op


def inside(op, *others):
    """An op that only prints where all the others print."""
    def f(P, N, c):
        m, h = op(P, N, c)
        for q in others: m = m * q(P, N, c)[0]
        return m, h
    return f


def flip_side(d, front, back, at=0.0):
    """Two paints, one for each side of a sheet: `back` where the surface looks towards d."""
    d = unit(np.asarray(d, F)); return blend(front, back, lambda P, N, c: step(at - .02, at + .02, N @ d))


def lit(fn):
    """A glowing print: fn(P, N, c) -> colours, shown exactly as painted."""
    fn.lit = 1.0; return fn


# ---------------------------------------------------------------- arms (after the captain's, wave 3)
class Reach:
    """Two-bone arm in Roblox axes.  (W, wrist, pole, point, palm) -> angles for shoulder, elbow, wrist.  W: world matrix of the part that carries the shoulder; pole: which way the elbow points; point: where the fingers point; palm: where the palm looks."""
    def __init__(self, rig, side, tip, palm):
        n = "Right" if side > 0 else "Left"; self.j = (n + "UpperArm", n + "LowerArm", n + "Hand"); self.S, self.E, self.W0 = (np.array(rig.j[q]["pos"], float) for q in self.j); self.u0, self.l0 = self.E - self.S, self.W0 - self.E; self.n0 = unit(np.cross(self.u0, self.l0)); self.h0 = self._frame(np.asarray(b2r(tip), float), np.asarray(b2r(palm), float))

    @staticmethod
    def _frame(d, up): d = unit(d); p = np.asarray(up, float); p = p - d * (p @ d); p = unit(p); return np.stack([d, p, np.cross(d, p)], 1)

    def __call__(self, W, wrist, pole, point, palm):
        R, T = W[:3, :3], W[:3, 3]; loc = lambda q: R.T @ (np.asarray(q, float) - T); dr = lambda q: R.T @ np.asarray(q, float); g = loc(wrist) - self.S; a, b = np.linalg.norm(self.u0), np.linalg.norm(self.l0); L = float(np.clip(np.linalg.norm(g), abs(a - b) + .05, (a + b) * .998)); g = unit(g); p = dr(pole); p = unit(p - g * (p @ g))
        ca = np.clip((a * a + L * L - b * b) / (2 * a * L), -1, 1); u = g * ca + p * np.sqrt(1 - ca * ca); E = self.S + u * a; l = unit(self.S + g * L - E); n = np.cross(u, l); n = unit(n) if np.linalg.norm(n) > 1e-5 else unit(np.cross(p, g))
        B = np.stack([u, n, np.cross(u, n)], 1); u0 = unit(self.u0); B0 = np.stack([u0, self.n0, np.cross(u0, self.n0)], 1); R1 = B @ B0.T; an = lambda x, y, m: np.degrees(np.arctan2(np.cross(x, y) @ m, x @ y)); R2 = axis_rot(self.n0, an(u, l, n) - an(u0, unit(self.l0), self.n0)); RW = R @ R1 @ R2; R3 = RW.T @ self._frame(np.asarray(point, float), palm) @ self.h0.T
        return {self.j[0]: to_euler(R1), self.j[1]: to_euler(R2), self.j[2]: to_euler(R3)}


def near(a, last):
    """The spelling of three angles that lies closest to the last one, so nothing spins between two keys."""
    c = [np.asarray(a, float), np.array([a[0] + 180, 180 - a[1], a[2] + 180], float)]; c = [q + 360 * np.round((last - q) / 360) for q in c]; return min(c, key=lambda q: np.abs(q - last).sum())


def unwind(A_, joints=None):
    for j, K in A_["joints"].items():
        if joints and j not in joints: continue
        last = np.zeros(3); out = []
        for a in K: last = near(np.array(a, float), last); out.append([round(float(x), 2) + 0.0 for x in last])
        A_["joints"][j] = out
    return A_


def turn_to(a, b):
    """Smallest rotation that takes direction a to direction b."""
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float)); c = np.cross(a, b); s = np.linalg.norm(c)
    if s < 1e-9: return np.eye(3) if a @ b > 0 else np.array(axis_rot(unit(np.cross(a, [.3, .5, .8])), 180), float)
    return np.array(axis_rot(c / s, np.degrees(np.arctan2(s, a @ b))), float)


def heading(keys):
    """keys [(t, direction[, ease]) ...] in Blender axes -> d(t): turns the short way from one direction to the next."""
    ts = [k[0] for k in keys]; D = [unit(A(*k[1])) for k in keys]; E = [k[2] if len(k) > 2 else "" for k in keys]

    def d(t):
        if t <= ts[0]: return D[0]
        if t >= ts[-1]: return D[-1]
        i = int(np.searchsorted(ts, t, "right") - 1); u = (t - ts[i]) / (ts[i + 1] - ts[i]); e = E[i + 1]; u = u ** 2 if e == "in" else 1 - (1 - u) ** 2 if e == "out" else u if e == "flat" else u * u * (3 - 2 * u); a, b = D[i], D[i + 1]; an = np.arccos(np.clip(a @ b, -1, 1)); s = np.sin(an)
        return b if s < 1e-4 else (a * np.sin((1 - u) * an) + b * np.sin(u * an)) / s
    return d


# ---------------------------------------------------------------- the chain
def laid(hook, d, L, low):
    """A chain hanging from the hook to the floor and then lying straight away in direction d (Roblox axes)."""
    p = [np.asarray(hook, float)]; d = unit(np.asarray(d, float) * [1, 0, 1])
    for k, l in enumerate(L): y = max(p[-1][1] - l * .96, low[k + 1]); h = p[-1][1] - y; p.append(np.array([p[-1][0], y, p[-1][2]]) + d * np.sqrt(max(l * l - h * h, 0)))
    return np.array(p)


def trail(rig, A_, name):
    """How the chain lies in the first frame of a finished walk: (direction of every link, orientation of every link), Roblox axes.  The other clips begin and end like this, so the game can blend into and out of the walk."""
    q = rig.chain[name]; N = q["joints"]; W = rig.solve(*motion.sample(A_, 0)); P0 = np.array([rig.j[j]["pos"] for j in N] + [b2r(q["end"])], float); R = [W[rig.j[j]["part"]][:3, :3].copy() for j in N]; return [R[k] @ unit(P0[k + 1] - P0[k]) for k in range(len(N))], R


def lash(rig, A_, name, guide=None, hz=100, it=16, start=None, rest=None, home=None):
    """Works the chain out for a finished clip.  It hangs, slides over the floor and keeps out of the body; guide(t) -> (d, w) throws it: d(k) is the direction link k should have (Blender axes), w 0..1 how firmly.
    rig.chain[name] = dict(joints, end (free end, Blender axes), r (radius of every node))
    rest: what trail() gave for the walk; the clip starts from it.  home=(t0, lag, dur): from t0 on the chain is drawn back into that place: link after link, lag seconds apart, turns from where it lies round by his right side and to the back, each in dur seconds."""
    q = rig.chain[name]; N = q["joints"]; n = len(N); P0 = np.array([rig.j[j]["pos"] for j in N] + [b2r(q["end"])], float); L = np.linalg.norm(np.diff(P0, axis=0), axis=1); D0 = np.diff(P0, axis=0) / L[:, None]; low = np.asarray(q["r"], float) + .04; T = A_["length"]; loop_ = A_["loop"]; m = max(int(round(T * hz)), 2); dt = T / m; sp = A_.get("groundSpeed", 0)
    par = rig.j[rig.j[N[0]]["parent"]]["part"]; at = [rig.solve(*motion.sample(A_, min(t, T - 1e-6))) for t in np.linspace(0, T, m + 1)]; hook = np.array([(W[par] @ np.append(P0[0], 1))[:3] for W in at]); jp = {j: np.append(rig.j[j]["pos"], 1) for j in rig.order}; pt = lambda W, j: (W[rig.j[j]["part"]] @ jp[j])[:3]
    caps = [[(pt(W, a), pt(W, b), r) for a, b, r in q["keep_out"]] for W in at]; p = P0 + (hook[0] - P0[0]) if start is None else laid(hook[0], b2r(start), L, low); rec = np.zeros((m + 1, n + 1, 3)); from_ = [None] * n
    if rest: p = np.concatenate([hook[:1], hook[0] + np.cumsum(np.array(rest[0]) * L[:, None], 0)]); p[1:, 1] = np.maximum(p[1:, 1], low[1:])
    old = p.copy(); polar = lambda d: (float(np.degrees(np.arctan2(d[0], -d[2]))), float(np.degrees(np.arcsin(np.clip(d[1], -1, 1)))))                  # heading (0 ahead, 90 his right, 180 behind) and slope
    def drawn(p, t):
        """Where the links that are on their way home should be, and how many of them there are."""
        e = [p[0].copy()]
        for k in range(n):
            u = (t - home[0] - k * home[1]) / home[2]
            if u <= 0: break
            if from_[k] is None: from_[k] = polar(unit(p[k + 1] - p[k]))
            (h0, s0), (h1, s1) = from_[k], polar(rest[0][k]); u = min(u, 1.0); u = u * u * (3 - 2 * u); h0 = h1 - (h1 - h0) % 360
            if h1 - h0 > 300: h0 += 360                                                  # it already lies there: straight back
            h, s = np.radians(h0 + (h1 - h0) * u), np.radians(s0 + (s1 - s0) * u); y = e[k] + L[k] * np.array([np.sin(h) * np.cos(s), np.sin(s), -np.cos(h) * np.cos(s)])
            if y[1] < low[k + 1]: f = np.array([np.sin(h), 0, -np.cos(h)]); g = np.clip((low[k + 1] - e[k][1]) / L[k], -1, 1); y = e[k] + (f * np.sqrt(1 - g * g) + [0, g, 0]) * L[k]
            e.append(y)
        return np.array(e)

    def push(p, cp):
        for a, b, r in cp:
            ab = b - a; u = np.clip((p[1:] - a) @ ab / max(ab @ ab, 1e-9), 0, 1); d = p[1:] - a - u[:, None] * ab; e = np.linalg.norm(d, axis=1); g = r + low[1:] * .8 - e; k = g > 0; d[:, 1] *= .4; d = d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]; p[1:][k] += d[k] * g[k, None] * .6
    for c, i in [(-1, 0)] * (0 if rest else hz * 2) + [(c, i) for c in range(3 if loop_ else 1) for i in range(m + 1)]:
        if c > 0 and i == 0: continue
        vel = np.clip(p - old, -.45, .45) * [.985, .985, .985]; g = p[:, 1] <= low + .02; vel[g] = vel[g] * [.35, 1, .35] + np.array([0, 0, sp * dt]) * .65; old = p.copy(); p = p + vel + [0, -32 * dt * dt, 0]; t = i * dt; w = 0.0
        if guide and c >= 0:
            d, w = guide(t)
            if w > 0:
                e = np.zeros_like(p); e[0] = hook[i]
                for k in range(n):
                    x = b2r(d(k)); y = e[k] + unit(x) * L[k]
                    if y[1] < low[k + 1]: h = np.clip((low[k + 1] - e[k][1]) / L[k], -1, 1); f = x * [1, 0, 1]; f = f / max(np.linalg.norm(f), 1e-6); y = e[k] + (f * np.sqrt(1 - h * h) + [0, h, 0]) * L[k]
                    e[k + 1] = y
                p = p + (e - p) * w
        if home and t > home[0]:
            p[0] = hook[i]; e = drawn(p, t); j = len(e)
            if j > 1: p[1:j] += (e[1:] - p[1:j]) * np.clip((t - home[0]) / .3, 0, 1)
        for r in range(it):
            p[0] = hook[i]
            for k in range(n): d_ = p[k + 1] - p[k]; e_ = max(np.linalg.norm(d_), 1e-9); s = 0 if k == 0 else .5; d_ = d_ * (e_ - L[k]) / e_; p[k] += d_ * s; p[k + 1] -= d_ * (1 - s)
            if r % 4 == 3 and w < .7: push(p, caps[i])
            p[1:, 1] = np.maximum(p[1:, 1], low[1:])
        if c >= 0: rec[i] = p
    if loop_: rec[0] = rec[m]
    base = lambda i: at[i][par][:3, :3]; perp = [unit(np.cross(d, [.31, .52, .79])) for d in D0]; F_ = np.zeros((m + 1, n, 3, 3)); G = [None] * n                # links roll with the one before them, but never faster than paper would
    for c in range(3 if loop_ else 1):
        for i in range(m + 1):
            R = base(i)
            for k in range(n):
                d = unit(rec[i][k + 1] - rec[i][k]); aim = turn_to(R @ D0[k], d) @ R; g = aim if G[k] is None else turn_to(G[k] @ D0[k], d) @ G[k]; u = g @ perp[k]; w = aim @ perp[k]; an = float(np.degrees(np.arctan2(np.cross(u, w) @ d, u @ w))); fast = 420.0
                if k == n - 1 and "flat" in q:                                           # the dart lies on its wings, not on its edge; either side up will do
                    f_ = float(np.clip((np.hypot(d[0], d[2]) - .15) / .4, 0, 1)); up0 = g @ b2r(q["flat"]); up1 = np.array([0, 1.0, 0]) - d * d[1]; a2 = float(np.degrees(np.arctan2(np.cross(up0, up1) @ d, up0 @ up1))) if f_ > 0 else 0; a2 = (a2 + 90) % 180 - 90; an = (0 if abs(an) > 150 else an) * (1 - f_) * .2 + a2 * f_; fast = 900.0
                if rest:                                                                 # it starts, and comes to rest, rolled the way it is in the walk
                    b_ = 1.0 if i == 0 else float(ease(i * dt, T - 1.3, T - .35))
                    if b_ > 0: z = turn_to(rest[1][k] @ D0[k], d) @ rest[1][k] @ perp[k]; a3 = float(np.degrees(np.arctan2(np.cross(u, z) @ d, u @ z))); an = an * (1 - b_) + a3 * b_
                fast = 9e9 if i == 0 and not loop_ else fast; g = axis_rot(d, float(np.clip(an, -fast * dt, fast * dt))) @ g; G[k] = np.linalg.qr(g)[0] * np.sign(np.diag(np.linalg.qr(g)[1])); F_[i, k] = G[k]; R = G[k]
    last = [np.zeros(3)] * n; out = {j: [] for j in N}
    for t in A_["times"]:
        i = min(int(round(t / dt)), m); x = min(t / dt, m); a = min(int(x), m - 1); q_ = rec[a] * (1 - x + a) + rec[a + 1] * (x - a); R = rig.solve(*motion.sample(A_, min(t, T - 1e-6)))[par][:3, :3]
        for k, j in enumerate(N): g = turn_to(F_[i, k] @ D0[k], q_[k + 1] - q_[k]) @ F_[i, k]; e = near(to_euler(R.T @ g), last[k]); last[k] = e; out[j].append([round(float(z), 2) + 0.0 for z in e]); R = g
    if loop_:
        for j, K in out.items():
            if np.abs(np.array(K[-1]) - K[0]).max() < 6: K[-1] = K[0]
    A_["joints"].update(out); return centre(A_, N)


def centre(A_, joints):
    """Whole turns are taken off, so that the angles of a clip lie round 0."""
    for j in joints: K = np.array(A_["joints"][j]); K = K - 360 * np.round((K.max(0) + K.min(0)) / 720); A_["joints"][j] = [[round(float(x), 2) + 0.0 for x in a] for a in K]
    return A_


def dense(T, must=(), step=.03):
    """Closely and evenly spaced key times; `thin` throws out the ones that are not needed."""
    g = np.linspace(0, T, int(round(T / step)) + 1); must = [m for m in must if 0 < m < T]; g = [t for t in g if all(abs(t - m) > .006 for m in must)]; return np.array(sorted(list(g) + list(must)))


def thin(rig, A_, tol=.05, keep=(), feet=.02, chain=.07, longest=.30):
    """Leaves out every key that straight lines between its neighbours replace: no point of any part may move by more than `tol` studs (feet: `feet`, the chain: `chain`)."""
    ts = np.array(A_["times"]); T = A_["length"]; soft = {j for q in getattr(rig, "chain", {}).values() for j in q["joints"]}; names = rig.order; lim = np.array([chain if n in soft else feet if n.endswith("Foot") else tol for n in names]); J = {n: np.array(A_["joints"][n], float) for n in names}; rp, rr = np.array(A_["root"]["position"], float), np.array(A_["root"]["rotation"], float)
    X = np.stack([np.concatenate([np.array(rig.j[n]["pos"], float) + np.array(o, float) * 1.2, [1]]) for n in names for o in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))]).reshape(len(names), 4, 4); part = [rig.j[n]["part"] for n in names]

    def pts(pose, root): W = rig.solve(pose, root); return np.stack([x @ W[p][:3].T for x, p in zip(X, part)])
    true = [pts({n: J[n][i] for n in names}, (rp[i], rr[i])) for i in range(len(ts))]; must = {0, len(ts) - 1} | {int(np.abs(ts - k).argmin()) for k in keep}; out = [0]; a = 0

    def fits(a, b):
        for i in sorted(range(a + 1, b), key=lambda i: abs(i - (a + b) / 2)):
            u = (ts[i] - ts[a]) / (ts[b] - ts[a]); mix_ = lambda K: K[a] * (1 - u) + K[b] * u
            if (np.linalg.norm(pts({n: mix_(J[n]) for n in names}, (mix_(rp), mix_(rr))) - true[i], axis=2).max(1) > lim).any(): return False
        return True
    while a < len(ts) - 1:
        b = a + 1
        while b + 1 < len(ts) and b not in must and ts[b + 1] - ts[a] <= longest and fits(a, b + 1): b += 1
        out.append(b); a = b
    A_["times"] = [A_["times"][i] for i in out]; A_["root"] = {k: [K[i] for i in out] for k, K in A_["root"].items()}; A_["joints"] = {n: [K[i] for i in out] for n, K in A_["joints"].items()}; return A_


def pins(put, colour, *at):
    """Small folded knots where two parts are joined, one on each side of the joint.  at: (place, size, part, part)"""
    for c, r, *parts in at:
        c = np.asarray(c, float)
        for i, p in enumerate(parts): q = r * (1 - .04 * i); put(p, hull(*[c + q * np.array(o) for o in ((1, .05, 0), (-1, 0, .05), (0, 1, 0), (.05, -1, 0), (0, 0, 1), (0, .05, -1))]), stock(colour, 90 + i), w=0)


def ticks(must, *runs):
    """Key times: the evenly spaced runs, and the moments that have to be hit exactly."""
    must = sorted(round(float(m), 4) for m in must); out = list(must)
    for t in np.concatenate(runs):
        if min(abs(t - o) for o in out) > .021: out.append(round(float(t), 4))
    return np.array(sorted(out))
