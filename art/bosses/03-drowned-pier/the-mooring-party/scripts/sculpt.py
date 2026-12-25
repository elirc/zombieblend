"""The Mooring Party: three dockhands who drowned together.  Somebody lashed them back to back with one long rope so the tide would not part them, and it never has.
The front man has swollen in the shoulders, the second in the belly, the third in the head, and they walk on six legs, leaning apart like a sheaf of wheat."""
from kit import *
import mesh as M
from wreckage import *
from gang import *
from acts import make_clips

RUST, OCHRE, SHIRT, VEST, SLATE = "#83382a", "#a8792c", "#a9a58c", "#4a3344", "#2b333c"
SPOT = dict(Post=1, Ring=2, Hook=3)


# ---------------------------------------------------------------- paints
def paints():
    st = style("pier", k=1.9, look=Look(ao=.68, cav=.5, edge=.34, top=.18, cool=(.84, .96, 1.10), relief=.6)); p = dict(st=st)
    p["sea"] = st("barnacle", 7, base="#434c49", amount=.62, k=1.2); p["iron"] = st("metal", 3, base="#3b403f", rust="#7a4427", dark="#15191a", shine="#a4b0aa", rusty=.65); p["brass"] = st("verdigris", 5, base="#8a6a2f", green="#4f8a76", amount=.4)
    p["wood"] = lambda ax, seed=0: st("wetwood", seed, base="#6a5440", dark="#1f1711", slime="#46522c", axis=ax, wet=.55)
    p["skinPost"] = st("skin", 21, base="#8b93a0", dark="#4a5160", bruise="#5b4d66", blotch="#b3b9ba", k=.9); p["skinRing"] = st("skin", 22, base="#a39c82", dark="#5c5a4c", bruise="#5f5468", blotch="#cbc3a4", k=.9); p["skinHook"] = st("skin", 23, base="#84a0a8", dark="#435a63", bruise="#4e4a70", blotch="#b9cbc8", k=.8)
    cl = lambda seed, base, dirt="#24231d", fade=.3: st("cloth", seed, base=base, stain="#2a211d", dirt=dirt, fade=fade)
    p["rust"], p["ochre"], p["shirt"], p["vest"], p["knit"] = cl(9, RUST), oil(cl(11, OCHRE, fade=.1)), cl(12, SHIRT), cl(13, VEST), cl(14, SLATE, fade=.15); p["trPost"], p["trHook"] = cl(15, "#4a453c"), cl(16, "#39414b"); p["kelp"] = st("kelp", 17, base="#434c22", light="#7d8538", dark="#171c0d")
    p["hair"] = st("kelp", 13, base="#22241c", light="#565a3f", dark="#0b0d0b", flow=(0, -.4, .9)); p["leather"] = st("leather", 19, base="#3b2b22", worn="#9a7d58"); p["rubber"] = st("leather", 20, base="#23272a", worn="#7d8a8c"); p["glow"] = st("glow", 31, hot="#8cc6ff", mid="#3f9bff", cool="#1f5fd0"); p["eye"] = st("eye", 32); p["jersey"] = jersey(cl(18, "#b8b199")); return p


def oil(base):
    """Oilskin: waxed cloth that has gone dark in the folds and cracked."""
    return lambda P, N, c: mix(mix(base(P, N, c), H("#4c3413"), step(.88, .98, ridge(P, 1.6, 41, 2)) * .6), H("#e3bd6a"), .35 * c["edge"])


def jersey(base):
    """A striped fisherman's jersey; the stripes run round the man, whichever way he leans."""
    def paint(P, N, c):
        z = lb("Ring", P)[:, 2] + .05 * noise(P, 2.0, 3); f = np.abs(z / .46 - np.floor(z / .46) - .5) * 2; return mix(base(P, N, c), H("#33455a") * (.75 + .5 * fbm(P, 3, 6, 2))[:, None], step(.46, .56, f) * .92)
    return paint


def damp(paint, z=6.4, w=.9):
    """Cloth that is dark and wet near the rope, with a pale line of salt where it stops."""
    def f(P, N, c):
        col = paint(P, N, c); h = P[:, 2] + .5 * (fbm(P, 1.2, 77, 2) - .5); col = mix(col, col * .42, step(z + .15, z - w, h)); return mix(col, H("#c8c2ac"), step(.07, .0, np.abs(h - z - .10)) * .35)
    return f


def grown(paint, sea, where, seed=0, k=.5):
    """The sea's own crust over a material: where(P) is about 1 in the thick of it and falls to 0; the edge is ragged."""
    return blend(paint, sea, lambda P, N, c: step(.47, .60, where(P) + k * (fbm(P, 1.5, seed + 90, 3) - .5) * 2))


def near(k, c, r): return lambda P: 1.25 - length(lb(k, P) - v(*c)) / r


def split(a, b, f): return lambda P, N, c: blend(a, b, lambda Q, n, e: step(-.012, .012, f(Q)))(P, N, c)


# ---------------------------------------------------------------- the lashing
def waist(P):
    """The three waists grown together."""
    d = None
    for k in MEN:
        Q = lg(k, P); y = {"Post": .66, "Ring": .72, "Hook": .52}[k]; w = {"Post": .92, "Ring": 1.08, "Hook": .74}[k]; q = np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1); e = ellipsoid(Q, v(0, y, 5.30), v(w, .72, .95)); e = smin(e, ellipsoid(q, HIP[k] + A(-.05, -.10, .04), v(.56, .60, .62)), .18); d = e if d is None else smin(d, e, .22)
    return smin(d, ellipsoid(P, v(0, 0, 5.2), v(1.15, 1.15, .8)), .2)


def coil(z, r0, tilt=0.0, turn=0.0, n=20, seed=0):
    """One turn of the rope round all three waists."""
    q = np.random.default_rng(seed); o = []
    for a in np.linspace(0, 2 * PI, n + 1)[:-1]:
        zz = z + tilt * math.cos(a - turn) + q.uniform(-.025, .025); d = A(math.sin(a), math.cos(a), 0); lo, hi = .4, 3.0
        for _ in range(18): m = (lo + hi) / 2; ins = waist((d * m + A(0, 0, zz))[None].astype(F))[0] < 0; lo, hi = (m, hi) if ins else (lo, m)
        o.append(d * lo + A(0, 0, zz))
    R = np.array([np.linalg.norm(p[:2]) for p in o]); R = np.max([np.roll(R, i) * w for i, w in ((-2, .97), (-1, .985), (0, 1), (1, .985), (2, .97))], 0); return [A(*(p[:2] / np.linalg.norm(p[:2]) * (r + r0)), p[2]) for p, r in zip(o, R)]


def lashing(cr, p):
    tr = {"Post": p["trPost"], "Ring": p["ochre"], "Hook": p["trHook"]}

    def trousers(P, N, c):
        s = np.stack([lg(k, P)[:, 1] for k in MEN], 1); w = s.argmax(1); cols = [tr[k](P, N, c) for k in MEN]; return np.where((w == 0)[:, None], cols[0], np.where((w == 1)[:, None], cols[1], cols[2]))
    cr.add("Bundle", waist, damp(trousers, 5.2, .8), detail=.55)
    for i, (z, t, a) in enumerate(((4.86, .05, .4), (5.27, .06, 2.0), (5.66, .05, 4.0), (5.32, .36, 5.4))):
        c = coil(z, .19 + (.27 if i == 3 else 0), t, a, seed=i); cr.add("Bundle", M.sweep(c, .235, 6, True, ref=(0, 0, 1)), strands(c, .235, seed=i, closed=True), shadow=True)
    # hems: every man keeps his own clothes below the rope, and they cover the tops of his legs
    def hem(k, drop, flare, wide, folds, back=-.25):
        def f(P):
            Q = lg(k, P); a = np.arctan2(Q[:, 0], Q[:, 1] - .1); z = Q[:, 2]; R = 1.34 + flare * step(5.0, 3.7, z) + .05 * np.cos(a * folds + 1) * step(4.8, 4.0, z); h = np.hypot(Q[:, 0] / wide, Q[:, 1] - .1); d = (h - R) * .8; lo = drop + .10 * np.cos(a * folds * .5 + 2) + .05 * np.cos(a * folds * 1.7); return smax(smax(smax(d, np.maximum(lo - z, z - 4.95), .05), back - Q[:, 1], .05), -((h - R + .15) * .8 + 9 * step(4.55, 4.75, z)), .03)
        return f
    cr.add("Bundle", hem("Post", 3.62, .72, .98, 7), damp(p["rust"], 4.3, .5), detail=.75); cr.add("Bundle", hem("Hook", 3.85, .60, .84, 5), damp(p["shirt"], 4.3, .5), detail=.6); cr.add("Bundle", hem("Ring", 4.05, .45, 1.02, 4), damp(p["ochre"], 4.4, .5), detail=.6)
    cr.add("Bundle", weed(wg("Ring", -1.25, .95, 5.0), 1.7, .42, wg("Ring", -.2, .15, 0), 3, 3, 60) + weed(wg("Post", -1.05, 1.15, 5.1), 1.5, .40, (-.2, .1, 0), 4, 3, 20) + weed(wg("Hook", .85, 1.05, 4.95), 1.9, .40, wg("Hook", .1, .2, 0), 5, 3, 200), p["kelp"])
    f = lambda P: waist(P) - .24; cr.add("Bundle", crust(f, (-2.6, -2.6, 4.7), (2.6, 2.6, 5.9), 9, 5, (.12, .20), lambda P, N: P[:, 1] > -.6, .5), p["sea"])
    # the knot: a monkey's fist as big as a man's chest, blue light in every slit.  Its two halves open like shutters when the bundle staggers
    K = KNOT; cr.add("Glow_Knot", lambda P: sphere(P, K, .68), p["glow"], on="Bundle", tris=170); ball_ = lambda R, lon, lat: K + A(R * math.sin(lon) * math.cos(lat), -R * math.cos(lon) * math.cos(lat), R * math.sin(lat)); D = math.radians
    for i, z in enumerate((-.36, .36)): c = [K + A(.83 * math.sin(q), -.80 * math.cos(q), z + .10 * math.sin(q)) for q in np.linspace(D(-128), D(128), 11)]; cr.add("Weak_Knot", pipe(c, .15, 5), strands(c, .15, seed=20 + i, pitch=.7), on="Bundle", note="the blue-lit knot at the back; its two halves fall open when the bundle staggers")
    for s in (1, -1): c = [K + A(s * 1.30, .74, .16 * s), K + A(s * .95, .46, .10 * s), K + A(s * .62, .30, -.05 * s), K + A(s * .30, .35, -.12)]; cr.add("Weak_Knot", pipe(c, .23, 6), strands(c, .23, seed=24 + s))
    for s, n in ((1, "BightR"), (-1, "BightL")):
        for i, x in enumerate((13.5, 41, 69)):
            x0 = 1.10 * math.sin(D(x)); rho = 1.10 * math.cos(D(x)); c = [K + A(s * x0 + .03 * math.sin(q * 2 + i), -rho * math.cos(q) - (.03 if i == 1 else 0), rho * math.sin(q)) for q in np.linspace(D(-104), D(104), (10, 8, 5)[i])]; cr.add(n, pipe(c, .205, 6), strands(c, .205, seed=30 + s + 4 * i))
        for z in (1, -1): c = [K + A(s * x, -.16 - .10 * z * s, z * math.sqrt(1.02 - min(x * x, .99))) for x in (.16, .45, .75, .97)]; cr.add(n, pipe(c, .19, 6), strands(c, .19, seed=37 + s * z))
    for n, pts in TAILS.items():
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            last = i == len(pts) - 2; c = [a, (a + b) / 2 + A(.05, 0, 0), b]; cr.add("%s%d" % (n, i + 1), pipe(c, .215, 6), strands(c, .215, seed=40 + i))
            if last: cr.add("%s%d" % (n, i + 1), collar(b - unit(b - a) * .22, b - a, .27, .22, 7), p["iron"]); cr.add("%s%d" % (n, i + 1), sum((M.spike(b, b + unit(b - a) * .55 + A(.22 * math.cos(q), .22 * math.sin(q), 0), .10, 4) for q in (.3, 1.9, 3.4, 5.0)), None), strands(c, .2, seed=50))


# ---------------------------------------------------------------- the men
def arms(cr, p):
    for k in MEN:
        for s in (1, -1):
            q = side(s); a, b, w = SH[k] * A(s, 1, 1), EL[(k, s)], wrist(k, s); r = dict(Post=(.60, .46, .56, .36), Ring=(.44, .37, .35, .27), Hook=(.31, .25, .29, .22))[k]; m = b + (w - b) * .38
            def up(P, k=k, a=a, b=b, r=r, s=s):
                Q = lb(k, P); d = capsule(Q, a, b, r[0], r[1])
                if k == "Post": d = smin(d, ellipsoid(Q, a + A(s * .10, .02, -.12), v(.66, .66, .70)), .12)
                if k != "Post": u = unit(b - a); t = (Q - a.astype(F)) @ u.astype(F); d = d + .022 * np.sin(t * 13 + Q[:, 0] * 3) * step(.2, .5, t)
                return d
            def lo(P, k=k, b=b, w=w, m=m, r=r):
                Q = lb(k, P); d = capsule(Q, b, w, r[1] * .98, r[3]); return smin(d, ellipsoid(Q, m, v(r[2], r[2], r[2] * 1.55), frame(w - b)), .12)
            skin = p["skin" + k]; cr.add(k + "UpperArm" + q, up, (tattoo(skin) if s < 0 else skin) if k == "Post" else p["jersey"] if k == "Ring" else p["shirt"], detail=.8); cr.add(k + "LowerArm" + q, lo, p["jersey"] if k == "Ring" else skin, detail=.85); d = wb(k, *w) - wb(k, *b)
            if k == "Post": cr.add("PostUpperArm" + q, M.lathe(wb(k, *(a + (b - a) * .10)), wb(k, *(a + (b - a) * .44)), [(0, .70), (.5, .74), (1, .70), (.92, .55)], 9), p["rust"])       # what is left of the sleeves
            if k == "Ring": cr.add("RingLowerArm" + q, collar(wb(k, *w) - unit(d) * .16, d, .36, .30, 8, .9), p["shirt"])
            if k == "Hook": cr.add("HookLowerArm" + q, collar(wb(k, *b) + unit(d) * .12, d, .36, .36, 8, .85), p["shirt"])
            hand(cr, p, k, s)


def tattoo(skin):
    """An old blue fish on the front man's left shoulder."""
    def paint(P, N, c):
        Q = lb("Post", P); x, y = (Q[:, 0] + 1.66) / .34, (Q[:, 2] - 3.84) / .34; fish = np.maximum(.40 * (1 - ((x - .12) / .66) ** 2) - np.abs(y), np.minimum((-x - .40) * .95 - np.abs(y), x + .88)); line = np.maximum(step(.0, .05, fish) * step(.15, .09, fish), step(.09, .05, length(np.stack([x - .44, y - .06], 1)))) ; line = np.maximum(line, step(.05, .02, np.abs(np.hypot(x - .52, y) - .42)) * step(.05, .12, fish) * (x < .3)); return mix(skin(P, N, c), H("#22356b"), line * .85 * (Q[:, 1] > .1))
    return paint


def hand(cr, p, k, s):
    n = k + "Hand" + side(s); h = HS[k]; w = wb(k, *wrist(k, s)); own = p["skin" + k]; skin = lambda P, N, c: own(P, N, {**c, "edge": c["edge"] * .25}) * (1 - .30 * c["cav"][:, None])
    if (k, s) == ("Hook", -1):                                                              # the free hand, reaching
        d = unit(w - wb(k, *EL[(k, s)])); d = unit(d + A(0, 0, -.15)); pal = unit(np.cross(d, db(k, 1, 0, 0))); X = np.stack([np.cross(pal, d), pal, d], 1); g = lambda x, y, z: (w + X @ (A(x, y, z) * h)).astype(F)
        def f(P):
            e = smin(capsule(P, w, g(0, 0, .30), .20 * h, .24 * h), ellipsoid(P, g(0, 0, .46), v(.34, .17, .34) * F(h), X.astype(F)), .08)
            for j, x in enumerate((-.27, -.09, .09, .27)): L = (.42, .52, .50, .38)[j]; e = smin(e, chain(P, [g(x, 0, .66), g(x * 1.35, -.10, .72 + L), g(x * 1.45, .10, .74 + 1.75 * L)], [.105 * h, .092 * h, .07 * h], .02), .035)
            return smin(e, chain(P, [g(-.26, 0, .30), g(-.58, .06, .62), g(-.62, .20, .92)], [.12 * h, .10 * h, .075 * h], .02), .05)
        cr.add(n, f, skin, detail=1.5); return
    G, a, q, r = grip(k, s); G, a, q = wb(k, *G), db(k, *a), db(k, *q); f = np.cross(a, q) * s * (-1 if k == "Ring" else 1); X = np.stack([a, f, q], 1)
    at = lambda x, th, rr: (G + a * x + (q * math.cos(th) + f * math.sin(th)) * rr).astype(F)

    def shape(P):
        e = ellipsoid(P, G + q * (r + .19 * h) + f * .02 * h, v(.40, .33, .20) * F(h), X.astype(F)); e = smin(e, capsule(P, G + q * (r + .20 * h), w, .22 * h, .21 * h), .08)
        for j, x in enumerate((.30, .10, -.10, -.29)):
            fr = (.112, .118, .112, .098)[j] * h; L = (.80, .88, .84, .70)[j] * h; t0 = .55; t1 = t0 + min(L / (r + fr), 3.6); e = smin(e, chain(P, [at(x * h, t0 + (t1 - t0) * u, r + fr * .92) for u in (0, .36, .70, 1)], [fr * 1.08, fr, fr * .95, fr * .78], .02), .03)
        fr = .14 * h; return smin(e, chain(P, [at(.30 * h, .2, r + .16 * h), at(.36 * h, -.55, r + fr * .85), at(.33 * h, -.55 - min(.42 * h / (r + fr), 1.9), r + fr * .55)], [fr * 1.1, fr, fr * .85], .02), .05)
    cr.add(n, shape, skin, detail=1.15)


def post_man(cr, p):
    k = "Post"; B = lambda f: (lambda P: f(lb(k, P)))
    def body(Q):
        q = sym(Q); d = ellipsoid(Q, v(0, .02, .75), v(.95, .72, 1.25)); d = smin(d, ellipsoid(Q, v(0, .20, 2.55), v(1.42, .88, 1.20)), .35); d = smin(d, capsule(q, v(.45, .06, 3.62), v(1.56, .10, 3.58), .60, .52), .25); return smin(d, ellipsoid(Q, v(0, -.28, 3.35), v(1.15, .62, .80)), .25)
    def neck(Q): return capsule(Q, v(0, .30, 3.75), HEADJ[k], .50, .40)
    open_ = lambda Q: (np.abs(Q[:, 0]) - .62 * (Q[:, 2] - 2.55) / 1.5) * .9                 # the V of the open smock
    skinf = lambda Q: smin(body(Q) + .045 + .26 * np.where(Q[:, 1] < .1, 1, step(.04, .30, open_(Q))), neck(Q), .22)      # thinner where the smock covers him, so that it never shows through
    def smock(Q): z = Q[:, 2]; return smax(body(Q) + .035 * np.sin(Q[:, 0] * 5.5 + 1.5 * np.sin(z * 2.2)) * step(2.4, .6, z), np.where(Q[:, 1] > .1, -open_(Q), -9.0), .03)
    cr.add("PostTorso", B(skinf), p["skinPost"], detail=.8); cr.add("PostTorso", B(smock), grown(damp(p["rust"]), p["sea"], lambda P: np.maximum(near(k, (-1.15, -.35, 3.35), 1.35)(P), near(k, (.9, .7, .3), .95)(P)), 1), detail=1.3)
    col = [[wb(k, s * x, y, z) for x, y, z in ((.10, 1.10, 2.62), (.42, 1.10, 3.05), (.78, .74, 3.92), (.62, .02, 4.20), (0, -.32, 4.22))] for s in (1,)] ; path = [wb(k, x, y, z) for x, y, z in ((0, 1.12, 2.55), (.36, 1.14, 3.02), (.72, .84, 3.86), (.60, .10, 4.20), (0, -.24, 4.24), (-.60, .10, 4.20), (-.72, .84, 3.86), (-.36, 1.14, 3.02))]; cr.add("PostTorso", M.sweep(path, .13, 5, True), p["rust"])
    f = lambda x, y, z, o=.05: snap(smock, A(x, y, z), o); cr.add("PostTorso", M.sheet([[wb(k, *f(x + .10 * z, 1.4, z, .075)) for x in (.02, .30, .58)] for z in (1.32, 1.02, .70)], .07), damp(p["ochre"], 4, .5)); cr.add("PostTorso", sum((M.rod(wb(k, *(f(s * .17, 1.5, z) + A(-.16, .02, .03))), wb(k, *(f(s * .17, 1.5, z) + A(.16, .02, -.03))), .062, n=5) for s, z in ((-1, 2.18), (1, 1.86))), None), p["st"]("bone", 6, base="#c2b48a"))
    yoke = lambda Q: smax(smax(body(Q) - .20, -(body(Q) - .02), .03), np.maximum(np.maximum(3.12 - Q[:, 2] - .18 * np.cos(Q[:, 1] * 4), .62 - Q[:, 0]), Q[:, 0] - 1.50), .05)
    cr.add("Armor_Yoke", B(yoke), p["leather"], on="PostTorso", detail=.8); cr.add("Armor_Yoke", crust(B(yoke), wb(k, 1.0, 0, 3.4) - 1.6, wb(k, 1.0, 0, 3.4) + 1.6, 7, 3, (.13, .24), lambda P, N: N[:, 2] > .35, .34), p["sea"])
    cr.add("PostTorso", crust(B(body), wb(k, -1.0, -.2, 3.4) - 1.5, wb(k, -1.0, -.2, 3.4) + 1.3, 8, 8, (.10, .20), lambda P, N: (N[:, 2] > .2) & (lb(k, P)[:, 0] < -.4), .34), p["sea"]); cr.add("PostTorso", weed(wb(k, -1.25, -.30, 3.95), 1.9, .42, db(k, -.15, -.45, 0), 7, 3, 200) + weed(wb(k, -.80, -.42, 4.02), 1.4, .34, db(k, 0, -.35, 0), 8, 3, 170), p["kelp"])

    O, U, R = HEADJ[k], HU[k], rot(TILT[k], 0, 0); L = lambda P: ((lb(k, P) - O.astype(F)) @ R.astype(F)) / F(U); W = lambda *q: wb(k, *(O + R @ (A(*q) * U)))
    def face(P):
        Q = L(P); q = sym(Q); d = ellipsoid(Q, v(0, .14, .95), v(.68, .78, .76)); d = smin(d, ellipsoid(Q, v(0, .40, .30), v(.66, .52, .44)), .16); d = smin(d, ellipsoid(Q, v(0, .74, .04), v(.46, .24, .23)), .10); d = smin(d, capsule(Q, v(0, -.05, -.2), v(0, .10, .5), .54, .54), .15); d = smin(d, capsule(q, v(.08, .88, .98), v(.52, .66, 1.00), .13, .11), .06); d = smin(d, ellipsoid(q, v(.46, .62, .56), v(.19, .22, .15)), .08)
        d = sub(d, sphere(q, v(.29, 1.00, .76), .20), .05); d = smin(d, capsule(Q, v(0, .90, .84), v(0, 1.00, .60), .09, .15), .06); d = sub(d, box(Q, v(0, 1.02, .26), v(.30, .24, .035), .02), .02); d = smin(d, capsule(q, v(0, .93, .175), v(.24, .84, .165), .07, .05), .04); return smin(d, ellipsoid(q, v(.70, .08, .66), v(.08, .17, .24)), .05) * F(U)
    cr.add("PostHead", face, features(p["skinPost"], L, (.29, .86, .76), (0, .95, .26, .34), .165), detail=2.0, uv=1.3)
    cap = lambda P: (lambda Q: smax(ellipsoid(Q, v(0, .02, 1.12), v(.79, .90, .84)), 1.10 + .10 * Q[:, 1] - Q[:, 2], .04) * F(U) + .016 * np.cos(np.arctan2(Q[:, 0], Q[:, 1]) * 18))(L(P)); cr.add("PostHead", cap, p["knit"], detail=1.0); rim_ = [W(.80 * math.sin(a), .04 + .90 * math.cos(a), 1.15 + .11 * math.cos(a)) for a in np.linspace(0, 2 * PI, 15)[:-1]]; cr.add("PostHead", M.sweep(rim_, .125, 6, True, ref=(0, 0, 1), flat=1.35), p["knit"])
    cr.add("PostHead", shells([(W(.34, .50, 1.86), db(k, .3, .5, 1), .15), (W(.52, .30, 1.72), db(k, .7, .2, 1), .12), (W(.30, .16, 1.95), db(k, .2, 0, 1), .10), (W(-.31, .86, .78), db(k, -.25, 1, .1), .15), (W(-.50, .74, .92), db(k, -.6, .8, .2), .11), (W(-.52, .70, .62), db(k, -.7, .7, 0), .09)], 4), p["sea"])
    cr.add("Glow_PostEye", M.ball(W(.29, .84, .76), A(.135, .10, .105) * U, 7, 4, (BODY[k] @ R)), p["eye"], on="PostHead")


def features(skin, L, eye, mouth, r):
    """Face paint: shadow round the eyes, a dark mouth, a flush on nose and cheeks."""
    def paint(P, N, c):
        Q = L(P); q = sym(Q); f = Q[:, 1] > .25; col = skin(P, N, c); col = mix(col, H("#272038"), step(r * 1.9, r * .8, length((q - v(*eye)) * v(1, .5, 1.1))) * .9 * f); col = mix(col, H("#a0606a"), step(.30, .05, length((Q - v(0, 1.0, eye[2] - .14)) * v(1, .5, 1.2))) * .35 * f); col = mix(col, H("#1c1018"), step(mouth[3], mouth[3] * .8, length((Q - v(*mouth[:3])) * v(1, .3, 3.2))) * .92 * f); return col
    return paint


def ring_man(cr, p):
    k = "Ring"; B = lambda f: (lambda P: f(lb(k, P)))
    def body(Q):
        q = sym(Q); d = ellipsoid(Q, v(0, .82, .98), v(1.52, 1.40, 1.32)); d = smin(d, ellipsoid(Q, v(0, .98, .50), v(1.30, 1.20, .98)), .25); d = smin(d, ellipsoid(Q, v(0, .24, 2.25), v(1.16, .80, .92)), .35); d = smin(d, capsule(q, v(.3, .10, 2.80), v(1.10, .16, 2.80), .46, .42), .2); return smax(d, -.52 - Q[:, 1], .1)
    neck = lambda Q: capsule(Q, v(0, .20, 2.90), HEADJ[k] + A(0, 0, .10), .50, .46)
    top = lambda Q: Q[:, 2] - (smooth_interp(np.abs(np.arctan2(Q[:, 0], Q[:, 1])), [0, .55, .8, 1.6, 3.2], [2.30, 2.22, 1.50, 1.15, .95]))      # upper edge of the dungarees
    jer = lambda Q: smin(body(Q) + .02 + .24 * step(.05, .32, -top(Q)) + .02 * np.sin(Q[:, 2] * 9 + 2 * Q[:, 0]) * step(1.5, 2.4, Q[:, 2]), neck(Q) + .05, .2); bib = lambda Q: smax(body(Q) - .055 + .018 * np.sin(Q[:, 0] * 7 + Q[:, 2] * 2) * step(1.4, .3, Q[:, 2]), top(Q), .03)
    cr.add("RingTorso", B(jer), p["jersey"], detail=.9); cr.add("RingTorso", B(bib), grown(damp(p["ochre"], 5.9, .7), p["sea"], near(k, (.75, 1.35, -.15), 1.35), 2), detail=1.35)
    fr = lambda x, y, z, o=.06: snap(lambda P: body(P), A(x, y, z), o)
    for s in (1, -1):
        pts = [(s * .62, 1.9, 2.05), (s * .74, 1.35, 2.45), (s * .80, .85, 2.95), (s * .80, .25, 3.45), (s * .76, -.35, 3.2)] if s > 0 else [(s * .62, 1.9, 2.05), (s * .74, 2.2, 1.45), (s * .92, 2.4, .85)]; g = [fr(*q, .07) for q in pts]; g[0] = fr(s * .62, 1.8, 1.95, .09); nn = [normal(body, q) for q in g]; d = [g[min(i + 1, len(g) - 1)] - g[max(i - 1, 0)] for i in range(len(g))]; sx = [unit(np.cross(a, b)) * .13 for a, b in zip(d, nn)]
        cr.add("RingTorso", M.sheet([[wb(k, *(q - x)), wb(k, *(q + x))] for q, x in zip(g, sx)], .07), p["leather"]); q = g[0]; cr.add("RingTorso", M.rivet(wb(k, *q), db(k, *nn[0]), .15, 8), p["brass"])
    cr.add("RingTorso", M.sheet([[wb(k, *fr(x, 2.3, z, .075)) for x in (-.40, 0, .44)] for z in (1.72, 1.40, 1.02)], .07), p["ochre"]); cr.add("RingTorso", M.sheet([[wb(k, *fr(x, 2.3, z, .12)) for x in (-.46, 0, .50)] for z in (1.80, 1.62)], .07), p["ochre"])
    cr.add("RingTorso", crust(B(body), wb(k, .6, 1.2, .4) - 1.9, wb(k, .6, 1.2, .4) + 1.9, 13, 6, (.11, .24), lambda P, N: (lb(k, P)[:, 2] < .75) & (lb(k, P)[:, 0] > .1) & (lb(k, P)[:, 1] > .6), .36), p["sea"]); cr.add("RingTorso", weed(wb(k, .95, .1, 3.15), 1.7, .38, db(k, .4, -.3, 0), 9, 3, 60), p["kelp"])

    O, U, R = HEADJ[k], HU[k], rot(TILT[k], 0, 0); L = lambda P: ((lb(k, P) - O.astype(F)) @ R.astype(F)) / F(U); W = lambda *q: wb(k, *(O + R @ (A(*q) * U)))
    def face(P):
        Q = L(P); q = sym(Q); d = ellipsoid(Q, v(0, .15, .90), v(.88, .86, .80)); d = smin(d, ellipsoid(Q, v(0, .34, .30), v(1.02, .76, .48)), .18); d = smin(d, ellipsoid(Q, v(0, .58, -.04), v(.74, .54, .28)), .10); d = smin(d, sphere(q, v(.50, .72, .58), .30), .12); d = smin(d, capsule(q, v(.10, .98, 1.02), v(.52, .80, .98), .12, .09), .06)
        d = sub(d, sphere(q, v(.32, 1.08, .84), .17), .05); d = smin(d, sphere(Q, v(0, 1.04, .70), .16), .05); d = smin(d, ellipsoid(Q, v(0, .98, .34), v(.44, .22, .22)), .06); d = sub(d, ellipsoid(Q, v(0, 1.20, .34), v(.31, .30, .10)), .03); return d * F(U)
    cr.add("RingHead", face, features(p["skinRing"], L, (.32, .94, .84), (0, 1.05, .34, .30), .14), detail=1.9, uv=1.4)
    cr.add("Glow_BackEyesRing", sum((M.ball(W(s * .32, .91, .84), A(.125, .10, .10) * U, 7, 4, (BODY[k] @ R)) for s in (1, -1)), None), p["eye"], on="RingHead")
    crown = lambda P: (lambda Q: smax(ellipsoid(Q, v(0, .06, 1.10), v(.93, .98, .80)), 1.06 - Q[:, 2] + .06 * Q[:, 1], .04) * F(U) - .02 * np.cos(np.arctan2(Q[:, 0], Q[:, 1] - .06) * 6))(L(P)); cr.add("RingHead", crown, p["ochre"], detail=1.0)
    def brim(r, dz):
        o = []
        for a in np.linspace(0, 2 * PI, 19)[:-1]: b = step(.2, 1, -math.cos(a)) if True else 0; b = float(step(np.array(-.1, F), np.array(1.0, F), np.array(-math.cos(a), F))); fl = r * (.40 + .62 * b); o.append(W((.88 + fl) * math.sin(a), .06 + (.93 + fl) * math.cos(a), 1.14 + .06 * math.cos(a) + dz + r * (.20 * (1 - b) - .62 * b + .05 * math.cos(5 * a))))
        return o
    cr.add("RingHead", M.loft([brim(-.10, .0), brim(.45, .05), brim(1.0, .03), brim(1.0, -.06), brim(.45, -.06), brim(-.10, -.10)]), p["ochre"]); cr.add("RingHead", shells([(W(.55, .45, 1.72), db(k, .5, .4, 1), .15), (W(.70, .20, 1.58), db(k, .9, .1, .8), .11), (W(.40, .15, 1.86), db(k, .3, 0, 1), .10)], 5), p["sea"])


def hook_man(cr, p):
    k = "Hook"; B = lambda f: (lambda P: f(lb(k, P)))
    def body(Q):
        q = sym(Q); d = ellipsoid(Q, v(0, .02, .80), v(.66, .52, 1.20)); d = smin(d, ellipsoid(Q, v(0, .08, 2.20), v(.82, .56, 1.05)), .3); d = smin(d, capsule(q, v(.25, .02, 3.12), v(.86, .08, 3.14), .33, .30), .18); return smin(d, ellipsoid(Q, v(0, -.22, 2.85), v(.66, .46, .66)), .2)
    vee = lambda Q: np.where(Q[:, 1] > .0, (np.abs(Q[:, 0]) - .44 * (Q[:, 2] - 1.35) / 1.7) * .9, 9.0); arm = lambda Q: length((np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1) - v(1.02, .06, 2.95)) * v(1.1, 1, .8)) - .46
    vest = lambda Q: smax(smax(body(Q) - .055, -vee(Q), .02), -arm(Q), .03); cr.add("HookTorso", B(lambda Q: smin(body(Q) + .20 * step(.04, .24, np.minimum(vee(Q), arm(Q))), capsule(Q, v(0, .02, 3.1), HEADJ[k], .36, .33), .18) + .02 * np.sin(Q[:, 0] * 9 + 3 * Q[:, 2])), damp(split(p["skinHook"], p["shirt"], lambda P: 3.32 + .3 * np.abs(lb(k, P)[:, 0]) - lb(k, P)[:, 2])), detail=.8); cr.add("HookTorso", B(vest), damp(p["vest"]), detail=.9)
    cr.add("HookTorso", sum((M.rivet(wb(k, *snap(body, A(.02, 1.2, z), .055)), db(k, 0, 1, 0), .085, 6) for z in (1.28, .95, .62)), None), p["brass"]); cr.add("HookTorso", M.lathe(wb(k, 0, .06, 3.22), wb(k, 0, .22, 3.52), [(0, .48), (.5, .52), (1, .46), (.9, .34)], 9), p["shirt"])

    O, U, R = HEADJ[k], HU[k], rot(TILT[k], 0, 0); L = lambda P: ((lb(k, P) - O.astype(F)) @ R.astype(F)) / F(U); W = lambda *q: wb(k, *(O + R @ (A(*q) * U)))
    def face(P):
        Q = L(P); q = sym(Q); d = ellipsoid(Q, v(0, .06, 1.02), v(1.00, .98, .94)); d = smin(d, ellipsoid(Q, v(.06, .34, 1.34), v(.82, .70, .60)), .18); d = smin(d, ellipsoid(q, v(.56, .52, .50), v(.44, .44, .42)), .14); d = smin(d, ellipsoid(Q, v(0, .52, .16), v(.50, .50, .34)), .12); d = smin(d, ellipsoid(Q, v(-.62, .02, 1.42), v(.52, .56, .50)), .16); d = smin(d, capsule(Q, v(0, 0, -.1), v(0, .1, .4), .36, .44), .15)
        d = smin(d, capsule(q, v(.12, 1.00, 1.02), v(.50, .92, 1.10), .10, .07), .06); d = sub(d, sphere(q, v(.30, 1.10, .86), .155), .05); d = smin(d, ellipsoid(Q, v(0, 1.08, .66), v(.13, .14, .12)), .05); d = smin(d, ellipsoid(Q, v(0, .92, .26), v(.40, .20, .25)), .08); d = sub(d, ellipsoid(Q, v(.02, 1.10, .27), v(.28, .34, .15)), .03); return smin(d, ellipsoid(q, v(1.02, .02, .80), v(.09, .20, .25)), .06) * F(U)
    cr.add("HookHead", face, grown(features(p["skinHook"], L, (.30, .98, .86), (.02, 1.0, .27, .27), .13), p["sea"], lambda P: 1.25 - length(L(P) - v(-.85, -.02, 1.62)) / .72, 3), detail=2.3); cr.add("HookHead", M.box(W(-.09, .98, .14), A(.11, .09, .16) * U, 0, BODY[k] @ R) + M.box(W(.12, .97, .40), A(.10, .09, .13) * U, 0, BODY[k] @ R), p["st"]("bone", 5, base="#b9ad86"))
    cr.add("Glow_BackEyesHook", sum((M.ball(W(s * .30, .955, .86), A(.12, .10, .115) * U, 7, 4, (BODY[k] @ R)) for s in (1, -1)), None), p["eye"], on="HookHead")
    c, n = W(.30, .22, 1.84), unit(db(k, .30, .20, 1)); X = np.stack([unit(np.cross(db(k, 0, 1, 0), n)), np.cross(n, unit(np.cross(db(k, 0, 1, 0), n))), n], 1); at = lambda x, y, z: c + X @ A(x, y, z)
    rings = [[at(r * 1.0 * math.sin(a), r * 1.08 * math.cos(a) + dy, z) for a in np.linspace(0, 2 * PI, 13)[:-1]] for r, dy, z in ((.50, 0, -.12), (.52, 0, .08), (.66, -.02, .18), (.60, -.04, .30), (.20, -.03, .36))]; cr.add("HookHead", M.loft(rings), p["vest"]); cr.add("HookHead", M.sheet([[at(x, .48 + y - .55 * x * x * (y > 0), .04 - z) for x in (-.44, -.15, .15, .44)] for y, z in ((-.10, 0), (.24, .06), (.50, .17))], .06), p["vest"])
    cr.add("HookHead", sum((weed(W(*q), L_, .16, db(k, *le) * .25, i, 3, f) for i, (q, L_, le, f) in enumerate((((.86, -.42, 1.02), 1.25, (.6, -.8, 0), 70), ((-.84, -.62, 1.10), 1.5, (-.6, -.8, 0), 100), ((.30, -.88, 1.02), 1.6, (.1, -1, 0), 10), ((-.30, -.90, .96), 1.3, (-.2, -1, 0), 170), ((.98, -.05, 1.22), .9, (.9, 0, 0), 90)))), None), p["hair"]); cr.add("HookHead", shells([(W(-.92, .22, 1.66), db(k, -.8, .3, .6), .17), (W(-.72, .46, 1.80), db(k, -.6, .5, .8), .12), (W(-1.06, .02, 1.42), db(k, -1, 0, .2), .12), (W(-.80, .10, 1.88), db(k, -.6, 0, 1), .10)], 6), p["sea"])


# ---------------------------------------------------------------- what they carry
def tools(cr, p):
    k = "Post"; C, a = wb(k, *PC), db(k, *PA); at = lambda u: C + a * u; h = PL / 2; f = np.cross(a, A(0, 1, 0)); f = f / np.linalg.norm(f); g = np.cross(a, f)
    body = M.lathe(at(-h + .1), at(h), [(0, PR * .72), (.06, PR * .95), (.20, PR * 1.06), (.45, PR * .97), (.70, PR), (.86, PR * .84), (.90, PR * .86), (.955, PR * 1.22), (1, PR * 1.05)], 9); wd = p["wood"](a, 4); cr.add("Weapon_Post", body, grown(wd, p["sea"], lambda P: -((P - C.astype(F)) @ a.astype(F)) * .55 - .45, 5), on="PostHandR")
    cr.add("Weapon_Post", sum((M.spike(at(-h + .25) + (f * math.cos(q) + g * math.sin(q)) * PR * .52, at(-h - L) + (f * math.cos(q) + g * math.sin(q)) * PR * .75, .22, 4) for q, L in ((.2, .30), (1.6, .10), (2.9, .42), (4.4, .05), (5.4, .22))), None), wd); cr.add("Weapon_Post", collar(at(h * .62), a, PR * 1.13, .26, 10, .9) + collar(at(-h * .72), a, PR * 1.17, .24, 10, .9), p["iron"])
    rp = [at(h * .80 + .11 * (q / PI - 2)) + (f * math.cos(q) + g * math.sin(q)) * PR * 1.06 for q in np.linspace(0, 4 * PI, 17)]; cr.add("Weapon_Post", pipe(rp, .085, 5), strands(rp, .10, seed=60, pitch=.8)); body_f = lambda P: (lambda q: np.linalg.norm(q - (q @ a.astype(F))[:, None] * a.astype(F), axis=1) - PR)(P - C.astype(F))
    cr.add("Weapon_Post", crust(body_f, at(-h * .55) - 1.0, at(-h * .55) + 1.0, 10, 9, (.11, .22), lambda P, N: (P - C.astype(F)) @ a.astype(F) < -1.75, .3) + shells([(at(h) + f * .15, a, .17), (at(h) - g * .16, a, .12)], 3), p["sea"]); cr.add("Weapon_Post", weed(at(h * .74) + g * PR, 1.5, .40, (.1, .1, 0), 21, 3, 15) + weed(at(-h * .60) - f * PR, 1.1, .36, (0, 0, 0), 22, 3, 80), p["kelp"])

    k = "Ring"; c = wb(k, *RC); ax = db(k, 0, 1, 0); cr.add("Weapon_Ring", M.ring(c, RR, Rr, ax, 20, 6), p["iron"], on="RingHandR"); lo = lambda x, y, z: wb(k, *(RC + A(x, y, z))); E = BODY[k]
    cr.add("Weapon_Ring", M.ring(lo(0, 0, -RR - .12), .27, .10, db(k, 1, 0, 0), 9, 5) + M.box(lo(0, 0, -RR - .52), (.92, .22, .40), .06, E) + sum((M.rivet(lo(s * .30, .11, -RR - .52), db(k, 0, 1, 0), .09, 6) for s in (1, -1)), None), p["iron"]); cr.add("Weapon_Ring", M.plank(lo(-1.05, -.10, -RR - .62), lo(1.15, -.10, -RR - .50), .62, .20, db(k, 0, 1, 0), .5, 4), p["wood"](db(k, 1, 0, 0), 6))
    cr.add("Weapon_Ring", shells([(lo(RR * math.sin(q) * 1.0, .10, RR * math.cos(q)), db(k, .3 * math.sin(q), 1, .3 * math.cos(q)), r) for q, r in ((2.0, .16), (2.25, .12), (2.55, .19), (3.9, .15), (4.3, .11), (.05, .13))], 7), p["sea"]); cr.add("Weapon_Ring", weed(lo(-RR * .75, 0, -RR * .62), 1.2, .32, (0, 0, 0), 31, 3, 100) + weed(lo(.45, .02, -RR - .55), .9, .30, (0, 0, 0), 32, 2, 120), p["kelp"])

    k = "Hook"; c, a = wb(k, *HG), db(k, *HA); at = lambda u: c + a * u; top = HD; o = unit(np.cross(a, wg(k, 1, 0, 0))) ; o = A(-.32, 1, 0); o = unit(o - a * (o @ a)); w = np.cross(a, o); cr.add("Weapon_Boathook", M.rod(at(top - HL), at(top - .3), HR_, HR_ * .95, 7), p["wood"](a, 8), on="HookHandR")
    cr.add("Weapon_Boathook", M.lathe(at(top - 1.05), at(top - .15), [(0, .15), (.1, .19), (.8, .17), (1, .14)], 7) + M.spike(at(top - .25), at(top + .62), .13, 5) + M.sweep([at(top - .55) + o * .05, at(top - .40) + o * .40, at(top - .54) + o * .76, at(top - .90) + o * .92, at(top - 1.28) + o * .80, at(top - 1.40) + o * .58], [.12, .125, .115, .10, .07, 0], 6), p["iron"])
    fl = at(1.45) - o * .44; cr.add("Glow_Float", M.ball(fl, .40, 9, 6), net(p["glow"], fl), on="HookHandR"); rp = [at(2.0), fl + a * .43, fl - o * .43, fl - a * .43, at(.92)]; cr.add("Weapon_Boathook", pipe(rp, .062, 4) + M.ring(fl, .42, .055, w, 12, 4) + M.ring(fl, .42, .055, a, 12, 4), strands(rp, .07, seed=70, pitch=1.0)); cr.add("Weapon_Boathook", sum((collar(at(top - q), a, .165, .20, 7) for q in (top - 2.0, top - .95)), None), strands([at(0), at(top)], .1, seed=71, pitch=.6))
    cr.add("Weapon_Boathook", collar(at(top - HL + .12), a, .17, .30, 7), p["iron"]); cr.add("Weapon_Boathook", weed(at(top - 2.6) + o * .1, 1.7, .32, (0, 0, 0), 41, 3, 30), p["kelp"])


def net(glow, c):
    """A glass net float: blue light behind dark cords."""
    def paint(P, N, k):
        q = unit(P - c.astype(F)); a = np.arctan2(q[:, 0], q[:, 1]) / PI * 5; b = np.arcsin(np.clip(q[:, 2], -1, 1)) / PI * 6; u = np.abs((a + b) - np.round(a + b)); w = np.abs((a - b) - np.round(a - b)); return mix(glow(P, N, k), H("#0c1a33"), step(.11, .05, np.minimum(u, w)) * .85)
    paint.lit = 1; return paint


# ---------------------------------------------------------------- six legs
def legs(cr, p):
    for l in cr.rig.legs:
        k, s = l["man"], l["s"]; m = A(s, 1, 1); h, n, a = HIP[k] * m, KNEE[k] * m, ANK[k] * m; r = dict(Post=(.58, .45, .42), Ring=(.60, .47, .40), Hook=(.44, .36, .33))[k]; G = lambda f, k=k: (lambda P: f(lg(k, P))); paint = dict(Post=p["trPost"], Ring=p["ochre"], Hook=p["trHook"])[k]; nm = k + side(s)
        thigh = lambda Q, h=h, n=n, r=r: smin(capsule(Q, h, n, r[0], r[1]), ellipsoid(Q, h + (n - h) * .3 + A(0, .10, 0), v(r[0] * 1.02, r[0] * 1.05, .75)), .12) + .024 * np.sin(Q[:, 2] * 8 + Q[:, 0] * 4)
        cr.add(nm + "Thigh", G(thigh), damp(paint, 3.4, .8), detail=.62); z0 = a[2]

        def shin(Q, n=n, a=a, r=r, k=k):
            q = np.clip((Q[:, 2] - a[2]) / (n[2] - a[2]), -.2, 1.1)[:, None]; c = a + (n - a) * q; d = np.hypot(Q[:, 0] - c[:, 0], (Q[:, 1] - c[:, 1]) * .94) - smooth_interp(q[:, 0], [-.1, .15, .55, 1.0], [r[2] * .92, r[2] * .95, r[2] * 1.16, r[1] * .98]); d = smax(d, np.maximum(a[2] - .3 - Q[:, 2], Q[:, 2] - n[2]), .05); return smin(d, sphere(Q, n, r[1]), .08) + (.03 * np.sin(Q[:, 2] * 10 + 3 * Q[:, 0]) if k != "Post" else 0)
        cr.add(nm + "Shin", G(shin), split(damp(paint, 2.6, .9), p["leather"] if k == "Hook" else p["rubber"], lambda P, k=k: dict(Post=9, Ring=1.35, Hook=1.5)[k] - P[:, 2]), detail=.62)
        if k == "Post":                                                                     # sea boots with the tops turned down
            c = wg(k, *(a + (n - a) * .84)); d = wg(k, *(n - a)); cr.add(nm + "Shin", M.lathe(c - unit(d) * .34, c + unit(d) * .26, [(0, .60), (.12, .64), (1, .60), (.94, .44)], 9), p["rubber"])
        if k == "Ring": cr.add(nm + "Shin", M.lathe(wg(k, *(a + A(0, -.02, .55))), wg(k, *(a + A(0, .02, 1.0))), [(.0, .56), (.15, .60), (.8, .55), (1, .44)], 9), paint)                # rolled trouser ends
        if k == "Hook": cr.add(nm + "Shin", sum((collar(wg(k, *(a + (n - a) * u)), wg(k, *(n - a)) + A(.12, .05, 0) * (-1) ** i, .40, .22, 8, .86) for i, u in enumerate((.32, .47, .62))), None), p["shirt"])       # wrapped gaiters
        t = TOE[k]; w = dict(Post=.46, Ring=.50, Hook=.36)[k]; T = rot(0, 0, -s * dict(Post=10, Ring=16, Hook=6)[k]).astype(F)

        def boot(Q, a=a, t=t, w=w, T=T):
            q = (Q - v(a[0], a[1], 0)) @ T; d = capsule(q, v(0, 0, a[2]), v(0, -.02, .42), w * .92, w * .92); d = smin(d, chain(q, [v(0, .1, .40), v(0, t * .62, .34), v(0, t * .96, .33)], [w * .95, w * .90, w * .84], .05), .14); d = smax(d, -q[:, 2], .01); sole = smax(np.minimum(chain(q * v(1, 1, 0), [v(0, -.08, 0), v(0, t * .62, 0), v(0, t * .97, 0)], [w * 1.03, w * 1.02, w * .97], .05), 9), np.maximum(q[:, 2] - .17, -q[:, 2]), .02); return np.minimum(d, sole)
        cr.add(nm + "Boot", G(boot), grown(p["leather"] if k == "Hook" else p["rubber"], p["sea"], lambda P, k=k, s=s: .95 - P[:, 2] / .62 - (.35 if s < 0 else 0), int(7 * s) + SPOT[k]), detail=.72)
    for n, q, r, i in (("PostRBoot", wg("Post", 1.36, 2.95, .72), .17, 1), ("PostRBoot", wg("Post", 1.10, 3.05, .70), .11, 2), ("RingLBoot", wg("Ring", -1.35, 2.70, .72), .16, 3), ("HookRBoot", wg("Hook", 1.12, 3.0, .60), .15, 4), ("PostLShin", wg("Post", -1.60, 2.25, 1.75), .17, 5), ("PostLShin", wg("Post", -1.62, 2.10, 1.45), .12, 6)): f = lambda P, n=n: cr.pieces[n].groups[0].layers[0][0](P); q2 = snap(f, q); cr.add(n, shells([(q2, normal(f, q2), r)], i), p["sea"])


def make():
    r = build_rig(); p = paints()
    cr = Creature("The Mooring Party", r, p["st"], asym="the boathook with its blue float stands up over the bundle's LEFT side only, the iron ring hangs at its RIGHT", clips=make_clips(), hero=dict(clip="spin", t=4.95, yaw=3, pitch=2, attack="spin"), seed=2)
    lashing(cr, p); post_man(cr, p); ring_man(cr, p); hook_man(cr, p); arms(cr, p); tools(cr, p); legs(cr, p); return cr
