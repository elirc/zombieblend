"""Curtainhide: a wax hound as tall as a tent, wearing its own melted coat like stage curtains.

It carries its head high.  A brass curtain rod runs through the skull and the ears hang from it.  Cords of wax hang from a scalloped valance to its shins and
swing as it walks.  On the LEFT one drape is tied back with a rope: behind it is a little stage with lit footlights.
"""
from kit import *
from drapery import *

H = lambda h: hexrgb(h)[None]


# ================================================================ paints
def soft_wax(base, deep, light, runs=.5, streak=3.0, seed=0, up=.2, edge=.7):
    """Wax with depth: amber where it is buried, pale where it is thin, long soft runs."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.90 + .20 * fbm(P, .7, seed, 3))[:, None]; r = stretched(P, (0, 0, 1), streak, .35, seed + 3)
        col = mix(col, H(light), step(.52, .68, r) * runs); col = mix(col, H(deep), step(.46, .28, r) * runs * .5)
        col = mix(col, H(deep), np.clip(.70 * c["cav"] + .60 * (1 - c["ao"]) + .16 * np.clip(-N[:, 2], 0, 1), 0, .85)); return mix(col, H(light), np.clip(edge * c["edge"] + up * step(.3, .95, N[:, 2]), 0, 1))
    return paint


def hanging(a, b, z0, z1):
    """Paint a at height z0 turning into paint b at z1: wax darkens as it runs down."""
    return blend(a, b, lambda P, N, c: step(z0, z1, P[:, 2] + .5 * (noise(P, (1.6, 1.6, .3), 5) - .5)))


# ================================================================ clips
def bite(rig):
    """It rears its head up to the ceiling with the jaws opening, holds, then swoops down on you from above and drags the curtains after it."""
    up, hit, T = 1.75, 2.12, 4.6; L = motion.scale(rig)

    def feet(l, t):
        if "Front" not in l["name"]: return motion.roll(rig, l, (0, 0, 0), float(motion.curve(t, [(0, 0), (up, 0), (hit, 24, "in"), (2.9, 20), (3.9, 0)])[0]))
        return np.zeros(3), 0

    def body(t):
        y = -.16 * L; sh = 1.6 * np.sin(t * 34) * motion.ease(t, .9, 1.3) * (1 - motion.ease(t, 1.68, 1.75)); w = 9 * np.sin((t - hit) * 17) * motion.ease(t, hit, hit + .08) * (1 - motion.ease(t, 2.6, 3.1))
        q = tracks(t, pos=[(0, (0, y, 0)), (1.2, (0, y - .30, .75)), (up, (0, y - .25, .85)), (hit, (0, y - .75, -.95), "in"), (2.6, (0, y - .60, -.90)), (3.4, (0, y - .5, -.4)), (T, (0, y, 0))], rot=[(0, 0), (1.2, 7), (up, 8), (hit, -11, "in"), (2.6, -9), (3.5, -2), (T, 0)], Spine=[(0, 0), (1.2, -4), (hit, 6, "in"), (T, 0)],
                   Neck=[(0, -2), (1.2, 20), (up, 23), (hit, -44, "in"), (2.6, -40), (3.5, -18), (T, -2)], Head=[(0, -10), (1.2, -20), (up, -16), (hit - .08, 38, "in"), (hit + .1, 18), (2.6, 16), (3.5, 2), (T, -10)], Jaw=[(0, -16), (1.1, -34), (up, -44), (hit - .06, -52), (hit + .03, 0), (2.7, 0), (3.4, -12), (T, -16)], Tail=[(0, 0), (up, 22), (hit, -12, "in"), (T, 0)])
        q["Head"] = q["Head"] + [0, sh, w]; q["Neck"] = q["Neck"] + [0, 0, w * .4]; g = float(motion.curve(t, [(up, 0), (hit, 1), (2.8, 1), (3.8, 0)])[0])
        for s, n in ((1, "Right"), (-1, "Left")): q[n + "FrontDrape"] = np.array([8, 0, 24 * s]) * g
        return q
    A = bake(rig, "bite", T, motion.grid(T, (up, hit + .12), hit), body, feet, guard=False, windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .08, 3), round(hit + .15, 3)], events=[dict(t=.4, name="Growl"), dict(t=up, name="LungeStart"), dict(t=hit, name="Bite"), dict(t=T, name="Recovered")]); return motion.mark_hit(rig, A[0], hit, ["Head"]), A[1]


def death(rig):
    """The tent comes down: the front sinks, then the rump, the curtains spread out over the floor and the long neck lies down last."""
    T = 5.2; L = motion.scale(rig); D = 2.15

    def body(t):
        q = tracks(t, pos=[(0, (0, -.16 * L, 0)), (.7, (0, 0, .15)), (1.9, (0, -.72 * D, -.25), "in"), (2.2, (0, -.66 * D, -.25)), (3.1, (0, -D, -.15), "in"), (T, (0, -D, -.15))], rot=[(0, 0), (.7, (6, 0, 0)), (1.9, (-10, 0, 2), "in"), (2.2, (-8, 0, 2)), (3.1, (0, 0, -3), "in"), (T, (0, 0, -4))],
                   Spine=[(0, 0), (1.9, 6), (3.1, (0, 2, -2)), (T, (0, 2, -2))], Neck=[(0, -2), (.7, 22), (1.9, 6, "in"), (2.6, 8), (3.7, (-76, 5, -3), "in"), (3.9, (-73, 5, -3)), (4.2, (-76, 5, -4)), (T, (-76, 5, -4))], Head=[(0, -10), (.7, 16), (1.9, -4), (2.6, -6), (3.7, (70, 0, -4)), (T, (68, 0, -7))],
                   Jaw=[(0, -16), (.7, -44), (1.9, -20), (3.7, -10), (4.0, -4), (T, -5)], Tail=[(0, 0), (.7, 14), (3.1, -18), (3.8, -36), (T, -38)])
        g, b = (float(motion.curve(t, [(1.0, 0), (e, 1, "in"), (T, 1)])[0]) for e in (1.85, 2.9)); q["Mane"] = np.array([-46, 0, 0]) * float(motion.curve(t, [(2.6, 0), (3.7, 1, "in"), (T, 1)])[0])
        for s, n in ((1, "Right"), (-1, "Left")): q[n + "FrontDrape"] = np.array([34, 0, 34 * s]) * g; q[n + "MidDrape"] = np.array([0, 0, 50 * s]) * (g + b) / 2; q[n + "RearDrape"] = np.array([-16, 0, 40 * s]) * b; q[n + "Ear"] = np.array([-52, 0, 24 * s]) * float(motion.curve(t, [(3.0, 0), (3.7, 1, "in"), (T, 1)])[0])
        return q

    def feet(l, t): f = "Front" in l["name"]; k = float(motion.curve(t, [(.8, 0), (3.1, 1, "in"), (T, 1)])[0]); return np.array([l["side"] * .15, 0, -.35 if f else .25]) * k, 0
    return bake(rig, "death", T, motion.grid(T, (1.0, 1.9), (2.2, 3.1), (3.1, 3.9), n=26), body, feet, guard=False, holds=True, events=[dict(t=1.9, name="ChestHitsGround"), dict(t=3.1, name="BodyDown"), dict(t=3.7, name="FadeGlow")])


# ================================================================ creature
def make():
    rig = quadruped(shoulder=7.4, length=.92, width=.86, leg=.60, hip=.86, neck=1.7, neck_up=58, head=.98, stance="column", bulk=.92, paw=1.0)
    rig.move("Tail", at=(0, -3.45, 4.55)); rig.j["Tail"]["dangle"] = dict(stiff=.9, damp=.3, hang=0, max=16)
    for l in rig.legs:                                                              # knees that bend straight fore and aft, so they stay behind the curtains
        a, b, c = (rig.at(l[k]) for k in ("up", "low", "foot")); t = (a[2] - b[2]) / (a[2] - c[2]); rig.move(l["low"], at=(a[0] + (c[0] - a[0]) * t, b[1], b[2])); l["hinge"] = [1.0, 0.0, 0.0]
    rig.limit("Neck", x=(-92, 80)).limit("Head", x=(-60, 82))
    S, u, o = rig.size["shoulder"], rig.size["head"], rig.at("Head"); st = style("waxworks", look=Look(ao=.40, cav=.12, edge=.12, top=.16, cool=(1.04, .94, .82), relief=.6)); T = lambda x, y, z: o + v(x, y, z) * u
    sway = lambda stiff, mx, hang=.55: dict(stiff=stiff, damp=.22, hang=hang, max=mx); bar = T(0, -.02, .64)
    rig.add("Mane", "Neck", (0, 3.2, 7.9), limits=dict(x=(-80, 80), y=(-20, 20), z=(-30, 30)), r=.4, open=True, dangle=dict(stiff=1.2, damp=.5, hang=.5, max=50, clear=False))      # clear=False on the mane and ears: they hang against the head and neck, so turning them outwards would lift them like wings
    for s, n in ((-1, "Left"), (1, "Right")):
        rig.add(n + "Ear", "Head", bar + v(s * 1.42, 0, -.08), limits=dict(x=(-88, 80), y=(-20, 20), z=(-45, 45)), r=.16, open=True, dangle=dict(sway(1.1, 55, .7), clear=False))
        for k, par in (("FrontDrape", "Root"), ("MidDrape", "Root"), ("RearDrape", "Spine")): rig.add(n + k, par, (s * 2, 0, 5), limits=dict(x=(-60, 60), y=(-20, 20), z=(-75, 75)), r=.10, dangle=sway(.8, 16, .08))      # moved to the top of the finished curtain below
    cr = Creature("Curtainhide", rig, st, asym="the drape on its LEFT flank is tied back with a rope, showing lit footlights inside", clips=dict(walk=dict(pace=1.55, stride=.95, neck=-2, head=-10, jaw=-16), bite=bite, howl=dict(pace=1.4, neck=-2, up=20, up_head=34, gape=46), death=death), hero=dict(clip="walk", t=.2, yaw=-58, pitch=3, light=1.12, attack="bite"))
    ivory = soft_wax("#e2cd98", "#8a531f", "#f8edcb", .55, 2.4, 1); tallow = soft_wax("#cf9f50", "#6d3c14", "#f0d290", .55, 2.4, 2); red = soft_wax("#8a2c22", "#34100c", "#b8553c", .35, 2.0, 3, .12, .35); amber = soft_wax("#b67831", "#4a230b", "#e3b264", .55, 2.4, 7); dark_ = soft_wax("#6b3a1a", "#23100a", "#8d5a34", .4, 2.4, 4); under_ = hanging(dark_, tallow, 2.8, 1.2); dark = soft_wax("#3d2115", "#160a07", "#7a5038", .4, 2.4, 4); gold = soft_wax("#e8b04a", "#9a5a1c", "#ffe29a", .3, 3, 5, .15, .3); face = over(soft_wax("#ecd9a8", "#b06a2c", "#fbf1d2", .30, 2.0, 6), lambda P, N, c, col: mix(col, H("#4a1f0c"), step(.20, .11, length((sym(P) - T(.28, .83, .11)) / F(u))) * .9))

    # ------------------------------------------------------------ core body (mostly hidden)
    chest0 = shapes.dog_chest(rig, wide=1.15, deep=1.05, withers=1.25); hips0 = shapes.dog_hips(rig, wide=1.25, muscle=1.1)
    full = lambda P: smin(chest0(P), ellipsoid(P, (0, 1.0, 6.45), (1.0, 1.45, 1.0)), .9)
    stage = v(-1.85, -.05, 3.75); hole = lambda P: ellipsoid(P, stage, (1.45, 1.0, 1.05))
    cr.add("Chest", lambda P: sub(full(P) + .10 - .22 * step(5.0, 5.7, P[:, 2]), hole(P), .08), tallow, tris=230); cr.add("Hips", lambda P: hips0(P) + .08, tallow, tris=100)
    ul = [(rig.at(n), rig.at(n.replace("Upper", "Lower")), rig.j[n]["r"]) for n in ("RightFrontUpper", "RightHindUpper")]

    def under(P):
        q = sym(P); d = smin(full(P), hips0(P), .9)
        for a, b, r in ul: d = smin(d, capsule(q, a, b + v(.12, 0, 0), r * 1.12, r * 1.15), .5)
        return smin(d, capsule(q, (1.80, 1.5, 2.8), (1.62, -2.3, 2.6), .84), .5) - .26                 # room for the knees when it walks

    # ------------------------------------------------------------ side curtains
    def deepest(M, sec, z0):
        """The best covered spot near the top of a curtain: its joint goes there."""
        C = []
        for u_ in np.linspace(.3, .7, 9):
            for ds in np.linspace(.15, .8, 6):
                for t in (.13, .17, .21): sc = sec(u_); r, z, q = along(sc, of_z(sc, z0) + ds); C.append([*(sc[3] + sc[2] * (r - t * q[0])), z - t * q[1]])
        C = np.array(C, F); return C[np.argmin(np.maximum(M(C), .0 * C[:, 0] - .12) + .05 * np.abs(C[:, 1] - C[:, 1].mean()))]
    lines = dict(FrontDrape=([(0, (0, 2.15), 68), (.38, (0, 1.8), 22), (.62, (0, 1.45), 0), (1, (0, .80), 0)], [1.75, 1.35, 1.75, 1.15, 1.7], 5.9), MidDrape=([(0, (0, .95), 0), (1, (0, -1.15), 0)], [1.3, 1.75, 1.15, 1.6], 5.65), RearDrape=([(0, (0, -1.0), 0), (.45, (0, -2.1), 0), (.65, (0, -2.5), -22), (1, (0, -2.85), -72)], [1.5, 1.0, 1.35, .75, 1.05], 5.25))
    for s, n in ((1, "Right"), (-1, "Left")):
        for k, (line, hem, z0) in lines.items():
            if s < 0 and k == "MidDrape": line = [(0, (0, .22), 0), (1, (0, -1.15), 0)]
            if s < 0 and k == "FrontDrape": line, hem = [(a * 1.18, p, g) for a, p, g in line[:3]] + [(1, (0, 1.12), 0)], hem[:4]
            sec = secs_of(under, [(a, p, g if s > 0 else 180 - g) for a, p, g in line], 7.9, .4, .24); m = len(hem); rnd = np.random.default_rng(len(k) * 7 + s); w = 1.0 / m
            cords = [((i + .5) * w, w * 1.0, z0, h + rnd.uniform(-.15, .15), float(rnd.choice([0, .35, .6]))) for i, h in enumerate(hem)]; tie = None
            if s < 0 and k == "MidDrape":
                def tie(p, a, q): g = np.exp(-((q - .50) / .22) ** 2); sh = step(0, .5, np.array([q], F))[0]; return p + np.array([.30 * g + .12 * sh, (-1.10 - p[1]) * (.72 * g + .30 * sh * (1 - g)), 0])
            M, rb = curtain(sec, cords, rows=(0, .28, .5, .72, 1) if tie else (0, .62, 1), amp=.10 if tie else .18, warp=tie, thick=.26, bn=4, taper=.4 if tie else .72); rig.move(n + k, at=deepest(M, sec, z0)); cr.add(n + k, M, cordwax(rb, seed=len(k) + s), crease=66)
            if tie:
                q = M.V[(M.V[:, 2] < 3.9) & (M.V[:, 2] > 3.0)]; c = v(q[:, 0].mean(), q[:, 1].mean(), 3.45); cr.add(n + k, mesh.ring(c, .47, .13, n=7, m=4, squash=1.1), gold); cr.add(n + k, mesh.lathe(c + v(-.44, .20, .05), c + v(-.56, .24, -1.0), [(0, .08), (.30, .08), (.42, .20), (1, .24)], 5), red)

    # ------------------------------------------------------------ back: a shaggy tier of cords from the spine, and a red pelmet that shows below it
    under2 = lambda P: under(P) - .16
    for part, y0, y1, hems in (("Chest", 2.75, -.95, (5.5, 5.0, 5.45, 4.85, 5.3)), ("Hips", -.55, -3.3, (5.0, 4.45, 4.9, 4.3))):
        m = len(hems); w = (y0 - y1) / m; M, rb = shawl(under2, rows=(0, .45, .75, 1) if part == "Chest" else (0, .6, 1), cords= [(y0 - (i + .5) * w, w, h, h + .25 * (-1) ** i, [.35, .55][i % 2]) for i, h in enumerate(hems)], amp=.20, thick=.3); cr.add(part, M, cordwax(rb, True, seed=m, warm=(.55, 1.25)), crease=66)
    pel = [("Chest", (2.65, -.90), 3, lambda y: 4.62 + .10 * y), ("Hips", (-.50, -3.25), 2, lambda y: 4.28 + .22 * (y + .6))]
    for part, (y0, y1), k, base in pel:
        for s in (1, -1):
            sec = secs_of(lambda P: under(P) - .06, [(0, (0, y0), 0 if s > 0 else 180), (1, (0, y1), 0 if s > 0 else 180)], 9, .5, .06); w = 1 / k; M, _ = curtain(sec, [((i + .5) * w, w, 6.0 if part == "Chest" else 5.3, base(y0 + (y1 - y0) * (i + .5) * w), 0) for i in range(k)], rows=(0, 1), amp=.16, thick=.30, notch=.36, taper=0); cr.add(part, M, red, crease=66)
            for i in range(k + 1): u_ = min(max(i * w, .02), .98); sc = sec(u_); r, z, _n = along(sc, of_z(sc, base(y0 + (y1 - y0) * u_) + .36)); cr.add(part, mesh.lathe((s * (r + .03), sc[3][1], z + .14), (s * (r + .07), sc[3][1], z - .72), [(0, .07), (.42, .20), (1, .16)], 3), gold)

    # ------------------------------------------------------------ the little stage on its left: footlights in front of a glowing back wall
    def backdrop(P, N, c):
        d = np.hypot((P[:, 1] - stage[1]) / .95, (P[:, 2] - (stage[2] - .75)) / 1.7); return mix(mix(fillcol(P, "#ffe08a"), H("#ff9322"), step(.18, .50, d)), H("#8f1f08"), step(.50, 1.05, d))
    backdrop.lit = 1.0; cr.add("Glow_Stage", lambda P: smax(ellipsoid(P, stage + v(.72, 0, 0), (.80, .95, 1.0)), (stage[0] + .62) - P[:, 0], .04), backdrop, on="Chest", tris=56)
    cr.add("Chest", mesh.box((-1.22, .05, 2.65), (1.86, 1.56, .18)), ("plain", dict(base="#5a2f16", var=.15)))      # the stage floor: carries the footlights and runs back into the chest
    for y, h in ((-.42, .34), (.06, .46), (.52, .30)):
        c = np.array([stage[0] - .10, y, 2.72]); cr.add("Chest", mesh.rod(c, c + (0, 0, h), .16, .14, 5), ("plain", dict(base="#ffeab8", var=.1))); w = c + (0, 0, h - .02); cr.add("Glow_Stage", mesh.lathe(w, w + (0, 0, .56), [(0, 0), (.28, .13), (1, 0)], 4), ("flamepaint", dict(z0=float(w[2]), z1=float(w[2] + .56), hot="#fff3c0", mid="#ffc040", cool="#ff7a1c")))

    # ------------------------------------------------------------ neck and mane
    n0 = rig.at("Neck"); neck = lambda P: capsule(P, n0 + v(0, -.3, -.1), o + v(0, -.15, -.1), 1.02, .76); cr.add("Neck", neck, ivory, tris=100)
    sec = secs_of(lambda P: neck(P) - .05, [(0, (0, 2.5), 0), (.25, (0, 3.3), 8), (.42, (0, 3.75), 50), (.5, (0, 3.75), 90), (.58, (0, 3.75), 130), (.75, (0, 3.3), 172), (1, (0, 2.5), 180)], 8.6, 2.5, .10, 14)
    hm = [5.3, 4.8, 5.1, 4.4, 4.7, 4.1, 3.75, 4.2, 4.6, 4.3, 5.0, 4.8, 5.3]; m = len(hm)
    M, rb = curtain(sec, [((i + .5) / m, 1 / m, 9.5 if abs(i - m // 2) > 2 else 7.6, h, [.3, 0, .5][i % 3]) for i, h in enumerate(hm)], rows=(0, .42, 1), amp=.17, thick=.24, taper=.66); cr.add("Mane", M, cordwax(rb, seed=3, warm=(.45, 1.2)), crease=66)

    # ------------------------------------------------------------ head: long, sad and sagging
    def muzzle(p): return curve(p, [(0, .40, .20), (0, .90, .23), (0, 1.40, .08), (0, 1.76, -.20)], [.34, .275, .24, .20], 3)
    def head(P):
        p = (P - o) / F(u); q = sym(p); d = ellipsoid(p, (0, .12, .22), (.44, .56, .44)); d = smin(d, muzzle(p), .10); d = smin(d, ellipsoid(q, (.30, .40, -.02), (.20, .40, .30)), .14)
        d = sub(d, ellipsoid(q, (.285, .85, .13), (.17, .17, .16)), .05); d = smin(d, capsule(q, (.12, .93, .39), (.42, .62, .15), .10, .12), .06)                                    # sockets, and lids that have slid down over the eyes
        d = smin(d, chain(q, [(.20, 1.0, .02), (.36, .86, -.05), (.41, .68, -.02)], [.055, .085, .06], .05), .05)                                                                       # bags under them
        return smax(d, plane(p, (0, 0, -.22), (0, .12, -1)), .04) * F(u)
    nose = lambda P: ellipsoid((P - o) / F(u), (0, 1.80, -.03), (.165, .135, .11)) * F(u)
    cr.add("Head", [(head, face), (nose, dark)], tris=520, join=.03)
    J = lambda P: (P - o) / F(u)
    cr.add("Jaw", lambda P: smin(curve(J(P), [(0, .20, -.30), (0, .75, -.44), (0, 1.25, -.46), (0, 1.60, -.40)], [.20, .20, .17, .13], 3), capsule(sym(J(P)), (.18, .22, -.24), (.22, .5, -.36), .13, .12), .06) * F(u), ivory, tris=160)
    def eye(P, N, c):
        q = np.abs(P[:, 0]); t = length(np.stack([q - T(.272, 0, 0)[0], P[:, 2] - T(0, 0, .135)[2]], 1)) / (.125 * u); return mix(mix(fillcol(P, "#ffd866"), H("#ff8412"), step(.10, .42, t)), H("#8a2204"), step(.55, 1.0, t))
    eye.lit = 1.0
    cr.add("Glow_Eyes", sum((mesh.ball(T(s * .272, .815, .135), .125 * u, 6, 4) for s in (-1, 1)), None), eye, on="Head")
    up = [(s * x, y, -.20, L, r) for s in (-1, 1) for x, y, L, r in ((.115, 1.72, .36, .05), (.18, 1.46, .20, .04))]; lo = [(s * x, y, -.36, .22, .04) for s in (-1, 1) for x, y in ((.09, 1.56), (.17, 1.22))]
    fang = lambda x, y, z, L, r, g: mesh.lathe(T(x, y, z - g * .06), T(x, y + .02, z + g * L), [(0, r * u), (.6, r * u * .7), (1, 0)], 3)
    cr.add("Head", sum((fang(*q, -1) for q in up), None), "bone"); cr.add("Jaw", sum((fang(*q, 1) for q in lo), None), "bone")
    cr.add("Jaw", sum((bead(T(x, y, -.54), L, r) for x, y, L, r in ((.06, 1.50, .52, .13), (-.10, 1.22, .72, .15), (.09, .92, .42, .12))), None), soft_wax("#e0ab58", "#8a4c1c", "#f8e2a4", .3, 3, 9, .2, .3))
    for s in (1, -1):                                                                # pleated lips
        sec = secs_of(lambda P: muzzle(J(P)) * F(u) - .03, [(0, T(0, 1.58, 0)[:2], 0 if s > 0 else 180), (1, T(0, .72, 0)[:2], 0 if s > 0 else 180)], T(0, 0, .6)[2], T(0, 0, -.9)[2], .03); m = 4
        M, rb = curtain(sec, [((i + .5) / m, 1 / m, T(0, 0, [-.02, .06, .10, .12][i])[2], T(0, 0, z)[2], 0) for i, z in enumerate((-.34, -.44, -.38, -.54))], rows=(0, .5, 1), amp=.09, thick=.14, notch=.24, round_=False); cr.add("Head", M, cordwax(rb, seed=5, vale="#b57a3c", deep="#7a4620"), crease=66)
    M, rb = shawl(lambda P: head(P) - .05, [(T(0, y, 0)[1], w * u, T(0, 0, r)[2], T(0, 0, l)[2], d) for y, w, r, l, d in ((.54, .32, -.02, .30, .25), (.23, .32, -.38, -.16, 0), (-.07, .28, -.22, -.34, .3), (-.30, .18, -.46, -.40, 0))], rows=(0, .4, .75, 1), inner=(0, 1), amp=.15, thick=.2, notch=.35, zt=T(0, 0, .9)[2], zb=T(0, 0, -.9)[2], flare=.10); cr.add("Head", M, cordwax(rb, True, seed=6, warm=(.6, 1.4)), crease=66)      # hair parted in the middle; on the RIGHT it hangs over the eye

    # curtain rod through the skull, and the ears that hang on it
    y, z = bar[1], bar[2]; rod = [(-2.55, y - .20, z - .42), (-1.2, y, z), (0, y, z + .03), (1.2, y, z), (2.45, y - .08, z - .20)]; cr.add("Head", mesh.sweep(rod, .09, n=4) + mesh.ball(rod[0], .27, 6, 3) + mesh.ball(rod[-1], .27, 6, 3), ("metal", dict(base="#a87a30", rust="#5a3a18", dark="#3a2610", shine="#f0cf86", rusty=.35)))
    for s, n in ((1, "Right"), (-1, "Left")):
        path = np.array([(1.12, y + .62), (1.62, y + .45), (1.90, y - .05), (1.82, y - .62)]); ctr = np.array([1.45, y])

        def ear(a, k, z0, z1, q, off):
            c = np.array([np.interp(a, [0, .33, .67, 1], path[:, j]) for j in (0, 1)]); d = (c - ctr) / np.linalg.norm(c - ctr); e = ctr + (c - ctr) * (.30 + .70 * float(step(0, .30, np.array([q], F))[0])) * (1 + .18 * q) + d * ((.13 if k else -.07) * (.4 + .6 * q) - off * (.4 if q == 0 else 1)); return np.array([s * e[0], e[1], z0 + (z1 - z0) * q])
        M, rb = hang(ear, [((i + .5) / 4, .25, z + .16, h, [.3, 0][i % 2]) for i, h in enumerate((6.3, 5.6, 6.0, 5.4))], (0, .14, .60, 1), (0, .3, 1), True, .5, .72, .2); cr.add(n + "Ear", M, cordwax(rb, seed=8 + s, warm=(.4, 1.1)), crease=66)

    # ------------------------------------------------------------ legs
    def claws(part):
        a = rig.at(rig.by_part[part]); l = next(q for q in rig.legs if q["part"] == part); r = rig.j[l["foot"]]["r"]; t = l["toe"]; w = max(r * 1.5, t * .62); out = None
        for i in range(4): x = (i - 1.5) / 3 * 1.55 * w; y = a[1] + t * (.78 - .22 * (2 * x / (1.55 * w)) ** 2 * .9); q = w * .255; out = mesh.lathe((a[0] + x, y + q * .3, q * 1.15), (a[0] + x * 1.1, y + q * 2.9, q * .2), [(0, q * .62), (1, 0)], 3) + out
        return out
    for e in ("Front", "Hind"):
        cr.pair("*%sUpper" % e, shapes.limb(rig, "Right%sUpper" % e, .60, .44), dark, tris=36); cr.pair("*%sLower" % e, shapes.dog_leg(rig, "Right%sLower" % e, 1.0), under_, tris=72)
        cr.pair("*%sPaw" % e, shapes.paw(rig, "Right%sPaw" % e, 1.0, 4), tallow, tris=92); cr.pair("*%sPaw" % e, claws("Right%sPaw" % e), "claw")

    # ------------------------------------------------------------ tail: bare wire with a drape hanging from it
    arc = spline([(0, -3.3, 4.45), (0, -4.3, 5.0), (0, -5.25, 5.9), (0, -5.85, 7.1), (0, -5.55, 8.0)], 2); cr.add("Tail", mesh.sweep(arc, [.2 - .010 * i for i in range(len(arc))], n=4), "plate")
    ap = lambda a: np.array([np.interp((.12 + .72 * a) * (len(arc) - 1), range(len(arc)), arc[:, j]) for j in range(3)])

    def flag(a, k, z0, z1, q, off): p = ap(a); tp = p[2] + .12; return np.array([(.17 if k else .09) * (-1 if off else 1), p[1], tp + (z1 - tp) * q])
    M, rb = hang(flag, [((i + .5) / 5, .2, 0, h, [0, .4][i % 2]) for i, h in enumerate((2.7, 2.1, 3.1, 2.6, 4.0))], (0, .5, 1), (0, 1), True, .6, .45, .2); cr.add("Tail", M, cordwax(rb, seed=11), crease=66)
    return cr
