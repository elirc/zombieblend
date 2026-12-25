"""The body of Topplefin: one bent axis with a thickness and a frame at every point, cut into overlapping segments, and the hide that is painted along it."""
from kit import *
from icework import hull, chunk, crystal, icicle, join, rimed
from icelib import slab, poly, sheet_ice, icicle_ice, glow_ice, rust, band

A = lambda *p: np.array(p, float)
hx = lambda h: hexrgb(h)[None]


class Tube:
    """Bent body.  rows: (x, y, z, half breadth, half depth, boxiness).  side: where its breadth points.  Every point in space gets s (studs along the axis), a (across, along `side`) and b (depth)."""
    def __init__(self, rows, side=(1, 0, 0), n=6):
        rows = np.asarray(rows, float); C = np.asarray(spline(rows[:, :3], n), float); u = np.linspace(0, len(rows) - 1, len(C)); k = np.arange(len(rows)); self.C = C.astype(F)
        self.R = np.stack([smooth_interp(u.astype(F), k, rows[:, i]) for i in (3, 4, 5)], 1).astype(F); d = np.diff(C, axis=0); self.L = np.linalg.norm(d, axis=1); self.S = np.r_[0, np.cumsum(self.L)].astype(F)
        T = np.gradient(C, self.S, axis=0); T = T / np.linalg.norm(T, axis=1, keepdims=True); X = np.asarray(side, float) - T * (T @ np.asarray(side, float))[:, None]; X = X / np.linalg.norm(X, axis=1, keepdims=True); self.T, self.X, self.U = T.astype(F), X.astype(F), np.cross(T, X).astype(F); self.D = d.astype(F)

    def coords(self, P):
        P = np.asarray(P, F); m = len(P); K, H = np.empty(m, int), np.empty(m, F); LL = (self.D ** 2).sum(1)
        for i in range(0, m, 20000):
            q = P[i:i + 20000, None] - self.C[None, :-1]; h = np.clip((q * self.D[None]).sum(2) / LL, 0, 1); g = q - h[..., None] * self.D[None]; j = (g * g).sum(2).argmin(1); r = np.arange(len(j)); K[i:i + 20000] = j; H[i:i + 20000] = h[r, j]
        w = H[:, None]; mixr = lambda M: M[K] * (1 - w) + M[K + 1] * w; q = P - mixr(self.C); return self.S[K] + H * (self.S[1:] - self.S[:-1])[K], (q * mixr(self.X)).sum(1), (q * mixr(self.U)).sum(1), (q * mixr(self.T)).sum(1), mixr(self.R)

    def dist(self, P, grow=None, belly=1.0):
        """Distance to the skin.  grow(s) is added to the radius, belly scales the depth on the belly side."""
        s, a, b, t, R = self.coords(P); g = grow(s) if grow is not None else 0; ra, rb, e = R[:, 0] + g, R[:, 1] + g, R[:, 2]; rb = np.where(b < 0, rb * belly, rb); k = ((np.abs(a) / ra) ** e + (np.abs(b) / rb) ** e + 1e-9) ** (1 / e); r = np.sqrt(a * a + b * b); d = np.where(k < .05, -np.minimum(ra, rb), r * (1 - 1 / np.maximum(k, .05)))
        end = (s <= 1e-4) | (s >= self.S[-1] - 1e-4); return np.where(end, np.sqrt(np.maximum(d, 0) ** 2 + t * t), d), s, a, b, R

    def at(self, s):
        """-> centre, across, dorsal, along, (half breadth, half depth, boxiness) at s studs along the axis"""
        f = lambda M: np.array([np.interp(s, self.S, M[:, i]) for i in range(M.shape[1])], float); return f(self.C), unit(f(self.X)), unit(f(self.U)), unit(f(self.T)), f(self.R)

    def s_of(self, z): return float(np.interp(z, self.C[:, 2], self.S))

    def skin(self, s, deg, off=0.0):
        """Point on the skin at s, deg degrees round from the dorsal side (90 = +side, 180 = belly), and the outward normal"""
        c, x, u, t, R = self.at(s); q = np.radians(deg); e = R[2]; d = np.array([np.sin(q), np.cos(q)]); r = 1 / ((abs(d[0]) / R[0]) ** e + (abs(d[1]) / R[1]) ** e) ** (1 / e); n = unit(x * np.sign(d[0]) * abs(d[0] * r / R[0]) ** (e - 1) / R[0] + u * np.sign(d[1]) * abs(d[1] * r / R[1]) ** (e - 1) / R[1]); return c + (x * d[0] + u * d[1]) * r + n * off, n

    def piece(self, s0, s1, tuck=.07, lip=.05, relief=None, belly=1.0, dome=1.0):
        """The part between two joints.  Its upper end is tucked into the next piece; its lower end flares into a lip and goes on as a dome inside the piece below, so a bend never opens a gap."""
        grow = lambda s: -tuck * step(s1 - .42, s1 - .02, s) * (s1 < self.S[-1] - .01) + lip * step(s0 + .40, s0, s) * (s0 > .01); c, x, u, t, R = self.at(s0); M = np.stack([x, u, t], 1); dome = A(R[0] - .02, R[1] - .02, min(R[0], R[1]) * .92) * dome

        def f(P):
            d, s, a, b, R_ = self.dist(P, grow, belly)
            if relief is not None: d = d - relief(P, s, a / R_[:, 0], b / R_[:, 1])
            d = smax(d, np.maximum(s0 - s, s - s1 - .28), .05); return np.minimum(d, ellipsoid(P, c, dome, M)) if s0 > .01 else d
        return f


def crust(tube, s, size, seed=0, keep=.7, thick=.24, arc=(0, 360), slide=.22, off=0.0):
    """Broken sheets of ice frozen across a joint: large flat plates that lie on the skin, some of them missing.  They belong to the upper piece and stick out over the lower one."""
    q = np.random.default_rng(seed); R = tube.at(s)[4]; n = max(4, int(round(np.pi * (R[0] + R[1]) * abs(arc[1] - arc[0]) / 360 / (size * 1.55)))); out = []
    for i in range(n):
        if q.random() > keep: continue
        g = arc[0] + (arc[1] - arc[0]) * (i + .5 + q.uniform(-.2, .2)) / n; k = q.uniform(.75, 1.3); p, m = tube.skin(s + q.uniform(-slide, slide) * size * 2, g, off); T = tube.at(s)[3]; m = unit(m + T * q.uniform(-.05, .16)).astype(float); out.append(slab(poly(int(q.integers(5, 8)), size * k, seed * 17 + i, q.uniform(.7, 1.0), .24), thick * k, p + m * thick * .12, m, T, ch=thick * .40, bow=thick * .16))
    return join(out)


def scabs(f, spots, seed=0, up=(0, 0, 1), thick=.34, sink=.35, tilt=.10):
    """Plates of cracked ice frozen on to a surface.  spots: (point, size, squash)"""
    q = np.random.default_rng(seed); out = []
    for i, (p, r, k) in enumerate(spots): p = snap(f, p).astype(float); n = normal(f, p).astype(float); m = unit(n + q.normal(size=3) * tilt).astype(float); out.append(slab(poly(int(q.integers(5, 8)), r, seed * 31 + i, k, .20), thick, p + n * thick * (.5 - sink), m, up, ch=thick * .42, bow=thick * .22))
    return join(out)


# ---------------------------------------------------------------- paint
def hide(tube, seed=0, back="#34496f", flank="#567499", belly="#abc0d4", dark="#141c30", scar="#b9cede", pink="#6d5f93", frost=.5, low=None):
    """Cold, dark whale hide: streaked along the body, wrinkled like a prune, pale pleated belly, long white scratches, rime on what looks up."""
    def paint(P, N, c):
        s, a, b, t, R = tube.coords(P); u, w = a / R[:, 0], b / R[:, 1]; Q = np.stack([a * 2.1, b * 2.1, s * .42], 1).astype(F); st_ = fbm(Q, 1.0, seed, 3); side = np.clip(w, -1, 1) + .35 * (st_ - .5)
        col = mix(hx(belly), hx(flank), step(-.80, -.42, side)); col = mix(col, hx(back), step(-.15, .60, side)); col = col * (.74 + .52 * st_)[:, None]; col = mix(col, hx(pink), step(.60, .78, fbm(P, .75, seed + 3, 2)) * .30)
        wr = np.abs(np.sin(s * 5.2 + 3.0 * fbm(Q, .8, seed + 5, 2) + 1.2 * np.sin(a * 1.3))); col = mix(col, hx(dark), step(.26, .04, wr) * .42 * step(-.6, -.2, side))
        pl = np.abs(((a / .34 + .25 * (noise(P, .8, seed + 6) - .5)) % 1) - .5) * 2; col = mix(col, hx("#4b6184"), step(.22, .02, pl) * .8 * step(-.42, -.66, w) * step(tube.S[-1] - .5, tube.S[-1] - 1.8, s))
        for i, (ang, f) in enumerate(((24, 1.15), (-38, .95), (71, 1.05))):              # long scratches: straight, two or three pixels wide, each direction in patches of its own, so that they never cross
            g = np.radians(ang); l = np.abs((((-(a + .6 * b) * np.sin(g) + s * np.cos(g)) * f + .9 * noise(P, .45, seed + 20 + i)) % 1) - .5); col = mix(col, hx(scar), step(.050, .020, l) * step(.055, .040, np.abs(noise(P, .55, seed + 30) - (.36, .50, .64)[i])) * .75)
        sp = noise(P, 5.5, seed + 9); col = mix(col, hx("#8ea6c2"), step(.80, .90, sp) * .45); return mix(mix(col, hx(dark), np.clip(.50 * (1 - c["ao"]) + .55 * c["cav"], 0, .8)), hx("#a9c2da"), .55 * c["edge"])
    return rimed(paint, frost, seed + 40, low)
