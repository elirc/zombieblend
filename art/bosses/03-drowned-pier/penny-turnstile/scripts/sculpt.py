"""Penny Turnstile: the ticket woman who never left her gate.  Fifty years under the boardwalk have grown her into it: a crooked iron post for a body, five rows of drooping pipe for arms, a very small head on top
and two button boots underneath, so that she comes at you like the skeleton of a fish that has learned to walk."""
from kit import *
import mesh as M
from pipework import *
from rig import add_leg
from turns import make_clips

BRASS, IRON, ENAMEL, WINE, LACE, KELP = "#80612a", "#3a4644", "#ddd6bd", "#74222f", "#b9b093", "#3d4722"
HIP, KNEE, ANK = A(.56, -.02, 3.30), A(.74, .20, 1.98), A(.86, -.10, .72)
NECK = A(0, .36, 12.02); HO, HS, HR = A(0, .44, 12.02), .93, rot(-13, 0, 0)                 # head: origin, scale, tilt
BOX = A(0, -1.50, 4.04)                                                                     # middle of the coin box


def build_rig():
    r = Rig("biped", 13.5); r.size = dict(head=.95, H=13.5)
    r.add("Root", None, (0, 0, 3.75), "Hips", dict(x=(-110, 95), y=(-180, 180), z=(-60, 60)), r=.5)
    r.add("Waist", "Root", (0, 0, 4.72), "Post", dict(x=(-60, 45), y=(-60, 60), z=(-30, 30)), r=.4)
    r.add("Neck", "Waist", NECK, "Head", dict(x=(-60, 60), y=(-80, 80), z=(-45, 45)), r=.2); r.heads.append(dict(neck=None, head="Neck", jaw=None, lag=0.0, side=1))
    for i, (z, *_) in enumerate(ROWS): r.add("Row%d" % (i + 1), "Waist", (0, post_y(z), z), limits=dict(x=(-6, 6), y=(-1500, 1500), z=(-6, 6)), r=.35)
    for i in range(5):
        for s, n in ((1, "Right"), (-1, "Left")):
            r.add("%sArm%d" % (n, i + 1), "Row%d" % (i + 1), along(i, s, 0), limits=dict(x=(-25, 25), y=(-105, 105), z=(-65, 65)), r=.22)
            r.add("%sPipe%d" % (n, i + 1), "%sArm%d" % (n, i + 1), along(i, s, ELBOW), limits=dict(x=(-25, 25), y=(-80, 80), z=(-80, 80)), r=.2)
    for s, n in ((-1, "Left"), (1, "Right")):
        m = A(s, 1, 1); add_leg(r, n, "Root", HIP * m, KNEE * m, ANK * m, (.42, .36, .30), 1.55, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5, hinge=(1, 0, 0)); r.limit(n + "UpperLeg", x=(-70, 110)).limit(n + "LowerLeg", x=(-138, 24))
    r.add("CoinDoor", "Root", BOX + A(0, -.44, .59), limits=dict(x=(-20, 130), y=(-6, 6), z=(-6, 6)), r=.12)
    for i, p in enumerate(TICKETS[:-1]): r.add("Strip%d" % (i + 1), "Strip%d" % i if i else "Root", p, limits=dict(x=(-80, 80), y=(-30, 30), z=(-80, 80)), r=.1, open=i > 0, dangle=dict(stiff=1.1, damp=.9, hang=.85, max=32))
    return r


TICKETS = [A(-1.00, .62, 3.92), A(-1.46, .80, 3.12), A(-1.80, .86, 2.24), A(-1.98, .90, 1.34)]


# ---------------------------------------------------------------- paints
def paints():
    st = style("pier", k=2.1, look=Look(ao=.66, cav=.5, edge=.42, top=.16, cool=(.82, .97, 1.10), relief=.6))
    pipe = lambda seed: st("tin", seed, base=ENAMEL, metal="#6f6a5e", primer="#4a3022", rust="#86502b", chip=.30, fade=.1)
    iron = st("metal", 3, base=IRON, rust="#74452a", dark="#161c1c", shine="#a9b8ae", rusty=.55); sea = st("barnacle", 7, base="#3f4d49", amount=.62, k=1.25)
    p = dict(st=st, pipe=pipe, iron=iron, sea=sea, brass=st("verdigris", 5, base=BRASS, green="#4f8a76", amount=.42), post=blend(iron, sea, lambda P, N, c: step(7.6, 5.4, P[:, 2] + 2.2 * (noise(P, .9, 4) - .5))),
             wine=st("cloth", 9, base=WINE, stain="#2c1a22", dirt="#27261d", fade=.45), lace=st("cloth", 11, base=LACE, stain="#5d5a42", dirt="#33352a", fade=.1), hair=st("kelp", 13, base="#20261f", light="#4f5d45", dark="#0b0f0d", flow=(0, -.4, .9)), skin=st("skin", 15, base="#92a79d", dark="#4b615a", bruise="#5a5672", blotch="#bccab4", k=1.0),
             kelp=st("kelp", 17, base=KELP, light="#76823a", dark="#171c0d"), boot=st("leather", 19, base="#40302a", worn="#a08765"), glow=st("glow", 21), eye=st("eye", 22))
    p["wine"] = uniform(p); return p


def ticket(o, across, L, hw, first=0.0):
    """Old admission tickets, one after another down a strip: cream card, a red frame, a blue fish, and a dark perforated line where they tear.  o: a point on the middle of the strip's top edge, across: its width direction, L: length of one ticket, hw: half the width."""
    o, u = np.asarray(o, F), unit(np.asarray(across, F))

    def paint(P, N, c):
        t = (o[2] - P[:, 2]) / L + first; q = np.abs(t - np.floor(t) - .5) * 2; s = np.abs((P - o) @ u) / hw; col = fillcol(P, "#d9cba2") * (.82 + .32 * fbm(P, 2.0, 5, 3))[:, None]; e = np.maximum(q, s * .92)
        col = mix(col, H("#962d27"), step(.66, .70, e) * step(.80, .76, e) * .9); x, y = ((P - o) @ u) / hw, (t - np.floor(t) - .5) * L / hw; fish = np.maximum(.34 * (1 - ((x + .12) / .42) ** 2) - np.abs(y), np.minimum((x - .18) * 1.1 - np.abs(y), .52 - x)); col = mix(col, H("#2f4a5c"), step(-.03, .03, fish) * .92); col = mix(col, H("#2a2018"), step(.93, .965, q) * (np.sin(s * hw * 70) > -.35) * .9)
        return mix(mix(col, H("#5d6340"), step(.56, .72, fbm(P, 1.3, 8, 3)) * .55), H("#efe6c6"), .3 * c["edge"])
    return paint


def uniform(p):
    """Wine red cloth with a woven pinstripe that runs up and down, pale salt lines where the tide stood, and mildew below."""
    base = p["st"]("cloth", 9, base=WINE, stain="#3a1a26", dirt="#23221b", fade=.35)

    def paint(P, N, c):
        col = base(P, N, c); a = np.arctan2(P[:, 0], P[:, 1] + .1) / (2 * PI) * 34; col = mix(col, H("#a8604e"), step(.10, .04, np.abs(a - np.round(a))) * .55); w = P[:, 2] + .22 * noise(P, 1.1, 3) + .10 * noise(P, 3.0, 4)
        for z, k in ((10.62, .55), (3.25, .7)): col = mix(col, H("#c9b7a2"), step(.045, .0, np.abs(w - z)) * k); col = mix(col, H("#4a1c28"), step(.30, .02, z - w) * (w < z) * .35)
        return mix(col, H("#46503a"), step(.62, .78, fbm(P, 1.8, 21, 3)) * .6)
    return paint


# ---------------------------------------------------------------- pieces
def head(cr, p):
    L = lambda P: ((P - HO.astype(F)) @ HR.astype(F)) / F(HS); W = lambda *q: HO + HR @ (A(*q) * HS)

    def face(P):
        Q = L(P); q = np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1); d = ellipsoid(Q, v(0, .06, .74), v(.40, .46, .48)); d = smin(d, ellipsoid(Q, v(0, .26, .50), v(.30, .31, .40)), .10)
        d = smin(d, capsule(q, v(.25, .14, .40), v(.05, .44, .13), .085, .075), .07); d = smin(d, sphere(Q, v(0, .47, .12), .085), .06); d = smin(d, ellipsoid(q, v(.21, .44, .47), v(.10, .09, .07)), .06)       # long jaw, high cheekbones
        d = sub(d, ellipsoid(q, v(.155, .60, .64), v(.125, .13, .095)), .05); d = smin(d, capsule(q, v(.045, .565, .755), v(.27, .43, .80), .035, .028), .04)                                        # sunken eyes under thin, raised brows
        d = smin(d, capsule(Q, v(0, .52, .70), v(0, .575, .515), .028, .046), .035); d = smin(d, ellipsoid(Q, v(0, .575, .285), v(.115, .045, .062)), .03); d = sub(d, box(Q, v(0, .62, .285), v(.115, .13, .020), .008), .012)       # straight nose; the mouth is a slot
        d = smin(d, capsule(Q, v(0, -.04, .30), v(0, -.10, -.30), .165, .175), .08); return d * F(HS)

    def skin(P, N, c):
        col = p["skin"](P, N, c); Q = L(P); q = np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1); m = Q[:, 1] > .2
        col = mix(col, H("#241c34"), step(.19, .08, length((q - v(.155, .52, .63)) * v(1, .6, 1.15))) * .92 * m); col = mix(col, H("#8c4a58"), step(.12, .03, length((q - v(.23, .45, .45)) * v(1, .5, 1))) * .55 * m)
        col = mix(col, H("#4a1526"), step(.065, .045, length((Q - v(0, .60, .285)) * v(.50, .5, 1.05))) * .92 * m); return mix(col, H("#1d2018"), step(.032, .018, np.abs(q[:, 2] - (.785 + .06 * step(0, .25, q[:, 0])))) * step(.04, .07, q[:, 0]) * step(.31, .27, q[:, 0]) * m * .9)
    cr.add("Head", face, skin, detail=3.6)

    def hair(P):
        Q = L(P); q = np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1); d = ellipsoid(Q, v(0, -.05, .86), v(.50, .50, .42)); d = smin(d, ellipsoid(q, v(.40, .10, .66), v(.14, .24, .25)), .10); d = smin(d, ellipsoid(Q, v(0, .20, 1.12), v(.40, .30, .17)), .08)
        d = sub(d, ellipsoid(Q, v(0, .62, .52), v(.335, .48, .50)), .04); d = smin(d, ellipsoid(Q, v(0, -.16, 1.36), v(.25, .25, .20)), .05); a = np.arctan2(Q[:, 0], Q[:, 1] + .1); return (d + .014 * np.sin(a * 13 + Q[:, 2] * 7)) * F(HS)
    cr.add("Head", hair, p["hair"], detail=1.6)
    cr.add("Glow_Eyes", sum((M.ball(W(s * .155, .485, .635), A(.088, .06, .056) * HS, 7, 4, HR) for s in (1, -1)), None), p["eye"], on="Head")
    n = HR @ A(.42, .16, 1); n = n / np.linalg.norm(n); c = W(.22, .10, 1.24); cr.add("Head", M.lathe(c, c + n * .34, [(0, .31), (.30, .315), (.36, .335), (.86, .345), (1, .30)], 12), p["wine"]); cr.add("Head", band(c + n * .06, n, .345, .10, 12, .9), p["brass"])      # her clerk's cap, pinned over the right temple
    cr.add("Head", M.rivet(c + n * .20 + unit(A(.35, 1, -.1)) * .31, unit(A(.35, 1, -.1)), .10, 7), p["brass"]); cr.add("Head", shells([(c + n * .33 + A(.10, -.08, -.03), n, .12), (c + n * .33 + A(-.06, -.14, 0), n, .08)], 3), p["sea"])
    for s, x, y, z, l in ((1, .42, .22, .56, .55), (-1, .43, .20, .54, .98), (-1, .30, -.36, .50, .85), (1, .26, -.38, .46, .60)): cr.add("Head", frond(W(s * x, y, z), l, .10, (s * .06, -.05), int(l * 100), 4, 60 if y > 0 else 0), p["hair"])
    tongue = [[W(x, y, z) for x in (-.105, .105)] for y, z in ((.50, .285), (.66, .285), (.755, .22), (.78, .08), (.765, -.08), (.80, -.26))]; cr.add("Head", M.sheet(tongue, .035), ticket(W(0, .70, .285), HR @ A(1, 0, 0), .29 * HS, .105 * HS), shadow=False)      # it feeds tickets
    cr.touch("Head", "Row1"); cr.touch("Head", "Post")


def post(cr, p):
    z = np.array([4.35, 4.75, 5.15, 5.45, 5.80, 6.18, 6.42, 6.80, 7.20, 7.58, 7.80, 8.15, 8.55, 8.92, 9.18, 9.55, 10.0, 11.0, 12.0]); r = [.62, .54, .34, .45, .45, .32, .31, .43, .43, .31, .29, .41, .41, .29, .28, .39, .39, .34, .28]
    spine = [A(0, post_y(q), q) for q in z]; cr.add("Post", tube(spine, r, 9), p["post"])

    def bodice(P):
        q = P[:, 2]; y0 = smooth_interp(q, [9.0, 10.2, 11.0, 12.0], [post_y(9.0), post_y(10.2) + .02, post_y(11.0) + .05, post_y(12.0) - .02]); rx = smooth_interp(q, [9.85, 10.25, 10.8, 11.35, 11.8, 12.1], [.46, .44, .56, .60, .30, .24]); ry = smooth_interp(q, [9.85, 10.25, 10.8, 11.35, 11.8, 12.1], [.46, .44, .60, .52, .30, .24])
        k = np.hypot(P[:, 0] / rx, (P[:, 1] - y0) / ry); a = np.arctan2(P[:, 0], P[:, 1] - y0); d = (k - 1) * np.minimum(rx, ry) + .018 * np.cos(a * 8) * step(10.9, 10.2, q); return smax(d, np.maximum(9.92 + .10 * np.cos(a * 4) - q, q - 12.05), .04)
    cr.add("Post", bodice, p["wine"], detail=1.0); front = lambda q, o=0: snap(bodice, A(o, post_y(q) + .7, q))
    cr.add("Post", sum((M.rivet(front(q), (0, 1, .1), .085, 6) for q in (10.12, 10.36, 10.60)), None), p["brass"])
    ruff = [[A(r * math.cos(a), post_y(12.0) + r * math.sin(a), 11.92 + h + .07 * math.cos(6 * a) * (r > .3)) for a in np.linspace(0, 2 * PI, 25)[:-1]] for r, h in ((.22, -.12), (.46, .02), (.44, .12), (.20, .10))]; cr.add("Post", M.loft(ruff), p["lace"])
    for i, (zz, *_) in enumerate(ROWS[1:]): cr.add("Post", M.loft([[A(-.055, post_y(q) - w, q) for q, w in ((zz - .42, .30), (zz - .50, .92), (zz - .72, .98), (zz - .98, .30))], [A(.055, post_y(q) - w, q) for q, w in ((zz - .42, .30), (zz - .50, .92), (zz - .72, .98), (zz - .98, .30))]]), p["iron"])      # a pawl behind every ratchet, like the thorns of a backbone
    lit = [A(0, post_y(q) + w, q) for q, w in ((9.05, .265), (7.70, .275), (6.33, .295))]; cr.add("Glow_Slots", sum((M.box(q, (.15, .16, .52)) for q in lit), None), p["glow"], on="Post")
    for q in lit: cr.add("Post", sum((M.box(q + A(s * .125, -.01, 0), (.09, .20, .68)) for s in (1, -1)), None) + sum((M.box(q + A(0, -.01, s * .315), (.32, .20, .09)) for s in (1, -1)), None), p["brass"])
    body = lambda P: np.hypot(P[:, 0], P[:, 1] - smooth_interp(P[:, 2], [4.0, 5.6, 7.4, 9.2], [0, -.14, -.34, -.30])) - smooth_interp(P[:, 2], z.tolist(), r)
    cr.add("Post", crust(body, (-.9, -.9, 4.9), (.9, .5, 9.4), 11, 3, (.09, .17), lambda P, N: np.min([np.abs(P[:, 2] - q[0]) for q in ROWS], 0) > .40, .3), p["sea"])


def rows(cr, p):
    for i, (z, *_) in enumerate(ROWS):
        c = A(0, post_y(z), z); n = "Row%d" % (i + 1)
        if i: cr.add(n, gearplate(c - A(0, 0, .12), 9, .69, .55, .14), p["brass"]); cr.add(n, M.lathe(c - A(0, 0, .33), c + A(0, 0, .33), [(0, .42), (.12, .50), (.88, .50), (1, .42)], 12), p["iron"])
        else:
            def cape(P, c=c):
                Q = P - c.astype(F); a = np.arctan2(Q[:, 0], Q[:, 1]); q = Q[:, 2]; fold = np.cos(a * 9 + .8 * np.sin(a * 2)); R = smooth_interp(q, [-.62, -.30, .10, .45, .72], [1.00, .95, .82, .58, .34]) * (1 + .055 * fold * step(.4, -.5, q)); h = np.hypot(Q[:, 0], Q[:, 1]); d = (h - R) * .85; return smax(smax(d, np.maximum(-.62 - .07 * fold - q, q - .74), .05), -((h - R + .16) * .85 + 9 * step(-.25, -.05, q)), .03)
            cr.add(n, cape, p["wine"], detail=1.2); cr.add(n, lambda P, c=c, cape=cape: smax(cape(P) - .055, np.abs(P[:, 2] - (c[2] - .55) - .07 * np.cos(np.arctan2(P[:, 0], P[:, 1] - c[1]) * 9 + .8 * np.sin(np.arctan2(P[:, 0], P[:, 1] - c[1]) * 2))) - .085, .02), p["lace"], detail=1.0)
            cr.add(n, M.lathe(c - A(0, 0, .30), c + A(0, 0, .25), [(0, .62), (1, .62)], 10), p["iron"])
        for s, sd in ((1, "Right"), (-1, "Left")):
            d = way(i, s); a = along(i, s, 0); cr.add(n, tube([c + d * .25, a + d * .02], .20 if i else .27, 8), p["iron"]); limb(cr, p, i, s, sd)


def limb(cr, p, i, s, sd):
    up, lo = "%sArm%d" % (sd, i + 1), "%sPipe%d" % (sd, i + 1); at = lambda u: along(i, s, u); d = lambda u: unit(at(min(u + .03, 1.03)) - at(u - .03)); k = 1.0 - .07 * abs(i - 1.5); r = .165 * k; seed = 20 * i + (7 if s > 0 else 0); paint = p["pipe"](seed + 2); q = np.random.default_rng(seed)
    us = np.linspace(0, ELBOW, 4); cr.add(up, tube([at(u) for u in us], [r * 1.02] * 3 + [r * .98], 6), paint); cr.add(up, M.ball(at(0), .235 * k, 7, 4), p["brass"]); cr.add(up, band(at(.12), d(.12), r * 1.5, .18, 7), p["brass"])
    vs = np.linspace(ELBOW, 1, 5); rs = np.linspace(r * .98, r * .72, 5); hand = i == 0
    cr.add(lo, tube([at(u) for u in vs], rs, 6), paint); cr.add(lo, M.ball(at(ELBOW), r * 1.55, 7, 4), p["brass"]); cr.add(lo, band(at(ELBOW + .08), d(ELBOW + .08), r * 1.38, .17, 7), p["brass"])
    if not hand:                                                                            # the cold lamps of deep-sea fish, one at the end of every pipe
        t = d(1.0); e = at(1.0); cr.add(lo, M.lathe(e - t * .10, e + t * .16, [(0, r * .85), (.55, r * 1.45), (1, r * 1.30)], 7), p["brass"]); cr.add("Glow_%s%d" % (sd, i + 1), M.ball(e + t * .23, (r * 1.15, r * 1.15, r * 1.45), 7, 4, frame(t)), p["glow"], on=lo)
    on = [(up, u) for u in q.uniform(.18, ELBOW - .06, 1)] + [(lo, u) for u in q.uniform(ELBOW + .16, .92, 1)]
    for n, u in on:
        if hand and n == up: continue
        t = d(u); side = unit(np.cross(t, A(0, 0, 1))); m = unit(np.cross(side, t) + side * q.uniform(-.8, .8)); cr.add(n, shells([(at(u) + m * r * .72 + t * o, m, w) for o, w in ((0, q.uniform(.13, .19)), (.20, q.uniform(.08, .12)))], seed), p["sea"])
    weed = {(1, -1): (.74, .95), (2, 1): (.66, 1.25), (3, -1): (.86, .8), (4, 1): (.80, .75), (1, 1): (.93, .7)}.get((i, s))
    if weed: u, L = weed; cr.add(lo, frond(at(u) + A(0, 0, r * .4), L, .26, (.05, 0), seed, 3, 30 * s) + frond(at(u + .05) + A(0, 0, r * .3), L * .62, .20, (-.06, .05), seed + 1, 2, 75 * s), p["kelp"]); cr.add(lo, band(at(u + .02), d(u), r * 1.18, .24, 7), p["kelp"])
    if hand:
        puff = lambda P: (lambda Q, a: ellipsoid(Q, v(0, 0, .42), v(.44, .44, .52)) + .035 * np.cos(9 * a) * step(1.0, .5, Q[:, 2]))(*(lambda Q: (Q, np.arctan2(Q[:, 1], Q[:, 0])))((P - at(.02).astype(F)) @ frame(d(.14)))); cr.add(up, puff, p["wine"], detail=.9); cr.add(up, band(at(.40), d(.40), .27, .20, 9), p["lace"])
        e, t = at(1.0), d(1.0); X = frame(t, way(i, s)); X = np.stack([X[:, 0] * s, X[:, 1], X[:, 2]], 1); w = lambda x, y, z: (e + X @ (A(x, y, z) * 1.12)).astype(F)

        def palm(P):
            f = ellipsoid(P, w(0, .02, .20), v(.17, .11, .23), X.astype(F)); f = smin(f, capsule(P, w(0, 0, -.05), w(0, 0, .12), .10, .12), .05); f = smin(f, chain(P, [w(-.13, .04, .16), w(-.22, .10, .33), w(-.21, .12, .47)], [.055, .045, .032], .02), .03)
            for j, x in enumerate((-.115, -.04, .035, .11)): l = (.30, .36, .34, .27)[j]; f = smin(f, chain(P, [w(x, .03, .36), w(x * 1.25, .10, .36 + l * .55), w(x * 1.3, .05, .36 + l * 1.15)], [.050, .042, .026], .015), .022)
            return f
        cr.add(lo, palm, p["skin"], detail=1.8); cr.add(lo, band(e - t * .10, t, .22, .20, 9), p["lace"])


def hips(cr, p):
    cr.add("Hips", M.lathe((0, 0, 3.05), (0, 0, 4.86), [(0, .80), (.45, 1.00), (.66, .96), (.74, 1.10), (.84, 1.10), (.88, .82), (.97, .74), (1, .60)], 14), p["iron"]); cr.add("Hips", sum((M.rivet((1.06 * math.cos(a), 1.06 * math.sin(a), 4.48), (math.cos(a), math.sin(a), 0), .075) for a in np.linspace(0, 2 * PI, 13)[:-1] if not 3.9 < a < 5.5), None), p["brass"])

    def skirt(P, off=0.0):
        a = np.arctan2(P[:, 0], P[:, 1]); q = P[:, 2]; fold = np.cos(a * 8 + 1.1 * np.sin(a * 3)); hem = 2.28 + .12 * np.cos(a * 5 + 1) + .08 * np.cos(a * 11); R = smooth_interp(q, [2.1, 2.7, 3.4, 3.95, 4.25], [1.40, 1.32, 1.20, 1.12, 1.00]) * (1 + .06 * fold * step(4.1, 2.6, q)); h = np.hypot(P[:, 0], P[:, 1] * 1.04); d = (h - R) * .85 - off
        return smax(smax(d, np.maximum(hem - q, q - 4.22), .05), -((h - R + .17) * .85 + 9 * step(3.15, 3.4, q)), .04)
    cr.add("Hips", skirt, st_mix(p["wine"], p["sea"], 2.95), detail=1.6)

    def swag(P):                                                                            # kelp gathered up at both sides and carried round to the box, like an old bustle
        q = sym(P); return chain(q, spline([v(0, 1.32, 3.35), v(.72, 1.18, 3.42), v(1.16, .55, 3.78), v(1.22, -.28, 3.98), v(.95, -1.05, 4.05)], 4), .17, .05) + .03 * np.sin(P[:, 0] * 9 + P[:, 2] * 11 + P[:, 1] * 7)
    cr.add("Hips", swag, p["kelp"], detail=.8); cr.add("Hips", frond((1.30, .40, 3.72), 1.35, .42, (.20, .06), 3, 4, 70) + frond((-1.30, -.10, 3.80), 1.5, .46, (-.22, -.06), 4, 4, 100) + frond((1.16, -.75, 3.95), 1.7, .42, (.24, -.16), 6, 4, 140), p["kelp"])
    cr.add("Hips", M.box((0, 1.10, 4.02), (.66, .24, .60), .05), p["brass"]); cr.add("Glow_Fare", M.box((0, 1.20, 4.04), (.11, .13, .36), .02), p["glow"], on="Hips"); cr.add("Hips", M.box(TICKETS[0] + A(.10, -.06, .02), (.26, .42, .22), .04, rot(0, 0, 30)), p["brass"])
    f = lambda P: skirt(P); cr.add("Hips", crust(f, (-1.8, -1.8, 2.3), (1.8, 1.8, 3.2), 14, 6, (.10, .19), lambda P, N: (np.hypot(P[:, 0], P[:, 1]) > 1.18), .34), p["sea"])
    # the coin box: an iron till with a barred back window, bolted on where a bustle would be
    b = BOX; w, dp, h = 1.62, 1.06, 1.36; T = .16; wall = M.box(b + A(0, .5 * dp - .12, 0), (w, .34, h), .05) + M.box(b + A(0, 0, h / 2 - .08), (w, dp, .18), .04) + M.box(b + A(0, 0, -h / 2 + .08), (w, dp, .18), .04) + sum((M.box(b + A(s * (w / 2 - .09), 0, 0), (.18, dp, h), .04) for s in (1, -1)), None)
    cr.add("Weak_CoinBox", wall, p["brass"], on="Hips", note="the coin box low in her back; its door falls open when she staggers"); cr.add("Weak_CoinBox", sum((M.rivet(b + A(s * (w / 2 - .02), y, z), (s, 0, 0), .07) for s in (1, -1) for y in (-.32, .30) for z in (-.48, .48)), None), p["iron"])
    cr.add("Glow_Coins", M.box(b + A(0, -.06, -.02), (w - .30, dp - .34, h - .30), .06) + sum((M.rod(b + A(x, -.42, z), b + A(x + .02, -.52, z + .03), .20, n=8) for x, z in ((-.38, -.30), (.02, -.36), (.40, -.28), (-.20, .02), (.24, .04))), None), p["glow"], on="Hips")
    j = cr.rig.at("CoinDoor"); dz = 1.16; cr.add("CoinDoor", M.rod(j + A(-.68, -.02, 0), j + A(.68, -.02, 0), .15, n=7), p["iron"]); fr = lambda x, z, sx, sz: M.box(j + A(x, -.13, z), (sx, .12, sz), .025)
    cr.add("CoinDoor", fr(0, -.13, 1.36, .22) + fr(0, -dz, 1.36, .22) + fr(-.59, -dz / 2 - .05, .20, dz) + fr(.59, -dz / 2 - .05, .20, dz), p["iron"]); cr.add("CoinDoor", sum((M.rod(j + A(x, -.13, -.16), j + A(x, -.13, -dz + .02), .055, n=5) for x in (-.30, 0, .30)), None), p["iron"]); cr.add("CoinDoor", M.box(j + A(.10, -.24, -dz + .04), (.34, .16, .34), .04), p["brass"])
    for i, (a, e) in enumerate(zip(TICKETS, TICKETS[1:])):
        d = unit(e - a); sx = unit(np.cross(d, A(-1, .5, 0))) * .23; tk = ticket(TICKETS[0], sx, .90, .23); m = (a + e) / 2 + A(-.05, .03, 0) * (1 if i % 2 else -1); cr.add("Strip%d" % (i + 1), M.sheet([[q - sx, q + sx] for q in (a - d * .07, m, e + d * .07)], .06), tk, ball=False); cr.add("Strip%d" % (i + 1), sum((M.rod(q - sx * 1.12, q + sx * 1.12, .062 + .004 * i, n=5) for q in ((a, e) if i < 2 else (a,))), None), p["iron"])


def st_mix(a, b, z): return blend(a, b, lambda P, N, c: step(.55, .75, .5 * step(z + .35, z - .5, P[:, 2]) + .7 * noise(P, 1.3, 5)))


def legs(cr, p):
    k, a = KNEE, ANK
    cr.pair("*UpperLeg", lambda P: smin(capsule(P, HIP, k + v(0, 0, .16), .46, .40), torus(P, k + v(0, 0, .14), .32, .10), .06) + .02 * np.cos(9 * np.arctan2(P[:, 0] - .68, P[:, 1] - .1)), p["lace"], detail=.7)
    y = lambda P: P - a.astype(F)

    def shaft(P):
        q = np.clip((P[:, 2] - a[2]) / (k[2] - a[2]), -.2, 1.2)[:, None]; c = a + (k - a) * q; d = np.hypot(P[:, 0] - c[:, 0], (P[:, 1] - c[:, 1]) * .92) - smooth_interp(q[:, 0], [-.1, .15, .6, 1.0, 1.15], [.27, .285, .385, .40, .44]); an = np.arctan2(P[:, 0] - c[:, 0], P[:, 1] - c[:, 1]); return smax(d, np.maximum(P[:, 2] - (k[2] + .10 + .06 * np.cos(an * 7)), a[2] - .22 - P[:, 2]), .04)
    cr.pair("*LowerLeg", shaft, p["boot"], detail=.9)
    toe = rot(0, 0, -21).astype(F)                                                          # x to the right: toes point outwards, like the lobes of a tail fin

    def shoe(P):
        Q = y(P) @ toe; d = ellipsoid(Q, v(0, .02, -.10), v(.32, .42, .34)); d = smin(d, chain(Q, [v(0, .15, -.22), v(0, .75, -.36), v(0, 1.32, -.38), v(.0, 1.66, -.28)], [.31, .30, .22, .085], .03), .10); d = smin(d, capsule(Q, v(0, -.22, -.24), v(0, .10, -.28), .27, .26), .08)
        s = np.maximum(np.maximum(-Q[:, 2] - .64, Q[:, 2] + .56), 0); return smax(d, -(Q[:, 2] + .66 + .10 * step(.9, 1.6, Q[:, 1])), .03)
    cr.pair("*Foot", shoe, p["boot"], detail=1.0)
    at = lambda *q: a + toe @ A(*q)
    cr.pair("*Foot", M.loft([[at(x * w, yy, z) for yy, w, z in ((-.46, .6, -.30), (-.30, .95, -.26), (.08, 1.0, -.40), (-.04, .82, -.72), (-.34, .78, -.72), (-.42, .42, -.72))] for x in (-.26, .26)]), p["st"]("bone", 40, base="#6b5a45"))      # heel
    sole = [(-.27, .30), (-.33, .75), (-.25, 1.22), (0, 1.62), (.25, 1.22), (.33, .75), (.27, .30)]; cr.pair("*Foot", M.plate([(x, yy) for x, yy in sole], .13).at(at(0, 0, -.655), toe @ rot(-90, 0, 0)), p["st"]("bone", 41, base="#6b5a45"))
    cr.pair("*LowerLeg", sum((M.rivet(snap(shaft, k + (a - k) * u + A(.6, .10, 0)), (1, .15, 0), .075, 6) for u in (.12, .36, .60, .84)), None), p["brass"])
    cr.pair("*Foot", M.rivet(snap(shoe, at(.5, .22, -.10)), (1, .1, .3), .075, 6) + M.rivet(snap(shoe, at(.5, .48, -.22)), (1, .1, .5), .07, 6), p["brass"])
    cr.add("RightFoot", shells([(snap(shoe, at(.16, 1.0, .2)), unit(A(.3, .2, 1)), .15), (snap(shoe, at(-.05, 1.22, .2)), unit(A(0, .3, 1)), .11)], 4), p["sea"]); g = lambda P: shoe(P * v(-1, 1, 1)); cr.add("LeftFoot", shells([(snap(g, (at(-.2, .75, .3)) * A(-1, 1, 1)), unit(A(.2, .1, 1)), .16)], 9), p["sea"])


def make():
    r = build_rig(); p = paints()
    cr = Creature("Penny Turnstile", r, p["st"], asym="the clerk's cap is pinned over her RIGHT temple, and the strip of tickets hangs from her LEFT hip", clips=make_clips(), hero=dict(clip="gate", t=.95, yaw=-26, pitch=2, attack="gate"), seed=2)
    head(cr, p); post(cr, p); rows(cr, p); hips(cr, p); legs(cr, p)
    cr.touch("Hips", "LeftUpperLeg"); cr.touch("Hips", "RightUpperLeg"); cr.touch("Hips", "LeftLowerLeg"); cr.touch("Hips", "RightLowerLeg")
    return cr
