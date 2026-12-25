"""Handshadow: two enormous hands of black paper held up over a tiny body.  The body is a lamp: a folded lantern with one round light, on a bellows, on thin wading legs.
Four flat cut-outs ride on striped sticks at its fingertips: a horse and a raven on the right hand, a wolf and a moth on the left.
Two shutters half cover the light like heavy eyelids.  When it is staggered they fly open and the bare lamp is its weak spot."""
from kit import *
from paperlib import *
import puppets, acts

X, Y, Z = A(1, 0, 0), A(0, 1, 0), A(0, 0, 1)
M_ = lambda p, s: np.asarray(p, float) * [s, 1, 1]

# ---------------------------------------------------------------- places (x > 0 is its right; the right side is written, the left is its mirror)
HIP, KNEE, ANK = A(.50, -.10, 5.95), A(1.12, -1.22, 3.45), A(1.02, .02, .66)
SH, EL, WR = A(.92, -.22, 7.22), A(3.05, -1.35, 6.20), A(2.40, -.20, 9.20)
UP, NR = unit(A(.05, .04, 1)), unit(A(-.10, 1, -.04))                                    # along the hand, and out of the palm
NR = unit(NR - UP * (NR @ UP)); SD = np.cross(UP, NR) * -1; SD = SD if SD[0] > 0 else -SD                                                    # towards the little finger
DIG = dict(Index=(A(1.52, .02, 11.32), A(-.17, .10, 1), 1.22, 1.05, .29), Middle=(A(2.20, .05, 11.58), A(0, .10, 1), 1.26, 1.05, .30), Ring=(A(2.88, .02, 11.42), A(.15, .10, 1), 1.18, 1.02, .29), Pinky=(A(3.48, -.05, 10.98), A(.36, .10, 1), .98, .86, .25), Thumb=(A(1.66, .18, 9.98), A(-.76, .30, .62), 1.02, .92, .31))
CURL = dict(Index=34, Middle=26, Ring=30, Pinky=34, Thumb=16)
LAMP, HINGE_U, HINGE_D = A(0, .62, 8.08), A(0, .80, 8.72), A(0, .80, 7.44)


def finger(n):
    """-> base, knuckle, tip, direction of both bones, width, the axis it bends about (Blender axes)"""
    b, d, l1, l2, w = DIG[n]; d = unit(d); ax = unit(np.cross(d, NR)); d2 = np.array(axis_rot(ax, CURL[n]), float) @ d; return b, b + d * l1, b + d * l1 + d2 * l2, d, d2, w, ax


HOLD = {}                                                                                # puppet -> (finger, side, where the stick is held, where it ends)
def sticks():
    for n, dg, s, o in (("RightHorse", "Index", 1, A(2.70, 3.10, 7.95)), ("RightRaven", "Pinky", 1, A(3.00, 3.05, 11.30)), ("LeftWolf", "Index", -1, A(-2.70, 3.10, 7.80)), ("LeftMoth", "Pinky", -1, A(-3.20, 3.05, 11.35))): t = finger(dg); HOLD[n] = (dg, s, M_(t[2] - t[4] * .16, s), o)
sticks()


def boards():
    """The drawing boards of the four cut-outs."""
    a = {n: q[2] for n, q in HOLD.items()}; o = {n: q[3] for n, q in HOLD.items()}; up = lambda n: unit(a[n] - o[n])
    return dict(RightHorse=puppets.Frame(o["RightHorse"] - up("RightHorse") * .30, up("RightHorse"), A(.88, .46, 0), .92), RightRaven=puppets.Frame(o["RightRaven"], A(0, -.12, 1), A(.90, .40, 0), .84),
                LeftWolf=puppets.Frame(o["LeftWolf"] - up("LeftWolf") * .30, up("LeftWolf"), A(-.88, .46, 0), .96), LeftMoth=puppets.Frame(o["LeftMoth"], A(0, -.20, 1), A(-.94, .34, 0), .86))


def build_rig():
    r = humanoid(height=13.0, legs=.45, hunch=.1, jaw=False, stance=1.0); free = dict(x=(-720, 720), y=(-720, 720), z=(-720, 720)); bend = dict(x=(-200, 200), y=(-120, 120), z=(-120, 120))
    r.move("Root", at=(0, -.08, 6.05)); r.move("Waist", at=(0, -.10, 6.52)); r.move("Neck", at=(0, -.06, 7.42)); r.j["Root"]["r"] = .55; r.j["Waist"]["r"] = .42; r.j["Neck"]["r"] = .36
    r.limit("Root", x=(-120, 95)); r.limit("Waist", x=(-110, 60), y=(-75, 75), z=(-45, 45)); r.limit("Neck", x=(-75, 75), y=(-85, 85), z=(-50, 50))
    for s, n in ((1, "Right"), (-1, "Left")):
        for j, p in (("UpperLeg", HIP), ("LowerLeg", KNEE), ("Foot", ANK), ("UpperArm", SH), ("LowerArm", EL), ("Hand", WR)): r.move(n + j, at=M_(p, s))
        for q in ("UpperArm", "LowerArm", "Hand"): r.limit(n + q, **free); r.j[n + q]["r"] = .3
        r.limit(n + "UpperLeg", x=(-125, 125), y=(-60, 60), z=(-60, 60)).limit(n + "LowerLeg", x=(-60, 160)).limit(n + "Foot", x=(-125, 125))
        for q in ("UpperLeg", "LowerLeg", "Foot"): r.j[n + q]["r"] = .3
        for d in DIG: b, k, *_ = finger(d); r.add(n + d + "1", n + "Hand", M_(b, s), limits=bend, r=.26); r.add(n + d + "2", n + d + "1", M_(k, s), limits=bend, r=.22)
    for l in r.legs: l["toe"] = 1.20; l["hinge"] = [1.0, 0, 0]
    r.add("TopLid", "Neck", HINGE_U + (.80, 0, 0), limits=dict(x=(-160, 160)), r=.16); r.add("LowLid", "Neck", HINGE_D - (.80, 0, 0), limits=dict(x=(-160, 160)), r=.16)
    for n, (d, s, a, o) in HOLD.items(): r.add(n, ("Right" if s > 0 else "Left") + d + "2", a, limits=free, r=.2)
    B = boards(); r.hubs = dict(RightRavenWing=B["RightRaven"].at(0, .06), LeftWolfJaw=B["LeftWolf"].at(.06, -.26))
    r.add("RightRavenWing", "RightRaven", r.hubs["RightRavenWing"], limits=free, r=.14); r.add("LeftWolfJaw", "LeftWolf", r.hubs["LeftWolfJaw"], limits=free, r=.14)
    for k, s in (("In", -1), ("Out", 1)): r.add("LeftMothWing" + k, "LeftMoth", B["LeftMoth"].at(.04 * s, .1, .05), limits=free, r=.12)
    r.add("Tail", "Waist", A(0, -.62, 6.98), limits=dict(x=(-80, 80), y=(-50, 50), z=(-50, 50)), r=.18, dangle=dict(stiff=1.0, damp=.26, hang=.5, max=50))
    return r, B


# ---------------------------------------------------------------- the model
def folder(cr):
    def put(part, m, paint, on=None, pair=False, w=.05, core=PALE, fold=.95, line=0.0, ball=False, **k):
        p = cr.paint(paint) if isinstance(paint, str) else folded(paint, m, w, core, fold, line, len(cr.pieces)); (cr.pair if pair else cr.add)(("*" + part if "*" not in part else part) if pair else part, m, p, on=on, crease=9, ball=ball, **k)
    return put


def frill(c, ax, r0, r1, drop, n, depth, teeth, thick=.05, seed=0, squash=1.0):
    """A torn paper ruff: a zigzag cone round the axis, its lower edge uneven."""
    B = np.asarray(frame(unit(np.asarray(ax, float))), float); c = np.asarray(c, float); m = 2 * n; rn = np.random.default_rng(seed).random(m); g = []
    def ring_at(r, h, z, o): return [c + B @ np.array([(r + (z if i % 2 else -z) + o) * cs(2 * pi * i / m), (r + (z if i % 2 else -z) + o) * sn(2 * pi * i / m) * squash, h * (1 - teeth * rn[i] * (1.0 if i % 2 else .55))]) for i in range(m)]
    g = [ring_at(r0, .0, depth * .4, 0), ring_at(r1, drop, depth, 0), ring_at(r1, drop, depth, thick), ring_at(r0, .0, depth * .4, thick)]; g[0] = [p for p in g[0]]; V = np.concatenate(g); T = []
    for k in range(4):
        for i in range(m): a, b, e, f = k * m + i, k * m + (i + 1) % m, ((k + 1) % 4) * m + (i + 1) % m, ((k + 1) % 4) * m + i; T += [(a, b, e), (a, e, f)]
    q = mesh.Mesh(V, T); vol = np.einsum("ij,ij->", q.V[q.T[:, 0]], np.cross(q.V[q.T[:, 1]], q.V[q.T[:, 2]])); return q if vol > 0 else mesh.Mesh(V, [t[::-1] for t in T])


def lamplight(col, reach=4.2, face=.05):
    """Op: whatever looks down or towards the lamp catches its red light, less and less further up."""
    def op(P, N, c): d = LAMP.astype(F) + np.array([0, .6, .4], F) - P; L = np.linalg.norm(d, axis=1); k = np.clip((d * N).sum(1) / np.maximum(L, .1) + .25, 0, 1); return np.clip(k * np.clip(1.25 - L / reach, 0, 1) * 1.5, 0, .85) * step(face - .2, face + .2, k), col
    return op


def make():
    rig, B = build_rig(); acts.setup(rig, dict(UP=UP, NR=NR, SD=SD, DIG=DIG, CURL=CURL, finger=finger, HOLD=HOLD, boards=B))
    st = style("ink", look=Look(ao=.40, cav=.12, edge=.05, top=.14, cool=(.95, .96, 1.0), steps=0, relief=.2), pal=dict(hot="#ffe9bd", mid="#ff5a2a", cool="#b01c10"))
    cr = Creature("Handshadow", rig, st, asym="its RIGHT hand holds the horse and the raven, its LEFT hand the wolf and the moth", clips=acts.make_clips(rig), k=1, hero=dict(clip="jaws", t=.47, yaw=4, pitch=2, attack="jaws"))
    put = folder(cr); INK = dict(core="#ddd5bf", fold=.85, w=.028)

    # ---- legs: thin struts of black card pinned at the joints, on the little stands of a toy theatre
    put("UpperLeg", limb([(HIP + (0, .04, .18), .16, .16), (HIP - (0, 0, .05), .24, .26), (HIP + (KNEE - HIP) * .30, .17, .20), (KNEE + (HIP - KNEE) * .12, .15, .17), (KNEE + (0, -.10, -.16), .13, .14)], Y, 4), printed(BLACK, brush(HIP + (0, .2, 0), KNEE + (0, .2, 0), .10, CREAM, .9, 3), seed=1), pair=True, **INK)
    put("LowerLeg", limb([(KNEE + (0, -.08, .20), .13, .13), (KNEE, .22, .24), (KNEE + (ANK - KNEE) * .35, .17, .20), (KNEE + (ANK - KNEE) * .80, .13, .15), (ANK - (0, 0, .10), .15, .16)], Y, 4), printed(BLACK, *[rule(KNEE + (ANK - KNEE) * q, ANK - KNEE, (0,), .15, CREAM) for q in (.46, .56, .66)], seed=2), pair=True, **INK)
    for i, x in enumerate((.24, -.24)): put("LowerLeg", rosette(KNEE + (x, 0, 0), X, .50, 8, .05, .045, .08), printed((RED, CREAM)[i], ring_(KNEE, Y, Z, .30, .08, (CREAM, RED)[i]), ring_(KNEE, Y, Z, .13, .1, BLACK, 1), seed=3 + i), pair=True, w=.03)
    put("LowerLeg", torn(KNEE + (.02, .20, .10) + A(-.22, 0, 0), KNEE + (.24, .20, .10), unit(A(0, .28, -1)), .95, 3, .5, .05, 4), printed(CREAM, bands(KNEE, X, .15, BLACK, .4), seed=6), pair=True, w=.03)
    ft = lambda x, y, z: A(1.02 + x, y, z)
    put("Foot", hull(ft(-.42, -.95, 0), ft(.42, -.95, 0), ft(-.52, 1.18, 0), ft(.52, 1.18, 0), ft(-.36, -.90, .20), ft(.36, -.90, .20), ft(-.44, 1.10, .22), ft(.44, 1.10, .22), ft(0, 1.62, .30)), printed(RED, bands((0, 0, 0), Y, .42, DEEP, .4), seed=7), pair=True, line=.04, w=.04)
    for s in (1, -1): put("Foot", card([ft(.07 * s, -.86, .16), ft(.07 * s, 1.30, .16), ft(.05 * s, .62, .62), ft(.07 * s, .26, 1.06), ft(.07 * s, -.22, 1.10), ft(.05 * s, -.52, .58)], .08), printed(CREAM, bands((0, 0, 0), A(0, .5, 1), .30, BLACK, .42), seed=8), pair=True, w=.035)

    # ---- the tiny body: a hinge, a camera bellows, a yoke for the arms
    put("LowerTorso", hull((-.62, .30, 6.40), (.62, .30, 6.40), (-.58, -.44, 6.44), (.58, -.44, 6.44), (-.78, .22, 5.86), (.78, .22, 5.86), (-.78, -.42, 5.86), (.78, -.42, 5.86), (-.40, .30, 5.52), (.40, .30, 5.52), (0, -.40, 5.44)), printed(BLACK, bands((0, 0, 0), X, .34, RED, .22), seed=9), **INK)
    for s in (1, -1): put("LowerTorso", rosette(M_(HIP + (.32, 0, 0), s), X, .40, 8, .05, .045, .08), printed(CREAM, ring_(M_(HIP, s), Y, Z, .24, .08, RED), ring_(HIP, Y, Z, .1, .1, BLACK, 1), seed=10), w=.03)
    put("LowerTorso", frill((0, -.08, 6.02), -Z, .74, 1.02, .95, 9, .07, .5, .05, 5, .74), printed(CREAM, rule((0, 0, 5.30), Z, (0, .20), .09, BLACK), half((0, 0, 5.94), Z, RED), rule((0, 0, 5.80), Z, (0,), .05, BLACK), seed=11), w=.035)
    put("UpperTorso", mesh.bellows(A(0, -.08, 6.36), A(0, -.08, 7.22), .62, .44, 4, 6), printed(CREAM, bands((0, 0, 6.38), Z, .215, RED, .5), seed=12), w=.03)
    put("UpperTorso", hull((-1.02, .02, 7.36), (1.02, .02, 7.36), (-1.02, -.46, 7.36), (1.02, -.46, 7.36), (-.70, .20, 7.50), (.70, .20, 7.50), (-1.12, .02, 7.08), (1.12, .02, 7.08), (-1.12, -.46, 7.08), (1.12, -.46, 7.08), (0, .30, 7.04), (0, -.56, 7.04)), printed(BLACK, brush((-1, .2, 7.2), (1, .2, 7.3), .10, CREAM, .8, 5), seed=13), **INK)
    put("Tail", torn((-.52, -.60, 7.06), (.52, -.60, 7.06), unit(A(0, -.40, -1)), 3.7, 5, .45, .06, 7, (0, -.35, 0)), printed(CREAM, half((0, 0, 6.25), Z, RED), letters((-.5, 0, 5.2), X, Z, [(.35, .42), (-.05, .24), (-.62, .40)], BLACK, 7, x0=-.5, x1=.95), seed=14), w=.04)

    # ---- the lantern
    lamp(cr, put)

    # ---- thin arms, elbows low, and torn cuffs
    e = unit(WR - EL); a = unit(EL - SH)
    put("UpperArm", limb([(SH - a * .22, .14, .14), (SH + a * .02, .26, .26), (SH + a * .7, .17, .19), (EL - a * .3, .15, .17), (EL + a * .16, .14, .14)], Z, 4), printed(BLACK, brush(SH + (0, .2, 0), EL + (0, .2, 0), .10, CREAM, .9, 6), seed=15), pair=True, **INK)
    put("LowerArm", limb([(EL - e * .20, .14, .14), (EL, .22, .24), (EL + e * .9, .17, .19), (WR - e * .5, .20, .22), (WR + e * .12, .24, .24)], Y, 4), printed(BLACK, *[rule(EL + e * q, e, (0,), .17, CREAM) for q in (1.0, 1.32, 1.64)], seed=16), pair=True, **INK)
    for i, q in enumerate((.26, -.26)): put("LowerArm", rosette(EL + np.cross(e, X) * q, np.cross(e, X), .46, 8, .05, .045, .08), printed((CREAM, RED)[i], ring_(EL, e, X, .27, .08, (RED, CREAM)[i]), ring_(EL, e, X, .12, .1, BLACK, 1), seed=17 + i), pair=True, w=.03)
    put("LowerArm", frill(WR + e * .02, -e, .40, .92, 1.30, 9, .09, .55, .05, 9), printed(CREAM, bands(WR, X, .30, BLACK, .38), seed=19), pair=True, w=.04)
    put("LowerArm", frill(WR + e * .10, -e, .36, .70, .78, 8, .07, .5, .05, 4), printed(RED, bands(WR, e, .30, DEEP, .3), seed=20), pair=True, w=.04)

    # ---- the hands
    hands(put)

    # ---- the cut-outs on their sticks
    a = {n: q[2] for n, q in HOLD.items()}; H = rig.hubs
    puppets.horse(put, "RightHorse", B["RightHorse"], a["RightHorse"]); puppets.raven(put, "RightRaven", "RightRavenWing", B["RightRaven"], H["RightRavenWing"], a["RightRaven"])
    puppets.wolf(put, "LeftWolf", "LeftWolfJaw", B["LeftWolf"], H["LeftWolfJaw"], a["LeftWolf"]); puppets.moth(put, "LeftMoth", ("LeftMothWingOut", "LeftMothWingIn"), B["LeftMoth"], a["LeftMoth"])
    pins(put, SOOT, (rig.at("Neck"), .40, "Head", "UpperTorso"), (rig.at("Waist"), .42, "LowerTorso", "UpperTorso"), (rig.at("TopLid"), .25, "Head", "TopLid"), (rig.at("LowLid"), .25, "Head", "LowLid"), (rig.at("Tail"), .27, "UpperTorso", "Tail"), (H["RightRavenWing"], .24, "RightRaven", "RightRavenWing"), (H["LeftWolfJaw"], .24, "LeftWolf", "LeftWolfJaw"),
         *[(M_(DIG[d][0], s_), .29, n_ + "Hand", n_ + d + "1") for s_, n_ in ((1, "Right"), (-1, "Left")) for d in DIG], *[(rig.at("LeftMothWing" + k), .22, "LeftMoth", "LeftMothWing" + k) for k in ("In", "Out")], *[(q[2], .235, ("Right" if q[1] > 0 else "Left") + q[0] + "2", n) for n, q in HOLD.items()],
         *[q for s, n in ((1, "Right"), (-1, "Left")) for q in ((M_(HIP, s), .36, "LowerTorso", n + "UpperLeg"), (M_(KNEE, s), .34, n + "UpperLeg", n + "LowerLeg"), (M_(ANK, s), .27, n + "LowerLeg", n + "Foot"), (M_(SH, s), .36, "UpperTorso", n + "UpperArm"), (M_(EL, s), .34, n + "UpperArm", n + "LowerArm"), (M_(WR, s), .38, n + "LowerArm", n + "Hand"))])
    cr.touch("TopLid", "LowLid", "Head"); cr.touch("LeftMothWingIn", "LeftMothWingOut", "LeftMoth")
    return cr


def lamp(cr, put):
    """A lantern folded from black card: the light in front, slots at its sides, a pitched roof with a few torn strips standing up."""
    y0, y1 = -.86, .52
    put("Head", hull((-.62, y1, 7.52), (.62, y1, 7.52), (-.80, y1, 7.80), (.80, y1, 7.80), (-.80, y1, 8.46), (.80, y1, 8.46), (-.52, y1, 8.80), (.52, y1, 8.80), (-.50, y0, 7.58), (.50, y0, 7.58), (-.64, y0, 7.84), (.64, y0, 7.84), (-.64, y0, 8.40), (.64, y0, 8.40), (-.42, y0, 8.68), (.42, y0, 8.68), (0, -.14, 7.22)), printed(BLACK, brush((-.4, -.6, 8.9), (.5, .3, 8.8), .16, CREAM, .9, 8), seed=30), core="#ddd5bf", w=.035)
    put("Head", mesh.sheet([[(-.86, -.98, 8.50), (0, -1.08, 9.14), (.86, -.98, 8.50)], [(-.98, .74, 8.60), (0, .92, 9.34), (.98, .74, 8.60)]], .09), flip_side(-Z, printed(RED, bands((0, 0, 0), Y, .36, DEEP, .3), seed=31), stock(CREAM, 32), .1), line=.05)
    for i, (x, y, h, l) in enumerate(((-.16, -.5, .75, -.30), (.10, -.2, .95, .06), (.02, .15, .70, .34))): put("Head", mesh.sheet([[(x - .13, y, 9.02), (x + .13, y, 9.02)], [(x - .15 + l * .4, y - .18, 9.02 + h * .6), (x + .13 + l * .4, y - .18, 9.02 + h * .62)], [(x + l - .03, y - .52, 9.02 + h), (x + l + .05, y - .52, 9.02 + h * .92)]], .055), printed((BLACK, CREAM, RED)[i], seed=33 + i), w=.03)
    ruff = rosette(LAMP + (0, -.02, 0), Y, 1.18, 15, .09, .045, .60); put("Armor_Ruff", ruff, printed(CREAM, ring_(LAMP, X, Z, 1.04, .12, RED), ring_(LAMP, X, Z, .74, .07, BLACK), seed=36), on="Head", w=.03)
    put("Head", mesh.lathe(LAMP - (0, .34, 0), LAMP + (0, .10, 0), [(0, .74), (1, .70)], 12), stock(BLACK, 37), w=.03)
    cr.add("Weak_Lamp", mesh.lathe(LAMP - (0, .10, 0), LAMP + (0, .20, 0), [(0, .62), (.7, .62), (1, .50)], 14), lamp_print(), on="Head", crease=9, ball=False)
    for s in (1, -1):
        c = lambda P, s=s: None
        for i in range(3): z = 7.88 + .24 * i; put("Glow_Slots", card([A(s * .74, .22, z), A(s * .70, -.46, z + .02), A(s * .70, -.46, z + .13), A(s * .755, .22, z + .13)], .10), "glow", on="Head")
    # the shutters: folded lids, the upper one frowns
    top = mesh.sheet([[HINGE_U + (-.74, -.02, .02), HINGE_U + (0, .06, .06), HINGE_U + (.74, -.02, .02)], [HINGE_U + (-.76, .36, -.30), HINGE_U + (0, .50, -.36), HINGE_U + (.76, .36, -.30)], [HINGE_U + (-.60, .44, -.50), HINGE_U + (0, .58, -.80), HINGE_U + (.60, .44, -.50)]], [.08, .07, .05])
    low = mesh.sheet([[HINGE_D + (.74, -.02, -.02), HINGE_D + (0, .06, -.06), HINGE_D + (-.74, -.02, -.02)], [HINGE_D + (.72, .34, .20), HINGE_D + (0, .46, .20), HINGE_D + (-.72, .34, .20)], [HINGE_D + (.50, .40, .40), HINGE_D + (0, .54, .34), HINGE_D + (-.50, .40, .40)]], [.08, .07, .05])
    for n, m, sd in (("TopLid", top, 40), ("LowLid", low, 41)): put(n, m, printed(BLACK, brush((-.6, 1.2, HINGE_U[2] - .2), (.6, 1.3, HINGE_U[2] - .25), .09, CREAM, .8, 9), seed=sd), w=.035)
    for n, h in (("TopLid", HINGE_U), ("LowLid", HINGE_D)): put(n, mesh.rod(h + (-.82, 0, 0), h + (.82, 0, 0), .075, n=5), stock(RED, 42), w=.02)


def lamp_print():
    """The light: white-hot in the middle, then orange, then blood red, with two thin rings of the lens."""
    def paint(P, N, c): r = np.hypot(P[:, 0], P[:, 2] - LAMP[2].astype(F)); col = mix(Hx("#fff6d8") + 0 * P, Hx("#ffb54a"), step(.10, .30, r)); col = mix(col, Hx("#ff4a22"), step(.28, .44, r)); col = mix(col, Hx("#a8160e"), step(.46, .60, r)); return mix(col, Hx("#5a0c08"), step(.018, .006, np.abs(r - .30)) * .55 + step(.022, .008, np.abs(r - .47)) * .8)
    return lit(paint)


def hands(put):
    """Folded and pasted black paper, as thick as papier mache: a palm like a shovel, five fingers of two bones each.  The lamp below lights the palms red."""
    p = lambda u, s, n: WR + UP * u + SD * s + NR * n; glow = lamplight(RED); INK = dict(core="#d9d0b8", fold=.85, w=.034)
    palm = hull(p(-.12, -.34, .22), p(-.12, .34, .22), p(-.12, -.34, -.24), p(-.12, .34, -.24), p(.50, -.92, .34), p(.55, .86, .30), p(.50, -.78, -.34), p(.55, .80, -.36), p(1.20, -1.10, .20), p(1.25, 1.20, .22), p(1.25, -1.00, -.38), p(1.30, 1.14, -.40), p(2.18, -1.12, .16), p(2.46, -.20, .20), p(2.30, .62, .18), p(1.86, 1.30, .12), p(2.16, -1.06, -.24), p(2.44, -.20, -.32), p(2.28, .60, -.30), p(1.84, 1.24, -.24), p(1.4, .1, -.52))
    put("Hand", palm, printed(BLACK, glow, brush(p(1.95, -.7, -.5), p(1.0, -.9, -.4), .07, CREAM, .95, 12), brush(p(2.05, -.35, -.5), p(1.75, -.45, -.4), .06, CREAM, .95, 13), brush(p(2.0, .45, -.5), p(.7, .75, -.4), .07, CREAM, .95, 14), seed=52), pair=True, **INK)
    put("Hand", hull(p(.42, -.66, .16), p(.50, -.96, -.20), p(.62, -.70, .52), p(1.05, -1.22, .34), p(1.10, -1.14, -.14), p(1.30, -.72, .40), p(.30, -.40, .40)), printed(BLACK, glow, seed=53), pair=True, **INK)               # ball of the thumb
    for i, (a0, a1, w0, col, ops) in enumerate((((.45, -.98), (1.78, 1.12), .27, CREAM, (bands(p(0, 0, 0), UP * .5 + SD, .27, BLACK, .42),)), ((1.05, -1.16), (.62, .98), .23, RED, (rule(p(.84, 0, 0), UP + SD * .2, (0,), .06, CREAM),)), ((2.10, -1.06), (1.02, 1.20), .25, CREAM, (letters(p(1.38, 0, 0), SD - UP * .48, UP + SD * .48, [(.02, .30)], BLACK, 23, x0=-.95, x1=.95),)), ((1.62, -1.12), (2.16, .72), .20, RED, (bands(p(0, 0, 0), SD, .24, DEEP, .4),)))):      # long strips pasted across the back of the hand, one over the other, as papier mache is made
        A0, A1 = p(a0[0], a0[1], 0), p(a1[0], a1[1], 0); d_ = unit(A1 - A0); o_ = np.cross(NR, d_); h_ = lambda x, q: A0 + (A1 - A0) * x + o_ * q * w0 - NR * (.40 + .055 * i + .14 * (1 - (2 * x - 1) ** 2))
        put("Hand", mesh.sheet([[h_(x + e0, 1), h_(x, 0), h_(x + e1, -1)] for x, e0, e1 in ((0, -.03, .035), (.25, 0, 0), (.5, 0, 0), (.75, 0, 0), (1, .035, -.03))], .06), printed(col, *ops, seed=70 + i), pair=True, w=.032)
    for i in range(4):                                                                    # torn strips pasted over the knuckles
        d = ("Index", "Middle", "Ring", "Pinky")[i]; b, k, t, d1, d2, w, ax = finger(d); put("Hand", hull(*[b - d1 * .20 + SD * w * x - NR * y + d1 * q for x, y, q in ((-1.0, .10, -.16), (1.0, .10, -.12), (-1.0, .10, .20), (1.0, .10, .16), (-.7, w * 1.45, -.10), (.7, w * 1.45, -.08), (-.7, w * 1.4, .16), (.7, w * 1.4, .12))]), printed((CREAM, RED)[i % 2], bands(b, SD, .16, (BLACK, DEEP)[i % 2], .35), seed=54 + i), pair=True, w=.03)
    for n in DIG:
        b, k, t, d1, d2, w, ax = finger(n); fr = -np.cross(d1, ax) if np.cross(d1, ax) @ NR > 0 else np.cross(d1, ax); f2 = -np.cross(d2, ax) if np.cross(d2, ax) @ NR > 0 else np.cross(d2, ax); L1, L2 = np.linalg.norm(k - b), np.linalg.norm(t - k)       # fr, f2: the back of the finger
        put(n + "1", limb([(b - d1 * .30, w * .85, w * .85), (b, w * 1.12, w * 1.10), (b + d1 * L1 * .45, w * .92, w * .94), (k - d1 * .12, w * 1.06, w * 1.10), (k + d1 * .17, w * .80, w * .84)], fr, 5, .75), printed(BLACK, glow, brush(b + fr * w, k + fr * w, .09, CREAM, .9, 20 + len(n)), seed=60), pair=True, **INK)
        put(n + "2", limb([(k - d2 * .22, w * .78, w * .78), (k + d2 * .02, w * 1.04, w * 1.02), (k + d2 * L2 * .5, w * .86, w * .84), (t - d2 * .22, w * .80, w * .72), (t, w * .38, w * .34)], f2, 5, .75), printed(BLACK, glow, seed=61), pair=True, **INK)
        put(n + "2", card([t - d2 * .40 + f2 * w * .66 - ax * w * .52, t - d2 * .40 + f2 * w * .66 + ax * w * .52, t + d2 * .02 + f2 * w * .50 + ax * w * .46, t + d2 * .24 + f2 * w * .20, t + d2 * .02 + f2 * w * .50 - ax * w * .46], .07), stock(CREAM, 62), pair=True, w=.02)      # a flat paper nail
        if n in ("Index", "Pinky"): put(n + "2", mesh.ring(t - d2 * .30, w * .92, .075, axis=d2, n=7, m=4), printed(RED, seed=63), pair=True, w=.02)                                   # the paper ring that holds the stick
