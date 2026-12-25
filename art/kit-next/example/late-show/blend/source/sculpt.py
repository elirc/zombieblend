"""Late Show: the kit's test dog for Neon Boneyard.  A lean, black sheet-metal hound that is only there as long as its tubes are lit."""
from kit import *
E = styles.neon


def make():
    rig = quadruped(shoulder=3.7, length=1.0, width=.72, leg=.72, hip=.95, neck=.95, neck_up=18, head=1.08, bulk=.80, tail=False)
    rig.add("Tail", "Spine", rig.at("Spine") * v(1, 0, 0) + v(0, rig.size["hip_y"] - .45, rig.size["leg"] * 3.7 + .30), limits=dict(x=(-35, 35), y=(-15, 15), z=(-25, 25)), r=.11)
    cr = Creature("Late Show", rig, "neon", asym="the tube of its LEFT ear is snapped off halfway, and the cable of the tail is torn",
                  clips=dict(bite=dict(gape=46)), hero=dict(clip="bite", t=1.2, yaw=-40))
    head, u, S = rig.at("Head"), rig.size["head"], rig.size["shoulder"]; r = .092

    # body: plain and black.  The light on it is painted
    chest, hips, neck = shapes.dog_chest(rig, deep=1.12, wide=.92, muscle=1.0), shapes.dog_hips(rig, wide=.92, tuck=.72), shapes.dog_neck(rig, thick=.82)
    cr.add("Chest", chest, "skin2", detail=.8); cr.add("Hips", hips, "skin2", detail=.6); cr.add("Neck", neck, "skin2", detail=.6)
    skull = E.folded([(head + v(0, -.18, .02) * u, .56 * u, .84 * u), (head + v(0, .42, .06) * u, .70 * u, .82 * u), (head + v(0, .78, .08) * u, .46 * u, .42 * u), (head + v(0, 1.52, -.02) * u, .30 * u, .26 * u)]); cr.add("Head", skull, "skin")
    jaw = rig.at("Jaw"); cr.add("Jaw", E.folded([(jaw + v(0, -.13, .0) * u, .44 * u, .26 * u), (head + v(0, .72, -.27) * u, .36 * u, .18 * u), (head + v(0, 1.40, -.24) * u, .22 * u, .13 * u)], seam=.03), "skin")

    # the drawing: ribs on the chest, one line down each side of the skull, eyes and ears
    m = np.array([0, .13 * S * rig.size["length"], 2.55])
    for i in range(2):
        y = m[1] + .34 - .62 * i; z0, z1 = S - .22 - .06 * i, 1.72 + .16 * i
        corners = [(.10, y + .10, z0), (.75, y, z0 - .45), (.80, y - .12, z1 + .42), (.30, y - .16, z1)]; path = E.trace(chest, corners, .13, step_=.35, bend=.25)
        E.tube(path, r * .9, "pink", bend=0, posts=.13, hub=tuple(m), broken=.72 if i == 1 else None, seed=i).put(cr, "Chest", "Glow_Ribs"); E.tube([q * v(-1, 1, 1) for q in path], r * .9, "pink", bend=0, posts=.13, hub=tuple(m), seed=9 + i).put(cr, "Chest", "Glow_Ribs")
    for s in (-1, 1):
        E.tube(E.loop(head + v(s * .355, .50, .26) * u, .135 * u, axis=(s * .85, .53, .1), gap=60, turn=180), r * .72, "lime", bend=0, face=(s * .8, .6, 0)).put(cr, "Head", "Glow_Eyes")
        E.tube([head + v(s * .20, 1.60, .10) * u, head + v(s * .285, .84, .02) * u, head + v(s * .40, .40, -.10) * u], r * .8, "pink", bend=.2, face=(s, .2, .1), seed=3).put(cr, "Head", "Glow_Lines")
        E.tube(E.ear(head + v(s * .24, .06, .40) * u, head + v(s * .46, -.16, 1.28) * u, .46 * u, front=(s * .5, 1, 0)), r * .85, "pink", bend=0, broken=.52 if s < 0 else None, seed=4).put(cr, "Head", "Glow_Lines")
        cr.add("Jaw", sum((mesh.spike(head + v(s * (.15 - .015 * i), .86 + .15 * i, -.20) * u, head + v(s * (.155 - .015 * i), .88 + .15 * i, -.02 + .03 * (i % 2)) * u, .038 * u, 5) for i in range(3)), None), ("neon.dead", dict(flaked=.1)))
        cr.add("Head", sum((mesh.spike(head + v(s * (.19 - .02 * i), .84 + .17 * i, -.08) * u, head + v(s * (.19 - .02 * i), .86 + .17 * i, -.27 - .05 * (i == 3)) * u, .042 * u, 5) for i in range(4)), None), ("neon.dead", dict(flaked=.1)))

    # backbone: a row of sign bulbs; tail: a torn cable
    ys = np.linspace(.80, -.50, 4); top = snap(chest, np.array([(0, y, S) for y in ys], np.float32), .0); E.lamps(top, (0, 0, 1), .12, gas="lime", lit=.75, smashed=.2, seed=3).put(cr, "Chest", "Glow_Bulbs")
    t = rig.at("Tail"); E.lead([t + v(0, .12, 0), t + v(0, -.35, .05), t + v(.05, -.75, -.25), t + v(.10, -1.0, -.75)], .105, per=2, n=6, strands=5).put(cr, "Tail")

    # legs: sheet-metal thighs with a blue line, sign pole below
    for part in ("FrontUpper", "HindUpper"):
        f = shapes.dog_leg(rig, "Right" + part, thick=.95); cr.pair("*" + part, f, "skin2", detail=.6)
    for part in ("FrontLower", "HindLower"): cr.pair("*" + part, E.pole(rig, "Right" + part, .115, n=6), "zinc")
    for part in ("FrontPaw", "HindPaw"): cr.pair("*" + part, shapes.paw(rig, "Right" + part, .78, toes=2), "skin2", detail=.5); cr.pair("*" + part, shapes.claws(rig, "Right" + part, .78, toes=2), ("neon.copper", {}))
    return cr
