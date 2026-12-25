"""Iceblock Ike: a pair of ice tongs thirteen studs tall that walks on its points, with the iceman who used to swing them frozen into the crossing.
Bowed legs below, long thin arms ending in iron rings above, half a block of ice still stuck on the right point, the left one bare."""
from kit import *
from tongs import *
from rig import add_leg, add_arm
import moves

RIV = A(0, 0, 5.6)                                                                       # the rivet: everything crosses here
HIP, KNEE, ANK = (.74, 0, 4.78), (2.92, .34, 2.80), (2.80, 0, 1.18)
SHO, ELB, WRI, RING = (1.25, 0, 7.35), (2.36, 0, 9.16), (2.92, 0, 10.52), (3.11, 0, 11.76)
R1, R2 = 1.01, .225                                                                      # ring: middle radius, thickness
NECK = (0, -.52, 7.95)
SCARF = (-.45, -.62, 7.93)
TWIST = 24                                                                               # degrees the rings are turned out of the plane of the tongs


def past(p, before, d):
    """A point d studs further on than p, coming from `before`: bars run on through their joints."""
    p, b = A(*p), A(*before); return p + (p - b) / np.linalg.norm(p - b) * d


def skeleton():
    g = Rig("biped", 13.0); g.size = dict(head=.80, H=13.0, hip_z=HIP[2]); wide = dict(x=(-200, 200), y=(-100, 100), z=(-200, 200))
    g.add("Root", None, RIV, "LowerTorso", dict(x=(-60, 120), y=(-60, 60), z=(-45, 45)), r=.8)
    g.add("Waist", "Root", RIV, "UpperTorso", dict(x=(-48, 34), y=(-35, 35), z=(-22, 22)), r=.8)
    g.add("Neck", "Waist", NECK, "Head", dict(x=(-35, 35), y=(-50, 50), z=(-30, 30)), r=.42); g.heads.append(dict(neck=None, head="Neck", jaw=None, lag=0.0, side=1))
    g.add("Scarf", "Neck", SCARF, limits=dict(x=(-100, 100), y=(-80, 80), z=(-80, 80)), r=.17, dangle=dict(stiff=1.7, damp=.28, hang=.55, max=70, clear=False))
    for s, n in ((-1, "Left"), (1, "Right")):
        m = lambda p: (p[0] * s, p[1], p[2])
        g.add(n + "UpperArm", "Waist", m(SHO), limits=wide, r=.40); g.add(n + "LowerArm", n + "UpperArm", m(ELB), limits=dict(x=(-60, 60), y=(-60, 60), z=(-60, 60)), r=.34); g.add(n + "Hand", n + "LowerArm", m(WRI), limits=dict(x=(-60, 60), y=(-60, 60), z=(-60, 60)), r=.26)
        g.arms.append(dict(side=s, sh=n + "UpperArm", el=n + "LowerArm", wr=n + "Hand", hand=n + "Hand", lag=0.0, gain=1.0, splay=0.0))
        add_leg(g, n, "Root", m(HIP), m(KNEE), m(ANK), (.42, .36, .32), 1.30 if s > 0 else .80, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5, hinge=(1, 0, 0), limits=(dict(x=(-120, 120), y=(-80, 80), z=(-90, 90)), dict(x=(-150, 40), y=(-8, 8), z=(-8, 8)), dict(x=(-125, 125), y=(-80, 80), z=(-90, 90))))
    return g


def make():
    rig = skeleton(); st = style("frost", look=Look(ao=.56, cav=.42, edge=.48, top=.18, cool=(.84, .95, 1.14), relief=.5))
    cr = Creature("Iceblock Ike", rig, st, kind="boss", asym="half a block of ice is stuck on the point of its RIGHT leg; the left leg ends in a bare iron fork, and the scarf blows out over its LEFT shoulder",
                  clips=dict(walk=moves.walk, slam=None, sweep=None, clap=moves.clap, stamp=moves.stamp, stagger=moves.stagger, death=moves.death), hero=dict(clip="stamp", t=1.5, yaw=-30, pitch=2, attack="clap", size=(900, 960)))
    ICE, PALE = lit_ice(RIV + A(0, .3, 0), 1.45, 3, .6, deep="#2f6a98", base="#8fc3df", violet="#6f86d8"), lit_ice(RIV, .1, 11, 0, deep="#3f79a6", base="#9fcbe2", violet="#7c93dc"); CIC = icicle_ice(seed=5); q = np.random.default_rng(7); iron = lambda s, f=.45: forged(s, f)

    # ---------------------------------------------------------------- iron: the crossing
    for part, end, mid, s0 in (("LowerTorso", HIP, (.42, 0, 5.22), 1), ("UpperTorso", SHO, (.66, 0, 6.52), -1)):
        for s in (1, -1):                                                                # the bar of the right leg runs on into the left arm and passes behind; the other one passes in front
            y = -.26 * s * s0; m = lambda p, yy=0.0: (p[0] * s, p[1] + yy, p[2]); cr.add(part, bar([(0, y, 5.6), m(mid, y * .8), m(past(end, mid, .24))], [.35, .30, .25]), iron(3 + s), crease=32)
    cr.add("LowerTorso", mesh.lathe((0, -.60, 5.6), (0, .56, 5.6), [(0, .62), (.06, .74), (.94, .74), (1, .64)], 14), iron(8, .3), crease=30)
    cr.add("LowerTorso", mesh.ring((0, .58, 5.6), .74, .12, (0, 1, 0), 14, 5), iron(9, .3), crease=45)
    cr.add("UpperTorso", mesh.rod((0, -.52, 5.6), (0, .48, 5.6), .50, n=10), iron(10, .3), crease=30)
    cr.add("Weak_Rivet", mesh.lathe((0, .40, 5.6), (0, 1.06, 5.6), [(0, .64), (.30, .64), (.62, .54), (.86, .32), (1, 0)], 12), rivet_paint(RIV, 4), on="LowerTorso", note="the violet rivet where the bars cross; wide open while he sags after a stagger")

    # ---------------------------------------------------------------- iron: legs
    leg = lambda s: (lambda p: (p[0] * s, p[1], p[2]))
    for s, n in ((-1, "Left"), (1, "Right")):
        m = leg(s); sd = 20 * (s > 0)
        cr.add(n + "UpperLeg", bar([m(past(HIP, (1.45, .10, 4.42), .24)), m((1.45, .10, 4.42)), m((2.30, .25, 3.72)), m(past(KNEE, (2.30, .25, 3.72), .20))], [.26, .27, .27, .25]), iron(12 + sd), crease=32)
        cr.add(n + "UpperLeg", collar(m((1.62, .13, 4.31)), m((.85, .12, -.55)), .36, .15), iron(13 + sd), crease=30)
        cr.add(n + "LowerLeg", bar([m(KNEE), m((3.14, .26, 2.18)), m((3.10, .10, 1.62)), m(past(ANK, (3.10, .10, 1.62), .18))], [.25, .24, .23, .22]) + knuckle(m(KNEE), (1, 0, 0), .40, .33), iron(14 + sd), crease=32)
    cr.add("RightFoot", bar([ANK, (2.55, 0, 1.00), (2.05, 0, .92), (1.5, 0, .95)], [.27, .30, .24, .10]) + knuckle(ANK, (1, 0, 0), .34, .28), iron(40), crease=32)
    cr.add("RightFoot", half_block(.42, 2.62, 1.34, 2.30, seed=11), block_ice((1.7, 0, 1.15), 2), crease=20)
    cr.add("RightFoot", join([crystal((.95, .55, 1.7), (.35, .85, 2.95), .30, 5, 3, tip=.55), crystal((1.0, -.6, 1.6), (.55, -.95, 2.65), .26, 5, 4, tip=.55), crystal((.9, .2, .5), (-.25, .55, .72), .26, 5, 5, tip=.5), crystal((.9, -.5, .45), (-.10, -.8, .40), .24, 5, 6, tip=.5)]), PALE, crease=1)
    cr.add("Glow_BlockCrack", join([crystal((1.35, -1.12, .62), (.62, -.45, .80), .17, 4, 8, tip=.5), crystal((1.30, -.55, .86), (.72, .22, 1.12), .20, 4, 9, tip=.5), crystal((1.30, .15, 1.10), (.70, .92, 1.50), .19, 4, 10, tip=.5), crystal((1.35, .30, .95), (.66, .55, .42), .15, 4, 12, tip=.5)]), glow_ice(seed=9), on="RightFoot", ball=False)
    m = leg(-1)
    cr.add("LeftFoot", sum(bar([m(ANK), m((2.62, y * .30, .82)), m((2.28, y * .75, .42)), m((1.62, y * 1.02, .015))], [.27, .24, .19, .035]) for y in (.86, -.86)) + knuckle(m(ANK), (1, 0, 0), .36, .30), iron(41), crease=32)
    cr.add("LeftFoot", join([chunk((-2.45, 0, .74), (.34, .48, .28), 10, 61), icicle((-2.35, .1, .72), .52, .12, (.05, 0), 4, 5), icicle((-2.5, -.25, .72), .40, .10, (0, 0), 4, 6)]), PALE, crease=1)

    # ---------------------------------------------------------------- iron: arms and rings
    for s, n in ((-1, "Left"), (1, "Right")):
        m = leg(s); sd = 20 * (s > 0)
        cr.add(n + "UpperArm", bar([m(past(SHO, (1.86, 0, 8.24), .24)), m((1.86, 0, 8.24)), m(past(ELB, (1.86, 0, 8.24), .2))], [.26, .25, .24]), iron(16 + sd), crease=32)
        cr.add(n + "LowerArm", twisted(m(ELB), m(past(WRI, ELB, .2)), .27, 1.25) + knuckle(m(ELB), (0, 1, 0), .37, .29), iron(17 + sd), crease=28); d = A(*WRI) - A(*ELB)
        cr.add(n + "LowerArm", collar(m(A(*WRI) - d * .16), m(d), .35, .12) + collar(m(A(*ELB) + d * .30), m(d), .33, .09), iron(18 + sd), crease=30)
        ax = A(*(rot(0, 0, 0) @ v(np.sin(np.radians(TWIST)) * s, np.cos(np.radians(TWIST)), 0))); c = A(*m(RING)); b = A(*m(WRI))
        cr.add(n + "Hand", mesh.ring(c, R1, R2, ax, 20, 6) + mesh.lathe(b - (c - b) * .10, b + (c - b) * .34, [(0, .22), (.25, .33), (.6, .33), (1, .20)], 8) + mesh.ball(b, .30, 8, 4), iron(19 + sd, .5), crease=40)

    # ---------------------------------------------------------------- the ice that holds him in the crossing
    low = [chunk((0, -.48, 5.00), (1.26, .98, 1.02), 15, 21), chunk((-.46, -.62, 4.34), (.82, .84, .74), 12, 22), chunk((.50, -.66, 4.22), (.78, .80, .70), 12, 23)]
    cr.add("LowerTorso", join(low + [crystal((-.62, -.55, 4.5), (-.92, -.45, 3.12), .30, 5, 24, tip=.45), crystal((.35, -.8, 4.2), (.50, -.72, 3.0), .32, 5, 25, tip=.45), crystal((-.12, -.30, 4.2), (-.16, -.12, 2.55), .32, 5, 26, tip=.42), crystal((.85, -.6, 4.9), (1.62, -.95, 3.95), .28, 5, 27, tip=.5)]), ICE, crease=1)
    top = [chunk((0, -.55, 6.32), (1.34, .96, .82), 15, 31), chunk((-.75, -.95, 6.75), (.72, .66, .70), 11, 32), chunk((.78, -1.0, 6.62), (.70, .66, .72), 11, 33)]
    cr.add("UpperTorso", join(top + [crystal((-.95, .05, 6.45), (-1.72, .42, 6.05), .24, 5, 34, tip=.5), crystal((.95, .10, 6.35), (1.62, .50, 6.62), .24, 5, 35, tip=.5), crystal((.45, .15, 6.55), (.66, .72, 7.25), .20, 5, 36, tip=.5)]), ICE, crease=1)
    cr.add("Armor_IceBib", join([chunk((0, .16, 6.90), (.86, .42, .62), 14, 37), crystal((-.40, .12, 6.95), (-.74, .58, 7.60), .25, 5, 46, tip=.5), crystal((.30, .14, 7.0), (.50, .66, 7.72), .24, 5, 47, tip=.5), crystal((-.02, .2, 6.95), (-.12, .72, 7.50), .20, 5, 48, tip=.5)]), lit_ice(RIV + A(0, .2, .2), 1.25, 21, .55, deep="#3a77a5", base="#9ccbe3", violet="#6f86d8"), on="UpperTorso", crease=1)
    cr.add("LowerTorso", join([chunk((-.66, -.02, 4.70), (.58, .52, .52), 11, 28), chunk((.70, .02, 4.62), (.54, .50, .54), 11, 29), chunk((.02, .10, 4.40), (.66, .52, .56), 12, 30)]), ICE, crease=1)
    glow = glow_ice(seed=6); cr.add("Glow_Core", seams(low + [top[0]], .55, .07), glow, on="LowerTorso", tris=420, ball=False)
    cr.add("Armor_IceCrest", join([crystal((-.85, -1.00, 6.7), (-1.95, -1.50, 8.65), .42, 5, 41, tip=.5), crystal((-.32, -1.10, 6.9), (-.85, -1.55, 9.55), .44, 6, 42, tip=.5), crystal((.40, -1.10, 6.9), (.62, -1.60, 9.10), .42, 5, 43, tip=.5), crystal((.95, -1.00, 6.6), (2.00, -1.45, 8.10), .38, 5, 44, tip=.5)]), PALE, on="UpperTorso", crease=1)

    # ---------------------------------------------------------------- the iceman
    moves.LOW = None; man(cr, rig, st, iron)
    # ---------------------------------------------------------------- icicles and frozen lumps on the iron
    for s, n in ((-1, "Left"), (1, "Right")):
        m = leg(s); r_ = np.random.default_rng(50 + s)
        cr.add("Armor_%sElbowIce" % n, join([chunk(m((2.42, .02, 9.02)), (.50, .46, .42), 11, 70 + s), chunk(m((2.02, .05, 8.72)), (.36, .34, .34), 9, 72 + s)] + [icicle(m((x, y, z)), l, .13, (0, 0), 4, int(r_.integers(99))) for x, y, z, l in ((2.05, .1, 8.55, .75), (2.32, -.12, 8.75, 1.15), (2.58, .1, 8.85, .62))]), PALE, on=n + "LowerArm", crease=1)
        cr.add(n + "Hand", join(icicle(A(*m(RING)) + A(x, 0, -np.sqrt(max(R1 ** 2 - x * x, 0)) - .12), l, .11, (0, 0), 4, int(r_.integers(99))) for x, l in ((-.45, .42), (-.12, .72) if s > 0 else (-.10, .36), (.35, .5))), CIC, crease=1)
    cr.add("Armor_LeftKneeIce", join([chunk((-2.95, .36, 2.92), (.58, .52, .50), 12, 80)] + [icicle((x, .36 + y, 2.65), l, .14, (0, 0), 4, 81) for x, y, l in ((-3.15, .1, .85), (-2.80, -.15, 1.05))]), PALE, on="LeftUpperLeg", crease=1)
    return cr


def man(cr, rig, st, iron):
    """Small and thick: canvas coat, leather shoulder, scarf up to the nose, a peaked cap with one ear flap frozen straight out."""
    COAT = rimed(st("cloth", 3, base="#2c3558", dirt="#c3d2e2", stain="#1d2140", fade=.25), .55, 4); LEATHER = rimed(st("leather", 5, base="#4e342a", worn="#9a7458"), .45, 6); CAP = rimed(st("cloth", 9, base="#2b3a55", dirt="#c9d8e6", stain="#1b2438"), .5, 10); FUR = st("fur", 11, base="#8f8ba0", tip="#eef4fa", dark="#4b4660", flow=(0, .2, -1)); 
    body = lambda P: smin(ellipsoid(P, (0, -.60, 6.85), (1.02, .78, 1.10)), smin(capsule(P, (-.86, -.42, 7.46), (.86, -.42, 7.46), .40), ellipsoid(P, (0, -.86, 7.35), (.82, .55, .62)), .25), .25)
    cr.add("UpperTorso", lambda P: body(P) + .035 * np.sin(P[:, 2] * 9 + 2 * np.sin(P[:, 0] * 2.2)) * step(7.6, 6.4, P[:, 2]), COAT, detail=1.3, ball=False)
    cr.add("UpperTorso", lambda P: smax(onion(body(P) - .07, .06), smax(-(P[:, 0] + .28), 6.95 - P[:, 2] + .25 * P[:, 0], .05), .04), LEATHER, detail=.6)      # leather shoulder pad, left
    # sleeves and mitts, frozen round the bars
    a, b, h = v(1.12, -.16, 7.44), v(1.84, -.06, 8.36), v(2.03, 0, 8.66)
    cr.pair("*UpperArm", lambda P: smin(capsule(P, a, b, .43, .36), sphere(P, a + v(-.05, -.02, .06), .47), .1) + .03 * np.sin((P @ unit(b - a)) * 13), COAT, detail=1.1, ball=False)
    cr.pair("*UpperArm", mesh.lathe(b - unit(b - a) * .14, b + unit(b - a) * .10, [(0, .42), (.2, .49), (.8, .49), (1, .40)], 10), FUR, crease=60)
    mitt = lambda P: smin(smin(ellipsoid(P, h, (.36, .38, .30), rot(0, 32, 0)), capsule(P, h + v(-.12, .26, .02), h + v(.16, .32, .20), .13), .06), capsule(P, h + v(-.22, .10, .12), h + v(.02, .22, .34), .12), .05)
    cr.pair("*UpperArm", mitt, LEATHER, detail=.7, ball=False)
    # head
    c = v(0, -.30, 8.60); g = lambda *p: c + v(*p); FACE = st("skin", 12, base="#b7cbe2", dark="#6f86b4", bruise="#9a80c4", blotch="#dfeaf5")
    def face(P):
        q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1); d = ellipsoid(P, c, (.64, .60, .68)); d = smin(d, sphere(q, g(.31, .30, -.18), .28), .14); d = smin(d, capsule(q, g(0, .53, .20), g(.40, .40, .16), .115, .10), .07); d = sub(d, sphere(q, g(.235, .68, .03), .19), .05); return smin(d, ellipsoid(P, g(0, .66, -.13), (.135, .15, .125)), .05)
    cr.add("Head", face, over(FACE, lambda P, N, k, col: mix(mix(col, hx("#a679b8"), step(.24, .10, length(P - g(0, .74, -.13))) * .7), hx("#1c1838"), step(.24, .15, length(np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - g(.235, .58, .03))) * .92)), detail=1.6)
    cr.add("Glow_Eyes", sum(mesh.ball(g(s * .245, .54, .02), (.175, .10, .082), 10, 6, rot(0, -s * 20, 0)) for s in (-1, 1)), ("glow", dict(hot="#f3e6ff", mid="#c08cff", cool="#7b35f0")), on="Head")
    cr.add("Head", sum(mesh.shard(g(s * (.10 + .13 * i), .60 - .05 * i, .25 - .01 * i), g(s * (.40 + .09 * i), .52 - .06 * i, .12 - .03 * i), .05, 4, i) for s in (-1, 1) for i in range(3)) + sum(mesh.loft([[g(s * .045, .64, .035), g(s * .045, .75, .11), g(s * .06, .58, .25)], [g(s * .27, .60, .10), g(s * .28, .72, .19), g(s * .28, .54, .33)], [g(s * .55, .38, .22), g(s * .57, .45, .32), g(s * .55, .32, .40)]]) for s in (-1, 1)), icicle_ice(seed=3), crease=1, shadow=False)      # brows of frost, drawn down in the middle
    wrap = lambda z, y, a, b, r, k, f=.80: (lambda P: torus(P * v(1, 1, f), g(0, y, z) * v(1, 1, f), a, r, rot(k, 0, 0), (1, b)))
    cr.add("Head", wrap(-.50, .00, .58, 1.0, .20, -9), knit(c, seed=1), detail=1.1); cr.add("Head", wrap(-.84, -.06, .68, .92, .235, 5), knit(c + v(0, -.1, 0), n=12, seed=2), detail=1.1)
    cr.add("Head", lambda P: ellipsoid(P, g(-.40, .48, -.86), (.24, .20, .27), rot(0, 20, 0)), knit(c, n=9, seed=3), detail=.4)      # the knot
    tail = (((-.36, -.50, 7.92), .19), ((-.62, -.86, 8.00), .22), ((-.98, -1.42, 8.12), .27), ((-1.02, -2.10, 7.86), .30), ((-1.46, -2.78, 8.12), .32), ((-1.40, -3.45, 7.96), .34))
    cr.add("Scarf", mesh.sheet([[A(*p) + A(0, 0, k * w) + A(.12 * k * (1 if i % 2 else -1), 0, 0) for k in (-1, 0, 1)] for i, (p, w) in enumerate(tail)], .15), knit((0, 0, 0), along=(-.3, -1, 0), wide=.34, seed=4), crease=50)
    cr.add("Scarf", join(mesh.spike(A(-1.40, -3.40, 7.96 + dz), A(-1.44, -3.85 - .1 * (i % 2), 7.92 + dz * 1.2), .10, 4) for i, dz in enumerate((-.27, -.09, .09, .27))), "#cfd6e0", crease=50)
    # cap: band, slouched crown, peak, badge, flaps
    M_ = rot(9, 0, -4); cap = lambda m: m.at(c + v(0, -.02, .22), M_)
    cr.add("Head", cap(mesh.lathe((0, 0, 0), (0, 0, .92), [(0, .70), (.06, .735), (.26, .735), (.30, .71)], 14)), LEATHER, crease=38)
    cr.add("Head", lambda P: ellipsoid(P, c + v(-.10, -.10, .74), (.92, .88, .36), rot(6, -9, 0)) + .03 * np.sin(np.arctan2(P[:, 1] - c[1], P[:, 0]) * 8), CAP, detail=1.0)
    cr.add("Head", cap(mesh.sheet([[(np.sin(t) * (.66 + r * .06), np.cos(t) * .62 + r * (.10 + .42 * np.cos(t)), .10 - .16 * r - .10 * np.sin(t) ** 2) for t in np.radians(np.linspace(-68, 68, 9))] for r in (0, .5, 1.0)], .09)), LEATHER, crease=50)
    flap = [(-.22, 0), (.26, 0), (.32, -.35), (.20, -.78), (.02, -.90), (-.18, -.72), (-.27, -.32)]
    cr.add("Head", mesh.plate(flap, .17, ch=.05).at(g(.72, -.06, .26), rot(0, 0, 90) @ rot(-9, 0, 0), 1.12), FUR, crease=50)
    cr.add("Head", mesh.plate(flap, .17, ch=.05).at(g(-.66, -.08, .28), rot(0, 0, 90) @ rot(66, 10, 0), 1.2), FUR, crease=50)
    cr.add("Head", cap(chunk((-.10, -.10, .84), (.70, .66, .22), 13, 91)), st("snow", 4, base="#e4eef6", shade="#8fb0d2"), crease=25)
    cr.add("Head", join(icicle(cap_pt(c, M_, p), l, .055, (0, 0), 4, i) for i, (p, l) in enumerate((((-.42, .92, -.06), .24), ((-.12, 1.10, -.03), .34), ((.20, 1.08, -.03), .22), ((.46, .90, -.06), .30)))), icicle_ice(seed=8), crease=1, shadow=False)


def cap_pt(c, M, p): return np.asarray(c, float) + np.asarray(M, float) @ A(*p) + A(0, -.02, .22)
