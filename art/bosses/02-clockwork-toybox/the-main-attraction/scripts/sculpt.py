"""The Main Attraction: a giant horseshoe magnet lying on its side, open to the front, on six small legs torn off six different toys."""
from kit import *
from toylib import *
from magnet import *
import scrap, legs, moves
from legs import KINDS

HIPS = dict(Front=(1.30, 3.72, 3.06), Mid=(1.35, .55, 3.06), Hind=(1.28, -2.55, 3.14))
KNEES = dict(Front=(2.92, 3.88, 2.04), Mid=(2.74, .50, 2.04), Hind=(2.62, -2.98, 2.04))
FEET = dict(Front=(2.80, 3.80, .66), Mid=(2.52, .36, .66), Hind=(2.48, -3.05, .72))
TOE = dict(RightFront=1.30, LeftFront=.72, RightMid=1.25, LeftMid=1.0, RightHind=.85, LeftHind=.80)
UP, LOW = BAR                                                                                # middle heights of the two arms
HINGE = dict(LeftUpperScrap=(-2.16, FACE - .55, UP), RightUpperScrap=(2.16, FACE - .55, UP), TopScrap=(0, FACE - .60, UP + (RO - RI) / 2 + .16), LeftLowerScrap=(-2.16, FACE - .55, LOW), RightLowerScrap=(2.16, FACE - .55, LOW))


WIDE = dict(x=(-140, 140), y=(-80, 80), z=(-140, 140)); LOOSE = dict(x=(-170, 170), y=(-85, 85), z=(-170, 170))


def make_rig():
    g = Rig("multi", 12.5); g.size = dict(height=12.5, body=3.05, reach=3.0, hips=1.3, knee=2.0, thin=1.0)
    g.add("Root", None, (0, -1.0, 7.0), "Body", dict(x=(-120, 60), y=(-180, 180), z=(-120, 120)), r=1.2)
    phase = dict(RightFront=.02, LeftMid=.06, RightHind=.96, LeftFront=.53, RightMid=.48, LeftHind=.56)
    for e in ("Front", "Mid", "Hind"):
        for s, n in ((-1, "Left"), (1, "Right")):
            m = np.array([s, 1, 1]); add_leg(g, n + e, "Root", np.array(HIPS[e]) * m, np.array(KNEES[e]) * m, np.array(FEET[e]) * m, (.42, .34, .28), toe=TOE[n + e], phase=phase[n + e], limits=(WIDE, WIDE, LOOSE))
    for n, p in HINGE.items(): g.add(n, "Root", p, limits=dict(x=(-60, 100), y=(-100, 100), z=(-40, 40)), r=.22)
    return g


def whiskers(side, up):
    """Scrap that stands off one side of a pole: written for x > 0, all of it starts on the hinge line."""
    z = UP if up else LOW; c = np.array([2.16, FACE - .55, z]); P = lambda h, o=0: c + (o, 0, h); D = lambda out, front, rise: (out, front, rise); s = 1 if side > 0 else -1; S = scrap
    if up and s > 0: rows = dict(steel=[S.nail(P(1.15), D(.75, 1, .70), 2.2, .12), S.screw(P(.55), D(.95, 1, .28), 2.2, .16), S.nail(P(-.05), D(.8, 1, -.12), 1.75, .11, True), S.nail(P(-1.0), D(.95, 1, -.52), 2.0, .115)], brass=[S.key(P(.10, .02), D(1.2, .75, .12), 1.9, (0, -.3, 1), .11)], red=[S.spanner(P(-.55), D(.75, 1, -.35), 2.2, (1, -.6, 0))])
    elif up: rows = dict(steel=[S.fork(P(1.05), D(.8, 1, .62), 2.3, (1, -.5, 0)), S.nail(P(.45), D(.7, 1, .32), 2.2, .12), S.bolt(P(-.45), D(1.1, 1, -.2), 1.75, .19), S.nail(P(-1.05), D(.7, 1, -.62), 2.2, .115)], brass=[S.gear(P(.25) + (.62, .62, .1), (1, -.55, .3), .62, .17, 9)], rusty=[S.spring(P(-.75), D(1.0, .9, -.6), 1.7, .25, .06, 5), S.nail(P(.0), D(1, .55, .05), 1.6, .11, True)])
    elif s > 0: rows = dict(steel=[S.nail(P(1.05), D(.95, 1, .50), 2.0, .115), S.bolt(P(.55), D(.9, 1, .22), 1.8, .19), S.spoon(P(-.30), D(.85, 1, -.08), 2.3, (1, -.5, .2)), S.nail(P(-.95), D(.9, 1, -.36), 2.0, .12)], brass=[S.gear(P(.05) + (.55, .50, 0), (1, -.6, -.2), .55, .16, 8)], rusty=[S.screw(P(-.60), D(1.25, .8, -.25), 1.8, .16)])
    else: rows = dict(steel=[S.screw(P(1.0), D(.8, 1, .42), 2.2, .16), S.nail(P(.45), D(1.1, 1, .20), 1.9, .12, True), S.nail(P(-.40), D(.7, 1, -.10), 2.3, .12), S.spanner(P(-.85), D(1.0, 1, -.30), 2.0, (1, -.7, 0))], brass=[S.key(P(.10), D(.9, 1, .05), 2.1, (.3, -.3, 1), .11)], rusty=[S.nail(P(.75), D(1.3, .7, .30), 1.6, .12)])
    return rows


def crest():
    """Nails and a screw standing off the top of the upper pole."""
    c = np.array([0, FACE - .60, UP + (RO - RI) / 2 + .16]); S = scrap; P = lambda x: c + (x, 0, 0)
    return dict(steel=[S.nail(P(-1.55), (-.35, 1, .62), 1.9, .12), S.nail(P(-.35), (-.10, 1, .66), 2.2, .13), S.screw(P(.60), (.15, 1, .50), 2.1, .17), S.nail(P(1.65), (.45, 1, .70), 1.7, .12, True)], rusty=[S.nail(P(.05), (.05, 1, .30), 1.7, .12), S.bolt(P(1.15), (.25, 1, .85), 1.45, .18)], brass=[S.jack(P(-.95) + (0, .35, .42), .50, rot(20, 30, 10), .07)])


def filings(c, half, seed=0):
    """Fur of iron filings along a hinge line: a dark, prickly lump that hides where the scrap is rooted."""
    rnd = np.random.default_rng(seed); c = np.asarray(c, float); half = np.asarray(half, float); ax = half / np.linalg.norm(half); out = mesh.lathe(c - half, c + half, [(0, .10), (.12, .26), (.5, .31), (.88, .26), (1, .10)], 6)
    for i in range(13):
        t = -1 + 2 * (i + .5) / 13; p = c + half * t * .95; a = rnd.uniform(-.30, 1.35); f = np.array([0, 1.0, 0]); o = np.array([np.sign(c[0]) or 0, 0, 0]) if abs(ax[2]) > .5 else np.array([0, 0, 1.0]); d = f * math.cos(a) + o * math.sin(a) + ax * t * .6; out = out + mesh.spike(p, p + unit(d) * rnd.uniform(.42, .72), .10, 4)
    return out


MET = dict(steel=lambda i: steel("#8b8e8b", i, .30), brass=lambda i: brass(i, .10), rusty=lambda i: steel("#6b5a4c", i, .8), red=lambda i: enamel(RED, chip=.6, seed=i), blue=lambda i: enamel("#2c5873", chip=.55, seed=i))
IRON = ("metal", dict(base="#2c2e33", rust="#4a3426", dark="#131418", shine="#8d939a", rusty=.35, wear=.5))


def make():
    rig = make_rig(); st = style("toybox")
    cr = Creature("The Main Attraction", rig, st, asym="the soldier's boot is its RIGHT front leg and the horse's hoof its LEFT front leg; the tin engine sticks to the RIGHT side of the bend", clips=moves.CLIPS, hero=dict(clip="slam", t=2.25, yaw=-48, pitch=2, attack="slam"))

    # ---- the magnet
    cr.add("Body", slab(-.62, .62), polished("#74777a", 1, .4, .8))
    cr.pair("*Panel", arm_side(.80, 1.72, HW), enamel_red(6), on="Body")
    cr.add("Glow_Seams", mesh.plate(outline(.24, False, Y1 - .4), 1.8).at((0, 0, 0), SX), "glow", on="Body", uv=.35)
    crack = [polar_(k * RO * .985, g) for k, g in CRACK]; mid = [polar_(4.60, g) for g in (146, 141, 136, 131, 127)]
    cr.add("Weak_Crack", mesh.plate(crack[:-1] + [crack[-1]] + mid[1:-1], 3.30).at((0, 0, 0), SX), ("glow", dict(hot="#f2fffb", mid="#5fe9d6", cool="#18a7a6", freq=1.4)), on="Body")
    for n, z in (("UpperPole", UP), ("LowerPole", LOW)): cr.add(n, shoe(z, int(z)), pole_paint(z, 7 + int(z)), on="Body")
    ring = lambda *a: [polar_((RO + RI) / 2, q) for q in a]; arms = [(1.35, UP), (1.35, LOW)]
    for s, b in ((1, ring(100, 166, 250) + arms), (-1, ring(100, 252) + arms)): cr.add("Body", sum((bolt_((s * HW, y, z), s) for y, z in b), None), brass(3, .15))
    cr.add("Armor_Strap", strap(112, 161, RO + .05, 2.2), enamel(CREAM, chip=.55, seed=9), on="Body"); cr.add("Armor_Strap", sum((bolt_at(polar_(RO + .08, a), a, x) for a in (114.5, 158.5) for x in (-.72, .72)), None), brass(4))

    # ---- toys and scrap that cling to the iron
    y, z = polar_((RO + RI) / 2 + .10, 206); go = np.array([0, math.cos(math.radians(116)), math.sin(math.radians(116))]); up_ = np.array([1.0, 0, 0]); R = np.stack([np.cross(go, up_), go, up_], 1)
    for m, q in scrap.engine((HW - .06, y, z), R, 1.25).items(): cr.add("Scrap_Engine", q, MET[m](11), on="Body")
    y, z = polar_((RO + RI) / 2 + .05, 183); cr.add("Scrap_Toys", scrap.cymbal((-HW + .02, y, z), (-1, 0, 0), 1.12), brass(13, .3), on="Body")
    cr.add("Scrap_Toys", scrap.horseshoe((HW + .08, 2.75, UP - .10), (1, 0, 0), .62, .10, 28) + scrap.horseshoe((-HW - .08, 2.70, LOW + .10), (-1, 0, 0), .58, .10, -140), steel("#7d7f7e", 14, .5))
    cr.add("Scrap_Toys", scrap.gear((HW + .10, -.35, UP + .55), (1, 0, .0), .62, .20, 10) + scrap.gear((-HW - .10, -.15, UP - .30), (-1, 0, 0), .78, .20, 11), brass(15, .2))
    cr.add("Scrap_Toys", scrap.nail((.9, .5, UP + 1.20), (.25, -.35, 1), 1.25, .10, True) + scrap.nail((-1.1, 1.55, UP + 1.20), (-.30, .25, 1), 1.35, .11) + scrap.bolt((1.35, 2.7, UP + 1.15), (.2, -.2, 1), 1.0, .17), steel("#8b8e8b", 16, .4))

    # ---- scrap
    for n, p in HINGE.items():
        rows = crest() if n == "TopScrap" else whiskers(1 if "Right" in n else -1, "Upper" in n); cr.add(n, filings(p, (1.75, 0, 0) if n == "TopScrap" else (0, 0, 1.35), len(n)), IRON)
        for i, (m, ps) in enumerate(rows.items()): q = sum(ps, None); cr.add(n, q.flip() if n.startswith("Left") else q, MET[m](i + 3 + len(n)))

    # ---- legs
    for n, fn in KINDS.items(): fn(cr, rig, n, 1 if n.startswith("Right") else -1)
    return cr


def bolt_at(yz, deg, x):
    a = math.radians(deg); d = np.array([0, math.cos(a), math.sin(a)]); c = np.array([x, *yz]); return mesh.rod(c - d * .05, c + d * .20, .21, n=6, ch=.04)
