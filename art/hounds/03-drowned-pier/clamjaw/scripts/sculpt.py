"""Clamjaw: a bandy-legged little dog, wider than it is tall, whose muzzle has become a giant clam.  It keeps a pearl in its mouth the way another dog keeps a ball."""
from kit import *
from pierlib import *
import moves, shell
from shell import valve, crater, frill, shell_paint, mantle_paint, tilt

D = shell.H0 - np.array([0, 1.02, 1.55])                                                 # the face below is written for a hinge at (0, 1.02, 1.55)
on_up, on_low = (lambda p: tilt("up", np.asarray(p, float) + D)), (lambda p: tilt("low", np.asarray(p, float) + D))
U, Lw = (lambda P: (tilt("up", P, True) - D).astype(F)), (lambda P: (tilt("low", P, True) - D).astype(F))


def flounder(dark="#33261c", mid="#77603f", light="#a88f62", pale="#cdbb95", seed=0):
    """Wet flatfish skin: marbled sand and brown on top with pale rings and freckles, cream underneath."""
    def paint(P, N, c):
        a = fbm(P, 1.35, seed, 4); col = mix(fillcol(P, dark), hx(mid), step(.38, .52, a)); col = mix(col, hx(light), step(.55, .66, fbm(P, 2.1, seed + 3, 3)) * .8); up = step(-.35, .15, N[:, 2])
        d, _, cid = cells(P, 1.7, seed + 31, .95); r = .25 + .16 * ((cid * 7.7) % 1); w = (cid > .45) * up; col = mix(col, hx("#1f1712"), step(r, r - .08, d) * w * .85); col = mix(col, hx("#cbb489"), step(.05, .0, np.abs(d - r + .02)) * w * .7); col = mix(col, hx(mid), step(r * .45, r * .25, d) * w * .8)
        d, _, cid = cells(P, 4.6, seed + 37, .9); col = mix(col, hx("#d9c79c"), step(.24, .15, d) * (cid > .5) * up * .75)
        col = mix(col, hx(pale) * (.78 + .34 * noise(P, 3, seed + 7))[:, None], step(.0, -.55, N[:, 2] + .4 * (fbm(P, 2, seed + 9, 2) - .5)) * .9); col = mix(col, hx("#15100d"), np.clip(.8 * c["cav"] + .32 * (1 - c["ao"]), 0, .9)); g = np.clip(N[:, 2], 0, 1) ** 2 * step(.50, .68, fbm(P, (3, 3, 1.5), seed + 15, 2)); return mix(col, hx("#e2d8bf"), np.clip(.5 * c["edge"] + .30 * g, 0, .7))
    return paint


def warts(P, seed=0, freq=3.3, high=.075):
    """Bony buttons scattered over the skin, as on a turbot."""
    d, _, cid = cells(P, freq, seed, .8); r = .20 + .16 * cid; return high * np.clip(1 - (d / r) ** 2, 0, 1) * (cid > .35)


def make():
    rig = quadruped(shoulder=2.35, length=1.35, width=1.0, leg=.62, hip=.95, head=1.0, stance="sprawl", tail=True, paw=1.0)
    for n, p in dict(Root=(0, .10, 1.40), Spine=(0, -.75, 1.42), Neck=(0, .55, 1.62), Head=(0, 1.02, 1.80), Jaw=(0, 1.12, 1.66), Tail=(0, -2.06, 1.60)).items(): rig.move(n, at=p)
    for s, n in ((-1, "Left"), (1, "Right")):
        for q, p in dict(FrontUpper=(.94, .38, 1.52), FrontLower=(1.44, .18, .97), FrontPaw=(1.06, .56, .34), HindUpper=(.84, -1.42, 1.42), HindLower=(1.42, -1.02, .94), HindPaw=(1.02, -1.80, .42)).items(): rig.move(n + q, at=(s * p[0], *p[1:]))
        rig.add(n + "Ear", "Neck", (s * .61, .28, 2.10), limits=dict(x=(-60, 60), y=(-40, 40), z=(-60, 60)), r=.12, dangle=dict(stiff=3.2, damp=.3, hang=0, max=26))
    for l in rig.legs:                                                                   # the knees bend in the plane of the bowed leg, not in the plane of the kit's straight one
        p = [np.array(rig.j[l[k]]["pos"], float) for k in ("up", "low", "foot")]; h = np.cross(p[1] - p[0], p[2] - p[1]); h[1] = 0; h = h / np.linalg.norm(h); l["hinge"] = [float(x) for x in h * (np.sign(h[0]) if abs(h[0]) > .2 else 1)]; l["toe"] = .93
    for j, r in dict(Neck=.55, Head=.40, Jaw=.16, Tail=.16, Spine=.50).items(): rig.j[j]["r"] = r
    for j in rig.order:
        if j.endswith(("Upper", "Lower", "Paw")): rig.j[j]["r"] = .28 if "Upper" in j else .20 if "Lower" in j else .17
    rig.limit("Jaw", x=(-80, 16))
    st = style("pier", look=Look(ao=.70, cav=.55, edge=.40, top=.18, cool=(.86, .93, 1.12), relief=.85))
    cr = Creature("Clamjaw", rig, st, asym="a big piece is broken out of the RIGHT side of its upper shell", clips=moves.CLIPS, hero=dict(clip="bite", t=.60, yaw=35, pitch=11, attack="bite")); skin = flounder(seed=5)

    # ================================================================ head: two valves, a nose and whisker pads on the middle rib, eyes on knuckles beside the hinge
    chip = lambda p: (.33 + .09 * (-1) ** round(p / (shell.STEP / 3))) * math.exp(-((p - 45) / 12) ** 4) + .14 * math.exp(-((p - 63) / 6) ** 4)
    cr.add("Head", valve("up", (0, .26), (.52, .79, 1), chip=chip), shell_paint("up", seed=2), crease=80); cr.add("Jaw", valve("low", (0, .32), (.68, 1)), shell_paint("low", seed=6), crease=80)
    riders = [(shell.at("up", ph, u, -.02), shell.at("up", ph, u, -.40), r_, h_, sd) for ph, u, r_, h_, sd in ((-80, .60, .22, .24, 2), (-62, .74, .15, .16, 6), (86, .52, .18, .20, 9))]; riders = [(a, b_ - a, r_, h_, sd) for a, b_, r_, h_, sd in riders]          # barnacles that settled on the shell
    cr.add("Head", sum((crater(*q[:4], k=6, seed=q[4]) for q in riders), None), cone_paint([cone(*q) for q in riders], shell="#d8c6a2", rust="#a8694c", seed=8), crease=50)

    def face(P):
        p = U(P); q = sym(p); d = ellipsoid(p, (0, 1.16, 2.12), (1.04, .44, .32)); d = smin(d, ellipsoid(q, (.68, 1.66, 2.50), (.36, .42, .31), rot(-14, 0, 0)), .16); d = smin(d, smax(ellipsoid(p, (0, 2.35, 2.30), (.40, 1.30, .22), rot(-6, 0, 0)), 2.29 - .38 * np.maximum(p[:, 1] - 2.75, 0) - p[:, 2], .03), .16)
        d = smin(d, ellipsoid(q, (.29, 3.40, 1.98), (.33, .38, .29)), .08); d = smin(d, ellipsoid(p, (0, 3.70, 2.20), (.36, .26, .24)), .03); d = smin(d, ellipsoid(q, (1.18, 1.10, 1.76), (.36, .38, .34)), .14)
        d = sub(d, ellipsoid(q, (.15, 3.94, 2.19), (.085, .10, .065)), .02); d = sub(d, capsule(p, (0, 3.84, 2.00), (0, 3.70, 1.64), .025, .03), .03); d = sub(d, sphere(q, (.71, 1.95, 2.56), .19), .04); d = smin(d, curve(q, [(1.00, 1.72, 2.62), (.78, 2.00, 2.78), (.48, 2.12, 2.64)], [.10, .11, .08], 4), .08); return d

    def face_paint(P, N, c):
        p = U(P); q = sym(p); col = skin(P, N, c); col = mix(col, hx("#43233a") * (.75 + .5 * noise(P, 4, 9))[:, None], step(2.02, 1.90, p[:, 2]) * step(.90, 1.05, p[:, 1]) * step(3.0, 2.8, p[:, 1]) * step(1.42, 1.30, q[:, 0])); col = mix(col, hx("#e0cfa8") * (.85 + .3 * noise(p, 5, 3))[:, None], step(.16, .0, ellipsoid(q, (.29, 3.40, 1.98), (.33, .38, .29))) * .85); dd, _, cid = cells(q, 7.5, 4, .5); col = mix(col, hx("#2a1d16"), step(.30, .18, dd) * step(.05, -.02, ellipsoid(q, (.33, 3.44, 1.90), (.26, .36, .22))) * .85)
        nose = step(.05, .0, ellipsoid(p, (0, 3.70, 2.20), (.36, .26, .24))); col = mix(col, mix(fillcol(P, "#17110f"), hx("#6d6470"), step(.35, .95, N[:, 2]) * .6), nose); return mix(col, hx("#120d0a"), step(.10, .0, sphere(q, (.71, 1.96, 2.56), .17)) * .9)
    cr.add("Head", face, face_paint, detail=3.0)
    eyes = [on_up((s * .71, 1.89, 2.55)) for s in (-1, 1)]; ob = [orb(e, (s * .42, .87, .26), .165) for e, s in zip(eyes, (-1, 1))]; eyeball = lambda P, N, c: np.where((P[:, 0] < 0)[:, None], ob[0](P, N, c), ob[1](P, N, c)); eyeball.lit = 1.0
    cr.add("Glow_Eyes", sum((mesh.ball(e, .165, 8, 4) for e in eyes), None), eyeball, on="Head")
    cr.add("Glow_MantleTop", frill("up", step=7, seed=1), mantle_paint(3), on="Head"); cr.add("Glow_MantleLow", frill("low", step=9.7, seed=2), mantle_paint(7), on="Jaw")
    gum = ("plain", dict(base="#5b2f45", var=.4))
    def tongue(P): p = Lw(P); d = ellipsoid(p, (0, 1.45, 1.26), (.85, .55, .22)); d = smin(d, ellipsoid(p, (0, 2.30, 1.15), (.52, .85, .15)), .2); return smax(d, -ellipsoid(p, (0, 2.35, 1.42), (.24, .7, .16)), .1)
    cr.add("Jaw", tongue, gum, detail=.7)
    pearl = on_low((0, 2.20, 1.56)); cr.add("Weak_Pearl", mesh.ball(pearl, .30, 10, 6), orb(pearl, (0, .75, .65), .30, hot="#f2f8ff", mid="#7dbcff", cool="#2f6fe0"), on="Jaw")
    up, lo = [], []
    for s in (-1, 1):
        for ph, L, w in ((14, .52, .10), (42, .34, .08), (70, .26, .07)):
            if s > 0 and ph == 42: continue                                              # gone with the broken edge
            a, b = shell.at("up", s * ph, .88, .02), shell.at("up", s * ph, .90, .02 + L); up.append((a, b, w, w * .8))
        for ph, L, w in ((28, .44, .095), (56, .30, .08)): a, b = shell.at("low", s * ph, .88, .02), shell.at("low", s * ph, .90, .02 + L); lo.append((a, b, w, w * .8))
    cr.add("Head", mesh.teeth(up), "bone"); cr.add("Jaw", mesh.teeth(lo), "bone")

    # ================================================================ body: a flat cushion slung between the elbows
    def chest(P):
        q = sym(P); d = ellipsoid(P, (0, .12, 1.42), (1.36, 1.20, .64)); d = smin(d, ellipsoid(q, (.90, .38, 1.64), (.50, .58, .46)), .16); d = smin(d, capsule(P, (0, .2, 1.5), (0, -.9, 1.45), .82, .66), .3); d = smax(d, .60 - P[:, 2], .18); return d + .05 * step(.10, .0, np.abs(P[:, 0]) + .02) * step(1.6, 1.9, P[:, 2])

    def rump(P):
        q = sym(P); d = ellipsoid(P, (0, -1.15, 1.42), (1.22, .98, .56)); d = smin(d, ellipsoid(q, (.80, -1.40, 1.46), (.46, .56, .44)), .16); return smax(d, .62 - P[:, 2], .18)
    crust = lambda P: step(.52, .66, fbm(P, 1.1, 9, 2) + .22 * step(1.7, 2.1, P[:, 2]) - .08)
    big = [((.40, -.24, 1.98), (.30, -.15, 1), .36, .42, 3), ((-.40, -.95, 1.88), (-.35, -.2, 1), .44, .52, 5), ((.36, -1.42, 1.84), (.35, -.35, 1), .32, .36, 8), ((-.05, -1.62, 1.82), (0, -.5, 1), .22, .24, 12)]; cc = [cone(*b) for b in big]; cp = cone_paint(cc, shell="#d8c6a2", rust="#a8694c", seed=4)
    hide_ = growth_paint(skin, crust, 2.5, 5, shell="#cbb795", tint="#b07a62", mouth="#1d1512", bed="#4d3f2f")
    coat = hide_
    for part, f, cs in (("Chest", chest, big[:1]), ("Hips", rump, big[1:])):
        def g(P, f=f): w = crust(P); d = f(P) + lumps(P, 4, .04, 2.2) - growth(P, w, 2.5, 5) - warts(P, 11, 3.3, .05) * (1 - w); return d
        cr.add(part, g, coat, detail=1.15); cr.add(part, sum((crater(*b[:4], seed=b[4]) for b in cs), None), cp, crease=50)
    neck = lambda P: smin(ellipsoid(P, (0, .72, 1.70), (.94, .62, .54)), ellipsoid(P, (0, .38, 2.00), (.88, .40, .28)), .2) - warts(P, 21, 3.3, .035); cr.add("Neck", neck, skin, detail=.8)

    def ear_paint(P, N, c): inn = step(.15, .55, N[:, 1]) * step(2.2, 2.6, P[:, 2]); col = mix(skin(P, N, c), hx("#b7848a"), inn * .75); return mix(col, hx("#5a3440"), inn * step(.52, .66, noise(P * v(6, 6, 1.2), 1.0, 7)) * .6) * (1 - .62 * step(2.9, 3.6, P[:, 2]))[:, None]
    for s, n in ((1, "Right"), (-1, "Left")):
        a, b = v(s * .64, .42, 2.00), v(s * .98, .04, 3.78); f = v(s * .42, .90, .22); ax = unit(b - a); w = unit(np.cross(f, ax)); f = unit(np.cross(ax, w)); rows = []
        for t, h, cup, back in ((0, .24, .10, 0), (.16, .38, .24, .02), (.42, .42, .26, .06), (.70, .27, .16, .05), (.90, .11, .06, -.02), (1, .02, 0, -.10)): c = a + (b - a) * t + v(s * .13 * math.sin(math.pi * t), 0, 0) - f * back; rows.append([c + w * h * x - f * cup * (1 - abs(x) ** 1.6) + f * .05 * (abs(x) == 1) for x in (-1, -.5, 0, .5, 1)])
        cr.add(n + "Ear", mesh.sheet(rows, [.22, .16, .13, .11, .09, .05]), ear_paint, crease=70, ball=False)

    # ================================================================ bandy legs, big paws, a stump of a tail
    def shoulder(P): d = capsule(P, (.90, .40, 1.54), (1.44, .18, .99), .42, .25); return smin(d, sphere(P, (1.47, .10, .97), .20), .08) - warts(P, 31, 3.8, .035)
    def forearm(P): return smin(capsule(P, (1.44, .18, .97), (1.07, .54, .36), .24, .17), capsule(P, (1.48, .26, .87), (1.20, .46, .52), .17, .10), .07)
    def thigh(P): d = capsule(P, (.82, -1.44, 1.42), (1.42, -1.02, .96), .44, .25); return smin(d, sphere(P, (1.45, -.94, .94), .20), .08) - warts(P, 33, 3.8, .035)
    def shank(P): return smin(capsule(P, (1.42, -1.02, .94), (1.02, -1.78, .44), .23, .15), capsule(P, (1.42, -1.25, .87), (1.08, -1.90, .50), .13, .10), .07)
    for n, f in (("FrontUpper", shoulder), ("FrontLower", forearm), ("HindUpper", thigh), ("HindLower", shank)): cr.pair("*" + n, f, skin)
    for e in ("Front", "Hind"): f, cl = toes(rig, "Right%sPaw" % e, .40, .62 if e == "Front" else .60, .125, 4, .34, 1.0, heel=(.95, .36, .24), split=.02, web=.04); cr.pair("*%sPaw" % e, f, skin, detail=1.5); cr.pair("*%sPaw" % e, cl, "claw")
    cr.add("Tail", lambda P: curve(P, [(0, -1.95, 1.60), (0, -2.35, 1.72), (0, -2.62, 2.02), (0, -2.58, 2.36)], [.27, .20, .15, .08], 4), skin)
    return cr
