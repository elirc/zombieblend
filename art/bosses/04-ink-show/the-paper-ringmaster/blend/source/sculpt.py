"""The Paper Ringmaster: a towering showman folded out of old show bills.  Everything about him comes to a point: shoulders like paper darts, swallow tails, riding breeches,
a moustache like two paper knives and a beard that opens sideways as his jaw.  He cracks a whip that is a paper chain with a dart on the end.
His chest is a folding stage: when he is staggered the two flaps swing open like theatre doors and the red light behind them is his weak spot."""
from kit import *
from paperlib import *
import acts

FL = lambda f, s: f if s > 0 else f.flip()
X, Y, Z = A(1, 0, 0), A(0, 1, 0), A(0, 0, 1)

# ---------------------------------------------------------------- places (x > 0 is his right)
HIP, KNEE, ANK = A(.72, -.20, 5.75), A(1.02, .40, 3.25), A(1.08, -.32, 1.02)
SH = {1: A(2.02, .02, 9.05), -1: A(-2.02, .02, 9.05)}
EL = {1: A(3.30, -.55, 7.35), -1: A(-3.25, -.60, 7.30)}
WR = {1: A(3.42, 1.20, 5.95), -1: A(-3.18, 1.15, 6.15)}
HDIR = unit(A(.10, .93, .36)); GRIP = WR[1] + A(.05, .62, -.08); BUTT, TIP = GRIP - HDIR * .75, GRIP + HDIR * 1.75                    # the whip handle
HC, HS, HD = A(0, .35, 9.75), 1.17, A(0, .16, .13)                                       # the head is drawn once and then moved up on its long neck and made larger
up_ = lambda p: HC + (np.asarray(p, float) - HC) * HS + HD
NK, HAT = A(0, .30, 9.86), up_((0, .30, 11.02))
HINGE0, HINGE1 = A(1.28, .60, 9.00), A(.66, .34, 6.62)                                 # the chest flaps turn about this edge
CH_R = [.62, .60, .58, .56, .54, .52, .50, .48, .46, .44, .42, .40]                    # half width of the links
STEP = .86


def chain_points():
    """The whip at rest: up out of the handle, over in a bow, down to the floor and away behind him."""
    p = [TIP.copy()]; path = [A(3.60, 3.45, 6.2), A(3.68, 3.95, 5.5), A(3.68, 4.15, 4.65), A(3.66, 4.15, 3.8), A(3.62, 4.05, 2.95), A(3.58, 3.90, 2.1), A(3.54, 3.65, 1.28), A(3.54, 3.10, .62), A(3.58, 2.28, .46), A(3.60, 1.42, .44), A(3.50, .57, .42), A(3.30, -.26, .40)]
    for q in path: d = unit(q - p[-1]); p.append(p[-1] + d * STEP)
    return p + [p[-1] + unit(A(-.35, -.93, -.08)) * 1.35]


def build_rig():
    r = humanoid(height=13.2, legs=.41, hunch=.1, jaw=False, stance=1.0)
    r.move("Root", at=(0, -.15, 5.95)); r.move("Waist", at=(0, -.10, 6.48)); r.move("Neck", at=NK)
    for s, n in ((1, "Right"), (-1, "Left")):
        m = A(s, 1, 1); r.move(n + "UpperLeg", at=HIP * m); r.move(n + "LowerLeg", at=KNEE * m); r.move(n + "Foot", at=ANK * m); r.move(n + "UpperArm", at=SH[s]); r.move(n + "LowerArm", at=EL[s]); r.move(n + "Hand", at=WR[s])
        for q in ("UpperArm", "LowerArm", "Hand"): r.limit(n + q, x=(-720, 720), y=(-720, 720), z=(-720, 720))
        r.limit(n + "UpperLeg", x=(-90, 125), y=(-60, 60), z=(-60, 60)).limit(n + "LowerLeg", x=(-160, 31)).limit(n + "Foot", x=(-125, 125))
        r.add(n + "Shoulder", "Waist", A(1.25, -.02, 9.55) * m, limits=dict(x=(-30, 30), y=(-40, 40), z=(-60, 60)), r=.35)
        r.add(n + "Flap", "Waist", (HINGE0 + HINGE1) / 2 * m, limits=dict(x=(-220, 220), y=(-180, 180), z=(-220, 220)), r=.12, open=True)
        r.add(n + "Beard", "Neck", up_(A(.50, .95, 9.78) * m), limits=dict(x=(-60, 40), y=(-70, 70), z=(-70, 70)), r=.12)
        r.add(n + "Tail", "Root", A(.62, -.46, 6.20) * m, limits=dict(x=(-70, 80), y=(-50, 50), z=(-50, 50)), r=.22, dangle=dict(stiff=.95, damp=.30, hang=.45, max=48))
    for l in r.legs: l["toe"] = 1.27; l["hinge"] = [1.0, 0, 0]
    r.j["Root"]["r"] = .7; r.j["Waist"]["r"] = .55; r.limit("Waist", x=(-110, 60), y=(-75, 75), z=(-45, 45)); r.limit("Root", x=(-120, 95)); r.limit("Neck", x=(-75, 80), y=(-80, 80), z=(-45, 45)); r.j["Neck"]["r"] = .4
    r.add("Hat", "Neck", HAT, limits=dict(x=(-35, 35), y=(-60, 60), z=(-35, 35)), r=.5, dangle=dict(stiff=1.5, damp=.22, hang=0, max=11, clear=False))
    r.add("Lid", "Hat", up_((-1.06, -.60, 12.42)), limits=dict(x=(-90, 90), y=(-60, 60), z=(-90, 90)), r=.15, dangle=dict(stiff=2.2, damp=.16, hang=0, max=26, clear=False))
    r.add("Tickets", "Root", A(-1.02, .46, 6.02), limits=dict(x=(-80, 80), y=(-60, 60), z=(-60, 60)), r=.12, dangle=dict(stiff=1.6, damp=.25, hang=.7, max=40, clear=False))
    P = chain_points(); names = ["Whip%d" % (i + 1) for i in range(len(P) - 1)]; free = dict(x=(-900, 900), y=(-900, 900), z=(-900, 900))
    for i, n in enumerate(names): r.add(n, names[i - 1] if i else "RightHand", P[i], limits=free, r=.15, open=True)
    dr = unit(P[-1] - P[-2]); r.chain = {"Whip": dict(joints=names, flat=unit(Z - dr * dr[2]), end=P[-1], r=[.4] + CH_R[1:] + [.40, .16], keep_out=[("Root", "Neck", 1.7), ("RightUpperLeg", "RightLowerLeg", 1.0), ("LeftUpperLeg", "LeftLowerLeg", 1.0), ("RightLowerLeg", "RightFoot", .8), ("LeftLowerLeg", "LeftFoot", .8)])}
    r.order.sort(key=lambda n: 0)                                                       # keep the order: parents first
    return r, P


# ---------------------------------------------------------------- the model
def folder(cr, xf=None):
    """add() for folded paper: draws the folds of the mesh over its paint.  xf: the piece was drawn elsewhere and is moved and scaled into place (the head)."""
    def put(part, m, paint, on=None, pair=False, w=.05, core=PALE, fold=.95, line=0.0, ball=False, shift=None, **k):
        p = cr.paint(paint) if isinstance(paint, str) else folded(paint, m, w, core, fold, line, len(cr.pieces))
        if xf: c, s, d = xf; q = p; p = (lambda q: lambda P, N, c_: q((P - (c + d).astype(F)) / F(s) + c.astype(F), N, c_))(q); p.lit = getattr(q, "lit", 0); m = M.Mesh((m.V - c.astype(F)) * F(s) + (c + d).astype(F), m.T, False)
        (cr.pair if pair else cr.add)(("*" + part if "*" not in part else part) if pair else part, m, p, on=on, crease=9, ball=ball, **k)
    return put


def make():
    rig, P = build_rig()
    st = style("ink", look=Look(ao=.46, cav=.12, edge=.05, top=.16, cool=(.95, .96, 1.0), steps=0, relief=.2), pal=dict(hot="#ffe3b0", mid="#ff4428", cool="#a8160c"))
    cr = Creature("The Paper Ringmaster", rig, st, asym="the paper-chain whip is in his RIGHT hand, and a strip of tickets hangs at his LEFT hip", clips=clips_for(rig), k=1, hero=dict(clip="bow", t=1.5, yaw=-24, pitch=3, attack="crack"),
                  notes=["ring: hitPoint and secondHit are two halves of one sweep and overlap in front of him. Hurt a player only once per swing (hurtsOnce).",
                         "crack: only the far end of the whip hurts (hitPoint and hitRadius). The ground from about 6 to 12 studs ahead, under the chain, is safe.",
                         "Every attack and the stagger begin and end with the whip exactly where the first frame of the walk has it, so start the walk at time 0 when blending back into it."])
    put = folder(cr); INK = dict(core="#ddd5bf", fold=.8, w=.028)

    # ---- legs: riding breeches cut like kites, tall boots, and feet folded like paper boats
    put("UpperLeg", hull((.16, -.46, 6.02), (.18, .40, 6.04), (.98, .42, 6.10), (1.02, -.54, 6.10), (2.28, -.30, 4.92), (2.22, .30, 4.84), (.20, .50, 4.70), (.24, -.48, 4.62), (.66, -.02, 3.02), (.66, .72, 3.06), (1.38, .72, 3.06), (1.40, -.02, 3.02)), printed(CREAM, bands((1.2, 0, 0), (1, .05, .22), .40, BLACK, .30), half((1.60, 0, 3.0), (.92, 0, -.36), RED), rule((1.60, 0, 3.0), (.92, 0, -.36), (-.05,), .05, BLACK), seed=2), pair=True)
    put("LowerLeg", limb([((1.03, .28, 3.72), .64, .70), ((1.05, .02, 2.72), .56, .70), ((1.08, -.30, .72), .30, .36)], n=6, phase=.5), printed(BLACK, brush((.86, .9, 3.4), (1.02, .1, 1.1), .11, CREAM, .9, 3), brush((1.62, .1, 3.3), (1.36, -.25, 1.2), .16, CREAM, .95, 8), seed=4), pair=True, **INK)
    an = np.radians([30, 90, 150, 210, 270, 330]); at = lambda x, y, z: A(1.03 + x, .28 + y, z)
    put("LowerLeg", rings([[at(.60 * cs(a), .68 * sn(a), 3.18 + (.26 if k == 1 else 0)) for k, a in enumerate(an)], [at(1.00 * cs(a), 1.10 * sn(a), 3.60 + (.86 if k == 1 else .10 if k in (0, 2) else -.06)) for k, a in enumerate(an)]]), printed(RED, bands((1.03, 0, 0), (1, 0, 0), .52, DEEP, .3), seed=5), pair=True, line=.05)
    put("Foot", hull((1.09, -1.05, .30), (.82, -.55, 0), (1.36, -.55, 0), (.76, .95, 0), (1.42, .95, 0), (1.10, 1.80, .50), (.78, -.40, .75), (1.38, -.40, .75), (.74, .45, .72), (1.44, .45, .72), (1.09, -.32, 1.36), (1.10, 1.10, .60)), stock(BLACK, 6), pair=True, **INK)
    boat = lambda s: card([A(1.09 + .06 * s, -1.42, .92), A(1.09 + .40 * s, -.62, .02), A(1.09 + .47 * s, .95, .02), A(1.09 + .06 * s, 2.55, 1.08), A(1.09 + .50 * s, .80, .66), A(1.09 + .50 * s, -.05, 1.12), A(1.09 + .42 * s, -.70, .58)], .07)
    put("Foot", boat(1) + boat(-1), printed(CREAM, bands((0, 0, 0), (0, 1, .35), .42, BLACK, .32), half((0, 0, .20), (0, 0, -1), RED), seed=7), pair=True)

    # ---- hips
    put("LowerTorso", hull((-.98, .40, 6.62), (.98, .40, 6.62), (-.90, -.70, 6.62), (.90, -.70, 6.62), (-1.10, .46, 5.90), (1.10, .46, 5.90), (-1.12, -.74, 5.95), (1.12, -.74, 5.95), (-.95, .20, 5.38), (.95, .20, 5.38), (-.95, -.52, 5.38), (.95, -.52, 5.38), (0, .56, 5.22), (0, -.55, 5.22)), printed(CREAM, half((0, 0, 6.20), (0, 0, 1), RED), rule((0, 0, 6.20), (0, 0, 1), (0, .10), .05, BLACK), seed=8), ball=True)
    for s in (1, -1):                                                                    # short pointed coat skirts over the hips
        put("LowerTorso", FL(M.sheet([[(.36, .56, 6.58), (1.0, .40, 6.60), (1.0, -.40, 6.60), (.56, -.80, 6.58)], [(.62, .74, 6.0), (1.46, .50, 5.98), (1.52, -.45, 6.0), (.96, -1.0, 6.0)], [(.86, .80, 5.55), (1.60, .56, 5.42), (2.20, -.60, 4.98), (1.35, -1.18, 5.35)]], .09), s), flip_side((-.8 * s, 0, -.5), printed(RED, bands((0, 0, 0), (0, 1, 0), .44, DEEP, .3), seed=9), stock(CREAM, 10)), line=.05)

    # ---- swallow tails, fan-folded
    put("Tail", pleat(lambda u: A(.06 + 1.02 * u, -.72 + .10 * u, 6.52), lambda u: A(.35 + 2.05 * u, -2.7 - 1.75 * u, 3.0 - 1.95 * u), 3, .05, .22, (.30, -.82, .45), .09, 4, .12, lambda u, t: A(.16 * u * sn(pi * t), -.62 * sn(pi * t), .22 * sn(pi * t))), flip_side((-.1, .8, -.5), printed(RED, lozenge((.3, 0, 0), (1, -.25, 0), (.25, .55, .85), .74, 1.10, DEEP), seed=11), printed(CREAM, bands((.2, 0, 0), (.95, -.15, .30), .40, BLACK, .5), seed=12), -.05), pair=True)

    for i, (o, l, w_) in enumerate(((.02, 1.75, 1.10), (.12, 1.15, .95))):                      # torn strips lie over the root of the tails
        put("Tail", torn((.02, -.80 - o, 6.50 + o), (.02 + w_, -.66 - o, 6.50 + o), unit(A(.20, -.52, -1)), l, 4, .55, .06, 3 + i, (.10, -.16, 0)), printed((BLACK, CREAM)[i], brush((.2, -1, 6.4), (.8, -1.4, 4.9), .10, (CREAM, BLACK)[i], .9, 12 + i), seed=14 + i), pair=True, w=.04)
    put("Tail", torn((.92, -2.62, 4.45), (1.95, -3.02, 3.95), unit(A(.30, -.55, -1)), 1.5, 4, .6, .055, 9), printed(CREAM, bands((0, 0, 0), (.9, 0, .2), .26, BLACK, .4), seed=16), pair=True, w=.035)
    put("Tickets", rosette((-1.02, .66, 6.24), (-.25, 1, .15), .46, 9, .07, .04, .10), printed(RED, ring_((-1.02, .66, 6.24), (1, .25, 0), (0, 0, 1), .31, .07, CREAM), seed=43), w=.03)

    # ---- trunk: a dark box behind the two flaps
    put("UpperTorso", hull((-1.92, .42, 9.32), (1.92, .42, 9.32), (-2.05, -.42, 9.38), (2.05, -.42, 9.38), (-.80, .34, 9.78), (.80, .34, 9.78), (-.80, -.52, 9.86), (.80, -.52, 9.86), (0, -1.06, 8.45), (-1.36, .52, 8.60), (1.36, .52, 8.60), (-.72, .28, 6.34), (.72, .28, 6.34), (-.70, -.60, 6.34), (.70, -.60, 6.34)), blend(printed(RED, lozenge((0, 0, 7.0), (1, 0, 0), (0, .1, 1), .92, 1.36, DEEP), pasted((-.55, -.9, 8.3), (1, 0, .10), (0, 0, 1), [(-.75, -.85), (.55, -1.0), (.80, .55), (-.15, .95), (-.85, .6)], CREAM, letters((-.55, 0, 8.3), (1, 0, .10), (0, 0, 1), [(.18, .40), (-.18, .22), (-.68, .34)], BLACK, 5, x0=-.62, x1=.60), rule((-.55, 0, 8.3), (0, 0, 1), (-.28,), .05, RED), seed=21, jag=.13), pasted((.95, -.7, 7.55), (1, 0, -.2), (0, 0, 1), [(-.4, -.5), (.5, -.4), (.35, .55), (-.45, .5)], BLACK, star((.95, 0, 7.6), (1, 0, -.2), (0, 0, 1), .36, CREAM), seed=24, jag=.10), seed=13), stock("#2a1714", 14), lambda P, N, c: step(.35, .55, N[:, 1])), ball=True)
    put("Flap", flap_mesh(), flip_side((0, -1, 0), flap_print(), printed(CREAM, bands((0, 0, 0), (1, 0, 0), .24, RED, .5), seed=16), .15), pair=True)
    put("Flap", card([(.66, 1.05, 9.58), (.98, .92, 9.78), (1.42, .94, 9.44), (2.44, .92, 9.96), (2.06, 1.08, 8.90), (.09, 1.62, 6.98), (.12, 1.66, 7.52)], .10), flip_side((0, -1, 0), printed(BLACK, brush((1.75, 1.0, 9.7), (.45, 1.5, 7.6), .16, CREAM, .95, 7), seed=17), stock(CREAM, 18), .15), pair=True, w=.07)
    for s in (1, -1): put("UpperTorso", FL(card([(.16, 1.02, 9.46), (.86, .62, 9.54), (1.12, .60, 9.80), (1.30, .98, 10.86)], .09), s), printed(CREAM, seed=19), line=.06)
    cr.add("Weak_Stage", stage_mesh(), stage_print(), on="UpperTorso", crease=9, ball=False)

    # ---- shoulders: paper darts
    put("Shoulder", hull((.62, .52, 9.62), (.62, -.52, 9.62), (.84, 0, 10.18), (2.35, .60, 9.74), (2.35, -.60, 9.74), (2.36, 0, 10.58), (1.6, 0, 9.16)), printed(CREAM, bands((0, 0, 0), (1, 0, 0), .34, BLACK, .4), seed=20), pair=True)
    dart = M.sheet([[(.78, -1.05, 9.42), (.86, 0, 10.20), (.78, 1.05, 9.42)], [(2.30, -1.0, 9.86), (2.40, 0, 10.62), (2.30, 1.0, 9.86)], [(4.24, -.05, 11.44), (4.27, 0, 11.52), (4.24, .05, 11.44)]], [.10, .10, .07])
    put("Armor_*Dart", dart, flip_side((0, 0, -1), printed(RED, bands((.8, 0, 0), (0, 1, 0), .52, CREAM, .22), rule((0, 0, 0), (0, 1, 0), (0,), .30, BLACK), seed=21), stock(CREAM, 22)), on="*Shoulder", pair=True, line=.06)
    fr = None
    for i in range(6):
        x = 1.12 + .42 * i; y = .99 * (1 - max(x - 2.3, 0) / 1.95); z = 9.44 + (x - .78) * .28 + max(x - 2.3, 0) * .52
        for s in (1, -1): fr = M.sheet([[(x - .15, s * y, z), (x + .15, s * y, z + .08)], [(x - .11, s * (y + .10), z - .44), (x + .19, s * (y + .10), z - .40)], [(x - .06, s * (y + .02), z - .86), (x + .20, s * (y + .02), z - .82)]], .06) + fr
    put("Armor_*Dart", fr, printed(CREAM, half((0, 0, 8.86), (-.28, 0, -1), RED), seed=23), on="*Shoulder", pair=True, w=.035)

    # ---- arms: long sleeves, a concertina at the elbow, cuffs turned right back
    for s, n in ((1, "Right"), (-1, "Left")):
        a, b, w = SH[s], EL[s], WR[s]; d = unit(b - a); e = unit(w - b); f = unit(np.cross(d, e)) * s
        put(n + "UpperArm", limb([(a - d * .42, .20, .22), (a + d * .12, .52, .54), (a + (b - a) * .62, .38, .40), (b - d * .10, .44, .44), (b + d * .28, .20, .20)], f, 5), printed(RED, bands(a, f, .34, DEEP, .35), seed=24 + s))
        k = [(b - e * .30, .22, .22)] + [(b + e * (-.12 + .16 * i), (.54 if i % 2 else .36), (.54 if i % 2 else .36)) for i in range(6)] + [(b + (w - b) * .62, .40, .40), (w - e * .10, .34, .34)]
        put(n + "LowerArm", limb(k, f, 5), printed(RED, half(b + e * .72, -e, CREAM), seed=27 + s))
        c0, c1 = b + (w - b) * .50, w + e * .06; sd = unit(np.cross(e, f)); ring6 = lambda c, r, tilt=0.0: [c + (f * cs(2 * pi * i / 6) + sd * sn(2 * pi * i / 6)) * r * (1.28 if i == 0 else 1) - e * tilt * (1.9 if i == 0 else .4) for i in range(6)]
        put(n + "LowerArm", rings([ring6(c1, .42), ring6(c0 + e * .1, 1.0, .32), ring6(c0 + e * .0, .90, .32), ring6(c1 - e * .24, .34)]), flip_side(-e, printed(CREAM, bands(c0, e, .34, BLACK, .36), seed=30 + s), stock(CREAM, 31), .9))
        hand(cr, put, n, s, w, e, f)
        ou = unit(X * s - d * (d @ X) * s); fr_ = unit(Y - d * (d @ Y) - ou * (ou @ Y))

        def o(u, q, a=a, b=b, d=d, ou=ou, fr_=fr_): g = pi * (1.10 * u - .10); r = fr_ * cs(g) + ou * sn(g); return a + (b - a) * (.12 + .52 * q) + r * .47, r, d
        put(n + "UpperArm", shingles(o, 3, 4, (.50, .72)), blend(printed(BLACK, brush(a, b, .2, CREAM, .95, 21), seed=44), printed(CREAM, seed=45), lambda P, N, c, a=a, d=d: step(-.02, .02, np.sin(((P - a.astype(F)) @ d.astype(F)) * 9))), w=.03)
        put(n + "UpperLeg", rosette((s * 2.16, .02, 4.94), (s, .12, .12), .62, 10, .08, .045, .12), printed(CREAM, ring_((s * 2.16, .02, 4.94), (0, 1, 0), (0, 0, 1), .44, .10, RED), ring_((s * 2.16, .02, 4.94), (0, 1, 0), (0, 0, 1), .20, .1, BLACK, 1), seed=46), w=.03)
        put(n + "LowerLeg", sum((blade(A(s * (1.05 - .34), .70 - .15 * i, 2.62 - .46 * i), A(s * (1.05 + .36), .70 - .15 * i, 2.62 - .46 * i + .1), (0, .1, 1), (0, 1, 0), .11, .10, .5, 1.2) for i in range(4)), None), stock(CREAM, 47), w=.02)
    whip(cr, put, P)

    # ---- head
    head(cr, folder(cr, (HC, HS, HD))); hat(cr, folder(cr, (HC, HS, HD)))
    rows = [[(-1.06 - .12 * i / 9 + q, .70 + (.15 if i % 2 else -.05), 6.30 - .289 * i) for q in (-.25, .25)] for i in range(7)]
    put("Tickets", M.sheet(rows, .07), printed(CREAM, bands((0, 0, 6.30), (0, 0, 1), .578, RED, .5), seed=40, worn=.2), w=.035)
    put("Tickets", M.box((-1.0, .52, 6.28), (.34, .20, .16)), stock(BLACK, 41))
    pins(put, SOOT, (NK, .48, "Head", "UpperTorso"), (HAT, .44, "Head", "Hat"), (rig.at("Lid"), .24, "Hat", "Lid"), (rig.at("Tickets"), .27, "LowerTorso", "Tickets"),
         *[q for s, n in ((1, "Right"), (-1, "Left")) for q in ((SH[s], .50, "UpperTorso", n + "UpperArm"), (WR[s], .42, n + "LowerArm", n + "Hand"), (ANK * A(s, 1, 1), .44, n + "LowerLeg", n + "Foot"), (rig.at(n + "Tail"), .34, "LowerTorso", n + "Tail"), (rig.at(n + "Beard"), .27, "Head", n + "Beard"))])
    cr.touch("LeftFlap", "RightFlap", "UpperTorso"); cr.touch("Hat", "Lid"); cr.touch("LeftBeard", "RightBeard")
    return cr


def clips_for(rig):
    e = unit(WR[-1] - EL[-1]); pn = unit(np.cross(e, X)); side = unit(np.cross(HDIR, Z)); acts.PLACES.update(tip={1: HDIR, -1: e}, palm={1: np.cross(side, HDIR), -1: pn * (1 if pn[2] > 0 else -1)}); return acts.make_clips(rig)


def flap_mesh():
    """One half of the pigeon chest: from the hinge at his side to the keel in the middle."""
    h = [HINGE0 + (0, 0, .10), HINGE0 + (HINGE1 - HINGE0) * .42, HINGE1]; m = [A(.72, 1.00, 9.24), A(.62, 1.22, 8.02), A(.36, .74, 6.58)]; c = [A(.045, 1.18, 9.34), A(.045, 1.60, 8.05), A(.045, .88, 6.46)]
    return M.sheet([[a, b, d] for a, b, d in zip(h, m, c)], .09)


def flap_print():
    """The waistcoat: a show bill with a sunburst and three lines of wood type across both halves."""
    return printed(CREAM, bands((0, 0, 0), (1, -.45, .0), .34, RED, .46), pasted((0, 1.6, 8.3), (1, -.35, 0), (0, 0, 1), [(-.2, -.35), (.30, -.42), (.36, .25), (.05, .42), (-.2, .4)], BLACK, star((0, 1.6, 8.3), (1, -.35, 0), (0, 0, 1), .22, CREAM), seed=3, jag=.05), half((0, 0, 7.28), (0, .1, -1), CREAM), letters((0, 1.2, 6.5), (1, -.4, 0), (0, 0, 1), [(.10, .28), (.46, .22)], BLACK, 2), seed=15)


STAGE = dict(c=A(0, .66, 8.05))


def stage_mesh():
    """What is behind the flaps: a lit paper stage, one sheet close to the back wall."""
    return card([(-1.18, .62, 9.12), (1.18, .62, 9.12), (.62, .44, 6.72), (-.62, .44, 6.72)], .10)


def stage_print():
    """Red light through paper, with curtains, a big top and a row of footlights cut out in front of it."""
    def paint(P, N, c):
        x, z = P[:, 0], P[:, 2]; r = np.hypot(x * 1.1, z - 7.95); col = mix(Hx("#fff0c4") + 0 * P, Hx("#ff5a30"), step(.15, .80, r)); col = mix(col, Hx("#b81a10"), step(.75, 1.35, r))
        ax = np.abs(x); roof = 8.46 - .72 * (ax / .66) ** .62; walls = ax < .60; eave = 7.72 - .07 * np.abs(np.sin(x * 15)); dark = (z < roof) & (z > eave) & (ax < .68); gore = np.floor((x / np.maximum(8.50 - z, .05) * 6.2) + .5) % 2 > .5; red = (z < roof - .03) & (z > eave) & (ax < .66) & gore; slat = np.floor(x / .15 + .5) % 2 > .5; dark = dark | (walls & (z <= eave) & slat) | (z < 6.98 + .05 * np.sin(x * 9)); door = (ax < (7.55 - z) * .42) & (z > 6.98); dark = dark & ~door
        dark = dark | ((ax < .022) & (z > 8.40) & (z < 8.72)) | ((x > 0) & (x < .24) & (np.abs(z - 8.65) < .06 - x * .22)); col = mix(col, Hx("#2a0705"), dark * 1.0); col = mix(col, Hx("#c22a18"), red * 1.0)
        fold = .5 + .5 * np.sin((np.abs(x) - (z - 6.7) * .22) * 34); half_ = .62 + (z - 6.72) * .235; open_ = half_ * (.55 + .32 * np.clip(np.abs(z - 7.45), 0, 1.3)); cur = np.maximum(step(open_ - .015, open_ + .015, np.abs(x)), step(8.80 + .05 * np.cos(x * 12), 8.84 + .05 * np.cos(x * 12), z)); return mix(col, Hx("#8e120c") * (.45 + .75 * fold)[:, None], cur)
    return lit(paint)


def hand(cr, put, n, s, w, e, f):
    """Folded black paper: a palm like an envelope, fingers like knives.  The right one is closed round the handle."""
    ink_ = printed(BLACK, brush(w + e * .2, w + e * 1.7, .12, CREAM, .95, 3 + s), seed=33 + s); kw = dict(core=PALE, fold=.9, w=.024); g = GRIP if s > 0 else w; big = lambda m: M.Mesh((m.V - w.astype(F)) * F(1.34) + w.astype(F), m.T, False)
    if s < 0: put0 = put; put = lambda part, m, *a_, **k_: put0(part, big(m), *a_, **k_)
    if s > 0:
        d = HDIR; side = unit(np.cross(d, Z)); up = np.cross(side, d); g = GRIP
        put("RightHand", hull(w - e * .20 + side * .16, w - e * .20 - side * .16, w + up * .22, w - up * .22, g - d * .46 + side * .30 + up * .30, g + d * .46 + side * .30 + up * .30, g - d * .46 + side * .34 - up * .22, g + d * .46 + side * .34 - up * .22, g - d * .42 + up * .36, g + d * .42 + up * .36, g - d * .40 + side * .12 - up * .1), ink_, **kw)
        for i in range(4):
            o = g + d * (-.42 + .28 * i); put("RightHand", rings([[o + d * a + side * b * (.40 + .03 * i) + up * c_ * .36 for a in (-.115,)] + [o + d * .115 + side * b * (.40 + .03 * i) + up * c_ * .36] + [o + d * .10 + side * b * .22 + up * c_ * .20, o - d * .10 + side * b * .22 + up * c_ * .20] for b, c_ in ((.55, .95), (-.35, 1.05), (-1.0, .35), (-.85, -.55), (-.1, -1.0))]), ink_, **kw)
        put("RightHand", blade(g + up * .30 + side * .28 - d * .1, g + d * .80 - up * .10 - side * .34, up, side, .13, .16, .4), ink_, **kw)
    else:
        pn = unit(np.cross(e, X)); pn = pn * (1 if pn[2] > 0 else -1); sd = unit(np.cross(pn, e))                                 # open, palm up, "step right up"
        put("LeftHand", hull(w - e * .20 + sd * .18, w - e * .20 - sd * .18, w - e * .05 + pn * .18, w - pn * .18, w + e * .78 + sd * .46, w + e * .84 - sd * .44, w + e * .80 + pn * .12 + sd * .1, w + e * .72 - pn * .20, w + e * .42 + sd * .44, w + e * .42 - sd * .42), ink_, **kw)
        for i in range(4):
            q = (i - 1.5) / 1.5; k = w + e * (.72 - .04 * abs(q)) - sd * q * .36; dr = unit(e - sd * q * .34 + pn * .10); j = k + dr * (.78 - .08 * abs(q)); t = j + unit(dr + pn * .62) * (1.18 - .16 * abs(q))
            put("LeftHand", hull(k - sd * .15, k + sd * .15, k + pn * .13, k - pn * .13, j - sd * .13, j + sd * .13, j + pn * .06, j - pn * .16) + blade(j - unit(t - j) * .10, t, sd, -pn, .15, .16, .22, .6), ink_, **kw)
        k = w + e * .16 + sd * .30; j = k + unit(sd * .9 + e * .55 + pn * .25) * .62; put("LeftHand", blade(k - unit(j - k) * .2, j, e, pn, .17, .16, .5, .8) + blade(j - unit(j - k) * .14, j + unit(e * .9 + sd * .25 + pn * .55) * .82, sd, -pn, .13, .14, .25, .7), ink_, **kw)


def whip(cr, put, P):
    """A rolled bill for a handle, twelve loops of coloured strip, each through the next, and a folded dart to hurt with."""
    d = HDIR; side = unit(np.cross(d, Z)); kw = {}; B = np.asarray(frame(d), float)
    def spiral(P_, N, c): q = (P_ - GRIP.astype(F)) @ B.astype(F); t = q[:, 2] / .62 + np.arctan2(q[:, 1], q[:, 0]) / (2 * pi); return step(.02, -.02, np.abs((t % 1) - .5) - .25), RED
    put("Weapon_Handle", M.lathe(BUTT, TIP + d * .02, [(0, .19), (.06, .24), (.10, .24), (.13, .17), (.90, .13), (.93, .19), (1, .17)], 8), printed(CREAM, spiral, seed=50, worn=.25), on="RightHand", **kw)
    put("Weapon_Handle", M.ring(TIP + d * .08, .16, .055, axis=side, n=8, m=4), stock(BLACK, 51), on="RightHand", **kw)
    n = len(P) - 1; ref = side
    for i in range(n - 1):
        a, b = P[i], P[i + 1]; dr = unit(b - a); ref = unit(ref - dr * (ref @ dr)); q = np.cross(dr, ref); s = ref if i % 2 == 0 else q; col, other = ((RED, CREAM), (CREAM, RED), (BLACK, CREAM))[i % 3]; w = CH_R[i] * .92
        put("Whip%d" % (i + 1), loop(a, b, s, CH_R[i], w, .065), printed(col, rule(a, np.cross(dr, s), (-w * .33, w * .33), .05, other if col != BLACK else PALE), seed=52 + i, worn=.35), **kw)
    a, b = P[-2], P[-1]; dr = unit(b - a); u = unit(Z - dr * dr[2]); s = np.cross(dr, u); t0 = a + dr * .0
    put("Whip%d" % n, M.sheet([[t0 - s * .62 + u * .16, t0 + u * -.30, t0 + s * .62 + u * .16], [t0 + dr * .75 - s * .36 + u * .10, t0 + dr * .75 + u * -.20, t0 + dr * .75 + s * .36 + u * .10], [b - s * .03, b - u * .02, b + s * .03]], [.07, .07, .05]) + M.sheet([[t0 + u * -.28 - s * .03 + dr * .02, t0 + u * .30 - s * .03 + dr * .05], [t0 + dr * .8 + u * -.17 - s * .02, t0 + dr * .8 + u * .12 - s * .02], [b - dr * .06 - u * .03, b - dr * .06 + u * .02]], .05), printed(PALE, bands(a, s, .30, RED, .4), seed=70), **kw)
    put("Whip%d" % n, M.ring(t0 + u * -.10, .20, .05, axis=u, n=7, m=4), stock(BLACK, 71), **kw)


def head(cr, put):
    skull = hull((-.86, .28, 11.05), (.86, .28, 11.05), (-.70, 1.02, 11.00), (.70, 1.02, 11.00), (0, 1.30, 10.92), (-.98, .62, 10.40), (.98, .62, 10.40), (-.62, 1.12, 9.92), (.62, 1.12, 9.92), (0, 1.38, 9.98), (-.46, .30, 9.42), (.46, .30, 9.42), (-.52, -.32, 10.05), (.52, -.32, 10.05), (-.60, -.46, 10.95), (.60, -.46, 10.95), (0, .95, 9.62))
    def face(P, N, c):                                                                    # black round the eyes, red on the cheeks, like a mask painted with three strokes
        x, z = np.abs(P[:, 0]), P[:, 2]; m = step(.015, -.015, np.abs(z - 10.50 - (x - .35) * .42) - .26 + np.abs(x - .45) * .24) * (P[:, 1] > .5); return m, BLACK
    def cheek(P, N, c): x, z = np.abs(P[:, 0]), P[:, 2]; return step(.02, -.02, np.maximum(np.abs(x - .74) * 1.5 + (10.12 - z) * .4 - .20, z - 10.14)) * (P[:, 1] > .3), RED
    put("Head", skull, printed(PALE, face, cheek, half((0, -.10, 10.4), (0, -1, .1), BLACK), seed=60, worn=.25), ball=True)
    put("Head", M.bellows(A(0, .20, 9.02), A(0, .32, 9.74), .58, .40, 3, 7), printed(BLACK, bands((0, 0, 9.0), (0, 0, 1), .24, CREAM, .3), seed=61))
    # the nose is a small paper dart, short and a little upturned: two striped wings with a crease between them and a keel underneath.  Never make it long, sloping or hooked: with the tall hat and the beard that would look like a caricature.
    put("Head", M.sheet([[(-.47, 1.16, 10.30), (-.03, 1.18, 10.12), (.03, 1.18, 10.12), (.47, 1.16, 10.30)], [(-.03, 1.87, 10.40), (-.01, 1.88, 10.37), (.01, 1.88, 10.37), (.03, 1.87, 10.40)]], .07), printed(CREAM, bands((0, 1.14, 0), (0, 1, 0), .26, RED, .46), seed=62, worn=.1), w=.03)
    put("Head", hull((-.10, 1.18, 10.16), (.10, 1.18, 10.16), (0, 1.20, 9.90), (0, 1.48, 9.99), (-.02, 1.81, 10.35), (.02, 1.81, 10.35)), printed(PALE, seed=69), w=.03)
    for s in (1, -1):
        put("Head", FL(hull((.05, 1.42, 10.40), (.14, 1.34, 10.66), (1.42, .78, 11.10), (.98, 1.10, 10.76), (.62, 1.44, 10.74), (.60, 1.12, 10.62)), s), stock(BLACK, 63), w=.026)                                        # brows
        put("Head", FL(hull((.04, 1.44, 9.98), (.04, 1.40, 9.66), (.04, 1.78, 9.80), (.95, 1.46, 9.62), (.92, 1.30, 9.92), (.95, 1.66, 9.76), (1.45, 1.28, 9.98)), s), printed(BLACK, brush((.3 * s, 1.7, 9.7), (1.6 * s, 1.2, 9.95), .05, CREAM, .9, 5, up=(0, 1, 0)), seed=64), w=.026)
        put("Head", FL(blade(A(1.02, 1.40, 9.70), A(2.12, .98, 10.78), A(.7, 0, -.7), (0, 1, 0), .17, .14, .25, .9), s), stock(BLACK, 65), w=.024)
    eye = hull((.20, 1.22, 10.30), (.24, 1.30, 10.44), (.80, 1.02, 10.62), (.84, .98, 10.40), (.55, 1.26, 10.36), (.50, .85, 10.45))
    put("Glow_Eyes", eye + eye.flip(), "eye", on="Head")
    put("Glow_Throat", card([(-.40, 1.02, 9.72), (.40, 1.02, 9.72), (.26, .66, 9.36), (-.26, .66, 9.36)], .08), "glow", on="Head")
    b = hull((.02, 1.42, 9.70), (.62, 1.06, 9.80), (.52, .70, 9.62), (.02, .74, 9.40), (.02, 1.48, 9.10), (.34, 1.24, 9.08), (.02, 1.42, 8.40))
    put("Beard", b, blend(printed(CREAM, bands((0, 0, 9.78), (.42, 0, 1), .30, RED, .5), seed=66), stock(SOOT, 67), lambda P, N, c: step(-.80, -.86, N[:, 0])), pair=True, w=.032)
    put("Beard", sum((M.spike(A(.10, 1.36 - .15 * i, 9.62 - .12 * i), A(-.02, 1.40 - .15 * i, 9.42 - .12 * i), .06, 4) for i in range(4)), None), stock(PALE, 68), pair=True, w=0)


def hat(cr, put):
    """A stovepipe that has been sat on: four crooked folds, a brim like a paper boat and a lid that no longer shuts."""
    n = 8; an = [2 * pi * (i + .5) / n for i in range(n)]
    put("Hat", annulus([A(.80 * cs(a), .30 + .84 * sn(a), 11.10) for a in an], [A(1.52 * cs(a), .34 + 1.62 * sn(a), 11.10 + .44 * abs(cs(a)) ** 1.5 - .16 * max(sn(a), 0)) for a in an], .10), flip_side((0, 0, -1), stock(BLACK, 72), printed(CREAM, ring_((0, .32, 11), (1, 0, 0), (0, 1, 0), 1.18, .16, RED), seed=73)))
    prof = [(11.02, .82), (11.44, .90), (11.68, .70), (11.90, 1.04), (12.08, .78), (12.30, 1.16), (12.46, .88), (12.68, 1.30)]; cen = lambda z: A(-.34 * ((z - 11) / 2.0) ** 2 + .10 * sn((z - 11) * 3), .30 - .30 * ((z - 11) / 2.0) ** 1.6, z); tilt = lambda z: (z - 11) / 2.0
    R = [[cen(z) + A(r * cs(a), r * sn(a), r * (-.10 * cs(a) * tilt(z) + .06 * sn(a) * (1 if k % 2 else -1))) for a in an] for k, (z, r) in enumerate(prof)]; c = cen(12.68); R.append([c + (p - c) * .90 - (0, 0, .03) for p in R[-1]]); R.append([c + (p - c) * .72 - (0, 0, .34) for p in R[-2]])
    put("Hat", rings(R), blend(printed(BLACK, brush((.45, 1.4, 11.55), (.15, 1.3, 13.0), .20, CREAM, .9, 6), seed=74), printed(RED, rule((0, 0, 11.46), (0, 0, 1), (0,), .06, CREAM), seed=75), lambda P, N, c: step(11.44, 11.42, P[:, 2])), ball=True)
    c = A(-.30, .05, 12.68); h = A(-1.06, -.60, 12.42); u = unit(c - h); u = unit(u * [1, 1, 0]); w = A(-u[1], u[0], 0); up = unit(u * .91 + Z * .37); wide = 1.16
    put("Lid", card([h + up * (1.05 + 1.05 * cs(a)) * (1.0 + (.07 if i % 2 else -.05)) + w * wide * sn(a) for i, a in enumerate(np.linspace(0, 2 * pi, 11)[:-1])], .09), flip_side(np.cross(w, up), stock(BLACK, 76), printed(CREAM, seed=77), 0))
    put("Lid", M.box(h, (.5, .2, .2)), stock(BLACK, 78))
    tk = [A(.62, 1.02, 11.25), A(1.02, .72, 11.30), A(1.12, .84, 12.10), A(.72, 1.14, 12.05)]
    put("Hat", card(tk, .06), printed(CREAM, rule((.9, .9, 11.95), (0, 0, 1), (0,), .06, RED), bands((0, 0, 11.42), (0, 0, 1), .15, BLACK, .4), seed=79, worn=.1))
