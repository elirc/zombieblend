"""The two poured wings of Snuffwing.  A wing is a thin sheet that stands on edge: u runs along the body (forward is positive), w is the height, and everything that shapes it is kept in flat (u, w) maps, so it is quick to evaluate.
All shapes are written for the right wing; for the left one x is mirrored and the wave of the sail is turned round, so that both wings swing the same way and lie against each other like one sail."""
from kit import *
from waxwork import *

U0, W0, STEP = -7.4, 2.4, .05; NU, NW = 246, 240
UG, WG = np.meshgrid(U0 + STEP * np.arange(NU), W0 + STEP * np.arange(NW), indexing="ij"); G2 = np.stack([UG.ravel(), WG.ravel()], 1)
FC = (-1.10, 8.30)                                                                           # middle of the sleeping face
FL, FT = 1.22, .74                                                                            # size of the face, and how far the sheet bulges out to make room for it


def poly(p, pts):
    """Signed distance from flat points to a closed outline, negative inside."""
    A = np.asarray(pts, float); B = np.roll(A, -1, 0); best = np.full(len(p), 9e9); ins = np.zeros(len(p), bool)
    for a, b in zip(A, B):
        d = b - a; q = p - a; t = np.clip(q @ d / max(d @ d, 1e-9), 0, 1); best = np.minimum(best, ((q - t[:, None] * d) ** 2).sum(1)); c = (a[1] > p[:, 1]) != (b[1] > p[:, 1]); ins ^= c & (p[:, 0] < (b[0] - a[0]) * (p[:, 1] - a[1]) / ((b[1] - a[1]) if b[1] != a[1] else 1e-9) + a[0])
    return np.sqrt(best) * np.where(ins, -1, 1)


def seg2(p, a, b, ra, rb): a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; q = p - a; t = np.clip(q @ d / max(d @ d, 1e-9), 0, 1); return np.linalg.norm(q - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)


def drip2(p, u, w, L, r): return np.minimum(seg2(p, (u, w), (u + .03 * L, w - L * .8), r * 1.25, r * .62), seg2(p, (u + .03 * L, w - L * .8), (u + .04 * L, w - L), r * .70, r * .95))


def line2(p, pts): S = spline([(u, w, 0) for u, w in pts], 5)[:, :2]; return np.minimum.reduce([seg2(p, a, b, 0, 0) for a, b in zip(S[:-1], S[1:])])


def sm(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4


def ragged(pts, seed, amp=.10, step=.35):
    """A hand-torn edge: the outline is cut into short pieces that wander a little."""
    rnd = np.random.default_rng(seed); P = np.asarray(pts, float); out = []
    for a, b in zip(P, np.roll(P, -1, 0)):
        n = max(int(np.linalg.norm(b - a) / step), 1); d = (b - a) / max(np.linalg.norm(b - a), 1e-9); out += [a + (b - a) * i / n + (np.array([-d[1], d[0]]) * rnd.normal() * amp if i else 0) for i in range(n)]
    return np.array(out)


LEAD = [(.95, 3.0), (1.00, 4.2), (1.12, 5.4), (1.55, 6.7), (2.30, 8.1), (2.95, 9.6), (3.20, 11.0), (3.05, 12.4), (2.45, 13.42)]                                              # front edge, root to tip
WHOLE = LEAD + [(1.75, 13.05), (1.15, 12.35), (.55, 12.75), (-.15, 12.30), (-.55, 11.35), (-1.20, 11.70), (-2.05, 11.25), (-2.55, 10.30), (-2.45, 9.55), (-3.25, 9.95), (-4.35, 9.70), (-5.05, 8.80), (-4.75, 8.05), (-5.45, 7.35), (-5.60, 6.30), (-4.85, 5.95), (-4.20, 6.25), (-3.55, 5.35), (-2.60, 5.45), (-1.95, 4.75), (-1.10, 4.55), (-.70, 3.9), (-.72, 3.0)]
TORN = LEAD[:6] + [(3.10, 10.5), (2.55, 11.45), (1.90, 10.75), (1.45, 11.9), (.80, 12.35), (.05, 11.75), (-.30, 10.95), (-1.15, 11.25), (-2.10, 10.95), (-2.75, 10.15), (-3.55, 10.25), (-4.55, 9.50), (-4.15, 8.75), (-4.95, 8.25), (-5.15, 7.20), (-4.45, 6.75), (-4.70, 5.75), (-3.90, 5.35), (-3.05, 5.85), (-2.35, 5.05), (-1.25, 4.60), (-.70, 3.9), (-.72, 3.0)]
VEINS = [[(.35, 3.6), (.75, 6.2), (1.65, 8.4), (2.55, 10.6), (2.60, 12.9)], [(.2, 3.8), (.35, 6.0), (.95, 8.6), (1.35, 11.0), (1.0, 12.3)], [(-.05, 3.8), (-.35, 5.6), (-.75, 8.6), (-1.05, 10.6), (-1.35, 11.7)], [(-.25, 3.9), (-1.10, 5.4), (-2.55, 7.7), (-3.45, 9.9)], [(-.35, 3.9), (-1.45, 4.95), (-3.2, 6.3), (-4.9, 7.0)]]


class Wing:
    def __init__(self, side):
        self.side = side; whole = side > 0; p = G2; d = poly(p, ragged(WHOLE if whole else TORN, 3 if whole else 8))
        drips = [(-5.35, 6.5, 1.6, .21), (-4.75, 6.2, .8, .16), (-3.95, 6.1, 1.25, .19), (-2.9, 5.6, 1.0, .15), (-2.15, 5.0, .75, .14), (-4.85, 8.7, .9, .14), (-2.35, 10.0, .85, .14), (-.35, 11.8, .8, .14)] if whole else [(-4.95, 7.2, 1.2, .19), (-4.45, 6.0, 1.5, .21), (-3.45, 5.7, .8, .16), (-2.65, 5.5, 1.3, .18), (-1.75, 4.9, .7, .14), (-4.25, 9.2, 1.0, .14), (1.9, 11.2, .9, .13), (.0, 11.5, .9, .14)]
        holes = [(2.05, 11.55, .34, .60, 20), (-3.95, 8.15, .42, .62, -25), (-3.35, 7.15, .22, .34, 10)] if whole else [(-3.80, 7.70, .60, .85, -30), (-2.95, 6.55, .28, .40, 15), (2.15, 9.45, .30, .55, 25), (-2.05, 10.25, .24, .36, 0)]
        for u, w, L, r in drips: d = sm(d, drip2(p, u, w, L, r), .22)
        wob = lambda s: .16 * (noise(np.c_[p * 1.0, p[:, :1] * 0].astype(F), 1.6, s) - .5)
        h = np.full(len(p), 9e9)
        for i, (u, w, a, b, g) in enumerate(holes): c, s = np.cos(np.radians(g)), np.sin(np.radians(g)); q = p - (u, w); q = np.c_[q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c]; k = np.sqrt((q[:, 0] / a) ** 2 + (q[:, 1] / b) ** 2); h = np.minimum(h, (k - 1) * min(a, b) + wob(i + 3))
        d = np.maximum(d, -h); d = sm(d, np.minimum.reduce([drip2(p, u, w + b, b * 1.1, .10) for u, w, a, b, g in holes]), .12)      # a run of wax hangs across every hole
        vein = np.minimum.reduce([line2(p, q) for q in VEINS]); u, w = p.T; fu, fw = (u - FC[0]) / 2.75, (w - FC[1]) / 2.25; bulge = np.exp(-(fu * fu + fw * fw) ** 2); up = np.clip((w - 4) / 9.4, 0, 1)
        calm = 1 - .92 * bulge; wave = (.42 * np.sin(.95 * u + .42 * w - 1.0) * up ** .8 + .55 * np.sin(.42 * w - 1.9) * up) * calm - .10 * up      # the wave of the whole sail
        apart = .85 * np.clip((w - 11.2) / 2.2, 0, 1) ** 1.6 + .55 * np.clip((-u - 3.4) / 2.0, 0, 1) ** 1.5      # tips and rear corners curl away from each other
        X = .34 + .62 * np.exp(-((w - 3.3) / 1.9) ** 2) + FT * bulge + apart + side * wave
        T = .135 + .15 * np.exp(-((w - 3.4) / 1.3) ** 2) + .075 * np.exp(-(vein / .16) ** 2) + .075 * np.exp(-((d + .14) / .17) ** 2)
        m = lambda a: a.reshape(NU, NW).astype(F); gu, gw = np.gradient(m(X), STEP); self.d, self.vein, self.X, self.T, self.L, self.hole = m(d), m(vein), m(X), m(T), np.sqrt(1 + gu ** 2 + gw ** 2).astype(F), m(h)

    def at(self, f, P):
        """Reads a map at the points P (bilinear)."""
        a = np.clip((P[:, 1] - U0) / STEP, 0, NU - 1.001); b = np.clip((P[:, 2] - W0) / STEP, 0, NW - 1.001); i, j = a.astype(np.int32), b.astype(np.int32); s, t = (a - i).astype(F), (b - j).astype(F)
        return f[i, j] * (1 - s) * (1 - t) + f[i + 1, j] * s * (1 - t) + f[i, j + 1] * (1 - s) * t + f[i + 1, j + 1] * s * t

    def sheet(self, P):
        x = P[:, 0] * self.side; q = (np.abs(x - self.at(self.X, P)) - self.at(self.T, P)) / self.at(self.L, P); out = np.maximum(np.maximum(U0 - P[:, 1], P[:, 1] - U0 - STEP * NU), np.maximum(W0 - P[:, 2], P[:, 2] - W0 - STEP * NW)); return smax(smax(q, self.at(self.d, P) * F(.92), .16), out, .01).astype(F)

    def middle(self, u, w): return float(self.at(self.X, np.array([[0, u, w]], F))[0])

    def face_frame(self, P):
        """World points -> (across the face, up the face, out of the wing).  The face lies on its side while the wings are shut, and stands upright when they are spread."""
        return np.stack([P[:, 2] - F(FC[1]), -(P[:, 1] - F(FC[0])), F(self.middle(*FC)) - P[:, 0] * self.side], 1) / F(FL)

    def mask(self, P, open_, tilt):
        """The sleeping face, melted into the wing: its rim thins out and lies on the sheet."""
        q = self.face_frame(P); d = sleeper(q, open_, tilt) * F(FL); x = P[:, 0] * self.side; skin = np.abs(x - self.at(self.X, P)) - self.at(self.T, P) - F(.035); d = smin(d, skin, .42)
        a = np.arctan2(q[:, 1], q[:, 0]); e = np.sqrt((q[:, 0] / 1.62) ** 2 + ((q[:, 1] - .05) / 2.25) ** 2) - 1 - .10 * np.sin(3 * a + 1.3) - .07 * np.sin(7 * a + self.side); return smax(smax(d, e * F(1.5), .10), x - self.at(self.X, P), .05)

    def face_paint(self, face, wing):
        def f(P, N, c):
            q = self.face_frame(P); e = np.sqrt((q[:, 0] / 1.45) ** 2 + ((q[:, 1] - .05) / 2.02) ** 2) + .22 * (noise(P, 1.7, 4) - .5); ax, y = np.abs(q[:, 0]), q[:, 1]; col = face(P, N, c); n_ = noise(P, 3.0, 6) - .5
            col = mix(col, H_("#9a5b28"), np.exp(-((ax - .62) / .42) ** 2 - ((y - .20) / .30) ** 2) * .55)                                                          # shaded sockets
            col = mix(col, H_("#2d170b"), np.exp(-((y - .02 - .16 * (ax - .6) ** 2 * 2) / .055) ** 2) * step(.16, .30, ax) * step(1.08, .92, ax) * .95)               # the shut lids
            col = mix(col, H_("#3a1f10"), step(.13, .06, np.abs(ax - .60 - .05 * np.sin(y * 4 + 2 * np.sign(q[:, 0])) + .05 * n_)) * step(.05, -.10, y) * step(-1.75, -.55, y + .5 * n_ - .25 * np.sign(q[:, 0])) * .75)      # soot has run down from them
            col = mix(col, H_("#8a4a26"), np.exp(-(q[:, 0] / .40) ** 2 - ((y + 1.20) / .22) ** 2) * .75); return mix(col, wing(P, N, c), step(.80, 1.02, e))
        return f

    def paint(self, outer, inner, seed=0):
        def f(P, N, c):
            d, vn, h = self.at(self.d, P), self.at(self.vein, P), self.at(self.hole, P); out = P[:, 0] * self.side > self.at(self.X, P); u, w = P[:, 1], P[:, 2]; n1, n2 = fbm(P, .9, seed + 3, 3), fbm(P, 2.4, seed + 5, 2)
            r = np.sqrt((u - .2) ** 2 + (w - 3.4) ** 2) + .9 * (n1 - .5); r0_ = np.sqrt((u - .2) ** 2 + (w - 3.4) ** 2) + .22 * (n1 - .5); a = outer(P, N, c)
            for r0, wd, s in ((3.70, .10, .75), (4.20, .27, .85), (7.55, .10, .45), (8.05, .24, .60)): a = mix(a, H_("#683a18"), np.exp(-((r0_ + .34 * np.abs(np.sin(np.arctan2(u - .2, w - 3.4) * 6.5)) - r0) / wd) ** 4) * s)      # the bands of a moth's wing, in smoke and tallow
            e = np.sqrt(((u - .62) / .92) ** 2 + ((w - 10.55) / 1.0) ** 2) + .16 * (n2 - .5); a = mix(a, H_("#2a170c"), step(1.18, 1.02, e)); a = mix(a, H_("#d08a2c"), step(.80, .68, e)); a = mix(a, H_("#f3d48a"), step(.62, .30, e) * .7); a = mix(a, H_("#1d0f08"), step(.36, .28, e))      # one eye spot
            b = inner(P, N, c); b = mix(b, H_("#d08a35"), np.exp(-((w - 3.6) / 3.0) ** 2) * .85); b = mix(b, H_("#ffc25a"), np.exp(-((w - 4.3) / 1.3) ** 2 - ((u - .2) / 1.0) ** 2) * .9); b = mix(b, H_("#a4692e"), step(6.6, 9.2, r) * .45)
            a = mix(a, H_("#e8953a"), np.exp(-((w - 4.2) / 1.7) ** 2 - ((u - .1) / 1.5) ** 2) * .72 * (1 - .7 * np.exp(-(vn / .16) ** 2)))      # candle light shines through the foot of the shut sail
            col = np.where(out[:, None], a, b); wire_ = np.exp(-(vn / .085) ** 4); bare = step(.42, .48, fbm(P, .55, seed + 11, 2)) * (step(3.6, 3.3, r0_) + step(4.75, 5.05, r0_) * step(7.3, 6.9, r0_))      # never across a band, or the two would make a cross; col = mix(col, H_("#8a5a2a"), np.exp(-(vn / .26) ** 2) * .45); col = mix(col, H_("#33261d"), wire_ * bare * .95); col = mix(col, H_("#fff0cc"), np.exp(-((vn - .17) / .06) ** 2) * bare * .5)
            burn = step(-.30, -.02, d + .30 * (n2 - .5)); col = mix(col, H_("#6b3b18"), step(-.70, -.10, d + .6 * (n1 - .5)) * .42); return mix(col, H_("#1a0f09"), burn * .93)
        return f


def sleeper(P, open_=0.0, tilt=0.0):
    """A sleeping face of wax, about 3.2 wide and 4.4 tall, that rises out of the plane z = 0.  x across, y up, z out."""
    q = P @ rot(0, 0, tilt).astype(F); s = q.copy(); s[:, 0] = np.sqrt(s[:, 0] ** 2 + F(.0009)); x, y = s[:, 0], s[:, 1]; sag = np.stack([s[:, 0], s[:, 1] + F(.10) * np.clip(s[:, 0], 0, 2) ** 2, s[:, 2]], 1)
    d = ellipsoid(q, (0, .25, -.10), (1.38, 1.85, .72)); d = smin(d, ellipsoid(q, (0, -1.15, -.05), (.92, .95, .62)), .35)
    d = smin(d, ellipsoid(sag, (.62, .72, .42), (.62, .20, .22), rot(0, 0, -12)), .22)      # brows, low at the outer end
    d = sub(d, ellipsoid(s, (.60, .30, .74), (.44, .32, .26)), .16)                         # sockets
    d = smin(d, ellipsoid(s, (.60, .27, .33), (.38, .27, .24), rot(0, 0, -8)), .06)         # closed lids
    d = sub(d, curve(s, [(.24, .14, .55), (.45, .02, .60), (.72, .00, .59), (.98, .10, .46)], [.045, .055, .055, .04]), .05)      # the line where they meet
    d = smin(d, capsule(q, (0, .72, .52), (0, -.42, .78), .15, .24), .20); d = smin(d, ellipsoid(s, (.17, -.48, .66), (.17, .15, .16)), .10)      # a long nose
    d = smin(d, ellipsoid(sag, (.74, -.62, .34), (.44, .62, .30), rot(0, 0, 14)), .30)      # cheeks that have slid down
    m = -1.13 - .10 * open_; d = smin(d, ellipsoid(q, (0, m + .15, .58), (.42, .13, .16)), .12); d = smin(d, ellipsoid(q, (0, m - .22 - .16 * open_, .54), (.36, .15, .17)), .12)      # lips
    d = sub(d, ellipsoid(q, (0, m - .02 - .06 * open_, .74), (.36, .035 + .13 * open_, .22)), .05)
    return smin(d, ellipsoid(q, (0, -1.85, .20), (.42, .34, .30)), .22)
