"""Ten-in-One: ten masks of the show, all sizes, rammed on to one crooked bundle of posters from every side.  It walks on two short legs in tragic actors' boots and leans so far over that the top mask hangs out in front, at the height where it can bite.
The biggest mask, the Weeper, is at the bottom.  Its open mouth is the only door to the lamp that burns inside."""
from kit import *
from pileform import *
from pilepaint import *
try: from pileclips import CLIPS
except ImportError: CLIPS = {}


def make():
    look = Look(ao=.34, cav=.10, edge=.03, top=.10, cool=(1.0, .97, .93), steps=0, line="#120e0c", relief=.08); rig = skeleton(); st = style("ink", look=look, pal=dict(mid="#ff4a32"))
    cr = Creature("Ten-in-One", rig, st, kind="boss", asym="the sun disc is on its LEFT, the harlequin with the three-horned cap on its RIGHT", clips=CLIPS, hero=dict(clip="walk", t=.3, yaw=-40, pitch=2, attack="bite") if CLIPS else dict(yaw=-40, pitch=2))
    # ---- masks
    for n in SEAT:
        c, R_, s = seat(n); m, h = faces.built(n); part = SEAT[n][0] if n not in RATTLE else n + "Mask"; m = m.at(c, R_, s); pt = mask_paint(n)
        if n == "Weeper": cr.add("Armor_Weeper", m, pt, on="Base", crease=20, uv=1.05)
        elif n == "Gaoler": cr.add("Armor_Gaoler", m, pt, on="Base", crease=20)
        else: cr.add(part, m, pt, crease=20, uv=1.35 if n in ("Biter", "BiterJaw") else 1.05)
    for n in RATTLE: a, j, b = peg(n); d = unit3(j - a); cr.add(RATTLE[n][0], mesh.rod(a, j + d * .10, .20, .17, 6), spiral_rod()); cr.add(n + "Mask", mesh.rod(j - unit3(b - j) * .10, b, .15, .15, 6), flat(K))
    # ---- the bundle
    core = bundled(); r = (1.02, 1.05, .98, .95, .90, .80, .62)
    for i, ((n, a), (_, b)) in enumerate(zip(SPOTS[1:], SPOTS[2:])): cr.add(n, bundle(a, b, r[i + 1], r[i + 2], 3 + i), core)
    cr.add("Base", bundle(ROOT + A(0, -.55, -.35), ROOT + A(0, -.62, .9), .95, .85, 20, .35), core); cr.add("Base", bundle(LOW + A(0, .05, -.45), LOW + A(0, 0, .05), .95, 1.0, 21, .35), core); cr.add("Base", struts(), spiral_rod())
    cr.add("Base", lambda P: union(.25, ellipsoid(P, (0, -.75, 2.72), (1.40, .85, .60)), capsule(P, HIP, HIP * A(-1, 1, 1), .72)), tights)
    cr.add("Weak_Lamp", lambda P: ellipsoid(P, LAMP, LR), lamp, on="Base")
    # ---- collars, wig, cap, fan
    cr.add("Low", ruff(LOW + A(0, .05, .38), MID - LOW, .75, 1.95, 15, .24, .09, 1), pleats(R, C)); cr.add("High", ruff(HIGH + A(.0, .1, .10), BEND - HIGH, .75, 1.80, 14, .24, .09, 2), pleats(C, K)); cr.add("Head", ruff(HEAD + A(0, .30, -.35), A(0, .75, -.72), .55, 1.75, 15, .24, .09, 3), pleats(C, R))
    c, R_, s = seat("Biter"); cr.add("Head", bundle(HEAD + A(0, -.1, .05), c + R_ @ A(0, -.35, .35), .62, .95, 31, .30), core); cr.add("Head", mesh.ball(c + R_ @ A(0, -.05, -.25), (1.45, .62, 1.05), 12, 6, R_.astype(F)), flat("#0f0b0a"))
    for i, (a, b, rad) in enumerate(rolls()): cr.add("Head", mesh.rod(a, b, rad, rad * .93, 10), scroll(a, b, rad, i))
    for i, (pts, rad) in enumerate(horns()): cr.add("HarlequinMask", mesh.sweep(tube_pts(pts), taper(rad), 7), banded(pts, (K, R)[i % 2], (R, K)[i % 2])); cr.add("HarlequinMask", mesh.ball(pts[-1], .26, 7, 4), flat(C))
    cr.add("LadyMask", fan(*FAN, .30, 2.70), fan_paint())
    a, b = place("Snoop", (0, .42, -.02)), place("Snoop", (.10, 2.55, -.22)); cr.add("SnoopMask", mesh.sweep([a, a * .6 + b * .4, b], [.36, .25, .03], 7), banded([a, b], K, R, .42))
    a, b = place("Domino", (1.28, -.05, .0)), place("Domino", (2.05, -.35, -2.1)); cr.add("DominoMask", mesh.rod(a, b, .085, .10, 6), spiral_rod())
    # ---- the bite
    cr.add("Head", teeth(), flat(W)); cr.add("Jaw", teeth(True), flat(W)); cr.add("Jaw", gullet(), flat(R * .8)); cr.add("Jaw", mesh.rod(place("Biter", (-1.5, -.15, -.95)), place("Biter", (1.5, -.15, -.95)), .14, n=6) + sum((mesh.rod(place("Biter", (k * 1.36, -.15, -.90)), place("Biter", (k * 1.25, .02, -1.60)), .13, n=5) for k in (-1, 1)), None), flat("#0f0b0a")); cr.add("Glow_Eyes", eyes(), eye_paint, on="Head")
    # ---- legs
    cr.pair("*Thigh", thigh, tights, crease=30); cr.pair("*Shin", shin, stockings, crease=30); cr.pair("*Boot", boot, boot_paint, crease=35); cr.pair("*Boot", platform(), layers, crease=20)
    cr.pair("*Thigh", torn_ring(HIP * .30 + KNE * .70, KNE - HIP, .74, 1.12, .62, 12, seed=3), two_sided(R, K, HIP * .4 + KNE * .6, KNE - HIP)); cr.pair("*Boot", torn_ring(ANK + A(0, .02, .30), KNE - ANK, .54, .86, .55, 11, seed=4), two_sided(K, C, ANK, KNE - ANK))
    # ---- ties and torn posters
    for i, (part, a, b, up, L, curl, col) in enumerate(ties()): cr.add(part, curl_flap(a, b, *up, L, curl, i, 3, 5, 10, .07, .16), flat(col))
    return cr
