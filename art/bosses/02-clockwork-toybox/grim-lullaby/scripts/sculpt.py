"""Grim Lullaby: the pegged drum of a giant music box that rolls like a steamroller, with its steel comb trailing behind and its crank still turning."""
from kit import *
from toylib import *
from musicbox import *
import moves

FREE_ = dict(x=(-300, 180), y=(-88, 88), z=(-180, 180))


def make_rig():
    g = Rig("multi", 11.3); g.size = dict(height=11.3, body=4.5, reach=4.0, hips=1.3, knee=2.0, thin=1.0)
    g.add("Root", None, AX, "Body", dict(x=(-120, 120), y=(-180, 180), z=(-120, 120)), r=.6)
    g.wheel("Drum", "Root", AX, R, r=.6)
    g.add("Crank", "Root", CRANK, limits=dict(x=(-7200, 7200), y=(0, 0), z=(0, 40)), r=.22)                      # z: its axle bends in the death
    g.add("Governor", "Root", GOV, limits=dict(x=(-7200, 7200), y=(0, 0), z=(0, 0)), r=.20)
    g.add("Yoke", "Root", AX - (3.47, 0, 0), limits=dict(x=(-300, 60), y=(0, 0), z=(0, 0)), r=.6)
    g.add("CombPin", "Yoke", PIN, "CrossBar", FREE_, r=.30)                                 # stays at zero until the right end of the bar tears out of the yoke in the death
    g.add("Comb", "CombPin", HITCH, limits=FREE_, r=.40)
    for n in ("Low", "Mid", "High"): I = GROUPS[n]; g.add(n + "Teeth", "Comb", ((XT[I[0]] + XT[I[-1]]) / 2, HINGE, 1.62), "Weapon_%sTeeth" % n, dict(x=(-14, 30), y=(-3, 3), z=(-3, 3)), r=.22)
    for n, p in CASTER.items(): g.wheel(n, "Comb", p, RC)
    return g


def make():
    rig = make_rig(); st = style("toybox")
    cr = Creature("Grim Lullaby", rig, st, asym="the crank turns on the RIGHT, the governor's two blades spin on the LEFT, and the long, low teeth of the comb are on the LEFT", clips=moves.CLIPS, hero=dict(clip="slam", t=moves.HERO_T, yaw=40, pitch=0, attack="slam"),
                  notes=["slam: hitPoint and secondHit are two circles for one blow, because the comb is long and narrow.  They land at the same moment, so hurt a player only once.", "Both weak spots can be hit at any time; Weak_DrumCore only where the boards over it are broken."])

    # ---- the drum
    cr.add("Drum", staves(), stave_paint(3))
    for s in (-1, 1):
        cr.add("Drum", tyre(s), fold3(polished("#8d908e", 5 + s, axis=(1, 0, 0)))); cr.add("DrumEnds", petals(s), petal_paint(8 + s), on="Drum")
        cr.add("DrumEnds", mesh.lathe((s * 2.6, YD, R), (s * 3.66, YD, R), [(0, 1.20), (.50, 1.20), (.58, 1.02), (.80, .96), (.84, .62), (1, .62)], 18), fold3(brass(4, .15)))
        cr.add("Drum", sum((mesh.rivet((s * (HD - .01), YD + 3.96 * math.cos(math.radians(30 * i + 15)), R + 3.96 * math.sin(math.radians(30 * i + 15))), (s, 0, 0), .15, 6) for i in range(12)), None), fold3(brass(5, .2)))
    cr.add("Drum", splinters(), fold3(turned("#8a5a30", seed=7, axis=(1, 0, 0))))
    cr.add("Weak_DrumCore", mesh.rod((-2.78, YD, R), (2.78, YD, R), 3.74, n=24), "glow", on="Drum", uv=.4, note="shows through the three broken patches in the boards, which roll past the front one after another; one looks straight ahead while the weak spot is open in the stagger")
    cr.add("LowPins", pins(-1), fold3(brass(2, .10)), on="Drum"); cr.add("HighPins", pins(1), fold3(brass(2, .10)), on="Drum")
    cr.add("Gear", big_gear() + mesh.rod((3.5, YD, R), (4.15, YD, R), .70, n=12, ch=.04), gear_paint(9), on="Drum")
    cr.add("Gear", sum((mesh.rivet(on_drum(4.09, 1.02, 60 * i), (1, 0, 0), .13, 6) for i in range(6)), None), fold3(polished("#8d908e", 3)))

    # ---- frame on both sides of the drum
    cr.add("Body", mesh.lathe((-3.92, YD, R), (3.95, YD, R), [(0, .30), (.02, .38), (.09, .38), (.12, 1.05), (.88, 1.05), (.91, .38), (1, .38)], 12), polished("#74777a", 1))
    cr.add("Body", cut(CHEEK_R, 3.66, 3.86, AX, .05), lined("#cdbd93", "#a2352a", seed=2, dist=edge_of(CHEEK_R))); cr.add("Body", cut(CHEEK_L, -3.86, -3.66, AX, .05), lined("#cdbd93", "#a2352a", seed=4, dist=edge_of(CHEEK_L)))
    cr.add("Body", mesh.rod(CRANK * (0, 1, 1) + (3.70, 0, 0), CRANK * (0, 1, 1) + (4.44, 0, 0), .24, n=8, ch=.04) + mesh.rod((-4.02, YD, R), (-3.80, YD, R), .56, n=6, ch=.06), polished("#8d908e", 6))
    cr.add("Body", sum((mesh.rivet((-3.85, YD + 1.12 * math.cos(a) * sx, R + 2.55 + 1.28 * math.sin(a)), (-1, 0, 0), .11, 6) for sx in (1, -1) for a in (-.55, .62)), None) + sum((mesh.rivet((-3.85, YD + y, R - .72), (-1, 0, 0), .13, 6) for y in (-.62, .62)), None), brass(6, .2))
    cr.add("Weak_Core", mesh.lathe((-3.80, GOV[1], GOV[2]), (-4.08, GOV[1], GOV[2]), [(0, .94), (.35, .94), (.8, .72), (1, .30)], 14), ("glow", dict(hot="#f2fffb", mid="#5fe9d6", cool="#18a7a6", freq=1.4)), on="Body")

    # ---- crank and governor
    cr.add("Crank", pinion() + mesh.rod((4.05, CRANK[1], CRANK[2]), (4.44, CRANK[1], CRANK[2]), .42, n=10, ch=.05), brass(12, .15)); cr.add("Crank", crank_arm(), polished("#85888a", 14, along=(0, 0, 1)))
    c = CRANK * (0, 1, 1) + (0, 0, ARM); cr.add("Crank", mesh.rod(c + (4.10, 0, 0), c + (4.46, 0, 0), .26, n=8, ch=.03), brass(15)); cr.add("Crank", grip(), enamel("#a2352a", None, under=CREAM, bare="#8a5a30", chip=.5, seed=16))
    cr.add("Governor", paddles(), brass(18, .25))

    # ---- yoke and comb
    for s in (-1, 1): m, p = yoke_arm(s); cr.add("Yoke", m, enamel("#98301f", chip=.55, seed=20 + s))
    cr.add("Yoke", sum((mesh.rod(HITCH + (s * a, 0, 0), HITCH + (s * 3.50, 0, 0), .19, n=6) for s, a in ((-1, 2.80), (1, 3.12))), None), polished("#74777a", 21))      # pegs inside the ends of the bar: the left one is its hinge, the right one is the stump it leaves behind
    cr.add("CrossBar", mesh.box(HITCH, (6.74, .40, .40), .06), polished("#7d8082", 22, along=(1, 0, 0))); cr.add("CrossBar", mesh.box(HITCH, (1.05, .58, .66), .10) + sum((mesh.rod(HITCH + (s * 2.9, 0, 0), HITCH + (s * 3.40, 0, 0), .34, n=8, ch=.05) for s in (-1, 1)), None), brass(23, .2))
    cr.add("Comb", mesh.ball(HITCH, .42, 9, 5) + mesh.box(HITCH + (0, -.55, .02), (.86, .80, .50), .07), polished("#7d8082", 24))
    bar = lambda P: np.minimum(np.minimum(3.12 - np.abs(P[:, 0]), HITCH[1] - .62 - P[:, 1]), P[:, 1] - HITCH[1] + 1.58)
    cr.add("Comb", comb_back(), enamel("#98301f", lambda P, N: np.where(((np.abs(bar(P) - .15) < .035) & (N[:, 2] > .6))[:, None], hexrgb(CREAM)[None], hexrgb("#98301f")[None]).astype(F), chip=.52, seed=25))
    cr.add("Comb", rail(-1) + rail(1), polished("#7d8082", 26)); cr.add("Comb", sum((mesh.rod((np.sign(q[0]) * 3.28, q[1], q[2]), (np.sign(q[0]) * 3.98, q[1], q[2]), .15, n=6) for q in CASTER.values()), None), brass(27))
    cr.add("Armor_Plate", comb_plate(), enamel("#2f5a75", lambda P, N: np.where(((np.abs(np.minimum(2.85 - np.abs(P[:, 0]), .39 - np.abs(P[:, 1] - HITCH[1] + 1.10)) - .10) < .03) & (N[:, 2] > .6))[:, None], hexrgb(CREAM)[None], hexrgb("#2f5a75")[None]).astype(F), chip=.5, seed=29), on="Comb")
    cr.add("Armor_Plate", sum((mesh.rod((x, HITCH[1] - 1.10, HITCH[2] + .50), (x, HITCH[1] - 1.10, HITCH[2] + .76), .25, n=6, ch=.06) for x in (-2.35, -1.15, 1.15, 2.35)), None), brass(28, .2))
    cr.add("Comb", sum((mesh.rivet((s_ * 3.47, HITCH[1] - y, 1.50), (s_, 0, 0), .11, 6) for s_ in (-1, 1) for y in (.72, 1.35, 2.4, 3.6)), None), brass(27))
    for s_ in (-1, 1): q = AX + (HITCH - AX) * .55; cr.add("Yoke", mesh.rod((s_ * 3.30, q[1], q[2]), (s_ * 3.68, q[1], q[2]), .21, n=6, ch=.04), brass(21))
    W = weights()
    for g in GROUPS:
        cr.add("Weapon_%sTeeth" % g, tooth_plate(g), polished("#9da09c", 30 + len(g), .6))
        I = GROUPS[g]; cr.add("Weapon_%sTeeth" % g, sum((mesh.rod((x, HINGE - .33, 1.76), (x, HINGE - .33, 1.88), .15, n=6, ch=.03) for x in ((XT[I[0]] + XT[I[1]]) / 2, (XT[I[-2]] + XT[I[-1]]) / 2)), None), brass(34))
        if W[g]: cr.add("Weapon_%sTeeth" % g, W[g], polished("#4c5054", 33, .2))
    for n in CASTER: cr.add(n, caster(n), enamel(BLUE, chip=.6, seed=36, bare="#8a5a30"))
    return cr
