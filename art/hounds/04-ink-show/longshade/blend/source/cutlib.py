"""Shadow-puppet card: flat outlines with real holes, straight or folded, and the black, scored and rubbed surface they are cut from (plain numpy).
Blender axes, studs.  A card lives in its own plane: a along it, b across it, c through its thickness."""
from kit import *
from mesh import Mesh

E = np.asarray
hx = lambda h: hexrgb(h)[None]
BLACK, SOOT, CREAM, PALE, RED, DEEP = "#17120f", "#2c231c", "#d8c79c", "#f0e6cb", "#a3241b", "#4d0f0b"


# ---------------------------------------------------------------- outlines
def smooth(pts, n=3, closed=True):
    """Curved outline through points (a, b).  A third entry marks a sharp corner; the curve starts afresh there."""
    P = [E(q[:2], float) for q in pts]; sharp = [len(q) > 2 for q in pts]; m = len(P); out = []
    for i in range(m if closed else m - 1):
        p1, p2 = P[i], P[(i + 1) % m]; p0 = P[i - 1] if (closed or i) and not sharp[i] else p1 * 2 - p2; p3 = P[(i + 2) % m] if (closed or i + 2 < m) and not sharp[(i + 1) % m] else p2 * 2 - p1
        k = 1 if sharp[i] and sharp[(i + 1) % m] else n
        for j in range(k): t = j / k; out.append(tuple(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)))
    return out if closed else out + [tuple(P[-1])]


def thin(pts, tol=.02):
    """Drops points that lie nearly on the line between their neighbours."""
    p = [tuple(q) for q in pts]
    while len(p) > 4:
        best = None
        for i in range(len(p)):
            a, b, c = E(p[i - 1]), E(p[i]), E(p[(i + 1) % len(p)]); e = c - a; d = abs(e[0] * (b - a)[1] - e[1] * (b - a)[0]) / max(np.hypot(*e), 1e-9)
            if best is None or d < best[0]: best = (d, i)
        if best[0] > tol: break
        p.pop(best[1])
    return p


def arc(c, r, a0, a1, n): return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def leaf(p, q, w, bend=0.0, n=3, blunt=.0):
    """Slender slot from p to q, w wide in the middle, pointed at both ends, bowed to the left by `bend`."""
    p, q = E(p, float), E(q, float); d = q - p; L = np.hypot(*d); d /= L; s = E([-d[1], d[0]]); up, dn = [], []
    for i in range(1, n): t = i / n; m = p + d * L * t + s * bend * 4 * t * (1 - t); h = w / 2 * math.sin(math.pi * t) ** .8; up.append(tuple(m + s * h)); dn.append(tuple(m - s * h))
    return [tuple(p)] + dn + [tuple(q)] + up[::-1]


def flame(p, q, w, hook=.35, n=4):
    """Drop that starts round at p and ends in a hooked tip at q."""
    p, q = E(p, float), E(q, float); d = q - p; L = np.hypot(*d); d /= L; s = E([-d[1], d[0]]); A, B = [], []
    for i in range(n): t = (i + .35) / n; m = p + d * L * t + s * hook * L * (t ** 2 - t * .35); h = w / 2 * math.sin(math.pi * min(t + .22, 1) ** .9) ** .85 if t < .78 else w / 2 * (1 - t) * 1.35; A.append(tuple(m + s * h)); B.append(tuple(m - s * h))
    return B + [tuple(p + d * L + s * hook * L * .65)] + A[::-1]


# ---------------------------------------------------------------- triangles for an outline with holes
def area(p): return .5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def _cross(p, q, r, s):
    o = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); return o(p, q, r) * o(p, q, s) < -1e-14 and o(r, s, p) * o(r, s, q) < -1e-14


def bridged(P, ring, holes):
    """One closed walk through the outline and all its holes.  ring, holes: lists of point numbers."""
    ring = list(ring); left = [list(h) for h in holes]; cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def opens(i, b):                                                                     # does the way from ring[i] to b start inside the shape?  A corner that is visited twice has two different insides
        p, a, n = P[ring[i - 1]], P[ring[i]], P[ring[(i + 1) % len(ring)]]; q = P[b]; l, r = cr(p, a, q) > 1e-12, cr(a, n, q) > 1e-12; return (l and r) if cr(p, a, n) > 0 else (l or r)
    while left:
        E_ = [(r[i - 1], r[i]) for r in [ring] + left for i in range(len(r))]; best = None
        for k, h in enumerate(left):
            for j, b in enumerate(h):
                for i, a in enumerate(ring):
                    d = math.dist(P[a], P[b])
                    if (best is None or d < best[0]) and opens(i, b) and not any(_cross(P[a], P[b], P[x], P[y]) for x, y in E_ if not {x, y} & {a, b}): best = (d, k, i, j)
        assert best, "a hole cannot be joined to its outline"; _, k, i, j = best; h = left.pop(k); ring = ring[:i + 1] + h[j:] + h[:j + 1] + ring[i:]
    return ring


def ears(P, ring):
    """Ear clipping that copes with points visited twice."""
    idx = list(ring); out = []; cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    while len(idx) > 3:
        best = None; m = len(idx)
        for i in range(m):
            a, b, c = idx[i - 1], idx[i], idx[(i + 1) % m]; A, B, C = P[a], P[b], P[c]; q = cr(A, B, C)
            if q <= 1e-9 or a == c: continue
            if any(j not in (a, b, c) and cr(A, B, P[j]) >= -1e-10 and cr(B, C, P[j]) >= -1e-10 and cr(C, A, P[j]) >= -1e-10 for j in idx): continue
            q /= math.dist(A, B) ** 2 + math.dist(B, C) ** 2 + math.dist(C, A) ** 2
            if best is None or q > best[0]: best = (q, i, (a, b, c))
        assert best, "outline crosses itself near %s" % (np.round([P[j] for j in idx[:4]], 2).tolist(),); out.append(best[2]); idx.pop(best[1])
    return out + [tuple(idx)]


def inside(q, pts):
    c = False
    for i in range(len(pts)):
        a, b = pts[i - 1], pts[i]
        if (a[1] > q[1]) != (b[1] > q[1]) and q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
    return c


class Card:
    """A flat cut-out.  outline: [(a, b)...]; holes: outlines; folds: lines a = f along which it is creased (put must then bend it).
    put(a, b, c) -> points; back(P) -> a, b.  Without put it is a flat board: o origin, u and w the directions of a and b."""
    def __init__(self, outline, holes=(), thick=.14, o=(0, 0, 0), u=(0, 1, 0), w=(0, 0, 1), folds=(), put=None, back=None, tol=.0):
        out = [tuple(map(float, q[:2])) for q in (thin(outline, tol) if tol else outline)]; out = out if area(out) > 0 else out[::-1]; self.out = out; self.holes = [([tuple(map(float, q[:2])) for q in h]) for h in holes]; self.holes = [h if area(h) < 0 else h[::-1] for h in self.holes]; self.thick = thick
        self.u, self.w = unit(E(u, float)).astype(float), E(w, float); self.w = unit(self.w - self.u * (self.w @ self.u)).astype(float); self.n = np.cross(self.u, self.w); self.o = E(o, float); self._put, self._back, self.folds = put, back, folds

    def put(self, a, b, c): return self._put(a, b, c) if self._put else self.o + np.outer(a, self.u) + np.outer(b, self.w) + np.outer(c, self.n)
    def ab(self, P):
        if self._back: return self._back(P)
        q = P - self.o.astype(F); return q @ self.u.astype(F), q @ self.w.astype(F)

    def mesh(self):
        P = []; num = {}
        def pid(q):
            k = (round(q[0], 5), round(q[1], 5))
            if k not in num: num[k] = len(P); P.append(q)
            return num[k]
        panels = [list(self.out)]
        for f in self.folds:
            new = []
            for q in panels:
                r = []
                for i in range(len(q)):
                    a, b = q[i], q[(i + 1) % len(q)]; r.append(a)
                    if (a[0] - f) * (b[0] - f) < -1e-12: t = (f - a[0]) / (b[0] - a[0]); r.append((float(f), a[1] + t * (b[1] - a[1])))
                on_ = [i for i, a in enumerate(r) if abs(a[0] - f) < 1e-9]
                if len(on_) != 2 or min(a[0] for a in r) > f - 1e-6 or max(a[0] for a in r) < f + 1e-6: new.append(q); assert len(on_) < 3, "the fold at %.2f crosses the outline more than twice" % f; continue
                i, j = on_; new += [r[i:j + 1], r[j:] + r[:i + 1]]
            panels = new
        for h in self.holes: assert all(min(q[0] for q in h) > f - 1e-9 or max(q[0] for q in h) < f + 1e-9 for f in self.folds), "the hole at %s crosses a fold" % (np.round(h[0], 2).tolist(),)
        T = []; full = 0.0
        for q in panels:
            hs = [h for h in self.holes if inside(np.mean(h, 0), q)]; ring = [pid(p) for p in q]; hh = [[pid(p) for p in h] for h in hs]; t = ears(P, bridged(P, ring, hh)); T += t; full += area(q) + sum(area(h) for h in hs)
        got = sum(area([P[i] for i in t]) for t in T); assert abs(got - full) < 1e-3 * max(full, 1) and min(area([P[i] for i in t]) for t in T) > 0, "bad triangles: %.4f instead of %.4f" % (got, full)
        Q = E(P, float); m = len(Q); h = self.thick / 2; one = np.ones(m); V = np.concatenate([self.put(Q[:, 0], Q[:, 1], one * h), self.put(Q[:, 0], Q[:, 1], -one * h)]); T3 = [t for t in T] + [(c + m, b + m, a + m) for a, b, c in T]; has = {(a, b) for t in T for a, b in zip(t, t[1:] + t[:1])}
        for a, b in sorted(has):
            if (b, a) not in has: T3 += [(a, a + m, b + m), (a, b + m, b)]
        return Mesh(V, T3)

    def rim(self, a, b):
        """Distance from the nearest cut edge, outline or hole."""
        q = np.stack([a, b], 1).astype(F); d = np.full(len(q), 9e9, F)
        for r in [self.out] + self.holes:
            r = E(r, F)
            for x, y in zip(r, np.roll(r, -1, 0)): e = y - x; w = q - x; t = np.clip(w @ e / max(float(e @ e), 1e-12), 0, 1); d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1))
        return np.sqrt(d)


def limb(p, q, side=(0, 1, 0)):
    """Frame of a flat limb from p to q: a runs along it, b towards `side`."""
    p, q = E(p, float), E(q, float); return dict(o=p, u=q - p, w=E(side, float))


# ---------------------------------------------------------------- surface
def on(d, s=.012): return np.clip(.5 - d / (2 * s), 0, 1)
def tint(P, h): return np.repeat(hx(h), len(P), 0).astype(F)


def hidecard(P, col, seed=0, dust=.5):
    """Blackened rawhide or card: uneven, dusty where it was handled."""
    col = col * (.82 + .42 * fbm(P, 1.1, seed, 3))[:, None]; s = stretched(P, (0, .5, .85), 7, .6, seed + 3); col = mix(col, hx("#4b3d31"), step(.56, .74, s) * step(.42, .66, fbm(P, .8, seed + 4, 2)) * dust * .8); return mix(col, hx("#6b5a48"), step(.70, .80, fbm(P, 2.6, seed + 6, 3)) * dust * .45)


def cut(card, base=BLACK, seed=0, line=.10, lw=.016, dots=None, ink=CREAM, edge=PALE, wear=.6, art=None, dust=.5):
    """Paint for a card: black hide, a scored line that follows every cut edge `line` studs in, a row of punched dots inside it (dots: their spacing), rubbed edges and a pale raw rim.  art(a, b, P, col, d) -> col draws more."""
    n = card.n.astype(F); C = E(card.out, F); seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); run = np.r_[0, np.cumsum(seg)]

    def along(a, b):
        q = np.stack([a, b], 1).astype(F); best = np.full(len(q), 9e9, F); s = np.zeros(len(q), F); dd = best.copy()
        for i, (x, y) in enumerate(zip(C, np.roll(C, -1, 0))): e = y - x; w = q - x; t = np.clip(w @ e / max(float(e @ e), 1e-12), 0, 1); d = ((w - t[:, None] * e) ** 2).sum(1); m = d < best; best = np.where(m, d, best); s = np.where(m, run[i] + t * seg[i], s)
        return np.sqrt(best), s

    def paint(P, N, c):
        a, b = card.ab(P); d = card.rim(a, b); col = hidecard(P, tint(P, base), seed, dust); r = noise(P, 6, seed + 9)
        if art: col = art(a, b, P, col, d)
        gone = step(.70, .80, fbm(P, 3.0, seed + 31, 2)) * .8                               # the scored line is rubbed away in places
        if line: col = mix(col, hx(ink), on(np.abs(d - line) - lw) * (1 - gone) * .92)
        if dots: e, s = along(a, b); k = dots; col = mix(col, hx(ink), on(np.hypot(((s / k) % 1 - .5) * k, e - line - .085) - .026) * (1 - gone) * .9 * (d > line + .03))
        col = mix(col, hx(edge), on(d - .030 * np.clip(2.4 * r - .55, 0, 1.3), .014) * wear)
        flat = np.abs(N @ n); return mix(col, hx(edge) * (.80 + .22 * noise(P, 9, seed + 2))[:, None], (flat < .62).astype(F))
    return paint


def lamp(centre, reach, seed=0, hot="#ff7a4a", mid="#d3210f", far="#7a100a", power=1.0):
    """Red paper with a light behind it: hottest at `centre`, fibres and a darker rim further out."""
    ctr = E(centre, F)

    def paint(P, N, c):
        r = np.linalg.norm(P - ctr, axis=1) / reach + .30 * (fbm(P, 1.6, seed, 3) - .5); col = mix(tint(P, mid), hx(far), step(.45, 1.15, r)); col = mix(col, hx(hot), step(.55, .0, r) * power); return col * (.88 + .22 * stretched(P, (0, .3, 1), 9, 1.2, seed + 4))[:, None]
    paint.lit = 1.0; return paint


def brad(p, cap):
    """Head of a split pin seen from the side: ivory, with a turned ring and a dark dimple."""
    y, z = F(p[1]), F(p[2])

    def paint(P, N, c): r = np.hypot(P[:, 1] - y, P[:, 2] - z); col = tint(P, "#e2d5ae") * (.86 + .2 * noise(P, 5, 3))[:, None]; col = mix(col, hx("#3a2517"), on(np.abs(r - cap * .60) - .016) * .85); return mix(col, hx("#2a1a10"), on(r - cap * .20) * .9)
    return paint
