"""Sugar Rot (wave 7): the sweet stall, left out for years.  Pulled taffy in dirty pink and mint, cracked hard candy, popcorn, spun sugar, glassy shards, molten amber glow.  Stretched, twisted, swollen shapes that snap off sharp."""
from paint import *
from rig import *
from rig import _top
import copy, mesh, motion, shapes

WAVE = 7

PINK, MINT, CREAM, BERRY = "#c9607a", "#7fbb9b", "#e6d3b8", "#982447"
BURNT, AMBER, GRIME = "#35170c", "#e58a1f", "#4a2c35"
UP_RIGHT = unit(np.array([.46, .34, .82], F))


# ---------------------------------------------------------------- what the recipes share
def _gloss(P, N, seed=0, size=1.0, bars=.5):
    """Painted shine of boiled sugar: one crisp window of light on every bulge that looks up, and slanting bars of light on flat faces.  -> 0..1"""
    d = np.abs(N[:, 0]) * UP_RIGHT[0] + N[:, 1] * UP_RIGHT[1] * np.sign(N[:, 1] + .2) + N[:, 2] * UP_RIGHT[2]
    t = ((P[:, 0] * .62 - P[:, 1] * .50 + P[:, 2] * .60) / 1.5 + .35 * noise(P, .45, seed + 60)) % 1; bar = np.maximum(step(.02, .05, t) * step(.26, .23, t), step(.31, .33, t) * step(.38, .36, t))
    spot = step(.935 / size ** .1, .950 / size ** .1, d) * (1 - .85 * step(.50, .52, t) * step(.60, .58, t)); return np.maximum(spot * .9, bars * bar * step(.30, .62, d))


def _old(P, N, c, col, seed=0, amt=.3):
    """Years on the counter: sticky dirt in a few patches with a dark tide line, and grime in every fold.  amt: 0 clean to 1 filthy."""
    f = fbm(P, 1.35, seed + 21, 3) + .12 * (1 - c["ao"]); t = .74 - .24 * amt; col = mix(col, col * np.array([.74, .62, .58], F), step(t, t + .02, f)); col = mix(col, H(GRIME), step(t - .022, t - .005, f) * step(t + .022, t + .005, f) * .5); col = mix(col, H(GRIME), step(t + .10, t + .15, f) * .6)
    return mix(col, H(GRIME), np.clip(.75 * c["cav"] + .35 * (1 - c["ao"]), 0, .9))


def _along(P, path, axis=(0, 0, 1), c0=(0, 0, 0)):
    """Coordinates of points round a strand: studs along it, angle round it (radians), distance from its middle.  path: the points a curve(), pull() or mesh.sweep was made from; without it the strand is straight, along axis through c0."""
    if path is None: M = frame(axis); q = (P - np.asarray(c0, F)) @ M; return q[:, 2], np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1])
    s = spline(path, 8 if len(path) < 14 else 4).astype(F) if len(path) > 2 else np.asarray(path, F); s = s[np.r_[True, length(s[1:] - s[:-1]) > 1e-4]]; D = s[1:] - s[:-1]; ln = length(D); D = D / ln[:, None]; S0 = np.r_[0, np.cumsum(ln)[:-1]].astype(F); n = len(D); T = unit(np.concatenate([D[:1], D[1:] + D[:-1], D[-1:]])); U = [frame(T[0])[:, 0]]
    for d in T[1:]: u = U[-1] - d * (U[-1] @ d); U.append(u / max(np.linalg.norm(u), 1e-6))                      # carried along without twisting, so the stripes never jump
    U = np.array(U, F); W = np.cross(T, U); out = [np.empty(len(P), F) for _ in range(3)]
    for a in range(0, len(P), 30000):
        q = P[a:a + 30000][:, None, :] - s[:-1][None]; raw = (q * D[None]).sum(2); t = np.clip(raw, 0, ln); d = ((q - t[..., None] * D[None]) ** 2).sum(2); j = d.argmin(1); r = np.arange(len(j)); t = np.where((j == 0) & (raw[r, j] < 0) | (j == n - 1) & (raw[r, j] > ln[j]), raw[r, j], t[r, j]); e = q[r, j] - t[:, None] * D[j]; k = np.clip(t / ln[j], 0, 1)[:, None]
        out[0][a:a + 30000] = S0[j] + t; out[1][a:a + 30000] = np.arctan2((e * (W[j] * (1 - k) + W[j + 1] * k)).sum(1), (e * (U[j] * (1 - k) + U[j + 1] * k)).sum(1)); out[2][a:a + 30000] = length(e)
    return out


def _bands(t, cols, cuts, soft=.02):
    """Colours over one repeat of t (0..1): cols[i] up to cuts[i], and round again."""
    t = t % 1; out = np.repeat(H(cols[0]), len(t), 0).astype(F)
    for c, e in zip(cols[1:], cuts): out = mix(out, H(c), step(e - soft, e + soft, t))
    return mix(out, H(cols[0]), step(1 - soft, 1, t))


# ---------------------------------------------------------------- the surfaces
@recipe(studs=("path", "turn", "c0"))
def taffy(base=PINK, second=MINT, pale=CREAM, width=.95, path=None, axis=None, c0=(0, 0, 0), turn=2.4, strands=1, dirt=.12, seed=0):
    """Pulled taffy: fat twisted stripes of pink and mint with cream drawn thin between them, and a satin sheen along the pull.
    Loose, it is marbled, and width is the studs for one repeat of the colours.  With path (or axis and c0) the stripes wind round the limb: turn is the studs along it for one turn, about six times its radius for slanting stripes; strands is how many repeats lie side by side."""
    def paint(P, N, c):
        if path is None and axis is None:
            w = fbm(P, .42, seed, 2); t = (P[:, 0] * .42 + P[:, 1] * .55 + P[:, 2] * .80) / width + 2.0 * w + .22 * noise(P, 1.5, seed + 1); s = t
        else: s, a, r = _along(P, path, axis if axis is not None else (0, 0, 1), c0); t = strands * (s / turn + a / (2 * np.pi)) + .10 * noise(P, 1.1, seed + 1)
        col = _bands(t, (base, pale, second, pale), (.42, .52, .86), .015); fine = noise(np.stack([t * 17, s * .35, t * 0], 1).astype(F), 1.0, seed + 3); col = col * (.84 + .28 * fine)[:, None]
        col = _old(P, N, c, col, seed, dirt); col = mix(col, H("#fff4ea"), _gloss(P, N, seed, .8, .25) * .55); return lighten(col, .45 * c["edge"], 1.25, .08)
    return paint


@recipe(studs=("path", "turn", "c0"))
def cane(base=CREAM, stripe="#b22d57", thin=MINT, path=None, axis=(0, 0, 1), c0=(0, 0, 0), turn=2.4, strands=2, chips=.4, dirt=.35, seed=0):
    """Rock candy stick: hard, clean stripes wound round a cane, a lollipop stick or a leg, with bites chipped out of it.  Give it the path the piece was made from; turn as in taffy."""
    def paint(P, N, c):
        s, a, r = _along(P, path, axis, c0); t = strands * (s / turn + a / (2 * np.pi)); col = _bands(t, (stripe, base, thin, base), (.46, .64, .76), .012); col = _old(P, N, c, col * (.88 + .20 * fbm(P, 1.4, seed, 2))[:, None], seed, dirt)
        w = np.stack([noise(P, 3.0, seed + 40 + i) for i in range(3)], 1) - .5; d, gap, cid = cells(P + w * .22, 1.0, seed + 4); big = .18 + .18 * ((cid * 7.3) % 1); on = cid < chips * .8; low = cells(P + w * .22 + v(0, 0, -.07), 1.0, seed + 4)[0]; col = mix(col, H("#fff1dc"), step(1.0, .9, d / big) * on); col = mix(col, H(BURNT), step(1.0, .9, d / big) * step(.80, .98, low / big) * on * .95)
        col = mix(col, H("#ffffff"), _gloss(P, N, seed, 1, .5) * .8); return mix(col, H(BURNT), np.clip(.8 * c["cav"] + .45 * (1 - c["ao"]) + .55 * step(.35, .8, c["edge"]), 0, .9))
    return paint


@recipe(studs=("c0", "radius"))
def swirl(cols=(PINK, CREAM, MINT, CREAM), arms=3, curl=1.6, c0=(0, 0, 0), axis=(0, 1, 0), radius=1.0, seed=0):
    """Lollipop: a pinwheel of stripes round c0, seen along axis.  For discs, knee and shoulder caps, buttons, boils and ear plates.  radius: of the piece in studs; curl: how far an arm winds, in turns, from the middle to the rim."""
    M = frame(axis, (0, 0, 1))

    def paint(P, N, c):
        q = (P - np.asarray(c0, F)) @ M; r = np.hypot(q[:, 0], q[:, 1]) / radius; a = np.arctan2(q[:, 1], q[:, 0]) / (2 * np.pi); n = len(cols); col = _bands(arms * (a + curl * np.sqrt(r + .02)) + .10 * noise(P, 1.4, seed), cols, [(i + 1) / n for i in range(n - 1)], .012); col = mix(col, H(cols[0]), step(.13, .10, r))
        col = _old(P, N, c, col * (.86 + .22 * fbm(P, 1.3, seed + 1, 2))[:, None], seed, .4); col = mix(col, H("#ffffff"), _gloss(P, N, seed, 1, .45) * .85); return mix(col, H(BURNT), np.clip(.8 * c["cav"] + .4 * (1 - c["ao"]) + .7 * step(.35, .8, c["edge"]), 0, .9))
    return paint


@recipe
def candy(base=PINK, deep=BERRY, crack=BURNT, light="#ffdfdc", broken=.5, seed=0):
    """Cracked boiled sweet: cloudy, glassy colour with paler ribbons inside, whole in some places and shattered to splinters in others, under a hard white shine."""
    def paint(P, N, c):
        w = np.stack([noise(P, 1.3, seed + 40 + i) for i in range(3)], 1) - .5; col = mix(fillcol(P, deep), H(base), step(.26, .60, fbm(P, .75, seed + 1, 3))); t = ((P[:, 0] * .55 - P[:, 1] * .4 + P[:, 2] * .73) / .62 + 1.7 * noise(P, .6, seed + 2)) % 1; col = mix(col, H(light), step(.0, .10, t) * step(.30, .20, t) * .26)
        d0, g0, id0 = cells(P + w * .35, .52, seed + 3); hit = step(.0, .10, noise(P, .62, seed + 4) - .72 + .42 * broken); d, gap, cid = cells(P + w * .25, (1.9, 1.9, 1.3), seed + 5); col = mix(col, mix(col, H(np.where(cid > .78, 1, 0)[:, None] * hexrgb(light) + np.where(cid > .78, 0, 1)[:, None] * hexrgb(deep) * .7)[0], .60), hit * (np.abs(cid - .5) > .17))
        whole = step(.35, .55, noise(P, .9, seed + 6)); col = mix(col, H(light), np.maximum(step(.17, .13, g0) * (id0 > .5) * whole, step(.15, .11, gap) * (cid > .55) * hit) * .55); col = mix(col, H(crack), np.maximum(step(.065, .03, g0) * whole, step(.075, .035, gap) * hit) * .95)
        col = mix(col, H(deep) * .45, .7 * c["cav"] + .35 * (1 - c["ao"])); col = mix(col, H("#fff4f2"), _gloss(P, N, seed, .62, .16) * .85); return mix(col, H(crack), step(.30, .75, c["edge"]) * .75)
    return paint


@recipe(studs=("c0",))
def layers(cols=(PINK, CREAM, MINT, CREAM, "#b22d57", CREAM), band=.24, c0=(0, 0, 0), wear=1.0, squash=(1, 1, 1), seed=0):
    """Gobstopper: thin shells of colour one over the other round the middle c0.  A broken face shows them as rings, and the outside is licked through to them in patches with contour lines.  wear: how deep it is licked (0 = one smooth colour)."""
    def paint(P, N, c):
        q = (P - np.asarray(c0, F)) / np.asarray(squash, F); r = length(q) + wear * (1.15 * (fbm(P, .75, seed, 2) - .5) + .10 * (noise(P, 2.4, seed + 2) - .5)); n = len(cols); col = _bands(r / band / n, cols, [(i + 1) / n for i in range(n - 1)], .012); u = (r / band) % 1
        col = _old(P, N, c, col * (.80 + .28 * step(0, .8, u))[:, None], seed, .4); col = mix(col, H(BURNT), .75 * c["cav"] + .4 * (1 - c["ao"])); col = mix(col, H("#ffffff"), _gloss(P, N, seed, 1, .3) * .8); return mix(col, H(BURNT), step(.30, .75, c["edge"]) * .8)
    return paint


_RND = np.random.default_rng(7).random(4100).astype(F); _DIR = unit(np.random.default_rng(8).normal(size=(4100, 3))).astype(F)


def _kernels(P, f, seed=0):
    """Burst kernels scattered through space, f of them per stud, each a cluster of round lobes.  -> height over the rim (1 middle of a lobe, below 0 between the kernels), distance to the next lobe, side of the lobe that looks up (-1..1), random number of the kernel."""
    q = P * F(f) + np.array([seed * 2.31, seed * 1.17, seed * 3.73], F); i = np.floor(q).astype(np.int64); t = (q - i).astype(F); n = len(P); D = np.full((2, n), 9, F); E = np.zeros((2, n, 3), F); K = np.zeros((2, n), np.int64)
    for o in np.ndindex(3, 3, 3):
        o = np.array(o) - 1; k = i + o; k = (k[:, 0] * 73856093 ^ k[:, 1] * 19349663 ^ k[:, 2] * 83492791) & 4095; e = t - (o + F(.5) + (np.stack([_RND[k], _RND[k + 1], _RND[k + 2]], 1) - F(.5)) * F(.6)); d = (e * e).sum(1); a = d < D[0]; b = ~a & (d < D[1])
        D[1] = np.where(a, D[0], np.where(b, d, D[1])); E[1] = np.where(a[:, None], E[0], np.where(b[:, None], e, E[1])); K[1] = np.where(a, K[0], np.where(b, k, K[1])); D[0] = np.where(a, d, D[0]); E[0] = np.where(a[:, None], e, E[0]); K[0] = np.where(a, k, K[0])
    H0, H1, up, who = np.full(n, -9, F), np.full(n, -9, F), np.zeros(n, F), np.zeros(n, F)
    for e, k in zip(E, K):
        for j in range(6):
            m = (k * 7 + j * 131) & 4095; r = .34 + .12 * _RND[m]; x = e - _DIR[m] * (F(.33) if j else F(0)); h = 1 - (x * x).sum(1) / (r * r); a = h > H0; H1 = np.where(a, H0, np.maximum(H1, h)); up = np.where(a, x @ UP_RIGHT / r, up); who = np.where(a, _RND[k + 3], who); H0 = np.where(a, h, H0)
    return H0, H0 - H1, up, who


@recipe
def popcorn(base="#f8efdc", butter="#e9ac38", hull="#5a2410", syrup=PINK, coat=.2, size=1.0, seed=0):
    """Burst popcorn: white kernels of five or six fat lobes, butter yellow on their undersides, over a floor of burnt sugar and hulls, with old pink syrup poured over some of them.  size 1 makes a kernel about a stud wide."""
    def paint(P, N, c):
        q = P + (np.stack([noise(P, 2.6, seed + 40 + i) for i in range(3)], 1) - .5) * .16 * size; h, gap, up, who = _kernels(q, 1.18 / size, seed); d, g2, up2, _ = _kernels(q + 5, 1.6 / size, seed + 1); sy = fbm(P, .8, seed + 7, 2) + .16 * np.clip(N[:, 2], -.3, 1); on = step(.70 - .3 * coat, .72 - .3 * coat, sy)
        body = lambda h, gap, up, w: mix(mix(mix(H(base) * np.ones((len(P), 1), F), H(butter), np.clip(.95 * step(-.05, -.62, up) + .75 * step(.10, .0, gap), 0, 1)), H("#a85a18"), step(.30, .0, h) * step(.1, -.35, up) * .9), H("#fffdf6"), step(.30, .55, up) * .9) * w; col = mix(fillcol(P, hull), H("#a8601c"), step(.34, .52, noise(P, 1.7 / size, seed + 4)) * .8)
        col = mix(col, body(d, g2, up2, .74), step(-.03, .05, d)); edge = step(-.30, -.02, h); col = mix(col, H("#3a150a"), edge * .75); k = mix(body(h, gap, up, 1), H(syrup) * (1.0 + .22 * np.clip(up, -1, .5) - .25 * step(.12, 0, gap))[:, None], on * .95); k = mix(k, H("#ffdfe2"), on * step(.42, .6, up) * .8); col = mix(col, k, step(-.03, .05, h))
        col = mix(col, H("#a0561c"), .85 * c["cav"] + .45 * (1 - c["ao"])); return lighten(col, .4 * c["edge"], 1.1, .1)
    return paint


@recipe
def floss(base="#e6a6b4", deep="#bd7690", pale="#fdeee4", mint="#9ed3b6", wind=.62, crumbs=.28, seed=0):
    """Spun sugar: a loose tangle of long pale threads wound round an upright axis and crossing each other, rose pink with drifts of mint, and burnt crumbs caught in it."""
    def paint(P, N, c):
        z = P[:, 2] + 1.1 * (noise(P, .55, seed) - .5) + .16 * (noise(P, 1.3, seed + 1) - .5); lay = lambda k, m, tilt, s: noise(np.stack([P[:, 0] * m, P[:, 1] * m, (z + tilt * (P[:, 0] + P[:, 1])) * k], 1).astype(F), 1.0, seed + s)
        t = (z / wind) % 1; rope_ = step(0, .30, t) * step(1, .72, t); col = mix(fillcol(P, deep), H(base), .45 + .55 * rope_); green = step(.50, .60, lay(1.2, .35, 0, 5)); col = mix(col, H(mint), green * .9 * (.55 + .45 * rope_))
        for k, tilt, s in ((9.0, .12, 3), (7.5, -.26, 7), (8.0, .34, 11)): th = lay(k, .40, tilt, s); col = mix(col, H(deep), step(.38, .28, th) * .60); col = mix(col, H(pale), step(.60, .70, th) * (.45 + .30 * rope_))
        d, _, cid = cells(P + (np.stack([noise(P, 3.4, seed + 50 + i) for i in range(3)], 1) - .5) * .30, 1.3, seed + 8); big = .10 + .11 * ((cid * 9.7) % 1); col = mix(col, H("#8a4a1c"), step(big + .02, big, d) * (cid < crumbs) * .9); col = mix(col, H(BURNT), step(big - .03, big - .06, d) * (cid < crumbs)); return lighten(mix(col, H(deep), .45 * c["cav"] + .25 * (1 - c["ao"])), .5 * c["edge"], 1.2, .1)
    return paint


@recipe
def glaze(base="#b01f4a", deep="#560a26", flesh="#dbe0b4", bare=.35, size=1.0, seed=0):
    """Toffee-apple coat: a deep, wet-looking shell of raspberry sugar, broken off in plates down to the pale fruit, with a thick burnt lip round every hole.  size: of the plates; .6 or so on a boss's head gives several small holes in place of one big one."""
    def paint(P, N, c):
        P = P / F(size); col = mix(fillcol(P, deep), H(base), step(.24, .58, fbm(P, .7, seed, 3))); w = np.stack([noise(P, 1.1, seed + 40 + i) for i in range(3)], 1) - .5; w2 = np.stack([noise(P, 3.6, seed + 50 + i) for i in range(3)], 1) - .5; d, gap, cid = cells(P + w * .5 + w2 * .10, .62, seed + 5); hole = cid > 1 - bare; inn = np.where(hole, gap, 0); fl = fillcol(P, flesh) * (.78 + .30 * fbm(P, 2.2, seed + 8, 3))[:, None]; fl = mix(fl, H("#a56a35"), step(.58, .70, fbm(P, 1.6, seed + 9, 2)) * .7)
        col = mix(col, H("#ffe9ea"), _gloss(P, N, seed, 1.5, .7) * .92); lip = step(.17, .13, gap) * (noise(P, .7, seed + 6) > .35); col = mix(col, H(BURNT), np.maximum(lip * step(.02, .05, gap) * hole, step(.06, .03, gap) * .7)); col = mix(col, H("#c4702a"), step(.09, .12, inn) * step(.19, .16, inn)); col = mix(col, fl, step(.17, .20, inn)); return mix(col, H(BURNT), np.clip(.8 * c["cav"] + .4 * (1 - c["ao"]), 0, .85))
    return paint


@recipe
def brittle(base="#c9505a", deep="#701a38", clear="#f7ab55", nut="#f0dab0", nuts=.75, seed=0):
    """A pane of nut brittle: clear sugar that runs from rose to amber, chopped nuts with half their brown skin on set in it (uneven and without a dark ring or slit, or they look like eyes), slanting lights as on glass, burnt black-brown along every broken edge."""
    def paint(P, N, c):
        t = fbm(P, .70, seed, 2); col = mix(fillcol(P, deep), H(base), step(.24, .44, t)); col = mix(col, H(clear), step(.50, .66, t) * .9); w = np.stack([noise(P, .9, seed + 40 + i) for i in range(3)], 1) - .5; q = P + w * .35; d, gap, cid = cells(q, (1.05, 1.05, 1.45), seed + 5); on = cid < nuts; big = .30 + .12 * ((cid * 7.7) % 1); e = d / big + .85 * (noise(P, 2.3, seed + 9) - .5); x = (d - cells(q + v(.02, .02, .0), (1.05, 1.05, 1.45), seed + 5)[0]) / .02
        shine = _gloss(P, N, seed, 1, .8); col = mix(col, H("#fff2dc"), shine * .8); col = mix(col, H(BURNT), step(1.22, .98, e) * on * .45); nt = H(nut) * (.72 + .30 * step(1, .2, e))[:, None]; nt = mix(nt, H("#8a4a22") * (.8 + .5 * noise(P, 3.4, seed + 11))[:, None], step(-.02, .16, x + .5 * (noise(P, 1.7, seed + 12) - .5)) * .92); col = mix(col, nt, step(1.02, .95, e) * on)
        return mix(col, H(BURNT), np.clip(.7 * c["cav"] + .3 * (1 - c["ao"]) + .9 * step(.25, .7, c["edge"]), 0, .93))
    return paint


@recipe
def nougat(base="#e8d8c4", shade="#c29d94", bits=(PINK, "#6fae8a", "#a5622f", BERRY), amount=.9, wafer="#d9b98c", seed=0):
    """Nougat: chalky pale paste, cut clean through the pieces in it: cherries, pistachios, almonds.  Flat tops carry a cracked sheet of wafer."""
    def paint(P, N, c):
        col = mix(fillcol(P, shade), H(base), step(.10, .55, fbm(P, 1.1, seed, 3))); w = np.stack([noise(P, 1.9, seed + 40 + i) for i in range(3)], 1) - .5; d, gap, cid = cells(P + w * .4, 1.65, seed + 2, .75); n = len(bits); on = cid < amount; k = np.floor(cid / amount * n * .9999).astype(int).clip(0, n - 1); e = d / (.25 + .13 * ((cid * 9.1) % 1)); piece = np.concatenate([H(b) for b in bits])[k] * (.80 + .34 * noise(P, 3.0, seed + 3))[:, None]
        low = cells(P + w * .4 + v(0, 0, .055), 1.65, seed + 2, .75)[0] / (.25 + .13 * ((cid * 9.1) % 1)); col = mix(col, H(shade) * .55, step(1.06, .98, low) * on * .9); col = mix(col, piece, step(1.0, .94, e) * on); col = mix(col, piece * .62, step(1.0, .94, e) * step(.10, -.02, d * 0 + (noise(P, 2.7, seed + 6) - .5)) * on * .8); top = step(.80, .93, np.abs(N[:, 2]))
        if wafer: g = cells(P + w * .6, .8, seed + 7)[1]; wf = H(wafer) * (.86 + .25 * noise(P, 2, seed + 8))[:, None]; wf = mix(wf, H("#8a5a35"), step(.07, .03, g) * .9); col = mix(col, wf, top)
        return lighten(_old(P, N, c, col, seed, .15), .4 * c["edge"], 1.1, .08)
    return paint


@recipe
def treacle(base="#52203a", dark="#1c0a16", ribbon=PINK, second=MINT, sag=.8, ribbons=.55, seed=0):
    """Molasses gone solid: nearly black, folded over itself in thick tongues, with long shines on the folds and ribbons of old taffy dragged through it."""
    def paint(P, N, c):
        w = fbm(P, .45, seed, 2); t = P[:, 2] / sag + 2.6 * w + .35 * np.sin(P[:, 0] * 1.4 + P[:, 1] * 1.1); u = t % 1; col = mix(fillcol(P, dark), H(base), step(.02, .55, u)); col = mix(col, H("#94506c"), step(.60, .80, u) * step(.99, .93, u) * .55); id_ = noise(np.stack([np.floor(t) * .37 + .2, t * 0, t * 0], 1).astype(F), 9.1, seed + 3)
        r = step(.20, .24, u) * step(.44, .40, u) * step(.40, .50, noise(P, .7, seed + 5) + .5 * ribbons - .25); col = mix(col, np.where((id_ > .5)[:, None], H(ribbon), H(second)) * (.70 + .35 * noise(P, 2, seed + 6))[:, None], r); col = mix(col, H("#ffe8ee"), step(.74, .78, u) * step(.90, .86, u) * step(.46, .56, noise(P, .8, seed + 7)) * .75)
        return mix(col, H("#0f0509"), .7 * c["cav"] + .3 * (1 - c["ao"]))
    return paint


@recipe
def burnt(base="#41200f", ash="#7a4022", ember="#c4701f", blister=.6, seed=0):
    """Burnt sugar: black-brown, glossy and blistered, chipped open to dark amber here and there.  For snapped ends, thin legs and claws."""
    def paint(P, N, c):
        w = np.stack([noise(P, 2.6, seed + 40 + i) for i in range(3)], 1) - .5; q = P + w * .35; col = mix(fillcol(P, "#1c0c08"), H(base), step(.25, .6, fbm(P, 1.4, seed, 3))); d, _, cid = cells(q, 1.6, seed + 2); on = cid < blister; big = .24 + .16 * ((cid * 5.7) % 1); up = cells(q + v(.0, .0, -.13), 1.6, seed + 2)[0]; col = mix(col, H("#100503"), step(1.2, 1.0, d / big) * on * .8); col = mix(col, H(ash), step(1.0, .85, d / big) * on * step(-.12, .10, d - up)); col = mix(col, H("#f7d5b0"), step(.36, .28, up / big) * step(.95, .85, d / big) * on * .85)
        g, _, id2 = cells(P + w * .6, .85, seed + 5); chip = id2 > .48; col = mix(col, H("#120604"), step(.44, .40, g) * chip); col = mix(col, H(ember), step(.38, .35, g) * chip); col = mix(col, H("#8a3f12"), step(.40, .60, noise(P, 3.5, seed + 6)) * step(.38, .35, g) * chip * .8); col = mix(col, H("#ffdcb4"), _gloss(P, N, seed, .8, .8) * .75); return mix(mix(col, H("#0c0504"), .6 * c["cav"]), H(ember) * .62, step(.30, .80, c["edge"]) * .55)
    return paint


@recipe
def glass(base="#f0b968", deep="#c65a4e", root=BURNT, clear="#fff1cf", seed=0):
    """Snapped barley sugar, for teeth, claws and splinters: honey gold and coral, every cut face its own tone, one straight light across it, burnt where it is stuck in.  Best on flat, sharp pieces."""
    def paint(P, N, c):
        f = noise(N * 2.4 + 5, 1.0, seed + 1); col = mix(fillcol(P, deep), H(base), step(.22, .58, .6 * f + .4 * fbm(P, .9, seed, 2))); t = (P @ v(.5, -.35, .79) / 1.9 + .5 * noise(P, .5, seed + 2)) % 1; col = mix(col, H(clear), np.maximum(step(.08, .10, t) * step(.26, .24, t), step(.31, .33, t) * step(.38, .36, t)) * .85)
        return mix(mix(col, H(root), np.clip(.8 * c["cav"] + .75 * (1 - c["ao"]), 0, .9)), H(clear), .7 * c["edge"])
    return paint


@recipe
def wrapper(base="#5da384", stripe="#f3e6cf", dark="#2f5749", foil="#fbfffb", width=.55, axis=(1, .35, 0), seed=0):
    """Sweet wrapper: striped waxed paper, crumpled into hard little facets that catch the light."""
    ax = unit(np.asarray(axis, F))

    def paint(P, N, c):
        t = P @ ax / width + .25 * noise(P, 1.2, seed); col = mix(fillcol(P, base), H(stripe), step(.46, .50, t % 1) * step(1.0, .96, t % 1)); w = np.stack([noise(P, 1.2, seed + 40 + i) for i in range(3)], 1) - .5; d, gap, cid = cells(P + w * .8, (1.4, 1.4, 1.0), seed + 3); col = col * (.62 + .55 * cid)[:, None]; col = mix(col, H(foil), step(.08, .03, gap) * .6); col = mix(col, H(foil), (cid > .84) * step(.05, .2, gap) * .7)
        col = _old(P, N, c, col, seed, .25); return mix(mix(col, H(dark), .75 * c["cav"] + .4 * (1 - c["ao"])), H(foil), .35 * c["edge"])
    return paint


@recipe
def pan(base="#8e868f", dark="#3f3640", shine="#fbf3f0", syrup="#c25573", stuck=.5, seed=0):
    """Sweet-maker's steel, for cake stands, knives, scoops and hooks: scoured in long arcs, bright at the edges, with burnt sugar stuck to it in glossy puddles."""
    def paint(P, N, c):
        s = stretched(P, (.75, .5, .35), 7, .5, seed, 2); col = mix(fillcol(P, dark), H(base), step(.18, .52, s)); col = mix(col, H(shine), step(.62, .76, s) * .55); f = fbm(P, .95, seed + 4, 3) + .10 * (1 - c["ao"]); t = .74 - .28 * stuck; on = step(t, t + .015, f); u = step(t + .02, t + .13, f); col = mix(col, H(dark) * .6, step(t - .05, t - .01, f) * .8); col = mix(col, mix(mix(H(BURNT), H("#c4702a"), step(0, .5, u)), H(syrup), step(.45, .8, u)), on); col = mix(col, H("#ffe6df"), on * step(.72, .76, noise(P, 1.7, seed + 6)) * u * .9)
        return mix(mix(col, H("#241a22"), .7 * c["cav"]), H(shine), .85 * c["edge"])
    return paint


@recipe
def molten(hot="#ffd550", mid="#ff8a08", cool="#8f2c08", bubbles=.5, seed=0):
    """Boiling sugar, for Glow_ parts: slow amber swirls with round bubbles coming up through them."""
    def paint(P, N, c):
        w = np.stack([noise(P, .8, seed + 40 + i) for i in range(3)], 1) - .5; q = P + w * 1.3; t = (q[:, 2] * .9 + q[:, 0] * .55 + 1.6 * fbm(P, .6, seed, 2)) % 1; s = np.abs(2 * t - 1); col = mix(fillcol(P, cool), H(mid), step(.10, .42, s)); col = mix(col, H(hot), step(.74, .95, s)); d, _, cid = cells(P, 1.7, seed + 3); on = cid < bubbles; e = d / (.24 + .14 * ((cid * 5.3) % 1)); col = mix(col, H(hot), step(1.08, 1.0, e) * on); return mix(col, H(mid), step(.78, .68, e) * on)
    paint.lit = 1.0; return paint


STYLE = Style("sugar",
    dict(pink=PINK, mint=MINT, cream=CREAM, berry=BERRY, burnt=BURNT, amber=AMBER, grime=GRIME, hot="#ffd550", mid="#ff8a08", cool="#8f2c08"),
    dict(
        skin=("taffy", dict(base="pink", second="mint", pale="cream")),
        skin2=("candy", dict(base="pink", deep="berry", crack="burnt")),
        plate=("candy", dict(base="mint", deep="#2f6f5c", light="#effff2", crack="burnt")),
        trim=("pan", {}),
        cloth=("wrapper", {}),
        wood=("wetwood", dict(base="#dcc7a0", dark="#8b6a4a", slime="#c25573", wet=.5)),
        bone=("glass", {}),
        claw=("burnt", {}),
        dark=("plain", dict(base="#1d0c10")),
        rope=("cane", dict(turn=.9, strands=1, chips=0)),
        glow=("molten", dict(hot="hot", mid="mid", cool="cool")),
        eye=("molten", dict(hot="hot", mid="mid", cool="cool", bubbles=0))),
    Look(ao=.56, cav=.38, edge=.40, top=.20, cool=(1.02, .90, 1.05), relief=.55))


# ================================================================ starting rigs
START = dict(pulled="pulled(shoulder=5.0)                          # its middle is the part Middle: see rig.size['strand']",
             cakestand="cakestand(height=12.5)                        # sculpt Body, UpperTorso (the stem) and Slab1..3: see rig.size['stem'] and ['slabs']",
             hauler="hauler(height=10.5)                           # brings its own walk on its fists and its own death; slam=dict(arm='Both') suits it",
             stick="stick(height=13)                              # brings its own walk on leg and cane; the cane is the part Weapon_Cane, points in rig.size['cane']",
             twins="twins(height=12)                              # the backward twin is on its LEFT; sculpt the second arms and legs (names ending in 2) as well")


def pulled(shoulder=5.0, sag=.40, **kw):
    """Two heavy ends of a dog joined by a long middle that was stretched until it sagged.  The extra part Middle hangs between Chest and Hips; every bend of the back is shared between its two ends.
    sag: how far the middle hangs, as a share of the height it starts from.
    rig.size["strand"] holds the points of the middle, from inside the chest to inside the hips: pull(rig.size["strand"], [.9, .5, .34, .5, .9]).  Sculpt Chest and Hips yourself, short and heavy, for instance with knot(): the ready-made ones would fill the gap.  Everything else as in quadruped."""
    g = quadruped(**{**dict(shoulder=shoulder, length=1.45, width=.66, leg=.62, hip=1.0, neck=.75, neck_up=4, head=1.05, stance="bear", bulk=1.05, tail=False), **kw}); S = g.size["shoulder"]; Y = S * g.size["length"]; z = float(g.at("Root")[2]) * .97; a, b = np.array([0, .07 * Y, z]), np.array([0, -.21 * Y, z * .97])
    g.add("Middle", "Root", a, limits=dict(x=(-28, 28), y=(-24, 24), z=(-20, 20)), r=.10 * S); g.order.remove("Middle"); g.order.insert(1, "Middle"); g.j["Spine"]["parent"] = "Middle"; g.move("Spine", b); g.j["Spine"]["r"] = .10 * S; g.size["strand"] = [tuple(a + (b - a) * u + np.array([0, 0, -sag * z * np.sin(np.pi * np.clip(u, 0, 1)) ** .8])) for u in (-.22, .10, .5, .90, 1.22)]

    def share(name, t, T, pose): q = np.asarray(pose.get("Spine", (0, 0, 0)), float) * .5; w = 2.5 * np.sin(4 * np.pi * t / T) if name == "walk" else 0; pose["Middle"], pose["Spine"] = q + [w, 0, 0], q - [w, 0, 0]
    g.layers = [share]; return g


def cakestand(height=12.5, slabs=3, wide=2.45, grow=.76, bend=.6, **kw):
    """A cake stand that walks on three short legs: a bent stem (UpperTorso) through round slabs, each on a joint of its own, widest at the top, then a small head and long arms that hang clear of the top slab from a yoke above it.
    wide: radius of the top slab in studs; grow: each slab below is this much smaller; bend: how crooked the stem is.  Slabs swing to and fro out of step in the walk and spin right round in the attacks.
    rig.size["stem"]: points of the stem.  rig.size["slabs"]: (centre, radius, half thickness) of each, from the bottom; keep them this thin and there is daylight between them.  Everything else as in multileg."""
    H = float(height); g = multileg(**{**dict(height=H, legs=3, body=.20, reach=.27, knee=.185, hips=.10, gap=110, thin=1.5, shoulders=(wide + .45) / (.16 * H), arm=1.18, hunch=.1, head=.72, neck=.7), **kw}); w, n = g.at("Waist"), g.at("Neck"); lo, hi = float(w[2]) + .035 * H, float(g.size["torso"][1]) - .055 * H; at = lambda z: np.array([bend * .075 * H * np.sin(np.pi * np.clip((z - w[2]) / (n[2] - w[2]), 0, 1)), w[1], z])
    step_ = (hi - lo) / slabs; S = [(tuple(at(lo + (i + .5) * step_)), wide * grow ** (slabs - 1 - i), .24 * step_) for i in range(slabs)]; g.size["slabs"] = S; g.size["stem"] = [tuple(at(z)) for z in np.linspace(w[2] - .02 * H, n[2], 7)]
    for i, (c, r, h) in enumerate(S): g.add("Slab%d" % (i + 1), "Waist", c, limits=dict(x=(-5, 5), y=(-1500, 1500), z=(-5, 5)), r=.03 * H)

    def turn(name, t, T, pose):
        for i in range(slabs): s = 1 if i % 2 else -1; pose["Slab%d" % (i + 1)] = np.array([0, s * (38 * np.sin(2 * np.pi * t / T + 2.1 * i) if name == "walk" else 140 * float(step(.05 * T, .75 * T, t)) if name == "death" else 25 * np.sin(4 * np.pi * t / T) * (i + 1) / slabs if name == "stagger" else 360 * float(step(.06 * T, (.62 + .12 * i) * T, t))), 0])
    g.layers = [turn]; return g


def hauler(height=10.5, **kw):
    """A legless slab of a man who drags himself along on two enormous arms.  Skirt is the lump he drags, his fists stand on the floor at rest, haul() is his walk and slump() his death, and the rig brings both along; slam, sweep and stagger are the ready-made ones for a body without legs.  Everything else as in skirt."""
    H = float(height); q = {**dict(height=H, skirt=.34, radius=.29, hem=False, arms=1, shoulders=1.45, hunch=.75, head=.95, bulk=1.25, neck=.4), **kw}; g = skirt(**{"arm": (_top(1, q["head"], q["hunch"], q["neck"]) - .10) / .43, **q})
    for a in g.arms: g.limit(a["sh"], y=(-120, 120), z=(-140, 140)).limit(a["el"], y=(-60, 60), z=(-40, 40)).limit(a["wr"], x=(-125, 125), y=(-90, 90), z=(-74, 74))
    g.clips = dict(walk=haul, death=slump); g.stands = [a["hand"] for a in g.arms]; return g.limit("Waist", x=(-140, 50)).limit("Neck", x=(-65, 100))


def stick(height=13.0, arm=1.0, side=1, **kw):
    """A giant sweet on one thick stick: one leg in the middle, a collar, a head as big as a cart, and one long arm that holds a cane, which is his second leg.  hobble() is his walk.  The cane has a joint of its own in the fist (part Weapon_Cane) and must stand upright at rest, tip on the floor, crook on top: he twirls it over to strike with the crook.  The rig brings the walk and the right settings for slam and sweep along.
    side: 1 the arm is on his right, -1 on his left.  arm: its length.  rig.size["apple"]: (centre, radius) of the head; rig.size["cane"]: foot and grip of the cane.
    Parts: LowerTorso (top of the stick), UpperTorso (collar and the shoulder strand that reaches out past the head), Head on the joint Neck, UpperLeg LowerLeg Foot, <Side>UpperArm LowerArm Hand and Weapon_Cane."""
    H = float(height); g = Rig("biped", H); hz, w, nk, r = .33 * H, .40 * H, .505 * H, .232 * H; g.size = dict(height=H, legs=.33, foot=1, stance=1, hip_z=hz, head=r, torso=(w, .54 * H), shoulders=.255 * H, bulk=1.0, hunch=.1, H=H, apple=((0, .01 * H, nk + r * 1.02), r))
    g.add("Root", None, (0, 0, hz + .03 * H), "LowerTorso", dict(x=(-100, 95), y=(-180, 180), z=(-60, 60)), r=.075 * H); g.add("Waist", "Root", (0, 0, w), "UpperTorso", dict(x=(-65, 50), y=(-60, 60), z=(-30, 30)), r=.065 * H); add_head(g, "Waist", None, (0, 0, nk), r=(0, .07 * H, 0)); g.j["Neck"] = {**g.j.pop("Head"), "name": "Neck"}; g.order[g.order.index("Head")] = "Neck"; g.heads[0]["head"] = "Neck"
    x = side * .265 * H; e = arm - 1; sh, el, wr = (x, 0, .555 * H), (x + side * .02 * H, -.07 * H - .06 * H * e, .405 * H), (x + side * .025 * H, .025 * H, .255 * H); add_arm(g, side, "Waist", sh, el, wr, (.042 * H, .037 * H, .032 * H)); a = g.arms[0]; g.limit(a["sh"], y=(-120, 120), z=(-140, 140)).limit(a["el"], x=(-20, 140), y=(-60, 60), z=(-40, 40)).limit(a["wr"], x=(-125, 125), y=(-90, 90), z=(-74, 74)); g.size["cane"] = ((wr[0], wr[1], 0), wr); g.add("Cane", a["wr"], wr, "Weapon_Cane", dict(x=(-200, 60), y=(-30, 30), z=(-30, 30)), r=.022 * H)
    add_leg(g, "", "Root", (0, 0, hz), (0, .008 * H, hz * .56), (0, -.004 * H, hz * .17), (.060 * H, .056 * H, .05 * H), .10 * H, "Foot", "UpperLeg", "LowerLeg", 0.0, hinge=(1, 0, 0)); g.limit("UpperLeg", x=(-90, 110)).limit("LowerLeg", x=(-138, 14))

    def clear(name, t, T, pose):                                                         # the cane reaches up beside the head: it turns over in the fist for a blow, stays upright when he is hit, and falls out sideways when he dies
        A, E, W = (np.asarray(pose.get(a[q], (0, 0, 0)), float) for q in ("sh", "el", "wr"))
        if name in ("slam", "sweep"): pose["Cane"] = np.array([(-146 if name == "slam" else -180) * float(step(.07 * T, .33 * T, t) * step(.96 * T, .70 * T, t)), 0, 0])
        if name == "stagger": pose[a["sh"]] = A * [.6, 1, .30]; pose[a["wr"]] = W - [0, 0, .30 * A[2]]
        if name == "death": u = float(step(.40 * T, .62 * T, t)); pose[a["sh"]] = A * [1, 1, .3] * (1 - u) + np.array([8, 0, side * 78]) * u; pose[a["el"]] = E * (1 - u) + np.array([6, 0, 0]) * u; pose[a["wr"]] = (W - [0, 0, .3 * A[2]]) * (1 - u)
    g.layers = [clear]; g.clips = dict(walk=hobble, slam=dict(hammer=False, arm="Right" if side > 0 else "Left"), sweep=dict(arm="Right" if side > 0 else "Left")); g.stands = ["Weapon_Cane"]; return g


def twins(height=12.0, apart=.155, **kw):
    """Two thin men cast side by side in one sheet: the one on its RIGHT faces forward, the one on its LEFT faces back.  LowerTorso and UpperTorso are the lower and upper half of the sheet with both bodies in it, so it can still bend at the waist.
    Heads: ForeHead and BackHead (joints ForeNeck, BackNeck).  Each man has two arms and two legs: the outer ones are Right... and Left..., the inner ones the same names with 2 at the end.  The backward man's joints bend the other way round by themselves.
    apart: distance of each man from the middle, as a share of the height.  The ready-made slam strikes in front with the forward man; use clips=dict(sweep=dict(arm="Right")) for a sweep in front, or leave it "Left" and the backward man sweeps what stands behind.  Call the backward man's eyes Glow_BackEyes."""
    H = float(height); q = {**dict(legs=.40, hunch=.15, head=.80, bulk=.70, arm=.42, shoulders=.082, hips=.043), **kw}; g = Rig("biped", H); hz = q["legs"] * H; top = _top(H, q["head"], q["hunch"], .7); w = hz + .085 * H; hh = .074 * H * q["head"] * 1.15; b = q["bulk"]; g.size = dict(height=H, legs=q["legs"], foot=.9, stance=1, hip_z=hz, head=hh, ForeHead=hh, BackHead=hh, torso=(w, top), shoulders=apart * H + q["shoulders"] * H, bulk=b, hunch=q["hunch"], H=H, men=(apart * H, -apart * H))
    g.add("Root", None, (0, 0, hz + .04 * H), "LowerTorso", dict(x=(-100, 95), y=(-180, 180), z=(-60, 60)), r=.05 * H); g.add("Waist", "Root", (0, 0, w), "UpperTorso", dict(x=(-65, 50), y=(-60, 60), z=(-30, 30)), r=.05 * H); back = []
    for s, n, pre in ((1, "Right", "Fore"), (-1, "Left", "Back")):
        m = s * apart * H; f = s; p = np.array([m, f * .012 * H, top + .035 * H]); add_head(g, "Waist", p, p + [0, f * .012 * H, .055 * H], None, (.040 * H * b, .036 * H * b, 0), pre, side=1)
        for k, t in ((s, ""), (-s, "2")):                                                # outer arm and leg, then the inner ones
            x = m + k * q["shoulders"] * H; L = q["arm"] * H * (1 if not t else .94); y = f * (.012 if not t else .034) * H; add_arm(g, s, "Waist", (x, y, top), (x + k * .05 * L, y - f * .02 * L, top - .53 * L), (x + k * .06 * L, y + f * .03 * L, top - L), (.045 * H * b, .038 * H * b, .032 * H * b), tuple(n + c + t for c in ("UpperArm", "LowerArm", "Hand")), .14 if t else 0, .8 if t else 1)
            x = m + k * q["hips"] * H; add_leg(g, n, "Root", (x, 0, hz), (x + k * .004 * H, f * .012 * H, hz * .56), (x + k * .006 * H, -f * .004 * H, hz * .16), (.055 * H * b, .048 * H * b, .042 * H * b), .115 * H if f > 0 else .03 * H, "Foot" + t, "UpperLeg" + t, "LowerLeg" + t, 0.0 if (k > 0) == (s > 0) else .5, hinge=(1, 0, 0)); g.legs[-1]["name"] = n + t; g.limit(n + "UpperLeg" + t, x=(-110, 110)).limit(n + "LowerLeg" + t, x=(-138, 14) if f > 0 else (-14, 138))
            if f < 0: back.append(tuple(n + c + t for c in ("UpperArm", "LowerArm", "Hand"))); g.limit(back[-1][0], x=(-215, 80)).limit(back[-1][1], x=(-135, 8))

    def turned(name, t, T, pose):
        for j in sum(back, ()): pose[j] = np.asarray(pose.get(j, (0, 0, 0)), float) * [-1, -1, 1]
        for j in ("BackNeck", "BackHead"): pose[j] = np.asarray(pose.get(j, (0, 0, 0)), float) * [-1, 1, -1]
    g.layers = [turned]; return g


# ================================================================ their walks
def _on_arms(rig, phases):
    """A copy of the rig on which the arms are legs, so that the kit can plant the hands."""
    g = copy.copy(rig); g.arms = []; g.legs = list(rig.legs) + [dict(name=a["wr"], up=a["sh"], low=a["el"], foot=a["wr"], part=rig.j[a["wr"]]["part"], toe=.03 * rig.H, hinge=[1.0, 0, 0], phase=p, side=a["side"], front=0.0) for a, p in zip(rig.arms, phases)]; return g


def haul(rig, pace=1.0, stride=1.0, lift=1.0, lean=30):
    """Walk for a body without legs: he leans out over his arms, throws one forward, plants the fist and drags himself past it, then the other.  The fists do not slide.  The rig hauler() brings it along; clips=dict(walk=dict(lean=35)) changes a setting.
    lean: degrees the trunk hangs forward; stride: length of a pull; pace: above 1 is slower."""
    g = _on_arms(rig, (0.0, .5)); H = rig.H; T = 2.5 * pace * (H / 11) ** .5; duty = .66; hull = getattr(rig, "hull", None); low = [0.0 if hull is None else float(hull[l["part"]][:, 1].min()) for l in g.legs]; body_ = motion.trunk(g)

    def make(sink, reach):
        sw = .40 * H * stride * reach; ln = lean + 6 * sink

        def body(t):
            a = 2 * np.pi * t / T; pull_ = np.cos(2 * a - 1.2); rot = np.array([-5 + 2.0 * pull_, 9 * np.sin(a - .3), 4.5 * np.sin(a - .9)]); y = 0.0 if hull is None else -motion._low(rig, rig.solve({"Waist": (-ln, 0, 0)}, ((0, 0, 0), rot)), [q for q in body_ if q == "Skirt"] or body_)
            return dict(pos=(.03 * H * np.sin(a - .9), y, -.035 * H * np.sin(2 * a - 1.2)), rot=rot, Waist=(-ln + 5 * pull_, -13 * np.sin(a - .3), -7 * np.sin(a - .9)), Neck=(.55 * ln - 4 * pull_, 9 * np.sin(a - .3), 0), Head=(.30 * ln, 0, 5 * np.sin(a)), Jaw=(-9 - 6 * pull_, 0, 0))

        def feet(l, t):
            o, p = motion._step(g, l, t, T, sw, duty, .15 * H * lift, 0, -.27 * H, .02 * H); u = (t / T - l["phase"]) % 1; w = max(u - duty, 0) / (1 - duty); return np.asarray(o) - [0, low[g.legs.index(l)], 0], -26 * np.sin(np.pi * w), 0, l["side"] * 24
        return motion.bake(g, "walk", T, np.linspace(0, T, 41), body, feet, True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(g, T, "HandDown"))
    return motion.fit(make, rig, "walk")


def hobble(rig, pace=1.0, stride=1.0, lift=1.0, sway=1.0):
    """Walk for one leg and a cane: he hops forward while he leans on the cane, then swings the cane ahead.  The tip of the cane stays where it is put.  For the rig stick(); also for anyone else with a long stick in one hand if rig.size["cane"] = (foot, grip)."""
    g = _on_arms(rig, (.5,)); H = rig.H; L = motion.scale(rig); T = 1.9 * pace * motion.slow(rig); duty = .62; foot, grip = (b2r(p) for p in rig.size["cane"]); m = g.legs[-1]["side"]

    def make(sink, reach):
        sw = 2.5 * L * stride * reach

        def body(t): a = 2 * np.pi * t / T; c = np.cos(a - .4); return dict(pos=(m * .16 * L * sway * -c, -(.22 * L + sink) + .14 * L * np.sin(a - 2.0), 0), rot=(-3 - 2 * np.sin(2 * a), 5 * np.cos(a), -m * 4 * sway * c), Waist=(-5, -6 * np.cos(a), m * 3 * sway * c), Neck=(5 + 3 * np.sin(2 * a - .6), 6 * np.cos(a), m * 3.5 * sway * np.cos(a - 1.2)), Jaw=(-6, 0, 0))

        def feet(l, t):
            if l is not g.legs[-1]: return motion._step(g, l, t, T, sw, duty, .62 * L * lift, 20, .05 * L)
            u = (t / T - l["phase"]) % 1; w = u / duty if u < duty else 1 - (lambda x: x * x * (3 - 2 * x))((u - duty) / (1 - duty)); up_ = 0 if u < duty else .45 * L * lift * np.sin(np.pi * (u - duty) / (1 - duty)); p = (13 - 26 * w) * min(stride * reach, 1.2); tip = foot + np.array([m * .02 * H, up_, -sw / 2 + sw * w - .04 * H]); return tip + euler((p, 0, -m * 5)) @ (grip - foot) - grip, p, 0, 0
        return motion.bake(g, "walk", T, np.linspace(0, T, 41), body, feet, True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(g, T))
    return motion.fit(make, rig, "walk")


def slump(rig, pace=1.0):
    """Death for a body without legs, for the rig hauler(): he props himself up, his arms give way, and the trunk folds forward over the lump he drags and comes down on its face in front of it."""
    H = rig.H; p = pace * (H / 11) ** .5 * 1.05; T = 4.3 * p; k = lambda q: [(a * p, *b) for a, *b in q]; hull = getattr(rig, "hull", None); under = set(motion._under(rig, "Waist")); top = [q for q in motion.trunk(rig) if q in under]; rest = [q for q in motion.trunk(rig) if q not in under]; end = (-4, 0, 3); lim = rig.j["Waist"]["limits"]["x"][0]; flat = -100.0
    ground = lambda rot: 0.0 if hull is None else -motion._low(rig, rig.solve({}, ((0, 0, 0), rot)), rest)
    if hull is not None: flat = next((float(a) for a in range(-60, int(lim), -1) if motion._low(rig, rig.solve({"Waist": (a, 0, 4)}, ((0, ground(end), 0), end)), top) < .02), float(lim))

    def body(t):
        q = motion.tracks(t, rot=k([(0, 0), (.45, (5, 6, 2)), (1.0, (-2, -7, -3)), (1.6, (-4, 0, 0)), (2.0, -4), (2.9, end), (T / p, end)]), Waist=k([(0, -8), (.45, (16, 10, 0)), (1.0, (-6, -13, -5)), (1.6, -38, "in"), (2.0, -36), (2.85, (flat, 0, 4), "in"), (3.05, (flat + 5, 0, 4)), (3.25, (flat, 0, 4), "in"), (T / p, (flat, 0, 4))]), Neck=k([(0, 5), (.45, -14), (1.0, (18, 12, 6)), (1.6, 30), (2.0, 24), (2.85, (50, 20, 0)), (3.2, (30, 40, 0)), (T / p, (30, 42, 0))]), Head=k([(0, 0), (1.6, 14), (T / p, 0)]), Jaw=k([(0, -6), (.45, -34), (2.0, -20), (T / p, -14)]),
                   ArmR=k([(0, (6, 0, 12)), (.45, (50, 0, 46)), (1.0, (40, 0, 34)), (1.6, (62, 0, 20)), (2.0, (60, 0, 22)), (2.85, (150, 0, 40)), (T / p, (150, 0, 44))]), ElbowR=k([(0, 24), (.45, 46), (1.6, 14), (2.0, 30), (2.85, 20), (T / p, 8)]), ArmL=k([(0, (6, 0, 12)), (.45, (34, 0, 56)), (1.0, (52, 0, 30)), (1.6, (58, 0, 18)), (2.0, (60, 0, 20)), (2.85, (128, 0, 62)), (T / p, (126, 0, 66))]), ElbowL=k([(0, 24), (.45, 60), (1.6, 12), (2.0, 34), (2.85, 24), (T / p, 6)]), WristR=k([(0, 6), (1.6, -20), (T / p, 0)]), WristL=k([(0, 6), (1.6, -20), (T / p, 0)]))
        q["pos"] = np.array([0, ground(q["rot"]), 0]); return q
    return motion.bake(rig, "death", T, motion.grid(T, (.0, .6 * p), (2.0 * p, 2.9 * p), (2.85 * p, 3.3 * p), n=30), body, None, down=lambda t: float(motion.ease(t, 2.3 * p, 2.9 * p)), prone=True, holds=True, legsGiveWay=round(2.0 * p, 3), events=[dict(t=0.0, name="Hit"), dict(t=round(2.0 * p, 3), name="Topples"), dict(t=round(2.85 * p, 3), name="BodyDown"), dict(t=round(3.3 * p, 3), name="FadeGlow"), dict(t=round(T, 3), name="End")])[0]


# ================================================================ shapes.  Everything here is pulled, wound, swollen or snapped, never dripping
def pull(pts, rs, turn=2.4, ribs=2, depth=.16):
    """A strand of pulled taffy through pts (thick where rs is large, thin where it was stretched), twisted like a rope: arms, necks, tails, sagging middles, strings between two lumps.
    turn: studs along it for one twist; ribs: how many ridges run round it; depth: how deep they are (0 = smooth).  -> shape; shape.wind holds the settings that make the stripes follow the twist: cr.add(part, f, ("taffy", f.wind))"""
    pts = [tuple(map(float, p)) for p in pts]; rs = [rs] * len(pts) if np.isscalar(rs) else list(rs); m_ = 8 if len(pts) < 14 else 4; s = spline(pts, m_) if len(pts) > 2 else np.asarray(pts, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]; at = L[::m_] if len(pts) > 2 else L; top = max(rs) * (1 + depth) + .05; lo, hi = s.min(0).astype(F) - F(top), s.max(0).astype(F) + F(top)

    def f(P):
        far = length(P - np.clip(P, lo, hi)); out = (far + .05).astype(F); i = np.nonzero(far < .6)[0]
        if len(i):
            q = P[i]; t, a, r = _along(q, pts); u = np.clip(t, 0, L[-1]); R = smooth_interp(u, at + 1e-5 * np.arange(len(at)), rs); w = np.cos(ribs * (a + 2 * np.pi * t / turn)); R = R * (1 + depth * (np.sqrt(np.abs(w) + .02) * np.sign(w) if ribs > 2 else w) - .3 * depth); over_ = t - u; out[i] = np.where(over_ == 0, r - R, np.sqrt(r * r + over_ ** 2) - R) * F(.86)
        return out
    f.path, f.wind = pts, dict(path=pts, turn=turn, strands=1 if ribs < 3 else 2); return f


def knot(c, r, to, neck=.35, turn=3.0, ribs=3, depth=.07, k=.8):
    """A heavy, swollen lump of taffy wound round itself and drawn out towards the point `to`, where a strand of radius `neck` leaves it: the heavy ends of a stretched body, shoulders, haunches, fists, a chin.
    c, r: middle and three radii of the lump; turn: studs for one twist; depth: of the grooves, as a share of the smallest radius; k: how gradually it is drawn out.  -> shape; shape.wind holds the matching stripes, as with pull()."""
    c, to, r = np.asarray(c, F), np.asarray(to, F), np.ones(3, F) * np.asarray(r, F); u = unit((to - c)[None])[0]; m = float(r.min()); M = frame(u)

    def f(P):
        e = (P - c) @ M; h = np.hypot(e[:, 0], e[:, 1]); d = smin(ellipsoid(P, c, r), capsule(P, c, to, .55 * m, neck), k * m); return (d + depth * m * np.abs(np.sin(.5 * ribs * (np.arctan2(e[:, 1], e[:, 0]) + 2 * np.pi * e[:, 2] / turn))) ** .6 * -step(.15 * m, .6 * m, h) + .5 * depth * m) * F(.85)
    a = c - u * float(np.abs(r @ np.abs(u))); f.path = [tuple(map(float, a)), tuple(map(float, to))]; f.wind = dict(path=f.path, turn=turn, strands=1); return f


def jag(at, direction, amp=.25, size=.5, seed=0):
    """The surface along which hard sugar snaps: sharp teeth and splinters across a plane at `at`, facing `direction`.  -> cut(P): above 0 is what broke away.
    Use it twice: smax(shape(P), cut(P), .01), or snapped(), for the shape, and scorch(paint, cut) for the colour.  size: studs from tooth to tooth."""
    M = frame(direction); at = np.asarray(at, F); q = np.random.default_rng(seed).uniform(0, 1, (3, 3)); W = [(np.cos(a), np.sin(a), 1 / (size * k), p, m) for a, k, p, m in zip(q[:, 0] * .8 + np.array([0, 1.15, 2.2]), (1, .8, 1.7), q[:, 1] * 9, (.5, .35, .4))]

    def cut(P):
        e = (P - at) @ M; h = sum(m * (1 - 4 * np.abs((e[:, 0] * x + e[:, 1] * y) * g + p - np.round((e[:, 0] * x + e[:, 1] * y) * g + p))) for x, y, g, p, m in W); return (e[:, 2] - amp * h) * F(.62)
    return cut


def snapped(f, *cuts):
    """f broken off along one or more jag() surfaces, with edges left sharp.  Sculpt it with crease=35 or so."""
    def g(P):
        d = f(P)
        for c in cuts: d = smax(d, c(P), .008)
        return d
    if hasattr(f, "wind"): g.path, g.wind = f.path, f.wind
    return g


def _grain(k=1.0, seed=4):
    """The inside of a snapped piece: amber sugar with a coarse, sparkling grain."""
    def paint(P, N, c):
        t = fbm(P, 1.0 / k, seed, 3); col = mix(fillcol(P, "#c06a2a"), H("#efa650"), step(.34, .64, t)); _, gap, cid = cells(P, 4.6 / k, seed + 2); col = col * (.84 + .30 * ((cid * 5.3) % 1))[:, None]; col = mix(col, H("#fff0c8"), step(.84, .88, cid) * step(.02, .06, gap) * .85); return mix(col, H(BURNT), .7 * c["cav"])
    return paint


def scorch(paint, *cuts, reach=.32, core=None, k=1.0):
    """Paint for something snapped along jag() surfaces: the surface burns to black-brown towards the break, with an amber lip, and the broken face shows `core` (a paint; cream and amber sugar grain if you leave it out).  reach: studs of burnt edge."""
    core = core or _grain(k)

    def out(P, N, c):
        col = paint(P, N, c); d = np.max([q(P) for q in cuts], 0); j = d + .10 * reach * 4 * (noise(P, 3.0 / k, 77) - .5); col = mix(col, H(BURNT), step(-reach * 1.25, -reach * .55, j) * .95); face = step(-.125, -.095, d); return mix(mix(col, H(AMBER), step(-.19, -.13, d) * (1 - face) * .9), core(P, N, c), face)       # with room for the built mesh, which is off the exact cut by up to .1 studs
    out.lit = getattr(paint, "lit", 0); return out


def shells(c, r, band=.24, bite=None, depth=4, lip=.20, seed=0):
    """A giant sweet made of layers, broken open: where bite(P) < 0 is taken out of the ball, every shell under the first reaches a little further, in steps.  Paint it with ("layers", dict(c0=c, band=band, wear=.35)) and every step gets its own colour.
    r: radius, or three radii.  bite: any shape, such as a wedge for a mouth; depth: how many shells show; lip: studs from one step to the next."""
    c = np.asarray(c, F); R = np.ones(3) * r

    def f(P):
        d = ellipsoid(P, c, R)
        if bite is None: return d
        b = bite(P); out = None
        for i in range(depth + 1): e = smax(d + i * band, -(b + i * lip - .22 * (noise(P, 1.9, seed + i) - .5)) if i < depth else -(b + i * lip), .015); out = e if out is None else np.minimum(out, e)
        return out
    return f


def husk(c, r, along, side=(0, 0, 1), wide=60, tall=80, thick=.12, n=9, ragged=.25, seed=0):
    """A broken piece of a candy shell, as a mesh: a thick, curved plate cut from a ball round c with radius r, its middle at `along`.  Pricked ears, shoulder and knee armour, plates of toffee coming off.
    side: which way is its long axis; wide, tall: degrees; ragged: 0 smooth to .5 torn.  About 10 * n triangles."""
    q = np.random.default_rng(seed); M = frame(along, side); c = np.asarray(c, float); a = 2 * np.pi * (np.arange(n) + q.uniform(-.28, .28, n)) / n; k = 1 - ragged * q.uniform(0, 1, n); tip = lambda x, y, e: c + e * (M @ (np.sin(x) * np.cos(y), np.sin(y), np.cos(x) * np.cos(y)))
    ring_ = lambda f, e: [tip(np.radians(wide / 2) * f * k[i] * np.cos(a[i]), np.radians(tall / 2) * f * k[i] * np.sin(a[i]), e) for i in range(n)]; r = float(r); return mesh.loft([[tip(0, 0, r - thick)], ring_(.6, r - thick), ring_(.97, r - thick), ring_(1, r), ring_(.6, r), [tip(0, 0, r)]], False)


def splinter(a, b, w, t=None, edge=None, seed=0):
    """A flat splinter of sugar glass from a to b, as a mesh of 10 triangles: a crooked blade like a piece of broken window, sharp all round, never a round spike or a crystal.  Teeth, claws, spines, the crown round a broken stump.
    w: half width (a third of the length or more looks best); t: half thickness; edge: which way its flat face looks."""
    a, b = np.asarray(a, float), np.asarray(b, float); t = t or w * .30; q = np.random.default_rng(seed).uniform(0, 1, 6); L = float(np.linalg.norm(b - a)); M = frame(b - a, edge if edge is not None else (.25, 1, .1)); s = 1 if q[0] > .5 else -1; at = lambda x, y, z: a + M @ (x * w * s, y, z * L)
    o = [at(-.85, 0, 0), at(.80, 0, 0), at(.95, 0, .22 + .16 * q[1]), at(.05 + .5 * q[2], 0, 1), at(-.30 - .35 * q[3], 0, .50 + .22 * q[4])]; f, g = at(.12 * q[5], t, .30), at(.12 * q[5], -t, .24); return mesh.Mesh(o + [f, g], [(i, (i + 1) % 5, 5) for i in range(5)] + [((i + 1) % 5, i, 6) for i in range(5)])


def splinters(f, lo, hi, n, size=.9, w=.26, seed=0, where=None, out=(0, 0, 0), sink=.15):
    """n pieces of splinter() standing on the surface of f inside the box lo..hi, leaning towards `out`: a crest, a ruff, sugar growing out of a crack.  where(P, N) -> bool keeps them to one area."""
    P, N = scatter(f, lo, hi, n, seed, where, w * 1.3); q = np.random.default_rng(seed + 1); return sum((splinter(p - m * sink, p + unit((m + np.asarray(out, F) + q.normal(size=3) * .18)[None])[0] * size * q.uniform(.55, 1.2), w * q.uniform(.75, 1.2), edge=q.normal(size=3), seed=i) for i, (p, m) in enumerate(zip(P, N))), None)


def _pop(p, n, r, q):
    """Balls of one burst kernel: three or four fat lobes round a small one."""
    M = frame(n, q.normal(size=3)); k = q.integers(3, 5); a0 = q.uniform(0, 6.28); out = [(p + n * r * .52, r * .50)]
    for i in range(k): a = a0 + 6.28 * i / k + q.uniform(-.3, .3); e = r * q.uniform(.40, .60); out.append((p + M @ np.array([np.cos(a) * r * .62, np.sin(a) * r * .62, r * q.uniform(.0, .55)]), e))
    return out


def popped(f, lo, hi, n, r=.42, seed=0, where=None, gap=None, k=.05):
    """n burst kernels grown over the surface of f, close together: join it with f by smin(f(P), g(P), .04).  Rumps, manes, ruffs, beards, crumbs on a shoulder.  r: size of one kernel in studs; no less than .3 of the creature's k, or it turns to grit."""
    P, N = scatter(f, lo, hi, n, seed, where, gap if gap is not None else r * 1.05); q = np.random.default_rng(seed + 1); B = [b for p, m in zip(P, N) for b in _pop(p, m, r * q.uniform(.75, 1.2), q)]; assert B, "popped: no room for a kernel in that box"; C = np.array([b[0] for b in B], F); R = np.array([b[1] for b in B], F); a, b = C.min(0) - R.max() - .05, C.max(0) + R.max() + .05

    def g(P):
        far = length(P - np.clip(P, a, b)); out = (far + .05).astype(F); i = np.nonzero(far < .5)[0]
        for s in range(0, len(i), 20000):
            j = i[s:s + 20000]; d = np.sqrt(np.maximum(((P[j][:, None] - C[None]) ** 2).sum(2), 1e-9)) - R; d = np.partition(d, 1, 1)[:, :2] if len(R) > 1 else np.c_[d, d + 9]; out[j] = smin(d[:, 0], d[:, 1], k) + .22 * r * (noise(P[j], 1.1 / r, seed + 2) - .5)
        return out
    return g


def cloud(c, r, wind=.55, depth=.03, puffs=16, twist=.30, tufts=0, soft=.20, R=None, seed=0):
    """A lump of spun sugar: fat billows with threads wound over them in soft, uneven ropes.  Bodies, wigs, beards, ruffs.  r: three radii; wind: studs from rope to rope; twist: how steeply they climb; tufts: how many peaks are torn out of it, all trailing the same way round (2 or 3 for an outline; more look like horns).  One solid piece; paint it with "floss".
    Keep it wider at the top or lopsided: a round heap with a point looks like soft ice cream, and few, deep folds look like a brain."""
    q = np.random.default_rng(seed); c, r = np.asarray(c, F), np.ones(3, F) * np.asarray(r, F); i = np.arange(puffs) + .5; h = np.arccos(1 - 2 * i / puffs); g = np.pi * (1 + 5 ** .5) * i; D = np.stack([np.cos(g) * np.sin(h), np.sin(g) * np.sin(h), np.cos(h)], 1); B = [((D[j] + q.normal(size=3) * .12) * r * q.uniform(.62, .80), float(r.min()) * q.uniform(.40, .60)) for j in range(puffs)]; m = float(r.min()); V_ = unit(np.stack([np.cos(g[:tufts] * 1.7 + 1), np.sin(g[:tufts] * 1.7 + 1), np.linspace(-.35, .95, max(tufts, 1))[:tufts]], 1)) if tufts else ()
    T = [(d * r * .72, d * r * .94 + np.cross([0, 0, 1.0], d) * m * .40 + np.array([0, 0, .08 * m]), d * r * q.uniform(1.0, 1.12) + np.cross([0, 0, 1.0], d) * m * q.uniform(.85, 1.1) + np.array([0, 0, q.uniform(.15, .40) * m])) for d in V_]

    def f(P):
        e = local(P, c, R); d = ellipsoid(e, (0, 0, 0), r * F(.80))
        for p, s in B: d = smin(d, sphere(e, p.astype(F), s), soft * m)
        for a, b, z in T: d = smin(d, np.minimum(capsule(e, a.astype(F), b.astype(F), .40 * m, .27 * m), capsule(e, b.astype(F), z.astype(F), .27 * m, .07 * m)), .16 * m)
        t = (e[:, 2] + twist * e[:, 0] - .5 * twist * e[:, 1]) / wind + 2.6 * (noise(e, .8 / float(r.min()) ** .5, seed + 3) - .5); return (d - depth * (np.abs(np.sin(np.pi * t)) ** .7 - .6) * step(-.1, .5, noise(e, .9, seed + 5))) * F(.85)
    return f


def pane(outline, half, c=(0, 0, 0), R=None, ragged=.22, step_=.45, seed=0):
    """A sheet of brittle or sugar glass standing in the local XZ plane: outline [(x, z) ...], `half` thick each way, with every side broken into points about step_ studs apart.  Join figures cast in it with smin(pane, figure, .1); paint it with "brittle"."""
    q = np.random.default_rng(seed); o = [np.asarray(p, float) for p in outline]; area = sum(o[i - 1][0] * o[i][1] - o[i][0] * o[i - 1][1] for i in range(len(o))); pts = []
    for i in range(len(o)):
        a, b = o[i], o[(i + 1) % len(o)]; d = b - a; L = float(np.hypot(*d)); m = np.array([-d[1], d[0]]) / max(L, 1e-9) * (1 if area > 0 else -1); k = max(int(round(L / step_)), 1); pts.append(a)
        for j in range(1, k): pts.append(a + d * (j + q.uniform(-.3, .3)) / k + m * ragged * (q.uniform(.45, 1) if j % 2 else q.uniform(-.25, .15)))
    return lambda P: prism(P, [tuple(p) for p in pts], half, c, R, .015)


def bitten(f, p, r=.5, n=5, wide=200, axis=(0, 1, 0), start=0):
    """f with a bite out of its rim at p: a row of n round tooth marks on an arc, cut right through along axis."""
    M = frame(axis, (0, 0, 1)); p = np.asarray(p, F); a = np.radians(start - wide / 2 + wide * np.arange(n) / max(n - 1, 1)); C = np.stack([np.cos(a), np.sin(a)], 1) * r

    def g(P):
        e = (P - p) @ M; h = np.hypot(e[:, 0], e[:, 1]) - r
        for x, y in C.astype(F): h = np.minimum(h, np.hypot(e[:, 0] - x, e[:, 1] - y) - r * .36)
        return smax(f(P), -h, .012)
    return g


def crook(foot, top, R=.9, bend=200, front=(0, 1, 0), n=7):
    """Points of a candy cane from `foot` up to `top`, then over in a hook of radius R towards `front`.  Make it with mesh.sweep(points, r, 8) or pull(points, r); paint: ("cane", dict(path=points, turn=6 * r)).  Weapons, tails, ears, handles."""
    a, b = np.asarray(foot, float), np.asarray(top, float); u = (b - a) / np.linalg.norm(b - a); d = np.asarray(front, float); d = d - u * (d @ u); d = d / np.linalg.norm(d); m = b + d * R; t = np.radians(np.linspace(0, bend, n)); return [tuple(a + (b - a) * k) for k in (0, .5)] + [tuple(m - d * R * np.cos(x) + u * R * np.sin(x)) for x in t]


def coil(c, r, turns=1.6, axis=(1, 0, 0), start=0, inner=.12, rise=0.0, n=9):
    """Points of a flat roll, like a liquorice wheel or a curled tail, from the rim inwards: use with pull().  rise: studs its middle stands out along axis."""
    M = frame(axis, (0, 0, 1)); c = np.asarray(c, float); k = int(turns * n) + 1; t = np.linspace(0, 1, k); return [tuple(c + M @ (r * (1 - (1 - inner) * x) * np.cos(np.radians(start) + 2 * np.pi * turns * x), r * (1 - (1 - inner) * x) * np.sin(np.radians(start) + 2 * np.pi * turns * x), rise * x)) for x in t]


def twist_end(a, b, r, neck=.25, pleats=7, seed=0):
    """The twisted end of a sweet wrapper, as a mesh: pinched to a neck at a, flaring to a pleated, uneven fan at b.  Ears, cuffs, ruffs, tails, bows.  r: radius of the fan.  About 12 * pleats triangles; paint it with "cloth"."""
    a, b = np.asarray(a, float), np.asarray(b, float); M = frame(b - a); q = np.random.default_rng(seed); m = 2 * pleats; e = q.uniform(.8, 1.15, m); L = b - a; ring_ = lambda h, k, z, tw: [a + L * (h * (e[i] if h > .5 else 1)) + M @ (r * k * (1 if i % 2 else z) * np.cos(np.pi * (i + tw) / pleats), r * k * (1 if i % 2 else z) * np.sin(np.pi * (i + tw) / pleats), 0) for i in range(m)]
    return mesh.loft([ring_(-.12, neck * 1.2, .8, 0), ring_(.12, neck, .7, .8), ring_(.97, 1, .62, 1.6), ring_(.72, .55, .5, 1.6), [a + L * .30]], True)
