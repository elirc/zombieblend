"""Humbug: the kit's test dog for Sugar Rot.  A stout hound of twisted taffy.  One shoulder has snapped off, and the sugar inside is still boiling."""
from kit import *
S = styles.sugar


def make():
    rig = quadruped(shoulder=3.75, length=1.02, width=.86, leg=.62, hip=.92, neck=.72, neck_up=2, head=1.22, bulk=1.08, tail=True)
    st = style("sugar")
    cr = Creature("Humbug", rig, st, asym="its RIGHT shoulder is snapped off and glows inside, and its RIGHT ear has a bite out of it",
                  clips=dict(bite=dict(gape=48)), hero=dict(clip="bite", t=1.2, yaw=38))
    head, u, sh = rig.at("Head"), rig.size["head"], rig.at("RightFrontUpper")

    # body: one barrel of taffy.  The same line goes to the paint of chest, hips and neck, so the stripes run on from part to part
    line = dict(path=[(0, -2.2, 2.5), (0, 0, 2.75), (0, 2.4, 3.0)], turn=6.0, strands=3)
    chest = shapes.dog_chest(rig, deep=1.05, wide=1.05, muscle=1.15)
    cut = S.jag(sh + v(.30, -.05, .68), (.80, -.10, .62), amp=.15, size=.42, seed=2)                    # what lies beyond this plane is gone
    cr.add("Chest", S.snapped(chest, cut), S.scorch(st("skin", .87, **line), cut, reach=.28), detail=1.5, crease=35)
    pool = lambda P: smax(ellipsoid(P, sh + v(-.04, -.05, .54), (.52, .60, .42)), cut(P) - .10, .06)     # boiling sugar standing a little out of the break
    cr.add("Glow_Shoulder", pool, "glow", on="Chest", detail=.6)
    cr.add("Chest", S.splinters(S.snapped(chest, cut), (.30, -.75, 3.2), (.75, .75, 4.4), 5, size=.62, w=.17, seed=5, where=lambda P, N: np.abs(cut(P)) < .12, out=(.3, 0, .8)), "bone")
    cr.add("Hips", shapes.dog_hips(rig, wide=1.05, muscle=1.1), ("skin", line))
    cr.add("Neck", shapes.dog_neck(rig, thick=1.08), ("skin", line))

    # head: hard candy, with splinters for teeth and a sweet wrapper twisted into one ear
    cr.add("Head", shapes.dog_head(rig, muzzle=.72, width=1.12, snout=1.18, brow=1.35), "skin2", detail=2.4)
    ear = lambda s: (head + v(s * .30, .10, .34) * u, head + v(s * .62, -.10, 1.06) * u)
    a, b = ear(1); disc = lambda P, a=a, b=b: smin(ellipsoid(P, b, (.36 * u, .13 * u, .36 * u), rot(0, 24, 0)), capsule(P, a, b, .15 * u, .12 * u), .08)
    cr.add("Head", S.bitten(disc, b + v(.27, 0, .24) * u, r=.20 * u, wide=230, start=225), ("swirl", dict(c0=b, axis=(0, 1, 0), radius=.36 * u)), detail=.7, crease=40)
    cr.add("Head", S.twist_end(*ear(-1), .40 * u, seed=3), "cloth")
    cr.add("Head", lambda P: sphere(P, head + v(0, 1.20, .12) * u, .15 * u), "claw", detail=.3)
    cr.add("Glow_Eyes", shapes.eyes(rig, width=1.12, size=1.05), "eye", on="Head")
    cr.add("Jaw", shapes.dog_jaw(rig, muzzle=.76, width=1.10, chin=1.25), "skin2")
    for part, s, z, n in (("Head", -1, -.06, 4), ("Jaw", 1, -.24, 3)):
        w = .235 if part == "Head" else .21
        cr.add(part, sum((S.splinter(head + v(q * (w - .02 * i), .56 + .19 * i, z) * u, head + v(q * (w + .01 - .02 * i), .60 + .19 * i, z + s * (.34 if i % 2 else .24)) * u, .062 * u, seed=i + 7 * (q > 0)) for q in (-1, 1) for i in range(n)), None), "bone")

    # tail: a candy cane with its end snapped off
    t = rig.at("Tail"); p = S.crook(t + v(0, .15, -.28), t + v(0, -.50, .95), R=.36, bend=205, front=(0, -1, .2)); cr.add("Tail", mesh.sweep(p, .16, 8), ("cane", dict(path=p, turn=.95)))

    # legs: strands wound round themselves
    for part in ("FrontUpper", "HindUpper"): f = shapes.dog_leg(rig, "Right" + part, thick=1.05); cr.pair("*" + part, f, "skin")
    for part in ("FrontLower", "HindLower"):
        a = rig.at(rig.by_part["Right" + part]); b = rig.at(rig.kids("Right" + part)[0]); cr.pair("*" + part, shapes.dog_leg(rig, "Right" + part, thick=1.0), ("taffy", dict(path=[tuple(a), tuple(b)], turn=1.5)))
    for part in ("FrontPaw", "HindPaw"): cr.pair("*" + part, shapes.paw(rig, "Right" + part, 1.05, toes=3), "skin2"); cr.pair("*" + part, shapes.claws(rig, "Right" + part, 1.05, toes=3, length=.8), "claw")
    return cr
