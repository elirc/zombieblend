"""Topplefin: a small whale that froze in the middle of a dive.  It stands on its two front flippers with its great square head just off the floor,
and its body goes up and back from there, thinner and thinner, to a torn little fluke thirteen studs up."""
from kit import *
from whale import *
from icework import vein
from icelib import orb
from rig import add_leg, b2r
import moves

BODY = Tube([(0, .42, 2.2, 2.42, 2.65, 3.2), (0, .34, 3.4, 2.46, 2.72, 2.9), (0, .24, 4.5, 2.44, 2.68, 2.6), (.02, .06, 5.6, 2.32, 2.52, 2.35), (.07, -.24, 6.8, 2.04, 2.24, 2.2), (.15, -.70, 8.0, 1.62, 1.84, 2.1), (.26, -1.34, 9.1, 1.12, 1.40, 2.0),
             (.39, -2.12, 10.02, .72, 1.03, 1.9), (.52, -2.98, 10.75, .47, .78, 1.8), (.63, -3.78, 11.30, .38, .58, 1.8), (.70, -4.40, 11.66, .36, .40, 1.8)])
Z = dict(Waist=6.75, TailLow=8.55, TailHigh=9.95, Fluke=11.0); S = {k: BODY.s_of(z) for k, z in Z.items()}
ROOT = (0, 0, 4.0); HIP, KNEE, ANK = (2.10, -.15, 4.0), (3.46, -.98, 2.72), (3.46, -.10, .60)
JAW = (0, -2.12, 3.75)
FLIP = -34                                                                            # degrees the fluke is cocked up against the tail


def skeleton():
    g = Rig("biped", 13.0); g.size = dict(head=2.0, H=13.0, hip_z=HIP[2])
    g.add("Root", None, ROOT, "LowerTorso", dict(x=(-160, 120), y=(-70, 70), z=(-70, 70)), r=1.6)
    g.add("Neck", "Root", (0, .1, 4.1), "Head", dict(x=(-45, 45), y=(-40, 40), z=(-30, 30)), r=1.6); g.add("Jaw", "Neck", JAW, limits=dict(x=(-60, 40), y=(-12, 12), z=(-12, 12)), r=.34); g.heads.append(dict(neck=None, head="Neck", jaw="Jaw", lag=0.0, side=1))
    before = "Root"
    for n, part, r in (("Waist", "UpperTorso", 1.3), ("TailLow", "TailLow", 1.0), ("TailHigh", "TailHigh", .7), ("Fluke", "Fluke", .45)): g.add(n, before, BODY.at(S[n])[0], part, dict(x=(-85, 75), y=(-60, 60), z=(-70, 70)), r=r); before = n
    for s, n in ((-1, "Left"), (1, "Right")):
        m = lambda p: (p[0] * s, p[1], p[2])
        add_leg(g, n, "Root", m(HIP), m(KNEE), m(ANK), (.62, .42, .36), 2.9, "Flipper", "UpperFlipper", "LowerFlipper", 0.0 if s < 0 else .5, hinge=(1, 0, 0), limits=(dict(x=(-150, 150), y=(-100, 100), z=(-100, 100)), dict(x=(-150, 150), y=(-20, 20), z=(-20, 20)), dict(x=(-150, 150), y=(-100, 100), z=(-100, 100))))
    return g


# ---------------------------------------------------------------- head
HEAD = [(.55, 0, .62, 1.72, 1.70), (.80, 0, .64, 1.98, 1.98), (1.5, 0, .62, 2.24, 2.40), (2.5, 0, .54, 2.42, 2.68), (3.5, 0, .40, 2.50, 2.80), (4.4, 0, .26, 2.46, 2.76), (5.2, 0, .12, 2.30, 2.56)]


def skull(P):
    q = sym(P); d = tube(P, HEAD, 4.2); w = step(3.3, 4.7, P[:, 2]); d = d * (1 - w) + (BODY.dist(P)[0] - .09) * w; d = smax(d, .62 - P[:, 2] + .04 * np.sin(P[:, 0] * 2.2), .55); top = 4.98 + .10 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 5) + .14 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 3 + 1); d = smax(d, P[:, 2] - top, .10)
    d = smin(d, ellipsoid(q, v(2.02, 2.12, 2.72), v(.72, .74, .60), rot(0, 0, -38)), .34)                       # the mound the eye sits in
    d = sub(d, ellipsoid(q, v(2.58, 2.62, 2.62), v(.44, .40, .27), rot(0, 14, -40)), .10)                        # its socket, slanting down towards the middle
    d = sub(d, capsule(P, v(0, -1.86, .55), v(0, -2.40, 3.12), .56, .44), .16)                                    # the groove the lower jaw closes into
    d = sub(d, ellipsoid(P, v(-.92, 3.30, 1.86), v(.44, .34, .24), rot(0, 24, 0)), .12)                         # blowhole, left of the middle as in a real sperm whale
    a = np.arctan2(P[:, 1] - .4, P[:, 0]); return d - .035 * np.sin(P[:, 2] * 7.5 + 1.6 * np.sin(a * 3)) * step(2.9, 4.2, P[:, 2]) - lumps(P, 5, .05, .9)


JAWT = Tube([(0, -2.02, 3.95, .60, .30, 2.4), (0, -2.42, 3.2, .66, .32, 2.6), (0, -2.70, 2.3, .50, .27, 2.6), (0, -2.76, 1.5, .40, .25, 2.4), (0, -2.66, .86, .34, .22, 2.2)])


# ---------------------------------------------------------------- flippers
UP = Tube([(1.55, -.05, 4.30, 1.16, .70, 2.2), (2.30, -.28, 4.02, 1.18, .60, 2.2), (3.02, -.66, 3.44, 1.10, .50, 2.2), (3.44, -.98, 2.76, .96, .42, 2.2), (3.52, -1.04, 2.50, .92, .36, 2.2)], side=(.95, -.31, 0))
LOW = Tube([(3.40, -.92, 3.06, .82, .34, 2.2), (3.44, -.98, 2.72, .93, .41, 2.2), (3.46, -.86, 1.80, .96, .36, 2.2), (3.48, -.48, 1.00, .98, .33, 2.2), (3.46, -.06, .42, .94, .30, 2.2), (3.46, .16, .24, .86, .22, 2.2)], side=(.95, -.31, 0))
LEAF = [(2.72, -1.05), (3.30, -1.62), (3.95, -1.40), (4.32, -.70), (4.42, .30), (4.38, 1.25), (4.20, 2.15), (3.92, 2.95), (3.62, 3.48), (3.40, 2.92), (3.18, 2.62), (3.10, 2.00), (2.84, 1.72), (2.80, 1.10), (2.60, .78), (2.66, .10), (2.56, -.40)]


def paddle(P):
    """The end of a flipper pressed flat on the floor: a broad leaf with a blunt heel, a smooth outer edge and a torn inner one"""
    e = poly2(P[:, :2], LEAF); r = np.hypot((P[:, 0] - 3.45) * .9, (P[:, 1] + .25) * .55); h = .13 + .26 * step(1.5, .05, r) + .20 * step(0, -.8, e) - .045 * np.cos((P[:, 0] - 3.5) * 7.2 + .5 * P[:, 1] * (P[:, 0] - 3.5)) * step(-.10, -.45, e) * step(-.9, .2, P[:, 1])
    return smax(smin(smax(e, P[:, 2] - h, .16), ellipsoid(P, v(3.46, -.06, .34), v(.80, .46, .52)), .10), -.05 - P[:, 2], .02)


def finger(t, k, amp, saw):
    """Finger bones showing through the paddle, and a torn trailing edge"""
    def f(P):
        d, s, a, b, R = t.dist(P); u = a / R[:, 0]; return d - amp * np.cos(u * k * np.pi) * step(1.0, .5, np.abs(u)) + saw * step(.45, 1, np.abs(u)) * np.abs(((s * 1.9 + .3 * np.sin(s * 3)) % 1) - .5)
    return f


def make():
    rig = skeleton(); moves.AX.update({k: tuple(b2r(BODY.at(S[k])[i]).astype(float) for i in (1, 2, 3)) for k in S}); st = style("frost", look=Look(ao=.56, cav=.42, edge=.40, top=.16, cool=(.84, .95, 1.14), relief=.5))
    cr = Creature("Topplefin", rig, st, kind="boss", asym="a frozen splash rises off its LEFT shoulder, its spout froze on the LEFT of the forehead, and the RIGHT lobe of the fluke is broken off short",
                  clips=moves.CLIPS, hero=dict(clip="walk", t=2.86, yaw=-36, pitch=1, attack="topple", size=(860, 1000)))
    HIDE = hide(BODY, 3, frost=.45); PLATE = sheet_ice(deep="#2c6592", base="#86bdd9", violet="#6f86d8", seed=4, snow=.55); CIC = icicle_ice(seed=5); GLOW = glow_ice(seed=9); FH = lambda k: hide((UP, UP, LOW, LOW)[k], 20 + k, back="#2b3c58", flank="#3c5273", belly="#58708f", frost=.5)
    PALE = sheet_ice(deep="#3f79a6", base="#a3cfe4", violet="#7c93dc", seed=14, snow=.8); IRON = rust(seed=6, frost=.45)

    # ---------------------------------------------------------------- body
    names = [("LowerTorso", BODY.s_of(3.6), S["Waist"], 1.5), ("UpperTorso", S["Waist"], S["TailLow"], 1.0), ("TailLow", S["TailLow"], S["TailHigh"], .75), ("TailHigh", S["TailHigh"], S["Fluke"], .55), ("Fluke", S["Fluke"], BODY.S[-1], .4)]
    def relief(P, s, u, w):
        return np.sin(s * 5.6 + 1.5 * np.sin(u * 4 + s)) * .030 * step(-.5, 0, w) - .030 * step(.35, 0, np.abs(((u * 4.2) % 1) - .5)) * step(-.45, -.7, w)
    for n, a, b, k in names[:-1]: cr.add(n, BODY.piece(a, b, relief=relief, dome=.88 if n == "LowerTorso" else 1.0), HIDE, detail=k, ball=False)
    stem = BODY.piece(names[-1][1], names[-1][2], relief=relief)

    # ---------------------------------------------------------------- head and jaw
    gum = lambda P, N, c, col: mix(col, mix(hx("#1d1236"), hx("#5b2f9a"), step(.5, 1.0, noise(P, 2.2, 7))), step(.05, -.06, capsule(P, v(0, -1.86, .55), v(0, -2.40, 3.12), .56, .44)) * .95)
    cr.add("Head", skull, over(HIDE, gum), detail=1.8, ball=False)
    cr.add("Jaw", lambda P: JAWT.dist(P)[0], HIDE, detail=.8, ball=False)
    cr.add("Jaw", sum(mesh.spike(A(s * JAWT.at(q)[4][0] * .62, 0, 0) + JAWT.at(q)[0], A(s * JAWT.at(q)[4][0] * .55, .52, -.05) + JAWT.at(q)[0], .10, 5) for q in np.linspace(.9, 3.0, 6) for s in (-1, 1)), ("bone", dict(root="#8f86a6")))
    lit = [orb((s * 2.46, 2.50, 2.63), (s * .62, .76, .06), .33, hot="#fbf4ff", mid="#c487ff", cool="#5a1fd0") for s in (-1, 1)]
    def eye(P, N, c): return np.where(P[:, :1] < 0, lit[0](P, N, c), lit[1](P, N, c))
    eye.lit = 1.0; cr.add("Glow_Eyes", sum(mesh.ball((s * 2.42, 2.46, 2.62), (.36, .24, .20), 12, 7, rot(0, 14 * s, -40 * s)) for s in (-1, 1)), eye, on="Head")

    # ---------------------------------------------------------------- flippers
    cr.pair("*UpperFlipper", finger(UP, 2, .02, .08), FH(1), detail=.8, ball=False); cr.pair("*LowerFlipper", finger(LOW, 3, .025, .14), FH(2), detail=.7, ball=False)
    cr.pair("*Flipper", paddle, FH(3), detail=1.0, ball=False)

    # ---------------------------------------------------------------- fluke: a torn V
    c, x, u, t, R = BODY.at(BODY.S[-1] - .50); M = (np.stack([x, u, t], 1).astype(float) @ rot(FLIP, 0, 0) @ rot(0, 9, 0)).astype(F); c = c.astype(F)
    lobe = [(-.34, -.10), (.34, -.10), (.70, .40), (1.40, .80), (2.02, 1.42), (2.36, 2.16), (1.96, 1.92), (1.80, 2.14), (1.40, 1.52), (1.18, 1.72), (.78, 1.10), (.56, 1.22), (.18, .74), (-.16, .70)]
    stub = [(-.34, -.10), (.34, -.10), (.70, .40), (1.30, .76), (1.66, 1.14), (1.40, 1.22), (1.48, 1.52), (1.08, 1.34), (.94, 1.64), (.64, 1.06), (.44, 1.12), (.14, .70), (-.16, .70)]

    def fin(P):
        q = (P - c) @ M; q[:, 1] += .13 * np.abs(q[:, 0]) ** 1.7; xz = q[:, [0, 2]]; d2 = np.minimum(poly2(xz * np.array([-1, 1], F), lobe), poly2(xz, stub)); th = .05 + .17 * step(2.6, 0, length(np.stack([q[:, 0], q[:, 2], q[:, 0] * 0], 1))) - .03 * np.cos(np.arctan2(q[:, 0], q[:, 2] + .7) * 14); return smax(d2, np.abs(q[:, 1]) - th, .05)
    cr.add("Fluke", lambda P: smin(stem(P), fin(P), .16), HIDE, detail=1.6, ball=False)
    dress(cr, dict(PLATE=PLATE, PALE=PALE, CIC=CIC, GLOW=GLOW, IRON=IRON, fin=(c.astype(float), M.astype(float))))
    return cr


def brow_ice(a, b, r, seed):
    """A heavy slanting slab over an eye: thick at the outer end a, broken off short at the inner end b"""
    a, b = A(*a), A(*b); q = np.random.default_rng(seed); d = unit(b - a).astype(float); out = unit(A(a[0] + b[0], a[1] + b[1] - .6, 0)).astype(float); up = np.cross(out, d); up = up * np.sign(up[2]); L = np.linalg.norm(b - a); P = []
    for t, h, w in ((0, .55, .8), (.12, 1.0, 1.05), (.55, 1.05, 1.15), (.90, .8, .95), (1.06, .35, .55)):
        for y, z in ((-1, -.75), (-1, .9), (1, -.55), (1, .45), (.55, 1.0)): P.append(a + d * L * (t + q.uniform(-.03, .03)) + out * y * r * w * q.uniform(.85, 1.1) + up * z * r * h * q.uniform(.85, 1.15))
    return hull(P)


def flow(P, r, lobes, seed):
    """Water that froze while it ran: strands twisted round each other, swelling and thinning along the way"""
    q = np.random.default_rng(seed); P = [A(*p) for p in P]; R = []; n = lobes * 2
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; M = frame(d, (0, 1, 0)).astype(float); k = r[i] * q.uniform(.86, 1.16); tw = i * .20
        R.append([p + M @ A(k * (1.0 if j % 2 == 0 else .66) * np.cos(tw + 2 * np.pi * j / n), k * (1.0 if j % 2 == 0 else .66) * np.sin(tw + 2 * np.pi * j / n), 0) for j in range(n)])
    return mesh.loft(R)


VIOLET = dict(hot="#f6ecff", mid="#b478ff", cool="#5a20c8")


def dress(cr, K):
    """Everything that froze on to it: the split belly, plates, the splash, the spout, ridge ice, icicles, and what is left of the cage."""
    PLATE, PALE, CIC, GLOW, IRON = (K[k] for k in ("PLATE", "PALE", "CIC", "GLOW", "IRON")); q = np.random.default_rng(12); so = BODY.s_of; skin = lambda P: BODY.dist(P)[0]
    # ---------------------------------------------------------------- the split belly, full of violet crystals like a broken stone
    SPLIT = [(5.02, .10, .20), (5.28, -.16, .50), (5.62, .14, .62), (5.98, -.12, .66), (6.32, .16, .60), (6.74, .04, .54), (6.84, .10, .53), (7.32, -.14, .48), (7.68, .10, .44), (8.02, -.10, .38), (8.50, .06, .32), (8.64, -.02, .28), (9.12, .07, .22), (9.46, -.05, .16), (9.80, .02, .05)]      # height, sideways, half width
    zz, xx, ww = (A(*[e[k] for e in SPLIT]) for k in range(3))

    def belly(s, x, off): r = BODY.at(s)[4][0]; return BODY.skin(s, 180 - np.degrees(np.arcsin(np.clip(x / r, -.9, .9))), off)

    sv = A(*[so(z) for z in zz])

    def geode(P, N, c):
        s, a, b, t, R = BODY.coords(P); d = np.abs(a - np.interp(s, sv, xx)) / np.maximum(np.interp(s, sv, ww), .08) + .30 * (noise(P, 2.6, 3) - .5); f = noise(N * 3.3 + 2, 1.0, 9); col = mix(mix(fillcol(P, "#f8efff"), hx("#c48bff"), step(.10, .42, d)), hx("#7a35ea"), step(.42, .78, d)); col = mix(col, hx("#2c1080"), step(.80, 1.15, d)); return col * (.66 + .52 * f)[:, None]
    geode.lit = 1.0

    def seam(part, name, i0, i1, out, sd):
        rows, lips, X = [], [], []; g = np.random.default_rng(sd)
        for z, x, w in SPLIT[i0:i1]: s = so(z); rows.append([belly(s, x + k * w, o)[0] for k, o in ((-1, -.10), (-.55, .07), (0, .12), (.55, .07), (1, -.10))])
        cr.add(name, mesh.sheet(rows, .14), geode, on=part, ball=False, crease=1)
        for i, (z, x, w) in enumerate(SPLIT[i0:i1]):
            s = so(z); T = BODY.at(s)[3]
            for k in (-1, 1):
                p, m = belly(s, x + k * (w + .07), .0); n = unit(BODY.at(s)[1] * k * .55 + m).astype(float); l = .30 * g.uniform(.8, 1.25); lips.append(crystal(p - T * l - m * .08, p + T * l * 1.1 + n * .20, .13 * g.uniform(.85, 1.25), 5, sd * 9 + i * 2 + (k > 0), tip=.6))
            for k in (-1, 1) if w > .3 else (g.choice((-1, 1)),): p, m = belly(s, x + k * w * g.uniform(.15, .6), 0); d = unit(m + T * g.uniform(-.5, .7) + BODY.at(s)[1] * k * g.uniform(0, .5)).astype(float); X.append(crystal(p - m * .10, p + d * out * g.uniform(.6, 1.2), w * g.uniform(.20, .30) + .04, 5, sd * 7 + i * 2 + (k > 0), tip=.5))
        cr.add(name, join(X), geode, crease=1); cr.add(part, join(lips), PALE, crease=1)
    seam("LowerTorso", "Weak_BellySplit", 0, 6, .52, 3); seam("UpperTorso", "Weak_BellySplitUpper", 6, 11, .42, 4); seam("TailLow", "Glow_TailSplit", 11, 15, .24, 5)

    # ---------------------------------------------------------------- sheets of ice across the joints, and the ridge down its back
    for part, k, r, sd, keep, arcs in (("UpperTorso", "Waist", .74, 1, .95, ((-112, 14),)), ("TailLow", "TailLow", .56, 2, .95, ((18, 150),)), ("TailHigh", "TailHigh", .38, 3, .9, ((-150, 30),)), ("Fluke", "Fluke", .28, 4, .9, ((-60, 200),))):
        for a in arcs: cr.add(part, crust(BODY, S[k] + .05, r, sd, keep, r * .38, a), PLATE, crease=1)
    cr.add("Head", join([crust(BODY, so(4.70), .72, 5, .95, .28, (-58, 40), off=.09), crust(BODY, so(4.70), .60, 6, .95, .26, (104, 168), off=.09)]), PLATE, crease=1)
    HD = hide(BODY, 3, frost=.6)
    for part, rows in (("UpperTorso", ((7.35, 1.05, .50), (8.02, .85, .42))), ("TailLow", ((8.85, .95, .62), (9.45, .70, .40))), ("TailHigh", ((10.05, .62, .34), (10.50, .46, .24)))):
        for z, l, h in rows:
            s = so(z); c, x, u, T, R = BODY.at(s); o = c + u * (R[1] - .16); M = np.stack([T, x, u], 1).astype(float); cr.add(part, mesh.plate([(-l * .62, -.10), (l * .55, -.10), (l * .74, h * .55 + .1), (l * .62, h + .16), (l * .12, h * .62 + .12)], .26 * min(1, l + .25), ch=.07).at(o, M), HD, crease=50)
    # ---------------------------------------------------------------- armour of plate ice: a frown over each eye, and a stack of sheets above it
    slabs = [brow_ice((2.70, 1.56, 3.72), (1.02, 3.46, 2.66), .42, 3), brow_ice((-2.70, 1.56, 3.66), (-1.52, 3.18, 2.80), .40, 4)]
    cr.add("Armor_BrowIce", join(slabs + [scabs(skull, [((.55, 3.3, 3.66), 1.02, .72), ((1.75, 2.7, 4.02), .86, .74), ((-.95, 3.1, 3.95), .80, .70)], 3, thick=.42, tilt=.14)]), PLATE, on="Head", crease=1)
    cr.add("Head", scabs(skull, [((1.55, 3.1, 1.62), .66, .70), ((.86, 3.1, 1.30), .46, .7), ((-2.5, .6, 1.7), .60, .85)], 5, thick=.24), PLATE, crease=1)
    cr.add("LowerTorso", scabs(skin, [((-.6, 2.4, 6.0), .74, .8), ((.75, 2.5, 5.6), .58, .8), ((1.7, -1.6, 5.9), .62, .8)], 7, thick=.28, tilt=.08), PLATE, crease=1)

    # ---------------------------------------------------------------- the splash it froze in: a wave off the left shoulder
    G = np.linspace(-28, -142, 9); rows = []
    for off, up, jag in ((-.25, 0, 0), (.22, .42, 0), (.72, 1.02, .10), (1.22, 1.70, .45), (1.78, 2.12, 1.05)):
        row = []
        for i, g in enumerate(G): p, m = BODY.skin(so(5.20), g); k = .22 + .78 * np.sin(np.pi * (i + .30) / 8.6); w = (1 if i % 2 else -.55) * jag * (.6 + .4 * ((i * 7) % 5) / 4); m = unit(A(m[0], m[1], 0)); row.append(p + m * off * k * (.82 if off > 1.5 and i % 2 else 1) + A(0, 0, (up * 1.05 + w * .75) * k))
        rows.append(row)
    wave = mesh.sheet([[np.asarray(p) for p in r] for r in rows], .24); drops = [chunk(rows[-1][i] + A(-.12, .05 * (-1) ** i, .34), .13 + .03 * (i % 3), 8, i) for i in (3, 5)]
    crest = [crystal(rows[2][i], rows[4][i] + (rows[4][i] - rows[2][i]) * .22, .20, 5, i + 60, tip=.5) for i in (1, 3, 5, 7)]
    cr.add("Armor_LeftSplash", join([wave] + crest), PLATE, on="LowerTorso", crease=1)

    # ---------------------------------------------------------------- the spout, frozen as it left the blowhole: one thick jet that parts at the top, the bigger half falling over the left eye
    sm = lambda P: [A(*p) for p in spline(np.asarray(P, F), 2)]; taper = lambda n, r: list(np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r))
    left = sm([(-.90, 2.70, 1.74), (-1.02, 3.24, 2.18), (-1.12, 3.46, 3.00), (-1.34, 3.46, 3.82), (-1.86, 3.34, 4.34), (-2.46, 3.12, 4.32), (-2.86, 2.94, 3.86), (-2.98, 2.88, 3.36)]); right = sm([(-1.10, 3.40, 2.9), (-.92, 3.54, 3.62), (-.44, 3.64, 4.02), (.08, 3.66, 3.84), (.34, 3.64, 3.36)])
    hang = [icicle(left[k] - A(0, 0, .14), l, .12, (0, 0), 4, k) for k, l in ((8, .55), (9, .95), (10, .60), (11, 1.0), (12, .7))] + [icicle(right[k] - A(0, 0, .10), l, .10, (0, 0), 4, k + 20) for k, l in ((4, .45), (6, .75), (7, .45))]
    spray = [crystal(A(*a), A(*a) + A(*d), r, 5, k + 30, tip=.45) for k, (a, d, r) in enumerate((((-1.20, 3.44, 3.70), (-.02, -.05, 1.45), .22), ((-1.45, 3.42, 3.95), (-.42, -.05, 1.15), .19), ((-1.00, 3.48, 3.60), (.36, .0, 1.15), .19), ((-2.10, 3.26, 4.30), (-.50, 0, .62), .16), ((-.40, 3.62, 3.98), (.28, .02, .62), .15)))]
    cr.add("Armor_Spout", join([flow(left, taper(len(left), [.24, .33, .37, .40, .37, .31, .22, .06]), 5, 1), flow(right, taper(len(right), [.20, .27, .26, .20, .05]), 4, 2)] + hang + spray + [chunk((-2.64, 3.12, 4.62), .15, 8, 1), chunk((-.10, 3.64, 4.60), .12, 8, 2)]), PALE, on="Head", crease=1)
    cr.add("Glow_Blowhole", mesh.ball((-.92, 3.06, 1.86), (.46, .16, .26), 9, 5, rot(0, 24, 0)), GLOW, on="Head")

    # ---------------------------------------------------------------- what is left of its cage
    s = so(9.22); c, x, u, T, R = BODY.at(s); m, line = band(skin, c, unit(T + x * .22), max(R[0], R[1]), n=14, w=.24, t=.10, off=.03, start=60, turn=268); cr.add("TailLow", m + sum(mesh.rivet(A(*line[k]) + unit(A(*line[k]) - c) * .14, unit(A(*line[k]) - c), .10) for k in (1, 6, 12)), IRON, crease=40)
    G = []; bars = ((38, 5.25, 6.75, .50), (54, 5.05, 7.05, .72), (70, 5.05, 6.55, .30), (86, 5.10, 7.10, .85), (102, 5.20, 6.70, .45)); on = lambda z, g, o: BODY.skin(so(z), g, o)[0]
    for g, z0, z1, o in bars: G.append(mesh.sweep([on(z0, g, .06), on((z0 + 5.95) / 2, g, .07), on(5.95, g, .09), on(6.35, g, .15 + o * .25), on(z1, g + o * 5, .18 + o)], [.105] * 4 + [.085], 5))
    for z in (5.42, 6.12): G.append(mesh.sweep([on(z + .03 * k, g, .17) for k, g in enumerate((30, 47, 64, 81, 98, 112))], [.13] * 6, sec=[(-1, -.45), (1, -.45), (1, .45), (-1, .45)], ref=(0, 0, 1)))
    cr.add("Armor_CageGrate", sum(G), IRON, on="LowerTorso", crease=40)

    # ---------------------------------------------------------------- flippers: iron cuff on the right, ice on both
    c0 = A(3.50, -.88, 1.85); low = lambda P: LOW.dist(P)[0]; m, line = band(low, c0, A(0, .10, 1), 1.0, n=14, w=.34, t=.11, off=.03); cr.add("RightLowerFlipper", m, IRON, crease=40)
    link_ = mesh.chain_links([(4.05, -.62, 1.80), (4.16, -.42, 1.32), (4.10, -.30, .80)], L=.30, W=.20, r=.06); cr.add("RightLowerFlipper", link_, IRON, crease=50)
    for sd, n in ((1, "Right"), (-1, "Left")):
        up = lambda P: UP.dist(mir(P, sd))[0]; f = lambda P: paddle(mir(P, sd)); X = [((3.75 * sd, -.60, 3.20), .62, .8), ((2.95 * sd, -.05, 4.10), .52, .8)]
        cr.add("Armor_%sElbowIce" % n, join([scabs(up, X, 9 + sd, thick=.36)] + [icicle((x * sd, y, z), l, .12, (0, 0), 4, i) for i, (x, y, z, l) in enumerate(((3.95, -.72, 2.95, .85), (3.62, -.62, 2.90, 1.15), (4.20, -.95, 3.05, .55)))]), PALE, on=n + "UpperFlipper", crease=1)
        cr.add(n + "Flipper", scabs(f, [((3.55 * sd, .55, .6), .42, .8)], 15 + sd, thick=.22), PALE, crease=1)

    # ---------------------------------------------------------------- icicles
    e = BODY.C[-1].astype(float); cr.add("Fluke", join([chunk(e + A(-.05, -.02, -.02), (.40, .34, .36), 12, 5), chunk(e + A(.26, .10, .22), (.24, .20, .22), 9, 6)]), PLATE, crease=1)
    c, M = K["fin"]; at = lambda x, z: c + M @ A(x, -.13 * abs(x) ** 1.7, z); cr.add("Fluke", join(icicle(at(x, z), l, .10, (0, 0), 4, i) for i, (x, z, l) in enumerate(((-2.0, 1.55, .75), (-1.6, 1.15, 1.15), (-1.15, .80, .60), (-.72, .55, .9), (.72, .55, .7), (1.2, .85, 1.0)))), CIC, crease=1)
    for part, zs in (("TailHigh", ((10.25, 168, .95), (10.45, 196, .70), (10.75, 176, 1.15))), ("TailLow", ((9.0, 150, .55), (9.2, 212, .75), (9.65, 160, .85), (9.55, 200, .6)))): cr.add(part, join(icicle(BODY.skin(so(z), g, -.04)[0], l, .12, (0, 0), 4, i) for i, (z, g, l) in enumerate(zs)), CIC, crease=1)
    cr.add("Jaw", join(icicle(JAWT.at(k)[0] + A(x, -.15, 0), l, .09, (0, 0), 4, i) for i, (k, x, l) in enumerate(((2.9, .18, .40), (2.6, -.24, .55), (3.05, -.08, .30)))), CIC, crease=1)
    cr.add("Glow_HeadCracks", join([vein(skull, p, d, n, .46, .085, i + 3, .5) for i, (p, d, n) in enumerate((((.62, 3.3, 2.45), (.45, 0, -1), 4), ((.62, 3.3, 2.45), (1, 0, .10), 3)))]), GLOW, on="Head", ball=False)
