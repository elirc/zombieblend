"""Old Threadbare: the kit's test boss for Patchwork Prizes.  A stuffed walrus from the top shelf, sewn back together too often, with a darning needle where one tusk used to be."""
from kit import *
Q = styles.patchwork


def make():
    rig = humanoid(height=11.0, shoulders=1.22, legs=.27, arms=1.02, hunch=.70, head=1.18, bulk=1.25, stance=1.25, foot=1.1)
    H, u = rig.H, rig.size["head"]; waist, head = rig.at("Waist"), rig.at("Neck"); st = style("patchwork")
    cr = Creature("Old Threadbare", rig, st, asym="its RIGHT tusk is gone and a darning needle is stuck there; the LEFT hand is patched",
                  clips=dict(slam=dict(arm="Both", hammer=False), sweep=dict(arm="Right")), hero=dict(clip="slam", t=1.05, yaw=-30, pitch=3))

    # body: one fat sack of scraps.  A seam that runs across its belly on a slant has split and shows the night light, the weak spot.  Two buttons still hold the end of it
    fat = shapes.torso(rig, chest=1.08, belly=1.35, deep=1.12); c = waist + v(0, 0, 1.35)
    slant = (.55, 0, .84); pins_ = list(Q.loop(fat, c, slant, m=2, a=(50, 72))); body = Q.tufted(fat, pins_, .30, deep=.14)
    b = Q.burst(body, Q.loop(body, c, slant, a=(-46, 34)), wide=.32, deep=.34)
    cr.add("UpperTorso", b, "skin2", detail=1.4); b.dress(cr, "UpperTorso", "Weak_Seam", stuff=(0, .95), gap=.55, r=.06)
    for i, p in enumerate(pins_): Q.sew_on(body, p, .30, look=i).put(cr, "UpperTorso")
    cr.add("LowerTorso", shapes.pelvis(rig, wide=1.22), "skin")

    # head: plain felt, two fat whisker cushions, one stuffed tusk and one needle
    o = lambda x, y, z: head + v(x, y, z) * u
    skull = lambda P: smin(smin(ellipsoid(P, o(0, .10, .92), v(.86, .88, .84) * u), capsule(P, o(0, -.05, .0), o(0, .05, .6), .66 * u, .74 * u), .2), ellipsoid(sym(P), o(.34, .74, .46), v(.40, .40, .34) * u), .07 * u)
    face = Q.seamed(skull, (o(0, 0, .9), (1, 0, 0)), deep=.07, wide=.16); cut = (o(0, 0, .9), (1, 0, 0))
    cr.add("Head", face, Q.sewn(st("felt", 2.2, base=Q.SAGE, holes=.12, darns=.25), cut, k=1.8, where=lambda P: step(.55, .75, (P[:, 2] - head[2]) / u)), detail=2.2)
    cr.layer("Head", lambda P: ellipsoid(P, o(0, 1.06, .74), v(.24, .18, .16) * u), "dark")
    cr.add("Head", lambda P: curve(P, [o(-.34, .92, .30), o(-.38, 1.06, -.25), o(-.36, 1.00, -.95)], [.17 * u, .15 * u, .05 * u]), "bone", detail=.5)
    Q.needle(o(.34, .80, .50), o(.40, 1.10, -1.15), .085 * u, thread=[o(.62, .82, .75), o(.86, .50, .40), o(.92, .42, -.05)]).put(cr, "Head")
    for q in (-1, 1): cr.add("Head", Q.stitches(face, [o(q * .36 * s, 1.1, .42) for s in (.35, 1.0, 1.7)], gap=.26, long=.30, r=.05), "rope", shadow=False)
    eye = lambda s: snap(face, o(s * .40, .80, 1.02), -.03)
    cr.add("Glow_Eyes", sum((mesh.ball(eye(s), .135 * u, 8, 5) for s in (-1, 1)), None), "eye", on="Head")

    # arms and legs: stuffed lengths tied off at every joint
    for up, lo, end, r0, r1, n in (("UpperArm", "LowerArm", "Hand", .86, .78, 1), ("UpperLeg", "LowerLeg", "Foot", 1.02, .92, 1)):
        A, B, C = (rig.at(rig.by_part["Right" + p]) for p in (up, lo, end))
        for p, a, z, r in ((up, A, B, r0), (lo, B, C, r1)): cr.pair("*" + p, Q.link(a, z, r, neck=.52, fat=.36), ("skin", dict(about=tuple(a.tolist()), n=16))); cr.pair("*" + p, Q.tie(z, z - a, .50 * r, cord=.075, bow_=False), "rope")
    hand = rig.at("RightHand"); mitt = Q.pad([(-.62, .30), (.62, .30), (.92, -.75), (.55, -1.75), (0, -1.95), (-.55, -1.75), (-.92, -.75)], fat=.44, c=hand + v(0, .05, -.05), R=frame((0, 0, 1), (.35, 1, 0)) @ np.eye(3))
    cr.pair("*Hand", mitt, mitt.hem(st("felt", 2.2, base=Q.SAGE, darns=0), k=2.0))
    L = lambda P: mitt(P * v(-1, 1, 1)); Q.patch(L, rig.at("LeftHand") + v(-.1, .6, -.95), .95, .80, turn=12, paint=("cloth", dict(kind="stripe"))).put(cr, "LeftHand")
    cr.pair("*Foot", shapes.boot(rig, "RightFoot", 1.15, wide=1.25, sole=0), "skin")
    return cr
