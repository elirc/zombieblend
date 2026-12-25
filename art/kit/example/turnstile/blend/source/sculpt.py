"""Old Turnstile: the kit's test boss.  A hunched gatekeeper swinging a ripped-out turnstile, with a cash box glowing in his chest."""
from kit import *


def make():
    rig = humanoid(height=11.4, shoulders=1.12, legs=.33, arms=1.08, hunch=.85, head=.95, jaw=True, bulk=1.12, stance=1.15)
    H, u = rig.H, rig.size["head"]
    waist, head, hand = rig.at("Waist"), rig.at("Neck"), rig.at("RightHand")

    st = style("toybox", skin=("skin", dict(base="#77805f", bruise="#4d3a48")), cloth=("cloth", dict(base="#7c2f28", hem=2.2, hem_h=1.6)), trim=("verdigris", dict(base="#9a7430", amount=.3)),
               pal=dict(hot="#fff0b0", mid="#ffb035", cool="#c2500f"))
    cr = Creature("Old Turnstile", rig, st, asym="the turnstile is in its RIGHT hand; the booth roof sits on its LEFT shoulder",
                  clips=dict(slam=dict(wind=1.9), sweep=dict(arm="Right", lift=66), stagger=dict(back=1.1)), hero=dict(clip="slam", t=1.10, yaw=-34, pitch=3))

    # coat: starter torso, open at the front over a rusty cash box
    body = shapes.torso(rig, chest=1.05, belly=1.12)
    chest = waist + v(0, 1.45, 1.55)
    cr.add("UpperTorso", lambda P: sub(body(P) + .035 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 14) * step(waist[2] + 2.2, waist[2], P[:, 2]), box(P, chest + v(0, .35, 0), (.78, .8, .62), .1), .08), "cloth")
    cr.add("UpperTorso", mesh.box(chest + v(0, -.10, 0), (1.72, .9, 1.42), ch=.10), "metal")
    cr.add("UpperTorso", sum((mesh.rivet(chest + v(x, .36, z), (0, 1, 0), .11) for x in (-.72, .72) for z in (-.56, .56)), None), "trim")
    cr.add("Weak_CashBox", mesh.box(chest + v(0, .22, 0), (1.10, .5, .84), ch=.12), "glow", on="UpperTorso", note="the opening the stagger clip shows")
    cr.add("Armor_Grille", sum((mesh.rod(chest + v(x, .52, -.62), chest + v(x, .52, .62), .075, n=6) for x in (-.45, -.15, .15, .45)), None) + mesh.box(chest + v(0, .52, .62), (1.35, .20, .20), ch=.04) + mesh.box(chest + v(0, .52, -.62), (1.35, .20, .20), ch=.04), "plate", on="UpperTorso")

    # head: flat cap with a brass badge
    face = shapes.man_head(rig, brow=1.5, width=1.08, nose=1.35)
    cr.add("Head", face, "skin", detail=2.5)
    cap = head + v(0, .22, 1.18) * u
    cr.add("Head", lambda P: smin(ellipsoid(P, cap + v(0, 0, .26) * u, v(.98, 1.06, .36) * u), cyl(P, cap - v(0, 0, .10) * u, cap + v(0, 0, .16) * u, .86 * u, .05), .08), "cloth")
    cr.add("Head", mesh.plate([(-.62, 0), (.62, 0), (.5, .42), (0, .58), (-.5, .42)], .10).at(cap + v(0, .78, -.05) * u, frame((0, 1, -.35), (0, 0, 1)) @ rot(0, 0, 180), u), "dark")
    cr.add("Head", mesh.rod(cap + v(0, .92, .22) * u, cap + v(0, 1.10, .24) * u, .20 * u, n=8), "trim")
    cr.add("Glow_Eyes", shapes.man_eyes(rig, size=.9, width=1.08), "eye", on="Head")
    cr.add("Jaw", shapes.man_jaw(rig, jaw=1.25, width=1.05), "skin")
    cr.add("Jaw", mesh.teeth([(rig.at("Jaw") + v(x, .52, -.10) * u, rig.at("Jaw") + v(x * 1.05, .56, .20) * u, .07 * u, .05 * u) for x in (-.30, -.15, 0, .15, .30)]), "bone")

    # the weapon rides in the right fist: hammer grip, pointing forward
    grip = hand + v(0, .1, -.95); tip = grip + v(0, 3.4, .35); ax = unit(tip - grip)
    cr.add("Weapon_Turnstile", mesh.rod(grip - ax * 1.3, tip, .20, n=8, ch=.04), "metal", on="RightHand")
    cr.add("Weapon_Turnstile", mesh.rod(tip - ax * .45, tip + ax * .55, .52, n=10, ch=.10), "plate")
    cr.add("Weapon_Turnstile", (mesh.rod((.3, 0, 0), (1.75, 0, 0), .17, n=8, ch=.05) + mesh.ball((1.75, 0, 0), .27, 8, 5)).spin(4).at(tip, frame(ax) @ rot(0, 0, 45)), "skin2")

    # a striped booth roof as the left shoulder plate
    sh = rig.at("LeftUpperArm"); roof = mesh.lathe(sh + v(-.12, 0, .30), sh + v(-.30, 0, 1.75), [(0, 1.25), (.10, 1.25), (.82, .22), (1, .10)], 10)
    cr.add("Armor_Booth", roof, stripes(st("skin2", 2, base="#c9b995"), st("skin2", 1, base="#8f2f28"), .42), on="LeftUpperArm")
    cr.add("Armor_Booth", mesh.ball(sh + v(-.32, 0, 1.85), .20, 8, 5), "trim")

    # limbs: sleeves, bare forearms, heavy trousers and boots
    cr.pair("*UpperArm", shapes.arm(rig, "RightUpperArm", thick=1.12), "cloth")
    cr.pair("*LowerArm", shapes.arm(rig, "RightLowerArm", thick=1.15, muscle=1.4), "skin")
    cr.add("RightHand", shapes.hand(rig, "RightHand", "fist", 1.1), "skin")
    cr.add("LeftHand", shapes.hand(rig, "LeftHand", "claw", 1.05), "skin")
    cr.add("LowerTorso", shapes.pelvis(rig, wide=1.05), "leather")
    cr.pair("*UpperLeg", shapes.leg(rig, "RightUpperLeg", 1.05), "leather")
    cr.pair("*LowerLeg", shapes.leg(rig, "RightLowerLeg", 1.08), "leather")
    cr.pair("*Foot", shapes.boot(rig, "RightFoot", 1.05), "dark")
    return cr
