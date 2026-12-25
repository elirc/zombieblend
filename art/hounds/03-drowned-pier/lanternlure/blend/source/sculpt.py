"""Lanternlure: a starved, long-legged hound with the head of an anglerfish.  A stalk grows out of its forehead and dangles a stolen pier lantern in front of its teeth."""
from kit import *
from pierlib import *
import moves

HC = v(0, 2.45, 3.62)                                                                    # middle of the skull
STALK = [(0, 2.42, 4.02), (.02, 2.22, 4.70), (.14, 2.46, 5.42), (.36, 3.10, 5.95), (.64, 3.88, 6.10), (.88, 4.54, 5.82), (.97, 4.82, 5.50)]      # leans to its right
TIP = STALK[-1]; LAMP = v(TIP[0], TIP[1], TIP[2] - .95)


def make():
    rig = quadruped(shoulder=4.2, length=1.05, width=.55, leg=.74, hip=1.05, head=1.2, stance="dog", tail=True, paw=1.0)
    for n, p in dict(Root=(0, .50, 3.02), Spine=(0, -.45, 3.36), Neck=(0, 1.22, 3.36), Head=(0, 1.98, 3.56), Jaw=(0, 2.22, 3.02), Tail=(0, -2.28, 3.46)).items(): rig.move(n, at=p)
    for s, n in ((-1, "Left"), (1, "Right")):
        for q, p in dict(FrontUpper=(.52, .98, 2.78), FrontLower=(.70, .58, 1.78), FrontPaw=(.66, .92, .58), HindUpper=(.46, -1.72, 3.12), HindLower=(.68, -1.16, 2.02), HindPaw=(.62, -2.16, 1.02)).items(): rig.move(n + q, at=(s * p[0], *p[1:]))
        rig.add(n + "Ear", "Head", HC + v(s * .58, -.18, .36), limits=dict(x=(-50, 50), y=(-30, 30), z=(-50, 50)), r=.10, dangle=dict(stiff=2.2, damp=.25, hang=0, max=28))
    for j, r in dict(Neck=.48, Head=.50, Jaw=.18, Tail=.15, Spine=.42).items(): rig.j[j]["r"] = r
    for j in rig.order:
        if j.endswith(("Upper", "Lower", "Paw")): rig.j[j]["r"] = .24 if "Upper" in j else .19 if "Lower" in j else .165
    rig.add("Stalk", "Head", STALK[0], limits=dict(x=(-70, 70), y=(-40, 40), z=(-70, 70)), r=.17); rig.add("StalkTip", "Stalk", STALK[3], limits=dict(x=(-80, 80), y=(-40, 40), z=(-40, 40)), r=.11)
    rig.add("Lure", "StalkTip", TIP, limits=dict(x=(-120, 120), y=(-60, 60), z=(-90, 90)), r=.06, dangle=dict(stiff=1.25, damp=.55, hang=1, max=70, plumb=True))
    rig.limit("Jaw", x=(-55, 20)); rig.layers = [moves.stalk]
    st = style("pier", look=Look(ao=.70, cav=.55, edge=.40, top=.16, cool=(.86, .92, 1.14), relief=.85))
    cr = Creature("Lanternlure", rig, st, asym="the stalk with the lantern leans over to its RIGHT, and its LEFT ear is torn short", clips=moves.CLIPS, hero=dict(clip="bite", t=1.95, yaw=-38, pitch=5, attack="bite"))
    under = lambda P, N: step(.1, -.6, N[:, 2]) * .60 * step(1.9, 2.1, P[:, 2]) + .45 * step(-.35, -.85, N[:, 0] * np.sign(P[:, 0])) + .55 * step(.40, .16, P[:, 2]); skin = slick(belly=under, seed=3)

    # ================================================================ trunk: a rack of ribs, a hollow waist, a roached back
    def barrel(P):
        q = sym(P); d = ellipsoid(P, (0, .48, 2.98), (.72, 1.18, 1.10), rot(10, 0, 0)); d = smin(d, capsule(P, (0, .95, 3.78), (0, -.45, 3.95), .30, .26), .40); d = smin(d, ellipsoid(q, (.42, .98, 3.05), (.34, .50, .80), rot(14, 0, 0)), .08); d = smin(d, capsule(P, (0, 1.42, 3.0), (0, .70, 2.02), .20, .16), .10)
        d = smin(d, capsule(P, (0, -.1, 3.2), (0, -.45, 3.38), .56, .38), .3); d = smin(d, capsule(P, (0, .9, 3.3), (0, 1.25, 3.36), .60, .50), .3)
        return d

    ribs = []
    for i in range(5):                                                                   # hoops from the backbone, back and down, then forward to the breastbone
        y = .50 - .25 * i; ribs.append([snap(barrel, v(x, y + dy, z), .012) for x, dy, z in ((.26, .04, 3.86), (.62, -.10, 3.50), (.80, -.12, 3.02), (.70, .02, 2.52), (.42, .24 + .03 * i, 2.14))])

    def chest(P):
        q = sym(P); d = smin(barrel(P), spine(P, -.55, 1.05), .05); h = None
        for k, pts in enumerate(ribs): e = curve(q, pts, [.05, .075, .085, .075, .045], 3); h = e if h is None else np.minimum(h, e)
        return smin(d, h, .045)

    def spine(P, lo=-1.9, hi=1.0):                                                                        # knuckles of the backbone
        y = np.clip(P[:, 1], -1.9, 1.0); k = np.round((y + 1.9) / .29) * .29 - 1.9; z = 4.16 - .10 * (k - .1) ** 2 + .07 * k; return np.maximum(ellipsoid(np.stack([P[:, 0], P[:, 1] - k, P[:, 2] - z], 1), (0, 0, 0), (.13, .115, .15)), np.maximum(lo - P[:, 1], P[:, 1] - hi))
    crust = lambda P: step(.60, .70, fbm(P, 1.0, 5, 2) + .20 * step(3.7, 4.2, P[:, 2]) - .02)
    cr.add("Chest", lambda P: chest(P) - growth(P, crust(P), 2.9, 4), growth_paint(skin, crust, 2.9, 4), detail=1.2)

    def hips(P):
        q = sym(P); d = capsule(P, (0, -.40, 3.38), (0, -1.35, 3.64), .37, .33); d = smin(d, ellipsoid(P, (0, -1.72, 3.52), (.46, .60, .46)), .22); d = smin(d, ellipsoid(q, (.38, -1.66, 3.18), (.28, .50, .56), rot(-16, 0, 0)), .16); return smin(d, spine(P, -2.0, -.45), .05)
    cr.add("Hips", lambda P: hips(P) - growth(P, crust(P), 2.9, 4), growth_paint(skin, crust, 2.9, 4))
    neck = lambda P: capsule(P, (0, 1.16, 3.34), (0, 2.0, 3.54), .52, .56); cr.add("Neck", neck, skin, detail=.6)

    # ---- a torn sail along the back
    for part, ys, up in (("Chest", (.72, .40, .06, -.30, -.58), (.62, 1.02, .42, .86, .50)), ("Hips", (-1.02, -1.34, -1.66), (.42, .60, .24))):
        root = [(0, y, 4.10 - .10 * (y - .1) ** 2 + .07 * y - (.02 if part == "Chest" else -.02)) for y in ys]; tips = [(.10 * (-1) ** i, y - .46 * h, z + h) for i, ((_, y, z), h) in enumerate(zip(root, up))]
        cr.add(part, fin(root, tips, .06, .55, .05, (1, 0, 0)), fin_paint(root, tips, seed=len(ys)), ball=False)

    # ---- lights along its flanks, and a mooring line with a broken end
    for part, f, ys in (("Chest", chest, (.24, -.02, -.28, -.54)), ("Hips", hips, (-.92, -1.28))):
        m = None; pts = []
        for y in ys: q = snap(f, v(.75, y, 3.62 - .04 * abs(y))); n = normal(f, q); pts.append(q); m = mesh.lathe(q - n * .06, q + n * .07, [(0, .10), (.5, .085), (1, 0)], 5) + m
        cr.add("Glow_%sLights" % part, m + m.flip(), lambda P, N, c, pts=np.array(pts, F): (lambda x: mix(mix(fillcol(P, "#eaf4ff"), hx("#3f9bff"), step(.02, .06, x)), hx("#0d2f8a"), step(.07, .11, x)))(np.sqrt(((np.abs(P * v(1, 0, 0)) + P * v(0, 1, 1))[:, None] - pts[None]) ** 2 @ np.ones(3, F)).min(1)), on=part)
        cr.pieces["Glow_%sLights" % part].groups[-1].layers[0][1].lit = 1.0
    CM = frame((0, .90, .42), (0, -.42, .9)); path = ring_on(neck, (0, 1.50, 3.40), CM, .9, 12, .06); cr.add("Neck", mesh.sweep(path, .115, 5, closed=True, ref=(0, .9, .42)), hawser(path, seed=5, twist=5.0), crease=70)
    K0 = min(path, key=lambda q: abs(q[0] - .42) + (q[2] > 3.4) * 9).astype(float); rig.add("RopeEnd", "Neck", K0, limits=dict(x=(-70, 70), y=(-30, 30), z=(-70, 70)), r=.08, dangle=dict(stiff=1.2, damp=.2, hang=1, max=60)); end = np.array([K0 + (0, .02, .06), K0 + (.03, .12, -.34), K0 + (.02, .10, -.74), K0 + (.06, .14, -1.02)])
    cr.add("RopeEnd", mesh.ball(K0, (.19, .17, .17), 6, 4), "rope", ball=False); cr.add("RopeEnd", mesh.sweep(spline(end, 2), [.10, .10, .095, .09, .10, .13, .16], 5), hawser(end, seed=6, twist=5.0), ball=False)

    # ================================================================ head
    J = lambda x, y, z: HC + v(x, y, z)

    def skull(P):
        p = P - HC; q = sym(p); d = ellipsoid(p, (0, .0, .06), (.78, .92, .58)); d = smin(d, ellipsoid(q, (.62, -.02, -.22), (.30, .56, .42)), .16)                                # cranium and jaw muscles
        a, b = v(0, .55, .02), v(0, 1.66, .04); t = np.clip((p[:, 1] - a[1]) / (b[1] - a[1]), 0, 1); c = a + (b - a) * t[:, None]; e = p - c; e[:, 0] *= .86; d = smin(d, (length(e) - (.46 - .17 * t)) * .88, .16)                    # a hound's muzzle
        d = smin(d, ellipsoid(p, (0, 1.80, .20), (.20, .16, .15)), .05); d = sub(d, ellipsoid(q, (.10, 1.95, .17), (.05, .09, .045)), .02)
        d = smin(d, capsule(q, (.16, .95, .44), (.66, .30, .56), .10, .17), .08); d = smin(d, capsule(q, (.10, .3, .62), (.42, -.5, .56), .09, .10), .09)                              # bony ridges
        d = sub(d, sphere(q, (.44, .80, .28), .19), .05); pal = -.24 - .16 * step(.9, .1, p[:, 1]) + .06 * np.sin(p[:, 1] * 9); d = smax(d, pal - p[:, 2], .05); return smin(d, capsule(p, (0, -.6, -.05), (0, .1, -.1), .52, .50), .12)
    hs = slick(belly=lambda P, N: .75 * step(-.05, -.4, P[:, 2] - HC[2]), light=(LAMP, 3.0), seed=8)

    def face(P, N, c):
        p = P - HC; q = sym(p); col = hs(P, N, c); d = ellipsoid(p, (0, 1.80, .20), (.20, .16, .15)); col = mix(col, hx("#17141b"), step(.03, .0, d)); col = mix(col, hx("#120c12"), step(.10, .0, sphere(q, (.44, .84, .28), .17)) * .9)
        return mix(col, hx("#8e6470"), step(-.55, -.85, N[:, 2]) * step(.1, .4, p[:, 1]))
    cr.add("Head", skull, face, detail=2.3)

    J0, OPEN = v(0, 2.22, 3.02), rot(-13, 0, 0); shut = lambda P: (P - J0) @ OPEN + J0; hang = lambda m: m.at(J0 - OPEN @ J0, OPEN)      # it hangs open at rest

    def jaw(P):                                                                          # a deep fish's scoop, longer and wider than the muzzle
        p = P - HC; q = sym(p); d = ellipsoid(p, (0, .92, -.86), (.96, 1.24, .66)); d = smin(d, capsule(q, (.56, -.22, -.56), (.80, .50, -.80), .20, .24), .16); rim_ = -.52 + .16 * step(.6, 1.9, p[:, 1]) + .04 * np.sin(p[:, 1] * 7); d = smax(d, p[:, 2] - rim_, .06)
        d = sub(d, ellipsoid(p, (0, .92, -.56), (.80, 1.06, .50)), .05); d = smin(d, chain(q, [(.62, .02, -.56), (.90, .70, -.55), (.68, 1.62, -.44), (0, 2.02, -.38)], [.09, .10, .11, .13], .05), .06); return d - .045 * np.clip(np.sin(np.arctan2(p[:, 0], p[:, 1] - .5) * 13 + 1.2 * np.sin(p[:, 2] * 3)), -.3, 1) * step(-.66, -.90, p[:, 2])
    js = slick(belly=lambda P, N: .85 * step(-.75, -1.25, P[:, 2] - HC[2]), light=(LAMP, 3.0), seed=11)

    def bowl(P, N, c): p = shut(P) - HC; return mix(js(P, N, c), hx("#3a1f33") * (.7 + .6 * noise(P, 2, 4))[:, None], step(.05, -.02, ellipsoid(p, (0, .92, -.56), (.80, 1.06, .50))) * step(-.45, -.60, p[:, 2]))
    jb = lambda P: step(.62, .72, fbm(P, 1.1, 14, 2) + .12 * step(-1.0, -1.5, P[:, 2] - HC[2]))
    cr.add("Jaw", lambda P: jaw(shut(P)) - growth(P, jb(P), 2.9, 13), growth_paint(bowl, jb, 2.9, 13), detail=2.0)
    low = [(.0, 1.98, .62, 0), (.30, 1.92, 1.02, 1), (.58, 1.70, .70, 1), (.76, 1.42, 1.08, 1), (.88, 1.06, .62, 1), (.90, .70, .78, 1), (.84, .36, .44, 1)]; top = [(.13, 1.62, .66, 1), (.27, 1.40, .92, 1), (.36, 1.12, .52, 1), (.43, .84, .74, 1), (.52, .52, .46, 1)]
    N1 = [needle(J(s * x, y - .02, -.52), J(s * x * .86, y - .10, -.46 + L), .062 + .02 * L, (s * .035, .05, 0)) for x, y, L, both in low for s in ((1, -1) if both else (1,))]; N2 = [needle(J(s * x, y, -.16), J(s * x * .92, y + .05, -.20 - L), .055 + .02 * L, (s * .03, .03, 0)) for x, y, L, _ in top for s in (1, -1)]
    tooth = ("bone", dict(base="#ddd6c2", root="#5a4a52")); cr.add("Jaw", hang(sum(N1, None)), tooth); cr.add("Head", sum(N2, None), tooth)
    for s in (-1, 1): cr.add("Glow_Eyes", mesh.ball(J(s * .45, .79, .28), .14, 9, 5), orb(J(s * .45, .79, .28), (s * .45, 1, .02), .15), on="Head")

    weed = ("kelp", dict(base="#2b331c", light="#4b532c")); cr.add("Jaw", hang(blade([J(-.90, .95, -.42), J(-1.02, 1.0, -.80), J(-1.02, .96, -1.35), J(-.92, 1.0, -1.85)], [.14, .26, .24, .04], side=(0, 1, 0), seed=3) + blade([J(.72, 1.50, -.42), J(.80, 1.62, -.75), J(.76, 1.60, -1.20)], [.12, .20, .04], side=(.6, -.8, 0), seed=5)), weed)

    # ---- big barnacles crowded round the root of the stalk
    fs = [cone(HC + v(*c), n, r_, h, k, plates=5, pit=.70, mouth=.46) for k, (c, n, r_, h) in enumerate((((-.40, -.10, .50), (-.55, .10, 1), .27, .40), ((.33, -.30, .50), (.45, -.35, 1), .21, .30), ((-.20, .34, .54), (-.20, .55, 1), .17, .24), ((-.12, -.52, .46), (-.1, -.8, 1), .19, .27)))]
    cr.add("Head", cones(fs), cone_paint(fs, seed=5), tris=250, ball=False)

    # ---- fins for ears
    for s, n, k in ((1, "Right", (1, 1.12, 1.0, .70)), (-1, "Left", (.95, .62, .40, .50))):
        root = [HC + v(s * x, y, z) for x, y, z in ((.52, .10, .46), (.62, -.10, .40), (.66, -.30, .24), (.62, -.44, .02))]; tips = [r + v(s * a, b, c_) * m for r, (a, b, c_), m in zip(root, ((.42, -.18, 1.02), (.92, -.52, .80), (1.02, -.86, .26), (.60, -.98, -.36)), k)]
        cr.add(n + "Ear", fin(root, tips, .07, .60, .05), fin_paint(root, tips, seed=4), ball=False); cr.add(n + "Ear", mesh.ball(HC + v(s * .58, -.18, .36), .10, 5, 3), hs, ball=False)

    # ================================================================ the stalk and the lantern
    path = spline(STALK, 3); mid = 9; R = lambda i: .20 * (1 - i / 18) ** 1.1 + .055; gn = lambda i: 1.22 if i % 3 == 0 else .92
    stalk = slick(dark="#33262a", mid="#6b4f4a", belly=lambda P, N: .8 * step(4.4, 5.8, P[:, 2]), seed=21)
    cr.add("Stalk", mesh.sweep(np.array([*path[:mid + 1], path[mid] + unit(path[mid + 1] - path[mid]) * .13]), [R(i) * gn(i) for i in range(mid)] + [R(mid) * 1.36, R(mid) * .80], 6), stalk, ball=False); cr.add("StalkTip", mesh.sweep(np.array([*path[mid - 1:], path[-1] + (.02, .05, -.09)]), [R(mid) * .8, R(mid) * .98] + [R(i + mid) * gn(i + mid) for i in range(1, len(path) - mid - 1)] + [.105, .07], 6), stalk, ball=False)
    cr.add("Stalk", blade([(.12, 2.34, 5.36), (.10, 2.04, 5.24), (.05, 1.92, 4.86), (.10, 1.96, 4.46)], [.08, .17, .20, .03], side=(1, 0, 0), seed=8), weed, ball=False)
    T = np.array(TIP, float); brass = ("verdigris", dict(amount=.55, k=.7)); L = lambda z: T + (0, 0, z)
    cr.add("Lure", mesh.ring(L(-.13), .14, .035, axis=(1, 0, 0), n=8, m=3) + mesh.ball(T, .115, 6, 4), brass, ball=False)
    cr.add("Lure", mesh.lathe(L(-.58), L(-.22), [(0, .46), (.18, .44), (.55, .22), (.75, .15), (1, .09)], 8), brass, ball=False); cr.add("Lure", mesh.lathe(L(-1.60), L(-1.34), [(0, .10), (.30, .30), (.62, .42), (1, .40)], 8), brass, ball=False)
    cr.add("Lure", sum((mesh.rod(L(-1.38) + (.37 * math.cos(a), .37 * math.sin(a), 0), L(-.54) + (.39 * math.cos(a), .39 * math.sin(a), 0), .042, n=4) for a in (math.pi / 4 + i * math.pi / 2 for i in range(4))), None), brass, ball=False)
    cr.add("Weak_Lure", mesh.lathe(L(-1.38), L(-.54), [(0, .16), (.22, .29), (.55, .30), (.85, .17), (1, .10)], 8), orb(LAMP, (0, .6, .1), .42, hot="#f2f8ff"), on="Lure")

    # ================================================================ legs, fins, tail
    def shoulder(P): d = capsule(P, (.52, 1.0, 2.98), (.70, .58, 1.80), .36, .15); d = smin(d, capsule(P, (.52, .52, 2.90), (.71, .46, 2.02), .30, .11), .05); d = smin(d, capsule(P, (.50, 1.10, 3.42), (.62, .92, 2.62), .15, .20), .08); return smin(d, capsule(P, (.70, .56, 1.80), (.71, .32, 1.92), .125, .075), .07)          # blade, triceps, point of the elbow

    def forearm(P): d = capsule(P, (.70, .58, 1.78), (.66, .92, .60), .150, .105); d = smin(d, capsule(P, (.72, .70, 1.62), (.69, .84, 1.18), .125, .06), .06); d = smin(d, capsule(P, (.70, .42, 1.62), (.66, .74, .72), .055, .05), .035); return smin(d, sphere(P, (.66, .93, .66), .145), .06)

    def thigh(P): d = capsule(P, (.50, -1.66, 3.00), (.68, -1.20, 2.08), .37, .165); d = smin(d, capsule(P, (.53, -1.98, 2.92), (.68, -1.44, 2.08), .22, .095), .05); return smin(d, sphere(P, (.69, -1.07, 2.04), .15), .06)

    def shank(P): d = capsule(P, (.68, -1.16, 2.02), (.62, -2.12, 1.04), .155, .095); d = smin(d, capsule(P, (.68, -1.38, 2.00), (.65, -1.72, 1.62), .150, .06), .07); d = smin(d, capsule(P, (.67, -1.58, 1.94), (.62, -2.28, 1.20), .055, .06), .035); return smin(d, sphere(P, (.62, -2.26, 1.14), .115), .06)
    for n, f, w in (("FrontUpper", shoulder, 1.1), ("FrontLower", forearm, 1.0), ("HindUpper", thigh, 1.1), ("HindLower", shank, 1.0)): cr.pair("*" + n, f, skin, detail=w)
    for n, root, tips in (("FrontLower", ((.71, .40, 1.72), (.70, .46, 1.46), (.69, .56, 1.20)), ((.80, -.12, 1.86), (.80, .02, 1.42), (.74, .34, 1.02))), ("HindLower", ((.66, -1.78, 1.80), (.64, -2.02, 1.52), (.62, -2.26, 1.22)), ((.74, -2.16, 2.12), (.72, -2.52, 1.76), (.66, -2.62, 1.28)))): cr.pair("*" + n, fin(root, tips, .05, .60, .03, (1, 0, 0)), fin_paint(root, tips, seed=6))
    for e in ("Front", "Hind"):
        f, cl = toes(rig, "Right%sPaw" % e, .42, .86 if e == "Front" else .76, .125, 4, .48, 1.12, heel=(.70, .36, .27), split=.02, web=.05); cr.pair("*%sPaw" % e, f, skin, detail=1.7); cr.pair("*%sPaw" % e, cl, "claw")
    cr.add("Tail", lambda P: curve(P, [(0, -2.2, 3.46), (0, -2.75, 3.30), (0, -3.25, 3.35), (0, -3.6, 3.62)], [.17, .12, .09, .06], 4), skin)
    root = [(0, -3.05, 3.42), (0, -3.32, 3.46), (0, -3.52, 3.60), (0, -3.46, 3.50), (0, -3.22, 3.32)]; tips = [(0, -3.10, 4.02), (0, -3.72, 4.38), (0, -4.22, 4.02), (0, -4.08, 3.42), (0, -3.60, 3.0)]
    cr.add("Tail", fin(root, tips, .06, .60, .04, (1, 0, 0)), fin_paint(root, tips, seed=9))
    return cr
