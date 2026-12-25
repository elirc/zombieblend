"""Paper folding: thin creased sheets with torn edges, and the printed show bills they are folded from (plain numpy).
Blender axes, studs.  Letters are drawn here from boxes and bars; no font is used."""
from kit import *
from mesh import _poly_tris, Mesh

E = np.asarray
hx = lambda h: hexrgb(h)[None]
CREAM, PALE, BLACK, RED, DEEP = "#d9c99c", "#efe6cb", "#17130f", "#a3241b", "#5e120e"


# ---------------------------------------------------------------- sheets
def _nrm(P):
    P = E(P, float); c = P.mean(0); n = sum(np.cross(P[i - 1] - c, P[i] - c) for i in range(len(P))); return n / max(np.linalg.norm(n), 1e-12)


def shell(V, faces, thick=.055):
    """Closed thin sheet from flat panels that share creases.  V: points.  faces: lists of point numbers, all the same way round seen from the printed side."""
    V = E(V, float); fn = [_nrm(V[list(f)]) for f in faces]; tr = []; near = [[] for _ in V]
    for f, n in zip(faces, fn):
        f = list(f); M = frame(n).astype(float); q = (V[f] - V[f].mean(0)) @ M[:, :2]
        for t in _poly_tris(q): t = [f[i] for i in t]; t = t if np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]) @ n > 0 else t[::-1]; tr.append(tuple(t))
        for i in f: near[i].append(n)
    h = np.ones(len(V)) * thick / 2; O = np.zeros_like(V)
    for i, ns in enumerate(near):
        A = E(ns, float)
        if len(A): o = np.linalg.lstsq(A, np.ones(len(A)), rcond=1e-2)[0]; L = np.linalg.norm(o); O[i] = o * h[i] * (min(L, 2.2) / max(L, 1e-9))
    m = len(V); W = np.concatenate([V + O, V - O]); T = list(tr) + [(c + m, b + m, a + m) for a, b, c in tr]; has = {(a, b) for t in tr for a, b in zip(t, t[1:] + t[:1])}
    for a, b in sorted(has):
        if (b, a) not in has: T += [(a, a + m, b + m), (a, b + m, b)]
    return Mesh(W, T, False)


def torn(p, q, n=5, amp=.07, seed=0, out=None, ends=False):
    """Ragged line of points between p and q (without p and q themselves).  out: the direction the teeth point."""
    p, q = E(p, float), E(q, float); r = np.random.default_rng(seed); d = q - p; o = E(out, float) if out is not None else np.cross(d, [0, 0, 1.0]); o = o - d * (o @ d) / (d @ d); o = o / np.linalg.norm(o); L = []
    for i in range(1, n + 1):
        t = (i + r.uniform(-.28, .28)) / (n + 1); L.append(p + d * t + o * amp * ((1 if i % 2 else -.55) * r.uniform(.45, 1.2)))
    return L


class Sheet:
    """Collects points and panels, so that shared creases really share their points."""
    def __init__(self): self.V, self.F = [], []

    def p(self, *q): self.V.append(tuple(map(float, q))); return len(self.V) - 1

    def ps(self, L): return [self.p(*q) for q in L]

    def f(self, *idx):
        out = []
        for i in idx: out += list(i) if isinstance(i, (list, tuple)) else [i]
        self.F.append(out); return self

    def mesh(self, thick=.055): return shell(self.V, self.F, thick)


def rings(R, cap=True): return mesh.loft([[tuple(p) for p in r] for r in R], cap)


def kite(st):
    """Body section folded like a paper dart: valley, ridge, wide point, keel.  st: [(y, valley z, ridge x, ridge z, wide x, wide z, keel z) ...] -> rings"""
    return [[(0, y, a), (b, y, c), (d, y, e), (0, y, g), (-d, y, e), (-b, y, c)] for y, a, b, c, d, e, g in st]


# ---------------------------------------------------------------- wood type: every letter fills a box 1 high
def _box(u, v, a, b, c, d): return np.maximum(np.maximum(a - u, u - b), np.maximum(c - v, v - d))
def _bar(u, v, x0, x1, w):
    """Slanted stem from x0 at the foot to x1 at the head, w wide."""
    return np.maximum(np.abs(u - (x0 + (x1 - x0) * v)) - w / 2, np.maximum(-v, v - 1))
def _rr(u, v, a, b, c, d, r): x, y = np.abs(u - (a + b) / 2) - (b - a) / 2 + r, np.abs(v - (c + d) / 2) - (d - c) / 2 + r; return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r


S_, T_ = .21, .115                                                                        # stem and slab


def _serif(u, v, x, top=True, foot=True, w=.13):
    d = np.full(len(u), 9.0, F)
    if foot: d = np.minimum(d, _box(u, v, x - S_ / 2 - w, x + S_ / 2 + w, 0, T_))
    if top: d = np.minimum(d, _box(u, v, x - S_ / 2 - w, x + S_ / 2 + w, 1 - T_, 1))
    return np.minimum(d, _box(u, v, x - S_ / 2, x + S_ / 2, 0, 1))


def _ring2(u, v, a, b, c, d, r=.24): return np.maximum(_rr(u, v, a, b, c, d, r), -_rr(u, v, a + S_, b - S_, c + T_, d - T_, r * .45))


def glyph(ch, u, v):
    """-> distance to the letter, width."""
    m = np.minimum; M = np.maximum
    if ch == "I": return _serif(u, v, .235), .47
    if ch == "T": return m(m(_box(u, v, .245, .245 + S_, 0, 1), _box(u, v, .11, .59, 0, T_)), m(_box(u, v, 0, .70, 1 - T_, 1), m(_box(u, v, 0, .10, .74, 1), _box(u, v, .60, .70, .74, 1)))), .70
    if ch == "H": return m(m(_serif(u, v, .22), _serif(u, v, .66)), _box(u, v, .2, .7, .44, .56)), .88
    if ch == "N": return m(m(_serif(u, v, .22, w=.11), _serif(u, v, .72, foot=False, w=.11)), _bar(u, v, .76, .18, .25)), .94
    if ch == "M": return m(m(_serif(u, v, .22, w=.11), _serif(u, v, .92, w=.11)), m(M(_bar(u, v, .57, .20, .22), .12 - v), M(_bar(u, v, .57, .94, .22), .12 - v))), 1.14
    if ch == "W": return m(m(_bar(u, v, .32, .14, .20), _bar(u, v, .32, .55, .17)), m(_bar(u, v, .78, .55, .17), _bar(u, v, .78, .96, .20))), 1.10
    if ch == "A": return m(m(_bar(u, v, .10, .38, .17), _bar(u, v, .70, .42, .22)), m(_box(u, v, .2, .6, .24, .35), m(_box(u, v, 0, .27, 0, T_), _box(u, v, .50, .84, 0, T_)))), .84
    if ch == "Y": return m(m(M(_bar(u, v, .47, .10, .21), .40 - v), M(_bar(u, v, .28, .66, .17), .40 - v)), m(_box(u, v, .27, .27 + S_, 0, .5), _box(u, v, .14, .61, 0, T_))), .76
    if ch == "O": return _ring2(u, v, 0, .72, 0, 1), .72
    if ch == "D": return m(M(_ring2(u, v, -.1, .74, 0, 1), -u), _box(u, v, 0, S_ + .08, 0, 1) * 1 if False else m(M(_ring2(u, v, -.1, .74, 0, 1), .05 - u), m(_box(u, v, .07, .07 + S_, 0, 1), m(_box(u, v, 0, .4, 0, T_), _box(u, v, 0, .4, 1 - T_, 1))))), .74
    if ch == "G": return m(M(_ring2(u, v, 0, .72, 0, 1), -_box(u, v, .40, .9, .50, .70)), m(_box(u, v, .40, .76, .38, .50), _box(u, v, .72 - S_, .72, .05, .48))), .76
    if ch == "S": return m(m(M(_ring2(u, v, 0, .66, .45, 1), -_box(u, v, .33, .9, .56, .72)), M(_ring2(u, v, 0, .66, 0, .56), -_box(u, v, -.2, .33, .27, .45))), _box(u, v, .2, .46, .45, .56)), .66
    if ch == "E": return m(m(_serif(u, v, .20, w=.11), _box(u, v, .1, .62, 0, T_)), m(_box(u, v, .1, .60, 1 - T_, 1), m(_box(u, v, .2, .48, .44, .56), m(_box(u, v, .53, .62, 0, .28), _box(u, v, .51, .60, .74, 1))))), .62
    if ch == "L": return m(m(_serif(u, v, .20, w=.11), _box(u, v, .1, .62, 0, T_)), _box(u, v, .53, .62, 0, .32)), .62
    if ch == "R": return m(m(_serif(u, v, .20, w=.11), M(_ring2(u, v, -.1, .68, .42, 1, .2), .1 - u)), M(_bar(u, v, .72, .30, .22), v - .5)), .78
    if ch == "K": return m(_serif(u, v, .20, w=.11), m(M(_bar(u, v, .82, .16, .21), v - .60), M(_bar(u, v, .12, .74, .17), .40 - v))), .84
    if ch == "B": return m(m(_serif(u, v, .20, w=.11), M(_ring2(u, v, -.1, .66, .45, 1, .2), .1 - u)), M(_ring2(u, v, -.1, .70, 0, .56, .2), .1 - u)), .70
    if ch == "1": return m(_box(u, v, .14, .14 + S_, 0, 1), m(_box(u, v, 0, .49, 0, T_), M(_bar(u, v, -.55, .25, .16), .68 - v))), .49
    if ch == "3": return m(M(_ring2(u, v, 0, .64, .45, 1), -_box(u, v, -.2, .30, .30, .72)), M(_ring2(u, v, 0, .68, 0, .56), -_box(u, v, -.2, .30, .28, .8))), .68
    if ch == ".": return _box(u, v, 0, .18, 0, .18), .18
    return np.full(len(u), 9.0, F), .34


def word(u, v, text, x, y, h, wide=1.0, gap=.10, mid=False):
    """Distance in studs to a line of type; (x, y) is its lower left corner (mid=True: its lower middle), h its height, wide stretches it."""
    probe = np.zeros(1, F); ws = [glyph(c, probe, probe)[1] for c in text]; L = (sum(ws) + gap * (len(text) - 1)) * h * wide; x = x - L / 2 if mid else x; d = np.full(len(u), 9.0, F)
    for c, w in zip(text, ws):
        near = (u > x - .1) & (u < x + w * h * wide + .1) & (v > y - .1) & (v < y + h + .1)
        if near.any(): e, _ = glyph(c, (u[near] - x) / (h * wide), (v[near] - y) / h); d[near] = np.minimum(d[near], e * h * min(wide, 1))
        x += (w + gap) * h * wide
    return d


def on(d, s=.012): return np.clip(.5 - d / (2 * s), 0, 1)                                  # crisp, but smoothed over one texel


def small(u, v, x0, x1, y, h, seed=0, fill=.60):
    """A line of print too small to read: words as bars."""
    k = (u - x0) / (h * 1.9); w = noise(np.stack([np.floor(k * 1.0), 0 * k + seed * 3.7, 0 * k], 1), 1.0, seed); return np.maximum(_box(u, v, x0, x1, y, y + h), np.where(w < fill, -.02, .02) * 1.0 + .0 * u)


def star2(u, v, x, y, r, n=5, inner=.42, turn=90):
    a = np.arctan2(v - y, u - x) - np.radians(turn); q = np.hypot(u - x, v - y); s = np.pi / n; b = np.abs((a + s) % (2 * s) - s); p = np.stack([q * np.cos(b), q * np.sin(b)], 1); A, B = np.array([r, 0]), np.array([r * inner * np.cos(s), r * inner * np.sin(s)]); e = B - A; nrm = np.array([-e[1], e[0]]) / np.hypot(*e); d = (p - A) @ nrm
    return np.where(q < 1e-6, -r * inner, -d if ((np.zeros(2) - A) @ nrm) > 0 else d).astype(F)


# ---------------------------------------------------------------- paper
def paper_(P, col, seed=0, stain=.35):
    """Old stock: uneven tone, foxing."""
    col = col * (.93 + .13 * fbm(P, 1.5, seed, 3))[:, None]; return mix(col, hx("#8d6b3a"), step(.60, .78, fbm(P, 1.2, seed + 12, 3)) * stain)


def inked(P, a, seed=0, wear=.5):
    """Printing ink that did not take everywhere: small bare flecks, more where `wear` is high."""
    return a * (1 - np.clip(step(.70 - .10 * wear, .78 - .10 * wear, fbm(P, 7.0, seed + 31, 2)) * wear * 1.6, 0, 1))


def creases(col, u, v, us=(), vs=()):
    """Marks left by the first time the bill was folded: a pale line with a shadow beside it."""
    for q, L in ((u, us), (v, vs)):
        for x in L: col = mix(col, hx(PALE), on(np.abs(q - x) - .010, .012) * .55); col = mix(col, hx("#4a3a26"), on(np.abs(q - x - .026) - .008, .012) * .35)
    return col


def pasted(P, u, v, col, new, d, seed=0):
    """Pastes the print `new` over col where the outline distance d < 0, with a torn white edge and a thin shadow."""
    w = d + .075 * (fbm(P, 5.0, seed + 50, 2) - .5) + .030 * (noise(P, 17, seed + 51) - .5); col = mix(col, hx("#241b12"), on(w - .045, .03) * .55); col = mix(col, hx(PALE), on(w)); return mix(col, new, on(w + .050 + .035 * noise(P, 6, seed + 52)))


def poly2(u, v, pts):
    """Signed distance to a polygon in the picture plane."""
    p = E(pts, F); d = np.full(len(u), 9e9, F); ins = np.zeros(len(u), bool); q = np.stack([u, v], 1)
    for a, b in zip(p, np.roll(p, -1, 0)):
        e = b - a; w = q - a; t = np.clip(w @ e / (e @ e), 0, 1); d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1)); c = (a[1] > v) != (b[1] > v)
        if abs(e[1]) > 1e-9: ins ^= c & (u < e[0] * (v - a[1]) / e[1] + a[0])
    d = np.sqrt(d); return np.where(ins, -d, d)


def finish(P, N, c, col, seed=0): return col


def facing(front, back, n, rim=PALE, seed=0):
    """Paint for a sheet: `front` on the side that looks along n, `back` on the other, raw paper on the cut edge."""
    n = unit(E(n, F))

    def paint(P, N, c): t = N @ n; col = mix(back(P, N, c), front(P, N, c), (t > 0).astype(F)); return mix(col, hx(rim) * (.9 + .1 * noise(P, 9, seed))[:, None], (np.abs(t) < .22).astype(F))
    return paint


# ---------------------------------------------------------------- worn folds, measured from the real edges of the piece (the kit's edge value is too coarse for thin card)
def hard(m, deg=24):
    """Segments along the sharp edges of a mesh -> outward folds, inward folds, each (k, 2, 3)."""
    V, T = m.V.astype(float), m.T; n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); own = {}
    for i, t in enumerate(T):
        for k in range(3): own.setdefault(tuple(sorted((int(t[k]), int(t[(k + 1) % 3])))), []).append((i, int(t[(k + 2) % 3])))
    out, inn = [], []; c = math.cos(math.radians(deg))
    for (a, b), q in own.items():
        if len(q) == 2 and n[q[0][0]] @ n[q[1][0]] < c: (out if (V[q[1][1]] - V[a]) @ n[q[0][0]] < 0 else inn).append((V[a], V[b]))
    return E(out, F).reshape(-1, 2, 3), E(inn, F).reshape(-1, 2, 3)


def near(P, segs, most=.3):
    """Distance from points to the nearest of many segments."""
    d = np.full(len(P), most * most, F)
    for a, b in segs: e = b - a; w = P - a; t = np.clip(w @ e / max(float(e @ e), 1e-12), 0, 1); d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1))
    return np.sqrt(d)


def worn(m, paint, seed=0, amt=.85, width=.030, border=None, inside=.085):
    """Paint for the piece m with its folds rubbed white and its inner folds dark.  border: colour of a printed line that runs along the edges, `inside` studs from them."""
    out, inn = hard(m)

    def f(P, N, c):
        col = paint(P, N, c); d = near(P, out) if len(out) else np.full(len(P), 9.0, F); r = noise(P, 8, seed + 71)
        if border: col = mix(col, hx(border), inked(P, on(np.abs(d - inside) - .016), seed + 5, .3))
        col = mix(col, hx(PALE), on(d - width * np.clip(2.1 * r - .35, 0, 1.4), .014) * amt)
        return mix(col, hx("#120e0a"), on(near(P, inn) - .016, .014) * .8) if len(inn) else col
    f.lit = getattr(paint, "lit", 0); return f


def dots(u, v, pitch, size):
    """Halftone screen at 45 degrees.  size 0..1: how much ink."""
    a, b = (u + v) / (pitch * 1.414), (u - v) / (pitch * 1.414); x, y = (a % 1) - .5, (b % 1) - .5; return (np.hypot(x, y) - .74 * np.sqrt(np.clip(size, 0, 1))) * pitch * 1.414


def wheel_(u, v, x, y, r, n=10):
    """Big wheel: rim, thin spokes, cars."""
    q, a = np.hypot(u - x, v - y), np.arctan2(v - y, u - x); k = np.round(a / (2 * np.pi / n)) * 2 * np.pi / n; d = np.minimum(np.abs(q - r) - .020, np.abs(q - r * .62) - .010); d = np.minimum(d, np.maximum(np.abs(np.sin(a - k)) * q - .010, q - r)); return np.minimum(d, q - r * .15), np.hypot(u - x - r * np.cos(k), v - y - r * np.sin(k)) - r * .17
