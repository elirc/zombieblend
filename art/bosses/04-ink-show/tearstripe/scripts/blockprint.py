"""Block prints drawn with plain numpy (after The Walking Mural): a small canvas with polygons, strokes and wood-type letters."""
import hashlib, inspect, os, tempfile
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


def cached(make):
    """Canvases are kept in the temp folder until the file that draws them changes."""
    p = os.path.join(tempfile.gettempdir(), "ink_prints_%s.npz" % hashlib.sha1(open(os.path.abspath(inspect.getsourcefile(make)), "rb").read() + open(os.path.abspath(__file__), "rb").read()).hexdigest()[:12])
    try:
        with np.load(p) as z: d = {k: z[k] for k in z.files}
    except Exception:
        d = {k: q.im for k, q in make().items()}
        try: q = "%s.%d.npz" % (p, os.getpid()); np.savez(q, **d); os.replace(q, p)
        except OSError: pass
    out = {}
    for k, im in d.items(): c = Canvas.__new__(Canvas); c.im = im.astype(F); c.ny, c.nx = im.shape[:2]; c.w, c.h = c.nx / PPU, c.ny / PPU; c.M = [(0, 0, 1, 0)]; out[k] = c
    return out
