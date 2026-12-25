"""The Cloakroom Man: the kit's test boss for the Hall of Mirrors.  A bent attendant with a broken looking glass for a chest, swinging the hat stand he has guarded for years."""
from kit import *
M = styles.mirrors


def make():
    rig = humanoid(height=11.8, shoulders=1.12, legs=.40, arms=1.10, hunch=.60, head=.92, bulk=.92, stance=1.05, jaw=True)
    H, u = rig.H, rig.size["head"]; waist, head, hand = rig.at("Waist"), rig.at("Neck"), rig.at("RightHand")
    cr = Creature("The Cloakroom Man", rig, "mirrors", asym="the hat stand is in its RIGHT hand; a small oval mirror sits on its LEFT shoulder",
                  clips=dict(slam=dict(wind=1.6), sweep=dict(arm="Right")), hero=dict(clip="slam", t=1.05, yaw=-32, pitch=4))

    # tail coat: bent chessboard, an even number of squares round the body
    body = shapes.torso(rig, chest=1.0, belly=.92); about = (0, float(waist[1]))
    cr.add("UpperTorso", body, ("cloth", dict(about=about, n=18)))
    cr.add("LowerTorso", shapes.pelvis(rig, wide=.95), ("cloth", dict(about=about, n=18)))
    tails = lambda P: smax(onion(ellipsoid(P, waist + v(0, -.10, -.6), (1.80, 1.30, 3.1)), .09), np.maximum(P[:, 2] - waist[2] + .2, np.maximum(P[:, 1] - waist[1] - .10, .16 * step(-.5, -1.2, P[:, 2] - waist[2]) - np.abs(P[:, 0]))), .05)
    cr.add("LowerTorso", tails, ("cloth", dict(about=about, n=18)), detail=.6)

    # chest: one tall pane, struck near its middle.  The light behind it is the weak spot
    mid = snap(body, waist + v(0, 2.2, 1.95)) + v(0, .24, 0); tilt = rot(-4, 0, 0)
    M.pane(1.95, 3.0, split=8, hit=(.15, .30), seed=3).at(mid, tilt).put(cr, "UpperTorso", light="Weak_Glass")
    cr.add("UpperTorso", M.crest(1.5).at(mid + v(0, -.05, 1.62), tilt), "trim", crease=60)

    # head: silvering gone blind, a bulging lens for a forehead, slick black hair
    face = shapes.man_head(rig, brow=1.25, width=.94, long=1.10, nose=1.5)
    cr.add("Head", face, "skin2", detail=2.4)
    brow = head + v(0, .42, 1.62) * u; cr.add("Head", lambda P: ellipsoid(P, brow, v(.50, .46, .44) * u), "lens", detail=.5)
    cr.add("Head", lambda P: smax(ellipsoid(P, head + v(0, .08, 1.02) * u, v(.76, .80, .86) * u), -ellipsoid(P, head + v(0, .95, .85) * u, v(.86, .80, 1.05) * u), .06), "wood", detail=.8)
    cr.add("Glow_Eyes", shapes.man_eyes(rig, size=.95, width=.94, long=1.10), "eye", on="Head")
    cr.add("Jaw", shapes.man_jaw(rig, jaw=1.15, width=.92), "skin2")
    jaw = rig.at("Jaw"); cr.add("Jaw", mesh.teeth([(jaw + v(x, .50, -.12) * u, jaw + v(x, .54, .16) * u, .075 * u, .055 * u) for x in (-.27, -.09, .09, .27)]), "bone")

    # the hat stand rides in the right fist: hammer grip, pointing forward
    grip = hand + v(0, .1, -.92); tip = grip + v(0, 4.0, .30); ax = unit(tip - grip)
    cr.add("Weapon_HatStand", M.bent([grip - ax * 1.4, grip + ax * 1.2, tip], .17, waves=3), "rope", on="RightHand")
    cr.add("Weapon_HatStand", M.scroll(1.25, 1.0, .13).at((.10, 0, -.10)).spin(3).at(tip - ax * .3, frame(ax)), "trim")
    cr.add("Weapon_HatStand", mesh.lathe(tip - ax * .7, tip + ax * .75, [(0, .20), (.25, .34), (.55, .24), (.80, .34), (1, 0)], 10), "trim")

    # a small whole mirror as a shoulder plate, tilted like a tile
    sh = rig.at("LeftUpperArm"); M.pane(1.35, 1.75, rim=.15, m=18, square=2.6, seed=6).at(sh + v(-.42, .42, .55), rot(-38, 0, 24)).put(cr, "Armor_Mirror", on="LeftUpperArm")

    # sleeves and legs swell and pinch as in a bent mirror
    for part, r0, r1 in (("UpperArm", .74, .46), ("LowerArm", .46, .34)): f = M.squeezed(rig, "Right" + part, r0, r1, waves=1.3, amp=.22, phase=.6); cr.pair("*" + part, f, ("cloth", dict(about=tuple(rig.at("Right" + part)[:2].tolist()), n=8)))
    cr.add("RightHand", shapes.hand(rig, "RightHand", "fist", 1.1), "skin2"); cr.add("LeftHand", shapes.hand(rig, "LeftHand", "claw", 1.1), "skin2")
    for part, r0, r1 in (("UpperLeg", .68, .46), ("LowerLeg", .50, .36)): cr.pair("*" + part, M.squeezed(rig, "Right" + part, r0, r1, waves=1.3, amp=.24, phase=.4), "skin")
    cr.pair("*Foot", shapes.boot(rig, "RightFoot", 1.0), "wood")
    return cr
