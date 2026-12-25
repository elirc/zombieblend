"""The Candlewright: a wax giant who makes candles out of himself.  A boiling vat rides on his back, a brass snuffer guards the wick on his head,
his left fingers are lit candles and his ladle is as long as a man."""
from kit import *
from waxlib import *
from steady import steady

IVORY = dict(base="#dcc78f", deep="#7d4518", light="#f8eecb"); TALLOW = dict(base="#cba968", deep="#6e3d15", light="#efdca6")


CARRY = {"RightUpperArm": (-16, 0, 20), "RightLowerArm": (70, 0, 0), "RightHand": (4, 0, 0), "LeftUpperArm": (-6, 0, -36), "LeftLowerArm": (98, 0, 0), "LeftHand": (78, 0, 0)}


def carry(name, t, T, pose):
    """Between blows he carries the ladle upright in front of him and holds the candle hand up like a candlestick."""
    if name not in ("walk", "slam", "sweep", "cast", "stagger", "death"): return
    a = 2 * np.pi * t / T; w = 1.0 if name == "walk" else 1 - ease(t, 0, .55) if name == "death" else max(1 - ease(t, 0, .55), ease(t, T - .8, T)); g = name == "walk"
    sway = {"RightUpperArm": (7 * np.cos(a - .3) * g, 0, 2 * np.sin(a) * g), "RightLowerArm": (5 * np.cos(a - .9) * g, 0, 0), "LeftUpperArm": (-6 * np.cos(a - .3) * g, 0, 2 * np.sin(a) * g), "LeftLowerArm": (-4 * np.cos(a - .9) * g, 0, 0)}
    if name == "slam":                                                                     # long handle: straighten the arm so that the ladle stands up behind him instead of diving into the vat
        k = float(ease(t, .5, 1.25) * (1 - ease(t, 1.86, 2.08))); pose["RightLowerArm"] = pose["RightLowerArm"] * (1 - k) + np.array([16.0, 0, 0]) * k; pose["RightHand"] = pose["RightHand"] * (1 - k) + np.array([-58.0, 0, 0]) * k
    if name == "death": k = float(ease(t, 2.3, 3.2)); pose["RightHand"] = pose["RightHand"] * (1 - k) + np.array([-62.0, 0, 0]) * k; pose["RightUpperArm"] = pose["RightUpperArm"] + np.array([0, 0, 10.0]) * k      # the ladle drops to the ground
    if name == "stagger": pose["Waist"] = pose["Waist"] + [-15 * float(ease(t, 1.0, 1.6) * (1 - ease(t, 2.5, 3.1))), 0, 0]      # bows deeper, so the mouth of the vat faces the players
    for j, q in CARRY.items(): pose[j] = np.asarray(pose.get(j, (0, 0, 0)), float) * (1 - w) + (np.asarray(q, float) + sway.get(j, 0)) * w


def cast(rig):
    """Reaches back over his shoulder, dips the ladle into the vat, then flings boiling wax forward in an arc."""
    p = 1.0; up, hit, T = 2.25, 2.62, 4.7; y = -.95
    feet = motion._foot_step(rig, 1, .75, .25, .95, 3.4, 4.1)

    def body(t):
        stir = 4 * np.sin((t - 1.4) * 11) * ease(t, 1.4, 1.5) * (1 - ease(t, 1.8, 1.95))
        q = tracks(t, pos=[(0, (0, y, 0)), (1.2, (.25, y - .25, .55)), (up, (.2, y - .15, .75)), (hit, (-.1, y - .75, -.55), "in"), (3.1, (-.1, y - .75, -.5)), (T, (0, y, 0))], rot=[(0, 0), (1.2, (6, -8, 0)), (up, (9, -14, 0)), (hit, (-9, 10, 0), "in"), (3.1, (-9, 9, 0)), (T, 0)],
                   Waist=[(0, -8), (1.2, (8, -10, 0)), (up, (13, -18, 0)), (hit, (-20, 14, 0), "in"), (3.1, (-20, 13, 0)), (T, -8)], Neck=[(0, 5), (1.2, (2, 14, 0)), (up, (0, 20, 0)), (hit, (14, -8, 0), "in"), (3.1, (14, -8, 0)), (T, 5)],
                   ArmR=[(0, (-16, 0, 20)), (.70, (74, 20, 26)), (1.10, (97, 33, 16)), (1.40, (101, 32, 26)), (1.95, (102, 32, 26)), (up, (112, 28, 12)), (hit, (84, 0, 2), "in"), (3.1, (74, 0, 4)), (T, (-16, 0, 20))], ElbowR=[(0, 70), (.70, 78), (1.10, 83), (1.40, 99), (1.95, 100), (up, 72), (hit, 10, "in"), (3.1, 14), (T, 70)], WristR=[(0, 4), (.70, 6), (1.10, (-2, 0, 9)), (1.40, (-3, 0, -15)), (1.95, (-3, 0, -15)), (up, (-14, 0, 4)), (hit, 30, "in"), (2.9, 26), (T, 4)],
                   ArmL=[(0, (-6, 0, 36)), (1.2, (36, 0, 34)), (up, (46, 0, 40)), (hit, (-22, 0, 42), "in"), (3.1, (-18, 0, 38)), (T, (-6, 0, 36))], ElbowL=[(0, 98), (up, 80), (hit, 70), (T, 98)], WristL=[(0, 78), (up, 70), (hit, 50), (T, 78)])
        q["WristR"] = q["WristR"] + [stir, 0, 0]; return q
    A, miss = bake(rig, "cast", T, motion.grid(T, (up, hit + .12), hit), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[2.5, 2.8], projectile=dict(leaves="Glow_LadleWax", at=2.56, note="spawn a glob of boiling wax here and a burning puddle where it lands"), events=[dict(t=0.0, name="WindUp"), dict(t=1.4, name="Dip"), dict(t=up, name="Swing"), dict(t=hit, name="Fling"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["RightHand"]), miss


def make():
    rig = humanoid(height=10.4, legs=.27, shoulders=1.10, arms=1.12, hunch=1.0, head=1.2, stance=1.42, bulk=1.45, foot=1.15)
    rig.move("Neck", at=(0, 1.95, 7.75)); rig.j["Neck"]["r"] = .7
    rig.move("LeftHand", by=(-.05, 0, -.25)); rig.move("RightHand", by=(0, 0, -.05))
    # ---- vat axis
    va, vb = v(.18, -2.35, 5.7), v(-.25, -3.05, 10.35); VM = frame(vb - va); ax = unit(vb - va); L = float(np.linalg.norm(vb - va))
    on = lambda t, r=0, a=0: va + (vb - va) * t + VM @ v(r * np.cos(np.radians(a)), r * np.sin(np.radians(a)), 0)
    rod_z = lambda x: 10.62 + .055 * x
    for s, n in ((1, "Right"), (-1, "Left")): rig.add(n + "Candles", "Waist", (s * 3.25, -2.15, rod_z(s * 3.25) - .1), limits=dict(x=(-60, 60), y=(-20, 20), z=(-60, 60)), r=.12, dangle=dict(stiff=.75, damp=.16, hang=.85, max=50), open=True)
    rig.add("Apron", "Root", (0, 1.72, 3.45), limits=dict(x=(-40, 60), y=(-10, 10), z=(-20, 20)), r=.32, dangle=dict(stiff=.9, damp=.35, hang=.35, max=30))
    rig.layers = [carry]
    st = style("waxworks", pal=dict(hot="#fff2a0", mid="#ffc42a", cool="#f28a10"))
    cr = Creature("The Candlewright", rig, st, asym="the ladle is in its RIGHT hand; the fingers of its LEFT hand are lit candles",
                  clips=dict(walk=dict(pace=1.35, neck=6), slam=dict(wind=1.9, hold=.9), sweep=dict(arm="Left", wind=1.6), cast=cast), hero=dict(clip="walk", t=.35, yaw=-35, attack="cast", glow=.55))
    N, HR, HL, W = rig.at("Neck"), rig.at("RightHand"), rig.at("LeftHand"), rig.at("Waist"); u = 1.12
    iron = ("metal", dict(base="#443d3a", rust="#7a4122", dark="#171314", shine="#b3a596", rusty=.55, wear=.8)); copper = ("verdigris", dict(base="#8a4e2a", green="#5a8a74", dark="#26140c", shine="#e8a878", amount=.42)); brass = ("verdigris", dict(base="#a87c30", green="#5d8468", dark="#3a2709", shine="#f4d88c", amount=.28))
    leather = leathery(); wood = ("wood", dict(axis=(1, 0, .05))); strapp = leathery("#33211a", "#86603f", 3, splash=.12); molten = dict(hot="#fff2a0", mid="#ffc42a", cool="#f28a10")
    melt = v(*on(.93)); wx = lambda kind=IVORY, **kw: waxy(**{**kind, **kw})

    # ---- trunk: a pear that has slumped into its belt, wax from the vat frozen over the left shoulder
    def flesh(P):
        q = sym(P); d = ellipsoid(P, (0, .80, 4.95), (2.36, 2.02, 1.70)); d = smin(d, ellipsoid(P, (0, .85, 4.05), (2.42, 1.90, .74)), .25); d = smin(d, ellipsoid(P, (0, -.10, 7.25), (2.0, 1.45, 1.8)), .7)
        d = smin(d, sphere(q, (2.05, -.02, 8.55), 1.02), .5); d = smin(d, capsule(P, (0, -.4, 8.45), (0, 1.55, 7.75), 1.25, .85), .5)
        d = smin(d, ellipsoid(q, (.95, 1.02, 6.55), (.95, .62, .62), rot(20, 0, 0)), .30)                                  # sagging breast folds
        return d
    left = lambda P: smin(capsule(P, (-1.1, -1.5, 9.35), (-2.0, .10, 8.85), .75, .98), capsule(P, (-1.9, .1, 8.85), (-1.2, 1.05, 8.0), .80, .55), .6)
    mass = lambda P: smin(flesh(P), left(P), .5) + lumps(P, 3, .05, .6)

    def edge(P): L_ = step(.45, -.65, P[:, 0]); a = np.arctan2(P[:, 1] + .3, P[:, 0]); return (7.75 + .16 * np.sin(5 * a + 1)) * (1 - L_) + (6.95 + .20 * np.sin(6 * a)) * L_
    at = lambda a, z, R_=3.0: v(R_ * np.cos(np.radians(a)), -.2 + R_ * np.sin(np.radians(a)), z)
    trunk, fresh = poured(mass, edge, [(at(104, 6.8), 2.0, .27), (at(121, 6.75), 2.9, .33), (at(139, 6.9), 1.5, .28), (at(158, 6.8), 2.3, .30), (at(186, 6.8), 1.5, .27), (at(215, 6.9), 2.4, .30), (at(250, 7.0), 1.4, .27), (at(292, 7.4), 1.9, .28), (at(330, 7.6), 1.2, .26), (at(10, 7.6), 1.9, .29), (at(38, 7.6), 1.1, .25), (at(62, 7.6), 1.5, .26)])
    cr.add("UpperTorso", trunk, blend(wx(TALLOW, seed=2), wx(warm=[((-1.2, -1.2, 9.9), 1.7, .8), ((.4, -1.4, 9.5), 1.2, .5)], seed=3), fresh), detail=1.35)
    bib = lambda P: smax(flesh(P) - .10, np.maximum(np.maximum(P[:, 2] - 6.35 - .12 * np.cos(P[:, 0] * 2.2), np.abs(P[:, 0]) - (1.05 + .34 * (6.4 - P[:, 2]))), .4 - P[:, 1]), .05)
    strap = lambda P: smax(flesh(P) - .10, np.maximum(np.abs(np.abs(P[:, 0]) - 1.02 - .10 * (P[:, 2] - 6.3)) - .23, np.maximum(6.0 - P[:, 2], -.9 - P[:, 1])), .04)
    cr.layer("UpperTorso", bib, leather); cr.layer("UpperTorso", lambda P: smax(strap(P), .1 - P[:, 0], .03), strapp)
    for s in (1,): p = snap(strap, (s * 1.03, 2.0, 6.45)); cr.add("UpperTorso", mesh.ring(p, .27, .07, axis=normal(flesh, p), n=8, m=4), brass)

    # ---- the vat
    prof = [(0, 1.05), (.05, 1.45), (.26, 1.92), (.60, 2.02), (.86, 1.80), (.88, 2.02), (.99, 2.10), (1.0, 1.86), (.86, 1.66), (.84, 0)]
    cr.add("Vat", mesh.lathe(va, vb, prof, 16), copper, on="UpperTorso", crease=32)
    for t, r in ((.20, 1.86), (.62, 2.06)): cr.add("Vat", mesh.lathe(on(t - .035), on(t + .035), [(0, r - .06), (.1, r + .07), (.9, r + .07), (1, r - .06)], 16), iron)
    for a in (150, 30): c = on(.70, 2.16, a); cr.add("Vat", mesh.ring(c + v(0, 0, -.35), .42, .10, axis=VM @ v(np.cos(np.radians(a)), np.sin(np.radians(a)), 0), n=10, m=4), iron)
    rim = [on(.985, 1.98, a) for a in np.linspace(0, 360, 17)[:-1]]; collar = lambda P: torus(P, on(.985), 1.97, .24, VM); shell = lambda P: np.minimum(cyl(P, on(.02), on(1.0), 2.02, .3), collar(P))
    vr = drops([(on(.985, 2.08, a), d, r) for a, d, r in ((66, .9, .27), (92, 1.7, .30), (116, 1.0, .26), (144, 2.6, .34), (172, 1.3, .28), (203, 3.5, .36), (230, 1.5, .28), (256, 2.4, .33), (284, 1.0, .27), (310, 3.1, .35), (338, 1.6, .29), (8, 2.5, .32), (38, 1.2, .27))], lambda p, t: unit(((va + vb) / 2 - p) * F([1, 1, 0])) * .16 * min(t, 1.2))
    cr.add("Vat", lambda P: smin(collar(P) + lumps(P, 6, .08, .8), vr(P), .24), wx(warm=[(on(1.03, 1.2, a), .9, .6) for a in range(0, 360, 60)], seed=9), tris=1250)
    dome = lambda P: smin(smax(ellipsoid(P, on(.87), (1.86, 1.86, 1.35), VM), -(P - on(.88)) @ ax, .05), sphere(P, on(1.07, .9, 200), .70), .12)
    boil = lambda P: smin(smin(dome(P), sphere(P, on(1.09, .85, 60), .64), .1), smin(sphere(P, on(1.17, .4, 320), .50), sphere(P, on(1.05, 1.35, 130), .42), .1), .1)
    cr.add("Weak_Melt", boil, ("glow", dict(freq=.8, **molten)), on="Vat", tris=420, note="the boiling wax in the vat: it tips towards the players when he bows")
    # ---- dipping rods with candles
    for y, z, x0, x1 in ((-2.15, .1, -4.1, 4.1), (-3.75, .15, -3.3, 3.5)): cr.add("Vat", mesh.rod((x0, y, rod_z(x0) + z), (x1, y, rod_z(x1) + z), .13, n=6), wood)
    def taper(x, y, L_, r, dx=0): t = v(x, y, rod_z(x) + .02); return mesh.lathe(t + v(0, 0, .22), t + v(dx, 0, -L_), [(0, .05), (.10, .06), (.13, r * .55), (.55, r * .85), (.93, r), (1, r * .5)], 7)
    for s, n in ((1, "Right"), (-1, "Left")):
        for i, (dx, Ln, r) in enumerate(((-.42, 1.75, .19), (.02, 2.15, .22), (.46, 1.55, .19)) if s > 0 else ((-.45, 2.2, .21), (0, 1.6, .19), (.42, 1.9, .20))): cr.add(n + "Candles", taper(s * 3.25 + dx, -2.15, Ln, r), wx(IVORY if (i + s) % 2 else TALLOW, seed=i, soot=0), crease=60)

    # ---- hips, apron, legs
    cr.add("LowerTorso", lambda P: smin(ellipsoid(P, (0, .15, 3.15), (2.0, 1.55, .85)), ellipsoid(sym(P), (1.25, 0, 2.7), (1.0, 1.05, .85)), .3), wx(TALLOW, seed=5))
    belt = lambda P: smax(np.abs(ellipsoid(P, (0, .35, 3.45), (2.42, 1.98, 1.9))) - .16, np.abs(P[:, 2] - 3.50) - .23, .05); cr.add("LowerTorso", belt, strapp, detail=.7)

    def flap(P):
        z = P[:, 2]; w = 1.55 + .10 * (3.6 - z); y = 2.02 - .34 * P[:, 0] ** 2 * .55 + .05 * np.sin(P[:, 0] * 4.5) * (3.6 - z); d = np.maximum(np.abs(P[:, 1] - y) * .85 - .10, np.abs(P[:, 0]) - w); return smax(d, np.maximum(z - 3.75, 1.02 + .14 * np.sin(P[:, 0] * 3.1 + 1) - z), .07)
    cr.add("Apron", flap, leather, detail=.8)
    cr.layer("Apron", lambda P: smin(hang([((-1.1, 1.72, 3.7), 1.5, .20), ((-.6, 1.95, 3.7), 2.0, .24), ((.0, 2.08, 3.7), 1.2, .17), ((.75, 1.95, 3.7), 1.75, .20), ((1.2, 1.7, 3.7), .9, .17)], 3)(P), capsule(P, (-1.3, 1.6, 3.7), (1.3, 1.6, 3.7), .14), .2), wx(seed=6))
    for s, n in ((1, "Right"), (-1, "Left")):
        h, k_, a = rig.at(n + "UpperLeg"), rig.at(n + "LowerLeg"), rig.at(n + "Foot")
        cr.add(n + "UpperLeg", lambda P, h=h, k_=k_: smin(capsule(P, h, k_, 1.02, .88), ellipsoid(P, k_ + v(0, .05, .28), (1.08, 1.02, .42)), .15) + lumps(P, 7, .06, 1.0), wx(TALLOW, seed=7), detail=.8)
        base = lambda P, k_=k_, a=a: capsule(P, k_, a, .82, .80) + lumps(P, 8, .05, 1.1); eg = lambda P, k_=k_, s=s: 1.12 + .10 * np.sin(5 * np.arctan2(P[:, 1] - k_[1], P[:, 0] - k_[0]) + s)
        shin, fr = poured(base, eg, [(k_ + v(1.6 * np.cos(q), 1.6 * np.sin(q), -.45), l_, .20) for q, l_ in ((.3, .7), (1.35, .8), (2.3, .6), (3.4, .8), (4.6, .65), (5.5, .75))], .12, .08); cr.add(n + "LowerLeg", shin, blend(wx(dict(TALLOW, base="#b58f52"), seed=8), wx(seed=18), fr), detail=.9)

        def foot(P, a=a, s=s):
            q = P - v(a[0], a[1], 0); an = np.arctan2(q[:, 1] - .35, q[:, 0]); lob = 1 + .10 * np.sin(5 * an + s) + .06 * np.sin(9 * an + 2 * s); e = np.stack([q[:, 0] / lob, (q[:, 1] - .38) / lob, q[:, 2]], 1)
            d = ellipsoid(e, (0, 0, .02), (1.10, 1.20, .34)); return smin(d, capsule(q, (0, 0, .62), (0, .30, .35), .80, .72), .45)
        cr.add(n + "Foot", foot, wx(TALLOW, seed=9, soot=.5), detail=.9)

    # ---- arms
    sh, el = rig.at("RightUpperArm"), rig.at("RightLowerArm")
    ra = lambda P: smin(capsule(P, sh, el, .92, .70), ellipsoid(P, sh * .55 + el * .45 + v(.1, .1, 0), (.95, .92, 1.0)), .3) + lumps(P, 4, .05, 1.0)
    ru, fr = poured(ra, lambda P: 7.75 + .15 * np.sin(4 * np.arctan2(P[:, 1] - sh[1], P[:, 0] - sh[0])), [(sh + v(2 * np.cos(q), 2 * np.sin(q), -1.25), l_, .24) for q, l_ in ((-.2, 1.7), (1.0, 1.1), (2.2, 1.5), (3.6, .9), (5.0, 1.4))], .11, .07); cr.add("RightUpperArm", ru, blend(wx(TALLOW, seed=11), wx(seed=12), fr), detail=1.1)
    cr.add("RightLowerArm", lambda P: capsule(P, el, HR, .74, .62), wx(seed=12), detail=.6)
    cuff = lambda P: smax(cyl(P, el * .62 + HR * .38, HR + v(0, 0, -.1), 1.02, .10, .74), -cyl(P, el * .8 + HR * .2, el * .52 + HR * .48, .80), .05); cr.add("RightLowerArm", cuff, leather, detail=.8)
    cr.add("RightLowerArm", mesh.lathe(el * .36 + HR * .64, el * .30 + HR * .70, [(0, .88), (.2, .98), (.8, .97), (1, .86)], 12), brass)
    hx = lambda P: shapes.hand(rig, "RightHand", "fist", 1.18)(P); cr.add("RightHand", hx, leather, detail=1.1)
    r_ = .54 * 1.15 * 1.18 * 1.0; g = HR + v(-.02, .18 * r_, -1.72 * r_)                                                        # where the ladle runs through the fist
    a, b = g + v(0, -2.0, .05), g + v(0, 3.9, 0); bowl = g + v(0, 4.75, -.12); op = unit(v(0, .62, .78)); BM = frame(op); R = 1.18
    cr.add("Weapon_Ladle", mesh.rod(a, b + v(0, .15, 0), .19, .15, 7), iron, on="RightHand"); cr.add("Weapon_Ladle", mesh.ring(a + v(0, -.28, 0), .30, .10, axis=(1, 0, 0), n=9, m=4), iron)
    for y in (-.9, 2.6): cr.add("Weapon_Ladle", mesh.rod(g + v(0, y, 0), g + v(0, y + .35, 0), .25, n=7), brass)
    cr.add("Weapon_Ladle", mesh.lathe(bowl - op * R * .92, bowl + op * .42, [(0, .30), (.12, .70), (.38, 1.02), (.75, R), (1, R * 1.08), (.985, R * .90), (.80, R * .80), (.79, 0)], 13), iron, crease=34)
    gd = unit(v(0, -.66, -.75)); lip = lambda P: torus(P, bowl + op * .34, R * 1.0, .20, BM)                                      # gd: straight down while he carries the ladle
    def ldrip(P):
        d = np.full(len(P), 9e9, F)
        for q, l_, r in ((.35, .8, .20), (1.45, 1.25, .24), (2.5, .6, .19), (3.7, 1.0, .22), (5.1, .75, .21)): a0 = bowl + op * .30 + BM @ v(R * 1.04 * np.cos(q), R * 1.04 * np.sin(q), 0); a1 = a0 + gd * l_ * .75; d = np.minimum(d, smin(capsule(P, a0, a1, r, r * .62), sphere(P, a0 + gd * l_, r * .82), .12))
        return d
    cr.add("Weapon_Ladle", lambda P: smin(lip(P) + lumps(P, 2, .05, 1.0), ldrip(P), .16), wx(warm=[(bowl + op * .4, 1.2, .45)], seed=14), tris=420)
    cr.add("Glow_LadleWax", lambda P: smin(ellipsoid(P, bowl + op * .22, (R * .92, R * .92, .30), BM), sphere(P, bowl + op * .38 + v(.3, .1, 0), .34), .1), "glow", on="RightHand", tris=140)
    sl, ll = rig.at("LeftUpperArm"), rig.at("LeftLowerArm")
    la = lambda P: smin(capsule(P, sl, ll, .95, .72), ellipsoid(P, sl * .5 + ll * .5 + v(-.1, .1, 0), (.98, .95, 1.1)), .3) + lumps(P, 5, .07, 1.0)
    lu, fr = poured(la, lambda P: 7.25 + .18 * np.sin(4 * np.arctan2(P[:, 1] - sl[1], P[:, 0] - sl[0])), [(sl + v(2 * np.cos(q), 2 * np.sin(q), -1.7), l_, .26) for q, l_ in ((-.4, 1.0), (.9, 1.4), (2.2, 1.8), (3.4, 1.2), (4.6, 1.6))], .12, .08); cr.add("LeftUpperArm", lu, blend(wx(TALLOW, seed=15), wx(seed=16), fr), detail=1.1)
    ring = lambda P: smin(ellipsoid(P, ll * .55 + HL * .45, (.88, .88, .42)), ellipsoid(P, ll * .25 + HL * .75, (.80, .80, .34)), .2)
    cr.add("LeftLowerArm", lambda P: smin(capsule(P, ll, HL, .74, .60), ring(P), .2) + lumps(P, 6, .05, 1.2), wx(seed=16, warm=[(HL, 1.2, .25)]))
    palm = HL + v(0, .05, -.45); tips = [((-.62, .02), -26, 1.35, .25), ((-.22, .22), -9, 1.75, .27), ((.22, .25), 8, 1.65, .26), ((.60, .05), 24, 1.25, .24), ((.05, -.62), 0, 1.0, .25)]; F_ = []; fl = []
    for i, ((x, y), sp, Ln, r) in enumerate(tips):
        d = unit(v(np.sin(np.radians(sp)), -.45 if i == 4 else .10 + .1 * (i % 2), -1)); b0 = palm + v(x, y, -.28); e = b0 + d * Ln; F_.append((b0, e, r)); fl.append((e + d * .16, d, .62, .19))
    cr.add("LeftHand", lambda P: smin(smin(ellipsoid(P, palm, (.86, .62, .62)), capsule(P, HL, palm, .60, .60), .2), seg_sdf([(b0, e, r * 1.12, r * .92) for b0, e, r in F_] + [(b0 + (e - b0) * .28, b0 + (e - b0) * .36, r * 1.42, r * 1.35) for b0, e, r in F_], far=1.0, k=.05)(P), .16), wx(dict(IVORY, base="#e6d5a4"), seed=17, soot=0, under=.25, warm=[(e, .75, .75) for _, e, _ in F_]), detail=1.6)
    for (b0, e, r), (p, d, _, _) in zip(F_, fl): cr.add("LeftHand", mesh.rod(e - d * .1, e + d * .3, .045, n=4), "dark")
    m, p = flames(fl); cr.add("Glow_Fingers", m, p, on="LeftHand")

    # ---- head: melted, long nose, one eye slid down, beard of drips
    u = 1.24; o = N + v(0, .02, -.05); U = lambda x, y, z: o + v(x, y, z) * u

    def skull(P):
        p = (P - o) / F(u); d = ellipsoid(p, (0, .16, .92), (.76, .80, .80)); d = smin(d, ellipsoid(p, (.02, .40, .30), (.62, .58, .52)), .2); d = smin(d, capsule(p, (0, -.1, -.1), (0, .1, .5), .58, .55), .15)
        d = smin(d, capsule(p, (-.05, -.08, 1.55), (-.11, -.24, 1.90), .34, .20), .22)                                         # candle stump under the snuffer
        d = smin(d, ellipsoid(p, (.50, .58, .46), (.20, .28, .24)), .12); d = smin(d, ellipsoid(p, (-.54, .60, .22), (.23, .30, .36)), .12)                            # jowls, the left one hangs lower
        d = sub(d, ellipsoid(p, (.33, 1.0, .80), (.25, .34, .23)), .05); d = sub(d, ellipsoid(p, (-.35, 1.0, .58), (.27, .36, .26)), .05)
        d = smin(d, ellipsoid(p, (.33, .90, 1.03), (.36, .24, .13), rot(-8, -20, 0)), .07); d = smin(d, ellipsoid(p, (-.36, .90, .84), (.39, .26, .16), rot(-8, 12, 0)), .08)      # heavy brows drawn down over the eyes
        d = sub(d, ellipsoid(p, (.0, 1.0, -.06), (.44, .50, .26)), .06); return d * F(u)
    nose = lambda P: chain(P, [U(0, .82, .92), U(.03, 1.10, .66), U(.05, 1.20, .36), U(.05, 1.19, .24)], [.17, .22, .26, .20], .1)
    strands = lambda P: np.minimum(capsule(P, U(-.24, .90, .16), U(-.27, .84, -.36), .10, .07), capsule(P, U(.23, .90, .16), U(.25, .84, -.36), .085, .075))
    bd = [(-.60, .48, -.02, 1.3, .23), (-.40, .72, -.26, 2.2, .29), (-.10, .84, -.36, 3.1, .33), (.20, .82, -.36, 2.3, .29), (.45, .66, -.24, 2.7, .28), (.62, .42, -.02, 1.4, .23), (.0, .50, -.36, 1.7, .36)]
    sway = lambda p, t: (.10 * np.sin(p[0] * 9 + 2.1 * t), .05 * np.sin(p[0] * 5 + 1.7 * t), 0); beard = drops([(U(x, y, z), l_, r) for x, y, z, l_, r in bd], sway)
    hole = lambda P: np.minimum(ellipsoid(P, U(0, .86, -.05), (.44 * u, .30 * u, .25 * u)), np.minimum(ellipsoid(P, U(.33, .84, .80), (.24 * u, .16 * u, .21 * u)), ellipsoid(P, U(-.35, .84, .58), (.26 * u, .17 * u, .24 * u))))
    face = lambda P: smin(smin(smin(skull(P), nose(P), .10), strands(P), .05), beard(P), .14)
    cr.add("Head", face, over(wx(dict(IVORY, base="#e2cf9a"), warm=[(U(-.1, -.1, 1.9), .8, .6)], seed=20, soot=.10), lambda P, N_, c, col: mix(col, H_("#1c0d05"), step(.10, -.06, hole(P)) * .95)), detail=2.7, uv=1.5)
    m, p = irises([(U(.33, .70, .79), .20 * u, (.10, 1, .0)), (U(-.35, .70, .57), .225 * u, (-.12, 1, .03))]); cr.add("Glow_Eyes", m, p, on="Head")
    m, p = flames([(U(-.11, -.24, 1.92), (-.14, -.36, 1), .74, .27)]); cr.add("Weak_Wick", m, p, on="Head", note="the flame on his head: shoot the snuffer off first")
    ha, hb = U(.0, .02, 1.22), U(-.24, -.62, 2.86); hd = unit(hb - ha); HM = frame(hd)
    cr.add("Armor_Snuffer", mesh.lathe(ha, hb, [(0, 1.20), (.035, 1.29), (.10, 1.10), (.16, .98), (.40, .90), (.64, .76), (.82, .50), (.90, .20), (.94, .22), (1.0, .0)], 14), brass, on="Head", crease=36)
    for t, r in ((.17, 1.0), (.62, .80)): cr.add("Armor_Snuffer", mesh.lathe(ha + (hb - ha) * (t - .03), ha + (hb - ha) * (t + .03), [(0, r - .08), (.15, r + .05), (.85, r + .03), (1, r - .10)], 14), iron)
    hc = ha + (hb - ha) * .40 + HM @ v(.80, -.35, 0); cr.add("Armor_Snuffer", mesh.sweep([hc, hc + v(.45, -.25, .02), hc + v(.95, -.55, .25), hc + v(1.30, -.85, .85), hc + v(1.45, -1.0, 1.55), hc + v(1.25, -1.0, 2.0), hc + v(.92, -.9, 1.95), hc + v(.95, -.9, 1.66)], [.17, .14, .13, .12, .11, .10, .09, .06], 6), brass)
    make_clips = cr.clips; cr.clips = lambda: steady(rig, make_clips())
    return cr
