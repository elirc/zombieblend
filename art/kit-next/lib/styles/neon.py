"""Neon Boneyard (wave 9): where dead signs are dumped.  Black sheet metal with neon smeared across it, bent glass tubes in hot pink, lime and electric blue, broken bulbs, thick cable, scorched enamel.  Dark, simple bodies with their features drawn in glowing lines."""
from paint import *
from rig import *
import mesh, motion, sdf, shapes

WAVE = 9

PINK, LIME, BLUE = "#ff1f78", "#9dff1c", "#2b6bff"
GASES = dict(pink=PINK, lime=LIME, blue=BLUE)
BLACK, SOOT, STEEL = "#14131c", "#08070d", "#aeb4c8"


# ---------------------------------------------------------------- what the recipes share
def _rnd(i, s=0.0): return ((np.sin(np.asarray(i, np.float64) * 12.9898 + s * 78.233 + 1.7) * 43758.5453) % 1).astype(F)


def _plan(P, N):
    """Every face flat on: studs across it, studs up it (or forwards, on a top), and 0 front or back, 1 side, 2 top or bottom."""
    a = np.abs(N); top = a[:, 2] > 1.35 * np.maximum(a[:, 0], a[:, 1]); side = ~top & (a[:, 0] > 1.05 * a[:, 1]); return np.where(side, P[:, 1], P[:, 0]), np.where(top, P[:, 1], P[:, 2]), np.where(top, 2, np.where(side, 1, 0))


def _along(P, path, axis=(0, 0, 1), c0=(0, 0, 0)):
    """Coordinates round a tube: studs along it, angle round it, its length.  path: the points it was made from (without one it is straight, along axis through c0)."""
    if path is None: M = frame(axis); q = (P - np.asarray(c0, F)) @ M; return q[:, 2], np.arctan2(q[:, 1], q[:, 0]), None
    s = np.asarray(path, F); s = s[np.r_[True, length(s[1:] - s[:-1]) > 1e-4]]; D = s[1:] - s[:-1]; ln = length(D); D = D / ln[:, None]; S0 = np.r_[0, np.cumsum(ln)[:-1]].astype(F); U = [frame(D[0])[:, 0]]
    for d in D[1:]: u = U[-1] - d * (U[-1] @ d); U.append(u / max(np.linalg.norm(u), 1e-6))
    U = np.array(U, F); W = np.cross(D, U); S, A = np.empty(len(P), F), np.empty(len(P), F)
    for a in range(0, len(P), 30000):
        q = P[a:a + 30000][:, None, :] - s[:-1][None]; t = np.clip((q * D[None]).sum(2), 0, ln); j = ((q - t[..., None] * D[None]) ** 2).sum(2).argmin(1); r = np.arange(len(j)); e = q[r, j]; S[a:a + 30000] = S0[j] + t[r, j]; A[a:a + 30000] = np.arctan2((e * W[j]).sum(1), (e * U[j]).sum(1))
    return S, A, float(ln.sum())


def _runs(u, w, gap, long, seed=0):
    """Tubing the way it is laid on a sign: long hairpins side by side, all their straight runs `gap` apart.  -> studs to the middle of the nearest tube, a number for each hairpin, studs along it"""
    H_ = 2 * gap; i = np.floor(w / H_); y = w - (i + .5) * H_; L = long * (.75 + .6 * _rnd(i, seed)); x = u + 40 * _rnd(i, seed + 1.3); j = np.floor(x / L); x = x - (j + .5) * L; e = np.maximum(np.abs(x) - (L / 2 - gap), 0); return np.abs(np.hypot(e, y) - gap / 2), _rnd(i * 7.0 + j, seed + 2.1), x


def _spots(P, N, f, seed, hits=None, jitter=.8):
    """The nearest of many marks and where P lies round it, laid flat on the surface.  hits: [(x, y, z) ...], or scattered over every face, f per stud.  -> across, up (studs), its random number, how far it is off the surface"""
    if hits is None:
        u, w, k = _plan(P, N); q = np.stack([u, w], 1) * f + np.array([seed * 5.17 + .3, seed * 2.39 + .7]); g = np.floor(q); t = q - g; best = np.full(len(P), 99.0); x, y, cid = np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P), F)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1): i = (g[:, 0] + a) * 1.31 + (g[:, 1] + b) * 7.77 + k * 31.7; dx, dy = t[:, 0] - a - .5 - (_rnd(i, 1) - .5) * jitter, t[:, 1] - b - .5 - (_rnd(i, 2) - .5) * jitter; d = dx * dx + dy * dy; m = d < best; best = np.where(m, d, best); x, y, cid = np.where(m, dx, x), np.where(m, dy, y), np.where(m, _rnd(i, 4), cid)
        return (x / f).astype(F), (y / f).astype(F), cid, np.zeros(len(P), F)
    C = np.asarray(hits, F).reshape(-1, 3); e = np.stack([length(P - c) for c in C]); k = e.argmin(0); D = P - C[k]; z = v(.05, -.22, .97); up = unit(z - (N @ z)[:, None] * N); x = np.cross(up, N); return (D * x).sum(1), (D * up).sum(1), _rnd(k, seed), np.abs((D * N).sum(1))


_FERN = {}


def _fern(x, y, kind):
    """Studs (for a burn 1 stud in radius) to a branching burn, the mark that a spark leaves when it crawls over a surface.  Six different ones."""
    n = 160
    if not _FERN:
        g = np.linspace(-1.1, 1.1, n); X, Y = np.meshgrid(g, g, indexing="ij")
        for k in range(6):
            rnd = np.random.default_rng(40 + k); G = np.full((n, n), 9.0); segs = []

            def walk(p, a, L, r, deep):
                m = (8, 5, 3)[deep]; side = rnd.choice([-1, 1])
                for i in range(m):
                    a2 = a + rnd.normal() * .42; q = p + L / m * np.array([np.cos(a2), np.sin(a2)]); r2 = r * (.90 if i < m - 1 else .35); segs.append((p, q, r, r2))
                    if deep < 2 and i < m - 1 and (deep == 0 or i % 2 == 0): side = -side; walk(q, a2 + side * rnd.uniform(.55, .95), L * rnd.uniform(.40, .62) * (1 - .06 * i), r2 * .74, deep + 1)
                    p, r = q, r2
            a0 = rnd.uniform(-.2, .2); walk(np.array([-.92, 0.0]), a0, 1.75, .066, 0); walk(np.array([-.92, 0.0]), a0 + rnd.choice([-1, 1]) * 1.9, .42, .045, 1)
            for p, q, r, r2 in segs: e = q - p; t = np.clip(((X - p[0]) * e[0] + (Y - p[1]) * e[1]) / (e @ e), 0, 1); G = np.minimum(G, np.hypot(X - p[0] - t * e[0], Y - p[1] - t * e[1]) - (r + (r2 - r) * t))
            _FERN[k] = G.astype(F)
    a, b = (np.clip((q + 1.1) / 2.2 * (n - 1), 0, n - 1.001) for q in (x, y)); i, j = a.astype(int), b.astype(int); a, b = (a - i).astype(F), (b - j).astype(F); T = np.stack([_FERN[k] for k in range(6)]); g = lambda p, q: T[kind, p, q]; out = (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b
    return out + np.maximum(np.maximum(np.abs(x), np.abs(y)) - 1.08, 0)


def _smear(u, w, seed, cols=(PINK, BLUE), amt=1.0, every=1.75):
    """Neon light lying on dark metal: straight, upright streaks, about `every` studs apart, coloured with a pale middle, that break up into bars towards the bottom like lamps on a wet street.  -> a function that paints them over a colour"""
    def on(col, where=1.0):
        for m, wide in enumerate((1.0, .55)):
            x = u / every + .43 * m + seed * .37; i = np.floor(x); r = _rnd(i, seed + m); x = (x - i - .5 + .36 * (_rnd(i, seed + 4 + m) - .5)) * every; h = 3.6 + 1.8 * r; far = ((w + 9 * _rnd(i, seed + 8 + m)) % h) / h; half = wide * (.15 + .11 * _rnd(i, seed + 2 + m)); fade = step(.04, .34, far) * step(1.0, .80, far); d = np.abs(x) / half
            bars = np.where(far > .55, 1, step(.20, .30, np.abs((w * 2.1 + r) % 1 - .5) + .55 * far)); c = np.where(((_rnd(i, seed + 12) > .5) == bool(m))[:, None], H(cols[0]), H(cols[1])); g = where * amt * fade * bars
            col = mix(col, c * .45, step(1.9, .9, d) * g * .8); col = mix(col, c, step(1.0, .70, d) * g); col = mix(col, c * .30 + .70, step(.42, .20, d) * g * step(.45, .70, far) * .85)
        return col
    return on


# ---------------------------------------------------------------- the surfaces
@recipe(studs=("panel",))
def sheet(base="#1c1b28", lip="#8d92ad", a=PINK, b=BLUE, panel=(1.9, 1.5), glare=.8, seed=0):
    """Black sheet metal in bolted panels, with pink and blue neon smeared down it as on a wet street.  panel: width and height in studs (None leaves the seams out, for round bodies); glare: how much neon lies on it."""
    def paint(P, N, c):
        u, w, k = _plan(P, N)
        if panel is None: u, k = 1.15 * np.arctan2(N[:, 0], N[:, 1]) + .35 * (P[:, 0] + P[:, 1]), k * 0                  # round bodies: the light bends with them instead of jumping from face to face
        col = fillcol(P, base) * (.70 + .60 * fbm(np.stack([u * 1.1, w * .5, k * 3.0], 1).astype(F), 1.0, seed, 3))[:, None]
        if panel is not None:
            pw, ph = panel; r = np.floor(w / ph); x = u + pw * .5 * (r % 2); q = np.floor(x / pw); col = col * (.72 + .62 * _rnd(r * 5.3 + q + k * 2.1, seed))[:, None]; dx, dy = (x / pw - q) * pw, (w / ph - r) * ph
        col = _smear(u, w, seed, (a, b), min(glare, 1))(col, step(.0, .25, 1 - np.abs(N[:, 2]) - .15))
        if panel is not None:
            for d, o in ((dx, pw), (dy, ph)): col = mix(col, H(lip), step(.13, .10, d) * step(.045, .065, d) * .75); col = mix(col, H(SOOT), step(.06, .045, np.minimum(d, o - d)))
            e = np.hypot(np.minimum(dx, pw - dx) - .26, np.minimum(dy, ph - dy) - .26); col = mix(col, H(SOOT), step(.12, .10, e)); col = mix(col, H(lip) * (1 - .45 * step(.02, -.05, dy - np.where(dy < ph / 2, .26, ph - .26)))[:, None], step(.085, .07, e))
        return mix(mix(col, H(SOOT), .6 * c["cav"]), H(lip), np.clip(1.2 * c["edge"], 0, .95))
    return paint


@recipe
def dusk(base="#262036", a=PINK, b=BLUE, spread=.22, seed=0):
    """A body with no light of its own: violet black, cut by one hard edge of pink light from above and one of blue from below.  Faces, hands, necks, plain round limbs.
    spread: how much of it the light covers.  At .22 only the shoulders of each shape catch it, so the body stays black and the tubes on it read; .5 suits a face or a hand by itself, but a whole body turns pink."""
    def paint(P, N, c):
        n = noise(P, .9, seed) - .5; m = noise(P, 2.6, seed + 4) - .5; col = fillcol(P, base) * (.75 + .55 * fbm(P, 1.4, seed + 2, 2))[:, None]; t = N[:, 2] * .72 + N[:, 0] * .52 + N[:, 1] * .20 + .30 * n + .10 * m + .13 * np.sin((P[:, 2] - .8 * P[:, 0] - .6 * P[:, 1]) * 1.5 + seed); e = 1 - spread
        col = mix(col, H(a) * .30, step(e - .17, e - .13, t)); col = mix(col, H(a) * .70, step(e, e + .04, t)); col = mix(col, H("#ff9cc2"), step(e + .42, e + .46, t) * .7); t = -t + .10; col = mix(col, H(b) * .40, step(e - .10, e - .06, t)); col = mix(col, H(b) * .80, step(e + .10, e + .14, t))                # never as bright as a lit tube
        return mix(mix(col, H(SOOT), .75 * c["cav"] + .3 * (1 - c["ao"])), H("#ff8fbb"), .5 * c["edge"])
    return paint


@recipe
def signface(base=PINK, line=LIME, bare=BLACK, pale="#ffd9e8", gap=.56, long=3.6, peel=.6, fade=.6, seed=0):
    """Old sign panel: strong colour bleached by the sun, clean dark tracks in hairpins where the tubes were torn off, and paint peeling off black iron in big flakes."""
    def paint(P, N, c):
        u, w, k = _plan(P, N); col = mix(fillcol(P, base), H(pale), step(.30, .85, fbm(P, .55, seed, 3)) * fade); col = col * (.86 + .22 * stretched(P, (0, 0, 1), 3.2, .25, seed + 1))[:, None]
        d, cid, x = _runs(u + 3.1 * seed, w + .37 * seed, gap, long, seed); on = cid > .12; col = mix(col, H(bare), step(.145, .115, d) * on); col = mix(col, H(line), step(.065, .040, d) * on * .95)
        f = fbm(P, 1.05, seed + 6, 3) + .10 * c["edge"]; t = .72 - .20 * peel; col = mix(col, H("#fff3f8"), step(t - .025, t - .012, f)); col = mix(col, H(bare) * (.8 + .9 * noise(P, 2.0, seed + 7))[:, None], step(t, t + .012, f)); return mix(mix(col, H(SOOT), .7 * c["cav"]), H(pale), .55 * c["edge"])
    return paint


@recipe
def temper(base="#7f869c", straw="#d09c38", plum="#a32c86", blue="#2c49c4", size=1.35, seed=0):
    """Steel plates burnt together: a fat silver weld along every joint and the colours of the heat beside it, straw, magenta and blue, fading out into bare grey."""
    def paint(P, N, c):
        w = np.stack([noise(P, .8, seed + 40 + i) for i in range(3)], 1) - .5; f = .46 / size; _, g, cid = cells(P + w * .30, f, seed); a = unit(np.cross(N, v(.31, .23, .92))).astype(F); b = np.cross(N, a).astype(F); q = [(cells(P + w * .30 + t * F(.05), f, seed)[1] - g) / (f * .1) for t in (a, b)]; d = g / f * .5 / np.clip(np.hypot(*q), .30, 1)      # as wide where a seam runs along the surface as where it goes straight in
        e = d + .10 * (noise(P, 2.4, seed + 3) - .5); col = fillcol(P, base) * (.55 + .30 * cid + .42 * stretched(P, (.3, .2, 1), 4.2, .35, seed + 2))[:, None]
        for h, r in (("#6c86bd", .47), (blue, .385), (plum, .285), (straw, .205)): col = mix(col, H(h), step(r, r - .05, e))
        col = mix(col, H("#241620"), step(.155, .135, d)); s = np.abs(((P @ v(.62, .47, .63)) / .30 + 2.5 * d) % 1 - .5) * 2; col = mix(col, H("#f4f5fc") * (.50 + .55 * step(.05, .6, s))[:, None], step(.115, .095, d))
        return mix(mix(col, H(SOOT), .7 * c["cav"]), H("#e8ecfa"), .8 * c["edge"])
    return paint


@recipe
def zinc(base="#635c84", dark="#2b2542", light="#b3a9d4", a=PINK, b=BLUE, flake=1.0, runs=.4, glint=.28, seed=0):
    """Galvanised steel at night: big flat crystals, each its own violet grey, some of them turned so that they catch the pink or the blue of a sign, with black drip marks from the bolts.  Poles, ladders, brackets, ribs.  glint: share of the crystals with colour in them; keep some, or it is the plain silver of the Hall of Mirrors."""
    def paint(P, N, c):
        w = np.stack([noise(P, 1.5, seed + 40 + i) for i in range(3)], 1) - .5; d, g, cid = cells((P + w * .22) / F(flake), (1.9, 1.9, 1.5), seed); t = (cid * 7.31) % 1; col = mix(fillcol(P, dark), H(base), step(.0, .55, t)); col = mix(col, H(light), step(.62, .95, t)); y = _rnd(cid * 57, seed); w_ = .50 * np.clip(.45 + .55 * t, 0, 1); col = mix(mix(col, H(a), w_ * (y < glint * .5)), H(b), w_ * (y > 1 - glint * .5)); q = cid * 40; s = np.sin((P[:, 0] * np.cos(q) + P[:, 1] * np.cos(q) * .6 + P[:, 2] * np.sin(q)) * 11 / flake); col = col * (1 + .10 * np.sign(s) * step(.05, .3, np.abs(s)))[:, None]
        r = stretched(P, (0, 0, 1), 3.4, .30, seed + 5, 2); col = mix(col, H("#1a1722"), step(.74 - .18 * runs, .79 - .18 * runs, r) * .85); return mix(mix(col, H(SOOT), .7 * c["cav"]), H("#f4f7ff"), .85 * c["edge"])
    return paint


@recipe(studs=("path", "c0"))
def cable(base="#1f1d29", tracer=LIME, tape=PINK, tape2=BLUE, path=None, axis=(0, 0, 1), c0=(0, 0, 0), every=2.1, turn=1.7, seed=0):
    """Thick rubber cable: matt black, one bright tracer winding round it, and wraps of coloured tape.  Give it the path it was made from."""
    def paint(P, N, c):
        s, a, L = _along(P, path, axis, c0); col = fillcol(P, base) * (.72 + .55 * fbm(P, 1.6, seed, 2))[:, None]; col = mix(col, H("#5d5a78"), step(.62, .80, N[:, 2] + .25 * (noise(P, 1.2, seed + 1) - .5)) * .8)
        q = np.abs((s / turn + a / (2 * np.pi)) % 1 - .5); col = mix(col, H(tracer), step(.105, .085, q)); i = np.floor(s / every); m = (.3 + .4 * _rnd(i, seed)) * every; d = np.abs(s - i * every - m) - (.17 + .10 * _rnd(i, seed + 3)); on = _rnd(i, seed + 5) > .25; t = np.where((_rnd(i, seed + 7) > .45)[:, None], H(tape), H(tape2)); lap = np.abs(((s + .06 * a) / .17) % 1 - .5) * 2
        col = mix(col, H(SOOT), step(.06, .04, d) * on); col = mix(col, t * (.70 + .38 * lap)[:, None], step(.01, -.01, d) * on); return mix(mix(col, H(SOOT), .7 * c["cav"]), H("#8a86a8"), .6 * c["edge"])
    return paint


@recipe(studs=("path", "c0"))
def dead(base="#cfd0e2", shade="#8683a4", burnt="#17131d", path=None, axis=(0, 0, 1), c0=(0, 0, 0), end=.45, flaked=.5, seed=0):
    """A tube that has gone out: milky glass with one hard glare down it, its powder flaked off in patches, burnt black towards the ends.  Dead tubes, splintered glass, teeth, broken bulbs."""
    def paint(P, N, c):
        u, w, _ = _plan(P, N); col = mix(fillcol(P, shade), H(base), step(.30, .50, noise(P, .9, seed) + .20 * N[:, 2])); x = (u * .8 + w * .45) / 1.3 + .3 * noise(P, .6, seed + 1); flat = step(.80, .94, np.max(np.abs(N), 1)); col = mix(col, H("#ffffff"), np.maximum(step(.0, .03, x % 1) * step(.20, .17, x % 1), step(.25, .27, x % 1) * step(.33, .31, x % 1)) * flat * .85)
        f = fbm(P, (1.9, 1.9, 1.3), seed + 3, 2); t = .74 - .20 * flaked; col = mix(col, H("#f7f6ff"), step(t - .05, t - .03, f)); col = mix(col, H("#3b3750"), step(t, t + .02, f)); col = mix(col, H("#8f8bb0"), step(t + .035, t + .055, f) * .7); g = N @ unit(v(.42, .62, .66)); col = mix(col, H("#ffffff"), step(.90, .925, g) * (1 - flat))
        b = .95 * c["cav"] + .9 * (1 - c["ao"])
        if path is not None: s, _, L = _along(P, path); e = np.minimum(s, L - s) + .18 * (noise(P, 2.4, seed + 6) - .5); b = b + step(end, end * .45, e)
        return mix(mix(col, H(burnt), np.clip(b, 0, 1)), H("#ffffff"), .6 * c["edge"] * (1 - np.clip(b, 0, 1)))
    return paint


@recipe(studs=("path", "c0"))
def copper(base="#d9623a", light="#ffb27c", dark="#3a1016", green="#3fae8a", path=None, axis=(0, 0, 1), c0=(0, 0, 0), strand=.26, twist=.55, wound=False, seed=0):
    """Bare copper: fat bright strands twisted together, with near-black grooves.  wound=True lays the wire round and round as on a coil.  Stripped cable, claws, windings."""
    def paint(P, N, c):
        s, a, _ = _along(P, path, axis, c0); t = (s / strand + a / (2 * np.pi)) if wound else (3 * a / (2 * np.pi) + s * twist / strand * .5); x = np.abs(t % 1 - .5) * 2; i = _rnd(np.floor(t) % 17, seed); col = fillcol(P, base) * (.78 + .30 * i + .20 * noise(P, 1.8, seed))[:, None]; col = mix(col, H(dark), step(.40, .80, x) * .55); col = mix(col, H(light), step(.40, .28, x) * .85); col = mix(col, H("#fff0dc"), step(.14, .07, x) * (.35 + .65 * step(.45, .6, noise(P, 1.1, seed + 8)))); col = mix(col, H(dark), step(.74, .86, x)); col = mix(col, H(green), step(.62, .72, fbm(P, 1.3, seed + 3, 2)) * .7)
        return mix(mix(col, H(dark) * .5, .7 * c["cav"] + .3 * (1 - c["ao"])), H(light), .7 * c["edge"])
    return paint


@recipe
def lacquer(base=PINK, deep=None, milk="#dcdcec", chip=.5, shine=1.0, seed=0):
    """Bulb glass dipped in paint: deep, wet colour with a bent window of light on every bulge, flaking off to milky glass, blackened where it is hottest."""
    dp = H(deep) if deep else H(base) * .38

    def paint(P, N, c):
        col = mix(np.repeat(dp, len(P), 0).astype(F), H(base), step(.10, .62, .5 + .42 * N[:, 2] + .30 * (noise(P, .8, seed) - .5))); g = N @ unit(v(.50, .55, .67)); h = N[:, 2] - .25 * N[:, 0]; col = mix(col, H("#ffffff"), step(.80, .83, g) * (1 - step(.62, .66, h) * step(.75, .71, h)) * .92 * shine); col = mix(col, H("#ffffff"), step(-.62, -.66, g) * step(-.86, -.80, g) * .45 * shine)
        w = fbm(P, 1.35, seed + 4, 3) + .08 * c["edge"]; t = .74 - .20 * chip; col = mix(col, H(base) * .22, step(t - .04, t - .015, w)); col = mix(col, H(milk) * (.75 + .3 * noise(P, 2, seed + 5))[:, None], step(t, t + .02, w)); col = mix(col, H("#221c2c"), step(t + .10, t + .13, w)); return mix(mix(col, H(SOOT), .7 * c["cav"] + .25 * (1 - c["ao"])), H("#ffffff"), .7 * shine * c["edge"])
    return paint


@recipe(studs=("hits", "spread"))
def flashover(base="#6f7698", dark="#454a68", burn="#0c0a12", hot=PINK, hits=None, spread=1.1, amount=1.0, oil=.5, seed=0):
    """Transformer enamel after a flashover: cold grey paint with black ferns burnt into it where the current crawled across, pink hot in the middle, and oil weeping down.  hits: where it struck [(x, y, z) ...] on the surface; spread: size of a fern in studs."""
    def paint(P, N, c):
        col = mix(fillcol(P, dark), H(base), step(.25, .62, fbm(P, .8, seed, 3))); col = lighten(col, step(.62, .72, stretched(P, (0, 0, 1), 2.4, .3, seed + 2)) * .5, 1.25, .04); r = stretched(P, (0, 0, 1), 2.6, .22, seed + 5, 2) + .06 * N[:, 2]; t = .74 - .2 * oil; col = mix(col, H("#1b1826"), step(t, t + .03, r) * .9)
        x, y, cid, off = _spots(P, N, .60 / spread, seed + 1, hits, .4); on = (cid < amount) * 1.0 if hits is None else step(.6, .4, off / spread); a = (cid - .5) * 1.5 + 1.57 + np.pi * (cid > .5); q = 1 / spread; X, Y = (x * np.cos(a) - y * np.sin(a)) * q, (x * np.sin(a) + y * np.cos(a)) * q; d = _fern(X, Y, (cid * 5.99).astype(int)) * spread; rr = np.hypot(X, Y)
        col = mix(col, H("#e9e2f4"), step(.13, .07, d) * step(1.15, .8, rr) * on * .55); st = np.hypot(X + .92, Y) * spread + .10 * (noise(P, 3.0, seed + 9) - .5); col = mix(col, H(burn), np.maximum(step(.03, .0, d), step(.34, .28, st)) * on); col = mix(col, H(hot), np.maximum(step(-.030, -.050, d) * step(.9, .3, st), step(.20, .15, st)) * on); col = mix(col, H("#ffe3ee"), step(.11, .07, st) * on); return mix(mix(col, H(SOOT), .7 * c["cav"]), H("#c9cfe6"), .75 * c["edge"])
    return paint


@recipe
def carpet(base="#17112b", cols=(PINK, LIME, BLUE, "#ffb01f"), size=1.0, busy=.9, wear=.35, seed=0):
    """Arcade carpet: midnight purple strewn with loose squiggles, broken rings, dots and bars in every sign colour, worn through in places.  Waistcoats, curtains, seats, costumes."""
    C = np.concatenate([H(q) for q in cols])

    def paint(P, N, c):
        col = fillcol(P, base) * (.8 + .5 * fbm(P, 1.2, seed, 2))[:, None]
        free = np.ones(len(P), F)
        for f, s in ((.72 / size, 3), (1.05 / size, 9)):
            x, y, cid, off = _spots(P, N, f, seed + s, None, .5); a = _rnd(cid * 97, 1) * 6.28; X, Y = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a); q = (.95 if s == 3 else .62) * size; X, Y = X / q, Y / q; r = np.hypot(X, Y); k = np.floor(_rnd(cid * 53, 2) * 4).astype(int)
            wave = np.hypot(np.maximum(np.abs(X) - .56, 0), (Y - .085 * np.sin(X * 11.2)) / np.sqrt(1 + (.95 * np.cos(X * 11.2)) ** 2)); ring = np.abs(r - .27); bar = np.hypot(np.maximum(np.abs(X) - .24, 0), Y); dot = r - .06; d = np.choose(k, [wave, ring, bar, wave if s == 3 else dot]) * q; on = (cid < busy) * free; t = np.floor(_rnd(cid * 31, 3) * len(cols)).astype(int).clip(0, len(cols) - 1); h = .085 * size
            col = mix(col, H("#070512"), step(h + .05, h + .03, d) * on); col = mix(col, C[t], step(h, h - .02, d) * on); free = free * step(h + .06, h + .10, d + 9 * (1 - on))
        w = fbm(P, 1.0, seed + 8, 3); t = .80 - .22 * wear; col = mix(col, H("#5a4f78") * (.7 + .5 * noise(P, 3, seed + 6))[:, None], step(t, t + .05, w) * .85); return mix(mix(col, H("#070512"), .65 * c["cav"] + .3 * (1 - c["ao"])), H("#8f7fc0"), .35 * c["edge"])
    return paint


@recipe
def apron(base="#7d6b86", dark="#4a3c55", burn="#120d16", ash="#e6dcec", bead="#ffb27c", burns=.75, seed=0):
    """Welder's hide: dusty mauve suede, shot full of holes with burnt black rims and a ring of ash, and dark runs where hot metal rolled off it."""
    def paint(P, N, c):
        col = mix(fillcol(P, dark), H(base), step(.25, .65, fbm(P, 1.3, seed, 3))); r = stretched(P, (0, 0, 1), 3.0, .30, seed + 3, 2); col = mix(col, H(dark) * .6, step(.60, .68, r) * .8)
        x, y, cid, off = _spots(P, N, .42, seed + 5, None, .5); on = (cid < burns); r = np.hypot(x, y); n = 15 + np.floor(4 * _rnd(cid * 5, 1)); t = (np.arctan2(y, x) / (2 * np.pi) + cid) * n; i = np.floor(t); e = np.abs(t - i - .5 + .3 * (_rnd(i + cid * 77, 2) - .5)) * 2 * np.pi / n * r; far = .45 + .60 * _rnd(i + cid * 31, 3)
        col = mix(col, H("#221629"), step(.62, .20, r + .25 * (noise(P, 2.4, seed + 8) - .5)) * on * .9); ray = e - .060 * step(1.05, .55, r / far); col = mix(col, H(burn), step(.05, .02, ray) * step(1.05, 1.0, r / far) * on); col = mix(col, H(bead), step(.075, .05, np.hypot(e, np.maximum(np.abs(r - far * 1.32) - .11, 0))) * (_rnd(i + cid * 13, 6) > .35) * on); col = mix(col, H(ash) * .62, step(.42, .36, r + .16 * (noise(P, 3.2, seed + 6) - .5)) * step(.45, .55, noise(P, 1.7, seed + 7)) * on); col = mix(col, H(burn), step(.33, .27, r + .12 * (noise(P, 3.2, seed + 9) - .5)) * on)
        return lighten(mix(col, H("#150f1a"), .7 * c["cav"] + .3 * (1 - c["ao"])), .6 * c["edge"], 1.35, .10)
    return paint


@recipe
def concrete(base="#7d6c8c", dark="#352b42", stones=("#d9cbe6", "#a58fbe", "#5e4c78"), broken=.6, seed=0):
    """Lump of footing torn out of the ground with the pole still in it: smooth grey skin, and where it broke off a dark face full of pebbles."""
    S = np.concatenate([H(q) for q in stones])

    def paint(P, N, c):
        col = fillcol(P, base) * (.74 + .42 * fbm(P, 1.0, seed, 3))[:, None]; b = fbm(P, .75, seed + 2, 3) + .22 * c["edge"]; t = .70 - .26 * broken; hole = step(t, t + .012, b); w = np.stack([noise(P, 2.2, seed + 40 + i) for i in range(3)], 1) - .5; d, g, cid = cells(P + w * .2, 2.1, seed + 3); br = fillcol(P, dark) * (.75 + .3 * noise(P, 2, seed + 4))[:, None]; e = d / (.36 + .16 * _rnd(cid * 91, 1)); st = S[np.floor(_rnd(cid * 41, 2) * len(stones)).astype(int).clip(0, len(stones) - 1)]
        br = mix(br, H("#1c1924"), step(1.18, 1.05, e) * .8); br = mix(br, st * (.72 + .40 * step(1, .2, e))[:, None], step(1.02, .94, e)); col = mix(col, H("#f0edf6"), step(t - .035, t - .015, b) * .8); col = mix(col, br, hole); return mix(mix(col, H("#121019"), .75 * c["cav"] + .3 * (1 - c["ao"])), H("#f0edf6"), .5 * c["edge"] * (1 - hole))
    return paint


# ---------------------------------------------------------------- light
def _gas(gas):
    """The three tones of one gas: white hot middle, the colour, and the dim glow round it."""
    g = hexrgb(GASES.get(gas, gas) if isinstance(gas, str) else gas); return (g * .22 + .78)[None], g[None], (g * .30 + np.array([.02, .0, .05], F))[None]


@recipe(studs=("path", "at", "hub", "end", "gap", "long"))
def neon(gas=PINK, path=None, at=None, face=(0, 1, 0), hub=None, end=.18, gap=.42, long=2.6, back="#0d0714", dark=0.0, seed=0):
    """Lit neon.  With the path of a tube it has a white-hot line along the side that looks to `face` and its back, strong colour beside it, and black ends (tube() passes all that by itself).  With at=(x, y, z) it is rings round that point, for eyes and targets.  Otherwise it is a dark window full of hairpin tubes.
    gas: any colour, or pink, lime, blue.  hub: a point in the middle of the body, for tubes that run round it: the white line then faces away from it.  dark: share of the tube that flickers out.  gap: between rings or hairpins, in studs."""
    hot, mid, low = _gas(gas)

    def paint(P, N, c):
        n = len(P)
        if path is not None:
            s, _, L = _along(P, path); f = np.abs(N @ unit(np.asarray(face, F))) if hub is None else (N * unit((P - np.asarray(hub, F)) * F([1, 1, .35]))).sum(1); col = mix(np.repeat(mid * .80, n, 0), mid, step(.10, .5, f)); col = mix(col, hot, step(.86, .95, f)); q = noise(np.stack([s * .9, s * 0, s * 0], 1).astype(F), 1.0, seed + 2); col = mix(col, low, step(1 - dark, .97 - dark, 1 - q) * (dark > 0) * .85)
            if end: e = np.minimum(s, L - s); col = mix(col, H("#05030a"), step(end, end * .7, e))
            return col
        if at is not None: q = P - np.asarray(at, F); d = length(q - (q @ unit(np.asarray(face, F)))[:, None] * unit(np.asarray(face, F))) if np.linalg.norm(face) else length(q); d = np.abs((d / gap) % 1 - .5) * gap
        else: u, w, _ = _plan(P, N); d, cid, x = _runs(u + 1.7 * seed, w, gap, long, seed)
        col = mix(np.repeat(H(back), n, 0).astype(F), low, step(gap * .55, gap * .22, d)); col = mix(col, mid, step(gap * .34, gap * .22, d)); return mix(col, hot, step(gap * .15, gap * .07, d))
    paint.lit = 1.0; return paint


@recipe
def lamp(gas=PINK, face=(0, 1, 0), seed=0):
    """One small lit bulb: white hot where it faces you, strong colour round the edge."""
    hot, mid, low = _gas(gas)

    def paint(P, N, c): f = N @ unit(np.asarray(face, F)); return mix(mix(np.repeat(mid * .62, len(P), 0).astype(F), mid, step(-.2, .35, f)), hot, step(.55, .80, f))
    paint.lit = 1.0; return paint


@recipe(studs=("at",))
def arc(gas=BLUE, at=None, arms=5, size=1.0, back="#070414", seed=0):
    """Loose electricity: white-hot branches that crawl outwards through deep colour and split on the way.  For big glowing areas: a burst transformer, a torch, a window, a weak spot.  at: where it starts."""
    hot, mid, low = _gas(gas)

    def paint(P, N, c):
        if at is None: x, y, cid, _ = _spots(P, N, .36 / size, seed, None, .4)
        else: x, y, cid, _ = _spots(P, N, 1, seed, [at])
        r = np.hypot(x, y) / size; a = np.arctan2(y, x) + cid * 6.28; k = np.zeros(len(P), F); d = np.full(len(P), 9, F); wob = lambda s, f, m: (noise(np.stack([r * f, np.cos(a) * m + 3, np.sin(a) * m + cid * 9], 1).astype(F), 1.0, seed + s) - .5)
        for n, s, r0, w in ((arms, 1, 0, .070), (arms * 2, 2, .85, .045)): t = (a + 1.15 * wob(s, 1.5, .9) + .42 * wob(s + 5, 3.8, 1.6)) / (2 * np.pi) * n; e = np.abs(t % 1 - .5) * 2 * np.pi / n * r * size - w * (1.1 - .35 * np.clip(r, 0, 2)) * size * step(r0, r0 + .25, r + .001); d = np.minimum(d, np.where(r > r0, e, 9))
        col = mix(np.repeat(H(back), len(P), 0).astype(F), low, step(2.3, .3, r)); col = mix(col, mid, step(.13 * size, .05 * size, d)); col = mix(col, mid, step(.38, .26, r)); return mix(col, hot, np.maximum(step(.012 * size, -.014 * size, d), step(.20, .14, r)))
    paint.lit = 1.0; return paint


@recipe(studs=("path",))
def filament(hot="#fffbe6", mid="#ff8a4a", cool="#ff1f78", path=None, pitch=.30, seed=0):
    """Glowing wire: white hot in the middle of its length, cooling through orange to pink at both ends, wound tight.  For the coil inside a broken bulb."""
    def paint(P, N, c):
        if path is not None: s, a, L = _along(P, path); x = np.abs(2 * s / L - 1)
        else: s, a = P[:, 2], np.arctan2(P[:, 1], P[:, 0]); x = np.clip(np.abs(noise(P, .7, seed) - .5) * 2.4, 0, 1)
        col = mix(mix(fillcol(P, hot), H(mid), step(.25, .62, x)), H(cool), step(.62, .95, x)); return mix(col, col * np.array([.80, .42, .40], F), step(.55, .80, np.abs(((s + .06 * a) / pitch) % 1 - .5) * 2) * .8)
    paint.lit = 1.0; return paint


STYLE = Style("neon",
    dict(pink=PINK, lime=LIME, blue=BLUE, black=BLACK, soot=SOOT, steel=STEEL, hot="#ffd9e8", mid=PINK, cool="#5a0d3a"),
    dict(
        skin=("sheet", {}),
        skin2=("dusk", {}),
        plate=("signface", dict(base="pink", line="lime")),
        trim=("temper", {}),
        cloth=("carpet", {}),
        wood=("wood", dict(base="#8d879c", dark="#26202f", light="#d6cfe2")),
        bone=("dead", dict(flaked=.3)),
        claw=("copper", {}),
        dark=("plain", dict(base="#0b0911")),
        rope=("cable", {}),
        glow=("neon", dict(gas="mid")),
        eye=("neon", dict(gas="lime", gap=.30))),
    Look(ao=.50, cav=.38, edge=.55, top=.12, cool=(.94, .90, 1.12), relief=.4))


# ---------------------------------------------------------------- starting rigs
START = dict(arrow="arrow(height=12.5)                       # brings its own slam and sweep; the arrow runs along rig.size['path']",
             booth="booth(height=12.5)                       # the part Body is the booth, box in rig.size['booth'], window in rig.size['window']")


def arrow(height=12.5, legs=.17, stance=1.0, lean=1.0, thick=1.0):
    """A bent arrow on two short pole legs, hinged in three places so that it can fold right over in front of itself.  It has no arms, so it brings ARROW_CLIPS along: fold_over as the slam, swat as the sweep.
    Parts, from the feet up: LowerTorso (joint Root), UpperTorso (joint Waist), Neck, Head (the arrow head), and two legs as in humanoid.  Hinges run from left to right.
    rig.size["path"]: five points through the arrow: hips, first hinge, second hinge, the bend, and the tip, which points forwards and down.  lean: how far the bend hangs over in front; stance: how far apart the legs are; legs: their length as a share of the height, .15 to .22."""
    H = float(height); g = Rig("biped", H); hz = legs * H; r = .042 * H * thick; an = .19 * hz; pts = [(0, 0, hz + .03 * H), (0, -.035 * H * lean, .36 * H), (0, -.050 * H * lean, .66 * H), (0, .075 * H * lean, .885 * H), (0, .385 * H * lean, .70 * H)]; g.size = dict(height=H, legs=legs, foot=1.0, stance=stance, hip_z=hz, bulk=thick, path=pts, head=.09 * H, torso=(pts[1][2], pts[2][2]), shoulders=.10 * H, hunch=0.0, H=H)
    g.add("Root", None, pts[0], "LowerTorso", dict(x=(-100, 95), y=(-180, 180), z=(-60, 60)), r=2.0 * r); g.add("Waist", "Root", pts[1], "UpperTorso", dict(x=(-105, 50), y=(-50, 50), z=(-35, 35)), r=1.5 * r); g.add("Neck", "Waist", pts[2], limits=dict(x=(-100, 60), y=(-45, 45), z=(-35, 35)), r=1.4 * r); g.add("Head", "Neck", pts[3], limits=dict(x=(-80, 70), y=(-45, 45), z=(-35, 35)), r=1.3 * r); g.heads = [dict(neck="Neck", head="Head", jaw=None, lag=0.0, side=1)]
    for s, n in ((-1, "Left"), (1, "Right")): x = s * .095 * H * stance; add_leg(g, n, "Root", (x, 0, hz), (x * 1.08, .012 * H, hz * .57), (x * 1.10, -.004 * H, an), (1.15 * r, r, .9 * r), .085 * H, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5); g.limit(n + "UpperLeg", x=(-70, 110)).limit(n + "LowerLeg", x=(-138, 22))
    g.clips = dict(ARROW_CLIPS); return g


def _down(rig, deg, share=(1.0, .50, .20)):
    """Waist, Neck and Head turned forward together by `deg` in all."""
    k = deg / sum(share); return [-k * q for q in share]


def fold_over(rig, pace=1.0, reach=92):
    """Slam of the arrow: it sinks, rears up straight with its point in the air, hangs there, and folds at all three hinges until the point goes into the floor in front of it.  reach: degrees the arrow head turns in all, so that it comes down like a pick; the point stops at the floor by itself."""
    p = pace * (rig.H / 11) ** .5; up, hit = 1.7 * p, 2.02 * p; rel, T = hit + .85 * p, hit + 2.5 * p; L = motion.scale(rig); y = -.16 * L; w, n, h = -.92 * reach, -.34 * reach, .26 * reach
    body = lambda t: motion.tracks(t, pos=[(0, (0, y, 0)), (.55 * up, (0, y - .34 * L, .25 * L)), (up, (0, y - .02 * L, .55 * L)), (hit, (0, y - .40 * L, -.35 * L), "in"), (rel, (0, y - .38 * L, -.35 * L)), (T, (0, y, 0))], rot=[(0, 0), (.55 * up, -4), (up, 9), (hit, -9, "in"), (rel, -9), (T, 0)], Waist=[(0, -6), (.45 * up, -20), (up, 24), (up + .12 * p, 25), (hit, w, "in"), (rel, w), (rel + .7 * p, .55 * w), (T, -6)], Neck=[(0, 4), (.45 * up, -14), (up, 26), (hit, n, "in"), (rel, n), (T, 4)], Head=[(0, 0), (.5 * up, -10), (up, 34), (up + .12 * p, 36), (hit, h, "in"), (rel, h), (T, 0)])
    A, _ = motion.bake(rig, "slam", T, motion.grid(T, (up, hit + .12 * p), hit), body, lambda l, t: (np.zeros(3), 0), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(hit - .06 * p, 3), round(hit + .12 * p, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=round(up, 3), name="Swing"), dict(t=round(hit, 3), name="Slam"), dict(t=round(rel, 3), name="Release"), dict(t=round(T, 3), name="Recovered")]); return motion.mark_hit(rig, A, hit, ["Head"])


def swat(rig, pace=1.0, drop=84, wide=1.0):
    """Sweep of the arrow: it bows until the point is at the height of a player, twists right back to its left and swings the whole head across in front.  drop: degrees it bows; wide: how far it swings."""
    p = pace * (rig.H / 11) ** .5; up = 1.6 * p; end = up + .85 * p; mid = (up + end) / 2; T = end + 1.8 * p; L = motion.scale(rig); y = -.16 * L; w, n, h = _down(rig, drop, (1.0, .34, .10)); q = wide; z = 34 * q * min(1, (rig.size["legs"] / .17) ** 2 / rig.size["stance"])                            # short or wide-set legs cannot twist as far
    body = lambda t: motion.tracks(t, pos=[(0, (0, y, 0)), (up, (-.2 * L, y - .34 * L, .25 * L)), (mid, (0, y - .40 * L, 0)), (end, (.2 * L, y - .34 * L, 0)), (T, (0, y, 0))], rot=[(0, 0), (up, (0, z, 4)), (mid, 0), (end, (0, -z, -4)), (T, 0)], Waist=[(0, -6), (.5 * up, (.55 * w, 8 * q, 0)), (up, (.92 * w, 14 * q, 24 * q)), (mid, w), (end, (.94 * w, -14 * q, -26 * q)), (end + .35 * p, (.90 * w, -12 * q, -22 * q)), (T, -6)], Neck=[(0, 4), (up, (n, 0, 20 * q)), (mid, n), (end, (n, 0, -22 * q)), (T, 4)], Head=[(0, 0), (up, (h, 0, 12 * q)), (mid, h), (end, (h, 0, -14 * q)), (T, 0)])
    A, _ = motion.bake(rig, "sweep", T, motion.grid(T, (up, end), mid), body, lambda l, t: (np.zeros(3), 0), windUpEnds=round(up, 3), hitTime=round(mid, 3), hitWindow=[round(up + .1 * p, 3), round(end, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=round(up, 3), name="Swing"), dict(t=round(end, 3), name="SwingEnd"), dict(t=round(T, 3), name="Recovered")]); return motion.mark_hit(rig, A, mid, ["Head"], path=True)


ARROW_CLIPS = dict(slam=fold_over, sweep=swat)


def booth(height=12.5, wide=1.0, sill=.50, arm=.53, head=1.15, legs=.33, reach=.26):
    """A ticket booth on four pole legs, with somebody leaning out of its window on arms far too long.  The part Body is the whole booth up to the roof; UpperTorso, Neck, Head, Jaw and two arms lean out in front of it.
    rig.size["booth"]: (middle, half sizes) of the box to build round, without the roof; rig.size["window"]: (middle, half width, half height) of the hole in its front.  sill: height of the counter, arm: length of the arms, legs: height of the floor of the booth, .30 to .34 (longer ones fold wrongly in the death), all as shares of the height; reach: how far out the feet stand."""
    H = float(height); w = .150 * H * wide; g = multileg(height=H, legs=4, body=legs, reach=reach, knee=.18, gap=90, hips=.155 * wide, upper=False, thin=1.05); top = .885 * H; lo = (legs - .035) * H; box_ = (np.array([0, 0, (lo + top) / 2]), np.array([w, w * .92, (top - lo) / 2])); win = (np.array([0, w * .92, (sill * H + .80 * H) / 2]), w * .74, (.80 - sill) * H / 2); g.size.update(booth=box_, window=win)
    upper_body(g, "Root", (0, w * .80, sill * H + .005 * H), .665 * H, .118 * H, arm * H, 1, head, .95, True, .74, .62, "", .80 * H); g.limit("Waist", x=(-70, 26), y=(-50, 50))
    for i in "1234": g.limit("Leg%sUpper" % i, x=(-105, 105)).limit("Leg%sLower" % i, x=(-150, 150))
    g.clips = dict(BOOTH_CLIPS); return g


BOOTH_CLIPS = dict(slam=dict(arm="Both", bend=.9), sweep=dict(arm="Right"), stagger=dict(back=.55))


# ---------------------------------------------------------------- shapes
class Bits:
    """Several meshes with their paints that belong together.  Move the lot with .at(centre, rotation, scale) or .flip(), join with +, and give it to a creature with .put(cr, part, light="Glow_Something")."""
    def __init__(self, *items): self.items = [q for q in items if q[1] is not None]                                  # (lit?, mesh, paint, crease)

    def __add__(self, o): return Bits(*self.items, *o.items) if isinstance(o, Bits) else self
    __radd__ = __add__

    def _move(self, f, pt, dr):
        def paint(p):
            if not isinstance(p, tuple): return p
            d = dict(p[1])
            for k in ("path", "at", "hub", "c0"):
                if d.get(k) is not None: d[k] = pt(np.asarray(d[k], float))
            for k in ("face", "axis"):
                if d.get(k) is not None: d[k] = dr(np.asarray(d[k], float))
            return p[0], d
        return Bits(*[(lit, f(m), paint(p), cr) for lit, m, p, cr in self.items])

    def at(self, c=(0, 0, 0), R=None, s=1.0): R_ = np.eye(3) if R is None else np.asarray(R, float); return self._move(lambda m: m.at(c, R, s), lambda q: (q * s) @ R_.T + np.asarray(c, float), lambda q: q @ R_.T)
    def flip(self): e = np.array([-1.0, 1, 1]); return self._move(lambda m: m.flip(), lambda q: q * e, lambda q: q * e)

    @property
    def tris(self): return sum(m.tris for _, m, _, _ in self.items)

    def put(self, cr, part, light="Glow_Lines", on=None, seed=None):
        """Adds everything to a creature: what is lit to the mesh `light`, the rest to `part`.  With * in both names it makes a pair (written for the right side)."""
        f = cr.pair if "*" in part else cr.add
        for lit, m, p, crease in self.items:
            if seed is not None and isinstance(p, tuple): p = (p[0], {**p[1], "seed": seed})
            if lit: f(light, m, p, on=on or part, crease=crease)
            else: f(part, m, p, crease=crease, **(dict(on=on) if on else {}))
        return self


_CAP = ("plain", dict(base="#1a1822"))


def rounded(points, bend=.35, per=3, closed=False):
    """The way a glass bender does it: straight runs with every corner turned into a short curve of radius `bend`.  -> points"""
    P = [np.asarray(p, float) for p in points]; n = len(P); out = []
    for i in range(n):
        if not closed and i in (0, n - 1): out.append(P[i]); continue
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; u, w = a - b, c - b; lu, lw = np.linalg.norm(u), np.linalg.norm(w); u, w = u / max(lu, 1e-9), w / max(lw, 1e-9); half = np.arccos(np.clip(u @ w, -1, 1)) / 2; d = min(bend / max(np.tan(half), 1e-3), .48 * lu, .48 * lw)
        if d < .02 or half > 1.52: out.append(b); continue
        for t in np.linspace(0, 1, per + 1): out.append((b + u * d) * (1 - t) ** 2 + 2 * b * t * (1 - t) + (b + w * d) * t * t)
    return out


def loop(c, r, axis=(0, 1, 0), gap=70, turn=0, squash=1.0, m=14):
    """Points of a ring that is not quite closed, for eyes, targets and joints: tube(loop(...), bend=0).  axis: the way it faces; gap: degrees left open, turn: where (0 is on top, 90 on its left).  squash: height / width."""
    M = frame(axis, (0, 0, 1)); a = np.radians(90 + turn + gap / 2 + (360 - gap) * np.arange(m) / (m - 1)); return [np.asarray(c, float) + M @ np.array([r * np.cos(t), r * squash * np.sin(t), 0]) for t in a]


def ear(base, tip, wide=.7, front=(0, 1, 0), lean=.0, m=5):
    """Points of an ear drawn in one line: up one side, round the point, and down the other.  Use tube(ear(...), bend=0, broken=.7) for one that is snapped.  lean: how far the point curls towards the front, in studs."""
    a, b = np.asarray(base, float), np.asarray(tip, float); L = np.linalg.norm(b - a); M = frame(b - a, front); prof = [(0, .36), (.16, .49), (.36, .50), (.58, .40), (.78, .25), (.93, .10)]; pt = lambda t, x: a + M @ np.array([x * wide, lean * t ** 2, t * L]); return [pt(t, x) for t, x in prof] + [pt(1, 0)] + [pt(t, -x) for t, x in prof[::-1]]


def trace(f, points, lift=.14, step_=.45, bend=.3, closed=False):
    """Draws a line on a sculpted body: takes corner points near the surface of f, rounds them, and lays them on it, `lift` studs above.  For tube(trace(...), bend=0, posts=lift, hub=<middle of the body>)."""
    P = rounded(points, bend, closed=closed); P = P + P[:1] if closed else P; out = []
    for a, b in zip(P, P[1:]): n = max(int(np.ceil(np.linalg.norm(b - a) / step_)), 1); out += [a + (b - a) * i / n for i in range(n)]
    return [np.asarray(q, float) for q in snap(f, np.array(out if closed else out + [P[-1]]), lift)]


def _cut(path, t0, t1):
    """The part of a path between two shares of its length."""
    P = np.asarray(path, float); L = np.r_[0, np.cumsum(np.linalg.norm(P[1:] - P[:-1], axis=1))]; a, b = t0 * L[-1], t1 * L[-1]; at = lambda x: np.array([np.interp(x, L, P[:, i]) for i in range(3)]); return [at(a)] + [P[i] for i in range(len(P)) if a + .03 < L[i] < b - .03] + [at(b)]


def _jag(m, n, end, d, amt, seed):
    """Pulls the points of the first or last ring of a swept tube about, so that it ends in splinters."""
    q = np.random.default_rng(seed).uniform(-.25, 1, n) * amt; i = slice(0, n) if end == 0 else slice(len(m.V) - n, len(m.V)); V = m.V.copy(); V[i] += np.asarray(d, F)[None] * q[:, None].astype(F); return mesh.Mesh(V, m.T, False)


def tube(points, r=.11, gas="pink", bend=.35, broken=None, posts=0.0, back=(0, -1, 0), every=1.6, face=(0, 1, 0), hub=None, closed=False, caps=True, dark=0.0, n=6, seed=0):
    """Bent neon tube through the corner points: the line a feature is drawn with.  With n=6: 20 triangles for a straight one, 48 more for every corner, 40 for the black ends.
    r: about .009 times the height of a boss, .025 times the shoulder of a dog.  gas: pink, lime, blue or a colour.  bend: radius of the corners (0 for points that are a curve already).
    broken: 0 to 1, where along it the tube is snapped.  The rest hangs on as dead, splintered glass.  posts: length of the little glass feet that hold it, pointing `back` (or towards hub).
    face: the side you look at it from, which gets the white line; hub: a point inside the body instead, for tubes that run round it.  closed: a full ring without black ends.  dark: share that flickers."""
    P = rounded(points, bend, closed=closed) if bend else [np.asarray(p, float) for p in points]; W = P + P[:1] if closed else P; look = dict(face=face) if hub is None else dict(hub=hub); L = float(np.sum(np.linalg.norm(np.diff(np.array(W), axis=0), axis=1))); sw = lambda q: mesh.sweep(q, r, n, ref=(.13, .2, 1)); u = lambda a, b: unit(np.asarray(b, float) - np.asarray(a, float)); lit = _cut(W, 0, broken) if broken else W; items = []; feet = lit
    if closed and not broken: items.append((1, mesh.sweep(P, r, n, True, ref=(.13, .2, 1)), ("neon.neon", dict(gas=gas, path=W, end=0, dark=dark, seed=seed, **look)), 80))
    else:
        m = sw(lit); d1 = u(lit[-2], lit[-1]); m = _jag(m, n, 1, d1, 2.4 * r, seed) if broken else m; items.append((1, m, ("neon.neon", dict(gas=gas, path=lit, end=0, dark=dark, seed=seed, **look)), 80))
        if broken and broken < .93:
            rest = _cut(W, min(broken + 3.2 * r / L, .95), 1); m = _jag(sw(rest), n, 0, -u(rest[0], rest[1]), 2.8 * r, seed + 1); items.append((0, m, ("neon.dead", dict(path=rest, end=.30, flaked=.6, seed=seed)), 80)); feet = W
        if caps:
            for a, b, on in ((W[0], W[1], True), (W[-1], W[-2], not broken or broken < .93)):
                if on: d = u(a, b); items.append((0, mesh.rod(np.asarray(a) - d * .6 * r, np.asarray(a) + d * 2.2 * r, 1.55 * r, n=n, ch=.35 * r), _CAP, 50))
    if posts:
        Q = np.array(_cut(feet, .06, .94)); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; k = max(int(round(S[-1] / every)), 1); out = None
        for x in (np.arange(k) + .5) / k * S[-1]: q = np.array([np.interp(x, S, Q[:, i]) for i in range(3)]); b = unit(np.asarray(hub, float) - q) if hub is not None else unit(np.asarray(back, float)); out = mesh.rod(q + b * r * .6, q + b * (posts + r * .8), r * .62, r * 1.05, n=5) + out
        items.append((0, out, ("neon.dead", dict(flaked=.1, seed=seed)), 60))
    return Bits(*items)


_S = .27
GLYPHS = dict(                                                       # outlines in a box 1 x 1, for glyph(); all of them stand on their own feet or lie flat, and the closed ones are cracked open
    H=[(0, 0), (_S, 0), (_S, .38), (1 - _S, .38), (1 - _S, 0), (1, 0), (1, 1), (1 - _S, 1), (1 - _S, .63), (_S, .63), (_S, 1), (0, 1)],
    N=[(0, 0), (_S, 0), (_S, .55), (1 - _S, 0), (1, 0), (1, 1), (1 - _S, 1), (1 - _S, .45), (_S, 1), (0, 1)],
    M=[(0, 0), (.24, 0), (.24, .52), (.5, .18), (.76, .52), (.76, 0), (1, 0), (1, 1), (.76, 1), (.5, .56), (.24, 1), (0, 1)],
    A=[(0, 0), (.25, 0), (.33, .28), (.67, .28), (.75, 0), (1, 0), (.68, 1), (.32, 1)],
    U=[(0, 1), (0, .20), (.18, 0), (.82, 0), (1, .20), (1, 1), (1 - _S, 1), (1 - _S, .33), (.66, .25), (.34, .25), (_S, .33), (_S, 1)],
    ARCH=[(0, 0), (_S, 0), (_S, .66), (.36, .75), (.64, .75), (1 - _S, .66), (1 - _S, 0), (1, 0), (1, .80), (.80, 1), (.20, 1), (0, .80)],
    E=[(0, 0), (1, 0), (1, .22), (_S, .22), (_S, .39), (.80, .39), (.80, .61), (_S, .61), (_S, .78), (1, .78), (1, 1), (0, 1)],
    L=[(0, 0), (1, 0), (1, .25), (_S, .25), (_S, 1), (0, 1)],
    K=[(0, 0), (_S, 0), (_S, .32), (.68, 0), (1, 0), (.55, .52), (1, 1), (.68, 1), (_S, .70), (_S, 1), (0, 1)],
    P=[(0, 0), (_S, 0), (_S, .34), (.74, .34), (1, .50), (1, .86), (.82, 1), (0, 1), (0, .77), (.66, .77), (.73, .71), (.73, .63), (.66, .57), (0, .57)],
    ARROW=[(.34, 0), (.5, .13), (.66, 0), (.66, .52), (.94, .52), (.5, 1), (.06, .52), (.34, .52)],
    HEAD=[(.30, 0), (.70, 0), (.70, .36), (1, .30), (.5, 1), (0, .30), (.30, .36)])


def glyph(name, w=1.0, h=1.0):
    """Outline of a sign letter or arrow, w wide and h high round (0, 0), for sign(), mesh.plate or prism.  Names: H N M A U ARCH E L K P ARROW HEAD.  Letters read the right way round from the front (+Y); the two arrows point up, so .at(*along(a, b)) aims them from a to b.
    H, N, M, A, K and ARCH have two uprights that can be legs.  Take care that a row of letters spells nothing, from either side."""
    return [((.5 - x) * w, (z - .5) * h) for x, z in GLYPHS[name]]


def _dim(gas): q = hexrgb(GASES.get(gas, gas)) * .34 + F(.05); return "#%02x%02x%02x" % tuple(int(255 * x) for x in q)


def _even(pts, gap):
    """Points about `gap` apart round a closed outline, one on every corner."""
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]): a, b = np.array(a, float), np.array(b, float); n = max(int(round(np.linalg.norm(b - a) / gap)), 1); out += [a + (b - a) * i / n for i in range(n)]
    return out


def along(a, b, face=(0, 1, 0)):
    """Where something upright has to go to run from a to b instead, with its front towards `face`: sign(...).at(*along(a, b, face)).  Its top ends up at b.  -> middle, rotation"""
    a, b = np.asarray(a, float), np.asarray(b, float); return (a + b) / 2, frame(b - a, face)


def beam(a, b, wide, depth=.8, face=(0, 1, 0), over=(.2, .2), **kw):
    """A length of sign box from joint to joint: the shaft of an arrow, the upright of a letter that is a leg.  over: how far it reaches past a and past b.  The rest as in sign."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); a, b = a - d * over[0], b + d * over[1]; L = float(np.linalg.norm(b - a)); return sign([(-wide / 2, -L / 2), (wide / 2, -L / 2), (wide / 2, L / 2), (-wide / 2, L / 2)], depth, **kw).at(*along(a, b, face))


def lamps(points, out, r=.14, lit=.65, smashed=.15, gas="lime", n=6, seed=0):
    """A row of sign bulbs, 22 triangles each.  points: where they are screwed in; out: the way they look, one direction or one for each.  lit, smashed: shares; the others are dead and still painted."""
    rnd = np.random.default_rng(seed); P = np.asarray(points, float); D = np.broadcast_to(np.asarray(out, float), P.shape); a = b = c = None
    for p, d in zip(P, D):
        d = unit(d); q = rnd.random()
        if q < smashed: c = _jag(mesh.rod(p - d * .3 * r, p + d * .45 * r, .80 * r, n=n), n, 1, d, .7 * r, int(rnd.integers(999))) + c; continue
        m = mesh.lathe(p - d * .35 * r, p + d * 1.55 * r, [(0, .55 * r), (.55, r), (1, 0)], n)
        if q < smashed + (1 - smashed) * lit: a = m + a
        else: b = m + b
    f = unit(np.mean(D, 0) + 1e-6); return Bits((1, a, ("neon.lamp", dict(gas=gas, face=tuple(f))), 80), (0, b, ("plain", dict(base=_dim(gas))), 80), (0, c, ("neon.dead", dict(flaked=.2, seed=seed)), 40))


def sign(pts, depth=.8, lip=.20, sink=.16, bulbs=0.0, size=.14, lit=.65, gas="lime", face="plate", body="skin", both=False, seed=0):
    """Sign letter, arrow or panel: an outline [(x, z) ...] bent out of black sheet metal with a raised rim, a painted face sunk into it, and bulbs along the rim.  Upright, facing +Y, its middle at the origin.  Move it with .at(centre, rotation) and add it with .put(cr, part, light="Glow_Bulbs").
    bulbs: studs from one bulb to the next (0 = none, 4.5 times `size` is close), size: their radius; both: a face and bulbs on the back too.  About 15 triangles for each corner of the outline, 23 with both, and 22 for each bulb."""
    pts = [tuple(map(float, p)) for p in pts]; pts = pts if sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) > 0 else pts[::-1]; h = depth / 2; g = lambda q, y: [(x, y, z) for x, z in q]; q0, q1 = mesh._inset(pts, .10 * lip), mesh._inset(pts, lip); front = [g(pts, h - .12 * lip), g(q0, h), g(q1, h), g(q1, h - sink)]; rear = [g(q1, sink - h), g(q1, -h), g(q0, -h), g(pts, .12 * lip - h)] if both else [g(q0, -h), g(pts, .12 * lip - h)]
    q2 = mesh._inset(pts, lip * 1.04); slab = lambda y: mesh.plate(q2, .10).at((0, y, 0)); art = slab(h - sink - .02) + (slab(sink - h + .02) if both else None); out = Bits((0, mesh.loft(rear + front), body, 30), (0, art, face, 30))
    if bulbs:
        P = _even(mesh._inset(pts, lip * .5), bulbs); out = out + lamps([(x, h, z) for x, z in P], (0, 1, 0), size, lit, gas=gas, seed=seed)
        if both: out = out + lamps([(x, -h, z) for x, z in P], (0, -1, 0), size, lit, gas=gas, seed=seed + 1)
    return out


def bulb(c, axis=(0, 0, 1), r=1.0, open_=.50, tilt=.35, front=(0, 1, 0), paint="lacquer", gas="pink", coil=True, cap=True, n=12, seed=0):
    """Big light bulb, broken open, with a hot coil inside: c is the middle of the glass, axis points from the screw cap to the top.  About 680 triangles, 430 without the coil.
    open_: how much of it is gone, 0 to 1; tilt: how much lower the break is on the side of `front`, so that you can look in; paint: "lacquer" (dipped in colour) or "dead" (milky)."""
    rnd = np.random.default_rng(seed); R = frame(axis, front); t0 = np.radians(152); a = 2 * np.pi * np.arange(n) / n; end = np.radians(100 * open_ + 8) + np.radians(60 * tilt) * np.sin(a) + np.radians(26) * (np.arange(n) % 2 - .5) * rnd.uniform(.5, 1.2, n); end = np.clip(end, .16, 2.2); th = .06
    ring_ = lambda u, k: [(k * np.sin(t) * np.cos(b), k * np.sin(t) * np.sin(b), k * np.cos(t)) for b, t in zip(a, t0 + (end - t0) * u)]; g = [[(0, 0, -.95)]] + [ring_(u, 1.0) for u in (0, .25, .5, .75, 1)] + [ring_(u, 1 - 1.6 * th) for u in (1, .62, .22)] + [[(0, 0, -.72)]]; glass = mesh.loft(g).at((0, 0, 0), None, r); look = ("neon." + paint, dict(chip=.55, base=GASES.get(gas, gas), seed=seed) if paint == "lacquer" else dict(seed=seed)); items = [(0, glass, look, 42)]
    if cap: items += [(0, mesh.lathe((0, 0, -1.62 * r), (0, 0, -.80 * r), [(0, .22 * r), (.10, .40 * r), (.20, .50 * r), (.32, .40 * r), (.44, .50 * r), (.56, .40 * r), (.68, .50 * r), (.80, .42 * r), (1, .52 * r)], 10), ("neon.copper", dict(wound=True, strand=.2 * r, seed=seed)), 50), (0, mesh.rod((0, 0, -1.74 * r), (0, 0, -1.55 * r), .20 * r, n=8, ch=.05 * r), "dark", 50)]
    if coil: p, q = (-.40 * r, 0, .10 * r), (.40 * r, 0, .10 * r); items += [(1, mesh.spring(p, q, .20 * r, .055 * r, 4.5, 6, 4), ("neon.filament", dict(path=[p, q])), 80), (0, mesh.rod((-.13 * r, 0, -.85 * r), p, .05 * r, n=5) + mesh.rod((.13 * r, 0, -.85 * r), q, .05 * r, n=5), "claw", 60)]
    return Bits(*items).at(c, R)


def hang(a, b, sag=.8, m=7, side=(0, 0, 0)):
    """Points of a cable that hangs from a to b, `sag` studs lower in the middle.  side: pushed sideways by that much, in studs."""
    a, b, s = (np.asarray(q, float) for q in (a, b, side)); return [a + (b - a) * t + 4 * t * (1 - t) * (s - [0, 0, sag]) for t in np.linspace(0, 1, m)]


def lead(points, r=.24, bare=True, tracer="lime", tape="pink", tape2="blue", per=3, n=7, strands=6, seed=0):
    """Thick rubber cable through the points, with a clamp where it starts, and torn off at the far end into a splayed brush of copper (bare=False: a clamp there too).  About 2 * n * per * (points - 1) triangles, and 60 for the brush.  Manes, tails, hoses, hair."""
    P = [q for q in spline(points, per)]; u = lambda a, b: unit(np.asarray(b, float) - np.asarray(a, float)); d0, d1 = u(P[0], P[1]), u(P[-2], P[-1]); G = lambda q: GASES.get(q, q); rnd = np.random.default_rng(seed); out = [(0, mesh.sweep(P, r, n), ("neon.cable", dict(path=P, tracer=G(tracer), tape=G(tape), tape2=G(tape2), seed=seed)), 60)]; clamp = mesh.rod(P[0] - d0 * .2 * r, P[0] + d0 * 1.1 * r, 1.35 * r, n=n, ch=.2 * r)
    if not bare: clamp = clamp + mesh.rod(P[-1] - d1 * 1.1 * r, P[-1] + d1 * .3 * r, 1.35 * r, n=n, ch=.2 * r)
    else:
        M = frame(d1); brush = mesh.rod(P[-1] - d1 * .3 * r, P[-1] + d1 * .5 * r, .72 * r, n=6)
        for i in range(strands): a = 2 * np.pi * (i + rnd.uniform(-.2, .2)) / strands; o = M @ np.array([np.cos(a), np.sin(a), 0]); brush = brush + mesh.spike(P[-1] + o * .42 * r, P[-1] + d1 * r * rnd.uniform(1.8, 3.2) + o * r * rnd.uniform(.8, 1.7), .27 * r, 4)
        out.append((0, brush, ("neon.copper", dict(path=[P[-1] - d1, P[-1] + d1 * 4 * r], strand=.8 * r)), 40))
    return Bits(*out, (0, clamp, ("neon.zinc", dict(flake=.5, seed=seed)), 50))


def insulator(a, b, r=.45, sheds=4, n=10, base="blue"):
    """Stack of glass skirts from a to b, as on a power line: horns, spines, shoulders, joints of pole legs.  2 * n * (4 * sheds + 2) triangles."""
    p = [(0, .50 * r)]
    for i in range(sheds): t = .04 + .84 * i / sheds; h = .84 / sheds; q = r * (1 if i < sheds - 1 else .74); p += [(t, .42 * r), (t + .10 * h, .94 * q), (t + .34 * h, q), (t + .62 * h, .72 * q)]
    return Bits((0, mesh.lathe(a, b, p + [(.90, .40 * r), (1, .34 * r)], n), ("neon.lacquer", dict(base=GASES.get(base, base), chip=.05, shine=.45)), 42))


def pole(rig, part, r=.24, end=None, pegs=0, n=8, seed=0):
    """A leg or an arm made of sign pole: from the joint of the part to the next one (or to `end`), with a round knuckle on the joint and a clamp at both ends.  pegs: climbing pegs.  -> a Mesh, about 210 triangles, for the paint ("zinc", {})."""
    a = np.asarray(rig.at(rig.by_part[part]), float); ks = rig.kids(part); b = np.asarray(end if end is not None else rig.at(ks[0]), float); d = unit(b - a); L = float(np.linalg.norm(b - a)); m = mesh.rod(a, b + d * min(1.1 * r, max(.45 * float(b[2]), .3 * r)), r, n=n) + mesh.ball(a, 1.5 * r, 8, 5)
    for t in (min(2.0 * r / L, .3), 1 - min(1.7 * r / L, .3)): m = m + mesh.rod(a + d * (t * L - .38 * r), a + d * (t * L + .38 * r), 1.42 * r, n=n, ch=.12 * r)
    x = unit(np.cross(d, [0, 1, 0]) if abs(d[1]) < .9 else np.array([1.0, 0, 0]))
    for i in range(pegs): q = a + d * L * (i + 1.2) / (pegs + 1.2); s = 1 if (i + seed) % 2 else -1; m = m + mesh.rod(q, q + x * s * 2.6 * r, .30 * r, n=5) + mesh.rod(q + x * s * 2.45 * r, q + x * s * 2.45 * r + [0, 0, .7 * r], .30 * r, n=5)
    return m


def footing(rig, part, r=.62, tall=1.0, seed=0):
    """The lump of concrete that came out of the ground with the pole: a rough, chipped block round the ankle joint of a leg, flat on the floor.  -> f(P), for the paint ("concrete", {}).  r: half its width in studs."""
    a = rig.at(rig.by_part[part]); h = max(float(a[2]) * 1.15, .8 * r) * tall; c = v(a[0], a[1] + .10 * r, h * .34); return lambda P: smin(gem(P, c, (r * 1.12, r * 1.22, h * .98), 13, seed), sphere(P, a, .42 * r), .15 * r) + lumps(P, seed, .045 * r, 1.9 / r)


def folded(sections, ch=.22, seam=.07, up=(0, 0, 1)):
    """A body part folded out of flat sheet metal: boxes with cut-off corners, joined one behind the other, with a standing seam at every joint in between.  sections: [(centre, width, height) ...] from one end to the other, for instance from the back of the skull to the nose.  up: which way `height` points.
    Dark, simple hulls for the tubes to be drawn on.  16 triangles for each length of it, 64 more for each seam."""
    C = [np.asarray(c, float) for c, *_ in sections]; m = len(C); R = []
    for i, (c, w, h) in enumerate(sections):
        d = unit(C[min(i + 1, m - 1)] - C[max(i - 1, 0)]); M = frame(d, up); k = ch * min(w, h); sec = lambda e: [(sx * (w / 2 + e - (k if a else 0)), sy * (h / 2 + e - (0 if a else k))) for sx, sy, a in ((1, -1, 0), (1, 1, 0), (1, 1, 1), (-1, 1, 1), (-1, 1, 0), (-1, -1, 0), (-1, -1, 1), (1, -1, 1))]; ring_ = lambda e, o: [C[i] + d * o + M @ np.array([x, y, 0]) for x, y in sec(e)]
        R += [ring_(0, 0)] if i in (0, m - 1) or not seam else [ring_(0, -.6 * seam), ring_(seam, -.6 * seam), ring_(seam, .6 * seam), ring_(0, .6 * seam)]
    return mesh.loft(R)
