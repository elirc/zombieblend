"""Snowmaul: a small stray that followed the show through the snow until a ball of it froze round every paw.  Each one is as heavy as its head, so it has learned to swing them."""
from kit import *
from icelib import *
from snowlib import *
import moves

HB = lambda p, c, half, ch=.10, R=None: (lambda q: np.maximum(np.maximum(q.max(1), (q[:, 0] + q[:, 1] + ch) * .707), np.maximum((q[:, 0] + q[:, 2] + ch) * .707, (q[:, 1] + q[:, 2] + ch) * .707)))(np.abs(local(p, c, R)) - np.asarray(half, F))      # box with cut corners
BALLS = dict(LeftFront=((-.86, 1.10), .78, 11, ((-.62, .78, .10), .150)), RightFront=((.86, 1.10), .78, 23, None), LeftHind=((-.84, -1.32), .74, 37, None), RightHind=((.84, -1.32), .73, 41, None))


def skeleton():
    """A thin body slung between four weights: the legs spread outwards to go round them."""
    r = quadruped(shoulder=2.92, length=1.0, width=.9, leg=.80, hip=1.0, head=1.2, stance="dog")
    for n in ("Left", "Right"): r.drop(n + "FrontUpper"); r.drop(n + "HindUpper")
    r.move("Root", at=(0, .25, 2.46)); r.j["Root"]["r"] = .30; r.move("Spine", at=(0, -.22, 2.50)); r.j["Spine"]["r"] = .30; r.move("Neck", at=(0, 1.02, 2.58)); r.j["Neck"]["r"] = .30; r.move("Head", at=(0, 1.46, 2.80)); r.j["Head"]["r"] = .26; r.move("Jaw", at=(0, 1.46 + .18 * U, 2.80 - .20 * U)); r.j["Jaw"]["r"] = .12; r.move("Tail", at=(0, -1.52, 2.56)); r.j["Tail"]["r"] = .12; r.limit("Neck", x=(-65, 80))
    wide = (dict(x=(-110, 110), y=(-70, 70), z=(-95, 95)), dict(x=(-140, 140), y=(-10, 10), z=(-10, 10)), dict(x=(-110, 110), y=(-90, 90), z=(-100, 100)))
    for s, n in ((-1, "Left"), (1, "Right")):
        ph = 0.0 if s < 0 else .5; f, h = BALLS[n + "Front"][0], BALLS[n + "Hind"][0]
        add_leg(r, n + "Front", "Root", (s * .36, .86, 2.40), (s * .66, .50, 1.82), (f[0], f[1] - .02, 1.06), (.21, .16, .13), .30, "Paw", phase=(ph + .12) % 1, hinge=(1, 0, 0), limits=wide)
        add_leg(r, n + "Hind", "Spine", (s * .32, -1.02, 2.38), (s * .62, -.64, 1.80), (h[0], h[1] + .02, 1.02), (.22, .16, .12), .30, "Paw", phase=ph, hinge=(1, 0, 0), limits=wide)
    for s, n in ((-1, "Left"), (1, "Right")): r.add(n + "Ear", "Head", E((0, 1.46, 2.80)) + E((s * .41, .05, .43)) * U, limits=dict(x=(-40, 40), y=(-30, 30), z=(-30, 30)), r=.08, dangle=dict(stiff=3.2, damp=.30, hang=0, max=22, clear=False))
    return r


U = 1.16


def make():
    rig = skeleton(); st = style("frost"); cr = Creature("Snowmaul", rig, st, size="S", clips=moves.CLIPS, asym="the snowball on its LEFT front paw is split open and shows violet ice; the other three have a string of pennants, a bent cage bar and a tent peg frozen into them; its right ear is folded over", hero=dict(clip="bite", t=1.30, yaw=-42, pitch=2, warm=(.94, .96, 1.0)))
    o = rig.at("Head"); at = lambda j: rig.at("Right" + j); D, B_, T_ = "#262238", "#565176", "#a4adcb"
    flow = (0, -1, -.35); fur = coat(flow, dark=D, base=B_, tip=T_, crust=.34, across=4.9, along=.80, wind=(0, .25, 1), tint="#6a4f9c"); leg = coat((0, 0, -1), dark=D, base=B_, tip=T_, crust=.20, across=7.0, along=1.2, wind=(0, .5, .8), low=(1.40, 1.85), tint="#6a4f9c"); tooth = icicle_ice("#7fb4d3", "#f4fcff"); TP = dict(dark=D, base=B_, tip=T_, tint="#6a4f9c"); shag = lambda f, a=.075, s=0, fl=flow: lambda P: f(P) - ruffle(P, fl, a, 4.9, .80, seed=s)

    # ---- the four weights
    balls = {n: Snowball(c, r, sd, rig.at(n + "Lower"), sp) for n, (c, r, sd, sp) in BALLS.items()}
    for n, b in balls.items(): cr.add(n + "Paw", b, packed(b, seed=b.seed), detail=1.25, crease=30)
    bed, xs = core(balls["LeftFront"]); cr.add("Glow_Heart", bed, crystal(6, "#a878f0", "#5a28c4", "#2a0f78"), on="LeftFrontPaw", crease=20); cr.add("Glow_Heart", xs, crystal(seed=4), on="LeftFrontPaw", crease=20, weak=True, note="the violet ice in the split snowball on its left front paw; it comes up into plain view every time the paw is lifted")
    b = balls["RightFront"]; cord, flags = bunting(b, ((-.45, .35, .80), (-.05, .78, .62), (.45, .80, .38), (.86, .46, .14), (.96, -.10, -.20), (.70, -.55, -.48)), ((.13, "#8c3f4c", .42, .17), (.30, "#a88b52", .48, .17), (.47, "#5148a0", .50, .17), (.63, "#8c3f4c", .46, .17), (.79, "#a88b52", .24, .15)), per=3); cr.add("RightFrontPaw", cord, "rope")
    for m, col in flags: cr.add("RightFrontPaw", m, frozen_cloth(col), crease=40)
    b = balls["LeftHind"]; c = E(b.c); cr.add("LeftHindPaw", mesh.sweep([c + E(q) * b.r for q in ((.10, .70, -.30), (-.62, -.30, .50), (-1.00, -.84, .92), (-1.02, -1.10, 1.24), (-.90, -1.26, 1.38))], .066, 6), rust(seed=5, frost=.5));
    b = balls["RightHind"]; c = E(b.c); a = c + E((.45, -.50, .62)) * b.r; e = c + E((.80, -1.02, 1.28)) * b.r; cr.add("RightHindPaw", mesh.rod(a, e, .085, .10, 6), ("wood", {})); cr.add("RightHindPaw", mesh.ring(a * .32 + e * .68, .13, .032, axis=nrm(e - a), n=8, m=4), rust(seed=2))

    # ---- a scrap of a body: where the locks would point straight at you they hang down instead
    down = lambda y0, y1: ((0, -.15, -1), lambda P: step(y0, y1, P[:, 1])); tf, th_, tb = down(.98, 1.16), down(1.20, 1.00), down(-1.36, -1.52); CK = dict(dark=D, base=B_, tip=T_, crust=.34, across=4.9, along=.80, wind=(0, .25, 1), tint="#6a4f9c")
    chest = lambda P: smin(curve(P, [v(0, 1.22, 2.54), v(0, .62, 2.46), v(0, .05, 2.54), v(0, -.35, 2.56)], [.36, .455, .385, .33], 4), ellipsoid(sym(P), v(.24, .72, 2.36), (.22, .42, .40), rot(8, 0, 10)), .08)
    hips = lambda P: smin(curve(P, [v(0, .10, 2.55), v(0, -.45, 2.56), v(0, -1.05, 2.46), v(0, -1.45, 2.42)], [.32, .34, .36, .24], 4), ellipsoid(sym(P), v(.20, -1.05, 2.32), (.22, .38, .36), rot(-10, 0, 0)), .08)
    hang = lambda f, a, sd, tn: lambda P: f(P) - ruffle(P, flow, a, 4.9, .80, seed=sd, turn=tn)
    cr.add("Chest", hang(chest, .075, 1, tf), coat(flow, seed=1, turn=tf, **CK), detail=1.0); cr.add("Hips", hang(hips, .075, 2, tb), coat(flow, seed=2, turn=tb, **CK), detail=.9)
    neck = lambda P: curve(P, [rig.at("Neck") + v(0, -.12, 0), rig.at("Neck") * .4 + rig.at("Head") * .6, rig.at("Head") + v(0, .12, .06)], [.36, .36, .33], 3); cr.add("Neck", shag(neck, .07, 3), fur, detail=.7)
    T = {k: Tufts() for k in ("Chest", "Hips", "Neck", "Head")}; g = np.random.default_rng(5)
    for i, y in enumerate(np.linspace(1.08, -.10, 7)): T["Chest"].crowd(chest, (g.uniform(-.09, .09), y, 3.1), (g.uniform(-.25, .25), -.75, .95), .46 + .10 * math.sin(i * 2.1), .085, seed=i, lift=.10)
    for i, y in enumerate(np.linspace(-.35, -1.30, 5)): T["Hips"].crowd(hips, (g.uniform(-.09, .09), y, 3.1), (g.uniform(-.25, .25), -.85, .80), .40 + .08 * math.sin(i * 1.7), .080, seed=i + 20, lift=.10)
    for s in (-1, 1):
        for i, (y, z) in enumerate(((.95, 2.62), (.55, 2.30), (.20, 2.52), (.62, 2.70), (-.05, 2.28))): T["Chest"].crowd(chest, (s * .6, y, z), (s * .35, -1, -.55), .40, .085, seed=i + 40 + s, lift=.20)
        for i, (y, z) in enumerate(((-.50, 2.45), (-1.20, 2.55), (-.95, 2.20), (-1.42, 2.30))): T["Hips"].crowd(hips, (s * .6, y, z), (s * .35, -1, -.55), .38, .085, seed=i + 60 + s, lift=.20)
        for i, (y, z) in enumerate(((1.12, 2.86), (1.18, 2.52), (1.02, 2.30))): T["Neck"].crowd(neck, (s * .5, y, z), (s * .55, -1, -.10), .46, .10, seed=i + 80 + s, lift=.25)
    for i, y in enumerate((.88, .30, -.12)): T["Chest"].crowd(chest, (.06 * (-1) ** i, y, 1.8), (.1 * (-1) ** i, -.5, -1), .34, .085, seed=i + 90, lift=.10)
    for n in ("Chest", "Hips", "Neck"): cr.add(n, T[n].mesh(), tuft_paint(T[n], seed=3, frosty=.75, **TP))
    for n, f, q in (("Chest", chest, ((.10, .62, .30), (-.12, .42, .42), (.02, .08, .34))), ("Hips", hips, ((-.06, -.42, .40), (.10, -.72, .28)))):      # icicles under the belly
        m = None
        for i, (x, y, L) in enumerate(q): p = E(snap(f, (x, y, 1.9))); k = mesh.shard(p + (0, 0, .07), p + (0, -.03, -L), .055, 4, i); m = k if m is None else m + k
        cr.add(n, m, tooth, crease=24)

    # ---- thin legs that go down into the snow
    P1, P2, P3 = at("FrontUpper"), at("FrontLower"), at("FrontPaw"); Q1, Q2, Q3 = at("HindUpper"), at("HindLower"), at("HindPaw")
    legs = dict(FrontUpper=lambda P: curve(P, [P1 + v(-.03, .02, .08), P1 * .5 + P2 * .5, P2], [.245, .205, .160], 3), FrontLower=lambda P: curve(P, [P2, P2 * .5 + P3 * .5, P3], [.158, .138, .150], 3), HindUpper=lambda P: curve(P, [Q1 + v(-.03, 0, .06), Q1 * .5 + Q2 * .5 + v(0, .02, 0), Q2], [.270, .235, .160], 3), HindLower=lambda P: curve(P, [Q2, Q2 * .5 + Q3 * .5, Q3], [.158, .130, .145], 3))
    for p in legs: cr.pair("*" + p, shag(legs[p], .035, 4, (0, 0, -1)), leg, detail=.7)
    for p, j, k, L in (("FrontUpper", P2, .17, .34), ("HindUpper", Q2, .17, .34), ("FrontLower", P2 * .45 + P3 * .55, .14, .26), ("HindLower", Q2 * .45 + Q3 * .55, .13, .26)):
        t = Tufts()
        for i in range(5): w = 2 * math.pi * (i + .3) / 5; t.crowd(legs[p], E(j) + (math.sin(w) * k, math.cos(w) * k, .10), (math.sin(w) * .4, math.cos(w) * .4 - .2, -1), L, .070, seed=i, lift=.22)
        cr.pair("*" + p, t.mesh(), tuft_paint(t, seed=3, frosty=.7, **TP))

    # ---- head: blunt as a brick
    def head(P):
        p = (P - o) / U; q = sym(p); w = np.interp(p[:, 1], [.30, .80, 1.36], [.39, .42, .47]).astype(F); a, h = np.abs(p[:, 0]) - w, np.abs(p[:, 2] - .035) - .265; m = np.maximum(np.maximum(np.maximum(a, h), (a + h + .13) * .707), np.maximum(np.maximum(p[:, 1] - 1.36, .1 - p[:, 1]), (p[:, 1] - 1.36 + a + .10) * .707)); m = np.maximum(m, (p[:, 1] - 1.36 + p[:, 2] - .30 + .10) * .707)
        d = smin(ellipsoid(p, (0, .14, .15), (.60, .50, .47)), m, .07); d = smin(d, ellipsoid(q, (.44, .26, -.06), (.20, .30, .24)), .08); d = sub(d, ellipsoid(q, (.315, .64, .325), (.17, .20, .135), rot(0, 0, 20)), .03); d = smin(d, HB(q, (.27, 1.13, -.115), (.225, .225, .145), .10, rot(0, 0, -4)), .045); d = sub(d, capsule(p, (0, 1.44, .10), (0, 1.44, -.26), .055), .03); d = smin(d, HB(q, (.29, .56, .475), (.27, .165, .080), .07, rot(-14, 17, 12)), .04)
        d = d - .030 * np.sin(p[:, 1] * 34 + 5 * np.abs(p[:, 0])) * step(.74, .82, p[:, 1]) * step(1.20, 1.10, p[:, 1]) * step(.16, .28, p[:, 2]); d = d - ruffle(P, flow, .060, 4.9, .80, seed=9, turn=th_) / U * step(.70, .40, p[:, 1]) * step(.0, .22, np.abs(p[:, 0]) + step(.5, .3, p[:, 1])); return smax(d, -.215 - .045 * step(.62, .95, np.abs(p[:, 0]) / .44) * step(.8, 1.1, p[:, 1]) - p[:, 2], .02) * U
    nose = lambda P: HB((P - o) / U, (0, 1.38, .205), (.205, .095, .135), .10) * U; cr.add("Head", nose, ("plain", dict(base="#15131f", var=.4)), detail=.35, ball=False)
    face_ = coat(flow, seed=9, turn=th_, **dict(CK, crust=.24))
    def face(P, N, c):
        p = (P - o) / U; col = face_(P, N, c); st_ = stretched(P, (0, .45, -.9), 6.0, 1.1, 8, 2); m = step(.62, .98, p[:, 1] + .30 * (st_ - .5) - .25 * step(.0, .3, p[:, 2])); ice = mix(fillcol(P, "#7fa3cb"), hx("#eaf4fb"), step(.30, .62, .5 * st_ + .3 * fbm(P, 2.6, 3, 2) + .25 * N[:, 2])); fine = stretched(P, (.05, .45, -.9), 8.5, 1.0, 12, 1); ice = mix(ice, hx("#f8fdff"), step(.56, .70, fine) * .75); ice = mix(ice, hx("#4a6fa6"), step(.36, .24, fine) * .55); cg = cells(P + .10 * noise(P, 4, 31)[:, None], 1.9, 6)[1]; ice = mix(ice, hx("#ffffff"), step(.05, .02, cg) * .8 * step(-.24, -.20, p[:, 2])); ice = mix(ice, hx("#3f5a8c"), .7 * (1 - c["ao"]) + .3 * c["cav"]); col = mix(col, ice, m)
        q = (sym(p) - v(.315, .66, .325)) / v(.21, .24, .19); return mix(col, hx("#0f0c1e"), step(1.2, .70, length(q)) * .95)
    cr.add("Head", head, face, detail=1.9, crease=34)
    def jaw(P): p = (P - o) / U; w = np.interp(p[:, 1], [.1, .7, 1.45], [.30, .37, .43]).astype(F); mid = np.interp(p[:, 1], [.0, .5, 1.1, 1.46], [-.33, -.415, -.470, -.455]).astype(F); hh = np.interp(p[:, 1], [.0, .5, 1.46], [.085, .115, .140]).astype(F); a, h = np.abs(p[:, 0]) - w, np.abs(p[:, 2] - mid) - hh; m = np.maximum(np.maximum(a, h), (a + h + .09) * .707); m = np.maximum(m, np.maximum(np.maximum(p[:, 1] - 1.46, .10 - p[:, 1]), (p[:, 1] - 1.46 + a + .12) * .707)); return smin(m, ellipsoid(p, (0, .22, -.27), (.34, .24, .16)), .05) * U
    cr.add("Jaw", jaw, face, detail=1.0, crease=34)
    up, lo = [], []; k = np.random.default_rng(8)
    for s in (-1, 1):
        for y, L, w in ((.50, .15, .9), (.66, .24, 1), (.82, .17, .9), (.97, .29, 1.05), (1.12, .20, .95), (1.27, .40, 1.3)): x = np.interp(y, [.30, .80, 1.36], [.39, .42, .47]) - (.11 if y > 1.2 else .070); up.append((o + v(s * x, y, -.13) * U, o + v(s * (x + k.uniform(-.01, .04) + (.07 if y > 1.2 else .015)), y + k.uniform(-.04, .03), -.215 - L) * U, .052 * U * w, .046 * U))
        for y, L, w in ((.58, .16, .9), (.76, .24, 1), (.93, .17, .9), (1.09, .25, 1), (1.40, .44, 1.35)): x = np.interp(y, [.1, .7, 1.45], [.30, .37, .43]) - (.13 if y > 1.3 else .080); lo.append((o + v(s * x, y - (.07 if y > 1.3 else 0), -.42) * U, o + v(s * (x + k.uniform(-.01, .05) + (.10 if y > 1.3 else .02)), y + k.uniform(-.03, .03), -.35 + L) * U, .048 * U * w, .044 * U))
    for x, L in ((-.29, .22), (-.15, .31), (-.02, .20), (.12, .33), (.27, .19)): up.append((o + v(x, 1.27, -.13) * U, o + v(x * 1.05, 1.34, -.215 - L) * U, .050 * U, .044 * U))
    for x, L in ((-.21, .24), (-.07, .32), (.06, .21), (.20, .29)): lo.append((o + v(x, 1.325, -.42) * U, o + v(x * 1.05, 1.42, -.35 + L) * U, .046 * U, .042 * U))
    cr.add("Head", mesh.teeth(up), tooth); cr.add("Jaw", mesh.teeth(lo), tooth)
    ch = None
    for i, (x, y, L) in enumerate(((-.26, 1.24, .20), (-.07, 1.34, .34), (.12, 1.28, .24), (.28, 1.12, .17), (-.30, .92, .15))): m = mesh.shard(o + v(x, y, -.56) * U, o + v(x * 1.05, y - .04, -.60 - L) * U, .062 * U, 4, i); ch = m if ch is None else ch + m
    cr.add("Jaw", ch, tooth, crease=24)                                                  # a beard that dripped and froze
    th = T["Head"]
    for s in (-1, 1):
        for i, (x, y, z, L) in enumerate(((.62, .10, .05, .44), (.62, .20, -.16, .40), (.56, -.08, .28, .42), (.46, -.18, .48, .36))): th.crowd(head, o + v(s * x, y, z) * U, (s * .55, -1, -.30), L * U, .100 * U, seed=i + 7 + s, lift=.24)
        for i, (x, y, L) in enumerate(((.46, .58, .30), (.32, .66, .26), (.17, .70, .20))): th.crowd(head, o + v(s * x, y, .52) * U, (s * .55, .75, .20 - .1 * i), L * U, .070 * U, seed=i + 17 + s, lift=.22)       # brows
    for i, (x, y) in enumerate(((.06, .12), (-.10, -.04), (.10, -.20))): th.crowd(head, o + v(x, y, .7) * U, (x, -.6, 1), .34 * U, .075 * U, seed=i + 30, lift=.1)
    cr.add("Head", th.mesh(), tuft_paint(th, seed=2, frosty=.8, **TP))
    eye = [o + v(s * .325, .615, .300) * U for s in (-1, 1)]; cr.add("Glow_Eyes", sum((mesh.ball(p, .118 * U, 8, 5) for p in eye), None), "#c08cff", on="Head"); LO, RO = (orb(p + v(s * .02, .08, 0), (s * .30, .95, 0), .165) for p, s in zip(eye, (-1, 1))); ep = lambda P, N, c: np.where(P[:, :1] < 0, LO(P, N, c), RO(P, N, c)); ep.lit = 1.0; cr.pieces["Glow_Eyes"].groups[0].layers = [(None, ep)]

    # ---- ears: one torn to ribbons, one folded over
    j = rig.at("LeftEar"); q = [E(j) + E(x) for x in ((.05, .11, -.12), (-.05, .06, .10), (-.14, -.02, .30), (-.17, -.08, .36), (-.24, -.12, .56), (-.27, -.13, .62), (-.38, -.19, .92))]; m, d, n = rag_ear(q, (-.30, .95, .15), ((.25, .24, .15), (.33, .30, .22), (.31, .29, .20), (.15, .28, .16), (.24, .22, .14), (.21, .09, .10), (.02, .025, .01))); cr.add("LeftEar", m, torn_paint(q[0], d, n, 1.05, fur), crease=30)
    j = rig.at("RightEar"); q = [E(j) + E(x) for x in ((-.05, .11, -.12), (.06, .06, .10), (.16, .0, .30), (.27, .04, .41), (.38, .19, .36), (.41, .23, .30), (.50, .36, .02))]; m, d, n = rag_ear(q, (.30, .95, .15), ((.24, .25, .15), (.30, .33, .22), (.30, .31, .18), (.29, .28, .13), (.27, .25, .12), (.12, .23, .11), (.03, .03, .01))); cr.add("RightEar", m, torn_paint(q[0], d, n, .70, fur), crease=30)

    # ---- tail: a stump of frozen bristles that points at the sky
    j = rig.at("Tail"); tp = [j + v(0, .10, -.02), j + v(0, -.16, .10), j + v(.03, -.34, .34), j + v(.08, -.40, .62)]; tail = lambda P: curve(P, tp, [.15, .13, .10, .05], 3); cr.add("Tail", tail, fur, detail=.5); t = Tufts()
    for i in range(9): k = .25 + .085 * i; c = E(tp[1]) * (1 - k) + E(tp[3]) * k; w = i * 2.4; t.crowd(tail, c + (math.cos(w) * .12, math.sin(w) * .12, 0), (math.cos(w) * .75, math.sin(w) * .75 - .25, .9), .34, .065, seed=i, lift=.15)
    cr.add("Tail", t.mesh(), tuft_paint(t, seed=3, frosty=.85, **TP)); return cr.fill()
