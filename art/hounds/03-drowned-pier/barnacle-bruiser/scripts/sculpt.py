"""Barnacle Bruiser: a drowned bulldog.  Two whelk shells have grown over its ears and curl round like a ram's horns, and its underjaw juts out past its nose."""
from kit import *
from pierlib import *
import moves

HC = v(0, 2.86, 4.10)                                                                    # middle of the skull


def make():
    rig = quadruped(shoulder=5.2, length=.86, width=.62, leg=.54, hip=1.05, head=1.1, stance="bear", tail=True, paw=.86)
    for n, p in dict(Root=(0, .75, 3.15), Spine=(0, -.50, 3.40), Neck=(0, 1.55, 3.48), Head=(0, 2.44, 4.00), Jaw=(0, 2.76, 3.57), Tail=(0, -2.10, 3.72)).items(): rig.move(n, at=p)
    for s, n in ((-1, "Left"), (1, "Right")):
        for q, p in dict(FrontUpper=(1.00, 1.16, 2.72), FrontLower=(1.19, 1.02, 1.62), FrontPaw=(1.06, 1.38, .62), HindUpper=(.58, -1.50, 3.05), HindLower=(.90, -1.02, 1.92), HindPaw=(.80, -1.82, .78)).items(): rig.move(n + q, at=(s * p[0], *p[1:]))
    for j, r in dict(Neck=.80, Head=.62, Jaw=.26, Tail=.16, Spine=.78).items(): rig.j[j]["r"] = r
    st = style("pier", look=Look(ao=.72, cav=.55, edge=.40, top=.16, cool=(.84, .96, 1.12), relief=.85))
    cr = Creature("Barnacle Bruiser", rig, st, asym="its LEFT eye is grown over by a barnacle with a light inside", clips=moves.CLIPS, hero=dict(clip="bite", t=1.52, yaw=-36, pitch=5, attack="bite"))

    # ================================================================ trunk
    def chest(P):
        q = sym(P); d = ellipsoid(P, (0, .82, 3.02), (1.34, 1.34, 1.62), rot(22, 0, 0)); d = smin(d, ellipsoid(P, (0, .36, 4.42), (.86, .74, .74)), .40); d = smin(d, ellipsoid(q, (.44, 1.92, 2.50), (.64, .56, .92), rot(12, 0, 0)), .30)
        d = smin(d, ellipsoid(q, (1.04, 1.14, 3.05), (.54, .78, 1.02), rot(16, 0, 0)), .20); d = smin(d, capsule(P, (0, .1, 3.45), (0, -.55, 3.42), 1.02, .74), .45); d = smin(d, capsule(P, (0, 1.1, 3.4), (0, 1.60, 3.45), .98, .84), .30)
        return d + .055 * np.clip(np.sin(P[:, 1] * 6.4 + P[:, 2] * 1.1), -1, 1) * step(.7, .2, P[:, 1]) * step(4.2, 3.5, P[:, 2]) * step(.35, .8, q[:, 0])
    white = lambda P, N: step(1.45, 2.0, P[:, 1] - .30 * (P[:, 2] - 2.7)) * step(4.2, 3.4, P[:, 2]) + .95 * step(1.75, .35, P[:, 2]) + .62 * step(2.0, 1.5, P[:, 2]) * step(.9, .5, np.abs(P[:, 0]))
    coat = hide(patch=white, seed=3)
    crest = lambda P: np.clip(step(.52, .62, fbm(P, .95, 5, 2) + .36 * step(4.0, 5.0, P[:, 2]) - .10), 0, 1)
    cr.add("Chest", lambda P: chest(P) - growth(P, crest(P), 2.8, 4) + lumps(P, 2, .04, 1.6), growth_paint(coat, crest, 2.8, 4), detail=1.0)

    # ---- the crust on its back: a low plate of old growth with a few big barnacles, lit from inside
    spots = [((.12, .02, 5.1), .46, .60), ((-.52, -.26, 4.9), .34, .42), ((.60, -.40, 4.7), .29, .36), ((-.62, .50, 4.8), .28, .30), ((.02, -.74, 4.7), .28, .36)]; big = []
    for i, (p, r, h) in enumerate(spots): c = snap(chest, v(*p)); n = unit(normal(chest, c) + v(0, -.22, .25)); big.append(cone(c - n * .03, n, r, h, i))
    edge = lambda P: 4.38 + .16 * np.sin(P[:, 1] * 4.1) + .14 * np.sin(P[:, 0] * 5.3 + 1) + .46 * np.abs(P[:, 1] + .22) ** 1.7
    plate_ = lambda P: np.maximum(smax(chest(P) - .07, edge(P) - P[:, 2], .08), -(chest(P) + .06)); old = lambda P: step(.42, .56, fbm(P, 1.7, 17, 2)); near_ = cones(big)
    cr.add("Armor_Crust", lambda P: smin(plate_(P) - growth(P, old(P), 3.4, 9) * step(.02, .12, near_(P)), near_(P), .05), lambda P, N, c: mix(growth_paint(hide(dark="#4a4a3a", mid="#77705a", blotch="#2e3428", seed=2), old, 3.4, 9)(P, N, c), cone_paint(big, seed=4)(P, N, c), step(.05, .02, near_(P))), on="Chest", detail=1.6)
    for g in big[:3]: cr.add("Weak_Lamps", mesh.lathe(g.c - g.n * .10, g.c + g.n * g.h * .70, [(0, g.r * .22), (.8, g.r * .29), (1, 0)], 5), orb(g.c, g.n, g.r * .34), on="Chest")

    # ---- a hawser for a collar, driven through with brass boat nails
    body = lambda P: smin(chest(P), capsule(P, (0, 1.45, 3.45), (0, 2.4, 3.9), .90, .72), .2); CM = frame((0, .86, .50), (0, -.5, .86)); path = ring_on(body, (0, 1.72, 3.22), CM, 1.5, 18, .10)
    cr.add("Armor_Collar", mesh.sweep(path, .23, 6, closed=True, ref=(0, .86, .5)), hawser(path, seed=5), on="Chest", crease=70); nails = None
    for x in (-1.02, -.56, .0, .56, 1.02):
        p = min((q.astype(float) for q in spline(np.concatenate([path, path[:1]]), 6) if q[2] < 3.5), key=lambda q: abs(q[0] - x)); d = p - np.array([0, 1.1, 3.25]); d[0] *= .55; o = unit(d); nails = mesh.lathe(p + o * .02, p + o * .72, [(0, .08), (.34, .16), (1, 0)], 4) + nails
    cr.add("Armor_Collar", nails, ("verdigris", dict(base="#80602f", green="#4a7a70", amount=.55, k=.45)))

    def hips(P):
        q = sym(P); d = capsule(P, (0, -.45, 3.40), (0, -1.25, 3.72), .74, .72); d = smin(d, ellipsoid(P, (0, -1.52, 3.62), (.80, .68, .70)), .30); return smin(d, ellipsoid(q, (.52, -1.46, 3.05), (.42, .62, .80), rot(-12, 0, 0)), .25)
    cr.add("Hips", lambda P: hips(P) - growth(P, crest(P), 2.8, 4) + lumps(P, 3, .04, 1.6), growth_paint(coat, crest, 2.8, 4), detail=.8)

    # ================================================================ neck
    neck = lambda P: smin(smin(capsule(P, (0, 1.45, 3.45), (0, 2.55, 3.98), .90, .72), torus(P, (0, 1.95, 3.54), .74, .17, frame((0, .9, .25), (0, 0, 1))), .10), ellipsoid(P, (0, 1.95, 2.92), (.40, .42, .40)), .22)
    cr.add("Neck", lambda P: neck(P) + lumps(P, 5, .03, 2), hide(patch=lambda P, N: step(3.7, 3.2, P[:, 2]), seed=6), detail=.5)

    # ================================================================ head
    def folds(p, q):                                                                     # thick wrinkles over the nose, round the muzzle and under the eyes
        return seg_sdf([(v(0, 1.17, .47), v(.30, 1.10, .38), .13, .14), (v(.30, 1.10, .38), v(.60, .92, .10), .14, .13), (v(.60, .92, .10), v(.80, .74, -.26), .13, .07), (v(.52, .72, .16), v(.84, .50, -.06), .09, .10), (v(.84, .50, -.06), v(.92, .24, -.36), .10, .05), (v(0, .94, .80), v(.34, .84, .78), .10, .08)], .6)(q)

    def skull(P):
        p = P - HC; q = sym(p); d = ellipsoid(p, (0, -.05, .18), (.86, .92, .74)); d = smin(d, ellipsoid(q, (.62, .22, -.22), (.42, .62, .56)), .22); d = smax(d, p[:, 2] - .84 + .10 * p[:, 1], .16)
        d = smin(d, box(p, (0, .82, .02), (.60, .46, .36), .26), .20); d = smin(d, ellipsoid(q, (.24, 1.22, -.02), (.30, .22, .27)), .10)
        d = smin(d, ellipsoid(q, (.44, .86, -.38), (.26, .46, .38), rot(0, -10, 0)), .10); d = smin(d, folds(p, q), .045)
        d = smin(d, capsule(q, (.12, .98, .56), (.74, .66, .72), .17, .19), .08)                                       # brow
        d = sub(d, ellipsoid(q, (.40, 1.12, .40), (.15, .30, .115), rot(0, 18, 0)), .05); d = smin(d, ellipsoid(p, (0, 1.36, .26), (.27, .17, .19)), .04); d = sub(d, ellipsoid(q, (.13, 1.52, .23), (.065, .09, .06)), .03)
        d = sub(d, box(q, (0, 1.42, -.22), (.022, .2, .30), .02), .03); d = smax(d, plane(p, (0, .8, -.46 ), (0, .05, -1)) - .22 * step(.30, .48, q[:, 0]) * step(1.25, .95, p[:, 1]), .05)
        d = sub(d, ellipsoid(p, (0, .92, -.46), (.42, .50, .14)), .05); return smin(d, capsule(p, (0, -.75, -.05), (0, .1, -.1), .72, .66), .12)
    white_h = lambda P, N: step(.42, .14, np.abs(P[:, 0] + .10)) * step(.3, .8, P[:, 1] - HC[1]) + step(.45, .75, P[:, 1] - HC[1]) * step(.42, .12, P[:, 2] - HC[2])
    face0 = hide(patch=white_h, seed=8)

    def face(P, N, c):
        p = P - HC; q = sym(p); col = face0(P, N, c); d = ellipsoid(p, (0, 1.36, .26), (.27, .17, .19)); col = mix(col, hx("#1b2226") * (.8 + .5 * noise(P, 8, 2))[:, None], step(.035, .005, d)); col = mix(col, hx("#a9bcc4"), step(.02, .0, d) * step(.6, .95, N[:, 2]) * .5)
        e = ellipsoid(q, (.40, 1.06, .40), (.17, .30, .13), rot(0, 18, 0)); col = mix(col, hx("#0d1216"), step(.09, .0, e) * .9); m = ellipsoid(p, (0, .92, -.46), (.42, .50, .14)); return mix(col, hx("#241a22"), step(.06, .01, m) * step(.2, -.2, N[:, 2]))
    hb = lambda P: step(.56, .66, fbm(P, 1.1, 9, 2) + .22 * step(.45, .85, P[:, 2] - HC[2]) - .02) * step(.85, .6, P[:, 1] - HC[1])
    cr.add("Head", lambda P: skull(P) - growth(P, hb(P), 3.4, 6), growth_paint(face, hb, 3.4, 6), detail=2.4)

    # ---- the underjaw
    def jaw(P):
        p = P - HC; q = sym(p); d = chain(q, [(.40, -.05, -.56), (.50, .75, -.86), (.42, 1.45, -.86)], [.21, .29, .33], .12); d = smin(d, ellipsoid(p, (0, 1.42, -.88), (.60, .40, .36)), .16); d = smin(d, ellipsoid(p, (0, .70, -.98), (.50, .85, .24)), .14)
        d = smin(d, capsule(q, (.0, 1.72, -.62), (.50, 1.52, -.60), .13, .14), .07); d = smin(d, capsule(q, (.50, 1.52, -.60), (.66, .80, -.62), .14, .10), .07); return sub(d, ellipsoid(p, (0, .95, -.60), (.40, .60, .17)), .06)
    jb = lambda P: step(.55, .66, fbm(P, 1.3, 12, 2) + .30 * step(-.86, -1.12, P[:, 2] - HC[2]) - .04)
    jaw0 = hide(patch=lambda P, N: np.ones(len(P), F), seed=11)

    def chops(P, N, c): p = P - HC; col = jaw0(P, N, c); return mix(col, hx("#241a22"), step(.05, .0, ellipsoid(p, (0, .95, -.60), (.40, .60, .17))))
    cr.add("Jaw", lambda P: jaw(P) - growth(P, jb(P), 3.4, 13), growth_paint(chops, jb, 3.4, 13), detail=1.6)
    J = lambda x, y, z: HC + v(x, y, z); tusk = lambda s, L: mesh.sweep([J(s * .47, 1.52, -.66), J(s * .56, 1.66, -.38), J(s * .57, 1.70, -.14 + .3 * (L - 1)), J(s * .50, 1.67, .12 * L)], [.16, .16, .115, .02], 6)
    cr.add("Jaw", tusk(1, 1.25) + tusk(-1, 1.0), "bone")
    cr.add("Jaw", mesh.teeth([(J(x, y, -.58), J(x * .98, y + .03, z), w, w * .8) for x, y, z, w in ((-.24, 1.72, -.32), (.02, 1.78, -.36), (.26, 1.72, -.30), (.62, 1.14, -.34), (-.62, 1.14, -.32), (.63, .84, -.40), (-.63, .84, -.40))]) if False else mesh.teeth([(J(x, y, -.58), J(x * .98, y + .03, z), w, w * .8) for x, y, z, w in ((-.24, 1.72, -.32, .085), (.02, 1.78, -.36, .08), (.26, 1.72, -.30, .085), (.62, 1.14, -.34, .075), (-.62, 1.14, -.32, .075), (.63, .84, -.40, .07), (-.63, .84, -.40, .07))]), "bone")
    cr.add("Head", mesh.teeth([(J(s * x, y, -.28), J(s * x * .96, y + .02, z), w, w) for s in (-1, 1) for x, y, z, w in ((.13, 1.28, -.60, .07), (.34, 1.20, -.74, .085))]), "bone")

    # ---- eyes: one of its own, one barnacle
    cr.add("Glow_Eyes", mesh.ball(J(.40, .93, .385), (.15, .12, .125), 8, 5), orb(J(.40, .93, .385), (.10, 1, .02), .145, slit=.16), on="Head")
    lid = cone(J(-.41, .76, .36), v(-.20, 1, .08), .43, .50, 3, pit=.80, mouth=.44); cr.add("Head", lambda P: lid(P), cone_paint([lid], seed=7), tris=130, ball=False); cr.add("Glow_BlindEye", mesh.lathe(lid.c + lid.n * .02, lid.c + lid.n * .24, [(0, .12), (.8, .13), (1, 0)], 6), orb(lid.c, lid.n, .15), on="Head")

    # ================================================================ whelk shells
    C = J(0, -.16, .34); a = [20, 66, 114, 162, 210, 258, 304, 348]; R = [.86, .86, .84, .84, .84, .86, .95, 1.12]; X = [1.03, 1.02, 1.04, 1.04, 1.03, 1.04, 1.16, 1.37]
    pts = [C + v(x, r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for t, r, x in zip(a, R, X)]; T0 = unit(pts[0] - pts[1])
    HM = np.stack([unit(np.cross(np.cross(T0, v(1, 0, 0)), T0)), unit(np.cross(T0, v(1, 0, 0))), T0], 1)                     # sideways, along the lip, out of the mouth

    def oval(P, shift=0):                                                                # a teardrop: wide where it meets the whorl, drawn out into a spout in front
        q = (P - pts[0] - T0 * shift) @ HM; y = q[:, 1]; w = .33 - .20 * np.clip(y * 1.35, -.35, 1.2) ** 2 * (y > 0); return np.sqrt((q[:, 0] / np.maximum(w, .10)) ** 2 * .2 + (y / .54) ** 2 * .2) - .447, q[:, 2]
    hole = lambda P: (lambda e, z: smax(e * .75 + .045, -z - .42 + np.clip(-e, 0, 1) * 0, .1) + .10 * np.clip(-z, 0, .5))(*oval(P))

    def cut(P, d, t):
        e, z = oval(P); lip = np.sqrt((e * .8 - .015) ** 2 + (z - .0) ** 2) - .085; m = sub(smin(smax(d, z - .06, .05), lip, .20), hole(P), .05); return np.where(t < .35, m, d)                   # only the mouth end is cut: the plane would take the tip off as well
    shell = Whelk(pts, [(0, .46), (.14, .58), (.40, .54), (.65, .42), (.85, .27), (1, .03)], step=.80, flat=.88, knobs=6, cut=cut, seed=2)
    sb = lambda P: step(.60, .68, fbm(P, 1.5, 21, 2) + .10 * step(4.6, 3.4, P[:, 2]))
    # both mouths are plugged by barnacles that grew out of them; open ones looked like the ears of a teddy bear from the front
    lipw = HM[:, 1]; side = HM[:, 0]; fs = [cone(pts[0] - T0 * .30 - lipw * .02, T0 + .10 * side, .43, .74, 31, plates=6, pit=.60, mouth=.44), cone(pts[0] - T0 * .20 + lipw * .36, T0 + .55 * lipw, .21, .44, 32, plates=5, pit=.65, mouth=.46), cone(pts[0] - T0 * .20 - lipw * .36, T0 - .50 * lipw, .24, .46, 33, plates=5, pit=.65, mouth=.46)]
    plug = cones(fs, .03); p0, p1 = growth_paint(shell.paint(mouth=hole, seed=2, pearl="#5a5150", deep="#10151f"), sb, 4.2, 22), cone_paint(fs, seed=9)
    cr.pair("Armor_*Shell", lambda P: np.maximum(smin(shell(P) - growth(P, sb(P), 4.2, 22), plug(P), .04), .10 - length(P - v(1.11, 2.07, 3.13))), lambda P, N, c: mix(p0(P, N, c), p1(P, N, c), step(.035, -.005, plug(P))), on="Head", detail=2.9, focus=lambda P: .9 * step(.80, .50, length(P - pts[0])))

    # ================================================================ weed
    K0 = snap(chest, v(-1.0, .02, 4.22), -.10); rig.add("Kelp", "Root", K0, limits=dict(x=(-60, 60), y=(-30, 30), z=(-60, 60)), r=.08, dangle=dict(stiff=1.1, damp=.22, hang=.75, max=50)); W = lambda *q: [snap(chest, v(*p), .05) if p[2] > 2.6 else v(*p) for p in q]
    weed = ("kelp", dict(base="#2b331c", light="#4b532c", dark="#14170d")); cr.add("Kelp", mesh.ball(K0, (.20, .22, .20), 6, 3), weed, ball=False)
    cr.add("Kelp", blade(W((-1.0, .05, 4.22), (-1.3, .0, 3.7), (-1.5, -.05, 3.0), (-1.40, .02, 2.2), (-1.34, -.02, 1.70)), [.16, .36, .42, .30, .05], side=(0, 1, 0), seed=1) + blade(W((-1.0, -.10, 4.22), (-1.2, -.32, 3.6), (-1.36, -.46, 2.95), (-1.30, -.46, 2.35)), [.14, .32, .30, .05], side=(0, 1, .2), seed=2), weed, ball=False)
    cr.add("Jaw", blade([J(.20, 1.55, -1.10), J(.22, 1.62, -1.5), J(.14, 1.58, -1.95)], [.20, .26, .04], seed=3) + blade([J(-.12, 1.45, -1.12), J(-.16, 1.44, -1.45), J(-.22, 1.50, -1.70)], [.18, .20, .04], seed=5), weed)

    # ================================================================ legs
    up = shapes.limb(rig, "RightFrontUpper", .52, .42, .10, .25, (.05, .1, 0)); lo = shapes.limb(rig, "RightFrontLower", .42, .37, .04, .30, (.10, -.1, 0))
    cr.pair("*FrontUpper", up, coat); fb = lambda P: step(.55, .66, fbm(P, 1.4, 31, 2) + .34 * step(.55, .05, np.abs(P[:, 2] - 1.55 - .3 * np.sin(P[:, 0] * 3))) - .10); cr.pair("*FrontLower", lambda P: lo(P) - growth(P, fb(P), 3.4, 32), growth_paint(coat, fb, 3.4, 32))
    cr.pair("*HindUpper", shapes.limb(rig, "RightHindUpper", .50, .34, .14, .28, (0, -.2, 0)), coat); cr.pair("*HindLower", shapes.limb(rig, "RightHindLower", .34, .27, .04, .3, (0, -.3, 0)), coat)
    sock = hide(patch=lambda P, N: .95 * step(1.75, .35, P[:, 2]), seed=3, brindle=.3)
    for e, w, L, r in (("Front", .52, .80, .20), ("Hind", .43, .66, .165)): f, cl = toes(rig, "Right%sPaw" % e, w, L, r); cr.pair("*%sPaw" % e, f, sock, detail=1.7); cr.pair("*%sPaw" % e, cl, "claw")
    cr.add("Tail", shapes.dog_tail(rig, "stub", .45, 1.6), coat)
    return cr
