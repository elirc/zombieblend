"""The Chandelier King: a ballroom chandelier that fell, got up and crowned itself.  It walks on six S-shaped brass arms with lit candles on the knees; out of the bowl rises
a fat wax king in a bottle-green coat, a wig of frozen drips and a crown that is a smaller chandelier.  Its sceptre is a candelabrum taller than a man."""
from kit import *
from waxlib import *
from armature import wire, coil, pipe, nut
from moves import court, rear, stagger, death, drape

IVORY = dict(base="#e4d2a2", deep="#8a4d1e", light="#fdf4d8"); TALLOW = dict(base="#cfa960", deep="#6e3d15", light="#f0dca6")
GREEN, DEEP, GOLD = "#1f5a45", "#0c2a22", "#c8963a"
ANG = (29, -19, -66, -114, -161, -209)
KNEE = (5.35, 5.55, 6.35, 6.55, 5.65, 5.40)          # low beside the arms, high behind: the candles rise round its back like a throne


def prism(a, L=.7, r=.13): a = np.asarray(a, float); return mesh.lathe(a, a - (0, 0, L), [(0, r * .35), (.28, r), (1, 0)], 4)


def crystal(P, N, c):
    f = noise(N * 3.1 + 5, 1.0, 2); g = noise(P * 1.7, 1.0, 5); col = mix(fillcol(P, "#4f8f9c"), H_("#cfeef0"), step(.30, .62, .6 * f + .4 * g)); col = mix(col, H_("#ffffff"), step(.66, .74, f) * .9); return mix(col, H_("#ffd890"), step(.68, .80, g) * .5)


def gilt(green=.16, seed=0): return ("verdigris", dict(base="#c08a2e", green="#4f8a72", dark="#4a2c0c", shine="#ffe9a4", amount=green))


def make():
    H = 13.6; rig = multileg(height=H, legs=6, body=.37, reach=.295, knee=.43, gap=128, hips=.096, shoulders=.92, arm=.80, hunch=.15, head=1.0, neck=.5, thin=1.0)
    d_ = [np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]) for a in ANG]; rz = lambda i, r, z: v(*(d_[i] * r), z)
    for i in range(6):
        for n, r, z, q in (("Upper", 1.30, 4.70, .40), ("Lower", 3.10, KNEE[i], .34), ("Foot", 4.00, .72, .25)): j = "Leg%d%s" % (i + 1, n); rig.move(j, at=rz(i, r, z)); rig.j[j]["r"] = q
    rig.move("Root", at=(0, 0, 5.0)); rig.j["Root"]["r"] = 1.0; rig.move("Waist", at=(0, 0, 5.95)); rig.j["Waist"]["r"] = 1.0; rig.move("Neck", at=(0, .16, 8.65)); rig.j["Neck"]["r"] = .55; rig.move("Head", at=(0, .34, 9.10)); rig.j["Head"]["r"] = .55
    for s, n in ((1, "Right"), (-1, "Left")):
        for j, p, r in (("UpperArm", (1.80, -.05, 8.35), .60), ("LowerArm", (2.42, -.22, 6.45), .46), ("Hand", (2.52, .08, 4.60), .34)): rig.move(n + j, at=(s * p[0], p[1], p[2])); rig.j[n + j]["r"] = r
    rig.add("Globe", "Root", (0, 0, 3.75), limits=dict(x=(-95, 95), y=(-30, 30), z=(-95, 95)), r=.18, dangle=dict(stiff=.9, damp=.15, hang=.8, max=32), open=True)
    st = style("waxworks", pal=dict(hot="#fff2a0", mid="#ffc42a", cool="#f28a10"))
    cr = Creature("The Chandelier King", rig, st, asym="the candelabrum sceptre is in its RIGHT hand", clips=dict(walk=dict(pace=1.15, stride=1.0), slam=dict(wind=1.9, hold=.9), sweep=dict(arm="Right", wind=1.7, lift=50), rear=rear, stagger=stagger, death=death), hero=dict(clip="walk", t=.4, yaw=-22, pitch=2, glow=.6, attack="rear"))
    rig.add("CeilingChain", "Head", (0, -1.36, 11.62), limits=dict(x=(-120, 3), y=(-20, 20), z=(-35, 35)), r=.10, dangle=dict(stiff=.8, damp=.18, hang=.85, max=70), open=True); rig.layers = [court]
    gold, old = gilt(.10), gilt(.32, 4); wx = lambda kind=IVORY, **kw: waxy(**{**kind, **kw}); molten = dict(hot="#ffe27a", mid="#ff9d20", cool="#c9480a"); CANDLE = dict(base="#f4e8c4", deep="#c99a58", light="#fffaf0", under=.2)

    def brocade(a, z):
        """0..1: rows of candle flames, each in a pointed frame.  a: studs round the body, z: studs up."""
        out = np.zeros(len(z), F)
        for off in (0, .5):
            u = (a / 1.15 + off) % 1 - .5; w = (z / 1.55 + off) % 1 - .5; s = np.clip((w + .30) / .56, 0, 1); drop = .150 * np.sqrt(s) * (1 - s) / .385; frame_ = .25 + .25 * np.cos(2 * np.pi * w)
            out = np.maximum(out, np.maximum(step(.025, -.015, np.abs(u) - drop) * (s > 0) * (s < 1), .75 * step(.050, .018, np.abs(np.abs(u) - frame_ + .02))))
        return out

    def cloth_(P, N, c, pat):
        q = P / F(2); col = fillcol(P, GREEN) * (.66 + .56 * fbm(q, 1.4, 3, 3))[:, None]; col = mix(col, H_("#4c9a78"), .35 * step(.35, .9, N[:, 2])); col = mix(col, H_("#a8a04a"), pat * (.42 + .30 * step(-.2, .8, N[:, 2]))); col = mix(col, H_(DEEP), np.clip(.8 * c["cav"] + .6 * (1 - c["ao"]), 0, .85)); return mix(col, H_("#7cc0a0"), .5 * c["edge"])

    def sleeve(P, N, c):
        """The same cloth on the arms, with one straight gold band round the cuff."""
        e_, h_ = F(rig.at("RightLowerArm")), F(rig.at("RightHand")); q = sym(P); a = np.arctan2(q[:, 0] - 2.25, q[:, 1] + .12) * .80; col = cloth_(P, N, c, brocade(a, q[:, 2] + .3))
        au = fillcol(P, GOLD) * (.70 + .55 * fbm(P, 3.0, 6, 2))[:, None]; return mix(col, mix(au, H_("#5a340c"), .8 * c["cav"]), step(.70, .74, (q - e_) @ F(unit(h_ - e_))))

    def velvet(P, N, c):
        """Bottle-green brocade: bright where it turns away, gold braid down the front and round the hem."""
        col_ = cloth_(P, N, c, brocade(np.arctan2(P[:, 0], P[:, 1]) * 1.647 + .575, P[:, 2]) * step(.95, 1.05, np.abs(P[:, 0]) + 2 * (P[:, 1] < 0)))
        col = col_
        g = np.maximum(step(.26, .22, P[:, 2] - 5.52 - .06 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 10)), step(.075, .05, np.abs(np.abs(P[:, 0]) - .40 - .05 * (P[:, 2] - 6))) * (P[:, 1] > .3) * (P[:, 2] < 8.2)); au = fillcol(P, GOLD) * (.70 + .55 * fbm(P, 3.0, 6, 2))[:, None]
        return mix(col, mix(au, H_("#5a340c"), .8 * c["cav"]), g * (np.abs(P[:, 0]) < 1.72))

    # ================ the bowl
    prof = [(3.72, .16), (3.90, .42), (4.12, .30), (4.42, .80), (4.78, 1.32), (5.14, 1.58), (5.28, 1.76), (5.50, 1.70)]; z0, z1 = prof[0][0], prof[-1][0]
    cr.add("Body", mesh.lathe((0, 0, z0), (0, 0, z1), [((z - z0) / (z1 - z0), r) for z, r in prof], 14), gold, crease=36)
    rim = [(1.72 * np.cos(np.radians(a)), 1.72 * np.sin(np.radians(a)), 5.44) for a in range(0, 360, 30)]
    wr_ = drops([((1.80 * np.cos(np.radians(a)), 1.80 * np.sin(np.radians(a)), 5.42), l, r) for a, l, r in ((90, 1.5, .20), (62, .8, .17), (118, 1.1, .18), (3, 1.4, .19), (-43, 1.9, .20), (-90, 1.3, .20), (-137, 1.6, .20), (183, 1.0, .18), (48, 1.9, .19), (136, 1.7, .19), (-68, .8, .16), (-112, .9, .17))], lambda p, t: -unit(p * F([1, 1, 0])) * .20 * min(t, 1.6))
    cr.add("Body", lambda P: smin(smin(torus(P, (0, 0, 5.46), 1.62, .26), ellipsoid(P, (0, 0, 5.55), (1.6, 1.6, .55)), .2) + lumps(P, 6, .06, .9), wr_(P), .20), wx(seed=9), detail=1.0)
    cr.add("Body", sum((prism((1.42 * np.cos(np.radians(a)), 1.42 * np.sin(np.radians(a)), 4.92), .75, .13) for a in (75, 105, 15, -43, -78, -102, -137, 165)), None), crystal, crease=20)
    # ---- the lamp underneath
    gc = v(0, 0, 2.72); cr.add("Globe", mesh.rod((0, 0, 3.95), gc + v(0, 0, .72), .09, n=6), gold); cr.add("Globe", mesh.lathe(gc + v(0, 0, .82), gc + v(0, 0, .50), [(0, .22), (.4, .56), (1, .62)], 8), gold); cr.add("Globe", mesh.lathe(gc - v(0, 0, .56), gc - v(0, 0, 1.15), [(0, .50), (.35, .16), (.62, .20), (1, 0)], 7), gold)
    for q in range(0, 360, 90): cr.add("Globe", wire([gc + v(np.cos(np.radians(q + 45)) * r, np.sin(np.radians(q + 45)) * r, z) for r, z in ((.55, .58), (.84, .22), (.84, -.22), (.46, -.60))], .065, 3, 1), gold)
    cr.add("Weak_Globe", mesh.ball(gc, .72, 10, 6), ("glow", dict(freq=1.0, **molten)), on="Globe", note="the oil lamp swinging under the bowl, between the front legs: open to shots whenever it rears up")

    # ================ six brass arms for legs
    for i in range(6):
        n = "Leg%d" % (i + 1); kz = KNEE[i]; dz = kz - 6.10; f = lambda pts, i=i: [rz(i, r, z) for r, z in pts]; side = v(-d_[i][1], d_[i][0], 0)
        up = spline(f([(1.20, 4.72), (1.66, 4.34), (2.24, 4.34), (2.74, 4.98 + .4 * dz), (3.10, kz)]), 2); cr.add(n + "Upper", mesh.sweep(up, list(np.linspace(.34, .24, len(up))), 6, ref=side), gold)
        cr.add(n + "Upper", mesh.sweep(spline(f([(1.80, 4.30), (2.30, 4.06), (2.66, 3.62), (2.48, 3.16), (2.08, 3.20), (2.02, 3.52), (2.26, 3.62)]), 2), [.15, .14, .14, .13, .12, .11, .11, .10, .10, .09, .09, .09, .10], 4, ref=side), gold)
        k = rz(i, 3.10, kz); cr.add(n + "Upper", mesh.ball(k, .34, 7, 4), gold); cr.add(n + "Upper", mesh.lathe(k + v(0, 0, .22), k + v(0, 0, .72), [(0, .16), (.30, .22), (.60, .64), (.90, .70), (.8, .3)], 8), gold, crease=36)
        h_ = (.12, .34, 1.45, 1.90, .50, .20)[i]; t = k + v(0, 0, .55); cr.add(n + "Upper", mesh.lathe(t, t + v(0, 0, h_), [(0, .32), (.2, .27), (.92, .27), (1, .30), (.97, .12)], 6), wx(CANDLE, seed=30 + i, soot=0, warm=[(t + v(0, 0, h_), .6, .8)]))
        dd = drops([(k + v(.60 * np.cos(q + i), .60 * np.sin(q + i), .62), l, .11) for q, l in ((.2, .75), (1.7, .45), (3.0, .95), (4.6, .6))]); cr.add(n + "Upper", lambda P, k=k, dd=dd: smin(torus(P, k + v(0, 0, .66), .52, .14), dd(P), .12), wx(seed=40 + i), tris=96)
        m, p = flames([(t + v(0, 0, h_ + .10), (0, 0, 1), (.46, .55, .66, .70, .60, .50)[i], .17)], 5); cr.add("Glow_Knee%d" % (i + 1), m, p, on=n + "Upper")
        lo = spline(f([(3.10, kz), (3.66, 5.75 + .95 * dz), (4.10, 4.90 + .75 * dz), (4.02, 3.75 + .35 * dz), (3.52, 2.70), (3.42, 1.65), (4.00, .72)]), 2); cr.add(n + "Lower", mesh.sweep(lo, list(np.linspace(.27, .18, len(lo))), 6, ref=side), gold)
        cr.add(n + "Lower", mesh.sweep(spline([p_ + v(0, 0, .45 * dz) for p_ in f([(4.06, 4.15), (3.62, 4.20), (3.10, 3.86), (2.86, 3.34), (3.10, 2.98), (3.40, 3.18), (3.30, 3.46)])], 2), [.06, .12, .14, .14, .13, .12, .11, .11, .10, .10, .09, .09, .10], 4, ref=side), gold)
        a = rz(i, 4.00, .72); cr.add(n + "Lower", mesh.ball(rz(i, 4.09, 4.62 + .65 * dz), (.35, .35, .25), 7, 4), old); cr.add(n + "Lower", mesh.ball(rz(i, 3.42, 1.72), (.27, .27, .20), 6, 3), old)
        cr.add(n + "Foot", mesh.ball(a, .25, 6, 4), gold); cr.add(n + "Foot", mesh.lathe((a[0], a[1], 0), a, [(0, .48), (.16, .48), (.28, .32), (.55, .17), (1, .16)], 8), old, crease=36)

    # ================ the king
    def trunk(P):
        d = smax(tube(P, [(5.6, 0, .10, 1.52, 1.52), (6.35, 0, .42, 1.70, 1.82), (7.05, 0, .36, 1.58, 1.62), (7.9, 0, .06, 1.50, 1.14), (8.5, 0, -.06, 1.56, .90), (9.0, 0, .10, .74, .66)]), np.maximum(5.6 - P[:, 2], P[:, 2] - 8.9), .2); return smin(d, sphere(sym(P), rig.at("RightUpperArm"), .78), .25)
    from sdf import tube
    skirt_ = lambda P: cone_skirt(P, [(5.42, 2.12), (5.7, 1.92), (6.2, 1.66), (6.8, 1.45)], 10, .10)
    cr.add("UpperTorso", lambda P: smin(trunk(P), skirt_(P), .15), velvet, detail=1.4)
    front_ = lambda x, z: float(np.interp(z, (6.35, 7.05, 7.9, 8.5), (.42, .36, .06, -.06)) + np.interp(z, (6.35, 7.05, 7.9, 8.5), (1.82, 1.62, 1.14, .90)) * np.sqrt(1 - (x / 1.6) ** 2))
    jab = drops([((x, front_(x, z) + .10, z), l, r) for x, z, l, r in ((0, 8.45, 1.75, .27), (-.34, 8.4, 1.15, .22), (.32, 8.4, 1.4, .23), (-.60, 8.3, .7, .18), (.60, 8.3, .9, .18))], lambda p, t: (0, front_(p[0], p[2] - t) + .08 - p[1], 0)); cr.layer("UpperTorso", jab, wx(seed=12))
    for s in (1, -1):
        for z in (6.05, 6.6, 7.15): p = snap(trunk, (s * .62, 2.6, z)); cr.add("UpperTorso", mesh.rivet(p, normal(trunk, p), .17, 6), gold)
    # ---- arms
    sr, er, hr = (rig.at("Right" + n) for n in ("UpperArm", "LowerArm", "Hand"))
    cr.pair("*UpperArm", lambda P: smin(capsule(P, sr, er, .74, .54), ellipsoid(P, sr * .55 + er * .45, (.80, .74, .95)), .2) + .05 * np.sin(P[:, 2] * 7 + 3 * P[:, 1]), sleeve)
    cr.pair("*LowerArm", [(lambda P: capsule(P, er, hr, .46, .30), wx(seed=14)), (lambda P: smax(smax(capsule(P, er, er * .45 + hr * .55, .52, .92), P @ unit(hr - er) - float((er * .45 + hr * .55) @ unit(hr - er)), .05), -capsule(P, er * .6 + hr * .4, er * .1 + hr * .9, .52, .85), .04), sleeve)])
    cr.pair("*LowerArm", mesh.ring(er * .46 + hr * .54, .90, .10, hr - er, 10, 3), gold)
    lace = drops([(er * .40 + hr * .60 + v(.62 * np.cos(q), .62 * np.sin(q), .1), l, .12) for q, l in ((0, .8), (.9, 1.1), (1.9, .7), (2.9, 1.0), (3.9, .75), (5.0, 1.05))]); cr.pair("*LowerArm", lambda P: smin(torus(P, er * .43 + hr * .57, .60, .15, frame(hr - er)), lace(P), .1), wx(seed=15), tris=170)
    cr.add("RightHand", shapes.hand(rig, "RightHand", "fist", 1.45), wx(seed=16)); cr.add("LeftHand", shapes.hand(rig, "LeftHand", "claw", 1.55, 1.25), wx(seed=16), detail=1.6)
    pc = sr + v(.22, 0, .62); cr.pair("Armor_*Pan", mesh.lathe(pc - v(.05, 0, .30), pc + v(.10, 0, .34), [(0, .35), (.25, .98), (.48, 1.06), (.62, .92), (.80, .42), (1, .12)], 10), gold, on="*UpperArm", crease=36)
    cr.pair("Armor_*Pan", sum((prism(pc + v(1.0 * np.cos(q), 1.0 * np.sin(q), -.02 - .04 * np.cos(q)), .72, .13) for q in (-1.9, -1.15, -.4, .4, 1.15, 1.9)), None), crystal, on="*UpperArm")

    # ================ sceptre
    r_ = rig.j["RightHand"]["r"] * 1.15 * 1.45; g = hr + v(-.02, .16 * r_, -1.75 * r_); A = lambda y, x=0, z=0: g + v(x, y, z)
    cr.add("Weapon_Candelabrum", mesh.lathe(A(-3.2), A(3.3), [(0, .78), (.02, .80), (.045, .50), (.08, .20), (.16, .16), (.20, .34), (.24, .17), (.60, .17), (.65, .30), (.70, .17), (.95, .42), (1, .26)], 7), gold, on="RightHand", crease=36); flm = []
    for x, y0 in ((0, 4.05), (1.45, 3.75), (-1.45, 3.75)):
        if x: cr.add("Weapon_Candelabrum", mesh.sweep(spline([A(3.10), A(2.62, x * .42), A(2.78, x * .95), A(y0 - .30, x)], 2), .15, 4, ref=(0, 0, 1)), gold)
        else: cr.add("Weapon_Candelabrum", mesh.rod(A(3.1), A(y0 - .2), .16, n=6), gold)
        cr.add("Weapon_Candelabrum", mesh.lathe(A(y0 - .35, x), A(y0 + .05, x), [(0, .15), (.5, .56), (1, .60)], 7), gold); L = .95 if x else 1.35; cr.add("Weapon_Candelabrum", mesh.lathe(A(y0 - .05, x), A(y0 + L, x), [(0, .32), (.2, .27), (.9, .27), (1, .18)], 6), wx(CANDLE, seed=50, soot=0, warm=[(A(y0 + L, x), .5, .8)])); flm.append((A(y0 + L + .06, x), (0, 1, 0), .80, .25))
    m, p = flames(flm, 5); cr.add("Glow_SceptreFlames", m, p, on="RightHand")

    # ================ head: a fat, vain face under a wig of drips
    N = rig.at("Head"); u = 1.28; o = N + v(0, .04, -.05); U = lambda x, y, z: o + v(x, y, z) * u; cr.add("Neck", lambda P: capsule(P, rig.at("Neck"), N + v(0, 0, .2), .58, .55), wx(seed=20))

    def face(P):
        p = (P - o) / F(u); q = sym(p); d = ellipsoid(p, (0, .16, .86), (.66, .70, .80)); d = smin(d, ellipsoid(p, (0, .30, .30), (.62, .60, .42)), .2); d = smin(d, ellipsoid(q, (.40, .50, .26), (.34, .36, .34)), .14); d = smin(d, ellipsoid(p, (0, .50, -.06), (.50, .42, .22)), .12)
        d = smin(d, chain(q, [(.10, .80, 1.02), (.34, .78, 1.20), (.58, .56, 1.14)], [.09, .10, .06], .04), .07); d = sub(d, ellipsoid(q, (.29, .88, .88), (.21, .20, .13), rot(0, -10, 0)), .05); d = smin(d, chain(p, [(0, .78, .98), (0, 1.02, .74), (0, 1.10, .52), (0, 1.0, .44)], [.09, .12, .16, .10], .05), .06)
        d = sub(d, chain(q, [(0, .94, .19), (.22, .88, .14), (.42, .72, .0)], [.15, .14, .08], .03), .04); return smin(d, chain(q, [(0, .92, .02), (.20, .86, -.02), (.38, .72, -.10)], [.09, .085, .05], .03), .05) * F(u)
    def powder(P, N_, c, col):
        """Rouge, dark lids, red lips and one beauty spot."""
        p = (P - o) / F(u); q = sym(p); col = mix(col, H_("#c9543f"), np.exp(-(length((q - v(.44, .72, .52)) / v(.20, .4, .17))) ** 2) * .75); col = mix(col, H_("#5a2c18"), np.exp(-(length((q - v(.29, .84, .90)) / v(.27, .3, .17))) ** 2) * .6); col = mix(col, H_("#2a100a"), step(.10, .03, np.minimum(chain(q, [(0, 1.0, .20), (.20, .92, .16), (.40, .78, .02)], [.10, .09, .05], .03), 9)) * .85)
        return mix(col, H_("#1a0c08"), step(.055, .035, length((p - v(-.50, .80, .30)) * v(1, .4, 1))))
    cr.add("Head", face, over(wx(dict(IVORY, base="#ecdcb4"), seed=21, soot=0), powder), detail=1.8, uv=1.3)
    # ---- wig
    lk = []
    for s in (1, -1):
        for x, y, z, L, r in ((.42, .42, 1.62, .9, .24), (.72, .30, 1.45, 2.3, .29), (.92, .02, 1.40, 3.0, .32), (.96, -.32, 1.38, 2.7, .32), (.70, -.62, 1.40, 3.0, .32), (.30, -.76, 1.45, 3.2, .33)): lk.append((s, x, y, z, L, r))

    from waxlib import tube as tube_
    locks = []
    for s, x, y, z, L, r in lk:
        w = lambda t: (s * (x + .30 * np.sin(min(t * 1.6, 1) * np.pi / 2) * (x > .5) + .05 * np.sin(t * 15 + x * 7)), y + .06 * np.cos(t * 15 + y * 9) + .10 * t * (1 if y > 0 else -1), z - L * t / u); path = np.array([U(*w(t)) for t in np.linspace(0, 1, 25)]); LL = float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum())
        locks.append(tube_(path, lambda q, r=r, LL=LL: r * (1.0 + .16 * np.sin(q * 9.5)) * (1 - .45 * np.clip(q / LL, 0, 1) ** 2)))

    def curls(P):
        d = locks[0](P)
        for f in locks[1:]: d = smin(d, f(P), .07)
        return d
    cr.add("Head", lambda P: smin(curls(P), ellipsoid(P, U(0, -.12, 1.42), (.86 * u, .86 * u, .52 * u)), .14), wx(dict(IVORY, base="#e9d9b0", deep="#7d4a1f"), seed=22, soot=.05), detail=2.6)
    m, p = irises([(U(s * .29, .68, .87), .19 * u, (s * .06, 1, -.12)) for s in (1, -1)]); cr.add("Glow_Eyes", m, p, on="Head"); cr.add("Glow_Mouth", lambda P: chain(sym((P - o) / F(u)), [(0, .76, .17), (.22, .70, .12), (.40, .58, .0)], [.12, .11, .06], .03) * F(u), "glow", on="Head", tris=120)
    # ================ crown: a small chandelier
    cz = 1.80; c0 = U(0, -.10, cz); cr.add("Crown", mesh.lathe(U(0, -.08, cz - .16), U(0, -.10, cz + .30), [(0, .92 * u), (.22, .86 * u), (.72, .88 * u), (.86, .97 * u), (1, .90 * u)], 14), gold, on="Head", crease=36); cf = []
    for i, a in enumerate((90, 141, 193, 244, 296, 347, 39)):
        q = np.radians(a); dr = v(np.cos(q), np.sin(q), 0); b = c0 + v(0, 0, .12) + dr * .88 * u; e = c0 + v(0, 0, .55) + dr * 1.34 * u; L = (.70, .55, .85, 1.10, .95, .75, .50)[i]
        cr.add("Crown", mesh.sweep(spline([b, b + dr * .24 + v(0, 0, -.14), e + v(0, 0, -.30) + dr * .06, e], 1), .10, 4, ref=(0, 0, 1)), gold); cr.add("Crown", mesh.lathe(e + v(0, 0, -.06), e + v(0, 0, .22), [(0, .10), (.5, .34), (1, .36)], 7), gold); cr.add("Crown", mesh.lathe(e + v(0, 0, .12), e + v(0, 0, .16 + L), [(0, .20), (.9, .17), (1, .10)], 5), wx(CANDLE, seed=60 + i, soot=0, warm=[(e + v(0, 0, .2 + L), .5, .8)])); cf.append((e + v(0, 0, .20 + L), (0, 0, 1), .58, .16))
        if i % 2 == 0: cr.add("Crown", prism(e + v(0, 0, -.05) + dr * .02, .55, .11), crystal)
    m, p = flames(cf, 5); cr.add("Glow_CrownFlames", m, p, on="Head"); cr.add("Crown", mesh.lathe(c0 + v(0, 0, .0), c0 + v(0, 0, 1.0), [(0, .78 * u), (.45, .62 * u), (.70, .30), (.78, .14), (.90, .22), (1, .05)], 8), ("cloth", dict(base="#4d2350", stain="#241028")))
    # ---- the chain it hung from, with the plaster it tore out of the ceiling
    def link(c, long, wide, r=.062, L=.27, W=.165): long, wide = unit(v(*long)), unit(v(*wide)); return mesh.sweep([np.asarray(c, float) + long * L * np.cos(q) + wide * W * np.sin(q) for q in np.linspace(0, 2 * np.pi, 6)[:-1]], r, 3, True, ref=np.cross(long, wide))
    for i, (y, z) in enumerate(((-.06, 12.32), (-.46, 12.22), (-.82, 12.02), (-1.16, 11.78))): cr.add("Crown", link((0, y, z), (0, -1, (-.1, -.35, -.55, -.7)[i]), ((1, 0, 0), (0, .5, 1))[i % 2]), old)
    for i in range(5): cr.add("CeilingChain", link((0, -1.36, 11.44 - .41 * i), (0, 0, 1), ((1, 0, 0), (0, 1, 0))[i % 2]), old)
    ro = v(0, -1.46, 8.98)

    def rose(P):
        q = P - F(ro); a = np.arctan2(q[:, 0], q[:, 2]); r = np.hypot(q[:, 0], q[:, 2]); d = smax(r - .86 - .07 * np.cos(a * 8), np.abs(q[:, 1]) - .10, .05); d = smin(d, smax(np.abs(r - .58) - .07, np.abs(q[:, 1]) - .19, .04), .04); d = smin(d, sphere(P, ro, .27), .05)
        return smax(d, -np.minimum(sphere(P, ro + v(.86, 0, -.52), .60), sphere(P, ro + v(-.55, 0, -.98), .42)), .03)
    cr.add("CeilingChain", rose, waxy(base="#dcd6c6", deep="#6f5f4c", light="#fbf8ee", soot=.35, seed=70), tris=150)
    drape(cr, "CeilingChain", "CeilingChain", "UpperTorso", lambda P: np.minimum(trunk(P), skirt_(P)), [ro + v(x, .16, z) for x, z in ((0, 0), (.4, 0), (-.4, 0), (0, .4), (0, -.4), (.55, .3), (-.55, .3))])
    return cr
