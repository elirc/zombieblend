"""Hall of Mirrors (wave 8): broken funhouse mirrors in frames of chipped gilt, bent chrome, black backing board, painted reflections in cold silver, magenta glow.  Wavy, swollen and squeezed shapes, never spikes."""
from paint import *
from rig import *
import mesh, motion, shapes

WAVE = 8


# ---------------------------------------------------------------- recipes
def _hits(P, f, seed):
    """The nearest of many scattered points, f per stud.  -> the way from it to P in studs, its random number, how clearly it is the nearest (studs)"""
    q = P * F(f) + np.array([seed * 5.17 + .3, seed * 2.39 + .7, seed * 3.61 + .1], F); i0 = np.floor(q); t = (q - i0).astype(F); i = i0.astype(np.int32); d1 = np.full(len(P), 9, F); d2 = d1.copy(); cid = np.zeros(len(P), F); D = np.zeros((len(P), 3), F); rnd = lambda k: noise(k.astype(F) * 7.31 + .5, 1.0, 0)
    for o in np.stack(np.meshgrid((-1, 0, 1), (-1, 0, 1), (-1, 0, 1), indexing="ij"), -1).reshape(-1, 3):
        n = i + o.astype(np.int32); j = np.stack([rnd(n + [3, 0, 0]), rnd(n + [0, 11, 0]), rnd(n + [0, 0, 29])], 1); e = t - (o + .5 + (j - .5) * .8).astype(F); d = length(e); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); D = np.where(m[:, None], e, D); cid = np.where(m, rnd(n + [17, 5, 41]), cid)
    return D / F(f), cid, (d2 - d1) / F(f)


def _shatter(P, N, hits, seed, size, ring):
    """Cracks that run outwards from each blow, with straight cracks across from one to the next here and there.  -> studs to the nearest crack, a random number for every splinter, 1 near the blow .. 0 where the glass is whole (for the cracks, and for the splinters), studs from the blow"""
    if hits is None: d, cid, sure = _hits(P, .50, seed)
    else:
        C = np.asarray(hits, F).reshape(-1, 3); e = np.stack([length(P - c) for c in C]); k = e.argmin(0); d = P - C[k]; cid = ((np.sin(C @ v(12.9, 7.8, 37.7) + seed * 2.7 + np.arange(len(C))) * 437.5) % 1).astype(F)[k]; sure = np.sort(e, 0)[1] - e.min(0) if len(C) > 1 else np.full(len(P), 9, F)
    h = lambda i, s: ((np.sin(i * 12.99 + cid * 61.7 + s) * 43.76) % 1).astype(F); dn = (d * N).sum(1); d = d - dn[:, None] * N; r = length(d) + 1e-5; full = r + 1.5 * np.maximum(np.abs(dn) - .12, 0); ref = unit(v(.15, -.45, .88)); e1 = unit(ref - (N @ ref)[:, None] * N); e2 = np.cross(N, e1); ph = np.arctan2((d * e2).sum(1), (d * e1).sum(1)) + cid * 6.28
    n = 6 + np.floor(cid * 2.99); s = ph / (2 * np.pi) * n + .30 * (noise(P, 1.1, seed + 9) - .5); s0 = np.floor(s); best = np.full(len(P), 9, F); j = np.zeros(len(P), F); i = j.copy(); lo = np.full(len(P), -9, F); hi = np.full(len(P), 9, F)
    for q in (-1, 0, 1, 2):                                                                    # the cracks around P: straight, at uneven angles; the piece of glass lies between the last one before P and the first one after it
        k = (s0 + q) % n; a = s0 + q + .70 * (h(k, 7) - .5); e = s - a; m = np.abs(e) < best; best = np.where(m, np.abs(e), best); j = np.where(m, k, j); m = (e >= 0) & (a > lo); lo = np.where(m, a, lo); i = np.where(m, k, i); hi = np.where(e < 0, np.minimum(hi, a), hi)
    sure = step(0, .3, sure) * step(.75, .40, np.abs(dn)); reach = size * (.45 + .75 * h(j, 1)); near = step(1.0, .35, full / reach) * sure; side = np.where(full < reach, r * np.sin(np.minimum(best * 2 * np.pi / n, 1.57)), 9)
    w = ring * (.70 + 1.1 * h(i, 2)); u = r * np.cos((s - (lo + hi) / 2) * 2 * np.pi / n) / w; a, b = h(i, 3) > .30, h(i, 5) > .62; hoop = np.minimum(np.where(a, np.abs(u - 1), 9), np.where(b, np.abs(u - 1.75), 9)) * w; m = a * (u > 1) + 2. * b * (u > 1.75); hoop = np.where(full < size * .85, hoop, 9); whole = step(size * .95, size * .5, full) * sure
    return np.minimum(side, hoop), h(i, 4 + m), np.where(hoop < side, whole, near), whole, r


@recipe(studs=("hits", "width", "spread"))
def mirror(base="#a4aebb", pale="#f4f8fc", deep="#2b303c", crack="#08090c", leak="#ff2fd0", wave=1.4, broken=1.0, hits=None, width=.10, spread=1.7, tilt=1.0, lean=(.62, .34, .70), pattern=None, seed=0):
    """Broken funhouse mirror: glare and dark bands that swim, and jump at every crack.  Black cracks with one bright edge run out from each blow, magenta deep inside.
    hits: where it was struck [(x, y, z) ...]; width of a crack and how far they spread, in studs; broken: 0 whole .. 1; tilt: how far the reflection jumps on a piece that is turned a little; pattern(P, N, col) paints what is seen in it (see drawing())."""
    a = unit(np.asarray(lean, F)); b = unit(np.cross(a, v(.3, 1, .2)))

    def paint(P, N, c):
        z = np.zeros(len(P), F); gap, sid, near, whole, r = _shatter(P, N, hits, seed, spread, .25 * spread) if broken > 0 else (z + 9, z, z, z, z + 9); jump = (sid - .5) * 2 * whole ** .5; Q = P + (jump * .8)[:, None] * a
        s = Q @ b; g = (Q @ a + tilt * (N @ a) + .30 * np.sin(2 * np.pi * s / 2.7 + seed) + .7 * (noise(Q, .55, seed + 1) - .5)) / wave; x = g % 1
        col = mix(fillcol(P, base), H(deep), step(.44, .60, x) * step(.80, .765, x) * .92); col = mix(col, H(pale), step(.02, .045, x) * step(.27, .245, x)); col = mix(col, H(pale), step(.335, .355, x) * step(.41, .39, x) * .85)
        if pattern: col = pattern(Q, N, col)
        col = col * (1 + .26 * jump)[:, None]
        w = np.minimum(.5 * width * broken * near ** .5, .2 * width + .16 * r); col = mix(col, H("#ffffff"), step(w + .75 * width, w + .45 * width, gap) * (near > .05) * .8); col = mix(col, H(crack), step(w + .12 * width, w - .05 * width, gap) * (near > .01))
        if leak: col = mix(col, H(leak), np.maximum(step(.60, .92, near) * step(w * .55 + .001, w * .34, gap), step(.75 * width, .45 * width, r) * (whole > .5)))
        return mix(col, H(crack), .5 * c["cav"])
    return paint


@recipe(studs=("at", "r"))
def lens(base="#8d98a8", pale="#f4f8fc", deep="#1c202a", rings=2.0, at=None, r=1.0, face=(-.25, 1, .35), seed=0):
    """Bulging mirror: the whole room squeezed into rings that crowd towards the rim, with one bent window of light.  For swollen, round things; it follows their roundness.  On something flat give the middle `at` and the radius r in studs."""
    d = unit(np.asarray(face, F)); sx = unit(np.cross(d, v(0, 0, 1))); up = np.cross(sx, d)

    def paint(P, N, c):
        if at is None: n = N
        else: q = (P - np.asarray(at, F)) / F(r); n = q - (q @ d)[:, None] * d; n = n + d * np.sqrt(np.clip(1 - (n * n).sum(1), 0, 1))[:, None]
        X, Y = n @ sx, n @ up; e = np.clip(1 - n @ d, 0, 2); t = np.sqrt(2 * e); ang = np.arctan2(Y, X); t = t * (1 + .10 * np.sin(2 * ang + seed) + .05 * np.sin(5 * ang)); sky = Y + .34 - .62 * X * X + .05 * np.sin(6 * X + seed)
        col = mix(fillcol(P, base), H(pale), step(.10, .80, sky) * .55); col = mix(col, H(deep), step(-.02, -.06, sky) * (.95 - .55 * step(-.08, -.62, sky)))                     # the room: floor, horizon, light above
        x = rings * np.clip(t - .82, 0, 2) ** 1.25 * 1.6; y = x % 1; col = np.where((x > 0)[:, None], mix(mix(fillcol(P, base), H(deep), step(.35, .60, y) * step(1.0, .92, y)), H(pale), step(.02, .10, y) * step(.34, .26, y)), col)
        turn = np.abs((ang - 2.25 + np.pi) % (2 * np.pi) - np.pi); g = step(.26, .29, t) * step(.70, .67, t) * step(.66, .60, turn) * step(.05, .09, np.abs(turn - .16)); return mix(mix(col, H("#ffffff"), g), H(deep), .5 * c["cav"])
    return paint


@recipe
def chrome(sky="#eef4fb", zenith="#76828f", ground="#66707e", line="#0a0c11", pits=.35, wobble=.14, seed=0):
    """Bent chrome: white sky over a hard black horizon that bends with every dent.  The bands follow the shape, so it suits tubes and knobs."""
    def paint(P, N, c):
        t = N[:, 2] + wobble * 2.2 * np.sin(2 * np.pi * (P @ unit(v(.5, .4, .75))) / 1.2 + 3 * noise(P, 1.0, seed)) + .5 * wobble * (noise(P, 2.0, seed + 2) - .5)
        col = mix(fillcol(P, line), H(ground), step(-.10, -.40, t)); col = mix(col, H("#c3cdd9"), step(-.50, -.95, t) * .8); col = mix(col, H(sky), step(-.02, .03, t)); col = mix(col, H(zenith), step(.16, .62, t)); col = mix(col, H("#ffffff"), step(.86, .93, t))
        col = mix(col, H("#23252c"), step(.74, .80, fbm(P, 3.6, seed + 6, 2)) * pits); return lighten(mix(col, H(line), .6 * c["cav"]), .6 * c["edge"])
    return paint


@recipe
def gilt(base="#c9952f", light="#ffe5a2", dark="#7a4d18", bole="#84261a", gesso="#ece5d6", chip=.42, seed=0):
    """Gold leaf on carved wood: chipped down to a rim of red clay and the white plaster below it."""
    def paint(P, N, c):
        n = fbm(P, 1.5, seed, 2); col = mix(fillcol(P, base), H(dark), step(.42, .20, n) * .55); col = mix(col, H(light), step(.52, .70, n) * .5); col = mix(col, H(dark) * .7, .9 * c["cav"]); col = mix(col, H(light), np.clip(1.1 * c["edge"], 0, .9))
        w = fbm(P, 2.5, seed + 4, 3) + .05 * c["edge"]; t = .74 - .20 * chip; col = mix(col, H(bole), step(t - .045, t - .03, w)); return mix(col, H(gesso) * (.82 + .3 * noise(P, 5, seed + 5))[:, None], step(t + .012, t + .03, w))
    return paint


@recipe
def board(base="#262830", worn="#7d6a56", silver="#c3ccd6", peel=.5, seed=0):
    """Backing board: flat black paint, worn to brown board, with bare silver where the back of the mirror has peeled."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.62 + .85 * stretched(P, (.2, .2, 1), 3.6, .5, seed, 2))[:, None]; w = fbm(P, 2.0, seed + 2, 3) + .10 * c["edge"]; t = .72 - .18 * peel
        col = mix(col, H("#0b0b0f"), step(t - .10, t - .055, w) * .8); col = mix(col, H(worn), step(t - .05, t - .035, w)); col = mix(col, H(silver), step(t + .025, t + .04, w)); return mix(mix(col, H("#060608"), .6 * c["cav"]), H(worn), .7 * c["edge"])
    return paint


@recipe
def ripple(dark="#2b303d", mid="#8f99aa", light="#dfe7ef", band=.54, squeeze=.6, axis=(0, .12, 1), seed=0):
    """A hound's grey coat as a bent mirror shows it: each wave starts at a bright, sharp crest and sinks into black, wide here and squeezed there."""
    a = unit(np.asarray(axis, F)); b = unit(np.cross(a, v(.55, 1, 0)))

    def paint(P, N, c):
        h = P @ a; s = P @ b; g = h / band + squeeze * .9 * np.sin(2 * np.pi * h / (band * 5.2) + seed) + .42 * np.sin(2 * np.pi * (s / 1.9 + .35 * h) + 2.5 * noise(P, .5, seed + 2)) + 1.6 * (noise(P, .55, seed) - .5); x = g % 1; big = noise(np.stack([np.floor(g) * 1.7, h * 0, h * 0], 1), 1.0, seed + 5)
        col = mix(fillcol(P, light), H(mid), .55 * step(.02, .09, x) + .45 * step(.06, .42, x)); col = mix(col, H(dark), step(.46, .93, x)); col = mix(col, H(light), step(.955, .995, x)); col = col * (.72 + .5 * big)[:, None]; return lighten(mix(col, H("#0a0b10"), .6 * c["cav"]), .5 * c["edge"])
    return paint


@recipe
def foxed(base="#c9d2dc", grey="#76818f", rot="#121217", rust="#7a5232", age=.5, seed=0):
    """Old silvering gone blind: smooth cold silver with crowds of round black blooms, brown at the rim, that creep out of every hollow.  Faces, hands, teeth, claws."""
    def paint(P, N, c):
        n = fbm(P, 1.2, seed, 2) - .14 * N[:, 2]; col = mix(fillcol(P, base), H(grey), step(.34, .66, n)); col = mix(col, H("#ffffff"), step(.36, .345, n) * .6)
        lo = .57 - .24 * age + .32 * max(.5 - age, 0); area = step(lo, lo + .18, fbm(P, 1.3, seed + 4, 2) + .50 * c["cav"] + .25 * (1 - c["ao"])); rim_ = np.zeros(len(P), F); hole = rim_.copy()
        for f, s in ((2.5, 6), (4.8, 7)): d, _, cid = cells(P + .07 * (noise(P, 4.4, seed + s)[:, None] - .5), f, seed + s); q = d - area * (.22 + .42 * cid); hole = np.maximum(hole, step(.03, -.03, q) * (area > .02)); rim_ = np.maximum(rim_, step(.20, .05, q) * area)
        return mix(mix(mix(col, H(rust), .8 * rim_), H(rot), .96 * hole), H("#ffffff"), .7 * c["edge"])
    return paint


@recipe(studs=("about",))
def check(base="#1d1826", light="#b9c2ce", size=.40, bulge=.55, about=None, n=16, seed=0):
    """Showman's cloth in a bent chessboard: rows of squares that swell and shrink as if a lens slid over them.  about=(x, y): n squares round an upright line, for coats, sleeves and skirts."""
    def paint(P, N, c):
        z = P[:, 2] / size; s = (P[:, 0] + .8 * P[:, 1]) / size if about is None else np.arctan2(P[:, 1] - about[1], P[:, 0] - about[0]) / (2 * np.pi) * n
        q = np.stack([s, z], 1); q = q + bulge * np.stack([np.sin(2 * np.pi * (z / 5.1 + .2 * np.sin(s * .7)) + seed), np.sin(2 * np.pi * (s / 5.7 + .11 * z) + 1.7 * seed)], 1); u = np.abs((q % 2) - 1) - .5; d = u[:, 0] * u[:, 1] / (np.abs(u).sum(1) + .02)
        col = mix(fillcol(P, base), H(light), step(-.022, .022, d)); col = col * (.70 + .50 * fbm(P, 1.3, seed + 3, 3))[:, None]; col = stains(P, col, "#3a2a48", 1.5, seed + 8, .56, .72, .45); return lighten(mix(col, H("#0a090d"), .6 * c["cav"]), .5 * c["edge"])
    return paint


@recipe
def putty(base="#cfccc2", cloth="#47536a", dark="#262d3c", smear=.55, seed=0):
    """Blue-grey work clothes with glazier's putty wiped off on them, three fingers at a time.  smear=1 is putty through and through, with the marks of the fingers."""
    def paint(P, N, c):
        P = P * F(2.1); col = mix(fillcol(P, dark), H(cloth), step(.24, .60, fbm(P, 1.5, seed, 3))); d, cid, _ = _hits(P + .22 * (np.stack([noise(P, 1.3, seed + 11 + i) for i in range(3)], 1) - .5), .66, seed + 5); a = cid * 23; ax = np.stack([np.cos(a), np.cos(a) * .5, np.sin(a) * .9], 1); ax = unit(ax - (ax * N).sum(1)[:, None] * N); u, w = (d * ax).sum(1), (d * np.cross(ax, N)).sum(1); off = np.abs((d * N).sum(1)) + 9 * (cid > .30 + .8 * smear); gap = np.full(len(P), 9, F)
        for i in range(3): h = (cid * (7.3 + 4.1 * i) + i * .41) % 1; lo, hi = -.62 + .35 * h, .20 + .55 * ((h * 5.7) % 1); q = np.clip(u, lo, hi); gap = np.minimum(gap, np.hypot(u - q, w - (i - 1) * .24 + .10 * np.sin(2.4 * u)) - .145 * (1 - .6 * (q - lo) / (hi - lo)))
        gap = gap + 9 * (off > .85)
        if smear < 1: col = mix(mix(col, H("#12141b"), step(.12, .02, gap) * .6), H(base), step(.015, -.015, gap)); col = mix(col, H("#ffffff"), step(-.05, -.09, gap) * .35)
        else: col = fillcol(P, base) * (.88 + .24 * noise(P, 1.6, seed + 8))[:, None]; col = mix(mix(col, H("#77757a"), step(.07, .01, gap) * .75), H("#efede6"), step(.0, -.04, gap) * .9)
        return lighten(mix(col, H("#121318"), .6 * c["cav"]), .5 * c["edge"])
    return paint


@recipe(studs=("at",))
def endless(hot="#ffe6fb", mid="#ff2fd0", cool="#8f0c7c", dark="#2a0426", at=None, gap=.36, seed=0):
    """The light between two mirrors: frame within frame within frame, each dimmer.  Give it to a Glow_ part behind broken glass, with the middle `at`; without it the light only ripples."""
    def paint(P, N, c):
        if at is None: g = (P[:, 2] * .8 + P[:, 0] * .35 + P[:, 1] * .3) / gap + 1.3 * noise(P, 1.1, seed); far = 0
        else: q = P - np.asarray(at, F); q = q + .14 * np.sin(q[:, [2, 0, 1]] * 3.1 + seed); r = (np.abs(q[:, 0]) ** 4 + np.abs(q[:, 1]) ** 4 + (np.abs(q[:, 2]) * .72) ** 4) ** .25; g = np.sqrt(r / gap) * 1.9; far = step(1.5, 5.0, g)
        x = g % 1; col = mix(fillcol(P, mid), H(cool), step(.42, .70, x) * step(1.0, .93, x)); col = mix(col, H(hot), step(.02, .08, x) * step(.26, .16, x)); return mix(col, H(dark), far * .5) if at is not None else col
    paint.lit = 1.0; return paint


STYLE = Style("mirrors",
    dict(silver="#a4aebb", white="#f4f8fc", steel="#2b303c", black="#17181d", gold="#c9952f", plum="#1d1826", hot="#ffe6fb", mid="#ff2fd0", cool="#a3128a"),
    dict(
        skin=("ripple", {}),
        skin2=("foxed", {}),
        plate=("mirror", dict(base="silver", pale="white", deep="steel", leak="mid", width=.12, spread=2.2)),
        trim=("gilt", dict(base="gold")),
        cloth=("check", dict(base="plum")),
        wood=("board", dict(base="black")),
        bone=("foxed", dict(base="#e6ebef", grey="#9aa5b3", age=.05)),
        claw=("chrome", dict(pits=.2)),
        dark=("plain", dict(base="#0d0d12")),
        rope=("chrome", {}),
        glow=("endless", dict(hot="hot", mid="mid", cool="cool")),
        eye=("endless", dict(hot="hot", mid="mid", cool="#c414aa", gap=.32))),
    Look(ao=.55, cav=.42, edge=.42, top=.14, cool=(.92, .96, 1.10), relief=.4))


# ---------------------------------------------------------------- starting rigs
START = dict(tall="tall(shoulder=8.4)", arch="arch(height=13)                         # brings its own narrow walk, the attack fold and the death topple; it still needs a second attack")


def tall(shoulder=8.4, **kw):
    """A dog stretched upwards: very high shoulders and neck, tiny hindquarters.  The ready-made bite swings the neck right down in front, so that the jaws reach a player, and the death lays it on the floor (rig.layers does both)."""
    g = quadruped(**{**dict(shoulder=shoulder, length=.62, width=.52, leg=.80, hip=.50, neck=1.75, neck_up=66, head=.62, bulk=.72, paw=.85), **kw}); g.limit("Neck", x=(-150, 40), y=(-70, 70)).limit("Head", x=(-70, 130)); e = lambda t, a, b: float(step(a, b, t))

    def stoop(name, t, T, pose):
        k, n, h = (e(t, .40 * T, .505 * T) * (1 - e(t, .64 * T, .92 * T)), -98, 88) if name == "bite" else (e(t, .30 * T, .62 * T), -55, 48) if name == "death" else (0, 0, 0)
        for j, a in (("Neck", n), ("Head", h)): pose[j] = np.asarray(pose.get(j, (0, 0, 0)), float) + [a * k, 0, 0]
    g.layers = [stoop]; return g


def arch(height=13.0, span=6.6, crook=1.0, thick=1.0):
    """Mirror panels pinned end to end into a gateway that walks on its two ends.  The pins run front to back, so it can fold shut on whatever is under it, and at the top each side also swings to and fro.
    Parts: Lintel (the top panel, joint Root), then Left/Right + Upper, Lower, Foot.  span: between the middles of the feet; panels 2 wide on the default still pass a 12 stud gate.  crook: 0 is an even arch, 1 a lopsided one.
    It brings ARCH_CLIPS along, because the plain walk is too wide for the gates, the ready-made death bends flat panels, and sweep needs arms.  slam only drops its weight, so give it a second attack of its own."""
    H = float(height); w = span / 2; g = Rig("biped", H); g.size = dict(height=H, span=span, bulk=thick); r = .040 * H * thick; k = crook; g.add("Root", None, (0, 0, .87 * H), "Lintel", dict(x=(-100, 100), y=(-180, 180), z=(-60, 60)), r=1.6 * r)
    for s, n, hip, knee, ank, ph in ((-1, "Left", (.50, .835 - .035 * k), (1.02, .52 + .03 * k), (.98, .175), 0.0), (1, "Right", (.50, .835 + .035 * k), (.96 + .06 * k, .52 - .04 * k), (1.0, .175), .5)):
        add_leg(g, n, "Root", (s * hip[0] * w, 0, hip[1] * H), (s * knee[0] * w, 0, knee[1] * H), (s * ank[0] * w, 0, ank[1] * H), (1.2 * r, r, r), .016 * H, "Foot", phase=ph, hinge=(0, 1, 0))
    g.clips = dict(ARCH_CLIPS); return g


def fold(rig, reach=.72, pace=1.0):
    """Attack for the arch: it sinks, rears up, and drops with its two ends snapping together under it.  reach: how far each foot travels towards the middle, 0 to 1."""
    p = pace; go = [abs(rig.at(l["foot"])[0]) * reach for l in rig.legs]; far = dict(zip([l["name"] for l in rig.legs], go)); H = rig.H
    body = lambda t: motion.tracks(t, pos=[(0, 0), (.7 * p, (0, -.045 * H, 0)), (1.5 * p, (0, .012 * H, .035 * H)), (1.65 * p, (0, .012 * H, .035 * H)), (2.1 * p, (0, -.09 * H, 0), "in"), (2.8 * p, (0, -.09 * H, 0)), (4.2 * p, 0)], rot=[(0, 0), (.7 * p, (-7, 0, 4)), (1.5 * p, (13, 0, -3)), (1.65 * p, (13, 0, -3)), (2.1 * p, (-4, 0, 0), "in"), (2.8 * p, (-4, 0, 0)), (4.2 * p, 0)])

    def feet(l, t): k = float(motion.curve(t, [(0, 0), (1.6 * p, 0), (2.1 * p, 1, "in"), (2.8 * p, 1), (4.2 * p, 0)])[0]); return (-l["side"] * far[l["name"]] * k, .04 * H * abs(np.sin(np.pi * k)), 0), 0
    A, _ = motion.bake(rig, "fold", 4.2 * p, motion.grid(4.2 * p, (1.6 * p, 2.3 * p), 2.1 * p), body, feet, windUpEnds=round(1.6 * p, 3), hitTime=round(2.1 * p, 3), hitWindow=[round(2.0 * p, 3), round(2.3 * p, 3)]); return motion.mark_hit(rig, A, 2.1 * p, ["LeftLower", "RightLower"])


def topple(rig, pace=1.0):
    """Death for the arch and other flat, upright things: it sways, stands still for a moment, and goes over forwards in one piece like a mirror off a wall."""
    p = pace * (rig.H / 11) ** .5; T = 4.4 * p; g0, g1 = 1.3 * p, 2.5 * p; J = np.array(rig.j[rig.order[0]]["pos"], float); toe = np.array([0, .02, np.mean([rig.j[l["foot"]]["pos"][2] - l["toe"] for l in rig.legs])]); L = .05 * rig.H; u = lambda t: float(motion.curve(t, [(0, 0), (g0, 0), (g0 + .35 * p, .05), (g1, 1, "in")])[0])

    def body(t):
        a = u(t); q = motion.tracks(t, pos=[(0, 0), (.4 * p, (.6 * L, -.3 * L, 0)), (.9 * p, (-.5 * L, -.2 * L, 0)), (g0, 0)], rot=[(0, 0), (.4 * p, (2, 0, 5)), (.9 * p, (-2, 0, -4)), (g0, 0)])
        if a > 0: q["pos"] = toe + motion.euler((-89 * a, 0, 0)) @ (J - toe) - J; q["rot"] = np.array([-89 * a + 2.5 * motion.bump(t, g1, g1 + .4 * p), 0, 0])
        return q
    A = motion.bake(rig, "death", T, motion.grid(T, (0, g0), (g0, g1), (g1, g1 + .5 * p), n=30), body, lambda l, t: motion.roll(rig, l, np.zeros(3), 89 * u(t)), down=lambda t: float(motion.ease(t, g1 - .25 * p, g1)), prone=True, holds=True, legsGiveWay=round(g0, 3), events=[dict(t=0.0, name="Hit"), dict(t=round(g0, 3), name="Topples"), dict(t=round(g1, 3), name="BodyDown"), dict(t=round(g1 + .4 * p, 3), name="FadeGlow"), dict(t=round(T, 3), name="End")]); return A[0] if isinstance(A, tuple) else A


ARCH_CLIPS = dict(walk=dict(sway=.4, lift=.35, stride=.8), sweep=None, fold=fold, death=topple)


# ---------------------------------------------------------------- shapes
def outline(w, h, wave=.075, n=1.6, pinch=.06, top=.16, square=5.0, m=28, seed=0):
    """The edge of a bent mirror: an upright oblong with round corners whose two sides sway together.  -> m points (x, z) round its middle, for pane, mesh.plate or prism.
    wave: sway as a share of the width; n: how many bends from bottom to top; pinch: waist and swelling; top: height of the arched head as a share of h; square: 2 is an oval, 8 nearly a box."""
    a = np.linspace(0, 2 * np.pi, 480, endpoint=False); c, s = np.cos(a), np.sin(a); e = 2 / square; x = np.sign(c) * np.abs(c) ** e; z = np.sign(s) * np.abs(s) ** e * .5; z = z + top * (1 - x * x) * (z > 0) * np.abs(z) * 2 - top / 2 * (z + .5); f = seed * 1.7
    X = x * w / 2 * (1 + pinch * np.sin(2 * np.pi * n * z + f + 1.2)) + wave * w * np.sin(2 * np.pi * n * z + f); Z = z * h + wave * .5 * w * np.sin(2.2 * x + f * 2.3); q = np.stack([X, Z], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.roll(q, -1, 0) - q, axis=1))]; t = np.linspace(0, L[-1], m, endpoint=False); q = np.concatenate([q, q[:1]]); return [(float(np.interp(u, L, q[:, 0])), float(np.interp(u, L, q[:, 1]))) for u in t]


def _slab(pts, y0, y1, rings=1):
    """Closed plate with inner rings of points, so that it can be bent."""
    P = np.array(pts, float); c = P.mean(0); S = [(i + 1) / rings for i in range(rings)]; g = lambda s, y: [(c[0] + (x - c[0]) * s, y, c[1] + (z - c[1]) * s) for x, z in P]; return mesh.loft([[(c[0], y0, c[1])]] + [g(s, y0) for s in S] + [g(s, y1) for s in S[::-1]] + [[(c[0], y1, c[1])]])


def _splinters(pts, hit, n, gap, thick, tilt, lost, seed):
    """The pane broken into plates that keep a gap between them: cracks run from `hit` to the edge, each with a kink."""
    rnd = np.random.default_rng(seed + 5); P = np.array(pts, float); hub = np.array(hit, float); A = np.unwrap(np.arctan2(*(P - hub).T[::-1])); A = A if A[-1] > A[0] else A[::-1]; m = len(P); ang = A[0] + 2 * np.pi * (np.arange(n) + rnd.uniform(-.27, .27, n)) / n; cr2 = lambda a, b: a[0] * b[1] - a[1] * b[0]; ray = []
    for a in ang:
        d = np.array([np.cos(a), np.sin(a)]); best = None
        for i in range(m):
            p, q = P[i] - hub, P[(i + 1) % m] - P[i]; D = cr2(d, q)
            if abs(D) < 1e-9: continue
            t, u = cr2(p, q) / D, cr2(p, d) / D
            if t > 0 and -1e-6 <= u < 1 and (best is None or t > best[0]): best = (t, i + u)
        t, at = best; k = rnd.uniform(.34, .58); b = a + rnd.uniform(-.16, .16); ray.append((hub + d * min(.10, .1 * t), hub + np.array([np.cos(b), np.sin(b)]) * t * k, hub + d * t, at))
    out = None
    for i in range(n):
        (h0, k0, e0, a0), (h1, k1, e1, a1) = ray[i], ray[(i + 1) % n]; a1 = a1 + m if a1 <= a0 else a1; rim_ = [P[j % m] for j in range(int(np.floor(a0)) + 1, int(np.ceil(a1)))]; rim_ = [p for p in rim_ if min(np.linalg.norm(p - e0), np.linalg.norm(p - e1)) > .08]; cut = rnd.random() < .7
        for poly, inner in (([h0, k0, k1, h1], True), ([k0, e0, *rim_, e1, k1], False)) if cut else (([h0, k0, e0, *rim_, e1, k1, h1], False),):
            if inner and rnd.random() < lost: continue
            q = mesh._inset([tuple(p) for p in poly], gap / 2); area = sum(q[j - 1][0] * q[j][1] - q[j][0] * q[j - 1][1] for j in range(len(q))) / 2
            if area < .012: continue
            c = np.mean(q, 0); R = rot(rnd.uniform(-tilt, tilt), 0, rnd.uniform(-tilt, tilt)); out = mesh.plate([(x - c[0], z - c[1]) for x, z in q], thick).at((c[0], -thick / 2 + rnd.uniform(0, .35) * thick, c[1]), R) + out
    return out


class Pane:
    """What pane() gives back: the meshes glass, frame, back and light (None when left out), the outline pts, and two points that move along with it: mid, its middle, and spot, where the blow fell."""
    def __init__(self, **k): self.__dict__.update(k)

    def _all(self, f, g): return Pane(**{**self.__dict__, **{k: f(getattr(self, k)) if getattr(self, k) is not None else None for k in ("glass", "frame", "back", "light")}, "mid": g(self.mid), "spot": g(self.spot)})
    def at(self, c=(0, 0, 0), R=None, s=1.0): return self._all(lambda m: m.at(c, R, s), lambda q: (np.eye(3) if R is None else np.asarray(R, float)) @ (q * s) + np.asarray(c, float))
    def flip(self): return self._all(lambda m: m.flip(), lambda q: q * [-1, 1, 1])

    def put(self, cr, part, on=None, light=None, glass=None, frame="trim", back="wood", glow=None):
        """Adds the lot to a creature: glass, frame and board to `part`, and the light behind the cracks as the mesh `light`, such as "Glow_LeftDoor".  With * in the names it makes a pair.  glass, frame, back and glow are paints; left out, whole glass gets painted cracks from its blow, and the light runs inwards from its middle."""
        f = cr.pair if "*" in part else cr.add; kw = dict(on=on) if on else {}; w = float(np.ptp(self.pts, axis=0).min()); thin = dict(width=.055 * w) if w < 2.3 else {}      # finer cracks in a small mirror, or they fill it with a star
        f(part, self.glass, glass or ("plate", dict(broken=0, tilt=5.0, seed=self.seed) if self.split else dict(tilt=1.5, hits=[tuple(self.spot)], seed=self.seed, **thin)), **kw)
        if self.back is not None: f(part, self.back, back, **kw)
        if self.frame is not None: f(part, self.frame, frame, **kw)
        if self.light is not None and light: f(light, self.light, glow or ("glow", dict(at=tuple(self.mid))), on=on or part)
        return self


def pane(w=2.0, h=3.6, thick=.10, rim=.17, bend=0.0, curl=0.0, split=0, hit=None, gap=.09, tilt=6.0, lost=.25, broken=None, swell=.30, pts=None, m=28, seed=0, **edge):
    """A warped mirror: glass in a swelling gilt frame on a black board, upright, facing +Y, its middle at the origin.  Move it with .at(centre, rotation), add it with .put(cr, part).  About 20 * m triangles, 36 * m when bent or curled, plus about 30 for each crack.
    bend: studs by which it waves in and out from bottom to top; curl: studs by which both sides fall back, to wrap a chest; split: number of cracks, which break the glass into real splinters with light behind them; hit=(x, z): where; lost: share of the inner splinters that fell out.
    broken=(a, b): the part of the frame, 0 to 1 counted from the right-hand side upwards, that has snapped off; rim=0 leaves the frame out.  edge: settings of outline()."""
    pts = pts or outline(w, h, m=m, seed=seed, **edge); m = len(pts); lo, hi = np.min(pts, 0), np.max(pts, 0); W, Hh = (hi - lo) / 2; mid = (lo + hi) / 2; rings = 3 if bend or curl else 1; hit = hit or (.12 * w, .10 * h)

    def warped(M):
        if M is None or not (bend or curl): return M
        x, z = (M.V[:, 0] - mid[0]) / W, (M.V[:, 2] - mid[1]) / Hh; V = M.V.copy(); V[:, 1] += bend * np.sin(np.pi * 1.4 * z + seed) - curl * x * x; return mesh.Mesh(V, M.T, False)
    glass = _splinters(pts, hit, split, gap, thick, tilt, lost, seed) if split else _slab(pts, -thick, 0, rings); sag = .13 * (abs(curl) + abs(bend)) * bool(split); back = _slab([(mid[0] + (x - mid[0]) * .985, mid[1] + (z - mid[1]) * .985) for x, z in pts], -2.6 * thick - sag, (-1.75 if split else -.8) * thick - sag, rings); light = _slab([(mid[0] + (x - mid[0]) * .93, mid[1] + (z - mid[1]) * .95) for x, z in pts], -2.0 * thick - sag, -1.25 * thick - sag, rings) if split else None; frame = None
    if rim:
        t = np.arange(m) / m; r = rim * (1 + swell * np.sin(2 * np.pi * 3 * t + 1.3 + seed) + .5 * swell * np.sin(2 * np.pi * 5 * t + seed)); sec = [(-.95, -.85), (.45, -.85), (1.0, -.30), (.62, .35), (.10, .80), (-.95, .80)]; path = [(x, -.5 * thick, z) for x, z in pts]; keep = list(range(m))
        if broken: a, b = (int(round(q * m)) for q in broken); keep = [(b + i) % m for i in range(m - (b - a) + 1)]
        frame = mesh.sweep([path[i] for i in keep], [float(r[i]) for i in keep], closed=not broken, sec=sec, ref=(0, 1, 0))
    return Pane(glass=warped(glass), frame=warped(frame), back=warped(back), light=warped(light), pts=pts, split=split, seed=seed, mid=np.array([mid[0], 0, mid[1]]), spot=np.array([hit[0], float(bend * np.sin(np.pi * 1.4 * (hit[1] - mid[1]) / Hh + seed) - curl * ((hit[0] - mid[0]) / W) ** 2), hit[1]]))


def scroll(size=.6, turns=1.15, r=.10, n=5, m=12):
    """One gilt curl in the XZ plane: it starts thick at the origin, runs out to the right and rolls itself up, with a bead in its eye.  About 2 * n * m + 40 triangles."""
    t = np.linspace(0, 1, m); a = -np.pi / 2 + 2 * np.pi * turns * t; R = size * .5 * (1 - .74 * t ** .8); c = np.array([size * .62, 0, size * .5]); P = [c + R[i] * np.array([np.cos(a[i]), 0, np.sin(a[i])]) for i in range(m)]; P = [np.array([0, 0, -.02 * size])] + P; return mesh.sweep(P, [r * 1.15] + [r * (1.05 - .45 * q) for q in t], n, ref=(0, 1, 0)) + mesh.ball(P[-1], r * 1.15, 6, 4)


def crest(w=1.8, r=.12, lean=.25, shell=True):
    """Carved top for a frame, a crown or a collar, standing on the origin: two curls that roll away from each other, one bigger than the other by `lean`, and between them a shell of five fat round petals.  About 580 triangles, 340 without the shell; crease=60 in cr.add keeps the petals smooth."""
    s = w * .5; out = scroll(s * (1 + lean / 2), 1.15, r) + scroll(s * (1 - lean / 2), 1.0, r * .9).flip()
    if shell:
        foot = np.array([0, r * .2, s * .04])
        for a, q in ((-68, .27), (-35, .37), (0, .43), (35, .37), (68, .27)): u = np.array([np.sin(np.radians(a)), .06, np.cos(np.radians(a))]); out = out + mesh.lathe(foot, foot + u * s * q * 1.9, [(0, s * .06), (.72, s * .175), (.92, s * .135), (1, 0)], 7)
        out = out + mesh.ball(foot + [0, r * .7, s * .02], r * 1.3, 7, 4)
    return out


def bent(points, r=.14, pinch=.22, waves=2.0, n=7, per=4, knobs=True):
    """Chrome rail bent out of true: a smooth tube through the points that swells and pinches `waves` times on the way.  About 2 * n * per * (number of points - 1) triangles."""
    P = spline(points, per); t = np.linspace(0, 1, len(P)); q = r * (1 + pinch * np.sin(2 * np.pi * waves * t + .8)); out = mesh.sweep(P, [float(x) for x in q], n)
    return out + mesh.ball(P[0], r * 1.35, 8, 5) + mesh.ball(P[-1], r * 1.35, 8, 5) if knobs else out


def squeezed(rig, part, r0, r1, waves=1.5, amp=.30, sway=0.0, phase=0.0, end=None):
    """A limb as a bent mirror shows it: from the part's joint to the next one (or to `end`), swelling and pinching on the way.  r0, r1: thickness at the ends in studs; amp: how much; sway: studs by which it snakes forwards and back."""
    a = rig.at(rig.by_part[part]); ks = rig.kids(part); b = np.asarray(end, F) if end is not None else rig.at(ks[0]); m = max(int(np.ceil(waves * 4)), 3); t = np.linspace(0, 1, m + 1); f = np.sin(np.pi * t) ** .5; o = frame(b - a)[:, 1]; w = np.sin(2 * np.pi * waves * t + phase); pts = [a + (b - a) * F(q) + o * F(sway * u * g) for q, u, g in zip(t, w, f)]; rs = [float((r0 + (r1 - r0) * q) * (1 + amp * u * g)) for q, u, g in zip(t, w, f)]; return lambda P: curve(P, pts, rs)


def hinge(a, b, r=.11, knuckles=3, n=8):
    """Barrel hinge from a to b with round ends.  Put it on the joint of a door, a shutter or a panel, along the line it turns about."""
    k = 2 * knuckles - 1; L = float(np.linalg.norm(np.subtract(b, a))); e = min(r / L * .8, .12); p = [(0, 0), (e * .35, r * .55), (e, r * .80)]
    for i in range(k): q = r if i % 2 == 0 else r * .74; u = lambda x: e + (1 - 2 * e) * x; p += [(u((i + .04) / k), q), (u((i + .96) / k), q)]
    return mesh.lathe(a, b, p + [(1 - e, r * .80), (1 - e * .35, r * .55), (1, 0)], n)


def clasp(p, n, inward, size=.32):
    """Mirror clip: a rounded tongue that starts at p, lies along the surface with normal n and grips the glass in the direction `inward`, held by one round screw."""
    p, n, u = np.asarray(p, float), unit(np.asarray(n, float)), np.asarray(inward, float); M = frame(unit(u - n * (u @ n)), n); s = size; q = [(-.42, -.5), (.42, -.5), (.50, .15), (.34, .62), (0, .78), (-.34, .62), (-.50, .15)]; return mesh.plate([(x * s, z * s) for x, z in q], s * .30, ch=s * .07).at(p + n * s * .10, M) + mesh.lathe(p - M[:, 2] * s * .12 + n * s * .12, p - M[:, 2] * s * .12 + n * s * .40, [(0, .24 * s), (.6, .22 * s), (1, 0)], 7)


class warp:
    """A bent mirror for the whole creature.  Sculpt on the plain rig, then send joints and shapes through the same mirror, and everything still fits.
        plain = humanoid(12); W = warp(wide=[(0, 1.5), (5.8, .45), (11, 1.35)]); rig = W.rig(plain)
        cr.add("UpperTorso", W(shapes.torso(plain)), ...)                      # shapes sized from the plain rig
    wide, deep: how much x and y are stretched, one number or [(height, factor) ...]; deep follows wide, half as strongly, when left out.  tall: one number or [(height, new height) ...].
    pulse=(amount, length): slow swelling and pinching on top of it.  sway=(studs, length): snakes from side to side; the two sides then differ, so use add for each instead of pair.  W.paint(p) bends a paint in the same way."""
    def __init__(self, wide=1.0, deep=None, tall=1.0, pulse=(0, 3.0), sway=(0, 6.0), phase=0.0):
        q = lambda a: [(0, a), (1, a)] if np.isscalar(a) else sorted(a); self.w = q(wide); self.d = q(deep) if deep is not None else [(z, 1 + (k - 1) * .5) for z, k in self.w]; self.pulse, self.sway, self.f = pulse, sway, phase; z = np.linspace(-4, 60, 6401)
        if np.isscalar(tall): t = z * tall
        else: T = np.array(sorted(tall), float); t = smooth_interp(z.astype(F), T[:, 0], T[:, 1]).astype(float) + np.minimum(z - T[0, 0], 0) + np.maximum(z - T[-1, 0], 0)
        self.z, self.t = z, t; assert (np.diff(t) > 0).all(), "warp: tall must rise all the way up"

    def _k(self, z): z = np.asarray(z, F); g = 1 + self.pulse[0] * np.sin(2 * np.pi * z / self.pulse[1] + self.f); at = lambda q: smooth_interp(z, [a for a, _ in q], [b for _, b in q]); return at(self.w) * g, at(self.d) * (1 + (g - 1) * .6), self.sway[0] * np.sin(2 * np.pi * z / self.sway[1] + self.f)
    def fwd(self, P): P = np.asarray(P, F); x, y, s = self._k(P[:, 2]); return np.stack([P[:, 0] * x + s, P[:, 1] * y, np.interp(P[:, 2], self.z, self.t)], 1).astype(F)
    def back(self, P): z = np.interp(P[:, 2], self.t, self.z).astype(F); x, y, s = self._k(z); return np.stack([(P[:, 0] - s) / x, P[:, 1] / y, z], 1).astype(F), np.clip(np.sqrt(x * y), .3, 1.6).astype(F)

    def __call__(self, shape):
        if isinstance(shape, mesh.Mesh): return mesh.Mesh(self.fwd(shape.V), shape.T, False)
        if isinstance(shape, list): return [(self(f), p) for f, p in shape]

        def f(P): q, k = self.back(P); return shape(q) * k
        return f

    def rig(self, rig, side=0):
        """A copy of the rig with every joint seen in the mirror.  side=1 or -1 moves only the joints on the right or on the left."""
        import copy; g = copy.deepcopy(rig)
        for j in g.order:
            p = g.at(j)
            if side and p[0] * side <= .01: continue
            g.move(j, self.fwd(p[None])[0]); g.j[j]["r"] = float(g.j[j]["r"] * np.clip(self._k(np.array([p[2]]))[0][0], .45, 1.6))
        return g

    def paint(self, p): f = lambda P, N, c: p(self.back(P)[0], N, c); f.lit = getattr(p, "lit", 0); return f


def drawing(lines, eyes=(), at=(0, 0, 0), R=None, ink="#14161e", wash="#5b6473", edge="#ffffff", glow="#ff2fd0", bend=.07):
    """Something seen in a mirror, for mirror(pattern=drawing(...)): a dark, flat figure with a pale edge and a few waves of light in it, that snakes a little and jumps at the cracks.
    lines: [(points, radii) ...], thick strokes with points (x, z) in studs on the glass; eyes: [(x, z, radius) ...]; at, R: the middle of the glass and its rotation, the same as for pane().at()."""
    def pattern(P, N, col):
        q = local(P, at, R); x, z = q[:, 0] + bend * np.sin(3.1 * q[:, 2]), q[:, 2]; Q = np.stack([x, x * 0, z], 1); d = np.min([curve(Q, [(a, 0, b) for a, b in p], r, 3) for p, r in lines], 0); y = (z * 1.05 + .16 * np.sin(2.6 * x) + 8) % 1
        body = mix(fillcol(P, ink), H(wash), step(.10, .30, y) * step(.52, .44, y)); col = mix(col, H(edge), step(.10, .07, d) * .85); col = mix(col, body, step(.015, -.015, d))
        for a, b, r in eyes: e = np.hypot(x - a, z - b) - r; col = mix(mix(col, H("#08080c"), step(.06, .03, e)), H(glow), step(.015, -.015, e))
        return col
    return pattern
