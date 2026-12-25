"""Tallowmaw: a waxworks mastiff left too long beside its own candles.

Heavy, sway-backed, melting.  The LEFT side of its face has slid down off the skull and the jowl hangs almost to the floor.
Lit candle stubs run along the spine and two more grow from the underbite as tusks.  On the RIGHT the wax has gone from the ribs and the hind shin,
so the wire armature shows.  The painted mastiff markings have run with the wax.
"""
from kit import *

SLIDE = .40                                     # how far the left half of the face has slipped, in head units
H = lambda h: hexrgb(h)[None]


# ================================================================ paints
def soft_wax(base, deep, light, runs=.5, streak=3.0, seed=0, soot=0.0):
    """Wax with depth: saturated amber where it is buried, pale where it is thin, long soft runs."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.90 + .20 * fbm(P, .8, seed, 3))[:, None]; r = stretched(P, (0, 0, 1), streak, .40, seed + 3)
        col = mix(col, H(light), step(.52, .68, r) * runs); col = mix(col, H(deep), step(.46, .28, r) * runs * .5)
        col = mix(col, H(deep), np.clip(.70 * c["cav"] + .60 * (1 - c["ao"]) + .16 * np.clip(-N[:, 2], 0, 1), 0, .85)); col = mix(col, H(light), np.clip(.75 * c["edge"] + .22 * step(.3, .95, N[:, 2]), 0, 1))
        return mix(col, H("#33261c"), step(.60, .76, fbm(P, (1.7, 1.7, .8), seed + 9, 3)) * soot) if soot else col
    return paint


def poured(under, over_, f, pour):
    """Paint for np.minimum(f, pour): a clean border between the two waxes, with a soft shadow under the lip of the fresh one."""
    def paint(P, N, c):
        d = pour(P) - f(P); k = {**c, "cav": c["cav"] * .5, "edge": c["edge"] * .35}; a = under(P, N, k); a = mix(a, a * np.array([.62, .50, .38], F), step(.20, .02, d) * .75); return mix(a, over_(P, N, k), step(.030, -.022, d))
    return paint


def stub_paint(z0, z1):
    """Candle: glowing translucent top, ivory body, darker foot."""
    def paint(P, N, c):
        t = np.clip((P[:, 2] - z0) / (z1 - z0), 0, 1); col = mix(fillcol(P, "#d8b06a"), H("#f3e7c4"), step(-.1, .40, t)); r = stretched(P, (0, 0, 1), 7, .6, 5); col = mix(col, H("#fff4d6"), step(.5, .66, r) * .6); col = mix(col, H("#d0a865"), step(.44, .32, r) * .35)
        col = mix(col, H("#ffcf78"), step(.62, 1.0, t) * .85); return mix(col, H("#2b1a10"), (t > .985) * (np.abs(N[:, 2]) < .75) * .0)
    return paint


def eye_paint(ctrs, dirs):
    """Glass eye: white-hot middle, amber iris, dark rim."""
    g = unit(np.array(dirs, F)); C = np.array(ctrs, F)

    def paint(P, N, c):
        i = np.linalg.norm(P[:, None] - C[None], axis=2).argmin(1); q = (unit(P - C[i]) * g[i]).sum(1); col = mix(fillcol(P, "#a83c08"), H("#ff9a20"), step(.45, .70, q)); return mix(col, H("#fff0b4"), step(.86, .94, q))
    paint.lit = 1.0; return paint


def lantern_paint(c, r):
    """Light inside a hollow: bright round the flame, dark amber at the edges."""
    c = np.asarray(c, F)

    def paint(P, N, k):
        d = length((P - c) / np.asarray(r, F)) + .25 * (fbm(P, 2.4, 3, 2) - .5); return mix(mix(fillcol(P, "#ffd873"), H("#f0741a"), step(.30, .62, d)), H("#4a1605"), step(.62, 1.02, d))
    paint.lit = 1.0; return paint


# ================================================================ small meshes
def folds(P, amp=.06, high=.55, seed=0, wob=1.0):
    """Slumped layers: each one thickens downhill and ends in a soft lip.  Subtract from a distance."""
    s = P[:, 2] / high + wob * (fbm(P, (.9, .9, .35), seed, 2) - .5) * 3.2; s = s - np.floor(s); return amp * (1 - s) * step(.0, .58, s) * 1.25 * (.35 + .9 * step(.35, .62, noise(P, .8, seed + 5)))


def stub(c, h, r, lean=(0, 0), n=7, seed=0):
    """Half-burnt candle: overflowing lip and one run down the side (about 70 triangles).  -> mesh, tip of the wick"""
    q = np.random.default_rng(seed); c = np.asarray(c, float); t = c + (lean[0], lean[1], h); ax = t - c; a = q.uniform(2.2, 4.0); d = v(np.cos(a), np.sin(a), 0) * r * 1.0
    m = mesh.lathe(c, t, [(0, r * 1.10), (.91, r * .95), (1, r * 1.14), (.965, r * .50)], n, phase=q.random()); m = m + mesh.lathe(t + d * 1.02, c + ax * q.uniform(.25, .5) + d * 1.02, [(0, r * .17), (.84, r * .27), (1, 0)], 3)
    w = t + (0, 0, r * .55); return m + mesh.rod(t - (0, 0, h * .08), w, r * .13, r * .11, 3), w


def flame(w, r, k=1.0, lean=(0, 0)):
    """Flame standing on a wick tip (30 triangles)."""
    c = np.asarray(w, float) - (0, 0, .10 * k + .02); h, q = (.26 + r * 1.15) * k, r * .58 * k; return mesh.lathe(c, c + (lean[0], lean[1], h), [(0, 0), (.24, q), (.58, q * .66), (1, 0)], 5)


def drop(p, L, r, n=5, lean=(0, 0)):
    """Hanging drip with a bead at the end."""
    p = np.asarray(p, float); return mesh.lathe(p, p + (lean[0], lean[1], -L), [(0, r * 1.5), (.42, r * .62), (.84, r * .70), (1, 0)], n)


def runs(f, starts, drop=1.0, r=.11, seed=0, sink=.06, step=.13):
    """Runs of wax that follow the surface of f downhill, half sunk into it, each ending in a bead.  -> sdf"""
    q = np.random.default_rng(seed); g = lambda P: f(P) + sink; segs = []
    for s in np.asarray(starts, F).reshape(-1, 3):
        p = snap(g, s, r * .3); L = drop * q.uniform(.55, 1.3); gone = 0; r0 = r * q.uniform(.8, 1.25)
        while gone < L:
            n = normal(g, p); d = v(0, 0, -1) + n * n[2]; m = float(np.linalg.norm(d))
            if m < .35 or n[2] < -.45: break
            e = snap(g, p + d / m * step, r * .3); segs.append((p, e, r0, r0 * .985)); p = e; r0 *= .985; gone += step
        segs.append((p, p + v(0, 0, -.04), r0 * 1.3, r0 * 1.25))
    return seg_sdf(segs, far=.8, k=0)


# ================================================================ clips
def bite(rig):
    """The kit's lunge, kept: only longer in the wind-up."""
    return motion.bite(rig, pace=1.35, rear=12, gape=52, shake=5, reach=.9)


def death(rig):
    """The front legs soften and the chest thumps down.  It holds there for a moment, then the right paws slip out from under it and the whole weight rolls over on to
    its RIGHT side.  The huge head flops down last, slid cheek up, and the jaw falls shut."""
    T = 4.3; L = motion.scale(rig); k = motion.curve; t0, t1 = 1.90, 2.78; roll, last = 50, (1.1, -1.22, -.10)                      # last: where the body lies, its chest just on the floor
    spine = (3, 5, -6); rest = dict(FrontUpper=((48, 0, -28), (14, 0, 5)), FrontLower=((-20, 0, 0), (-34, 0, 0)), HindUpper=((-40, 0, -26), (6, 0, 0)), HindLower=((2, 0, 0), (0, 0, 0)))
    turn = dict(RightFrontPaw=(10, 18, -20), LeftFrontPaw=(0, 5, -3), RightHindPaw=(10, -15, -20), LeftHindPaw=(0, 15, -4))                # how the paws lie at the end, in the world
    end = rig.solve({"Spine": spine, **{s + n: a[i] for n, a in rest.items() for i, s in enumerate(("Right", "Left"))}}, (last, (0, 0, -roll)))      # limp legs, all lying on the floor

    def body(t):
        q = tracks(t, pos=[(0, (0, -.10 * L, 0)), (.55, (0, .02, .12)), (1.40, (0, -.72, -.10), "in"), (1.60, (0, -.64, -.10)), (t0, (0, -.70, -.10)), (t1, last, "in"), (2.95, (last[0], last[1] + .05, last[2])), (3.15, last), (T, last)],
                      rot=[(0, 0), (.55, (6, 0, 0)), (1.40, (-9, 0, 3), "in"), (1.60, (-7, 0, 4)), (t0, (-6, 0, 2)), (t1, (0, 0, -roll), "in"), (2.95, (0, 0, 4 - roll)), (3.15, (0, 0, -roll)), (T, (0, 0, -roll))],
                      Spine=[(0, 0), (1.40, 9), (t0, (6, 0, 3)), (t1, spine, "in"), (T, spine)], Neck=[(0, -4), (.55, 18), (1.40, -8, "in"), (t0, (6, 0, 6)), (2.45, (4, 2, 6)), (3.05, (-16, -10, -16), "in"), (3.22, (-11, -9, -14)), (3.45, (-16, -10, -16)), (T, (-16, -10, -16))],
                      Head=[(0, 1), (.55, 20), (1.40, 0), (t0, (12, 0, 6)), (2.45, (6, 0, 6)), (3.10, (-10, 4, -13)), (T, (-10, 4, -13))], Jaw=[(0, -15), (.55, -46), (1.40, -18), (t0, -32), (3.05, -12), (3.22, -16), (3.60, -4), (T, -4)], Tail=[(0, 0), (.6, 24), (2.4, -20), (T, -28)])
        W = rig.solve({"Spine": q["Spine"]}, (q["pos"], q["rot"])); q["pos"][1] += max(0, -.03 - min((rig.hull[p] @ W[p][1, :3]).min() + W[p][1, 3] for p in ("Chest", "Hips"))); return q      # it rolls on the floor, not through it

    def paw(l, t):
        """Ankle and turn of a paw in the world.  The front ones skip forward as the legs give out; in the fall all four are carried along with the body and go limp."""
        p = l["foot"]; f = "Front" in p; A = np.array(rig.j[p]["pos"], float); g = float(k(t, [(.95, 0), (1.40, 1), (T, 1)])[0]) if f else 0; a, b = (t0, t1) if "Right" in p else (t0 + .25, t1 + .05); u = float(k(t, [(a, 0), (b, 1, "in" if "Left" in p else ""), (T, 1)])[0])
        E = end[p]; R = euler(np.array(turn[p]) * u); w = A * (1 - u) + (E @ np.append(A, 1))[:3] * u + [l["side"] * .06 * g * (1 - u), 0, -.25 * g * (1 - u)]
        w[1] = .12 * np.sin(np.pi * g) + .17 * np.sin(np.pi * u) ** .7 - ((rig.hull[p] - A) @ R.T)[:, 1].min(); return w - A, R
    A, _ = bake(rig, "death", T, motion.grid(T, (.95, 1.60), (t0, t1), (t1, 3.45), n=28), body, lambda l, t: (paw(l, t)[0], 0), holds=True, events=[dict(t=1.40, name="ChestHitsGround"), dict(t=t1, name="BodyDown"), dict(t=3.0, name="FadeGlow")])
    for i, t in enumerate(A["times"]):                                          # the kit keeps paws flat; here they turn with the fall
        W = rig.solve({j: a[i] for j, a in A["joints"].items()}, (A["root"]["position"][i], A["root"]["rotation"][i]))
        for l in rig.legs: lim = np.array([rig.j[l["foot"]]["limits"][x] for x in "xyz"]); A["joints"][l["foot"]][i] = [round(float(x), 2) for x in np.clip(to_euler(W[rig.j[l["low"]]["part"]][:3, :3].T @ paw(l, t)[1]), lim[:, 0], lim[:, 1])]
    return A


def make():
    rig = quadruped(shoulder=4.95, length=.98, width=.70, leg=.58, hip=.96, neck=.80, neck_up=-6, head=1.12, stance="bear", bulk=1.12, paw=1.0)
    rig.add("Tail", "Spine", (0, -2.60, 3.06), limits=dict(x=(-60, 70), y=(-60, 60), z=(-30, 30)), r=.24, dangle=dict(stiff=1.4, damp=.18, hang=0, max=30))
    rig.limit("Jaw", x=(-62, 14)); rig.j["Spine"]["r"] = .66
    for n in ("Left", "Right"): rig.move(n + "HindUpper", by=(0, -.12, 0)).move(n + "HindLower", by=(0, -.40, .26)).move(n + "HindPaw", by=(0, -.22, 0))

    def swing_head(name, t, T, pose):                                                # the huge head swings from side to side with every stride
        if name == "walk": a = 2 * np.pi * t / T; pose["Neck"] = pose["Neck"] + [0, 13 * np.sin(a - .3), 0]; pose["Head"] = pose["Head"] + [0, 10 * np.sin(a - .9), 5 * np.sin(a - .9)]
    rig.layers = [swing_head]
    S, u, o = rig.size["shoulder"], rig.size["head"], rig.at("Head")
    st = style("waxworks", wire=("metal", dict(base="#77675a", shine="#d8c6a8", dark="#2a211c", rusty=.5)), claw=("wax", dict(base="#6d4524", deep="#2a160b", light="#b98a4e")))

    flames = []                                 # (tip of the wick, size) gathered while sculpting, so that the wax round them can be painted warm

    def lit(paint, reach=.45, amt=.55):
        def f(P, N, c, col):
            if not flames: return col
            C = np.array([q[0] for q in flames], F); s = np.array([q[1] for q in flames], F); d = np.min(np.linalg.norm(P[:, None] - C[None], axis=2) / s[None], 1); return mix(col, H("#ffca72"), np.exp(-(d / reach) ** 2) * amt)
        return over(paint, f)
    tallow = lit(soft_wax("#dcb062", "#96571a", "#f8dfa2", .5, 2.6, 1, .12)); pourp = lit(soft_wax("#f3e6c0", "#cf9c55", "#fff9e6", .55, 3.4, 2)); coat = soft_wax("#7a4522", "#33170a", "#ad7040", .8, 3.4, 3)

    cr = Creature("Tallowmaw", rig, st, asym="the LEFT side of its face has slid down (low eye, long jowl); bare wire ribs and a bare wire hind shin are on its RIGHT",
                  clips=dict(walk=dict(pace=1.6, stride=.9, head=1, neck=-3, jaw=-19), bite=bite, howl=dict(up=24, up_head=24, gape=46), death=death), hero=dict(clip="walk", t=.78, yaw=30, pitch=4, glow=1.15, light=1.15, attack="bite"))

    # ------------------------------------------------------------ body: sway-backed, everything sagging towards the middle
    sag = lambda P: P + np.stack([P[:, 0] * 0, P[:, 0] * 0, .62 * np.exp(-((P[:, 1] + .45) / 1.05) ** 2)], 1).astype(F)
    base = shapes.dog_chest(rig, deep=1.10, wide=1.08, muscle=1.18, withers=1.12)
    body = lambda P: (lambda q: smin(smin(base(q), ellipsoid(q, (0, .55, 2.25), (.98, 1.10, .85)), .5), ellipsoid(q, (0, 1.95, 2.55), (.72, .62, .75)), .3))(sag(P)) + lumps(P, 7, .05, .9) - folds(P, .075, .62, 21)
    hole_c = v(1.20, .10, 2.80)
    hole = lambda P: ellipsoid(P, hole_c, (.62, .50, .66)) + lumps(P, 5, .07, 1.7)
    chest = lambda P: smax(sub(body(P), hole(P), .10), -P[:, 1] - .72, .5)
    hips0 = shapes.dog_hips(rig, wide=1.12, muscle=1.02, tuck=1.12)
    hips = lambda P: hips0(sag(P)) + lumps(P, 8, .05, .9) - folds(P, .035, .60, 22)

    # candles: x, y, height, radius, lean
    row = [(.12, 1.86, .34, .26, (.05, .08)), (-.20, 1.16, .50, .31, (-.06, .02)), (.22, .50, 1.08, .25, (.07, -.03)), (-.14, -.26, 1.50, .36, (-.05, -.05)),
           (.26, -.92, 1.05, .25, (.11, -.06)), (-.18, -1.55, .62, .31, (-.07, -.08)), (.10, -2.14, .30, .24, (.04, -.12))]
    mound = {"Chest": [], "Hips": []}
    for i, (x, y, h, r, ln) in enumerate(row):
        part = "Chest" if y > -.5 else "Hips"; f = body if part == "Chest" else hips
        z = np.arange(6, 2, -.02, dtype=F); z = float(z[np.nonzero(f(np.stack([z * 0 + F(x), z * 0 + F(y), z], 1)) < 0)[0][0]]); c = v(x, y, z - .06); mound[part].append((c, r))
        m, w = stub(c, h, r, ln, 7 if r > .29 else 6, i + 3); cr.add(part, m, lit(stub_paint(c[2], c[2] + h), .30, .5), crease=50); fl = flame(w, r, lean=(ln[0] * .4, -.05))
        cr.add("Glow_%sFlames" % part, fl, ("flamepaint", dict(z0=float(fl.V[:, 2].min()), z1=float(fl.V[:, 2].max()), hot="#ffd658", mid="#ffae20", cool="#f26a10")), on=part); flames.append((w + v(0, 0, .05), r / .28))

    def pour(f, ms, edge, starts, drop, seed, r=.12, t=.055):
        """Fresh wax poured over the top: a skin down to `edge`, with runs that follow the body.  Low relief: the crisp border is in the paint."""
        rn = runs(f, starts, drop, r, seed)

        def g(P):
            d = smax(f(P) - t, edge(P) - P[:, 2], .06)
            for c, r_ in ms: d = smin(d, ellipsoid(P, c, (r_ * 1.65, r_ * 1.65, r_ * .8)), .16)
            return smin(d, rn(P), .08)
        return g
    def icing(part, f, pr, under, detail): cr.add(part, lambda P: np.minimum(f(P), pr(P)), poured(under, pourp, f, pr), detail=detail, crease=80)
    ce = lambda P: 3.70 + .32 * np.sin(P[:, 1] * 2.3 + 1) + .15 * np.sin(P[:, 1] * 5.1) - .25 * step(.2, 1.6, P[:, 1])
    he = lambda P: 3.30 + .26 * np.sin(P[:, 1] * 2.6 + 2) + .14 * np.sin(P[:, 1] * 6.0 + P[:, 0] * 3)
    cs = [(s * 1.2, y, 3.5) for s, y in ((-1, 1.75), (-1, 1.15), (-1, .55), (-1, -.05), (1, 1.6), (1, 1.05), (1, .70), (1, -.42), (-1, -.45))]
    hs = [(s * 1.2, y, 3.2) for s, y in ((-1, -1.30), (-1, -2.0), (1, -.9), (1, -1.55), (1, -2.15))] + [(.38, -2.7, 3.3), (-.42, -2.7, 3.3)]
    icing("Chest", chest, pour(chest, mound["Chest"], ce, cs, 1.15, 3), tallow, 1.35)
    icing("Hips", hips, pour(hips, mound["Hips"], he, hs, 1.0, 4), tallow, 1.5)
    under = lambda f, x, y: (lambda z: float(z[np.nonzero(f(np.stack([z * 0 + F(x), z * 0 + F(y), z], 1)) < 0)[0][0]]))(np.arange(.4, 5, .02, dtype=F))
    cr.add("Chest", sum((drop((x, y, under(chest, x, y) + .12), L, r) for x, y, L, r in ((-.50, .75, .40, .19), (.36, .30, .36, .20), (-.18, -.10, .30, .16))), None), tallow, crease=80)

    # the melted-out ribs, on its right
    cr.add("Glow_Hollow", lambda P: smax(ellipsoid(P, hole_c - v(.40, 0, 0), (.42, .50, .62)), P[:, 0] - (hole_c[0] - .20), .05), lantern_paint(hole_c + v(-.1, 0, -.10), (.9, .56, .72)), on="Chest", tris=60)
    fl = mesh.lathe(hole_c + v(-.02, .02, -.42), hole_c + v(-.02, 0, .30), [(0, 0), (.26, .17), (.6, .11), (1, 0)], 5); cr.add("Glow_Hollow", fl, ("flamepaint", dict(z0=float(fl.V[:, 2].min()), z1=float(fl.V[:, 2].max()), hot="#fff2c0", mid="#ffc850", cool="#ff8a20")))
    z = hole_c[2]
    for i, y in enumerate((-.26, .06, .38)): cr.add("Chest", mesh.sweep([(.80, y, z + .84), (1.26, y - .02, z + .58), (1.42, y - .04, z), (1.30, y - .02, z - .56), (.84, y, z - .82)], .062, n=3), "wire", crease=60)
    cr.add("Chest", mesh.sweep([(1.33, -.46, z - .02), (1.46, .10, z + .05), (1.36, .66, z - .02)], .058, n=3), "wire", crease=60)

    # ------------------------------------------------------------ neck: folds, a dewlap and more poured wax
    n0 = rig.at("Neck"); nk = shapes.dog_neck(rig, thick=1.12)
    neck = lambda P: smin(nk(P), ellipsoid(P, n0 + v(0, .42, -.72), (.42, .60, .62)), .3) + .035 * np.sin((P[:, 1] * .9 - P[:, 2] * .35) * 9) * step(.0, .4, P[:, 1] - n0[1])
    ne = lambda P: 3.55 + .18 * np.sin(P[:, 1] * 6 + 1) + .12 * np.sin(P[:, 0] * 5)
    icing("Neck", neck, pour(neck, [], ne, [(-.9, 2.15, 3.5), (.9, 2.1, 3.5), (-.9, 2.6, 3.4), (.9, 2.55, 3.4)], .7, 6, r=.10), tallow, 1.0)

    # ------------------------------------------------------------ head
    def slip(p):
        """Undo the slide: the left half (x < 0) is lower than it should be, and stretched below the mouth line."""
        w = step(.12, -.42, p[:, 0]); z = p[:, 2] + SLIDE * w; return np.stack([p[:, 0], p[:, 1], np.where(z < -.12, -.12 + (z + .12) / (1 + .75 * w), z)], 1).astype(F), w

    def unslip(x, y, z):
        """Where a point of the unmelted head ends up, in studs."""
        w = float(step(.12, -.42, np.array([x], F))[0]); z = z if z >= -.12 else -.12 + (z + .12) * (1 + .75 * w); return o + v(x, y, z - SLIDE * w) * u

    def head(P):
        p, w = slip((P - o) / F(u)); q = sym(p)
        d = ellipsoid(p, (0, .16, .20), (.60, .56, .42)); d = smin(d, ellipsoid(q, (.42, .30, .02), (.24, .36, .32)), .14)                      # skull, cheeks
        d = smin(d, box(p, (0, .84, .07), (.37, .42, .25), .19, rot(-4, 0, 0)), .16)                                                              # blunt muzzle
        d = smin(d, ellipsoid(q, (.35, .90, -.12), (.17, .34, .26)), .10); d = smin(d, capsule(q, (.42, .50, -.04), (.48, .36, -.30), .17, .12), .12)   # flews
        d = smin(d, ellipsoid(q, (.27, .62, .47), (.26, .20, .13), rot(-18, 18, 0)), .11)                                                         # brow
        d = d + .022 * np.sin(p[:, 2] * 30 + 5 * np.abs(p[:, 0])) * step(.45, .60, p[:, 1]) * step(1.12, .95, p[:, 1]) * step(.18, .32, p[:, 2])  # folds over the nose
        d = sub(d, capsule(p, (0, .42, .72), (0, .80, .42), .05, .03), .06); d = sub(d, sphere(q, (.30, .80, .25), .155), .05)                    # furrow, sockets
        d = smin(d, ellipsoid(p, (0, 1.27, .22), (.19, .12, .12)), .03); d = sub(d, ellipsoid(q, (.075, 1.38, .21), (.035, .05, .045)), .02)      # nose
        d = sub(d, ellipsoid(p, (.44, .96, -.42), (.22, .30, .24)), .06)                                                                          # lip drawn up off the teeth
        d = sub(d, box(p, (0, .92, -.34), (.27, .62, .22), .08), .05); return d * F(u) * .78                                                       # roof of the mouth
    ear_r = lambda P: ellipsoid((P - o) / F(u), (.52, .00, .60), (.09, .18, .40), rot(14, 26, 0)) * F(u)
    ear_l = lambda P: (lambda p: smin(smin(ellipsoid(p, (-.64, .06, .02), (.11, .23, .40), rot(8, 12, 0)), curve(p, [(-.68, .12, -.25), (-.69, .13, -.55), (-.68, .13, -.80)], [.10, .065, .045], 3, .03), .12), sphere(p, v(-.68, .13, -.86), .075), .06) * F(u))((P - o) / F(u))      # slid off the skull
    jowl = lambda P: (lambda p: smin(smin(curve(p, [(-.52, .52, -.45), (-.58, .55, -.80), (-.56, .56, -1.04)], [.17, .13, .06], 3, .03), sphere(p, v(-.56, .56, -1.13), .085), .07), curve(p, [(-.46, .92, -.55), (-.49, .94, -.84), (-.48, .94, -1.0)], [.13, .08, .06], 3, .03), .12) * F(u))((P - o) / F(u))
    full = shapes.add(head, ear_r, ear_l, jowl, k=.16)

    def face(P, N, c):
        """Dark mastiff mask and ears that have run downhill, over the tallow."""
        a, b = tallow(P, N, c), coat(P, N, c); p, w = slip((P - o) / F(u)); run = stretched(P, (0, 0, 1), 3.4, .35, 11); s = sym(p)
        d = np.minimum(length((p - v(0, 1.02, -.05)) / v(.60, .56, .40)), length((s - v(.31, .76, .22)) / v(.22, .3, .27))) - 1; e = np.minimum(ear_r(P), ear_l(P)) / F(u) * 3
        m = np.maximum(step(.10, -.08, d - .55 * (run - .5) - .25 * step(.0, -1.0, p[:, 2]) * w), step(.22, .0, e) * step(-.75, -.45, (P[:, 2] - o[2]) / u)); return mix(a, b, m)
    def cap(P):                                                        # poured over the crown only: the brow, the eyes and the mask stay bare
        p = slip((P - o) / F(u))[0]; e = .22 + .10 * np.sin(p[:, 0] * 9 + 1) + .07 * np.sin(p[:, 1] * 8) + .62 * step(.18, .52, p[:, 1]); return smax(head(P) - .06, (e - p[:, 2]) * F(u) * .7, .07)
    hd = runs(full, [unslip(*q) for q in ((.52, .26, .40), (.58, .0, .30), (-.52, .24, .40), (-.58, -.08, .35))], 1.0, .10, 12)
    icing("Head", full, lambda P: smin(cap(P), hd(P), .10), face, 3.0)
    ec = [unslip(.31, .785, .25), unslip(-.31, .80, .25)]
    cr.add("Glow_Eyes", mesh.ball(ec[0], .135 * u, 7, 5, R=frame((.35, 1, .1))) + mesh.ball(ec[1], .155 * u, 7, 5, R=frame((-.55, 1, .05))), eye_paint(ec, [(.35, 1, .1), (-.55, 1, .05)]), on="Head", crease=80)
    cr.add("Glow_Throat", lambda P: ellipsoid((P - o) / F(u), (-.04, .44, -.22), (.25, .18, .20)) * F(u), ("glow", dict(hot="#ffe2a0", mid="#ff9428", cool="#a83a0c", freq=1.8)), on="Head", tris=60)
    fang = lambda x, y, L, r: mesh.spike(unslip(x, y, -.16), unslip(x, y, -.16) - v(0, 0, L * u), r * u, 4)
    cr.add("Head", sum((fang(s * x, y, L, r) for s in (-1, 1) for x, y, L, r in ((.27, 1.16, .46, .072), (.33, .98, .32, .06), (.35, .82, .38, .065), (.35, .66, .28, .055))), None), "bone", crease=70)

    def jaw(P):
        p, w = slip((P - o) / F(u)); q = sym(p); d = capsule(q, (.33, .30, -.28), (.34, .75, -.40), .15, .15); d = smin(d, ellipsoid(p, (0, .84, -.44), (.42, .60, .17)), .10); d = smin(d, ellipsoid(p, (0, 1.28, -.38), (.46, .24, .22)), .10)
        d = sub(d, ellipsoid(p, (0, .86, -.25), (.24, .50, .13)), .05)
        return d * F(u) * .8
    cr.add("Jaw", jaw, face, detail=1.7, crease=80)
    cr.add("Jaw", sum((drop(unslip(x, y, z), L * u, r * u, lean=(.02, .03)) for x, y, z, L, r in ((-.30, 1.36, -.50, .46, .085), (-.06, 1.42, -.50, .30, .065), (.20, 1.40, -.50, .42, .075), (.36, 1.02, -.52, .30, .07), (-.36, .90, -.52, .32, .075))), None), tallow, crease=80)
    for s, h, r, ln in ((1, .46, .115, (.03, .05)), (-1, .36, .125, (-.10, .06))):                                                            # candle tusks
        c = unslip(s * .36, 1.36, -.30); m, w = stub(c, h * u, r * u, (ln[0] * u, ln[1] * u), 6, 21 + s); cr.add("Jaw", m, lit(stub_paint(c[2], c[2] + h * u), .26, .5), crease=50); fl = flame(w, r * u, .9)
        cr.add("Glow_Tusks", fl, ("flamepaint", dict(z0=float(fl.V[:, 2].min()), z1=float(fl.V[:, 2].max()), hot="#ffd658", mid="#ffae20", cool="#f26a10")), on="Jaw"); flames.append((w + v(0, 0, .05), .75))
    cr.add("Jaw", sum((mesh.spike(unslip(x, y, -.32), unslip(x, y, -.32) + v(0, 0, L * u), r * u, 4) for x, y, L, r in ((.13, 1.42, .20, .055), (-.12, 1.42, .20, .055), (.32, 1.10, .24, .055), (.31, .88, .20, .05), (-.32, 1.10, .24, .055), (-.31, .88, .2, .05))), None), "bone", crease=70)

    # ------------------------------------------------------------ legs: thick trunks that have slumped into their own puddles
    def slump(part, thick, cuffs):
        hu = "HindUpper" in part; g = shapes.dog_leg(rig, part, thick, .35 if hu else 1.1); a = rig.at(rig.by_part[part]); b = rig.at(rig.kids(part)[0]); L = float(np.linalg.norm(b - a)); ax = (b - a) / L

        def f(P):
            t = (P - a) @ ax / L; return g(P) - cuffs * (.5 + .5 * np.sin(t * 15 + P[:, 0] * 2)) * step(.25, .75, t) * step(1.25, .95, t) - folds(P, .02 if hu else .05, .50, 23) + lumps(P, 9, .03, 1.6)
        return f

    def foot(part, size=1.0, toes=3):
        g = shapes.paw(rig, part, size=size, toes=toes, knuckle=1.05); a = rig.at(rig.by_part[part]); t = next(l["toe"] for l in rig.legs if l["part"] == part); w = t * .62
        def f(P):
            q = P - v(a[0], a[1], 0); an = np.arctan2(q[:, 1] - .3, q[:, 0]); rr = 1 + .13 * np.sin(an * 3 + 1) + .09 * np.sin(an * 5 + a[1])
            pud = ellipsoid(np.stack([q[:, 0] / rr, (q[:, 1] - t * .22) / rr, q[:, 2]], 1).astype(F), (0, 0, 0), (w * 1.05, t * .82, .20)) * .8; return smin(g(P), pud, .16)
        return f
    cr.pair("*FrontUpper", slump("RightFrontUpper", 1.10, .0), tallow, crease=80); cr.pair("*FrontLower", slump("RightFrontLower", 1.18, .07), tallow, detail=1.1, crease=80); cr.pair("*FrontPaw", foot("RightFrontPaw", 1.04), tallow, detail=1.5, crease=70)
    cr.pair("*HindUpper", slump("RightHindUpper", 1.10, .0), tallow, detail=1.3, crease=80); cr.add("LeftHindLower", lambda P: slump("RightHindLower", 1.18, .07)(P * v(-1, 1, 1)), tallow, crease=80); cr.pair("*HindPaw", foot("RightHindPaw", 1.0), tallow, detail=1.3, crease=70)
    cr.pair("*FrontPaw", shapes.claws(rig, "RightFrontPaw", 1.04, 3, 1.1), "claw"); cr.pair("*HindPaw", shapes.claws(rig, "RightHindPaw", 1.0, 3, 1.0), "claw")

    # the bare shin: twisted wire between two lumps of leftover wax
    k, a = rig.at("RightHindLower"), rig.at("RightHindPaw"); rk, ra = rig.j["RightHindLower"]["r"], rig.j["RightHindPaw"]["r"]; M = frame(a - k); L = float(np.linalg.norm(a - k))
    cr.add("RightHindLower", lambda P: np.minimum(smin(sphere(P, k, rk * 1.08), capsule(P, k, k + (a - k) * .26, rk * .6, .08), .10), smin(sphere(P, a, ra * 1.12), capsule(P, a, a - (a - k) * .10, ra * .6, .10), .1)) + lumps(P, 3, .03, 2.0), tallow, ball=False, detail=.6)
    for j in range(3): cr.add("RightHindLower", mesh.sweep([k + (a - k) * F(t) + M @ v(np.cos(j * 2.09 + t * 5), np.sin(j * 2.09 + t * 5), 0) * F(.12 + .03 * np.sin(t * np.pi)) for t in np.linspace(.05, .95, 5)], .068, n=3), "wire", crease=60)

    # ------------------------------------------------------------ tail: the wax has dripped off, the wire has not
    t0 = rig.at("Tail"); path = [t0 + v(*q) for q in ((0, .15, -.02), (0, -.35, .02), (.02, -.80, .22), (.03, -1.12, .62), (.02, -1.15, 1.08), (0, -.86, 1.34), (0, -.55, 1.22))]
    cr.add("Tail", lambda P: smin(sphere(P, t0, .29), capsule(P, t0, path[2], .20, .07), .1), tallow, tris=110)
    cr.add("Tail", mesh.sweep(path, .066, n=4), "wire", crease=60)
    cr.add("Tail", mesh.lathe(path[4] + (0, .02, .24), path[4] + (0, -.02, -.62), [(0, .05), (.25, .13), (.80, .18), (1, 0)], 5), pourp, crease=70)
    return cr.fill()
