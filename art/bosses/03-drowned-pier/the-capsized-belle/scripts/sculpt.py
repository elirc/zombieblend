"""The Capsized Belle: a pleasure boat risen on its stern.  The hull stands round its passenger like a hooded cloak, cold light leaks through the split planks, and it rows with two broken oars."""
from kit import *
from bellelib import *


def skeleton():
    H = 13.8; rig = humanoid(height=H, legs=.28, hunch=.5, jaw=True)
    rig.move("Root", at=(0, -.25, 3.5)); rig.move("Waist", at=(0, -.45, 5.35)); rig.move("Neck", at=(0, .05, 8.75)); rig.move("Jaw", at=(0, .62, 9.02))
    for s, n in ((-1, "Left"), (1, "Right")):
        rig.move(n + "UpperArm", at=(s * 3.08, 1.34, 8.35)); rig.move(n + "LowerArm", at=(s * 3.60, 1.46, 5.80)); rig.move(n + "Hand", at=(s * 3.60, 1.62, 3.90))
        rig.move(n + "UpperLeg", at=(s * 1.08, -.15, 2.95)); rig.move(n + "LowerLeg", at=(s * 1.18, .10, 1.78)); rig.move(n + "Foot", at=(s * 1.24, -.10, .72))
        for j, r in (("UpperLeg", .62), ("LowerLeg", .60), ("Foot", .52), ("UpperArm", .36), ("LowerArm", .34), ("Hand", .32)): rig.j[n + j]["r"] = r
    for l in rig.legs: l["toe"] = 1.25
    rig.j["Waist"]["r"] = 1.0; rig.j["Neck"]["r"] = .55; rig.j["Jaw"]["r"] = .22; rig.size.update(hip_z=2.95)
    rig.limit("Waist", x=(-34, 26), y=(-40, 40), z=(-14, 14)); rig.limit("Neck", x=(-26, 26), y=(-28, 28), z=(-14, 14)); rig.limit("Jaw", x=(-40, 8))
    rig.add("Rudder", "Root", (0, -1.72, 2.75), limits=dict(x=(-60, 60), y=(-10, 10), z=(-30, 30)), r=.16, dangle=dict(stiff=1.0, damp=.25, hang=.5, max=30))
    for n, x, z in (("KelpLeft", -.62, 6.18), ("KelpRight", 1.72, 6.02)): rig.add(n, "Waist", (x, 1.72, z), limits=dict(x=(-70, 70), y=(-20, 20), z=(-40, 40)), r=.12, dangle=dict(stiff=.9, damp=.22, hang=.85, max=50))

    def carry(name, t, T, pose):                                                          # the oars are longer than she is tall in the arms: she walks with them lifted clear of the floor
        if name == "walk":
            for n in ("Left", "Right"): pose[n + "LowerArm"] = pose[n + "LowerArm"] + [22, 0, 0]; pose[n + "Hand"] = pose[n + "Hand"] + [-8, 0, 0]
    rig.layers = [carry]
    return rig


def row(rig):
    """Rows: rears back with both oars high, plunges them far in front and heaves them back over the floor."""
    L = motion.scale(rig); up, dip, end, T = 1.95, 2.30, 3.15, 4.9; y = -.30 * L

    def move(t):
        q = tracks(t, pos=[(0, (0, y, 0)), (up, (0, y - .05 * L, .55 * L)), (dip, (0, y - .55 * L, -.65 * L), "in"), (end, (0, y - .35 * L, .45 * L)), (T, (0, y, 0))], rot=[(0, 0), (up, 8), (dip, -9, "in"), (end, 7), (T, 0)], Waist=[(0, -8), (.8, 2), (up, 18), (dip, -30, "in"), (dip + .15, -31), (end, 9), (end + .5, 5), (T, -8)],
                   Neck=[(0, 7), (up, -10), (dip, 18, "in"), (end, 6), (T, 7)], Jaw=[(0, -6), (up, -34), (dip, -6), (end, -30), (T, -6)])
        arm = tracks(t, Arm=[(0, (6, 0, 12)), (.7, (30, 0, 30)), (up, (128, 0, 30)), (dip, (80, 0, 10), "in"), (dip + .15, (76, 0, 8)), (end, (12, 0, 14)), (T, (6, 0, 12))], Elbow=[(0, 24), (.7, 60), (up, 46), (dip, 6, "in"), (dip + .15, 6), (end, 62), (end + .5, 50), (T, 24)], Wrist=[(0, 6), (up, 20), (dip, 16, "in"), (end, -26), (T, 6)])
        q.update({k + s: a for k, a in arm.items() for s in "RL"}); return q
    A, miss = bake(rig, "row", T, motion.grid(T, (up, dip + .1), (dip, end), dip), move, feet=lambda l, t: ((0, 0, 0), 0), windUpEnds=up, hitTime=dip, hitWindow=[dip - .05, round(end - .15, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=dip, name="Splash"), dict(t=end, name="PullEnds"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, dip, ["RightHand", "LeftHand"], path=True)


def broadside(rig):
    """Both oars overhead and straight down.  The kit's slam, but the area it hurts lies in the middle, between the two blades."""
    A = motion.slam(rig, arm="Both"); t = A["hitTime"]; motion.mark_hit(rig, A, t, ["RightHand", "LeftHand"]); P = motion._strikes(rig, A, t, ["RightHand", "LeftHand"]); P = P[P[:, 1] < P[:, 1].min() + 3]
    c = np.array([0.0, A["hitPoint"][1], float((P[:, 2].min() + P[:, 2].max()) / 2)]); A["hitPoint"] = [round(float(x), 2) for x in c]; A["hitRadius"] = round(float(np.hypot(P[:, 0], P[:, 2] - c[2]).max()) + .75, 2); return A


def make():
    rig = skeleton(); H = rig.H; st = style("pier", wood=("wetwood", dict(base="#5f4a36", wet=.55)))
    cr = Creature("The Capsized Belle", rig, st, asym="the LEFT oar is snapped into a long splinter, the RIGHT one still has its broad blade; the lifebuoy hangs at its LEFT hip",
                  clips=dict(slam=broadside, walk=dict(sway=1.6, pace=1.2), row=row), hero=dict(clip="row", t=1.9, yaw=-30, pitch=3, attack="row"))
    red, cream, foul = boatpaint(st, "#9a2f26", under="#cbb98c", seed=3, chip=.30), boatpaint(st, "#d2c39c", under="#8c4a36", seed=8, chip=.24, k=1.05), boatpaint(st, "#4a1f1c", seed=14, chip=.45, slime=.5); blue = boatpaint(st, "#51606f", seed=17, chip=.2)
    crust = st("skin", 5, base="#494a40", weed="#3a3b22", amount=.75); flesh = st("skin", 6, base="#2a2c2a", weed="#2b2f1e", amount=.42); foul = crusted(foul, crust, lambda P: (3.9 - P[:, 2]) * .35, k=st.k, seed=4); kelp = st("cloth", 3, base="#2f301b", light="#6b6436", dark="#11110a"); cold = st("glow", 2, hot="#8ec6ff"); oak = st("wood", 7, base="#6b5138", axis=(0, .2, 1)); iron = st("trim", 2); brass = st("plate", 4)
    PAINT = [red, cream, cream, foul, foul, foul]

    # ---- hull.  Two pieces: her back is broken just above the stern, and the bow half hangs over the other like the cape of a cloak
    rnd = np.random.default_rng(5); up = {}; low = {}
    GAP = {(1, 0): [(.62, .88, .36)], (1, 1): [(.44, .74, .50)], (1, 4): [(.38, .70, .52)], (1, 5): [(.58, .90, .36)], (-1, 0): [(.40, .62, .40)], (-1, 1): [(.60, .90, .50)], (-1, 3): [(.40, .68, .52)], (-1, 4): [(.62, .90, .46)], (-1, 5): [(.36, .60, .36)]}
    G = None
    for (side, i), gs in GAP.items():
        for a, b, w in gs: G = liner(side, a + .02, b - .02, (i + .62) / NS, (i + 1.22) / NS) + G
    G = liner(-1, .46, .575, 2.05 / NS, 3.0 / NS, rows=3) + liner(1, .61, .715, 3.05 / NS, 4.0 / NS, rows=3) + G
    near = [(G, .34, .85)]; PAINT = [lit_by(p, near) for p in PAINT]
    for side in (1, -1):
        for i in range(NS):
            sd = 40 + 10 * i + side; t0 = rnd.uniform(.235, .315); cuts = [(t0, 1.0)]
            if (side, i) == (-1, 2): cuts = [(t0, .47), (.56, 1.0)]                       # a plank stove in on her left side
            if (side, i) == (1, 3): cuts = [(t0, .62), (.70, 1.0)]
            for n, (a, b) in enumerate(cuts):
                m = strake(side, i, a, b, sd + n, GAP.get((side, i), ()), rows=max(4, int((b - a) * 12)), rag0=.075, rag1=.05 if b < 1 else 0, kick=rnd.uniform(.35, .85) if n == 0 else .12); up[i] = m + up.get(i)
            low[i] = strake(side, i, 0, .37, sd + 5, (), rows=4, rag0=0, rag1=.03, base=-.20) + low.get(i)
    for d, part in ((up, "UpperTorso"), (low, "LowerTorso")):
        for ids, p in (((0,), PAINT[0]), ((1, 2), PAINT[1]), ((3, 4, 5), PAINT[3])): cr.add(part, sum((d[i] for i in ids), None), p, crease=30)

    # what lives in the hull
    body = lambda P: tube(P, [(4.2, 0, -.45, 1.55, .95), (5.4, 0, -.5, 1.9, 1.05), (7.0, 0, -.55, 2.2, 1.1), (8.3, 0, -.45, 1.7, 1.0), (9.3, 0, -.5, .9, .8), (10.2, 0, -.4, .5, .6)], 2.2)
    heart = v(0, .62, 6.95)
    chest = lambda P: sub(smax(body(P), np.maximum(4.5 - P[:, 2], P[:, 2] - 9.6), .3) + lumps(P, 3, .13, 1.1), sphere(P, heart + v(0, .25, 0), 1.0), .15)
    cr.add("Growth", chest, lit_by(flesh, [(heart + v(0, .3, 0), 1.9, .9)]), on="UpperTorso", detail=.9, uv=.6)
    hips = lambda P: smax(tube(P, [(1.7, 0, -.2, 1.3, .7), (2.6, 0, -.3, 1.62, .95), (4.0, 0, -.4, 1.8, 1.0), (5.6, 0, -.45, 1.5, .9)], 2.4), np.maximum(1.9 - P[:, 2], P[:, 2] - 5.9), .4) + lumps(P, 6, .10, 1.2)
    cr.add("Ballast", hips, flesh, on="LowerTorso", detail=.6, uv=.6)

    # timbers: gunwales, frames, keel, the scroll at the bow
    rail = lambda side, a, b, n, off: [hull(t, 0, off, side) + np.array([0, .10, 0]) for t in np.linspace(a, b, n)]; sq = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for side in (1, -1): cr.add("UpperTorso", sweep(rail(side, .29, 1.0, 11, .05), [.21] * 10 + [.15], 4, sec=sq), brass if 0 else oak, crease=30); cr.add("LowerTorso", sweep(rail(side, 0, .36, 5, -.14), .17, 4, sec=sq), oak, crease=30)
    for t in (.45, .58, .71): cr.add("UpperTorso", frame_rib(t), lit_by(oak, [(G, .5, .8), (heart, 2.6, .7)]), crease=30)
    cr.add("LowerTorso", sweep([hull(.0, s, -.10, 1) for s in np.linspace(0, 1, 7)] + [hull(.0, s, -.10, -1) for s in np.linspace(1, 0, 7)[1:]], .2, 4, sec=sq, ref=(0, 0, 1)), oak, crease=30)
    gilt = st("plate", 9, base="#b58a35", amount=.42); c = c0 = np.array([3.12, 13.05]); vol = [np.array([0, c[0] + r * np.sin(a), c[1] - r * np.cos(a)]) for a, r in ((a, .80 - .105 * a) for a in np.linspace(0, 6.6, 16))]
    stem = [np.array([0, _y, _z]) for _y, _z in ((hull(t, 1, .06)[1], hull(t, 1, .06)[2]) for t in np.linspace(.27, .98, 11))]
    keelsec = [(-1, -.62), (1, -.62), (1, .62), (-1, .62)]
    cr.add("UpperTorso", sweep(stem + vol, [.36] * 11 + list(np.linspace(.34, .15, 16)), 4, sec=[(-.62, -1), (.62, -1), (.62, 1), (-.62, 1)]), blend(PAINT[3], gilt, lambda P, N, c: step(2.85, 3.0, P[:, 1])), crease=30); cr.add("UpperTorso", rod((-.40, c0[0], c0[1]), (.40, c0[0], c0[1]), .24, n=8, ch=.08), gilt)
    cr.add("LowerTorso", sweep([np.array([0, hull(t, 1, -.14)[1], hull(t, 1, -.14)[2]]) for t in np.linspace(0, .36, 5)], .30, 4, sec=[(-.62, -1), (.62, -1), (.62, 1), (-.62, 1)]), foul, crease=30)
    # foredeck: the peak of the hood
    deck = [[hull(t, 0, -.05, 1) * [k, 1, 1] for k in (1, .33, -.33, -1)] for t in (.86, .92, .985)]; cr.add("UpperTorso", sheet(deck, .16), cream, crease=30)
    # rope belt that holds the two halves together
    belt = lambda t, off: [hull(t + .012 * np.sin(5 * s), s, off, 1) for s in np.linspace(0, 1, 7)] + [hull(t, s, off, -1) for s in np.linspace(1, 0, 7)[1:]]
    for t, o in ((.375, .30), (.41, .27)): p = belt(t, o); cr.add("Fittings", sweep(p + [np.array([-1.2, 1.62, p[0][2] - .3]), np.array([1.2, 1.62, p[0][2] - .34])], .15, 5, closed=True), "rope", on="UpperTorso")

    # flags of the last regatta, like a fringe inside the hood
    F3 = [None] * 3
    for side in (1, -1):
        for k, m in enumerate(pennants(side, (.50, .555, .61, .665, .72, .775, .83, .885), L=.82, w=.60, seed=9 + side)): F3[k] = m + F3[k]
    for m, p in zip(F3, [RECIPES["cloth"](b, stain="#2b2418", fade=.2, k=st.k, seed=5) for b in ("#b03a2c", "#dccfa8", "#5a7086")]): cr.add("Pennants", m, p, on="UpperTorso", crease=60)
    # stern boards across the lower front: close together, so that they read as one panel and not as letters
    for k, (x, z1, w) in enumerate(((-1.52, 4.30, .70), (-.80, 5.00, .74), (-.06, 4.72, .74), (.68, 5.15, .74), (1.42, 4.45, .72))):
        q = 1.02 + .12 * (1 - (x / 1.5) ** 2); cr.add("LowerTorso", mesh.plank((x * .92, q, 2.02), (x * 1.10, q + .04, z1), w, .15, (0, 1, 0), .34, 60 + k, .03), (oak, foul, oak, oak, foul)[k], crease=30)
    cr.add("LowerTorso", mesh.plank((-2.0, 1.24, 2.62), (2.0, 1.24, 2.50), .28, .12, (0, 1, 0), .1, 4, .03), oak, crease=30)

    # light in the splits
    cr.add("Glow_Splits", G, cold, on="UpperTorso")

    # weak spot: a ship's lantern with something alive in it
    cr.add("Weak_Lantern", lambda P: ellipsoid(P, heart, (.66, .56, .74)) + lumps(P, 2, .05, 2.4), "glow", on="UpperTorso", tris=260, note="opened up by the stagger clip and when the thwarts are broken")
    cage = ring(heart + v(0, .05, .78), .52, .11, (0, 0, 1), 10, 4) + ring(heart + v(0, .05, -.78), .52, .11, (0, 0, 1), 10, 4)
    for a in np.radians((20, 90, 160)): d = v(np.cos(a), np.sin(a), 0); cage = sweep([heart + v(0, .05, .78) + d * .52, heart + v(0, .05, 0) + d * .74, heart + v(0, .05, -.78) + d * .52], .06, 4) + cage
    cr.add("Fittings", cage + lathe(heart + v(0, .05, .8), heart + v(0, .05, 1.35), [(0, .5), (.5, .30), (1, .10)], 8), brass)
    x = lambda t, off=-.1: hull(t, 0, off)[0]
    cr.add("Armor_Thwarts", mesh.plank((-3.02, 1.42, 7.75), (2.98, 1.46, 7.18), .62, .17, (0, 1, 0), .35, 3, .03), boatpaint(st, "#c9b88e", under="#7a3a2c", seed=41, chip=.66, axis=(1, 0, -.1)), on="UpperTorso", crease=30); cr.add("Armor_Thwarts", sum((mesh.rivet((x, 1.53, 7.465 - .095 * x + dz), (0, 1, 0), .10, 6) for x, dz in ((-2.62, .12), (-2.40, -.12), (2.38, .12), (2.60, -.12))), None), "trim"); cr.add("Armor_Thwarts", mesh.plank((-3.0, 1.40, 6.55), (3.05, 1.44, 5.98), .55, .17, (0, 1, 0), .4, 8, .03), oak, crease=30)

    # ---- face: the figurehead, turned inwards.  Above the break a carved lady, below it a trap of splinters
    C = v(0, .82, 9.86); u = 1.40; q_ = lambda P: (P - C) / F(u); m2 = lambda q: q * v(1, 1, 1) if 0 else np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1)
    WAVES = [([(.03, .02, 1.22), (.34, .02, 1.08), (.70, -.18, .74), (.93, -.24, .22), (.90, -.10, -.26), (1.06, -.02, -.52)], [.13, .19, .21, .20, .16, .09]),
             ([(.02, .28, 1.06), (.32, .32, .90), (.64, .14, .56), (.80, .04, .12), (.78, .10, -.28), (.90, .22, -.50)], [.09, .14, .15, .14, .11, .06])]
    zig = lambda z: -.20 - .26 * (z - .3) + .075 * (2 * np.abs((z * 2.6 + .3) % 1 * 2 - 1) - 1)                                                              # the crack across her forehead
    def mask(P):
        q = q_(P); a = m2(q); d = ellipsoid(a, (0, -.10, .12), (.86, .66, 1.04)); d = smin(d, ellipsoid(a, (.42, .22, -.22), (.32, .30, .30)), .18)            # cheeks
        d = smin(d, chain(a, [(.06, .60, .36), (.34, .56, .47), (.66, .30, .38)], [.10, .12, .08], .05), .10)                                                   # brows
        d = sub(d, ellipsoid(a, (.37, .60, .17), (.27, .27, .155), rot(0, -13, 0)), .06)
        d = smin(d, chain(a, [(0, .52, .40), (0, .66, .08), (0, .80, -.18)], [.075, .09, .13], .03), .07); d = smin(d, sphere(a, (.12, .62, -.20), .085), .06)
        d = smin(d, ellipsoid(a, (0, .56, -.44), (.26, .14, .09)), .06)                                                                                          # upper lip
        for pts, rs in WAVES: d = smin(d, curve(a, pts, rs, 4), .05)                                                                                            # carved waves of hair
        jag = -.52 + .10 * np.sin(q[:, 0] * 9) + .06 * np.sin(q[:, 0] * 21 + 1); d = smax(d, jag - q[:, 2], .03)                                                 # broken off below the lip
        d = d + .022 * step(.12, .0, ishair(q)) * np.sin(38 * (ishair_side(a))); crack = np.abs(q[:, 0] - zig(q[:, 2])) - .045 * step(.12, .55, q[:, 2]) - .01; d = sub(d, smax(crack, np.maximum(.1 - q[:, 1], .14 - q[:, 2]), .02), .02); return d * F(u)
    ishair = lambda q: np.min([curve(m2(q), pts, rs, 4) for pts, rs in WAVES], 0)
    ishair_side = lambda a: a[:, 1] * .8 + a[:, 0] * .45 + a[:, 2] * .35
    paintface = boatpaint(st, "#f2e7c8", under="#9a6a50", seed=21, chip=.18, slime=.03, k=1.0); hair = boatpaint(st, "#6b2415", under="#b9853c", seed=26, chip=.24, slime=.1)
    spot = lambda q, c_, r, R_=None: ellipsoid(q, c_, r, R_)
    def makeup(P, N, c, col):                                                             # what is left of the paint: rouge, lips, brows, lashes
        q = q_(P); a = m2(q); front = q[:, 1] > .1; w = lambda d, e=.03: step(e, -e, d) * front; wear = .55 + .45 * step(.35, .55, fbm(P, 2.2, 31, 3))
        col = mix(col, hexrgb("#a8382c")[None], w(spot(a, (.52, .35, -.20), (.21, .5, .17)), .08) * .75 * wear); col = mix(col, hexrgb("#8e1f1c")[None], w(spot(a, (0, .66, -.46), (.29, .3, .085))) * .95 * wear)
        col = mix(col, hexrgb("#2a1a14")[None], w(chain(a * v(1, 0, 1), [(.10, 0, .44), (.36, 0, .56), (.68, 0, .42)], [.045, .055, .02], .02), .012) * .95); return mix(col, hexrgb("#15100e")[None], w(spot(a, (.37, .5, .16), (.31, .5, .20), rot(0, -13, 0)), .05) * .92)
    fp = crusted(blend(over(paintface, makeup), hair, lambda P, N, c: step(.05, .02, ishair(q_(P)))), crust, lambda P: (q_(P)[:, 0] - .70) * .9 + (.05 - q_(P)[:, 2]) * .35, k=st.k, seed=9, amp=.16)
    fp = lit_by(fp, [(C + v(s * .37, .72, .16) * u, .62, .55) for s in (-1, 1)] + [(C + v(0, .62, -.74) * u, 1.15, .75), (C + v(.32, .75, .7) * u, .0001 + .5, .5)])
    cr.add("Head", mask, fp, detail=2.6, voxel=.05)
    cr.add("Head", lambda P: capsule(P, (0, .0, 8.7), (0, -.1, 9.9), .72, .85), "dark", detail=.5)
    def gaze(P, N, c):                                                                    # hot in the middle, deep blue at the rim
        a = m2(q_(P)); d = length((a - v(.35, 0, .15)) * v(1, 0, 1.7)); return mix(mix(np.tile(hexrgb("#e6f2ff"), (len(P), 1)), hexrgb("#3f9bff")[None], step(.035, .10, d)), hexrgb("#0d2f9a")[None], step(.12, .22, d))
    gaze.lit = 1.0
    cr.add("Glow_Eyes", sum((ball(C + v(s * .37, .40, .16) * u, (.215 * u, .14 * u, .105 * u), 9, 5, rot(0, -13 * s, 0)) for s in (-1, 1)), None), gaze, on="Head")
    cr.add("Glow_Crack", sweep([C + v(float(zig(np.array([z]))[0]), y, z) * u for z, y in ((.16, .44), (.33, .52), (.50, .50), (.69, .44), (.88, .36), (1.07, .22))], [.05, .07, .08, .08, .08, .06], 4), cold, on="Head")
    jy = rig.at("Jaw")
    cr.add("Head", sum((shard(C + v(x, .42 - .5 * x * x, -.46) * u, C + v(x * 1.02, .50 - .5 * x * x, -.46 - l) * u, .085 * u, 4, k) for k, (x, l) in enumerate(((-.52, .30), (-.33, .42), (-.13, .26), (.10, .46), (.30, .28), (.50, .40)))), None), st("bone", 2, base="#d8cba2"))
    J = [jy + v(x, y, z) for x, y, z in ((1.02, -.42, .26), (.99, .10, .02), (.80, .62, -.20), (.42, 1.02, -.34), (0, 1.16, -.40))]; J = J + [p * v(-1, 1, 1) for p in J[-2::-1]]
    beam = sweep(J, [.20, .24, .28, .31, .34, .31, .28, .24, .20], 8, sec=[(-.62, -1.05), (.62, -1.05), (.85, -.7), (.85, .7), (.62, 1.05), (-.62, 1.05), (-.85, .7), (-.85, -.7)], ref=(0, 0, 1)); keel_oak = st("wood", 9, base="#4a3524", axis=(1, 0, 0))
    cr.add("Jaw", beam, crusted(keel_oak, crust, lambda P: (P[:, 0] - .35) * .6, k=st.k, seed=3, amp=.2), crease=40)
    cr.add("Jaw", lambda P: ellipsoid(P, jy + v(0, .30, -.40), (.80, .85, .17)) + lumps(P, 8, .05, 2.0), "dark", detail=.5)
    cr.add("Jaw", ring(J[4] + v(0, 0, 0), .36, .06, (1, 0, 0), 8, 4) + sum((ball(p, .19, 7, 4) for p in (jy + v(1.0, -.1, .10), jy + v(-1.0, -.1, .10))), None), brass)
    raw = st("wood", 11, base="#b39a6c", dark="#4a3520", slime="#5b5a34", wet=.2)
    cr.add("Jaw", sum((shard(jy + v(x, y, -.30), jy + v(x * 1.04, y + .10, -.22 + l), .15, 4, k) for k, (x, y, l) in enumerate(((-.90, .22, .70), (-.70, .66, 1.05), (-.36, .98, .62), (-.02, 1.12, 1.12), (.32, 1.02, .60), (.62, .76, .98), (.88, .30, .66)))), None), raw)
    for k, (x, y, z, r) in enumerate(((.75, .95, -.25, .17), (.98, .62, .0, .13), (.50, 1.28, -.45, .14))): cr.add("Jaw", barnacle(jy + v(x, y, z), (x, y, .2), r, r * 1.1, 6, k), st("bone", 3, base="#b9b093"))
    cr.add("Glow_Maw", lambda P: ellipsoid(P, C + v(0, .02, -.62) * u, (.62, .48, .42)), "glow", on="Head", tris=120)

    # ---- oars
    def oar(side):
        n = "Right" if side > 0 else "Left"; S, E, W = (rig.at(n + k).astype(float) for k in ("UpperArm", "LowerArm", "Hand")); a = unit(E - S); b = unit(W - E); wood_ = st("wood", 30 + side, base="#7d6040", axis=tuple(a))
        cr.add(n + "UpperArm", rod(S - a * 1.75, E + a * .28, .25, .32, 8, .04) + rod(S - a * 2.1, S - a * 1.35, .34, .31, 8, .06), wood_)
        cr.add(n + "UpperArm", mesh.lathe(S - a * .42, S + a * .42, [(0, .34), (.12, .43), (.5, .47), (.88, .43), (1, .34)], 9), "leather"); cr.add(n + "UpperArm", rod(S + a * .9, S + a * 1.55, .325, .335, 8), red)
        for k, (d, l) in enumerate((((.12, .05), .75), ((-.10, .08), .55), ((.02, -.12), .62))): cr.add(n + "UpperArm", shard(E + a * .1 + v(d[0], d[1], 0), E + a * (.1 + l) + v(d[0] * 1.8, d[1] * 1.8, 0), .13, 4, k), wood_)
        cr.add(n + "LowerArm", rod(E - b * .45, W + b * .3, .31, .29, 8, .03), wood_); cr.add(n + "LowerArm", coil(E - b * .42, E + b * .46, .39, .13, 4), "rope"); cr.add(n + "LowerArm", rod(W - b * .75, W - b * .35, .325, .325, 8), cream)
        # blade: local x across, z up, hung from the wrist
        if side > 0: pts = [(-.24, .35), (.24, .35), (.36, -.15), (.78, -.85), (.88, -2.0), (.84, -2.7), (.60, -3.10), (.50, -2.45), (.32, -2.35), (.22, -3.35), (-.02, -2.80), (-.12, -2.2), (-.28, -2.55), (-.42, -3.2), (-.70, -2.85), (-.84, -1.9), (-.74, -.85), (-.36, -.15)]
        else: pts = [(-.24, .35), (.24, .35), (.36, -.15), (.78, -.85), (.86, -1.5), (.55, -1.36), (.44, -2.0), (.20, -1.85), (.10, -2.7), (-.14, -3.6), (-.36, -2.7), (-.52, -1.9), (-.76, -.9), (-.36, -.15)]
        cr.add(n + "Hand", plate(pts, .24, W, rot(-4, 0, 0), .07), boatpaint(st, "#8e2f27" if side > 0 else "#cfc09a", under="#c7b88f", seed=33 + side, chip=.5), crease=30); cr.add(n + "Hand", rod(W + v(0, 0, .3), W + v(0, .06, -1.6), .27, .10, 8), wood_); cr.add(n + "Hand", ring(W + v(0, 0, -.05), .29, .10, b, 9, 4), brass)
        # rowlock on the gunwale
        cr.add("Fittings", ball(S * [1, 1, 1] - v(side * .22, 0, 0), .34, 8, 5) + mesh.box(S - v(side * .45, .05, 0), (.55, .5, 1.1), .08), brass)
    oar(1); oar(-1)

    # ---- legs: barnacled stumps bound with mooring rope, mussel shells for toes
    cr.pair("*UpperLeg", lambda P: capsule(P, rig.at("RightUpperLeg"), rig.at("RightLowerLeg"), .74, .66) + lumps(P, 11, .08, 1.5), "skin", detail=.7)
    A = rig.at("RightLowerLeg"); B = rig.at("RightFoot"); cr.pair("*LowerLeg", lambda P: capsule(P, A, B, .62, .54), "skin", detail=.6); cr.pair("*LowerLeg", coil(A - v(0, 0, .15), B + v(0, 0, .12), .66, .15, 3, 10), "rope")
    cr.pair("*Foot", lambda P: smin(ellipsoid(P, (B[0] + .02, B[1] + .30, .42), (.86, 1.12, .66)), sphere(P, B, .58), .3) + lumps(P, 12, .09, 1.7), "skin", detail=1.0)
    shell = lambda x, y, yaw, l: lathe((0, 0, 0), (0, l, -.10), [(0, .16), (.25, .30), (.65, .26), (1, 0)], 7).at((x, y, .30), rot(0, 0, yaw), (1, 1, .8))
    cr.pair("*Foot", shell(B[0] - .48, B[1] + 1.02, 14, .62) + shell(B[0] + .02, B[1] + 1.18, 0, .72) + shell(B[0] + .52, B[1] + 1.0, -16, .60), RECIPES["bone"](base="#272c3c", root="#0d0f16", k=1.4))

    # ---- things that swing
    R = rig.at("Rudder"); cr.add("Rudder", plate([(-.15, .2), (-.15, -2.3), (-.9, -2.4), (-1.25, -1.9), (-1.05, -.9), (-.5, -.2), (-.45, .2)], .2, R + v(0, .1, 0), rot(0, 0, 90), .05), foul, crease=30); cr.add("Rudder", rod(R + v(0, 0, .35), R - v(0, 0, .75), .17, n=7) + mesh.box(R + v(0, -.25, -.75), (.34, .7, .16), .03), brass)
    for s, n in ((-1, "KelpLeft"), (1, "KelpRight")):
        p = rig.at(n).astype(float); m = None; cr.add("Fittings", ball(p - [0, .06, 0], .26, 7, 4), "rope")
        for k in range(3): m = ribbon(p + [.34 * k - .32, .10 + .05 * k, .10], ((1.5, 2.2, 1.3), (1.9, 2.9, 2.2))[s > 0][k], .46, (.15 * k - .1, 1, 0), .13, 50 + 7 * k + s, 7) + m
        cr.add(n, m, kelp); cr.add(n, ball(p, (.62, .20, .17), 8, 4), kelp)
    b0 = v(-1.75, 1.78, 4.55); buoy = mesh.ring(b0, .78, .27, (-.18, 1, .12), 16, 6)
    ang = lambda P: np.arctan2(P[:, 2] - b0[2], P[:, 0] - b0[0]); cr.add("Armor_Lifebuoy", buoy, crusted(blend(cream, red, lambda P, N, c: step(-.05, .05, np.sin(ang(P) * 4 + .4))), crust, lambda P: .55 - length(P - b0 - v(-.45, 0, -.62)), k=st.k, seed=2, amp=.3), on="LowerTorso")
    cr.add("Armor_Lifebuoy", rod(b0 + v(.2, -.1, .75), b0 + v(.35, -.25, 1.35), .09, n=5), "rope")

    pts, nrm = scatter(lambda P: np.min([capsule(P, hull(t, .85, .1, s), hull(t + .1, .85, .1, s), .1) for t in (.02, .12, .5) for s in (1, -1)], 0), (-3, -3, 1.8), (3, 1, 9), 0) if 0 else ([], [])
    rb = np.random.default_rng(12); B_ = None
    for k in range(20):
        t, s, side = rb.uniform(.02, .34) if k % 3 else rb.uniform(.4, .9), rb.uniform(.45, .95), 1 if rb.random() > .5 else -1; low_ = t < .20; p = hull(t, s, -.05 if low_ else .16, side); n = p - hull(t, s, -.8, side); B_ = barnacle(p, n, rb.uniform(.16, .30), rb.uniform(.16, .28), 6, k); cr.add("LowerTorso" if low_ else "UpperTorso", B_, st("bone", 3, base="#b9b093"))
    for n, k in dict(Head=1.65, Jaw=1.35, Glow_Eyes=1.5, Glow_Splits=.2, Glow_Crack=.6, Growth=.45, Ballast=.35, LowerTorso=.85, Fittings=.85, Weak_Lantern=.9, RightHand=1.1, LeftHand=1.1, LeftUpperArm=1.15, RightUpperArm=1.15, RightLowerLeg=1.15).items(): cr.pieces[n].uv = k      # sharper where players look
    return cr
