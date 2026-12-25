"""Wickling: a squat wax pug, as wide as it is long, carrying one enormous candle on its head.

The candle is taller than the dog.  It has melted down over the skull like a wig and sealed the LEFT eye; the right ear is a bare wire loop.
The candle bends in two places, so it wobbles with every waddle and wilts when the creature dies.
"""
from kit import *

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
        d = pour(P) - f(P); w = step(.030, -.022, d)                                   # wax lets light through: keep crevices from baking black specks into the fresh pour
        c["ao"][:] = np.maximum(c["ao"], .52 * w); c["cav"][:] = np.minimum(c["cav"], 1 - .65 * w); k = {**c, "cav": c["cav"] * .5, "edge": c["edge"] * .35}; a = under(P, N, k); a = mix(a, a * np.array([.62, .50, .38], F), step(.20, .02, d) * .75); return mix(a, over_(P, N, k), step(.030, -.022, d))
    return paint


def eye_paint(ctrs, dirs):
    """Glass eye: white-hot middle, amber iris, dark rim."""
    g = unit(np.array(dirs, F)); C = np.array(ctrs, F)

    def paint(P, N, c):
        i = np.linalg.norm(P[:, None] - C[None], axis=2).argmin(1); q = (unit(P - C[i]) * g[i]).sum(1); col = mix(fillcol(P, "#a83c08"), H("#ff8c12"), step(.45, .70, q)); return mix(col, H("#ffdc7a"), step(.86, .94, q))
    paint.lit = 1.0; return paint


# ================================================================ small shapes
def folds(P, amp=.06, high=.55, seed=0, wob=1.0):
    """Slumped layers: each one thickens downhill and ends in a soft lip.  Subtract from a distance."""
    s = P[:, 2] / high + wob * (fbm(P, (.9, .9, .35), seed, 2) - .5) * 3.2; s = s - np.floor(s); return amp * (1 - s) * step(.0, .58, s) * 1.25 * (.35 + .9 * step(.35, .62, noise(P, .8, seed + 5)))


def drop(p, L, r, n=5, lean=(0, 0)):
    """Hanging drip with a bead at the end."""
    p = np.asarray(p, float); return mesh.lathe(p, p + (lean[0], lean[1], -L), [(0, r * 1.3), (.42, r * .66), (.84, r * .70), (1, 0)], n)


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
def waddle(name, t, T, pose):
    """The whole lump rolls from paw to paw, and the head lags behind it."""
    if name == "walk": a = 2 * np.pi * t / T; pose["Head"] = pose["Head"] + [0, 7 * np.sin(a - .8), 6 * np.sin(a + .4)]


def bite(rig):
    """Tips the candle right back, holds it, then throws its whole weight forward and snaps."""
    A = motion.bite(rig, pace=1.65, reach=1.3, rear=9, rear_head=-2, gape=50, shake=9); return A


def death(rig):
    """The body spreads, the chin sinks to the floor, and last of all the candle wilts over to the RIGHT."""
    T = 4.4

    def body(t):
        return tracks(t, pos=[(0, (0, -.03, 0)), (.5, (0, .05, .06)), (1.3, (0, -.34, 0), "in"), (1.6, (0, -.29, 0)), (2.3, (0, -.38, 0)), (T, (0, -.40, 0))], rot=[(0, 0), (.5, 7), (1.3, (-5, 0, 0), "in"), (2.3, (0, 0, -4)), (T, (0, 0, -6))], Spine=[(0, 0), (1.3, 6), (T, (2, 0, -5))],
                      Neck=[(0, -4), (.5, 12), (1.3, -12, "in"), (1.6, -6), (2.4, (-14, 0, -4)), (T, (-16, 0, -8))], Head=[(0, 2), (.5, 14), (1.3, -2), (2.4, (-4, 0, -8)), (T, (-6, 0, -14))], Jaw=[(0, -8), (.5, -44), (1.3, -14), (2.4, -20), (T, -26)], Tail=[(0, 0), (.5, 24), (1.4, -22), (T, -34)],
                      Candle=[(0, 0), (.5, 8), (1.35, (-8, 0, 4)), (2.0, (2, 0, -10)), (3.3, (-6, 0, -40), "in"), (3.6, (-6, 0, -36)), (T, (-8, 0, -42))], CandleTop=[(0, 0), (.6, 10), (1.4, (-12, 0, 6)), (2.1, (0, 0, -14)), (3.3, (-8, 0, -58), "in"), (3.6, (-8, 0, -50)), (T, (-10, 0, -62))])

    def feet(l, t):
        k = float(motion.curve(t, [(.5, 0), (1.35, .85, "in"), (T, 1)])[0]); return np.array([l["side"] * .14, 0, -.16 if "Front" in l["name"] else .12]) * k, 0
    return bake(rig, "death", T, motion.grid(T, (.5, 1.4), (2.4, 3.6), n=26), body, feet, holds=True, events=[dict(t=1.3, name="ChestHitsGround"), dict(t=2.3, name="BodyDown"), dict(t=3.3, name="FadeGlow")])


def make():
    rig = quadruped(shoulder=2.5, length=1.02, width=1.30, leg=.52, hip=.92, neck=.60, neck_up=20, head=1.62, stance="sprawl", bulk=1.12, paw=1.02)
    u, o = rig.size["head"], rig.at("Head"); rig.limit("Jaw", x=(-60, 14)); rig.layers = [waddle]; rig.j["Spine"]["r"] = .38
    for n in ("Left", "Right"): [rig.move(n + "Hind" + q, by=(0, d, 0)) for q, d in (("Upper", -.10), ("Lower", -.24), ("Paw", -.16))]
    rig.add("Tail", "Spine", (0, -1.52, 1.86), limits=dict(x=(-60, 60), y=(-40, 40), z=(-30, 30)), r=.17, dangle=dict(stiff=2.0, damp=.2, hang=0, max=24))

    # ------------------------------------------------------------ the candle's skeleton
    base = o + v(0, .02, .50) * u; z0, z1 = float(base[2]), 5.36; zm = z0 + (z1 - z0) * .52
    lean = lambda z: (lambda t: np.stack([.10 * np.sin(t * 2.6) - .16 * t * t, base[1] - .10 * t, z * 0], -1))((z - z0) / (z1 - z0)); mid = lean(np.array([zm]))[0] + [0, 0, zm]; top = lean(np.array([z1]))[0] + [0, 0, z1]
    rad = lambda z: .60 - .10 * np.clip((z - z0) / (z1 - z0), 0, 1)
    rig.add("Candle", "Head", base, limits=dict(x=(-50, 40), y=(-20, 20), z=(-60, 60)), r=.42, dangle=dict(stiff=2.1, damp=.16, hang=0, max=13, clear=False))
    rig.add("CandleTop", "Candle", mid, limits=dict(x=(-60, 45), y=(-20, 20), z=(-80, 80)), r=.40, dangle=dict(stiff=1.7, damp=.14, hang=0, max=16, clear=False))
    rig.add("Flame", "CandleTop", top + [0, 0, .10], part="Glow_Flame", limits=dict(x=(-80, 80), y=(-20, 20), z=(-100, 100)), r=.1, dangle=dict(stiff=1.6, damp=.25, hang=0, max=26), open=True, level=True)

    st = style("waxworks", wire=("metal", dict(base="#77675a", shine="#d8c6a8", dark="#2a211c", rusty=.5)))
    tip = v(*(top + [0, 0, .15]))

    def lit(paint, reach=1.5, amt=.75):
        def f(P, N, c, col): return mix(col, H("#ffc45e"), np.clip(1.25 * np.exp(-(length(P - tip) / reach) ** 2), 0, 1) * amt)
        return over(paint, f)
    ivory = soft_wax("#ecd6a2", "#a86c2a", "#fff2d0", .45, 2.6, 1, .10); honey = soft_wax("#d8922c", "#7c3d0c", "#f4c469", .55, 3.2, 2); soot = soft_wax("#4b362b", "#1c110c", "#8a6b53", .7, 3.0, 3); candle = lit(soft_wax("#dc9a34", "#8a4a10", "#f8d182", .60, 3.6, 4))

    cr = Creature("Wickling", rig, st, asym="its LEFT eye is sealed under a run of wax; its RIGHT ear is a bare wire loop",
                  clips=dict(walk=dict(pace=1.75, sway=1.9, bob=1.4, stride=1.0, lift=.80, head=2, jaw=-10), bite=bite, howl=dict(up=10, up_head=13, crouch=1.3, gape=48, pace=1.3), death=death), hero=dict(clip="bite", t=.9, yaw=33, pitch=4, light=1.3, size=(720, 760)))

    # ------------------------------------------------------------ body: slumped rolls that spread towards the floor
    roll = lambda P, y, z, R, r, tilt, sx=1.0: torus(P, (0, y, z), R, r, rot(90 + tilt, 0, 0), (sx, 1.0))
    def spread(P, y, rx, ry, z=.91, rz=.36, seed=0):
        """The slump round the bottom: an uneven, drooping lip, higher over the paws."""
        x, yy = P[:, 0], P[:, 1] - y; a = np.arctan2(yy / ry, x / rx); w = 1 + .055 * np.sin(3 * a + seed) + .045 * np.sin(5 * a + 2 * seed) + .03 * np.sin(9 * a); q = np.stack([x / w, yy / w, P[:, 2] - .07 * np.sin(4 * a + seed) - .05 * np.sin(7 * a)], 1).astype(F); return ellipsoid(q, (0, 0, z), (rx, ry, rz)) * .9
    chest = lambda P: smin(smin(smin(ellipsoid(P, (0, .28, 1.54), (1.36, 1.10, .98)), spread(P, .28, 1.53, 1.22, seed=1), .36), roll(P, .62, 1.62, .84, .29, -12, 1.32), .20), roll(P, .02, 1.60, .86, .29, -4, 1.36), .20) + lumps(P, 7, .04, 1.1)
    hips = lambda P: smin(smin(ellipsoid(P, (0, -.72, 1.46), (1.24, .98, .92)), spread(P, -.78, 1.44, 1.02, .93, .34, 4), .36), roll(P, -.62, 1.52, .78, .29, 6, 1.38), .20) + lumps(P, 8, .04, 1.1)

    def pour(f, edge, starts, drop_, seed, r=.095, t=.05):
        rn = runs(f, starts, drop_, r, seed, .045, .10); return lambda P: smin(smax(f(P) - t, edge(P) - P[:, 2], .05), rn(P), .06)
    icing = lambda part, f, pr, under, detail: cr.add(part, lambda P: np.minimum(f(P), pr(P)), poured(under, honey, f, pr), detail=detail, crease=80)
    ce = lambda P: 1.98 + .13 * np.sin(P[:, 1] * 3.4 + 1) + .09 * np.sin(P[:, 1] * 8 + P[:, 0] * 2); he = lambda P: 2.02 + .12 * np.sin(P[:, 0] * 3.5) + .30 * step(-.7, -1.4, P[:, 1])
    icing("Chest", chest, pour(chest, ce, [(s * 1.35, y, 2.12) for s, y in ((-1, .85), (-1, .42), (-1, -.05), (1, .75), (1, .25), (1, -.15))], 1.05, 3), ivory, 1.5)
    icing("Hips", hips, pour(hips, he, [(-1.1, -.62, 2.1), (1.1, -.75, 2.1), (-.75, -1.1, 2.5), (.62, -1.15, 2.5)], .95, 5), ivory, 1.2)
    def under(f, x, y): z = np.arange(.2, 2.0, .015, dtype=F); return float(z[np.nonzero(f(np.stack([z * 0 + F(x), z * 0 + F(y), z], 1)) < 0)[0][0]])

    def fringe(f, yc, rx, ry, rows): return sum((drop((x, y, under(f, x, y) + .07), L, r) for x, y, L, r in ((rx * np.cos(np.radians(a)), yc + ry * np.sin(np.radians(a)), L, r) for a, L, r in rows)), None)
    cr.add("Chest", fringe(chest, .28, 1.32, 1.05, ((-12, .36, .10), (22, .28, .085), (64, .27, .08), (113, .34, .095), (157, .38, .10), (195, .26, .085))), ivory, crease=80)
    cr.add("Hips", fringe(hips, -.78, 1.24, .86, ((-150, .25, .09), (-108, .22, .085), (-66, .27, .10), (-28, .22, .085))), ivory, crease=80)

    # ------------------------------------------------------------ neck: one fat ruff
    n0, h0 = rig.at("Neck"), rig.at("Head"); ax = frame(h0 - n0)
    cr.add("Neck", lambda P: smin(capsule(P, n0 - (h0 - n0) * .3, h0, .62, .60), torus(P, (n0 + h0) / 2 + v(0, .02, -.06), .66, .28, ax, (1.18, 1.0)), .12) + lumps(P, 5, .03, 1.4), ivory, detail=.9, crease=80)

    # ------------------------------------------------------------ head: flat pug face, one bulging eye, a wig of melted candle
    def head(P):
        p = (P - o) / F(u); q = sym(p)
        d = ellipsoid(p, (0, .14, .16), (.72, .54, .48)); d = smin(d, ellipsoid(q, (.48, .30, -.12), (.30, .38, .32)), .14)                       # broad skull and cheeks
        d = smin(d, ellipsoid(p, (0, .66, .00), (.44, .26, .25)), .10); d = smin(d, ellipsoid(q, (.25, .76, -.13), (.24, .21, .22)), .06)             # squashed muzzle, two pads
        d = smin(d, capsule(q, (0, .90, .30), (.42, .66, .02), .085, .07), .05); d = smin(d, capsule(q, (0, .82, .50), (.50, .60, .40), .075, .07), .05)   # nose roll, brow roll
        d = smin(d, ellipsoid(p, (0, .97, .13), (.145, .08, .085)), .02); d = sub(d, ellipsoid(q, (.06, 1.05, .12), (.03, .04, .035)), .015)            # nose
        d = sub(d, sphere(q, (.42, .72, .21), .20), .04)                                                                                            # sockets
        d = sub(d, box(p, (0, .66, -.40), (.36, .44, .20), .08), .05); return d * F(u) * .9                                                           # roof of the mouth
    ear_l = lambda P: (lambda p: smin(ellipsoid(p, (-.76, .16, .24), (.09, .20, .26), rot(18, 30, 0)), capsule(p, (-.83, .20, .08), (-.86, .22, -.16), .07, .05), .08) * F(u))((P - o) / F(u))
    full = shapes.add(head, ear_l, k=.08)
    B = (base - o) / u; strand = lambda pts, r: (lambda P: curve((P - o) / F(u), pts, r, 4, .03) * F(u))
    wig = [([(-.22, .50, .60), (-.40, .72, .42), (-.46, .84, .18), (-.45, .80, -.10), (-.44, .76, -.34)], [.17, .17, .19, .12, .10]), ([(.10, .46, .62), (.09, .66, .58), (.08, .80, .48)], [.15, .11, .10]), ([(.40, .34, .56), (.62, .44, .34), (.72, .44, .10), (.71, .42, -.10)], [.15, .11, .085, .10]),
           ([(-.52, .16, .50), (-.74, .10, .20), (-.78, .06, -.18), (-.76, .06, -.40)], [.15, .12, .09, .10]), ([(.50, -.05, .48), (.70, -.10, .14), (.70, -.10, -.16)], [.14, .10, .10])]
    ws = [strand(*w) for w in wig]

    def melt(P):
        p = (P - o) / F(u); d = smax(head(P) - .07, (.44 + .06 * np.sin(p[:, 0] * 8) + .05 * np.sin(p[:, 1] * 9) - p[:, 2]) * F(u) * .8, .06); d = smin(d, ellipsoid(P, base + v(0, .02, .02), (.86, .78, .34)), .16)
        for w in ws: d = smin(d, w(P), .09)
        return d

    def face(P, N, c):
        a, b = ivory(P, N, c), soot(P, N, c); p = (P - o) / F(u); run = stretched(P, (0, 0, 1), 3.8, .4, 11); q = sym(p); d = np.minimum(length((p - v(0, .86, -.04)) / v(.56, .42, .36)), length((q - v(.46, .66, .20)) / v(.27, .30, .28))) - 1
        m = np.maximum(step(.10, -.08, d - .5 * (run - .5)), step(.10, .0, ear_l(P) / F(u)))
        fold = np.minimum(capsule(q, (0, .90, .30), (.42, .66, .02), .085, .07), capsule(q, (0, .82, .50), (.50, .60, .40), .075, .07)); return mix(a, b, m * (1 - .75 * step(.03, -.01, fold)))
    cr.add("Head", lambda P: np.minimum(full(P), melt(P)), poured(face, honey, full, melt), detail=2.75, crease=80)
    ec = o + v(.44, .745, .21) * u; cr.add("Glow_Eye", mesh.ball(ec, .225 * u, 9, 6, R=frame((.45, 1, .10))), eye_paint([ec], [(.45, 1, .08)]), on="Head", crease=80)
    cr.add("Glow_Throat", lambda P: ellipsoid((P - o) / F(u), (0, .34, -.24), (.32, .16, .17)) * F(u), ("glow", dict(hot="#ffe2a0", mid="#ff9428", cool="#a83a0c", freq=2.4)), on="Head", tris=60)
    U = lambda *q: o + v(*q) * u
    cr.add("Head", sum((mesh.spike(U(s * x, y, -.16), U(s * x * 1.02, y + .01, -.16 - L), r * u, 4) for s in (-1, 1) for x, y, L, r in ((.13, .90, .20, .045), (.30, .84, .30, .06))), None), "bone", crease=70)
    wire = [U(*q) for q in ((.60, .10, .34), (.72, .10, .62), (.90, .14, .74), (1.00, .22, .52), (.92, .24, .26), (.74, .18, .20))]; cr.add("Head", mesh.sweep(wire, .042, n=4), "wire", crease=60)                                                 # what is left of the right ear

    def jaw(P):
        p = (P - o) / F(u); q = sym(p); d = capsule(q, (.44, .30, -.27), (.44, .60, -.40), .14, .14); d = smin(d, ellipsoid(p, (0, .58, -.46), (.54, .46, .18)), .10); d = smin(d, ellipsoid(p, (0, .92, -.40), (.44, .17, .17)), .08)
        d = sub(d, ellipsoid(p, (0, .62, -.27), (.34, .40, .13)), .05); return d * F(u) * .9
    tongue = lambda P: smin(curve((P - o) / F(u), [(.05, .50, -.34), (.12, .86, -.27), (.17, 1.08, -.30), (.19, 1.13, -.50)], [.12, .12, .10, .075], 4, .03), sphere((P - o) / F(u), v(.19, 1.13, -.55), .08), .05) * F(u)
    cr.add("Jaw", jaw, face, detail=1.6, crease=80); cr.add("Jaw", tongue, soft_wax("#b06a58", "#5a2a22", "#dc9c86", .4, 3, 6), tris=130, crease=80, ball=False)
    cr.add("Jaw", sum((mesh.spike(U(x, y, -.32), U(x * 1.03, y + .02, -.32 + L), r * u, 4) for x, y, L, r in ((-.34, .96, .34, .07), (.36, .95, .27, .065), (-.14, 1.03, .17, .045), (-.42, .74, .17, .045), (.43, .74, .17, .045))), None), "bone", crease=70)
    cr.add("Jaw", sum((drop(U(x, y, -.52), L * u, r * u) for x, y, L, r in ((-.30, .94, .22, .065), (-.05, .98, .16, .055), (.42, .80, .20, .06))), None), ivory, crease=80)

    # ------------------------------------------------------------ the candle
    T0 = [(200, 1.25, .13), (250, .70, .10), (150, 1.7, .14), (300, 1.0, .11), (20, 1.45, .12), (65, .6, .09), (105, 2.2, .15)]                  # angle, length, thickness of the runs

    def pillar(P):
        z = P[:, 2]; c = lean(z); q = P[:, :2] - c[:, :2]; r = np.hypot(q[:, 0], q[:, 1]); a = np.arctan2(q[:, 1], q[:, 0]); R = rad(z) + .035 * np.sin(z * 5.2 + 1.5 * np.sin(a)) + .02 * np.sin(3 * a + z); d = (r - R) * .9
        d = smin(d, np.hypot(r - rad(z1) * .98, z - z1 + .02) - .10, .08); d = smax(d, z - z1, .05); d = sub(d, ellipsoid(P, (top[0], top[1], z1 + .06), (.34, .34, .24)), .04)                                                                              # lip and the pool in the top
        for ang, L, w in T0:
            ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang)); zz = np.clip(z, z1 - L, z1 - .04); cc = lean(zz); rr = rad(zz) + .02; e = np.sqrt((P[:, 0] - cc[:, 0] - ca * rr) ** 2 + (P[:, 1] - cc[:, 1] - sa * rr) ** 2 + (z - zz) ** 2) - w * (.72 + .55 * step(z1 - L + .3, z1 - L, zz)); d = smin(d, e, .05)
        return d
    lap = lambda P: (lambda a: zm - .16 - .11 * np.sin(3 * a + 1) - .07 * np.sin(7 * a))(np.arctan2(P[:, 1] - mid[1], P[:, 0] - mid[0]))
    cr.add("Candle", lambda P: smax(smax(pillar(P) + .055 * step(zm - .45, zm - .1, P[:, 2]), P[:, 2] - zm - .12, .05), z0 - .30 - P[:, 2], .04), candle, detail=1.0, crease=80)
    cr.add("CandleTop", lambda P: smax(pillar(P) - .035 * step(zm + .5, zm, P[:, 2]), lap(P) - P[:, 2], .05), candle, detail=1.8, crease=80)
    wk = [top + [0, 0, -.22], top + [.01, 0, .02], top + [.05, .02, .16], top + [.10, .02, .22]]; cr.add("CandleTop", mesh.sweep(wk, .045, n=4), "dark", crease=60)
    cr.add("Glow_Pool", mesh.lathe(top + [0, 0, -.20], top + [0, 0, -.09], [(0, .20), (.8, .30), (1, .26)], 8), ("glow", dict(hot="#ffe9a0", mid="#ffc04a", cool="#ff9a20", freq=3)), on="CandleTop")
    f0 = top + [.06, .02, .02]; fl = mesh.lathe(f0, f0 + [-.02, -.04, .96], [(0, .05), (.12, .17), (.30, .25), (.52, .18), (.76, .075), (1, 0)], 7); cr.add("Glow_Flame", fl, ("flamepaint", dict(z0=float(f0[2]), z1=float(f0[2]) + .96, hot="#ffcb48", mid="#ff9c16", cool="#e84a08")), crease=80)

    # ------------------------------------------------------------ stumps and paws
    for n, t in (("FrontUpper", 40), ("FrontLower", 84), ("HindUpper", 40), ("HindLower", 84)): cr.pair("*" + n, (shapes.dog_leg(rig, "Right" + n, 1.18, .4) if "Upper" in n else shapes.limb(rig, "Right" + n, rig.j["Right" + n]["r"] * 1.15, rig.j["Right" + n.replace("Lower", "Paw")]["r"] * .85, .02, .3)), ivory, tris=t, crease=89)

    def foot(part, size):
        g = shapes.paw(rig, part, size=size, toes=3, knuckle=1.25); a = rig.at(rig.by_part[part]); t = next(l["toe"] for l in rig.legs if l["part"] == part); w = t * .66; ra = rig.j[rig.by_part[part]]["r"]
        return lambda P: smin((smin(g(P), sphere(P, a + v(0, -.02, .02), ra * 1.42), .10) if "Hind" in part else g(P)), ellipsoid(P, (a[0], a[1] + t * .25, 0), (w * 1.05, t * .84, .13)) * .8, .10)
    for n, s in (("FrontPaw", 1.12), ("HindPaw", 1.02)): cr.pair("*" + n, foot("Right" + n, s), ivory, detail=1.2, crease=75); cr.pair("*" + n, shapes.claws(rig, "Right" + n, s, 3, .7), soot, crease=60)

    # ------------------------------------------------------------ tail: a twisted party candle, curled the way a pug's is
    t0 = rig.at("Tail"); k = np.linspace(0, 1, 10); an = np.radians(-75 + 300 * k); R = .40 - .10 * k; path = [t0 + v(0, .10, -.12)] + [t0 + v(-.10 + .52 * a ** 1.3, .10 - r_ * np.cos(b), .36 + r_ * np.sin(b)) for a, b, r_ in zip(k, an, R)]
    ctr = t0 + v(.1, .10, .36); twist = lambda P, N, c: (lambda q: mix(ivory(P, N, c), honey(P, N, c), step(-.25, .25, np.sin(np.arctan2(q[:, 2], q[:, 1]) * 9 + q[:, 0] * 22))))(P - ctr)
    cr.add("Tail", mesh.sweep(path, [.17, .17, .165, .16, .155, .15, .145, .135, .125, .11, .08], n=6), twist, crease=80)
    return cr.fill()
