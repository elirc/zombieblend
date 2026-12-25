"""Block prints drawn with plain numpy: a small canvas with polygons, strokes and wood-type letters, the show scenes, and the woodcut shading that ties them to the body."""
import hashlib, os, tempfile
from kit import *

K, C, R, W = (hexrgb(h) for h in ("#15110f", "#d8caa2", "#981f18", "#efe5c6"))              # ink, paper, blood red, the bare white of a fresh tear
PPU = 44                                                                                      # canvas pixels per stud


class Canvas:
    """w x h studs, origin at the lower left corner.  Shapes are cut with 2 x 2 samples per pixel."""
    def __init__(self, w, h, ground=C):
        self.w, self.h = float(w), float(h); self.nx, self.ny = int(w * PPU), int(h * PPU); self.im = np.tile(np.asarray(ground, F), (self.ny, self.nx, 1)); self.M = [(0, 0, 1, 0)]

    # a little transform stack: at(x, y, scale, degrees)
    def at(self, x=0, y=0, s=1, a=0): c = Canvas.__new__(Canvas); c.__dict__ = dict(self.__dict__); c.M = self.M + [(x, y, s, a)]; return c

    def _t(self, p):
        p = np.asarray(p, float).reshape(-1, 2); k = 1.0
        for x, y, s, a in reversed(self.M): t = np.radians(a); p = np.stack([p[:, 0] * np.cos(t) - p[:, 1] * np.sin(t), p[:, 0] * np.sin(t) + p[:, 1] * np.cos(t)], 1) * s + [x, y]; k *= s
        return p, k

    def _put(self, lo, hi, dist, col, grow=0.0, clip=None):
        x0, y0 = np.maximum(np.floor((lo - grow) * PPU).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil((hi + grow) * PPU).astype(int) + 2, [self.nx, self.ny])
        if x1 <= x0 or y1 <= y0: return
        X, Y = np.meshgrid((np.arange(x0, x1) + .5) / PPU, (np.arange(y0, y1) + .5) / PPU); d = dist(np.stack([X.ravel(), Y.ravel()], 1).astype(F)); a = np.clip(.5 - d * PPU, 0, 1).reshape(X.shape)
        if clip is not None: a = a * clip.mask[y0:y1, x0:x1]
        self.im[y0:y1, x0:x1] = self.im[y0:y1, x0:x1] * (1 - a[..., None]) + np.asarray(col, F) * a[..., None]

    def poly(self, pts, col, clip=None): p, _ = self._t(pts); self._put(p.min(0), p.max(0), lambda q: poly2(q, p), col, 0, clip); return self

    def line(self, pts, w, col, w1=None, clip=None):
        """Stroke through pts; w tapers to w1."""
        p, k = self._t(pts); w1 = w if w1 is None else w1; n = len(p) - 1

        def d(q):
            out = np.full(len(q), 9e9, F)
            for i in range(n): a, b = p[i], p[i + 1]; e = b - a; t = np.clip((q - a) @ e / max(e @ e, 1e-9), 0, 1); g = (i + t) / n; r = (w + (w1 - w) * g) / 2 * k; out = np.minimum(out, np.hypot(*(q - a - t[:, None] * e).T) - r)
            return out
        self._put(p.min(0), p.max(0), d, col, max(w, w1) * k, clip); return self

    def disc(self, c, r, col, r2=None, clip=None):
        """r2 > 0: a ring of outer radius r and inner radius r2.  r may be (rx, ry)."""
        r = np.ones(2) * r; a = np.linspace(0, 2 * np.pi, 41)[:-1]; o = np.stack([c[0] + r[0] * np.cos(a), c[1] + r[1] * np.sin(a)], 1)
        if not r2: return self.poly(o, col, clip)
        m = (float(r.mean()) + r2) / 2; o = np.stack([c[0] + m * np.cos(a), c[1] + m * np.sin(a)], 1); return self.line(list(o) + [o[0]], float(r.mean()) - r2, col, clip=clip)

    def star(self, c, r, col, n=5, k=.42, a=0): return self.poly([(c[0] + (r if i % 2 == 0 else r * k) * np.sin(np.pi * i / n + np.radians(a)), c[1] + (r if i % 2 == 0 else r * k) * np.cos(np.pi * i / n + np.radians(a))) for i in range(2 * n)], col)

    def text(self, s, x, y, h, col, w=.62, t=.40, gap=.18, fit=None, arch=0.0):
        """Wood type: h tall, letters w * h wide; fit: total width, the letters are spread to fill it."""
        wd = [WIDE.get(q, 1.0) for q in s]; full = sum(wd) * w * h + gap * w * h * (len(s) - 1); k = 1.0 if fit is None else fit / full; u = x
        for q, g in zip(s, wd):
            b = arch * (1 - ((u + g * w * h * k / 2 - x) / (full * k) * 2 - 1) ** 2)
            th = t * w * h * min(k, 1.0) / 2
            for pts in FONT.get(q, []):
                pp = [np.array((u + th + px * (g * w * h * k - 2 * th), y + b + th + py / 2 * (h - 2 * th))) for px, py in pts]
                for m, n in zip(pp, pp[1:]): e = (n - m) / max(np.hypot(*(n - m)), 1e-9) * th; o = np.array((-e[1], e[0])); self.poly([m - e - o, n + e - o, n + e + o, m - e + o], col)
            u += (g + gap) * w * h * k
        return self

    def mask_of(self, pts):
        """A stencil: use as clip=..."""
        m = Canvas(self.w, self.h, (0, 0, 0)); m.M = self.M; m.poly(pts, (1, 1, 1)); m.mask = m.im[..., 0]; return m

    def __call__(self, u, w):
        """Colours at canvas coordinates in studs."""
        x, y = np.clip(np.asarray(u) * PPU - .5, 0, self.nx - 1.001), np.clip(np.asarray(w) * PPU - .5, 0, self.ny - 1.001); i, j = x.astype(int), y.astype(int); a, b = (x - i)[:, None].astype(F), (y - j)[:, None].astype(F); m = self.im
        return (m[j, i] * (1 - a) + m[j, i + 1] * a) * (1 - b) + (m[j + 1, i] * (1 - a) + m[j + 1, i + 1] * a) * b


WIDE = dict(I=.40, M=1.30, W=1.40, N=1.08)
WIDE[" "] = .5
FONT = dict(A=[[(0, 0), (.5, 2), (1, 0)], [(.2, .65), (.8, .65)]], B=[[(0, 0), (0, 2), (.7, 2), (1, 1.7), (1, 1.35), (.7, 1.05), (0, 1.05)], [(.7, 1.05), (1, .75), (1, .3), (.7, 0), (0, 0)]], C=[[(1, 1.5), (.75, 2), (.25, 2), (0, 1.6), (0, .4), (.25, 0), (.75, 0), (1, .5)]], D=[[(0, 0), (0, 2), (.6, 2), (1, 1.6), (1, .4), (.6, 0), (0, 0)]], E=[[(1, 0), (0, 0), (0, 2), (1, 2)], [(0, 1.05), (.8, 1.05)]], F=[[(0, 0), (0, 2), (1, 2)], [(0, 1.05), (.8, 1.05)]],
            G=[[(1, 1.6), (.7, 2), (.3, 2), (0, 1.6), (0, .4), (.3, 0), (.7, 0), (1, .4), (1, .9), (.6, .9)]], H=[[(0, 0), (0, 2)], [(1, 0), (1, 2)], [(0, 1), (1, 1)]], I=[[(0, 0), (0, 2)]], L=[[(0, 2), (0, 0), (1, 0)]], M=[[(0, 0), (0, 2), (.5, .9), (1, 2), (1, 0)]], N=[[(0, 0), (0, 2), (1, 0), (1, 2)]], O=[[(.3, 0), (0, .4), (0, 1.6), (.3, 2), (.7, 2), (1, 1.6), (1, .4), (.7, 0), (.3, 0)]],
            P=[[(0, 0), (0, 2), (.7, 2), (1, 1.7), (1, 1.2), (.7, .9), (0, .9)]], R=[[(0, 0), (0, 2), (.7, 2), (1, 1.7), (1, 1.3), (.7, 1), (0, 1)], [(.5, 1), (1, 0)]], S=[[(1, 1.6), (.7, 2), (.3, 2), (0, 1.65), (0, 1.35), (1, .65), (1, .35), (.7, 0), (.3, 0), (0, .4)]], T=[[(0, 2), (1, 2)], [(.5, 2), (.5, 0)]], U=[[(0, 2), (0, .4), (.3, 0), (.7, 0), (1, .4), (1, 2)]], V=[[(0, 2), (.5, 0), (1, 2)]], W=[[(0, 2), (.25, 0), (.5, 1.3), (.75, 0), (1, 2)]], Y=[[(0, 2), (.5, 1), (1, 2)], [(.5, 1), (.5, 0)]])


# ================================================================ pieces of poster
def torn_rect(x0, y0, x1, y1, seed=0, rag=.07, st=.22):
    r = np.random.default_rng(seed); P = []
    for (a, b), (c, d) in zip(((x0, y0), (x1, y0), (x1, y1), (x0, y1)), ((x1, y0), (x1, y1), (x0, y1), (x0, y0))):
        L = np.hypot(c - a, d - b); n = max(int(L / st), 2); nx, ny = (d - b) / L, -(c - a) / L
        for i in range(n): t = (i + r.uniform(-.25, .25) * (i > 0)) / n; o = r.uniform(-rag, rag); P.append((a + (c - a) * t + nx * o, b + (d - b) * t + ny * o))
    return P


def bill(c, x0, y0, x1, y1, col, seed=0, rag=.07):
    """A torn sheet: a black shadow line under it, a white torn edge, then the print."""
    c.poly([(x + .05, y - .06) for x, y in torn_rect(x0 - .04, y0 - .04, x1 + .04, y1 + .04, seed, rag)], K); c.poly(torn_rect(x0 - .05, y0 - .05, x1 + .05, y1 + .05, seed, rag), W); p = torn_rect(x0 + .02, y0 + .02, x1 - .02, y1 - .02, seed + 1, rag * .8); c.poly(p, col); return c.mask_of(p)


def small_print(c, x0, y0, x1, y1, seed=0, col=K, row=.26):
    """Lines of type too small to read: bars of uneven words."""
    r = np.random.default_rng(seed); y = y1 - row * .6
    while y > y0 + row * .3:
        x = x0 + r.uniform(0, .25)
        while x < x1 - .15: w = min(r.uniform(.14, .62), x1 - x); c.line([(x, y), (x + w, y)], row * .42, col); x += w + .16
        y -= row


def wall(w, h, seed=0, dark=.25, red=.25, size=(1.8, 3.0), ground=C):
    """A hoarding: old bills pasted over each other in every direction."""
    c = Canvas(w, h, ground); r = np.random.default_rng(seed); n = int(w * h / 2.6)
    for i in range(n):
        x, y = r.uniform(-.8, w - .4), r.uniform(-.8, h - .4); a, b = r.uniform(*size), r.uniform(*size) * 1.1; q = r.random(); col = K if q < dark else R if q < dark + red else C; d = c.at(x, y, 1, r.uniform(-13, 13)); bill(d, 0, 0, a, b, col, seed * 77 + i * 3); ink = C if col is not C else K; t = r.random()
        if t < .42: small_print(d, .16, .14, a - .16, b * .55, seed + i, ink); d.text(str(r.choice(["SHOW", "TENT", "RIDE", "FAIR", "ACT", "GATE", "SEE", "DOOR", "LAST"])), .18, b * .60, b * .28, ink if q > .1 else R, fit=a - .36)
        elif t < .56:
            for k in range(int(a / .42) + 1): d.poly([(k * .42 + .04, .10), (min(k * .42 + .25, a - .08), .10), (min(k * .42 + .25, a - .08), b - .10), (k * .42 + .04, b - .10)], ink if k * .42 + .04 < a - .1 else col)
        elif t < .78: d.star((a / 2, b / 2), min(a, b) * .40, ink)
        else: d.disc((a / 2, b / 2), min(a, b) * .38, ink); d.disc((a / 2, b / 2), min(a, b) * .24, col); d.disc((a / 2, b / 2), min(a, b) * .11, ink)
    return c


# ================================================================ the show scenes, each about 3 x 4 studs unless it says otherwise
def big_top(c, ground=K, a=C, b=R):
    """The tent by night.  3.2 wide, 4 high."""
    for x, y, r in ((.35, 3.62, .17), (2.75, 3.70, .20), (2.95, 2.75, .12), (.30, 2.62, .12), (1.02, 3.80, .10), (2.25, 3.42, .10)): c.star((x, y), r, a, a=x * 40)
    c.disc((.84, 3.12), .29, a)
    top, roof = (1.65, 3.05), [(.10, 1.72), (.42, 1.80), (.74, 1.70), (1.03, 1.80), (1.34, 1.70), (1.65, 1.80), (1.96, 1.70), (2.27, 1.80), (2.56, 1.70), (2.88, 1.80), (3.18, 1.72)]
    for i in range(10): c.poly([top, roof[i], ((roof[i][0] + roof[i + 1][0]) / 2, min(roof[i][1], roof[i + 1][1]) - .20), roof[i + 1]], a if i % 2 == 0 else b)
    for i in range(9): c.poly([(.40 + i * .28, .42), (.54 + i * .275, .42), (.60 + i * .262, 1.62), (.46 + i * .268, 1.62)], a)
    c.poly([(1.30, .40), (2.02, .40), (1.98, 1.10), (1.66, 1.50), (1.34, 1.10)], ground); c.poly([(1.30, .40), (1.34, 1.10), (1.62, 1.46), (1.46, .95), (1.48, .40)], b); c.poly([(2.02, .40), (1.98, 1.10), (1.70, 1.46), (1.86, .95), (1.84, .40)], b)
    c.line([top, (1.65, 3.52)], .06, a); c.poly([(1.66, 3.54), (2.22, 3.40), (1.66, 3.24)], b)
    for x in (.1, 3.18): c.line([(x, 1.70), (x + (-.12 if x < 1 else .10), .42)], .07, a)
    c.poly([(0, 0), (3.3, 0), (3.3, .42), (0, .42)], a)
    for i in range(9): c.disc((.20 + i * .36, .24), .13, ground); c.poly([(.03 + i * .36, 0), (.37 + i * .36, 0), (.30 + i * .36, .16), (.10 + i * .36, .16)], ground)


def lion(c, ground=R, a=C, b=K):
    """A roaring head, seen from the front.  3.2 x 3.8."""
    n = 26; o = (1.6, 1.98)
    for r0, r1, col, s in ((1.86, 1.30, b, 1), (1.62, 1.12, a, 2), (1.38, .98, b, 3)):
        q = np.random.default_rng(s); c.poly([(o[0] + (r0 if i % 2 == 0 else r1) * q.uniform(.88, 1.06) * np.sin(2 * np.pi * (i + .5 * (s % 2)) / n) * .90, o[1] + (r0 if i % 2 == 0 else r1) * q.uniform(.90, 1.06) * np.cos(2 * np.pi * (i + .5 * (s % 2)) / n)) for i in range(n)], col)
    for s in (-1, 1): c.disc((1.6 + s * .78, 2.92), .26, a); c.disc((1.6 + s * .78, 2.92), .13, b)
    c.poly([(.90, 2.62), (1.18, 2.98), (2.02, 2.98), (2.30, 2.62), (2.26, 2.05), (2.06, 1.62), (2.16, 1.18), (1.90, .86), (1.30, .86), (1.04, 1.18), (1.14, 1.62), (.94, 2.05)], a)
    for s in (-1, 1):
        f = lambda x, y: (1.6 + s * x, y); c.poly([f(.16, 2.28), f(.62, 2.56), f(.60, 2.36), f(.30, 2.18)], b); c.line([f(.12, 2.5), f(.20, 2.86)], .07, b); c.line([f(.40, 2.68), f(.52, 2.84)], .06, b)
        c.poly([f(.10, 2.24), f(.13, 1.92), f(.30, 1.78), f(.24, 2.1)], b)
        for k in range(3): c.line([f(.36, 1.72 - .10 * k), f(.72, 1.78 - .15 * k)], .035, b)
    c.poly([(1.36, 1.92), (1.84, 1.92), (1.68, 1.70), (1.52, 1.70)], b); c.poly([(1.24, 1.60), (1.6, 1.68), (1.96, 1.60), (1.90, 1.14), (1.60, 1.02), (1.30, 1.14)], b); c.poly([(1.42, 1.12), (1.78, 1.12), (1.72, 1.36), (1.48, 1.36)], R if ground is not R else a)
    for x in (1.34, 1.80): c.poly([(x, 1.60), (x + .12, 1.60), (x + .06, 1.30)], a); c.poly([(x + .02, 1.12), (x + .12, 1.12), (x + .07, 1.36)], a)


def horse(c, a=K, b=R, light=C):
    """Merry-go-round horse on its pole, leaping to the right.  2.6 x 3.4."""
    c.line([(1.25, 0), (1.25, 3.4)], .13, a)
    for k in range(9): c.line([(1.19, .1 + k * .4), (1.31, .22 + k * .4)], .05, light)
    c.poly([(.42, 1.62), (.62, 1.98), (1.02, 2.02), (1.42, 1.94), (1.70, 2.22), (1.82, 2.62), (1.98, 2.86), (2.02, 3.02), (2.12, 2.84), (2.38, 2.60), (2.52, 2.40), (2.44, 2.28), (2.24, 2.36), (2.08, 2.40), (2.00, 2.12), (1.94, 1.72), (1.72, 1.42), (1.30, 1.36), (.92, 1.40), (.62, 1.34)], a)
    for p in ([(1.78, 1.55), (2.22, 1.52), (2.30, 1.12), (2.18, 1.05)], [(1.66, 1.50), (1.94, 1.12), (1.72, .82), (1.60, .86)], [(.60, 1.55), (.42, 1.10), (.12, .92), (.06, .70)], [(.78, 1.48), (.86, 1.02), (.56, .72), (.50, .50)]): c.line(p, .27, a, .13)
    c.poly([(.48, 1.90), (.20, 1.86), (.02, 1.50), (.10, 1.18), (.22, 1.52), (.44, 1.66)], b); c.poly([(1.66, 2.36), (1.52, 2.18), (1.44, 1.94), (1.68, 1.92), (1.84, 2.18), (1.94, 2.58), (1.88, 2.84), (1.74, 2.66)], b); c.poly([(1.00, 2.10), (1.12, 2.02), (1.40, 1.98), (1.50, 2.08), (1.44, 1.62), (1.06, 1.64)], b); c.star((1.25, 1.80), .12, light); c.disc((2.16, 2.62), .05, light); c.line([(1.96, 2.36), (2.36, 2.56)], .045, light); c.line([(1.70, 1.94), (1.94, 1.74)], .05, light)


def flyer(c, a=K, b=R, light=C):
    """Trapeze artist hanging by the hands, legs swept back.  2.4 x 4."""
    c.line([(.62, 4), (.78, 3.12)], .05, a); c.line([(1.72, 4), (1.62, 3.12)], .05, a); c.line([(.66, 3.12), (1.74, 3.12)], .11, a)
    for x, s in ((.92, 1), (1.48, -1)): c.line([(x, 3.12), (x + .10 * s, 2.78), (1.18 + .10 * (x > 1.2), 2.42)], .15, a, .20)
    c.disc((1.20, 2.70), .17, a); c.poly([(1.02, 2.46), (1.40, 2.46), (1.38, 2.10), (1.24, 1.84), (1.32, 1.52), (.96, 1.44), (.98, 1.84), (.94, 2.1)], b); c.line([(1.14, 1.52), (.86, 1.04), (.42, .72), (.12, .74)], .29, a, .10); c.line([(1.20, 1.52), (1.08, .98), (.78, .46), (.46, .34)], .29, a, .10); c.star((1.18, 2.14), .11, light)


def elephant(c, a=K, b=R, light=C):
    """Balancing on a tub.  3.4 x 3.2."""
    c.disc((1.35, 1.95), (.98, .74), a)
    for x in (.68, 1.10, 1.62, 1.98): c.poly([(x - .20, 1.9), (x + .20, 1.9), (x + .16, .92), (x - .16, .92)], a)
    c.disc((2.32, 2.32), (.52, .48), a); c.line([(2.66, 2.30), (2.92, 1.92), (2.94, 1.56), (3.12, 1.44), (3.26, 1.60)], .30, a, .11); c.disc((2.10, 2.28), (.30, .40), light); c.disc((2.10, 2.28), (.23, .33), a); c.disc((2.48, 2.44), .05, light); c.poly([(2.60, 2.12), (2.86, 2.00), (3.02, 2.16), (2.88, 1.92), (2.62, 1.96)], light); c.line([(.42, 2.2), (.24, 1.9), (.22, 1.6)], .07, a)
    c.poly([(.96, 2.70), (1.72, 2.70), (1.84, 1.90), (1.62, 1.78), (1.36, 1.90), (1.10, 1.78), (.86, 1.90)], b); c.star((1.34, 2.26), .22, light); c.poly([(2.10, 2.84), (2.30, 3.22), (2.42, 2.86)], b)
    c.poly([(.42, .92), (2.26, .92), (2.44, .06), (.24, .06)], b)
    for i in range(4): c.poly([(.60 + i * .42, .80), (.80 + i * .42, .80), (.83 + i * .44, .18), (.58 + i * .43, .18)], light)
    c.line([(.38, .92), (2.30, .92)], .10, a); c.line([(.22, .08), (2.46, .08)], .10, a)


def wheel(c, a=K, b=R, light=C):
    """The big wheel.  4 x 4.2."""
    o = (2.0, 2.45); c.line([(1.2, .1), o], .16, a); c.line([(2.8, .1), o], .16, a); c.line([(1.45, .95), (2.55, .95)], .09, a); c.disc(o, 1.50, a, 1.39); c.disc(o, 1.14, a, 1.06)
    for i in range(12):
        t = np.pi * (i + .3) / 6; e = (o[0] + 1.45 * np.cos(t), o[1] + 1.45 * np.sin(t)); c.line([o, e], .055, a); q = c.at(e[0], e[1]); q.poly([(-.21, -.10), (.21, -.10), (.15, -.38), (-.15, -.38)], b if i % 2 else a); q.poly([(-.25, -.08), (0, .12), (.25, -.08)], a if i % 2 else b)
    c.disc(o, .26, a); c.star(o, .19, light); c.poly([(0, 0), (4, 0), (4, .14), (0, .14)], a)


def bunting(c, x0, x1, y, n, cols, drop=.42, sag=.25):
    """A line of flags."""
    f = lambda t: (x0 + (x1 - x0) * t, y - sag * 4 * t * (1 - t)); c.line([f(t) for t in np.linspace(0, 1, 13)], .05, K)
    for i in range(n): a, b = f((i + .08) / n), f((i + .92) / n); c.poly([a, b, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - drop)], cols[i % len(cols)])


def cached(make):
    """Canvases are kept in the temp folder until this file changes."""
    p = os.path.join(tempfile.gettempdir(), "mural_prints_%s.npz" % hashlib.sha1(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:12])
    try:
        with np.load(p) as z: d = {k: z[k] for k in z.files}
    except Exception:
        d = {k: q.im for k, q in make().items()}
        try: q = "%s.%d.npz" % (p, os.getpid()); np.savez(q, **d); os.replace(q, p)
        except OSError: pass
    out = {}
    for k, im in d.items(): c = Canvas.__new__(Canvas); c.im = im.astype(F); c.ny, c.nx = im.shape[:2]; c.w, c.h = c.nx / PPU, c.ny / PPU; c.M = [(0, 0, 1, 0)]; out[k] = c
    return out


# ================================================================ the sheets for every part
def sheets():
    S = {}
    # right arm: the tent.  u runs round the arm (outer middle at w / 2), v from the elbow (0) to the shoulder
    c = wall(7.2, 5.4, 3, .2, .35, ground=R); m = bill(c, 2.15, 1.35, 5.05, 5.05, K, 5); big_top(c.at(2.24, 1.42, .84)); S["armR"] = c
    c = wall(7.2, 5.4, 8, .35, .2, ground=K); bill(c, 2.10, 1.45, 5.10, 5.05, R, 6); lion(c.at(2.14, 1.52, .91)); S["armL"] = c
    # shins, the same on both sides: the merry-go-round
    c = wall(5.6, 4.4, 12, .2, .3); bill(c, 1.35, .30, 4.25, 4.10, C, 7); horse(c.at(1.50, .48)); S["shin"] = c
    # left forearm: the flyer
    c = wall(5.6, 4.6, 15, .42, .38, ground=K); bill(c, 1.30, .20, 4.30, 4.45, R, 9); o = np.array((2.80, 1.90)); c.disc(o, 1.10, K); c.disc(o, 1.02, C)
    for i in range(18): t = np.pi * (i + .5) / 9; e = np.array((np.sin(t), np.cos(t))); n = np.array((e[1], -e[0])) * .08; c.poly([o + e * 1.18 - n, o + e * 1.18 + n, o + e * 1.48], C)
    c.disc(o, .84, K, .77); [c.star((o[0] + .55 * np.sin(np.radians(q)), o[1] + .55 * np.cos(np.radians(q))), .19, K if j % 2 else R, a=q) for j, q in enumerate((62, 112, 162, 292))]
    flyer(c.at(1.66, .22, 1.06)); S["foreL"] = c
    # flanks: u along the body from hip to neck (as read from outside), v from belly to spine
    c = wall(9.6, 7.2, 21, .22, .22); bill(c, 2.95, .10, 6.75, 4.15, C, 11); wheel(c.at(3.15, .30, .86)); S["flankR"] = c
    c = wall(9.6, 7.2, 27, .30, .25); S["flankL"] = c
    # chest and belly, read when he rears up: v towards the head
    c = wall(5.4, 7.0, 33, .15, .25); bill(c, .35, 4.35, 5.05, 5.95, K, 13); c.text("TONIGHT", .62, 4.62, 1.05, C, fit=4.15); bill(c, .75, .55, 4.65, 4.15, C, 15); elephant(c.at(.98, .72)); S["front"] = c
    # the strip of poster on his back: u along the body, v from the lower edge up
    for k, words, _ in (("titleR", (("MIDN", .28, 2.95), ("IGHT", 3.92, 2.35)), 0), ("titleL", (("MID", 1.25, 2.20), ("WAY", 4.95, 2.45)), 0)):
        c = Canvas(8.2, 3.9, C); c.line([(0, .16), (8.2, .16)], .14, R); c.line([(0, .33), (8.2, .33)], .06, K); [c.text(s, u, .46, 1.36, K, fit=w, t=.44) for s, u, w in words]; c.line([(0, 1.94), (8.2, 1.94)], .06, K); c.poly([(0, 2.06), (8.2, 2.06), (8.2, 2.70), (0, 2.70)], R); c.line([(0, 2.82), (8.2, 2.82)], .06, K); c.poly([(0, 2.92), (8.2, 2.92), (8.2, 3.9), (0, 3.9)], K)
        for i in range(11): c.star((.42 + i * .74, 2.38), .23, C)
        for i in range(16): c.disc((.26 + i * .53, 3.38), .15, C)                                  # a row of show lamps
        S[k] = c
    # one letter on every finger: u to the reader's right, v away from him
    for q in "SHOWTIME": c = Canvas(1.0, 1.2, C); g = WIDE.get(q, 1.0); w_ = .66 if q == "I" else .92; c.text(q, .5 - w_ / 2 if q != "I" else .5 - .17, .08, 1.04, K, fit=w_ if q != "I" else .34, t=.40 if q not in "MW" else .30); S["letter" + q] = c
    # round the hand: old bills, from the floor (v = 0) up; and the back of the hand, v towards the wrist
    c = Canvas(8.0, 1.7, K)
    for i, (x, w, a, col, kind) in enumerate(((-.10, 1.15, 4, C, "star"), (1.00, .95, -6, R, "FAIR"), (1.88, 1.05, 5, C, "bars"), (2.95, .9, -4, R, "star"), (3.9, 1.0, 3, C, "RIDE"), (4.85, 1.0, -5, R, "bars"), (5.80, 1.05, 5, C, "ring"), (6.90, 1.2, -4, R, "star"))):
        d = c.at(x, .16, 1, a); h = 1.02 + .12 * (i % 3); bill(d, 0, 0, w, h, col, 300 + i * 7, .05); ink = C if col is R else K
        if kind == "star": d.star((w / 2, h / 2), .43, ink, a=8)
        elif kind == "ring": d.disc((w / 2, h / 2), .40, ink); d.disc((w / 2, h / 2), .25, col); d.disc((w / 2, h / 2), .11, ink)
        elif kind == "bars": [d.poly([(.10 + k * .24, .08), (.22 + k * .24, .08), (.22 + k * .24, h - .08), (.10 + k * .24, h - .08)], ink) for k in range(int((w - .1) / .24))]
        else: d.text(kind, .10, .42, .50, ink, fit=w - .2, t=.40); d.line([(.12, .20), (w - .12, .20)], .10, ink)
    c.poly([(0, 0), (8, 0), (8, .20), (0, .20)], K); [c.poly([(i * .40 + .02, .02), (i * .40 + .38, .02), (i * .40 + .20, .34)], C) for i in range(20)]; S["heel"] = c
    c = Canvas(2.8, 2.6, K); [c.poly([(1.4 + .30 * x - .05, 2.6), (1.4 + .30 * x + .05, 2.6), (1.4 + 1.02 * x + .15, .35), (1.4 + 1.02 * x - .15, .35)], C) for x in (-.84, -.29, .29, .82)]; [c.poly([(1.4 + .30 * x - .03, 2.6), (1.4 + .30 * x + .03, 2.6), (1.4 + 1.02 * x + .09, .30), (1.4 + 1.02 * x - .09, .30)], R) for x in (-.56, 0, .56)]; S["back"] = c
    # the flap over the rump: u to the right as seen from behind, v up
    c = Canvas(5.2, 4.2, C); c.poly([(.34, .30), (4.86, .30), (4.86, 2.62), (.34, 2.62)], K); big_top(c.at(1.66, .34, .56))
    for x, y, r in ((.78, 1.95, .24), (.95, 1.10, .15), (4.25, 2.05, .26), (4.05, 1.20, .14), (4.50, 1.45, .12), (.62, 1.45, .11)): c.star((x, y), r, C if r < .2 else R)
    c.text("LAST SHOW", .40, 2.82, .78, R, fit=4.40, t=.38); c.line([(0, 3.74), (5.2, 3.74)], .10, K); c.poly([(0, 3.84), (5.2, 3.84), (5.2, 4.2), (0, 4.2)], R); S["flap"] = c
    S["face"] = face()
    return S


def face():
    """What is drawn on the bare face, seen from the front: 4 x 4.4 studs, the bridge of the nose at (2, 2.6)."""
    c = Canvas(4, 4.4, C)
    for s in (-1, 1):
        f = lambda *q: [(2 + s * x, 2.3 + z) for x, z in q]
        c.poly(f((.14, .22), (.30, .52), (.78, .58), (.98, .30), (.80, .02), (.52, -.06), (.28, .06)), K)                         # the shadow the eye burns in
        for i in range(3): c.line(f((.10, .94 + .20 * i), (.44, 1.02 + .20 * i), (.86, .96 + .19 * i)), .075, K, .03)                # creased forehead
        c.line(f((.30, -.12), (.56, -.24), (.84, -.18)), .07, K, .02); c.line(f((.34, -.16), (.52, -.44), (.60, -.60)), .09, K, .03)  # bags, folds beside the nose
        for i in range(4): c.line(f((.62 + .13 * i, -.16 + .03 * i), (.52 + .15 * i, -.48 + .06 * i)), .085, R, .03)                   # colour rubbed into the cheeks in strokes
        c.line(f((.16, .36), (.10, .62)), .06, K, .02); c.line(f((.0, -.98), (.0, -1.22)), .05, K); c.line(f((.30, -1.34), (.62, -1.22), (.80, -1.02)), .07, K, .02)
    c.poly([(1.72, 2.02), (2.28, 2.02), (2.22, 1.90), (1.78, 1.90)], K); return c
