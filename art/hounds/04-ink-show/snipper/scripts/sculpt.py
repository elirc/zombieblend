"""Snipper: a small performing dog of cut paper.  Two pairs of pinking shears are its muzzle, their finger loops stand up as its ears, and its short, hunched back is a stack of pleated paper capes with the same zigzag hems."""
from kit import *
from cutlib import *
from pink import *
import moves

S = 2.8
SHO, ELB, WRI = (.48, .42, 1.76), (.56, .20, 1.12), (.58, .36, .44)
HIP, KNE, ANK = (.44, -.78, 1.72), (.55, -.42, 1.18), (.58, -.94, .66)
SPI, NCK, HED, JAWP = (0, -.22, 1.98), (0, .82, 2.14), (0, 1.06, 2.36), (0, 1.30, 2.40)
T0, J0 = math.radians(5), math.radians(-19); ax_ = lambda a: (np.array([0, math.cos(a), math.sin(a)]), np.array([0, -math.sin(a), math.cos(a)])); EU, EV = ax_(T0); JU, JV = ax_(J0)
hd = lambda u, v, x=0.0: E(JAWP) + EU * u + EV * v + X * x                                  # head axes, from the pivot: along the muzzle, up
jd = lambda u, v, x=0.0: E(JAWP) + JU * u + JV * v + X * x                                  # the same for the lower jaw


def skeleton():
    g = Rig("quad", S); g.size = dict(shoulder=S, length=.8, width=.8, leg=.62, hip=.98, belly=1.25, bulk=1.0, chest_y=SHO[1], hip_y=HIP[1], head=1.0, paw=1.0, stance="dog")
    g.add("Root", None, (0, .30, 1.92), "Chest", dict(x=(-60, 60), y=(-180, 180), z=(-100, 100)), r=.4)
    g.add("Spine", "Root", SPI, "Hips", dict(x=(-26, 26), y=(-14, 14), z=(-14, 14)), r=.4)
    add_head(g, "Root", NCK, HED, JAWP, (.28, .28, .2)); g.limit("Neck", x=(-50, 60), y=(-40, 40), z=(-30, 30)); g.limit("Head", x=(-45, 60), y=(-40, 40), z=(-40, 40)); g.limit("Jaw", x=(-62, 27), y=(-4, 4), z=(-4, 4))
    m = lambda q, s: (s * q[0], q[1], q[2])
    for s, n in ((-1, "Left"), (1, "Right")):
        ph = 0.0 if s < 0 else .5
        add_leg(g, n + "Front", "Root", m(SHO, s), m(ELB, s), m(WRI, s), (.2, .16, .14), .42, "Paw", phase=(ph + .10) % 1, hinge=(1, 0, 0))
        add_leg(g, n + "Hind", "Spine", m(HIP, s), m(KNE, s), m(ANK, s), (.2, .16, .14), .50, "Paw", phase=ph, hinge=(1, 0, 0))
    g.add("Tail", "Spine", (0, -1.02, 1.96), limits=dict(x=(-60, 60), y=(-30, 30), z=(-40, 40)), r=.12, dangle=dict(stiff=1.5, damp=.25, hang=0, max=28))
    return g


def make():
    rig = skeleton(); st = style("ink", look=Look(ao=.45, cav=.0, edge=.0, top=.16, cool=(1, .95, .90), steps=0, relief=.2))
    cr = Creature("Snipper", rig, st, size="S", asym="the loop that is its RIGHT ear is snapped open", hero=dict(clip="bite", t=.72, yaw=-52, pitch=4), clips=dict(walk=dict(pace=1.9, stride=.72, lift=1.15, neck=0, head=0, jaw=0), bite=moves.bite, howl=moves.howl, death=moves.death)); rig.layers = [moves.snips]
    B = lambda n, m, p, on=None, **k: cr.add(n, m, p, on=on, **{"crease": 20, "ball": False, **k})
    D = lambda n, m, p, on=None, **k: (cr.pair if "*" in n else cr.add)(n, m if "*" in n else m + m.flip(), p, on=on, **{"crease": 20, "ball": False, **k})

    # ---- body: a papier-mache core under five capes, with red light between them
    core = lambda L: mesh.loft([[(x * w, y, z + s * h) for x, s in ((-.55, -1), (.55, -1), (1, -.3), (.92, .45), (.4, 1), (-.4, 1), (-.92, .45), (-1, -.3))] for y, z, w, h in L])
    skin = lambda P, N, c: mix(pulp(P, "#cdbb90", 3)[0], hx(BLACK), np.maximum(step(-.86, -.92, P[:, 1]), np.maximum(step(.53, .62, dry(P, (0, 1, -.2), 8, 11, .5)) * step(.40, .52, fbm(P, 1.6, 9, 2)) * .85, on(np.abs(((P[:, 2] - 1.17 - .10 * np.abs((P[:, 1] / .26) % 2 - 1)) / .16) % 1 - .5) * .16 - .022) * (P[:, 2] < 1.66) * .9)))
    B("Chest", core([(1.00, 2.00, .26, .30), (.78, 1.88, .46, .56), (.36, 1.87, .62, .70), (-.18, 1.98, .54, .62), (-.34, 1.98, .44, .54)]), skin); B("Hips", core([(-.10, 1.98, .42, .52), (-.36, 1.96, .52, .58), (-.80, 1.79, .56, .56), (-1.14, 1.70, .30, .42)]), lambda P, N, c: rump(P, N, c))
    core_skin = skin
    def rump(P, N, c):
        """The papier-mache core; behind, under the tail, pinked bands from side to side."""
        x = np.abs(P[:, 0]); h = P[:, 2] + .13 * (np.abs((x / .13) % 2 - 1) - .5); f = (h / .30) % 1; col = core_skin(P, N, c); back = P[:, 1] < -.95; col = mix(col, hx(CREAM), on(np.abs(f - .5) * .30 - .030) * back * .95); return mix(col, hx(RED), on(np.abs(f - .74) * .30 - .022) * back * .95)
    capes = [("Chest", (1.12, 2.10), (-1, .20), (.33, .36), (.60, .66), .46, "#a3241b", CREAM, None, 128), ("Chest", (.90, 1.98), (-1, .16), (.42, .46), (.72, .78), .54, BLACK, CREAM, None, 112), ("Chest", (.48, 2.04), (-1, .06), (.54, .58), (.82, .86), .58, "#d3c190", BLACK, BLACK, 108), ("Chest", (.10, 2.08), (-1, -.10), (.56, .60), (.86, .84), .60, BLACK, CREAM, None, 104),
             ("Hips", (-.30, 2.04), (-1, -.34), (.56, .60), (.84, .82), .62, "#a3241b", CREAM, None, 104), ("Hips", (-.66, 1.92), (-1, -.72), (.52, .52), (.80, .78), .66, BLACK, CREAM, None, 124)]
    for i, (part, c, d, r0, r1, L, base, line, text, half) in enumerate(capes): k = Cape(c, d, r0, r1, L, n=9 if i else 8, amp=.24 if i else .17, half=half); B(part, k.mesh(), coat(k, base, line, seed=i + 1, text=text))

    for i, (a, b, w0, w1, base, line, text) in enumerate((((.72, 1.42), (.90, 1.06), .30, .43, BLACK, CREAM, None), ((.90, 1.68), (1.06, 1.32), .30, .43, "#a3241b", CREAM, None), ((1.01, 1.96), (1.17, 1.58), .26, .39, "#d3c190", BLACK, BLACK))): k = Bib(a, b, w0, w1, amp=.17, pleat=.035); B("Chest", k.mesh(), k.paint(base, line, 50 + i, text))      # the front of a stage shirt
    # light behind the cut edges: darts snipped into the flanks, and a glow deep under three of the hems
    def dart(y0, y1, z0, tipy, tipz, x0, x1): return mesh.loft([[(x0, y0, z0), (x0, y1, z0), (x0, tipy, tipz)], [(x1, y0, z0 + .02), (x1, y1, z0 + .02), (x1, tipy, tipz - .04)]])
    D("Glow_Darts", sum((dart(y - .10, y + .10, 1.36, y - .02, 1.84, .40, x) for y, x in ((.10, .572), (-.13, .55), (-.36, .52))), None), lamp((0, -.1, 1.5), .9, 4), on="Chest")
    for part, i in (("Chest", 2), ("Chest", 3), ("Hips", 4)):
        _, c, d, r0, r1, L, *_, half = capes[i]; k = Cape(c, d, E(r0) - .02, E(r1) - .085, L * .72, n=4, amp=0, half=half - 8, pleat=0, thick=.03); B("Glow_%s" % ("Coat" if part == "Chest" else "Rump"), k.mesh(), lamp((0, c[0] - .5, 2.0), 1.6, i, power=.6), on=part)

    # ---- neck
    B("Neck", mesh.loft([[(r * math.sin(a), y - .35 * r * math.cos(a), z + r * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]] for y, z, r in ((.68, 2.08, .34), (.94, 2.24, .37), (1.16, 2.38, .32))]), "dark")

    # ---- head: a black papier-mache mask between the shears
    SEC = [(-.52, -.06, .42, .22, 1), (-.28, -.20, .74, .43, 1.6), (.06, -.18, .96, .54, 2.2), (.30, -.04, .88, .53, 2.4), (.86, .02, .33, .33, 1.2), (1.32, .03, .31, .25, .9), (1.74, .01, .26, .20, .6)]
    ring_ = lambda u, a, b, w, k: [(-w * .8, a), (w * .8, a), (w, (a + b) / 2), (w * .86, b - .10 * k), (w * .40, b), (-w * .40, b), (-w * .86, b - .10 * k), (-w, (a + b) / 2)]
    def skull(P, N, c):
        """Black papier-mache with a few strokes of a dry brush drawn back from the nose over the forehead."""
        q = P - E(JAWP, F); u, v_ = q @ EU.astype(F), q @ EV.astype(F); col = pulp(P, "#1f1814", 7, 3.0, .6)[0]; s = dry(P, EU, 9, 13, .5); x = np.abs(P[:, 0]); top = step(.25, .55, v_ - .30 + .25 * (u < .3)); return mix(col, hx(CREAM), step(.56, .66, s) * step(.30, .06, np.abs(x - .16 - .10 * np.clip(.8 - u, 0, 1))) * top * .85)
    B("Head", mesh.loft([[hd(q[0], v_, x) for x, v_ in ring_(*q)] for q in SEC]), skull)
    B("Head", mesh.loft([[hd(u, v0, -w), hd(u, v0, w), hd(u, v1, w * .8), hd(u, v1, -w * .8)] for u, v0, v1, w in ((1.60, .02, .27, .15), (1.84, -.01, .345, .215), (2.06, -.01, .33, .195), (2.16, .07, .22, .11))]), "#14100d")      # it sits on the very end, like a dog's
    B("Head", mesh.rod(E(JAWP) - X * .42, E(JAWP) + X * .42, .10, n=5), "dark"); B("Jaw", mesh.rod(E(JAWP) - X * .53, E(JAWP) + X * .53, .13, n=6), "dark")
    # eyes lie on the two sloping sides of the brow; s runs up the slope, t forward along it
    fa, fb = (ring_(*SEC[3]), SEC[3][0]), (ring_(*SEC[4]), SEC[4][0]); cor = [hd(fa[1], fa[0][3][1], fa[0][3][0]), hd(fa[1], fa[0][4][1], fa[0][4][0]), hd(fb[1], fb[0][3][1], fb[0][3][0]), hd(fb[1], fb[0][4][1], fb[0][4][0])]; fn = unit(np.cross(cor[2] - cor[0], cor[1] - cor[0])).astype(float); fn = fn if fn[0] > 0 else -fn
    face = lambda s, t, h=0.0: (cor[0] * (1 - s) + cor[1] * s) * (1 - t) + (cor[2] * (1 - s) + cor[3] * s) * t + fn * h
    eye = [(-.30, .10), (.40, .16), (1.02, .66), (.50, .74), (-.16, .52)]; D("Glow_Eyes", mesh.loft([[face(s, t, -.04) for s, t in eye], [face(s, t, .035) for s, t in eye]]), "eye", on="Head")
    brow = [(-.75, -.28, .26), (.42, .02, .17), (1.36, .84, .10), (1.02, .92, .05), (.30, .30, .09), (-.42, .10, .11)]; D("Head", mesh.loft([[face(s, t, h - .03) for s, t, h in brow], [face(s, t, h + .03) for s, t, h in brow]]), lambda P, N, c: tint(P, "#ddcca2") * (.84 + .24 * noise(P, 5, 12))[:, None])

    # upper blades, with their short loops hanging down as jowls
    def blade(at, axis, x0, x1, out, holes, thick):
        u, w = axis; d = unit(E([(x1 - x0) / 2.6, 0, 0]) + u).astype(float); return Card(out, holes, thick, E(at) + X * x0, d, w)
    loop = lambda c, a, b, n, a0=0, a1=360, turn=0.0: [(c[0] + a * math.cos(t) * math.cos(turn) - b * math.sin(t) * math.sin(turn), c[1] + a * math.cos(t) * math.sin(turn) + b * math.sin(t) * math.cos(turn)) for t in np.radians(np.linspace(a0, a1, n))]
    teeth_ = lambda u0, u1, n, v0, dep, lean, fang: [(a, b) for a, b in zig(u0, u1, n, v0, dep, lean, [(n - 2, fang)])]
    jo = loop((-.27, -.84), .24, .33, 10, 128, 418)                                      # anticlockwise from its upper left round the bottom to its upper right
    up = [(2.05, -.06), (1.74, .21), (.62, .37), (.20, .33), (-.20, .22), (-.31, .0), (-.25, -.24), (-.33, -.44)] + jo + [(.0, -.40), (.18, -.22), (.46, -.05)] + teeth_(.50, 1.88, 8, -.05, -.125, .1, 1.9)[1:]
    ub = blade(JAWP, (EU, EV), .43, .15, up, [loop((-.27, -.86), .115, .19, 8)[:-1]], .08); D("Head", ub.mesh(), shear(ub, up[:3] + [(-.2, .22)], -.05, 21, loop_v=-.36))
    # ---- lower jaw: the other halves, outside the first, and their long loops: the ears
    lo = teeth_(.50, 1.80, 8, .04, .125, .1, 1.7) + [(1.99, .07), (1.68, -.20), (.62, -.36), (.16, -.32), (-.18, -.20), (-.28, .02), (-.16, .23), (.10, .26), (.36, .12)]
    lb = blade(JAWP, (JU, JV), .55, .22, lo, [], .08); D("Jaw", lb.mesh(), shear(lb, [(1.99, .07), (1.68, -.20), (.62, -.36), (.16, -.32)], .04, 23, up=-1))
    ear_dir = unit(E([.26, -.52, 1.0])).astype(float); side_ = E([.60, -.66, 0]); ec = lambda out, holes: Card(out, holes, .10, E(JAWP) + X * .60, ear_dir, side_)
    ro = loop((1.26, -.04), .56, .46, 17, 196, 524); ro[8] = (2.02, -.02)
    whole = [(-.16, .13), (-.16, -.13), (.40, -.10), (.64, -.13)] + ro + [(.64, .10), (.40, .09)]
    wc = ec(whole, [loop((1.27, -.05), .36, .28, 13)[:-1]]); lac = lacquer(wc, 31); B("Jaw", wc.mesh().flip(), lambda P, N, c: lac(P * np.array([-1, 1, 1], F), N * np.array([-1, 1, 1], F), c))
    out_, in_ = (lambda a0, a1, n: loop((1.26, -.04), .56, .46, n, a0, a1)), (lambda a0, a1, n: loop((1.27, -.05), .36, .28, n, a0, a1))
    # the snapped one: the ring has cracked straight through beside its tip; both faces of the break carry the same jags, a hair's breadth apart, and the tip has sprung outwards a little.  A wider gap makes a crescent on a stem of it
    crack, gap = 318, .085; spring = .045; b0, b1 = (E(q(crack, crack, 1)[0], float) for q in (out_, in_)); along = unit(np.array([-(b1 - b0)[1], (b1 - b0)[0]])); along = along if along[0] > 0 else -along
    face_ = lambda s: [tuple(b0 + (b1 - b0) * k + along * (s * gap / 2 + j) - unit(b1 - b0) * spring * max(s, 0)) for k, j in ((0, -.02), (.34, -.055), (.60, .055), (1, .01))]
    snapped = [(-.16, .13), (-.16, -.13), (.40, -.10), (.64, -.13)] + out_(196, 299, 7) + face_(-1) + in_(294, -14, 13) + face_(1)[::-1] + [(2.02, -.02)] + out_(20, 164, 8) + [(.64, .10), (.40, .09)]
    sc = ec(snapped, []); B("Jaw", sc.mesh(), lacquer(sc, 33))
    def chin(P, N, c):
        """Dark red inside; underneath, black card with chevrons cut to the shape of the chin."""
        u = (P - E(JAWP, F)) @ JU.astype(F); x = np.abs(P[:, 0]); low = (N @ JV.astype(F)) < -.3; f = ((u - x * .75) / .34) % 1; col = tint(P, BLACK) * (.8 + .5 * fbm(P, 2.2, 17, 2))[:, None]; col = mix(col, hx(CREAM), on(np.abs(f - .5) * .34 - .040) * (x < np.interp(u, [0, 1.76], [.40, .20]))); return np.where(low[:, None], mix(col, hx(CREAM), on(np.abs(x - np.interp(u, [0, 1.76], [.43, .23])) - .014) * .9), tint(P, DEEP))
    def throat(P, N, c): u = (P - E(JAWP, F)) @ EU.astype(F); g = step(.95, -.05, u); col = mix(tint(P, "#2a0705"), hx("#c9230f"), g); col = mix(col, hx("#ff7a3c"), step(.35, -.15, u + np.abs(P[:, 0]) * .6)); return mix(col, hx("#1a0504"), on(np.abs(((u + np.abs(P[:, 0]) * .35) / .17) % 1 - .5) * .17 - .022) * .85)
    throat.lit = 1.0
    B("Glow_Throat", mesh.loft([[hd(u, a, -w), hd(u, a, w), hd(u, b, w), hd(u, b, -w)] for u, a, b, w in ((-.20, -.16, .08, .34), (.42, -.12, .06, .32), (1.05, -.04, .05, .22))]), throat, on="Head")
    B("Jaw", mesh.sheet([[jd(u, v_ + .03, -w), jd(u, v_ - .02, 0), jd(u, v_ + .03, w)] for u, v_, w in ((.30, -.02, .20), (.75, .02, .21), (1.18, .13, .20), (1.50, .14, .17))] , .045), lambda P, N, c: mix(tint(P, "#b32a1e") * (.8 + .3 * noise(P, 3, 2))[:, None], hx(DEEP), on(np.abs(P[:, 0]) - .012, .012) * .8))
    B("Jaw", mesh.loft([[jd(u, a, -w), jd(u, a, w), jd(u, b, w), jd(u, b, -w)] for u, a, b, w in ((.10, -.26, -.12, .50), (.62, -.30, -.15, .45), (1.28, -.24, -.08, .36), (1.76, -.11, .02, .28))]), chin)
    D("Jaw", mesh.lathe(E(JAWP) + X * .46, E(JAWP) + X * .74, [(0, .22), (.70, .22), (1, .17)], 9), screw(JAWP, 34))

    # ---- legs: straws with a pinked cuff over each paw
    def thigh(p, k, seed):
        d = unit(k - p).astype(float)
        def paint(P, N, c): s = dry(P, d, seed + 3, 12, .5); a = (P - p.astype(F)) @ d.astype(F); return mix(pulp(P, "#1d1713", seed, 3.0, .6)[0], hx(CREAM), step(.57, .66, s) * step(.0, .5, a) * .9)
        return paint
    def cuff(a, d2):
        def paint(P, N, c): e = (P - a.astype(F)) @ d2.astype(F); r = np.linalg.norm(P - a.astype(F) - np.outer(e, d2.astype(F)), axis=1); col = tint(P, "#a5251b") * (.80 + .35 * fbm(P, 2.5, 5, 2))[:, None]; return mix(col, hx(PALE), on(.238 - r) * .95)
        return paint
    def leg(up_, low, p, k, a, r, seed):
        p, k, a = E(p, float), E(k, float), E(a, float); d1, d2 = unit(k - p).astype(float), unit(a - k).astype(float); B_ = lambda n, m, q: D(n, m, q)
        B_(up_, mesh.lathe(p - d1 * .16, k + d1 * .09, [(0, r * .6), (.18, r), (.55, r * .8), (1, .13)], 7), thigh(p, k, seed)); B_(low, mesh.lathe(k - d2 * .10, a + d2 * .10, [(0, .115), (1, .115)], 7), straw(k, a, seed=seed))
        M = frame(d2); n = 7; L = np.linalg.norm(a - k); rings = [[a + d2 * t + M @ (r_ * math.cos(math.pi * j / n), r_ * math.sin(math.pi * j / n), 0) for j in range(2 * n)] for t, r_ in ((-.30, .15),)]
        hem = [a + d2 * (.02 + .10 * (j % 2)) + M @ (.26 * math.cos(math.pi * j / n), .26 * math.sin(math.pi * j / n), 0) for j in range(2 * n)]; inn = [a + d2 * (-.02 + .06 * (j % 2)) + M @ (.20 * math.cos(math.pi * j / n), .20 * math.sin(math.pi * j / n), 0) for j in range(2 * n)]
        B_(low, mesh.loft([rings[0], hem, inn, [a + d2 * -.2]]), cuff(a, d2))
    leg("*FrontUpper", "*FrontLower", SHO, ELB, WRI, .24, 1); leg("*HindUpper", "*HindLower", HIP, KNE, ANK, .32, 2)

    def paw(n, at, z1):
        x, y = at[0], at[1]; toes = [(-.20, -.20), (-.26, .16), (-.27, .52), (-.13, .30), (-.05, .66), (.05, .30), (.16, .60), (.20, .30), (.28, .46), (.24, .12), (.18, -.20)]; f = lambda s, z, dy=0, cap=9: [(x + a * s, y + min(b, cap) * s + dy, z) for a, b in toes]
        D(n, mesh.loft([f(1, 0), f(.96, .09), f(.70, .24, .0, .34), f(.42, z1, 0, .2)]), lambda P, N, c: mix(tint(P, "#1b1511") * (.8 + .5 * noise(P, 3, 3))[:, None], hx(CREAM), step(.40, .43, P[:, 1] - y + .10 * np.abs(((P[:, 0] - x) / .15) % 2 - 1)) * .95))
    paw("*FrontPaw", WRI, .50); paw("*HindPaw", (.58, -.86, 0), .40); D("*HindPaw", mesh.rod((.58, -.86, .2), (ANK[0], ANK[1] - .02, ANK[2] + .10), .13, .12, n=7), straw((.58, -.86, .2), ANK, seed=5))

    # ---- tail: a quill with a tuft of cut strips
    a, b = E([0, -.98, 1.84]), E([0, -1.42, 2.98]); q = unit(b - a).astype(float); B("Tail", mesh.rod(a, b + q * .06, .09, .05, n=6), "bone"); M = frame(q)
    def strip_(t, w, *pts): o = M @ E([math.cos(t), math.sin(t), 0]); s_ = M @ E([-math.sin(t), math.cos(t), 0]); return mesh.sheet([[b + o * r + q * h - s_ * k, b + o * r + q * h + s_ * k] for (r, h), k in zip(pts, w)], .035)
    for i in range(6): t = 2 * math.pi * i / 6; B("Tail", strip_(t, (.04, .10, .025), (.02, -.04), (.17, .42), (.20 + .06 * (i % 2), .86 + .10 * (i % 3))), [BLACK, "#a3241b", CREAM][i % 3])
    for i in range(6): t = 2 * math.pi * (i + .5) / 6; B("Tail", strip_(t, (.04, .10, .025), (.02, -.08), (.34, .24), (.66, .06 + .10 * (i % 2))), ["#a3241b", BLACK][i % 2])
    return cr
