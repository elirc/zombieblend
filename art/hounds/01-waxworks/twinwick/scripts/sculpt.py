"""Twinwick: two candles dipped on one wick, burning down at different speeds.

A lean, long-legged hound of ivory wax.  The upright head is still sharp, with a tall flame between its ears.  The other head, of golden beeswax, has burnt
down to a crater: it has slumped on to the first one's neck and runs down the LEFT shoulder and foreleg.  Between chest and hips the wax has melted
off altogether, so the body hangs together by a twist of armature wire.
"""
from kit import *

H = lambda h: hexrgb(h)[None]


# ================================================================ paints
def calm(c): return dict(ao=np.maximum(c["ao"], .42), cav=np.minimum(c["cav"], .55), edge=c["edge"])                                   # where the light mesh strays off the sculpt the kit measures "buried": keeps those spots from baking as black specks


class SoftLook(Look):
    def __call__(self, rgb, N, c): return Look.__call__(self, rgb, N, calm(c))


def wax_(base, deep, light, runs=.45, streak=3.2, seed=0, up=.2, edge=.6, bury=.75):
    def paint(P, N, c):
        c = calm(c); col = fillcol(P, base) * (.92 + .16 * fbm(P, .9, seed, 3))[:, None]; r = stretched(P, (0, 0, 1), streak, .45, seed + 3)
        col = mix(col, H(light), step(.52, .68, r) * runs); col = mix(col, H(deep), step(.46, .28, r) * runs * .5)
        col = mix(col, H(deep), np.clip(.55 * c["cav"] + bury * (1 - c["ao"]) + .14 * np.clip(-N[:, 2], 0, 1), 0, .88)); return mix(col, H(light), np.clip(edge * c["edge"] + up * step(.3, .95, N[:, 2]), 0, 1))
    return paint


def dipped(paint, high=.62, lobes=5.0, amt=1.0, seed=0):
    """Candle dipping: every layer ends in a scalloped lip, pale on the lip and shadowed below it."""
    def f(P, N, c, col):
        a = np.arctan2(N[:, 1], N[:, 0]); s = P[:, 2] / high + .24 * np.sin(a * lobes + 2.0 * noise(P, .8, seed)) * .5 + .55 * (noise(P, (1.6, 1.6, .5), seed + 2) - .5); s = s - np.floor(s); k = amt * np.clip(1.25 - np.abs(N[:, 2]), 0, 1)
        col = mix(col, col * np.array([.80, .62, .42], F), step(.80, .985, s) * k * .85); return mix(col, H("#fffdf2"), step(.16, .02, s) * k * .75)
    return over(paint, f)


def drop(p, L, r, n=3, lean=(0, 0)):
    """Hanging drip with a bead at the end (n = 3: 16 triangles)."""
    p = np.asarray(p, float); return mesh.lathe(p, p + (lean[0], lean[1], -L), [(0, r * 1.1), (.5, r * .5), (.89, r * .95), (1, 0)], n)


def flame(w, h, r, n=6): w = np.asarray(w, float); return mesh.lathe(w - (0, 0, .13), w + (0, 0, h), [(0, 0), (.20, r * .85), (.42, r), (.72, r * .48), (1, 0)], n)                # w: the joint, inside the flame, where the wick ends


# ================================================================ clips: the melting head is always late and always heavy
SHUT, HIT2 = -2.5, 20 / 27                                                        # resting angle of the golden jaw; when its own bite lands, as a share of the clip (exactly on a keyframe, so the snap is not blurred)


def loll(rig, axis):
    """Drives the golden head by itself: it lolls behind the stride, and in the bite it is flung after the first head for a second hit."""
    ax = b2r(axis); jaw = lambda a: to_euler(axis_rot(ax, a)); k = lambda t, q: motion.curve(t, q)

    def layer(name, t, T, pose):
        u = t / T
        if name == "walk":
            a = 2 * np.pi * u; m = np.array([-4 + 4 * np.sin(2 * a - 2.0), 7 * np.sin(a - 1.3), 8 * np.sin(a - 1.6)]); q = SHUT - 2.5 * (1 + np.sin(2 * a - 2.8)); pose["Head"] = pose["Head"] + [0, 5 * np.sin(a + 1), 0]
        elif name == "bite":
            m = k(u, [(0, (-4, 0, 0)), (.38, (10, 0, 8)), (.51, (-6, 0, 4)), (.60, (20, -6, 16)), (.655, (18, -8, 18)), (HIT2, (-4, 4, -10), "in"), (.80, (-4, 3, -6)), (1, (-4, 0, 0))]); q = float(k(u, [(0, SHUT), (.38, -13), (.55, -16), (.65, -38), (.715, -42), (HIT2, 3, "in"), (.85, 2), (1, SHUT)])[0])
            pose["Neck"] = pose["Neck"] + k(u, [(.53, 0), (.655, (13, 4, 10)), (HIT2, (-15, -6, -8), "in"), (.82, (-8, -3, -4)), (.95, 0)]); pose["Head"] = pose["Head"] + k(u, [(.53, 0), (.655, (4, -10, -6)), (HIT2, (22, -14, 4), "in"), (.95, 0)])
        elif name == "howl":
            g = float(k(u, [(0, 0), (.32, 1), (.74, 1), (1, 0)])[0]); m = np.array([-4 - 26 * g + 2 * np.sin(t * 9) * g, 4 * np.sin(t * 5) * g, 9 * g]); q = SHUT - (35 + 6 * np.sin(t * 11)) * g
        elif name == "death": m = k(u, [(0, (-4, 0, 0)), (.14, (12, 0, 6)), (.30, (6, 0, 2)), (.40, (24, 0, 0), "in"), (.50, (26, 0, -2)), (.62, (27, 0, -3)), (.727, (50, 4, -4), "in"), (1, (50, 4, -5))]); q = float(k(u, [(0, SHUT), (.14, -36), (.28, -10), (.40, 3), (1, 5)])[0])
        else: return
        pose["MeltHead"] = m; pose["MeltJaw"] = jaw(q)
        for j, f in (("Glow_Flame", 2.0), ("Glow_MeltFlame", 3.0)): n = max(round(f * T), 1); pose[j] = np.array([4 * np.sin(2 * np.pi * n * u), 0, 5 * np.sin(2 * np.pi * n * u + 1.4)])      # flicker; the joint itself keeps each flame upright
    return layer


def twin_bite(rig):
    """Two bites in one lunge: first the ivory head, high and far out, then the golden one, low and close.  Each has its own hit data."""
    A = motion.bite(rig, pace=1.42, reach=.95, rear=15, gape=40, shake=5); T = A["length"]; t2 = round(HIT2 * T, 3); A["events"].append(dict(t=t2, name="SecondBite")); A["events"].sort(key=lambda e: e["t"])

    if not getattr(rig, "hull", None): return A

    def snap(o, t, *parts):                                                         # the kit's area lies round the lowest points; this bite is high up, so put it round the front of the muzzle instead
        W = rig.solve(*motion.sample(A, t)); P = np.concatenate([rig.hull[p] @ W[p][:3, :3].T + W[p][:3, 3] for p in parts]); front = P[:, 2].min(); c = P[P[:, 2] < front + .45].mean(0); r = float(np.percentile(np.hypot(P[:, 0] - c[0], P[:, 2] - c[2])[P[:, 2] < c[2] + 1.0], 80))
        o.update(hitPart=parts[0], hitPoint=[round(float(x), 2) for x in c], hitRadius=round(max(r, .5) + motion.HALF_PLAYER, 2), hitReach=round(float(-front), 2))
    motion.mark_hit(rig, A, A["hitTime"], ["Head", "Jaw"], path=False); snap(A, A["hitTime"], "Head", "Jaw")
    motion.second_hit(rig, A, t2, ["MeltHead", "MeltJaw"], window=[round((HIT2 - .025) * T, 3), round((HIT2 + .035) * T, 3)], path=False); snap(A["secondHit"], t2, "MeltHead", "MeltJaw"); return A


def death(rig):
    """It goes soft: the legs slide out, the chest sinks, the golden head lands on its chin and the upright one wilts over last, like a candle left in the sun."""
    T = 4.4; L = motion.scale(rig); D = 1.55; k = motion.curve

    def body(t):
        return tracks(t, pos=[(0, (0, -.10 * L, 0)), (.6, (0, .02, .10)), (1.75, (0, -.836 * D, -.15), "in"), (2.05, (0, -.77 * D, -.15)), (2.7, (0, -D, -.10), "in"), (T, (0, -D, -.10))], rot=[(0, 0), (.6, (6, 0, 0)), (1.75, (-9, 0, 2), "in"), (2.05, (-7, 0, 2)), (2.7, (0, 0, 3), "in"), (T, (0, 0, 4))], Spine=[(0, 0), (.6, -4), (1.75, 8), (2.7, (2, 3, -2)), (T, (2, 3, -3))],
                      Neck=[(0, -4), (.6, 18), (1.75, 4, "in"), (2.3, (8, 0, 0)), (3.2, (-34, 0, 4), "in"), (T, (-35, 0, 5))], Head=[(0, 1), (.6, 24), (1.75, 6), (2.3, (4, 0, -4)), (3.35, (-34, 6, 5), "in"), (3.55, (-28, 6, 5)), (3.85, (-34, 6, 6)), (T, (-35, 6, 6))], Jaw=[(0, -6), (.6, -38), (1.75, -16), (2.3, -24), (3.35, -8), (T, -7)], Tail=[(0, 0), (.6, 24), (1.75, 6), (2.7, -8), (3.3, 10, "in"), (T, 12)])

    def feet(l, t): f = "Front" in l["name"]; g = float(k(t, [(.7, 0), (2.7, 1, "in"), (T, 1)])[0]); return np.array([.28 if l["side"] > 0 else -.50 if f else -.28, 0, (-.80 if l["side"] > 0 else -.35) if f else .35]) * g, 0
    return bake(rig, "death", T, motion.grid(T, (.8, 1.75), (2.05, 2.7), (2.5, 3.35), n=26), body, feet, guard=False, holds=True, events=[dict(t=1.75, name="ChestHitsGround"), dict(t=2.7, name="BodyDown"), dict(t=3.3, name="FadeGlow")])


# ================================================================ creature
def make():
    rig = quadruped(shoulder=4.05, length=1.14, width=.80, leg=.67, hip=1.02, neck=1.3, neck_up=52, head=.95, stance="dog", bulk=.80, paw=.95)
    rig.move("Spine", at=(0, -.66, 3.22)); rig.j["Spine"]["r"] = .27; rig.move("Tail", at=(0, -2.62, 3.12))
    rig.move("Neck", at=(.06, 1.62, 3.02)); rig.move("Head", at=(.34, 2.36, 4.16)); u = rig.size["head"]; o = rig.at("Head"); Rh = rot(0, 0, -9); rig.move("Jaw", at=o + Rh @ (v(0, .30, -.22) * u))
    um = u * 1.10; om = v(-.70, 2.28, 3.20); Rm = rot(-13, 16, 5)
    rig.add("MeltHead", "Neck", om, limits=dict(x=(-50, 50), y=(-30, 30), z=(-30, 30)), r=.40); rig.add("MeltJaw", "MeltHead", om + Rm @ (v(0, .30, -.24) * um), limits=dict(x=(-55, 14), y=(-22, 22), z=(-22, 22)), r=.15)
    rig.heads.append(dict(neck=None, head="MeltHead", jaw="MeltJaw", lag=.12, side=-1)); T = lambda x, y, z: o + Rh @ (v(x, y, z) * u); M = lambda x, y, z: om + Rm @ (v(x, y, z) * um)
    wick, mwick = T(0, .12, .54), M(.02, .16, .36)
    rig.add("Glow_Flame", "Head", wick + v(0, 0, .24), limits=dict(x=(-80, 80), y=(-10, 10), z=(-80, 80)), r=.1, level=True); rig.add("Glow_MeltFlame", "MeltHead", mwick + v(0, 0, .18), limits=dict(x=(-80, 80), y=(-10, 10), z=(-80, 80)), r=.1, level=True); rig.layers = [loll(rig, Rm[:, 0])]
    S = rig.size["shoulder"]; st = style("waxworks", look=SoftLook(ao=.62, cav=.26, edge=.18, top=.16, cool=(1.04, .94, .82), relief=.40))
    cr = Creature("Twinwick", rig, st, asym="the burnt-down golden head is on its LEFT and its wax covers the LEFT foreleg", clips=dict(walk=dict(pace=1.35, neck=-4, head=1), bite=twin_bite, howl=dict(pace=1.25, neck=-4, up=26, up_head=30, gape=44), death=death), hero=dict(clip="walk", t=.4, yaw=5, pitch=11, size=(720, 760), light=1.1), tris=4616)
    ivory = dipped(wax_("#ece0bf", "#9a5f26", "#fffaf0", .40, 3.0, 1)); plain_ivory = wax_("#ece0bf", "#b07a3c", "#fffaf0", .40, 3.0, 1, .2, .6, .42); gold2 = wax_("#dc9026", "#a04c0c", "#ffd277", .60, 3.0, 2, .25, .4, .35); honey = wax_("#dc9026", "#7c3107", "#ffd277", .60, 3.0, 2, .25, .6, .52); dark = wax_("#3a2014", "#160a07", "#7a5038", .3, 3, 3); wire = ("metal", dict(base="#6d6058", shine="#d8c6a8", dark="#2a211c", rusty=.45))

    # ------------------------------------------------------------ chest: a deep greyhound keel that has melted away behind the ribs
    fr = rig.at("RightFrontUpper")

    def body(P):
        q = sym(P); d = ellipsoid(P, (0, .98, 2.72), (.60, 1.06, .98), rot(14, 0, 0)); d = smin(d, ellipsoid(P, (0, 1.10, 3.52), (.42, .78, .48)), .35); d = smin(d, ellipsoid(P, (0, 1.55, 2.75), (.46, .50, .72)), .25)
        d = smin(d, ellipsoid(q, fr + v(-.06, 0, .10), (.30, .46, .72), rot(16, 0, 0)), .18); d = smin(d, capsule(P, (0, .3, 3.12), (0, -.02, 3.20), .52, .25), .25); return d + lumps(P, 3, .03, 1.6) + .035 * np.sin(P[:, 1] * 15 + P[:, 2] * 2) * step(.75, .25, P[:, 1]) * step(3.5, 3.1, P[:, 2])
    starts = [(-.7, 1.75, 2.9), (-.7, 1.35, 3.1), (-.7, .95, 3.3), (-.6, .55, 3.4), (-.3, .2, 3.6), (.3, 1.2, 3.9)]
    runs = seg_sdf(drip_lines(body, starts, 1.75, .10, 4, .16, 1.35, .05), far=.8, k=.03)
    pour = lambda P: smin(ellipsoid(P, (-.42, 1.38, 3.30), (.52, .95, .52), rot(24, 0, 0)), runs(P), .08)
    poured = lambda f, a, b: blend(a, b, lambda P, N, c: step(.035, -.02, f(P)))
    cr.add("Chest", lambda P: smin(body(P), smax(pour(P), body(P) - .10, .05), .05), poured(pour, ivory, gold2), tris=405)
    z = lambda f, x, y: (lambda q: float(q[np.nonzero(f(np.stack([q * 0 + F(x), q * 0 + F(y), q], 1)) < 0)[0][0]]))(np.arange(.6, 5, .02, dtype=F))
    cr.add("Chest", sum((drop((x, y, z(body, x, y) + .10), L, r) for x, y, L, r in ((.12, .62, .62, .10), (-.14, .34, .85, .11), (.06, .14, .60, .09))), None), ivory, crease=70)

    # ------------------------------------------------------------ waist: three strands of wire and one last bead of wax
    j = rig.at("Spine")

    def strands(y0, z0, y1, z1, ph): return sum((mesh.sweep([((.15 - .06 * np.sin(np.pi * t)) * np.cos(a + 2.1 * k + ph), y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + (.15 - .06 * np.sin(np.pi * t)) * np.sin(a + 2.1 * k + ph)) for t in np.linspace(0, 1, 6) for a in [t * 5.2]], .058, n=3) for k in range(3)), None)
    cr.add("Chest", strands(.10, 3.12, j[1] - .12, j[2], 0), wire, crease=60); cr.add("Hips", strands(j[1] + .12, j[2], -1.42, 3.12, 1.3), wire, crease=60)

    # ------------------------------------------------------------ hips
    hu = rig.at("RightHindUpper")

    def bead(P):                                                                    # the last wax on the wire: drawn out along it, sagging to the front, with one long run and one short one
        b = ellipsoid(P, j + v(0, -.01, .0), (.285, .40, .275), rot(-8, 0, 0)); b = smin(b, ellipsoid(P, j + v(0, .13, -.20), (.20, .19, .24)), .10); b = smin(b, chain(P, [j + v(0, .15, -.34), j + v(.01, .15, -.60), j + v(.01, .14, -.80)], [.115, .06, .095], .04), .07)
        return smin(b, chain(P, [j + v(.02, -.20, -.12), j + v(.02, -.22, -.36), j + v(.02, -.22, -.46)], [.12, .065, .08], .04), .08)

    def hips(P):
        q = sym(P); d = ellipsoid(P, (0, hu[1] - .22, 3.06), (.46, .72, .46), rot(-14, 0, 0)); d = smin(d, ellipsoid(q, hu + v(-.06, -.05, -.02), (.28, .52, .62)), .18); return np.minimum(d + lumps(P, 5, .03, 1.6), bead(P))
    cr.add("Hips", hips, ivory, tris=236); cr.add("Hips", sum((drop((x, y, z(hips, x, y) + .10), L, r) for x, y, L, r in ((.08, -1.38, .55, .10), (-.10, -1.62, .75, .10))), None), ivory, crease=70)

    # ------------------------------------------------------------ neck: one stem for both heads
    n0 = rig.at("Neck"); stem = lambda P: smin(capsule(P, n0 + v(0, -.10, -.05), o + v(0, -.06, -.04), .46, .33), capsule(P, n0 + v(-.10, .05, 0), om + v(.10, -.05, 0), .48, .46), .30)
    web = lambda P: chain(P, [o + v(-.16, -.02, -.16), M(.42, -.06, .56), M(.30, -.16, .30)], [.17, .13, .26], .12)                # the rim of the crater has run together with the other neck
    nr = seg_sdf(drip_lines(stem, [(.05, 2.2, 3.9), (.35, 2.6, 3.9), (.1, 1.8, 3.9)], .9, .10, 7, .14, 1.25, .05), far=.8, k=.03); npour = lambda P: smin(ellipsoid(P, om + v(.12, 0, .12), (.68, .72, .66)), smin(nr(P), web(P), .12), .1)
    cr.add("Neck", lambda P: smin(stem(P) + .022 * np.sin(P[:, 2] * 15) * step(3.5, 3.8, P[:, 2]), smax(npour(P), smin(stem(P) - .08, web(P), .05), .05), .05), poured(npour, ivory, gold2), tris=230)

    # ------------------------------------------------------------ the upright head: narrow, sharp, alert
    J = lambda P: (P - o) @ Rh / F(u)

    def head(P):
        p = J(P); q = sym(p); d = ellipsoid(p, (0, .14, .16), (.35, .47, .37)); d = smin(d, curve(p, [(0, .42, .12), (0, .92, .06), (0, 1.50, -.03)], [.265, .20, .155], 3), .10); d = smin(d, ellipsoid(q, (.23, .34, -.04), (.14, .28, .22)), .10)
        d = sub(d, ellipsoid(q, (.215, .70, .15), (.10, .14, .085), rot(0, 0, 0)), .04); d = smin(d, capsule(q, (.09, .84, .20), (.32, .46, .35), .078, .095), .08); d = smin(d, capsule(q, (.12, .90, .02), (.31, .52, .02), .05, .06), .05)
        a, b = v(.20, .02, .36), v(.36, -.14, 1.02); W = frame(b - a, (.35, 1, 0)); e = (q - a) @ W; L = float(np.linalg.norm(b - a)); t = np.clip(e[:, 2] / L, 0, 1); w = .175 * (1 - t) ** .8 + .028; ear = (np.sqrt((e[:, 0] / w) ** 2 + (e[:, 1] / (w * .45 + .02)) ** 2) - 1) * (w * .45 + .02) * .9; ear = smax(ear, np.maximum(-e[:, 2] - .06, e[:, 2] - L), .05); ear = sub(ear, ellipsoid(e, (0, .10, L * .40), (.10, .085, L * .36)), .03)
        d = smax(d, plane(p, (0, 0, -.14), (0, .10, -1)), .04); d = np.where(p[:, 1] < .42, smin(d, ellipsoid(p, (0, .12, -.06), (.28, .36, .32)), .06), d); return np.minimum(d, ear) * F(u)
    nose = lambda P: ellipsoid(J(P), (0, 1.60, .02), (.115, .095, .085)) * F(u)
    cr.add("Head", [(head, plain_ivory), (nose, dark)], tris=520, join=.02, crease=70)
    cr.add("Jaw", lambda P: smin(curve(J(P), [(0, .26, -.22), (0, .70, -.31), (0, 1.36, -.30)], [.17, .145, .10], 3), capsule(sym(J(P)), (.15, .28, -.18), (.16, .5, -.26), .10, .09), .05) * F(u), plain_ivory, tris=124)
    fang = lambda G, s, x, y, z_, L, r, g: mesh.lathe(G(x, y, z_ - g * .13), G(x, y + .03, z_ + g * L), [(0, r * s), (.55, r * s * .72), (1, 0)], 3)
    cr.add("Head", sum((fang(T, u, s * x, y, -.17, L, r, -1) for s in (-1, 1) for x, y, L, r in ((.085, 1.44, .30, .042), (.13, 1.12, .15, .034), (.16, .84, .20, .036))), None), "bone"); cr.add("Jaw", sum((fang(T, u, s * x, y, -.22, L, r, 1) for s in (-1, 1) for x, y, L, r in ((.07, 1.30, .20, .036), (.11, .98, .13, .032))), None), "bone")

    def eye(c, r):
        c = np.asarray(c, F)
        def paint(P, N, k): t = length((P - c) * v(1, .4, 1)) / r; return mix(mix(fillcol(P, "#ffc63c"), H("#ff7d0c"), step(.05, .38, t)), H("#8a2602"), step(.62, 1.0, t))
        paint.lit = 1.0; return paint
    for s in (-1, 1): c = T(s * .205, .70, .145); cr.add("Glow_Eyes", mesh.ball(c, .095 * u, 6, 3), eye(c, .095 * u), on="Head")
    cr.add("Head", mesh.rod(wick - v(0, 0, .22), wick + v(0, 0, .32), .052, .052, 4), dark)
    fl = lambda w, h: ("flamepaint", dict(z0=float(w[2]), z1=float(w[2] + h), hot="#ffe07a", mid="#ff9a14", cool="#ff4a06")); w = rig.at("Glow_Flame"); cr.add("Glow_Flame", flame(w, .78, .155), fl(w, .78), ball=False)

    cr.add("Head", drop(T(-.17, .55, .04), .98, .075) + drop(T(-.08, 1.04, .0), .48, .055), plain_ivory, crease=75)             # the upright head is softening too, and drips into the crater beside it

    # ------------------------------------------------------------ the burnt-down head: a crater for a crown, the whole left side sliding off
    def sag(P):
        p = (P - om) @ Rm / F(um); w = step(.10, -.34, p[:, 0]); z_ = p[:, 2] + .20 * w + .05 * np.sin(p[:, 1] * 5) * w; return np.stack([p[:, 0], p[:, 1], np.where(z_ < -.05, -.05 + (z_ + .05) / (1.15 + .55 * w), z_)], 1).astype(F)

    def melt(P):
        p = sag(P); q = sym(p); d = ellipsoid(p, (0, .14, .14), (.46, .56, .42)); d = smin(d, curve(p, [(0, .42, .10), (0, .90, .08), (0, 1.30, -.06), (0, 1.58, -.18)], [.33, .25, .175, .125], 3), .12); d = smin(d, ellipsoid(q, (.34, .42, -.10), (.19, .40, .34)), .14)
        d = sub(d, ellipsoid(q, (.27, .78, .12), (.13, .16, .12)), .05); d = smin(d, capsule(q, (.07, .90, .30), (.44, .52, .10), .10, .125), .08); d = smin(d, chain(q, [(.19, .95, -.01), (.33, .80, -.08), (.42, .58, -.02)], [.05, .08, .06], .05), .05)
        d = smin(d, chain(p, [(-.20, .92, .26), (-.36, .74, .17), (-.45, .52, -.02)], [.06, .085, .08], .05), .05); d = smin(d, chain(p, [(-.33, .82, -.04), (-.36, .80, -.22), (-.35, .80, -.40)], [.05, .06, .075], .03), .05)
        ear = chain(p, [(-.36, .10, .40), (-.56, .06, .28), (-.64, .10, -.06), (-.60, .16, -.40), (-.58, .18, -.60)], [.12, .13, .15, .115, .07], .06); d = smin(d, ear, .06); d = smin(d, chain(p, [(.34, .02, .44), (.52, -.04, .58), (.60, .0, .50)], [.12, .09, .06], .05), .06)
        rim = ellipsoid(p, (0, .14, .50), (.40, .44, .16)); d = smin(d, rim, .08); d = sub(d, ellipsoid(p, (.0, .16, .66), (.29, .33, .30)), .06); return smax(d, plane(p, (0, .4, -.25), (0, -.10, -1)) + .05 * np.sin(p[:, 1] * 13 + 2 * p[:, 0]), .05) * F(um) * .9
    mnose = lambda P: ellipsoid(sag(P), (0, 1.665, -.125), (.125, .10, .088)) * F(um)
    cr.add("MeltHead", [(melt, honey), (mnose, dark)], tris=606, join=.02, crease=80)
    LP = lambda P: (P - om) @ Rm / F(um); FLAT = .52                                # the lower jaw: a flat blade that narrows to the chin, with a raised lip round a dark trough

    def mjaw(P):
        p = LP(P); q = sym(p); f = lambda a: a * np.array([1, 1, 1 / FLAT], F); d = curve(f(p), [f(np.array(a, F)) for a in ((0, .24, -.34), (0, .66, -.46), (0, 1.08, -.525), (0, 1.36, -.55))], [.215, .20, .16, .105], 4) * .72
        d = smin(d, capsule(q, (.17, .24, -.24), (.18, .56, -.38), .115, .07), .06); d = smin(d, chain(q, [(.175, .55, -.375), (.165, .85, -.435), (.125, 1.18, -.475), (.0, 1.38, -.49)], [.05, .05, .045, .045], .03), .035)
        d = sub(d, chain(p, [(0, .50, -.33), (0, .86, -.40), (0, 1.14, -.45)], [.115, .10, .055], .04), .03); return smin(d, chain(p, [(0, 1.36, -.56), (.01, 1.40, -.68)], [.075, .05], .04), .06) * F(um)
    maw = lambda P, N, c: (lambda p: step(.135, .085, np.abs(p[:, 0])) * step(1.22, 1.08, p[:, 1]) * step(-.60, -.50, p[:, 2] + .16 * (p[:, 1] - .5)) * step(.1, .5, (N @ Rm)[:, 2]))(LP(P))
    cr.add("MeltJaw", mjaw, blend(honey, wax_("#6a2408", "#2c0d04", "#a8480f", .3, 3, 4), maw), tris=196, crease=62)
    tusk = lambda s_, x, y, z_, L, r: mesh.lathe(M(s_ * x, y, z_ - .05), M(s_ * (x + .045), y + .05, z_ + L), [(0, r * um), (.55, r * um * .74), (1, 0)], 3)
    cr.add("MeltJaw", sum((tusk(s_, x, y, z_, L, r) for s_ in (-1, 1) for x, y, z_, L, r in ((.10, 1.20, -.45, .27, .046), (.158, .90, -.41, .19, .042))), None), "bone")
    lo = lambda x, y, z_: M(x, y, z_ - .30 * float(step(.10, -.34, np.array([x], F))[0]))
    cr.add("MeltHead", sum((fang(M, um, x, y, -.24 - .10 * (x < 0), L + .06 * (x < 0), r, -1) for x, y, L, r in ((.12, 1.36, .30, .05), (-.10, 1.38, .30, .05), (.17, 1.0, .18, .04), (-.15, .98, .16, .045))), None), "bone")
    for c in (M(.262, .77, .11), M(-.275, .77, -.13)): cr.add("Glow_MeltEyes", mesh.ball(c, .125 * um, 6, 3), eye(c, .125 * um), on="MeltHead")
    cr.add("MeltHead", mesh.rod(mwick - v(0, 0, .20), mwick + v(0, 0, .26), .052, .052, 4), dark); cr.add("Glow_Pool", mesh.ball(M(-.01, .16, .385), (.29 * um, .33 * um, .05 * um), 8, 3, Rm @ rot(0, -17, 0)), ("glow", dict(hot="#ffcf52", mid="#ff9414", cool="#ff5c08")), on="MeltHead")
    w = rig.at("Glow_MeltFlame"); cr.add("Glow_MeltFlame", flame(w, .80, .175), fl(w, .80), ball=False)
    cr.add("MeltHead", sum((drop(lo(*p_), L, r) for p_, L, r in (((-.30, .62, -.08), 1.12, .085), ((-.17, 1.05, .06), .74, .075), ((.26, .75, -.12), .60, .075), ((-.60, .17, -.06), 1.0, .09))), None), gold2, crease=75)
    run = lambda p_, L, r, n=4: mesh.lathe(M(*p_), M(*p_) + (0, .22 * L, -L), [(0, r * 1.3), (.30, r * .62), (.66, r * .55), (.88, r), (1, 0)], n)
    cr.add("MeltJaw", run((.01, 1.38, -.60), .50, .072) + run((-.13, .98, -.52), .46, .056), gold2, crease=80)              # wax running off the chin and over the lip

    # ------------------------------------------------------------ legs: dipped tapers
    for s, n in ((1, "Right"), (-1, "Left")):
        for e in ("Front", "Hind"):
            up, lw, pw = (rig.at(n + e + k) for k in ("Upper", "Lower", "Paw")); gold = n == "Left" and e == "Front"; k = 1.25 if gold else 1.0; f = lambda P, a=up, b=lw, k=k, e=e: smin(capsule(P, a, b, (.31 if e == "Front" else .33) * k, .20 * k), ellipsoid(P, a + (b - a) * .38 + v(0, .05 if e == "Front" else -.10, 0), (.25 * k, .36 if e == "Hind" else .28, .60), frame(b - a)), .12)
            g = lambda P, a=lw, b=pw, k=k: smin(smin(capsule(P, a, b, .20 * k, .135 * k), ellipsoid(P, a + (b - a) * .12, (.235 * k, .25 * k, .20)), .08), ellipsoid(P, a + (b - a) * .80, (.185 * k, .185 * k, .12)), .06)
            fing = lambda P, N, c, z0=lw[2] - .62: step(.05, -.05, z0 + .34 * np.sin(np.arctan2(P[:, 1] - lw[1], P[:, 0] - lw[0]) * 3 + 1) - P[:, 2]); pt = honey if gold else ivory
            cr.add(n + e + "Upper", f, pt, tris=90 if e == "Front" else 110); cr.add(n + e + "Lower", g, blend(ivory, honey, fing) if gold else ivory, tris=84)
            part = n + e + "Paw"; cr.add(part, (lambda p, s=s: (lambda P: p(P * v(s, 1, 1))))(shapes.paw(rig, "Right%sPaw" % e, 1.0, 3)), ivory, tris=98); cr.add(part, (shapes.claws(rig, "Right%sPaw" % e, 1.0, 3)) if s > 0 else shapes.claws(rig, "Right%sPaw" % e, 1.0, 3).flip(), "claw")

    # ------------------------------------------------------------ tail: a taper that wilted in the heat
    a = rig.at("Tail"); pts = [a + v(*q) for q in ((0, .15, -.05), (0, -.55, .28), (0, -1.10, .28), (0, -1.48, -.15), (0, -1.55, -.80))]; cr.add("Tail", lambda P: curve(P, pts, [.19, .165, .145, .125, .10], 3, .03), ivory, tris=110); cr.add("Tail", mesh.sweep([pts[-1] + v(0, 0, .05), pts[-1] + v(0, .02, -.22), pts[-1] + v(0, .12, -.36)], .03, n=3), dark)
    return cr
