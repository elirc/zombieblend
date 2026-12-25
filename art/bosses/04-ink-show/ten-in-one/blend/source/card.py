"""A small numpy canvas for drawing on card: polygons, strokes, dry brushwork, and pasted scraps."""
import hashlib, os, tempfile
from kit import *

K, C, R, W = (hexrgb(h) for h in ("#15110f", "#d8caa2", "#981f18", "#efe5c6"))              # ink, paper, blood red, the bare white of a fresh tear
B = hexrgb("#33261d")                                                                         # the brown board inside a mask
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

    def brush(self, pts, w, col, seed=0, dry=.55, taper=.35, clip=None):
        """One stroke of a stiff, nearly dry brush: a solid heart, with bristles that lift off one after another towards the end."""
        r = np.random.default_rng(seed); P = np.array(pts, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); L = s[-1]; at = lambda q: np.stack([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])], 1); u = np.linspace(0, L, 9)
        X = at(u); D = np.gradient(X, axis=0); D /= np.maximum(np.hypot(*D.T)[:, None], 1e-9); O = np.stack([-D[:, 1], D[:, 0]], 1); n = max(4, int(round(w / .075))); prof = lambda g: 1 - taper * np.abs(2 * g - 1) ** 2.2
        for i in range(n):
            o = (i / (n - 1) - .5) * w * .92; e = abs(2 * i / (n - 1) - 1); a, b = r.uniform(0, .05 + .06 * e), 1 - dry * r.uniform(0, .25 + .55 * e); g = np.linspace(a, b, 7); q = np.stack([np.interp(g * L, u, X[:, k] + O[:, k] * o * prof(u / L)) for k in (0, 1)], 1); self.line(q, w / n * r.uniform(1.15, 1.7), col, w / n * r.uniform(.4, 1.2), clip)
            if b < .84 and r.uniform() < .75: g = np.linspace(b + .05, min(b + r.uniform(.08, .2), 1), 3); self.line(np.stack([np.interp(g * L, u, X[:, k] + O[:, k] * o * prof(u / L)) for k in (0, 1)], 1), w / n * .8, col, w / n * .3, clip)
        return self

    def __call__(self, u, w):
        """Colours at canvas coordinates in studs."""
        x, y = np.clip(np.asarray(u) * PPU - .5, 0, self.nx - 1.001), np.clip(np.asarray(w) * PPU - .5, 0, self.ny - 1.001); i, j = x.astype(int), y.astype(int); a, b = (x - i)[:, None].astype(F), (y - j)[:, None].astype(F); m = self.im
        return (m[j, i] * (1 - a) + m[j, i + 1] * a) * (1 - b) + (m[j + 1, i] * (1 - a) + m[j + 1, i + 1] * a) * b



def scraps(c, seed, cols, n=26, big=1.0):
    """Torn strips pasted over each other: what a mask is made of, seen from inside."""
    r = np.random.default_rng(seed)
    for i in range(n):
        x, y, a = r.uniform(0, c.w), r.uniform(0, c.h), r.uniform(-50, 50); w, h = r.uniform(.5, 1.3) * big, r.uniform(.22, .5) * big; col = np.asarray(cols[r.integers(len(cols))], F) * r.uniform(.8, 1.1); q = c.at(x, y, 1, a); m = 5
        q.poly([(-w / 2 + w * k / m, -h / 2 + r.uniform(-.05, .05)) for k in range(m + 1)] + [(w / 2 - w * k / m, h / 2 + r.uniform(-.05, .05)) for k in range(m + 1)], col)
        if r.uniform() < .55: [q.line([(-w * .42, -h * .3 + h * .3 * k), (w * r.uniform(.2, .42), -h * .3 + h * .3 * k)], .04, col * .55) for k in range(3)]
    return c


def cached(make, *files):
    """Canvases are kept in the temp folder until one of the drawing files changes."""
    p = os.path.join(tempfile.gettempdir(), "ten_prints_%s.npz" % hashlib.sha1(b"".join(open(os.path.abspath(f), "rb").read() for f in (__file__, *files))).hexdigest()[:12])
    try:
        with np.load(p) as z: d = {k: z[k] for k in z.files}
    except Exception:
        d = {k: q.im for k, q in make().items()}
        try: q = "%s.%d.npz" % (p, os.getpid()); np.savez(q, **d); os.replace(q, p)
        except OSError: pass
    out = {}
    for k, im in d.items(): c = Canvas.__new__(Canvas); c.im = im.astype(F); c.ny, c.nx = im.shape[:2]; c.w, c.h = c.nx / PPU, c.ny / PPU; c.M = [(0, 0, 1, 0)]; out[k] = c
    return out
