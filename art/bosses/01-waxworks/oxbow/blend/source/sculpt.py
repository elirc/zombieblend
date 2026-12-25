"""Oxbow: a humped bull of old wax whose front legs melted away long ago.  It walks on its two horns like on a pair of calipers."""
from kit import *
from waxwork import *
import oxmoves

# ------------------------------------------------------------------ where things are (Blender axes, right side)
HR, HM, HT = v(1.12, 3.42, 8.35), v(3.52, 3.05, 6.35), v(1.85, 4.55, .235)                     # horn: root, halfway joint, tip
HORN = spline([HR, (2.02, 3.18, 9.22), (3.06, 2.98, 8.42), HM, (3.56, 3.28, 4.30), (3.00, 3.78, 2.05), HT], 6); HMI = 18
HRAD = np.interp(np.arange(len(HORN)) / (len(HORN) - 1), (0, .15, .5, .8, 1), (.80, .80, .67, .47, .24))
POLL = v(0, 3.25, 8.60); FACE = frame((0, 1.50, -4.4), (0, 1, 0)); FS = 1.10                  # the head hangs: local z runs down the face, y out of the forehead
W = lambda x, y, z: POLL + FACE @ v(x, y, z) * F(FS)                                          # a point of the face in the world
WELL = (POLL + v(0, -.18, .30), unit(v(0, .30, 1.0)))                                         # the candle well on top of the skull: middle of its floor, and the way it opens


def rig_():
    g = Rig("bull", 12.0); g.size = dict(head=1.5, height=12.0)
    g.add("Root", None, (0, -.3, 6.3), "Chest", dict(x=(-60, 60), y=(-180, 180), z=(-60, 60)), r=1.3)
    g.add("Spine", "Root", (0, -2.55, 5.15), "Hips", dict(x=(-32, 32), y=(-22, 22), z=(-20, 20)), r=1.15)
    g.add("Neck", "Root", (0, 1.55, 7.7), limits=dict(x=(-50, 60), y=(-45, 45), z=(-32, 32)), r=1.05)
    g.add("Head", "Neck", (0, 2.65, 7.85), limits=dict(x=(-50, 60), y=(-40, 40), z=(-32, 32)), r=.85)
    g.add("Jaw", "Head", W(0, -.78, 1.75), limits=dict(x=(-40, 10), y=(-8, 8), z=(-8, 8)), r=.32)
    g.heads.append(dict(neck="Neck", head="Head", jaw="Jaw", lag=0.0, side=1))
    for s, n in ((-1, "Left"), (1, "Right")):
        m = v(s, 1, 1); g.add(n + "HornUpper", "Head", HR * m, limits=dict(x=(-130, 130), y=(-90, 90), z=(-130, 130)), r=.62); g.add(n + "HornLower", n + "HornUpper", HM * m, limits=dict(x=(-90, 90), y=(-90, 90), z=(-90, 90)), r=.55)
        add_leg(g, n + "Hind", "Spine", (s * 1.12, -3.75, 4.05), (s * 1.62, -2.90, 2.62), (s * 1.50, -4.50, 1.45), (.72, .52, .40), .75, "Hoof", phase=.0 if s < 0 else .5, hinge=(1, 0, 0)); g.limit(n + "HindUpper", z=(-95, 95))
    g.add("Tail", "Spine", (0, -5.45, 5.45), limits=dict(x=(-60, 60), y=(-40, 40), z=(-50, 50)), r=.16, dangle=dict(stiff=.9, damp=.25, hang=.6, max=45))
    g.add("NoseRing", "Head", W(0, .26, 4.72), limits=dict(x=(-70, 70), y=(-50, 50), z=(-50, 50)), r=.12, dangle=dict(stiff=1.4, damp=.15, hang=.9, max=60, clear=False), open=True)
    g.add("Flame", "Head", WELL[0] + WELL[1] * .45, "Glow_Flame", limits=dict(x=(-70, 70), y=(-10, 10), z=(-60, 60)), r=.12, open=True, level=True)
    return g


# ------------------------------------------------------------------ body
def ytube(P, prof, e=2.0): q = [(y, 0, (a + b) / 2, w, (a - b) / 2) for y, a, b, w in prof]; return tube(P[:, [0, 2, 1]], q, e)      # a loft along y: rows (y, top, underside, half width)


BODY = [(-5.70, 5.25, 4.30, .50), (-5.20, 6.05, 3.70, 1.25), (-4.20, 6.50, 3.15, 1.72), (-3.25, 6.80, 3.15, 1.84), (-2.2, 8.10, 3.25, 2.05), (-1.2, 10.05, 3.40, 2.30), (-.2, 11.50, 3.60, 2.45), (.70, 11.90, 3.90, 2.40), (1.40, 11.30, 4.25, 2.20), (2.0, 10.15, 4.75, 1.88), (2.6, 8.95, 5.40, 1.45), (3.15, 8.10, 6.30, .80)]


def slump(P): t = step(8.0, 12.2, P[:, 2]); return P + np.stack([.75 * t, -.75 * t, 0 * t], 1).astype(F)      # the hump has sagged over to its left and forwards


def body(P):
    P = slump(P); d = smax(ytube(P, BODY, 2.15), np.maximum(-5.70 - P[:, 1], P[:, 1] - 3.05), .5); q = sym(P)
    d = smin(d, ellipsoid(q, (1.42, .95, 6.0), (1.30, 1.38, 2.05), rot(8, 12, 0)), .6)        # shoulders that carried front legs once
    d = smin(d, capsule(q, (1.62, 1.15, 5.0), (1.72, 1.35, 4.12), .92, .66), .45)             # all that is left of them
    d = smin(d, ellipsoid(q, (1.00, -4.1, 4.7), (1.05, 1.45, 1.45)), .5)                      # haunches
    return d + lumps(P, 3, .07, .55)


RIB = v(-2.25, -.95, 6.15)                                                                    # the hole in its left flank


def hole(P): return ellipsoid(P + F(.22) * (np.stack([noise(P, 1.1, i + 5) for i in range(3)], 1) - F(.5)), RIB, (1.05, 1.30, 1.42), rot(12, 0, 0))


def fringe(items, seed=1): return hang([(np.asarray(p, float), L, r) for p, L, r in items], seed, 1.25, .05, .60)


# ------------------------------------------------------------------ head
def face(P):
    q = local(P, POLL, FACE) / F(FS); s = sym(q)
    d = tube(q, [(-.75, 0, -.60, .80, .50), (-.1, 0, -.45, 1.12, .88), (.9, 0, -.38, 1.28, 1.00), (1.7, 0, -.36, 1.10, .94), (2.6, 0, -.26, .80, .74), (3.4, 0, -.16, .74, .64), (4.1, 0, -.12, .94, .72), (4.7, 0, -.14, .88, .62), (5.0, 0, -.18, .55, .40)], 2.3)
    d = smax(d, np.maximum(-.75 - q[:, 2], q[:, 2] - 4.98), .35)
    d = smin(d, ellipsoid(s, (.74, .30, .98), (.70, .44, .40), rot(0, 0, -16)), .26)          # heavy brows
    d = smin(d, ellipsoid(s, (.62, -.72, 2.2), (.50, .62, .95)), .35)                         # cheeks
    d = sub(d, ellipsoid(s, (1.00, .30, 1.50), (.46, .44, .40)), .10)                         # eye sockets
    d = smin(d, ellipsoid(s, (.86, .46, 1.20), (.62, .30, .30), rot(0, 0, -34) @ rot(0, 16, 0)), .22)               # lids that have slid half over the eyes
    d = smin(d, ellipsoid(s, (.90, .22, 2.12), (.46, .24, .24), rot(0, 0, -34)), .24)               # bags under them
    d = smin(d, torus(s, (.45, .40, 4.52), .24, .10, rot(68, 0, 24)), .10)                    # nostril rims
    d = sub(d, ellipsoid(s, (.45, .46, 4.52), (.20, .34, .17), rot(0, 0, 28)), .08)
    d = sub(d, curve(s, [(0, -.30, 5.02), (.42, -.36, 4.78), (.78, -.46, 4.05), (.92, -.40, 3.35), (.86, -.16, 2.95)], [.10, .10, .09, .08, .05]), .05)      # the long, sad line of the mouth
    return d * F(FS)


def well(P):                                                                                  # raised rim round the hollow where the horns meet
    c, ax = WELL; h = (P - c) @ ax; r = length(P - c - h[:, None] * ax); a = np.arctan2((P - c)[:, 0], (P - c)[:, 1])
    lip = .42 + .10 * np.sin(3 * a + .6) + .07 * np.sin(5 * a + 2); return smax(np.maximum(r - (1.02 + .10 * np.clip(-h, 0, 1.5)), h - lip), -h - 1.0, .16)


def hollow(P): c, ax = WELL; h = (P - c) @ ax; r = length(P - c - h[:, None] * ax); return smax(r - (.66 + .12 * h), -h, .12)


def horn(a, b):
    S, R = HORN[a:b + 1], HRAD[a:b + 1]; return lambda P: curve(P, S, list(R), 1)


def horn_paint():
    S = HORN.astype(F); n = len(S); base = waxy("#e6d7ab", "#8a5a24", "#fbf4da", soot=.0, under=.35, seed=4)

    def paint(P, N, c):
        q = P * v(np.sign(np.mean(P[:, 0])) or 1, 1, 1); t = np.zeros(len(P), F); best = np.full(len(P), 9e9, F)
        for i in range(n - 1):
            ab = S[i + 1] - S[i]; u = np.clip((q - S[i]) @ ab / (ab @ ab), 0, 1); d = length(q - S[i] - u[:, None] * ab); w = d < best; best = np.where(w, d, best); t = np.where(w, (i + u) / (n - 1), t)
        col = base(P, N, c); w = noise(P, 1.3, 8) * .035; ring_ = .5 + .5 * np.sin((t + w) * 88); col = mix(col, H_("#a8763a"), step(.62, .98, ring_) * step(.42, .04, t) * .60)      # growth rings near the root
        col = mix(col, H_("#b27a36"), step(.20, .0, t) * .55); s_ = fbm(P * v(3.2, 3.2, .5), 1.0, 5, 2); col = mix(col, H_("#c08a45"), step(.55, .72, s_) * .30)
        return mix(mix(col, H_("#8a5626"), step(.66, .86, t + w) * .80), H_("#2c1a10"), step(.80, .97, t + w) * .92)      # the ends are worn dark by the floor
    return paint


def knuckle(c, axis, r, h, n=14, rv=6):
    """A brass collar like a ball joint: round enough that the horn may bend inside it, with a raised rim on both sides."""
    c, a = np.asarray(c, float), unit(np.asarray(axis, float)); m = mesh.lathe(c - a * h, c + a * h, [(0, r * .80), (.06, r * 1.0), (.20, r * 1.02), (.25, r * .95), (.5, r * 1.04), (.75, r * .95), (.80, r * 1.02), (.94, r * 1.0), (1, r * .80)], n); M = frame(a)
    for i in range(rv): d = M @ (math.cos(2 * math.pi * (i + .5) / rv), math.sin(2 * math.pi * (i + .5) / rv), 0); m = m + mesh.rivet(c + d * r * 1.02, d, .10, 5)
    return m


def make():
    rig = rig_(); st = style("waxworks"); oxmoves.arm(rig, dict(root=HR, mid=HM, tip=HT)); rig.horn_line = (HORN, HRAD, HMI); rig.shapes = dict(Head=face, Chest=body, Hips=body)
    cr = Creature("Oxbow", rig, st, kind="boss", asym="the hole with the wire ribs is in its LEFT flank, and only its RIGHT ear is left", clips=oxmoves.CLIPS, hero=dict(clip="sweep", t=2.95, yaw=-42, pitch=5, attack="slam"), seed=2)
    under = waxy("#bd8437", "#4f270c", "#ecc272", soot=.22, seed=1); crust = waxy("#d3a955", "#87501d", "#f0d592", soot=.12, seed=6); pale = waxy("#e6d5a6", "#a87636", "#fdf5d9", soot=.0, seed=11); dark = ("plain", dict(base="#1c110a")); hoofc = ("wax", dict(base="#4c301b", deep="#1d0f07", light="#8a6238"))
    wire = ("metal", dict(base="#5a4c40", rusty=.55)); brass = ("verdigris", dict(base="#a87d31", green="#5b7a62", amount=.20))

    # --- body: dark old wax, with a hole melted into the left flank
    seam = lambda P: P[:, 1] + 2.45
    chest = lambda P: smax(body(P), -(P[:, 1] + 3.0), .5)
    drip_ = fringe([((1.75, 1.50, 3.9), 1.30, .40), ((1.30, 1.55, 4.0), .85, .28), ((2.15, .95, 4.1), 1.35, .32), ((1.90, .30, 3.9), .70, .25), ((-1.72, 1.40, 3.9), .95, .38), ((-1.25, 1.65, 4.1), 1.45, .30), ((-2.18, .75, 4.1), 1.50, .34), ((-1.80, .05, 3.8), .85, .25), ((.55, 1.75, 4.6), 1.05, .27), ((-.35, 1.85, 4.7), 1.55, .29), ((.1, 1.2, 4.1), .95, .27), ((.95, -.7, 3.65), .70, .24), ((-.95, -1.2, 3.55), .80, .25)], 4)
    cr.add("Chest", lambda P: smin(sub(chest(P), hole(P), .14), drip_(P), .16), blend(under, cr.paint(dark), lambda P, N, c: step(.16, .04, hole(P))), detail=1.6)
    for i, (y, z0, z1, b) in enumerate(((-1.75, 5.1, 7.1, .16), (-1.15, 4.75, 7.45, .26), (-.50, 4.85, 7.35, .24))):      # wire ribs across the hole
        cr.add("Chest", mesh.sweep([(-2.02 - b + .30 * abs(t) ** 2.2, y + .10 * t, (z0 + z1) / 2 + (z1 - z0) / 2 * t) for t in np.linspace(-1.12, 1.12, 7)], .085, 5), wire)
    cr.add("Chest", mesh.sweep([(-2.24, -2.35, 6.35), (-2.36, -1.7, 6.25), (-2.42, -1.0, 6.2), (-2.40, -.3, 6.25), (-2.24, .35, 6.4)], .07, 5), wire)
    for s, pts in ((1, [(2.0, 1.15, 4.0), (2.12, 1.35, 3.1), (2.15, 1.65, 2.55), (2.35, 2.2, 2.5), (2.62, 2.35, 2.9), (2.52, 2.05, 3.15)]), (1, [(1.55, .95, 4.0), (1.45, .65, 3.0), (1.72, .10, 2.55), (1.72, -.45, 2.85)]), (-1, [(1.95, 1.25, 4.0), (2.05, 1.45, 3.0), (1.90, 1.95, 2.55), (2.0, 2.45, 2.85), (2.2, 2.4, 3.15)]), (-1, [(1.60, .85, 4.0), (1.62, .55, 2.95), (1.45, .05, 2.5), (1.05, .0, 2.45), (.90, .25, 2.75)])):
        cr.add("Chest", mesh.sweep(spline([(s * x, y, z) for x, y, z in pts], 2), .10, 5), wire)      # the wires of the lost legs
    rump, rnew = poured(lambda P: smax(body(P) + .05, P[:, 1] + 1.95, .6), lambda P: 6.05 + .30 * np.sin(P[:, 1] * 2.6 + 1.7 * np.sign(P[:, 0])) + .10 * P[:, 0] + .30 * step(-4.3, -5.4, P[:, 1]), [((1.6, -3.1, 6.6), 2.0, .25), ((.95, -4.1, 6.7), 3.2, .30), ((.8, -4.8, 6.5), 2.2, .24), ((-1.6, -3.3, 6.6), 2.9, .30), ((-1.0, -4.4, 6.6), 2.4, .26), ((-.4, -5.0, 6.4), 2.3, .24)], .11, .08, .10)
    cr.add("Hips", rump, blend(under, crust, rnew), detail=1.2)
    edge = lambda P: 7.35 + 1.25 * np.clip(-P[:, 1] - .75, 0, 3) + .35 * np.sin(P[:, 1] * 2.1 + 1.3 * np.sign(P[:, 0])) - .9 * step(1.2, 2.6, P[:, 1])
    top = lambda P: body(P); items = [((2.4, 1.2, 7.6), 2.7, .30), ((2.45, .35, 7.5), 1.7, .25), ((2.4, -.55, 7.5), 2.9, .32), ((2.0, -1.35, 8.6), 2.4, .27), ((-2.4, 1.35, 7.5), 2.1, .28), ((-2.5, .55, 7.5), 3.0, .33), ((-1.8, -1.75, 8.9), 3.0, .27), ((-2.45, -.2, 7.7), 1.0, .22), ((.85, 2.5, 7.9), 1.3, .24), ((-.85, 2.5, 7.9), 1.6, .24)]
    c1a, r1 = coat(top, edge, .17, .13, .16), runs(top, items, hangs=.45); c1 = lambda P: smin(c1a(P), r1(P), .24); mid_ = (-.25, .15, 0)
    def calm(f, z, a=-.35, b=-1.25): return lambda P: (lambda w, e: e * (1 - w) + (z + .22 * np.sin(P[:, 0] * 3.1)) * w)(step(a, b, P[:, 1]), f(P))      # on the steep back of the hump the edge runs level, or it would tear into thin flaps
    c2a, r2 = coat(top, calm(lambda P: tongues(P, mid_, 10.05, 1.9, 6, 2, 2.0), 9.45), .36, .15, .14), runs(lambda P: top(P) - .16, [((1.8, .9, 10.2), 3.0, .27), ((-2.4, .1, 10.1), 3.4, .29), ((-1.7, 1.5, 10.0), 2.2, .24), ((1.7, -.7, 10.0), 2.4, .24), ((-1.6, -1.0, 10.0), 2.7, .26)], hangs=.2)
    c2 = lambda P: smin(c2a(P), r2(P), .24); c3 = coat(top, calm(lambda P: tongues(P, mid_, 11.35, 1.05, 5, 5, 2.0), 11.0, .25, -.40), .52, .13, .12)
    cr.add("Armor_Crust", lambda P: smax(smin(smin(c1(P), c2(P), .08), c3(P), .08), P[:, 1] - 2.75, .2), blend(crust, pale, lambda P, N, c: np.maximum(step(.10, -.05, c2(P) - c1(P)) * (.62 + .38 * step(.05, -.05, c3(P) - c2(P))), 0)), on="Chest", detail=1.7)

    # --- neck, head
    cr.add("Neck", lambda P: chain(P, [(0, 1.3, 7.5), (0, 2.75, 7.9)], [1.62, 1.25], .4) + lumps(P, 8, .06, .8), under)
    skull = lambda P: smin(face(P), well(P), .30); muzzle = lambda P, N, c: step(3.1, 4.3, local(P, POLL, FACE)[:, 2] / FS + .25 * noise(P, 1.4, 2))
    pour, new = poured(lambda P: sub(skull(P), hollow(P), .08), lambda P: 7.55 + .9 * np.abs(P[:, 0]) + .15 * np.sin(P[:, 0] * 5), [(W(.12, .75, .9), 2.5, .24), (W(-.38, .75, .9), 1.5, .20), (W(.62, .75, .8), 1.1, .18)], .10, .06, .10)
    cr.add("Head", pour, blend(blend(waxy("#a87131", "#43200b", "#dba95c", soot=.15, seed=3), cr.paint(("wax", dict(base="#3d2414", deep="#160b05", light="#6d4728"))), muzzle), crust, new), detail=2.4)
    cr.pair("Brass_*Root", knuckle(HR + unit(HORN[2] - HORN[0]) * .10, HORN[3] - HORN[0], 1.02, .42), brass, on="Head")
    cr.add("Head", mesh.sweep([WELL[0] + WELL[1] * h for h in (-.1, .3)] + [WELL[0] + WELL[1] * .62 + (.10, 0, 0)], [.10, .08, .05], 5), dark)
    ea, ez = W(1.02, -.72, .80), W(2.02, -1.06, 2.75); ed = unit(ez - ea); eo = v(.62, .78, 0); eo = unit(eo - ed * (eo @ ed)); ef = np.stack([eo, np.cross(ed, eo), ed], 1); em = ea * .42 + ez * .58      # the one ear: a limp leaf, hollow on the outside
    ear = lambda P: sub(smin(ellipsoid(P, em, (.24, .60, 1.12), ef), capsule(P, ea, em, .30, .22), .25), ellipsoid(P, em + eo * .27 + ed * .05, (.24, .38, .80), ef), .08)
    drop_ = hang([(ez - ed * .12, .75, .16)], 5, 1.2); cr.add("Head", lambda P: smin(ear(P), drop_(P), .14), waxy("#a87131", "#43200b", "#dba95c", seed=9))
    cr.add("Head", hang([(W(-1.10, -.70, .95), .9, .20), (W(-1.05, -.95, 1.2), 1.3, .17)], 3, 1.3), waxy("#a87131", "#43200b", "#dba95c", seed=9))
    cr.add("Jaw", lambda P: smin(chain(P, [W(0, -.80, 1.7), W(0, -1.02, 2.7), W(0, -.86, 4.35)], [.46, .44, .44], .3), hang([(W(.15, -1.0, 4.2), .9, .17), (W(-.22, -1.0, 3.7), 1.3, .20), (W(.10, -1.25, 3.0), 1.0, .18)], 6, 1.3)(P), .16), waxy("#6d4422", "#2a1509", "#a5733c", seed=5))
    eyes, look_ = irises([(W(s * .99, .21, 1.60), .35, FACE @ v(s * .62, .78, .06)) for s in (-1, 1)], pupil=0); cr.add("Glow_Eyes", eyes, look_, on="Head")
    c, ax = WELL; cr.add("Weak_WickHollow", mesh.lathe(c - ax * .1, c + ax * .26, [(0, .74), (.55, .72), (1, .40)], 12) + mesh.ball(c + ax * .26 + (.30, .12, 0), .13, 6, 4) + mesh.ball(c + ax * .24 + (-.34, .05, .02), .10, 6, 4), ("glow", dict(hot="#fff2ae", mid="#ffb02e", cool="#ee6a12")), on="Head")
    fl, fp = flames([(c + ax * .50 + (.08, 0, 0), (0, .05, 1), 1.45, .40)], 8); cr.add("Glow_Flame", fl, fp, ball=False)

    # --- horns
    hp = horn_paint(); cr.pair("*HornUpper", horn(0, HMI), hp); cr.pair("*HornUpper", knuckle(HM, HORN[HMI + 1] - HORN[HMI - 1], .92, .44), brass); cr.pair("*HornLower", horn(HMI, len(HORN) - 1), hp)

    # --- hind legs, tail, ring
    J = lambda n: rig.at("RightHind" + n)
    cr.pair("*HindUpper", lambda P: smin(ellipsoid(P, J("Upper") + (.18, -.05, -.10), (.92, 1.32, 1.35), rot(-22, 0, 0)), sphere(P, J("Lower"), .66), .45), under)
    fet = hang([((1.75, -4.05, 1.3), .55, .15), ((1.25, -4.05, 1.25), .40, .14), ((1.95, -4.6, 1.3), .45, .14)], 2, 1.2)
    cr.pair("*HindLower", lambda P: chain(P, [J("Lower"), J("Lower") * F(.45) + J("Hoof") * F(.55), J("Hoof")], [.64, .52, .46], .3), under)
    cr.pair("*HindHoof", lambda P: smin(smin(capsule(P, J("Hoof"), (1.52, -4.25, .75), .48, .50), ellipsoid(P, (1.52, -4.20, .92), (.66, .74, .30)), .2), fet(P), .1), under)
    toe = lambda P, s: smax(ellipsoid(P, (1.52 + s * .33, -3.98, .10), (.42, .82, .80), rot(0, 0, -s * 7)), -(P[:, 0] - 1.52) * s + .045, .06)
    cr.pair("*HindHoof", lambda P: np.minimum(toe(P, 1), toe(P, -1)), hoofc)
    T = rig.at("Tail"); cr.add("Tail", mesh.sweep(spline([T + (0, .25, .05), T + (0, -.35, .05), T + (.05, -.75, -.6), T + (.02, -.85, -1.6), T + (0, -.75, -2.4)], 2), .085, 5), wire); cr.add("Tail", lambda P: smin(curve(P, [T + (0, .15, .05), T + (0, -.35, .02), T + (.03, -.68, -.45)], [.26, .22, .15]), curve(P, [T + (.02, -.84, -1.5), T + (0, -.80, -2.2), T + (0, -.66, -3.0)], [.14, .36, .10]), .05), under)
    N_ = rig.at("NoseRing"); cr.add("NoseRing", mesh.ring(N_ + (0, .02, -.40), .44, .10, axis=(.25, .25, 1) @ np.array([[0, 0, 1], [0, 1, 0], [1, 0, 0]]), n=12, m=5), brass)
    return oxmoves.also_feet(cr)
