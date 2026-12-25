"""Springjaw: a barrel on bandy wooden legs.  Its head hangs from a long coil spring that is folded up over the chest and shoots out straight when it bites."""
import math
from kit import *
from tinlib import *
import moves


def make():
    S = 5.2
    rig = quadruped(shoulder=S, length=.95, width=.62, leg=.58, hip=.80, head=1.1, stance="dog", tail=True)
    PN = moves.PN; Z = 1.30                                                                # the spring, chest -> head; size of the head
    TILT = -13; HR = rot(TILT, 0, 0); H = PN[4]; hp = lambda x, y, z: H + HR @ (v(x, y, z) * Z)
    J = dict(Root=(0, .70, 3.62), Spine=(0, -.92, 3.26), Neck=PN[0], Head=H, Jaw=hp(0, .72, -.04), Tail=(0, -2.86, 3.02))
    for n, p in J.items(): rig.move(n, at=p)
    for i in (2, 3, 4): rig.add("Neck%d" % i, "Neck" if i == 2 else "Neck%d" % (i - 1), PN[i - 1], limits=dict(x=(-80, 80), y=(-40, 40), z=(-35, 35)), r=.24)
    rig.j["Head"]["parent"] = "Neck4"; o = rig.order; [o.remove(n) for n in ("Neck2", "Neck3", "Neck4")]; k = o.index("Neck") + 1; o[k:k] = ["Neck2", "Neck3", "Neck4"]; rig.limit("Neck", x=(-88, 60)).limit("Head", x=(-75, 75))
    for s, n in ((-1, "Left"), (1, "Right")):
        for q, p in dict(FrontUpper=(.98, 1.08, 3.02), FrontLower=(1.30, .96, 1.74), FrontPaw=(1.24, 1.12, .60), HindUpper=(.56, -2.10, 2.66), HindLower=(.94, -1.62, 1.60), HindPaw=(.92, -2.42, .62)).items(): rig.move(n + q, at=(s * p[0], *p[1:]))
        rig.limit(n + "FrontPaw", x=(-145, 125), y=(-75, 75), z=(-85, 85)).limit(n + "HindPaw", y=(-75, 75), z=(-85, 85))
        rig.add(n + "Ear", "Head", hp(s * .50, .26, .42), limits=dict(x=(-60, 60), y=(-20, 20), z=(-60, 60)), r=.08, dangle=dict(stiff=1.5, damp=.20, hang=.55, max=50))
    for j, r in dict(Spine=.4, Neck=.24, Head=.24, Jaw=.2, Tail=.10).items(): rig.j[j]["r"] = r
    for j in o:
        if j.endswith(("Upper", "Lower", "Paw")): rig.j[j]["r"] = .18
    rig.j["Tail"]["dangle"] = dict(stiff=2.4, damp=.16, hang=0, max=40)
    rig.layers = [moves.spring]

    cr = Creature("Springjaw", rig, style("toybox"), asym="a stave is broken out of its RIGHT flank and the works glow through the gap", clips=moves.CLIPS, hero=dict(clip="bite", t=1.53, yaw=48, pitch=7))

    # ---- barrel
    B = Barrel((0, -1.22, 3.42), (0, 2.02, 3.88), [(0, 1.02), (.22, 1.38), (.50, 1.50), (.78, 1.38), (1, 1.10), (.995, .94), (.90, .90)], n=14, gap=1, deep=.20)

    def staves(P, N, col):
        t, j, u = B.polar(P); col = np.where((j % 2 == 0)[:, None], hx(CREAM), hx(BLUE)); col = col * (.90 + .2 * noise(np.stack([j * 3.7, j * 0, j * 0], 1).astype(F), 1.0, 3))[:, None]; col = mix(col, hx("#18130f"), .85 * step(.045, .025, np.minimum(u, 1 - u))); col = mix(col, hx(RED), step(.035, .025, np.abs(t - .5)))
        d = np.linalg.norm((P - B.a.astype(F)) - (t * B.L)[:, None] * B.d.astype(F), axis=1); k = np.maximum(step(.86, .88, t) * step(.99, .96, d), step(.02, .0, t)); x = P[:, 0] / .30; board = hx("#3b2414") * (.7 + .6 * noise(np.stack([np.floor(x), x * 0, x * 0], 1).astype(F), 1.0, 5))[:, None]
        return mix(col, mix(board, hx("#0c0806"), step(.09, .05, np.abs(x - np.round(x)))), k)
    cr.add("Chest", B.mesh(), painted(BLUE, staves, axis=B.d, seed=1, chip=.55), crease=20)
    raw = painted(CREAM, axis=B.d, seed=4, chip=.8); e0, e1 = B.edge(1), B.edge(2); w = lambda q: e0 + (e1 - e0) * q
    cr.add("Chest", B.patch([(e0, .05), (e1, .05), (e1, .30), (w(.70), .40), (w(.48), .29), (w(.22), .36), (e0, .26)], .03, .16), raw)
    cr.add("Chest", B.patch([(e0, .95), (e0, .74), (w(.30), .64), (w(.52), .73), (w(.78), .66), (e1, .77), (e1, .95)], .03, .16), raw)
    cr.add("Weak_Core", M.loft([[B.at(t, a, B.r(t) - q) for a, q in ((w(.04), .28), (w(.96), .28), (w(.96), .17), (w(.04), .17))] for t in (.20, .40, .62, .80)]), "glow", on="Chest")
    hoops = B.hoop(.13, .24) + B.hoop(.87, .24) + B.hoop(.30, .15); cr.add("Armor_Hoops", hoops, iron(seed=5, rusty=.8), on="Chest")

    cr.add("Chest", M.ball(PN[0] + v(0, .02, -.02), (.62, .34, .62), 9, 4, frame((0, 1, .2)) @ rot(90, 0, 0)), iron(seed=8, rusty=.7))            # socket the spring is bolted into

    # ---- rump
    cr.add("Hips", turned((0, -.70, 3.32), (0, -2.98, 2.86), [(0, .72), (.12, .88), (.32, .86), (.37, .72), (.43, .88), (.74, .84), (1, .30)], 11), painted(RED, seed=6, axis=(0, 1, .2)))

    wire = brass("#5f6567", green="#7a4425", dark="#101214", shine="#dfe8e8", sky="#98a2a4", floor="#55504c", age=.45, seed=7)
    # ---- neck: glowing bellows inside a steel spring
    for i in range(4):
        n = "Neck" if i == 0 else "Neck%d" % (i + 1); a, b = PN[i].astype(float), PN[i + 1].astype(float); d = (b - a) / np.linalg.norm(b - a); R0, R1 = .60 - .035 * i, .60 - .035 * (i + 1)
        cr.add(n, coil(a, b, R0, R1, .105, 2, per=9, start=90), wire, ball=False)
        cr.add(n, M.rod(a - d * .07, a + d * .07, R0 * .84, n=9), iron(seed=8), ball=False)
        core = M.lathe(a - d * .26, b + d * .26, [(0, .12), (.20, .37), (.5, .31), (.80, .37), (1, .12)], 8)

        def folds(P, N, c, a=a, d=d, L=np.linalg.norm(b - a)): t = (P - a.astype(F)) @ d.astype(F) / L * 4; k = np.abs(t - np.round(t)) * 2; return mix(mix(hx("#0a3f48") + 0 * P, hx("#25c4b6"), step(.25, .7, k)), hx("#c8fff4"), step(.78, 1.0, k))
        folds.lit = 1.0; cr.add("Glow_" + n, core, folds, on=n)

    # ---- head: two jaws on one wooden drum
    loc = lambda P: ((P - H) @ HR) / F(Z)                                                # head coordinates

    def muzzle(P, N, col):                                                               # a cream blaze down the nose, cream lips with a red line
        q = loc(P); x = np.abs(q[:, 0]); col = mix(col, hx(CREAM), step(.02, -.02, x - .10 - .10 * np.clip(q[:, 1] - 1.3, 0, 1)) * step(.3, .5, N[:, 2])); lip = .20 + .10 * step(1.5, 2.3, q[:, 1]); col = mix(col, hx(CREAM), step(.02, -.02, q[:, 2] - lip)); col = mix(col, hx(RED), step(.030, .016, np.abs(q[:, 2] - lip)))
        return studs(P, col, [H + HR @ (v(k * .52, 1.66 + .20 * i, .36 - .03 * i) * Z) for k in (-1, 1) for i in range(3)], .05, hx("#1a1512"))

    def drum(P, N, col): q = loc(P); d_ = np.hypot(q[:, 1] - .72, q[:, 2] - .02); col = mix(col, hx(CREAM), step(.045, .03, np.abs(d_ - .60)) * step(.5, .7, np.abs(q[:, 0]) / .62)); return mix(col, hx(CREAM), step(.07, .05, np.abs(np.abs(q[:, 0]) - .34)) * step(.68, .70, d_))
    blue, cream, red, drumred = painted(BLUE, muzzle, seed=9, axis=HR[:, 1], chip=.45), painted(CREAM, seed=10, axis=HR[:, 1]), painted(RED, seed=11), painted(RED, drum, seed=11, axis=(1, 0, 0))
    put = lambda m: m.at(H, HR, Z); bone = RECIPES["bone"](base="#e4d9ba", root="#7a5a34", seed=12)
    cr.add("Head", put(M.rod((-.62, .72, .02), (.62, .72, .02), .74, n=13, ch=.07)), drumred)
    cr.add("Head", put(M.rod((0, -.16, 0), (0, .3, 0), .42, n=9)), iron(seed=8))
    cr.add("Head", put(ybox([(.60, .10, .84, .56, .50, .12), (1.30, .06, .72, .58, .46, .14), (2.16, .04, .56, .50, .40, .14), (2.34, .12, .46, .38, .30, .12)])), blue)
    cr.add("Head", put(M.ball((0, 2.34, .46), (.26, .17, .18), 8, 3)), "dark")
    for s in (-1, 1):
        cr.add("Glow_Eyes", put(M.lathe((s * .36, 1.28, .70), (s * .40, 1.50, .74), [(0, .20), (.5, .17), (1, .07)], 10)), lens(put(M.Mesh([(s * .39, 1.45, .73)], np.zeros((0, 3), int), False)).V[0], HR @ v(s * .08, 1, .15), .24, slit=.16), on="Head")
        cr.add("Head", put(ybox([(-.25, -.08, .07, .34, .32, .05), (.27, -.05, .05, .37, .35, .04)]).at((s * .42, 1.30, .87), rot(-13, s * -20, s * 8))), iron(seed=13))
        cr.add("Head", put(pegs([((s * .46, y, .12), (s * .50, y + .02, -L), .10) for y, L in ((1.10, .20), (1.36, .28), (1.62, .20), (1.88, .36))] + [((s * .20, 2.22, .14), (s * .20, 2.28, -.20), .09)])), bone)
        cr.add("Head", put(coil((s * .62, .72, .02), (s * .92, .72, .02), .42, .42, .075, 1.25, per=12, m=4, start=0, side=(0, 1, 0))), wire)
        cr.add("Head", put(M.rod((s * .55, .72, .02), (s * 1.0, .72, .02), .18, n=7)), brass(seed=15))
    cr.add("Glow_Throat", put(M.box((0, 1.40, .02), (.92, .30, .22))), "glow", on="Head")
    jawm = ybox([(.50, -.52, .02, .50, .60, .12), (1.10, -.60, -.02, .54, .66, .12), (2.30, -.50, -.04, .52, .62, .14), (2.60, -.34, -.06, .40, .48, .12)])
    cr.add("Jaw", put(M.rod((-.50, .72, -.02), (.50, .72, -.02), .56, n=10)), iron(seed=16)); cr.add("Jaw", put(jawm), iron(seed=16))
    for s in (-1, 1):
        cr.add("Jaw", put(pegs([((s * .56, y, -.12), (s * .56, y, L), .10) for y, L in ((1.0, .18), (1.26, .24), (1.52, .20), (1.78, .28))] + [((s * .17, 2.52, -.14), (s * .17, 2.54, .22), .09)])), bone)
        cr.add("Jaw", put(M.lathe((s * .50, 2.30, -.14), (s * .59, 2.38, .56), [(0, .13), (.45, .11), (1, 0)], 7)), bone)
        n = "Right" if s > 0 else "Left"; 
        w = [((.46, .62), -.16, .34), ((.74, .74), -.22, .38), ((1.00, .46), -.34, .36), ((1.10, -.10), -.46, .26), ((1.08, -.62), -.40, .10)] if s > 0 else [((.46, .62), -.16, .34), ((.74, .74), -.22, .38), ((1.02, .44), -.32, .34), ((1.10, .02), -.36, .06)]      # hound's ears of thick leather; the left one is torn short
        ear = M.loft([[(s * x, y0, z), (s * x, y1, z), (s * (x + .02) - s * nx * .10, y1, z + .10 * nz), (s * (x + .02) - s * nx * .10, y0, z + .10 * nz)] for ((x, z), y0, y1), (nx, nz) in zip(w, ((.1, -1), (.4, -.9), (.95, -.3), (1, 0), (1, 0)))])
        cr.add(n + "Ear", put(ear), ("leather", dict(base="#6b4329", worn="#b08657"))); cr.add(n + "Ear", put(M.lathe((s * .49, .31, .30), (s * .55, .08, .84), [(0, .13), (.85, .13), (1, .05)], 6)), brass(seed=20))

    # ---- tail: a wooden knob on a spring
    ta, tb = np.array([0, -2.80, 3.0]), np.array([0, -3.42, 3.86]); cr.add("Tail", coil(ta, tb, .18, .12, .055, 3, per=6, m=3), wire); cr.add("Tail", M.ball(tb + (0, -.06, .10), .25, 8, 4), red); cr.add("Tail", M.rod((0, -2.66, 2.80), (0, -2.98, 3.18), .21, n=7), iron(seed=8))

    # ---- legs: turned like chair legs
    legs = painted(RED, seed=18, axis=(0, 0, 1)); pale = painted(CREAM, seed=19, axis=(0, 0, 1)); jp = lambda n: rig.at("Right" + n)
    for e in ("Front", "Hind"):
        a, b, c = (jp(e + q).astype(float) for q in ("Upper", "Lower", "Paw")); f = 1.0 if e == "Front" else .92; d1, d2 = b - a, c - b

        def band(p, q, base, colour, at, half, sd):                                      # painted ring round a turned leg
            u = (q - p) / np.linalg.norm(q - p); L = float(np.linalg.norm(q - p)); f_ = lambda P, N, col: mix(col, hx(colour), step(half + .02, half, np.abs((P - p.astype(F)) @ u.astype(F) - at * L))); return painted(base, f_, seed=sd, axis=(0, 0, 1))
        cr.pair("*%sUpper" % e, turned(a - d1 * .22 + (.06, 0, 0), b + d1 * .12, [(0, .30 * f), (.18, .54 * f), (.44, .52 * f), (.62, .32 * f), (.72, .45 * f), (.84, .28 * f), (1, .26 * f)], 8), band(a, b, RED, CREAM, .66, .10, 18))
        cr.pair("*%sLower" % e, turned(b - d2 * .20, c + d2 * .16, [(0, .22 * f), (.16, .40 * f), (.34, .34 * f), (.46, .23 * f), (.72, .27 * f), (.84, .41 * f), (1, .28 * f)], 8), band(b, c, CREAM, BLUE, .78, .11, 19))
        y, x = c[1], c[0]; cr.pair("*%sPaw" % e, ybox([(y - .44, 0, .44, .28, .20, .08), (y, 0, .86, .40, .26, .10), (y + .56, 0, .56, .45, .32, .10), (y + .80, 0, .38, .42, .30, .10)]).at((x, 0, 0)), legs)
        for q in (-.29, 0, .29): cr.pair("*%sPaw" % e, M.box((x + q * 1.05, y + .92, .19), (.27, .42, .38), ch=0, taper=.72), pale); cr.pair("*%sPaw" % e, M.spike((x + q * 1.1, y + 1.06, .14), (x + q * 1.16, y + 1.42, .02), .085, 4), "claw")
    for n, k in dict(Head=1.45, Jaw=1.1, Chest=1.25, Armor_Hoops=.75, Hips=.9, Tail=.45, Glow_Neck=.4, Glow_Neck2=.4, Glow_Neck3=.4, Glow_Neck4=.4, Neck=.5, Neck2=.5, Neck3=.5, Neck4=.5, RightFrontPaw=.85, RightHindPaw=.85, RightHindUpper=.85, RightHindLower=.9).items(): cr.pieces[n].uv = k
    return cr
