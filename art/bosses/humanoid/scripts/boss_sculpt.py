"""Ottokar the Unbroken: a carnival giant on the 15 R15 part names, sculpted in Blender axes (+Z up, facing +Y, studs)."""
import os, sys
Z_ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "zombies", "scripts"))
if Z_ not in sys.path: sys.path.insert(0, Z_)
from creature import *
from zanatomy import HeadShape, mir

SPAN = ((-4.6, -6.0, -.5), (4.6, 4.0, 12.6))
J = dict(root=(0, 0, 4.25), waist=(0, 0, 4.80), neck=(0, .40, 8.78), shoulder=(2.08, .02, 8.35), elbow=(2.68, -.05, 5.95), wrist=(2.74, .12, 3.80), hip=(.98, 0, 3.95), knee=(1.10, .10, 2.25), ankle=(1.12, -.05, .75))
SKIN = dict(base="#75796a", dark="#3b4039", bruise="#66434a", blotch="#98967e")
RED, CREAM, GOLD, TIGHT, LEATH, BRASS, IRON, TEAL = "#8a332b", "#b3a481", "#8a6a34", "#3a3f4d", "#38281d", "#a5803a", "#514740", "#3d8078"


def boss_joints():
    q = lambda name, parent, part, p, x, y, z: dict(name=name, parent=parent, part=part, pos=[round(float(a), 4) for a in crig.b2r(p)], limits=dict(x=x, y=y, z=z))
    out = [q("Root", None, "LowerTorso", J["root"], (-60, 95), (-180, 180), (-60, 60)), q("Waist", "Root", "UpperTorso", J["waist"], (-38, 30), (-40, 40), (-20, 20)), q("Neck", "Waist", "Head", J["neck"], (-30, 28), (-45, 45), (-20, 20))]
    for s, n in ((-1, "Left"), (1, "Right")):
        m = lambda k: np.array(J[k]) * np.array([s, 1, 1])
        out += [q(n + "Shoulder", "Waist", n + "UpperArm", m("shoulder"), (-60, 200), (-60, 60), (-25, 100) if s > 0 else (-100, 25)), q(n + "Elbow", n + "Shoulder", n + "LowerArm", m("elbow"), (-3, 115), (-30, 30), (-8, 8)),
                q(n + "Wrist", n + "Elbow", n + "Hand", m("wrist"), (-60, 65), (-40, 40), (-30, 30)), q(n + "Hip", "Root", n + "UpperLeg", m("hip"), (-50, 95), (-30, 30), (-30, 35) if s > 0 else (-35, 30)),
                q(n + "Knee", n + "Hip", n + "LowerLeg", m("knee"), (-120, 3), (-5, 5), (-5, 5)), q(n + "Ankle", n + "Knee", n + "Foot", m("ankle"), (-50, 75), (-25, 25), (-25, 25))]
    return out


def lay(name, f, paint, lit=0):
    l = Layer(name, f, paint); l.lit = lit; return l


def big(paint, k=2.1):
    """Same material, pattern enlarged for a creature this size."""
    return lambda P, N, c: paint(P / k, N, c)


def hide(seed, extra=None, vein=.55):
    vein *= .6
    base_ = big(skin(seed=seed, vein=vein, **SKIN, extra=(lambda P, N, c, col: extra(P * 2.1, N, c, col)) if extra else None))
    return lambda P, N, c: mix(base_(P, N, c), hexrgb("#2c2723")[None], (.70 * step(.50, .74, fbm(P, .75, seed + 40, 4)) + .35 * c["cav"])[:, None] * .8)


def metal(seed=0, base=IRON, wear=.55, rust=.7):
    def paint(P, N, c):
        col = np.repeat(hexrgb(base)[None], len(P), 0) * (.75 + .5 * fbm(P, 1.7, seed, 3))[:, None]; col = stains(P, col, "#7d4526", 1.6, seed + 4, .50, .66, rust); col = stains(P, col, "#211c1b", 2.7, seed + 9, .52, .68, .7)
        return mix(col, hexrgb("#a0958a")[None], wear * c["edge"])
    return paint


def scrape(P, col, seed, base, amt=.8, lo=.56, hi=.66, freq=1.5):
    """Chipped paint showing metal or wood underneath."""
    return mix(col, hexrgb(base)[None] * (.7 + .6 * noise(P, 5, seed))[:, None], step(lo, hi, fbm(P, freq, seed + 1, 4)) * amt)


def boss():
    parts = {}
    def add(name, groups, on=None, role="body", uv=1.0, weak=False, note=""): parts[name] = Piece(name, groups, on, role, uv, 2.2, weak, note, SPAN)

    # ================================================================ upper torso
    FC = v(0, 1.42, 6.75)                                          # furnace mouth
    def body0(P):
        d = ellipsoid(P, (0, .18, 5.85), (1.78, 1.46, 1.55)); d = smin(d, ellipsoid(P, (0, -.05, 7.55), (2.12, 1.42, 1.65)), .35); d = smin(d, ellipsoid(P, (0, -.62, 8.95), (1.70, 1.05, .98)), .35)
        for sx in (-1, 1):
            d = smin(d, ellipsoid(P, (sx * 1.72, -.05, 8.45), (1.02, 1.00, .92)), .25); d = smin(d, ellipsoid(P, (sx * .92, 1.02, 7.98), (.98, .58, .70), rot(0, sx * -10, 0)), .13)      # shoulder, slab chest
            d = smin(d, ellipsoid(P, (sx * 1.66, -.45, 7.05), (.70, .92, 1.35), rot(0, sx * -8, 0)), .18); d = smin(d, chain(P, [(sx * 1.55, .10, 9.10), (sx * .75, .15, 9.55), (sx * .45, .45, 9.25)], [.42, .50, .42], .1), .15)
            for i in range(4): d = d + .05 * np.exp(-((P[:, 2] - 6.95 + .36 * i + .30 * (sx * P[:, 0] - 1.3)) / .10) ** 2) * step(1.2, 1.6, sx * P[:, 0]) * step(.2, .6, P[:, 1])
        d = d + .07 * np.exp(-(P[:, 0] / .13) ** 2) * step(7.2, 7.6, P[:, 2]) * step(8.6, 8.3, P[:, 2]) * step(.6, 1.0, P[:, 1])
        d = d + .06 * np.exp(-(P[:, 0] / .16) ** 2) * step(-.6, -1.0, P[:, 1]) * step(9.4, 9.0, P[:, 2])
        d = smax(d, 4.42 - P[:, 2], .25); return smin(d, ellipsoid(P, (0, 0, 4.85), (1.52, 1.18, .72)), .12)
    cav = lambda P: ellipsoid(P, FC, (.76, .80, .76)) + folds(P, 401, .06, (3, 3, 3))
    lip = lambda P: smax(np.abs(ellipsoid(P, FC, (.98, 1.0, .98))) - .10, body0(P) - .16 + folds(P, 402, .06, (3, 3, 3)), .05)          # swollen, scorched rim
    segs = []
    for i, a in enumerate(np.radians((35, 78, 140, 205, 262, 318))): segs += grow_cracks(body0, FC + v(np.cos(a) * .95, .15, np.sin(a) * .95), (np.cos(a), .1, np.sin(a)), 4 if i % 2 else 5, .44, 410 + i, .5, .085, .55)
    segs += grow_cracks(body0, (1.35, -.9, 8.9), (.3, -.5, -1), 5, .45, 431, .5, .085) + grow_cracks(body0, (-.9, -1.45, 8.3), (-.2, -.4, -1), 5, .45, 433, .5, .085)
    cr = seg_sdf(segs)
    body = lambda P: sub(np.minimum(smin(body0(P), lip(P), .10), 9), cav(P), .05) + folds(P, 403, .035, (1.4, 1.4, 1.4)) + .06 * np.exp(-(np.maximum(cr(P), 0) / .09) ** 2)
    halo = lambda P: np.minimum(cr(P), np.maximum(cav(P) - .05, 0) * .6 + .02)

    def scars(P, N, c, col):
        out_ = col
        for (cx, cz), ang, L in (((1.05, 8.05), 25, .62), ((-1.1, 7.75), -35, .5)):
            a = np.radians(ang); x, z = P[:, 0] - cx, P[:, 2] - cz; u, w = x * np.cos(a) + z * np.sin(a), -x * np.sin(a) + z * np.cos(a); on = (np.abs(u) < L) * (P[:, 1] > .4)
            st = step(.05, .02, np.abs(((u * 4.2) % 1 - .5) / 4.2)) * step(.16, .12, np.abs(w)); out_ = mix(out_, hexrgb("#33201f")[None], np.clip(step(.045, .018, np.abs(w)) + st, 0, 1) * on * .85)
        return out_

    def cut(P):
        """>0 = no canvas: torn singlet with one strap over the right shoulder."""
        x, y, z = P[:, 0], P[:, 1], P[:, 2]; top = 7.15 + .75 * step(-.3, 1.4, x) + .10 * np.sin(x * 7) + .08 * np.sin(x * 17); strap = np.maximum(np.abs(x - 1.18 + .10 * (z - 8)) - .30, 6.5 - z)
        return np.maximum(np.minimum(z - np.where(y > 0, top, 7.6 + .1 * np.sin(x * 9)), strap), 1.22 + .12 * np.sin(np.arctan2(z - FC[2], x) * 9) - length((P - FC) * v(1, .5, 1)))
    rips = lambda P: np.minimum(ellipsoid(P, (-1.35, .9, 5.7), (.42, .8, .20), rot(0, 32, 0)), ellipsoid(P, (.75, -1.3, 6.3), (.30, .7, .55), rot(0, -20, 0))) + folds(P, 404, .14, (4, 4, 4))
    singlet = lambda P: sub(smax(body0(P) - .075 + folds(P, 405, .05, (1.5, 1.5, 2.8)), cut(P), .04), rips(P), .02)

    def stripes(P, N, col):
        P = P * 2.1; a = np.arctan2(P[:, 0], P[:, 1] + .2); s = ((a * 3.0 + .06 * np.sin(P[:, 2] * 2)) % 1); red = step(.46, .5, s) * step(1.0, .96, s); return mix(col, hexrgb(RED)[None], red)
    harness = lambda P: np.min([smax(smax(body0(P) - .16, np.abs((P - v(0, 0, 7.6)) @ unit(np.array([v(sx * .72, 0, .70)]))[0]) - .17, .03), P[:, 1] + .15, .03) for sx in (-1, 1)] + [smax(np.abs(length((P - v(0, -1.55, 7.6))[:, [0, 2]]) - .30) - .08, np.abs(P[:, 1] + 1.52) - .12, .03)], 0)
    add("UpperTorso", [Group("m", [lay("skin", body, ember_halo(halo, hide(421, scars), .30)), lay("singlet", singlet, big(cloth(CREAM, 422, pattern=stripes, stain="#33251a", stain_amt=.8, mould=.35))), lay("harness", harness, big(flat(LEATH, 423, grime="#5d4c3a")))], 2080, .066,
                             focus=lambda P: step(1.9, 1.0, length(P - FC)))], uv=1.1)
    add("Glow_BodyCracks", [Group("m", [glow_layer("glow", lambda P: smax(cr(P), np.maximum(body0(P) - .02, 1.02 - length(P - FC)), .02), 5, lambda P, N, c: ember(P / 2, N, c, 5))], 300, .045, 60)], "UpperTorso", "glow", .6)

    def heart(P):
        q = P - FC - v(0, -.28, 0); d = ellipsoid(q, (0, 0, 0), (.62, .46, .62)); return d + .10 * np.abs(np.sin(3.2 * q[:, 0] + 4 * noise(P, 1.4, 6))) * .6 + folds(P, 406, .10, (2.6, 2.6, 2.6))
    add("Glow_WeakSpot_Heart", [Group("m", [glow_layer("glow", heart, 9, lambda P, N, c: ember(P / 1.7, N, c, 9))], 190, .05, 50)], "UpperTorso", "glow", 1.2, True, "Furnace heart in the open sternum; shut in behind Armor_FurnaceGrate until that breaks")

    # ---- furnace grate: sunburst stove door with thick bars
    def grate(P):
        q = P - FC - v(0, .20, 0); x, z = q[:, 0], q[:, 2]; r = np.hypot(x, z); dish = q[:, 1] + .20 * (r / 1.1) ** 2; a = np.arctan2(z, x)
        ring = smax(np.abs(r - .98) - .19, np.abs(dish) - .13, .05); bars = smax(np.min([capsule(np.stack([x, dish, z], 1), (bx, 0, -.95), (bx, .02, .95), .085) for bx in (-.56, -.19, .19, .56)], 0), r - 1.0)
        rays = smax(smax(np.abs(((a / np.pi * 6) % 1) - .5) * r * np.pi / 6 - .11 * (1.62 - r) / .5, np.abs(dish + .03) - .08, .03), np.maximum(r - 1.52 + .10 * np.sin(a * 5 + 1), 1.05 - r), .03)
        hinge = np.min([capsule(q, (-1.12, -.10, h_), (-1.12, -.10, h_ + .36), .14) for h_ in (.30, -.66)] + [capsule(q, (1.05, .06, -.16), (1.05, .06, .20), .15)], 0); cross = smax(smax(np.abs(z + .02) - .10, np.abs(dish) - .10, .03), r - 1.0)
        return np.min([ring, bars, rays, hinge, cross], 0)

    def gratep(P, N, c):
        q = P - FC; r = np.hypot(q[:, 0], q[:, 2]); a = np.arctan2(q[:, 2], q[:, 0]); base = metal(440)(P, N, c); ray = np.where((np.floor(a / np.pi * 6).astype(int) % 2 == 0)[:, None], hexrgb(RED)[None], hexrgb(BRASS)[None]) * (.7 + .5 * noise(P, 2, 7))[:, None]
        col = np.where((r > 1.17)[:, None], scrape(P, ray, 441, IRON, .85), base); col = mix(col, hexrgb("#1b1412")[None], step(.80, .55, r) * .45); st = step(.055, .035, np.abs(((a / np.pi * 8) % 1) - .5) * r * np.pi / 8) * step(.05, .03, np.abs(r - .98)); return mix(col, hexrgb("#b0a493")[None], st * .8 + .3 * c["edge"])
    add("Armor_FurnaceGrate", [Group("m", [lay("grate", grate, gratep)], 780, .046, 48)], "UpperTorso", "armor", 1.15)

    # ================================================================ hips, belt
    def hips0(P):
        d = ellipsoid(P, (0, 0, 4.22), (1.62, 1.22, .78)); d = smin(d, ellipsoid(P, (0, 0, 4.78), (1.45, 1.12, .60)), .2)
        for sx in (-1, 1): d = smin(d, ellipsoid(P, (sx * .92, -.02, 3.95), (.95, 1.02, .72)), .12)
        return smax(d, P[:, 2] - 5.05, .15)
    spots = lambda P, N, col: (lambda a: mix(mix(col, hexrgb("#6d4a22")[None], step(.66, .72, a) * .6), hexrgb("#2a1a12")[None], step(.11, .07, np.abs(a - .66)) * step(.40, .5, noise(P, 7, 322)) * .9))(fbm(P, 4.2, 320, 1))
    gold = lambda s: big(cloth(GOLD, s, pattern=spots, stain="#33251a", stain_amt=.7, mould=.35))
    add("LowerTorso", [Group("m", [lay("trunk", lambda P: hips0(P) + folds(P, 451, .06, (1.4, 1.4, 2.4)) + creases(P, 3.9, .3, .03, 452, 14), gold(453))], 420, .07)])

    def belt(P):
        d0 = ellipsoid(P, (0, .02, 4.72), (1.74, 1.42, 1.9)); band = smax(np.abs(d0 - .03) - .11, np.abs(P[:, 2] - 4.72 - .05 * P[:, 0]) - .30, .04); q = P - v(0, 1.46, 4.74); r = np.hypot(q[:, 0] / 1.15, q[:, 2]); a = np.arctan2(q[:, 2], q[:, 0] / 1.15)
        pl = smax(np.abs(q[:, 1] + .22 * r * r) - .12, r - .62 - .05 * np.cos(8 * a), .05); star = smax(np.abs(q[:, 1] - .10 + .22 * r * r) - .07, r * (1 - .34 * np.cos(5 * (a - np.pi / 2))) - .30, .03)
        side = np.min([smax(ellipsoid(P, (sx * 1.02, 1.18, 4.74 + .05 * sx), (.34, .24, .30), rot(0, 0, sx * -28)), -9 + 0 * r, .02) for sx in (-1, 1)], 0); return np.min([band, pl, star, side], 0)

    def beltp(P, N, c):
        q = P - v(0, 1.46, 4.74); r = np.hypot(q[:, 0] / 1.15, q[:, 2]); a = np.arctan2(q[:, 2], q[:, 0] / 1.15); d0 = ellipsoid(P, (0, .02, 4.72), (1.74, 1.42, 1.9)); br = (r < .70) & (P[:, 1] > .9) | (d0 > .155) & (P[:, 1] > .5) & (np.abs(P[:, 0]) < 1.5) & (np.abs(P[:, 0]) > .7)
        brass = metal(461, BRASS, .8, .35)(P, N, c); brass = mix(brass, hexrgb(RED)[None], step(.36, .38, r) * step(.54, .52, r) * .7 * (np.abs(P[:, 0]) < .7)); brass = mix(brass, hexrgb("#e0c987")[None], step(.32, .28, r * (1 - .34 * np.cos(5 * (a - np.pi / 2)))) * .55); return np.where(br[:, None], brass, big(flat(LEATH, 462, grime="#5d4c3a"))(P, N, c))
    add("Armor_ChampionBelt", [Group("m", [lay("belt", belt, beltp)], 400, .046, 50, focus=lambda P: step(.6, 1.2, P[:, 1]))], "LowerTorso", "armor", 1.1)

    # ================================================================ arms
    SH, EL, WR = v(*J["shoulder"]), v(*J["elbow"]), v(*J["wrist"])
    for s, n in ((-1, "Left"), (1, "Right")):
        def ua(P, s=s):
            Q = mir(P, s); d = capsule(Q, SH, EL, .80, .60); d = smin(d, ellipsoid(Q, (2.32, 0, 8.12), (.92, 1.00, .98)), .14); d = smin(d, ellipsoid(Q, (2.52, .30, 7.02), (.66, .66, .78)), .12); return smin(d, ellipsoid(Q, (2.60, -.32, 7.12), (.66, .66, .92)), .12) + folds(P, 471 + s, .05, (1.4, 1.4, 1.4))
        ls = [lay("skin", ua, hide(472 + s, vein=1.0))]
        if s > 0: ls.append(lay("band", lambda P: smax(ua(P, 1) - .09, np.abs((P - v(2.52, 0, 7.15)) @ v(.2, 0, .98)) - .13, .03), big(flat(LEATH, 474))))
        add(n + "UpperArm", [Group("m", ls, 470, .064)])

        def fa(P, s=s):
            Q = mir(P, s); d = chain(Q, [EL, (2.72, .02, 5.15), (2.76, .06, 4.45), WR], [.62, .92, .78, .52], .12); return smin(d, ellipsoid(Q, (2.72, -.48, 5.45), (.52, .50, .80)), .12) + folds(P, 475 + s, .045, (1.4, 1.4, 1.4))
        if s > 0:                                                                    # leather bracer with brass studs
            br = lambda P: smax(chain(P, [(2.72, .02, 5.15), (2.74, .06, 4.45), WR], [1.03, .89, .66], .12), np.abs(P[:, 2] - 4.52 + .06 * np.sin(4 * P[:, 0])) - .50, .04)

            def brp(P, N, c):
                col = big(flat(LEATH, 477, .35, 6, .8, "#5d4c3a", .4))(P, N, c); r = np.minimum(np.abs(P[:, 2] - 4.14), np.abs(P[:, 2] - 4.88)); a = np.arctan2(P[:, 1] - .06, P[:, 0] - 2.74); st = length(np.stack([((a * 1.6) % .5 - .25) * 1.2, P[:, 2] - 4.52], 1)); return mix(mix(col, col * .45, step(.05, .02, r)), hexrgb(BRASS)[None], step(.13, .10, st))
            add("RightLowerArm", [Group("m", [lay("skin", fa, hide(478, vein=1.0)), lay("bracer", br, brp)], 520, .062)])
        else:                                                                        # burst shackle and dangling chain
            CH = [(-2.74, .94, 3.86), (-2.74, 1.01, 3.48), (-2.72, .98, 3.10)]
            sh = lambda P: np.minimum(smax(np.abs(chain(P, [(-2.74, .06, 4.45), tuple(WR * v(-1, 1, 1))], [.92, .68], .1)) - .09, np.abs(P[:, 2] - 4.12) - .22, .03), torus(P, (-2.74, .80, 4.08), .17, .06, rot(0, 90, 0)))
            add("LeftLowerArm", [Group("m", [lay("skin", fa, hide(479, vein=1.0)), lay("shackle", sh, metal(480))], 500, .062), shells("chain", hang(CH, .25, .16, .062, nu=8, nv=4), lay("iron", links_sdf(CH, .25, .16, .06), metal(481)))])

    # hands: huge, square knuckled.  right = fist round the pole, left = half-open claw
    GRIP, PD = v(2.78, .30, 3.08), unit(np.array([v(0, -.940, -.342)]))[0]              # pole through the fist, running back and down
    PN = v(0, -.342, .940)                                                             # swing direction at the rest pose
    def fist(P):
        d = capsule(P, WR, GRIP + v(0, -.10, .34), .46, .50); d = smin(d, box(P, GRIP + v(.02, -.16, .20), (.36, .44, .34), .26, rot(-40, 0, 0)), .12); fr = []
        for i, t in enumerate((-.45, -.15, .15, .44)):                                    # four fingers wrap from the outside
            b = GRIP - PD * t * 1.12; k = 1 - .06 * abs(i - 1); p0, p1, p2, p3 = b + v(.44, 0, 0) + PN * .22, b + v(.40, 0, 0) - PN * .26, b + v(-.02, 0, 0) - PN * .46, b + v(-.36, 0, 0) - PN * .22
            fr.append(chain(P, [p0, p1, p2, p3], [.21 * k, .20 * k, .185 * k, .16 * k], .04))
        th = chain(P, [GRIP + v(-.30, .05, .42), GRIP + v(-.48, .30, .20), GRIP + v(-.42, .52, -.08)], [.22, .20, .16], .05); return smin(smin(d, np.min(fr, 0), .05), th, .05) + folds(P, 485, .03, (2, 2, 2))
    add("RightHand", [Group("m", [lay("hand", fist, hide(486, lambda P, N, c, col: mix(col, hexrgb("#5a4a40")[None], .35 * step(3.4, 2.7, P[:, 2]))))], 610, .048)], uv=1.1)

    def claw(P):
        Q = mir(P, -1); C = v(2.76, .22, 3.05); d = capsule(Q, WR, C + v(0, 0, .15), .46, .46); d = smin(d, box(Q, C, (.30, .46, .36), .26, rot(-12, 0, 0)), .12); fr = []
        for i, y in enumerate((-.38, -.12, .15, .41)):
            k = (.88, 1, 1, .92)[i]; a = C + v(.02, y, -.26); b = a + v(.16, .10 + .12 * y, -.42 * k); e = b + v(-.08, .12, -.36 * k); g = e + v(-.24, .06, -.16 * k); fr.append(chain(Q, [a, b, e, g], [.20, .18, .165, .11], .04))
        th = chain(Q, [C + v(-.16, .36, .10), C + v(-.40, .62, -.18), C + v(-.46, .74, -.50)], [.22, .18, .12], .05); return smin(smin(d, np.min(fr, 0), .06), th, .06) + folds(P, 487, .03, (2, 2, 2))
    add("LeftHand", [Group("m", [lay("hand", claw, hide(488, lambda P, N, c, col: mix(col, hexrgb("#3a2e2a")[None], .7 * step(2.35, 2.05, P[:, 2]))))], 610, .048)], uv=1.1)

    # ================================================================ legs (right leg is the mirror of the left)
    HI, KN, AN = v(*J["hip"]), v(*J["knee"]), v(*J["ankle"])
    for s, n in ((-1, "Left"), (1, "Right")):
        def th(P, s=s):
            Q = mir(P, s); d = capsule(Q, HI, KN, .92, .66); d = smin(d, ellipsoid(Q, (1.08, .20, 3.15), (.80, .80, .95)), .12); return smin(d, sphere(Q, KN, .70), .06) + folds(P, 491, .05, (1.4, 1.4, 1.8)) + creases(P, 2.35, .25, .03, 492, 15)
        trunk = lambda P, s=s, th=th: smax(th(P, s) - .085 + folds(P, 493, .06, (1.6, 1.6, 1.6)), ragged(P / 2.1, (1.02 * s / 2.1, 0), 1.60, .15, 9, 17) * 2.1 - P[:, 2], .03)
        tightp = lambda P, N, col: mix(col, col * .6, step(-.1, .1, np.sin(np.arctan2(P[:, 1], np.abs(P[:, 0]) - .5) * 9)) * .7)
        add(n + "UpperLeg", [Group("m", [lay("tights", th, big(cloth(TIGHT, 494, pattern=tightp, stain="#241a16", stain_amt=.6))), lay("trunk", trunk, gold(495))], 400, .066)])

        def cf(P, s=s):
            Q = mir(P, s); d = chain(Q, [KN, (1.12, -.06, 1.65), (1.12, -.05, 1.05), AN], [.68, .70, .58, .50], .1); return d + folds(P, 496, .05, (1.4, 1.4, 1.8)) + creases(P, 2.1, .2, .03, 497, 15)
        shaft = lambda P, cf=cf, s=s: smax(cf(P, s) - .10 + folds(P, 498, .03, (2, 2, 2)), np.abs(P[:, 2] - 1.12) - .52 - .05 * np.sin(P[:, 0] * 7), .04)
        irons = lambda P, cf=cf, s=s: np.min([smax(np.abs(cf(P, s) - .12) - .075, np.abs(P[:, 2] - z) - .09, .02) for z in (.86, 1.42)], 0)
        add(n + "LowerLeg", [Group("m", [lay("tights", cf, big(cloth(TIGHT, 499, pattern=tightp, stain="#241a16", stain_amt=.6))), lay("shaft", shaft, big(flat(LEATH, 500, grime="#6b5a44", grime_amt=.4))), lay("irons", irons, metal(501))], 430, .062)])

        def ft(P, s=s):
            Q = mir(P, s); d = capsule(Q, AN, (1.13, .02, .48), .58, .58); d = smin(d, ellipsoid(Q, (1.16, .52, .42), (.64, 1.00, .46)), .15); d = smin(d, ellipsoid(Q, (1.20, 1.02, .36), (.60, .56, .40)), .08); d = smin(d, sphere(Q, (1.12, -.38, .40), .48), .12); return smax(smax(d, .02 - P[:, 2], .03) + folds(P, 502, .03, (2, 2, 2)), .003 - P[:, 2])
        cap = lambda P, ft=ft, s=s: smax(smax(ft(P, s) - .06, 1.02 + .3 * (P[:, 2] - .3) - P[:, 1], .03), .003 - P[:, 2]); sole = lambda P, ft=ft, s=s: smax(ft(P, s) - .07, P[:, 2] - .20, .03)
        add(n + "Foot", [Group("m", [lay("boot", ft, big(flat(LEATH, 503, grime="#6b5a44", grime_amt=.45))), lay("cap", cap, metal(504)), lay("sole", lambda P, f=sole: smax(f(P), .003 - P[:, 2]), big(flat("#1f1a16", 61, grime="#54473a")))], 330, .054)])

    # ================================================================ head: tiny, sunk between the shoulders
    HP, HK, C0 = v(0, .80, 9.86), 1.52, v(0, .05, 4.53); src = lambda P: (P - HP) / HK + C0
    H = HeadShape(C=tuple(C0), tilt=(-6, 6, 0), cran=(.39, .45, .34), face=(.38, .38, .42), jaw_w=1.42, jaw_z=-.53, chin=.16, hollow=.6, cheek=.10, brow=1.3, brow_in=.055, brow_out=.135, mouth=([(-.19, .45, -.33), (0, .48, -.365), (.19, .45, -.33)], [.06, .09, .07]),
                  nose="snub", eye_r=(.095, .095), eye_z=(.035, .035), lid=(24, 24), ears=(1, .35), seed=511, wrinkle=.6)
    up = lambda f: (lambda P: HK * f(src(P)))
    pt = lambda p: (lambda P, N, c: p(src(P), N, c))
    hw = lambda q: (H.world(q) - C0) * HK + HP

    def tache(P):
        h = H.h(P); d = None
        for sx, pts in ((-1, [(-.46, .44, -.12), (-.66, .34, .08), (-.62, .28, .28), (-.50, .30, .30)]), (1, [(.44, .46, -.26), (.60, .38, -.46), (.66, .32, -.72)])):         # one side waxed into a curl, one side sagging
            e = chain(h, [(sx * .015, .570, -.170), (sx * .20, .555, -.190)] + pts, [.055, .085, .075, .055, .038, .022][:2 + len(pts)], .03); d = e if d is None else smin(d, e, .02)
        return d + .006 * np.sin(h[:, 0] * 45 - np.abs(h[:, 0]) * 25 + h[:, 2] * 42)
    brows = lambda h: np.min([length((h - e - v(sx * .02, .06, .165)) / v(.20, .20, .105)) for sx, e in zip((-1, 1), H.eyes)], 0)
    more0 = lambda P, N, c, col, h: mix(col, hexrgb("#33211f")[None], np.clip(step(.022, .008, np.abs(h[:, 0] + .16 - .3 * (h[:, 2] - .3))) + step(.018, .006, np.abs(((h[:, 2] * 9) % 1 - .5) / 9)) * step(.09, .07, np.abs(h[:, 0] + .16 - .3 * (h[:, 2] - .3))), 0, 1) * (h[:, 2] > .20) * (h[:, 1] > -.1) * .8)
    more = lambda P, N, c, col, h: mix(more0(P, N, c, col, h), hexrgb("#2f211a")[None] * (.75 + .6 * noise(h * np.array([60, 14, 26], F), 1, 5))[:, None], step(1.12, .86, brows(h) + .22 * (noise(h * np.array([46, 10, 20], F), 1, 9) - .5)) * .93)
    ups = [(x, .465 - 1.0 * x * x, -.265, .062, .066, 0) for x in (-.13, -.045, .045, .13)]; los = [(x, .475 - .9 * x * x, -.41 + .1 * abs(x), l, w, le) for x, l, w, le in ((-.165, .19, .075, -.015), (-.06, .075, .066, 0), (.05, .070, .066, 0), (.155, .165, .075, .015))]
    T_ = H.teeth(ups, los, col="#b9a673"); Vt, Tt = T_.mesh; lt = T_.layers[0]; teeth = Shells("teeth", lay("teeth", up(lt.f), pt(lt.paint), .5), (Vt - C0) * HK + HP, Tt)
    neckf = lambda P: capsule(P, (0, .42, 8.85), (0, .70, 9.75), .74, .66)
    add("Head", [Group("skull", [lay("skin", lambda P: smin(up(H.skin)(P), neckf(P), .10), pt(skin(seed=512, extra=H.paint_extra(stub=.5, more=more), **SKIN)))], 1180, .034, focus=lambda P: step(.6, 1.3, P[:, 1])), Group("tache", [lay("tache", up(tache), big(flat("#2a1e18", 3, .4, 9, .9)))], 230, .030, 50), teeth], uv=1.9)
    eyes = lambda P: np.min([sphere(P, hw(e), .150) for e in H.eyes], 0)
    add("Glow_Eyes", [Group("m", [glow_layer("glow", eyes, 7, lambda P, N, c: mix(np.repeat(hexrgb("#ff9a2e")[None], len(P), 0), hexrgb("#fff0b0")[None], step(.05, .11, np.min([length((P - hw(e) - v(0, .10, 0))) for e in H.eyes], 0) * -1 + .16)))], 72, .026, 80)], "Head", "glow", 1.1)

    # iron crown with a riveted half-mask over the right side of the face
    def crown(P):
        h = H.h(src(P)); sk = up(H.skin)(P) / HK; a = np.arctan2(h[:, 0], h[:, 1] + .10); z = h[:, 2] - .30 - .10 * h[:, 0]
        saw = np.abs(((a / (2 * np.pi) * 8) % 1) * 2 - 1); band = smax(smax(np.abs(sk - .035) - .030, np.abs(z) - .075, .01), .0 - h[:, 2] * 0 - 1, .01)
        rr = np.hypot(h[:, 0] / .43, (h[:, 1] + .10) / .49); spikes = smax(smax(np.abs(rr - 1.06 - .22 * np.clip(z, 0, .4)) * .45 - .026, .0 - z, .01), z - .05 - .30 * (1 - saw) * (1 - .55 * ((np.floor(a / (2 * np.pi) * 8) % 4) == 1)), .01)
        eye = ellipsoid(h, H.eyes[1] + v(0, .10, 0), (.105, .30, .080)); m = smax(np.abs(sk - .040) - .028, np.maximum(np.maximum(.035 + .03 * np.sin(h[:, 2] * 22) - h[:, 0], -.20 + .10 * h[:, 0] - h[:, 2]), np.maximum(h[:, 2] - .32, -.05 - h[:, 1])), .012)
        return HK * np.min([band, spikes, sub(m, eye, .012)], 0)

    def crownp(P, N, c):
        h = H.h(src(P)); z = h[:, 2] - .30 - .10 * h[:, 0]; col = np.where((z > -.085)[:, None], metal(521, BRASS, .7, .5)(P, N, c), metal(522)(P, N, c)); st = np.min([length(h[:, [0, 2]] - v(x, zz)[:2]) for x, zz in ((.09, .19), (.09, .06), (.10, -.10), (.30, -.13), (.40, .12))], 0)
        return mix(col, hexrgb("#b3a897")[None], step(.026, .018, st) * (h[:, 1] > 0) * .8)
    add("Armor_CrownMask", [Group("m", [lay("iron", crown, crownp)], 460, .030, 48)], "Head", "armor", 1.5)

    # ================================================================ bumper-car pauldron on the left shoulder
    BC, BR = v(-2.42, .0, 8.42), rot(0, -24, 0)
    def pauld(P):
        q = local(P, BC, BR); e = ellipsoid(q, (0, 0, 0), (1.20, 1.34, 1.16)); shell = smax(np.abs(e) - .075, .02 - q[:, 2] + .16 * np.abs(q[:, 1]) ** 2 * .3, .04); shell = sub(shell, ellipsoid(q, (.2, -.95, .75), (.40, .34, .30)) + folds(P, 531, .12, (3, 3, 3)), .03)
        a = np.arctan2(q[:, 1] / 1.34, q[:, 0] / 1.2); r = np.sqrt((q[:, 0] / 1.2) ** 2 + (q[:, 1] / 1.34) ** 2) - 1.03; bump = np.sqrt((r * 1.24) ** 2 + (q[:, 2] - .02 - .05 * q[:, 1] ** 2) ** 2) - .20 - .022 * np.cos(a * 14)
        fin = smax(np.abs(q[:, 0] + .10) - .07, smax(ellipsoid(q, (0, -.10, .72), (9, .95, .82)), -.3 - q[:, 2]), .03)
        lampc = [cyl(q, (-.34, .84, .62), (-.34, 1.34, .62), .30, .05), smax(torus(q, (-.34, 1.34, .62), .28, .07, rot(90, 0, 0)), -9 + 0 * e)]; return np.min([shell, bump, fin] + lampc, 0)

    def pauldp(P, N, c):
        q = local(P, BC, BR); r = np.sqrt((q[:, 0] / 1.2) ** 2 + (q[:, 1] / 1.34) ** 2); rub = (r > .84) & (q[:, 2] < .30 + .05 * q[:, 1] ** 2); lampm = length((q - v(-.34, 1.1, .62))[:, [0, 2]]) < .38
        col = np.repeat(hexrgb(TEAL)[None], len(P), 0) * (.75 + .45 * fbm(P, 1.4, 532, 3))[:, None]; b = np.abs(q[:, 0] - .42) < .13; b |= np.abs(q[:, 0] - .72) < .06; col = np.where(b[:, None], hexrgb(CREAM)[None] * (.8 + .3 * noise(P, 2, 5))[:, None], col); col = np.where((np.abs(q[:, 0] + .10) < .085)[:, None] & (q[:, 2] > .8)[:, None], hexrgb(RED)[None], col)
        col = scrape(P, col, 533, "#5a4a40", .9, .55, .62); col = np.where((lampm & (q[:, 1] > .8))[:, None], metal(534, "#8c8478", .8, .4)(P, N, c), col); col = np.where(rub[:, None], hexrgb("#2b2728")[None] * (.8 + .5 * noise(P, 3, 6))[:, None], col); return mix(col, np.minimum(col * 1.5 + .06, 1), .6 * c["edge"])
    add("Armor_BumperPauldron", [Group("m", [lay("car", pauld, pauldp)], 780, .052, 48)], "LeftUpperArm", "armor", 1.1)
    add("Glow_Headlight", [Group("m", [glow_layer("glow", lambda P: ellipsoid(local(P, BC, BR), (-.34, 1.32, .62), (.25, .14, .25)), 8, lambda P, N, c: mix(np.repeat(hexrgb("#ffcf70")[None], len(P), 0), hexrgb("#fff6d8")[None], step(.22, .05, length((local(P, BC, BR) - v(-.34, 1.4, .62))[:, [0, 2]]))))], 60, .032, 70)], "LeftUpperArm", "glow", .9)

    # ================================================================ weapon: broken carousel horse on its twisted brass pole
    HW = 1.34; HO = GRIP + PD * 3.35 + PN * .74; XX = v(1, 0, 0); FR = np.stack([XX, PN, -PD], 1).astype(F)             # horse frame: x right, y = nose = strike direction, z = up its pole (towards the fist)
    hq = lambda P: local(P, HO, FR) / HW                                                              # horse-local units
    def pole(P):
        q = hq(P) + v(0, .552, 0); t = q[:, 2]; a = np.arctan2(q[:, 1], q[:, 0]); r = np.hypot(q[:, 0], q[:, 1]); bent = r
        d = (bent - .120 - .028 * np.cos(2 * a + t * 5.0)) * .8; d = smax(d, np.maximum(-1.05 - t, t - 3.42), .03); return HW * np.min([d, sphere(q, (0, 0, 3.52), .26), smax(r - .23, np.abs(t - 3.28) - .06, .02), smax(r - .28, np.abs(t - .80) - .09, .02), smax(r - .25, np.abs(t + .82) - .09, .02)], 0)

    def horse(P):
        q = hq(P); d = ellipsoid(q, (0, -.05, 0), (.56, 1.02, .58)); d = smin(d, ellipsoid(q, (0, .62, .04), (.52, .56, .62)), .18); d = smin(d, ellipsoid(q, (0, -.78, .05), (.55, .58, .60)), .18)
        d = smin(d, chain(q, [(0, .76, .22), (0, 1.14, .66), (0, 1.40, 1.04)], [.46, .35, .27], .1), .12); d = smin(d, chain(q, [(0, 1.42, 1.06), (0, 1.80, .78), (0, 2.20, .42)], [.28, .215, .165], .08), .06); d = smin(d, ellipsoid(q, (0, 2.27, .37), (.185, .15, .17)), .05); d = smin(d, chain(q, [(0, 1.62, .70), (0, 2.08, .30)], [.16, .10]), .05); d = sub(d, chain(q, [(0, 2.44, .26), (0, 2.02, .44)], [.05, .035]), .02)
        for sx in (-1, 1): d = sub(d, sphere(q, (sx * .10, 2.40, .42), .05), .015)
        for sx in (-1, 1):
            d = smin(d, chain(q, [(sx * .15, 1.34, 1.24), (sx * .20, 1.32, 1.46), (sx * .19, 1.38, 1.66)], [.10, .085, .025]), .03); d = smin(d, ellipsoid(q, (sx * .18, 1.62, .98), (.07, .13, .08)), .04)
        d = smin(d, chain(q, [(-.30, .74, -.32), (-.32, 1.36, -.50), (-.32, 1.22, -1.06)], [.25, .17, .13], .04), .06); d = smin(d, chain(q, [(.30, .72, -.32), (.32, 1.02, -.52)], [.23, .17], .04), .06)            # one tucked foreleg, one snapped stump
        d = smin(d, chain(q, [(-.30, -.92, -.30), (-.34, -1.10, -.72), (-.34, -.86, -1.02)], [.27, .16, .12], .04), .06); d = smin(d, chain(q, [(.30, -.92, -.30), (.33, -1.18, -.70), (.33, -1.42, -1.00)], [.27, .16, .12], .04), .06)
        return HW * sub(d, ellipsoid(q, (.46, .22, .36), (.24, .34, .26)) + folds(P, 541, .14, (4, 4, 4)), .02)
    mane = lambda P: HW * np.minimum(smax(np.abs(hq(P)[:, 0] + .05 * np.sin(hq(P)[:, 1] * 9)) - .15, chain(hq(P), [(0, .42, .60), (0, .78, .96), (0, 1.06, 1.30), (0, 1.34, 1.44), (0, 1.62, 1.20)], [.24, .27, .26, .22, .11], .05) + .045 * np.sin(hq(P)[:, 1] * 13 - hq(P)[:, 2] * 8), .06), chain(hq(P), [(0, -1.32, .28), (0, -1.66, .22), (0, -1.80, -.16), (0, -1.70, -.46)], [.14, .19, .15, .05], .05))
    saddle = lambda P: smax(horse(P) - .075, HW * np.maximum(np.abs(hq(P)[:, 1] + .30) - .46 + .06 * np.cos(hq(P)[:, 2] * 7), -.22 - hq(P)[:, 2]), .03)
    bandsf = lambda P: np.min([smax(np.abs(horse(P) - .07) - .06, HW * (np.abs(hq(P)[:, 1] - y) - .10), .02) for y in (.62, -1.00)] + [smax(np.abs(horse(P) - .06) - .055, HW * (np.abs((hq(P) - v(0, 1.86, .66)) @ v(0, .80, -.60)) - .085), .02)], 0)
    
    def horsep(P, N, c):
        q = hq(P); col = np.repeat(hexrgb("#c3b796")[None], len(P), 0) * (.75 + .4 * fbm(P, 1.6, 542, 3))[:, None]; dap = step(.62, .70, noise(P, 3.4, 543)) * (q[:, 1] < .4); col = mix(col, hexrgb("#8f8a7c")[None], dap * .5); col = mix(col, hexrgb("#7a4a40")[None], step(2.18, 2.34, q[:, 1]) * .6)
        col = mix(col, hexrgb("#211714")[None], np.max([step(.115, .085, length((q - v(sx * .20, 1.66, .96)) / v(1.6, 1, .8))) for sx in (-1, 1)], 0)); col = mix(col, hexrgb("#30211a")[None], step(-.90, -.98, q[:, 2]) * .85); col = scrape(P, col, 544, "#6a4c34", .9, .55, .60, 1.7); ck = ridge(P, 1.1, 545, 2); return mix(stains(P, col, "#3a2a1e", 1.2, 546, .55, .72, .6), hexrgb("#241812")[None], step(.94, .98, ck) * .8)

    def saddlep(P, N, c):
        q = hq(P); col = np.repeat(hexrgb(TEAL)[None], len(P), 0) * (.75 + .45 * fbm(P, 1.5, 547, 3))[:, None]; e = np.abs(q[:, 1] + .30); col = np.where((e > .33)[:, None], hexrgb(BRASS)[None], col); col = np.where(((np.abs(((q[:, 2] * 3) % 1) - .5) + e * 1.6) < .34)[:, None], hexrgb(RED)[None], col); return mix(scrape(P, col, 548, "#5a4434", .8), np.minimum(col * 1.5 + .05, 1), .4 * c["edge"])
    brassp = lambda P, N, c: (lambda t, a: mix(metal(549, BRASS, .8, .35)(P, N, c), hexrgb("#4d3517")[None], step(-.2, -.7, np.cos(2 * a + t * 5.0)) * .65))(hq(P)[:, 2], np.arctan2(hq(P)[:, 1], hq(P)[:, 0]))
    add("Weapon_CarouselHammer", [Group("horse", [lay("horse", horse, horsep), lay("mane", mane, big(flat("#5e2a24", 551, .5, 7, .35))), lay("saddle", saddle, saddlep), lay("bands", bandsf, metal(552))], 1600, .044), Group("pole", [lay("brass", pole, brassp)], 420, .044, 50)], "RightHand", "weapon", 1.0)
    add("Glow_HorseEyes", [Group("m", [glow_layer("glow", lambda P: HW * np.min([ellipsoid(hq(P), (sx * .215, 1.665, .965), (.060, .085, .070)) for sx in (-1, 1)], 0), 4)], 40, .020, 70)], "RightHand", "glow", .8)
    meta = dict(title="Ottokar the Unbroken", glow="#ff8a2a", check="Face, belt star and furnace grate point +Y. The bumper-car pauldron with its headlight is on the LEFT shoulder (-X). The carousel hammer is in the RIGHT hand (+X), hanging back and down behind him in the rest pose.",
                colors={"skin": SKIN["base"], "singletRed": RED, "singletCream": CREAM, "trunksGold": GOLD, "tights": TIGHT, "leather": LEATH, "brass": BRASS, "iron": IRON, "teal": TEAL, "ember": "#ff8a2a"})
    parts["Glow_Headlight"].breaksWith = "Armor_BumperPauldron"; parts["Glow_HorseEyes"].breaksWith = "Weapon_CarouselHammer"
    return parts, J, meta


BUILD = {"ottokar": boss}
