"""Pull-Along: a giant wooden pull toy.  Its hind paws are still bolted to the red cart, its front paws have torn loose, and it hauls itself along by them, its own rope trailing behind."""
import math
from kit import *
from toywood import *
import moves

# joints, (y, z) in studs; x where it is not 0
WR = 1.45; ROOT, AX_F, AX_R = (-4.1, 2.05), -2.10, -6.05
ANK, HOCK, HIP, SPINE = (-4.10, 2.98), (-5.15, 4.35), (-3.95, 6.25), (-.62, 6.15)
SHO, ELB, WRI = (1.55, 6.00), (.55, 3.95), (2.00, 1.05)
NECK, HEAD, HS = (2.55, 6.90), (3.75, 7.30), 1.22
JAW = (HEAD[0] + .22 * HS, HEAD[1] - .36 * HS)
LX, HX, WX = 2.02, 1.42, 2.32                                                            # front legs, hind legs, wheels: distance from the middle
TAIL, EAR = (-4.92, 6.95), (1.38, HEAD[0] + .02 * HS, HEAD[1] + 1.10 * HS)
ROPE = [(-1.15, -5.45, 7.42), (-1.20, -7.15, 5.2), (-1.10, -7.95, 2.65), (-.95, -8.45, .22), (-.55, -10.35, .30)]
CRACK = [(-.80, 8.20), (-.42, 7.60), (-1.25, 7.10), (-.62, 6.62), (-1.15, 6.18), (-.58, 5.70), (-1.05, 5.22), (-.66, 4.78), (-.95, 4.35)]      # the torn rear edge of the front half


def skeleton():
    S = 8.4; g = Rig("quad", S); g.size = dict(shoulder=S, length=1.1, width=.9, leg=.72, hip=1.0, belly=3.7, bulk=1.0, chest_y=SHO[0], hip_y=HIP[0], head=2.4 * HS, paw=1.2, stance="wheels"); p = lambda q, x=0: (x, *q)
    g.add("Root", None, p(ROOT), "Cart", dict(x=(-60, 60), y=(-180, 180), z=(-60, 60)), r=.4)
    for n, y in (("FrontAxle", AX_F), ("RearAxle", AX_R)): g.add(n, "Root", (0, y, WR), limits=dict(x=(-20, 20), y=(-30, 30), z=(-30, 30)), r=.24)
    for s, n in ((-1, "Left"), (1, "Right")):
        for e, y in (("Front", AX_F), ("Rear", AX_R)): g.add(n + e + "Wheel", e + "Axle", (s * WX, y, WR), limits=dict(x=(-800, 800), y=(-60, 60), z=(-95, 95)), r=.2); g.wheels.append(dict(joint=n + e + "Wheel", part=n + e + "Wheel", radius=WR, side=s))
    big = dict(x=(-120, 120), y=(-12, 12), z=(-12, 12))
    for s, n in ((-1, "Left"), (1, "Right")): g.add(n + "HindLower", "Root", p(ANK, s * HX), limits=big, r=.30); g.add(n + "HindUpper", n + "HindLower", p(HOCK, s * HX), limits=big, r=.30)
    g.add("Hips", "LeftHindUpper", p(HIP, -HX), limits=big, r=.34); g.add("Spine", "Hips", p(SPINE), "Chest", dict(x=(-32, 32), y=(-22, 22), z=(-20, 20)), r=.42)
    add_head(g, "Spine", p(NECK), p(HEAD), p(JAW), (.62, .55, .24))
    for s, n in ((-1, "Left"), (1, "Right")): add_leg(g, n + "Front", "Spine", p(SHO, s * LX), p(ELB, s * LX), p(WRI, s * LX), (.42, .30, .28), 1.85, "Paw", phase=0 if s < 0 else .5, hinge=(1, 0, 0))
    for s, n in ((-1, "Left"), (1, "Right")): g.add(n + "Ear", "Head", (s * EAR[0], *EAR[1:]), limits=dict(x=(-75, 75), y=(-14, 14), z=(-22, 22)), r=.16, dangle=dict(stiff=1.0, damp=.34, hang=.6, max=34, gain=.6))
    g.add("Tail", "Hips", p(TAIL), limits=dict(x=(-40, 60), y=(-40, 40), z=(-30, 30)), r=.22)
    free = dict(x=(-360, 360), y=(-360, 360), z=(-360, 360))
    for i, q in enumerate(ROPE[:4]): g.add("Rope%d" % (i + 1), "Hips" if i == 0 else "Rope%d" % i, q, limits=free, r=.13)
    g.rope_end = b2r(ROPE[4]); g.cart_back, g.cart_top = 7.62, 2.40
    return g


def make():
    rig = skeleton()
    st = style("toybox"); cr = Creature("Pull-Along", rig, st, size="XL", asym="its LEFT ear is snapped off short and the rope hangs down on its LEFT side", clips=dict(walk=moves.walk, bite=moves.bite, howl=moves.howl, death=moves.death), hero=dict(clip="bite", t=2.12, yaw=-36, pitch=7))
    near = lambda P, shift=0.0: np.interp(P[:, 2], [z for _, z in CRACK[::-1]], [y + shift for y, _ in CRACK[::-1]])
    bare_f, bare_h = (lambda P, N: step(.42, .10, P[:, 1] - near(P))), (lambda P, N: step(.42, .10, near(P, -.58) - P[:, 1]))

    def patch(c, r, seed, colour=BLUE, wob=.45):                                         # a big hand-painted spot with a wavy rim
        c = np.asarray(c, F); r = np.asarray(r, F); return lambda P, col: mix(col, hx(colour), step(1.04, .98, length((np.abs(P * np.array([[1, 0, 0]], F)) + P * np.array([[0, 1, 1]], F) - c) / r) + wob * (noise(P, .55, seed) - .5)))

    def saddle(P, N, col):                                                               # the saddle every toy of this kind has painted on
        y, z = P[:, 1], P[:, 2]; e = z - 6.05 - .55 * np.abs(y - .75) ** 1.5 * .5; e = np.minimum(e, 1.75 - np.abs(y - .75)); col = mix(col, hx(RED), step(-.02, .03, e)); col = mix(col, hx(CREAM), step(.14, .17, e) * step(.36, .33, e)); col = mix(col, hx(BLUE), step(.48, .52, e)); col = star(P, col, (0, .75, 7.05), .42, CREAM, 0)
        d = np.hypot(P[:, 0], z - 5.35); f = step(2.2, 2.5, y); col = mix(col, hx(RED), f * step(1.12, 1.06, d) * step(.80, .86, d)); return mix(col, hx(BLUE), f * step(.74, .68, d))
    def rump(P, N, col): return patch((.9, -5.0, 6.6), (1.4, 1.35, 1.25), 21)(P, col)
    def haunch(P, N, col): q = np.hypot(P[:, 1] + 3.95, P[:, 2] - 6.0); col = band(col, q, .86, .07, RED); return star(P, col, (0, -3.95, 6.0), .68, BLUE, 0)
    def shoulder(P, N, col): q = np.hypot(P[:, 1] - SHO[0], P[:, 2] - SHO[1]); return band(band(col, q, .98, .09, RED), q, .70, .05, BLUE)
    def sock(P, N, col): z = P[:, 2]; return mix(mix(col, hx(RED), step(.16, .13, np.abs(z - 1.95))), hx(BLUE), step(.05, .03, np.abs(z - 2.25)))
    def face(P, N, col):
        x, y, z = np.abs(P[:, 0]), P[:, 1] - HEAD[0], P[:, 2] - HEAD[1]; e = np.hypot((y / HS - 1.05) / .95, (z / HS - .95) / .85) + .35 * (noise(P, .7, 5) - .5); col = mix(col, hx(BLUE), step(1.0, .95, e) * step(-.1, .1, -P[:, 0]))
        for i in range(3): col = mix(col, hx("#33241c"), step(.10, .07, np.hypot(y / HS - 2.45 - .28 * i, z / HS - .16 + .13 * (i % 2))) * step(.5, .8, np.abs(N[:, 0])))
        return col
    def trim(P, N, col):
        u = P[:, 1] * 1.0; side = np.abs(N[:, 0]) > .6; col = np.where(side[:, None], mix(col, hx(CREAM), step(.10, .07, np.abs(P[:, 2] - 2.06))), col); top = step(.6, .8, N[:, 2]); return mix(col, hx(CREAM), top * step(.07, .05, np.abs(np.maximum(np.abs(P[:, 0]) - 1.38, 0) + np.minimum(np.abs(np.abs(P[:, 0]) - 1.38), 9) * 0 + np.where(np.abs(P[:, 0]) > 1.38, 0, 1.38 - np.abs(P[:, 0])))))

    def wheelprint(cy):
        def f(P, N, col):
            y, z = P[:, 1] - cy, P[:, 2] - WR; d = np.hypot(y, z); a = np.degrees(np.arctan2(z, y)); col = mix(col, hx(CREAM), step(1.02, .98, d)); col = mix(col, hx(RED), step(.98, .94, d) * step(-.12, .12, np.sin(np.radians(a * 6)))); return mix(col, hx(BLUE), step(.40, .36, d))
        return f
    cream = lambda pat=None, seed=1, axis=(0, 1, 0), **k: painted(CREAM, pat, seed=seed, axis=axis, **{"chip": .62, "planks": 1.35, **k})
    navy, blue, red = painted(NAVY, seed=4, axis=(0, 0, 1), chip=.6), painted(BLUE, seed=3, chip=.6), painted(RED, trim, seed=5, chip=.6)
    torn = raw_wood((0, .2, 1), seed=6); iron_ = steel(seed=7); dark = "dark"

    base_glow = cr.paint("glow")
    def works(P, N, c):                                                                  # wheels and rods seen as shadows against the light inside
        col = base_glow(P, N, c); y, z = P[:, 1], P[:, 2]
        for cy, cz, q, n in ((-1.05, 6.45, .42, 8), (-1.25, 5.62, .36, 7)): a = np.arctan2(z - cz, y - cy); d = np.hypot(y - cy, z - cz); col = mix(col, hx("#0a4f59"), .92 * step(.03, -.03, d - q - .07 * np.sign(np.sin(a * n))) * step(.09, .14, d))
        return col
    works.lit = 1.0

    # ---- cart: its front end is torn away where the front paws used to be
    r = np.random.default_rng(4); tip = [(-1.70, -1.62)] + [(x + .10 * (i % 2), -1.75 if i % 2 else -.75 - .75 * r.random()) for i, x in enumerate(np.linspace(-1.55, 1.45, 9))] + [(1.70, -1.55)]
    out = [(-1.70, -7.30), (1.70, -7.30)] + tip[::-1]; flat = lambda p, z: [(x, y, z) for x, y in p]
    cr.add("Cart", ball=False, shape=M.loft([flat(M._inset(ccw(out), .07), 1.80), flat(ccw(out), 1.87), flat(ccw(out), 2.29), flat(M._inset(ccw(out), .07), 2.36)]), paint=red, uv=.55)
    for y in (AX_F, AX_R): cr.add("Cart", M.box((0, y, 1.62), (1.7, .85, .66), .08), blue)
    for n, y in (("FrontAxle", AX_F), ("RearAxle", AX_R)): cr.add(n, M.rod((-2.7, y, WR), (2.7, y, WR), .20, n=6), iron_, ball=False, uv=.5)
    for e, y in (("Front", AX_F), ("Rear", AX_R)):
        w = M.lathe((WX - .34, y, WR), (WX + .34, y, WR), [(0, WR), (.90, WR), (1, WR - .10), (.84, WR - .32), (.84, .42), (1.10, .34), (1.18, .16)], 16); cr.pair("*%sWheel" % e, w, painted(NAVY, wheelprint(y), seed=8, axis=(0, 0, 1), chip=.62, grime=.85, mud=0))

    # ---- hind paws, bolted down; hind legs
    def paw(cy, z0, x, w, tall=1.18):
        m = ybox([(cy - .66, z0, z0 + .84, w * .40, w * .34, .10), (cy + .10, z0, z0 + tall, w * .50, w * .40, .14), (cy + 1.0, z0, z0 + .90, w * .52, w * .44, .12)]).at((x, 0, 0)); t = None
        for i in (-1, 0, 1): t = ybox([(cy + .75, z0, z0 + .80, w * .155, w * .13, .04), (cy + 1.52 + .10 * (i == 0), z0, z0 + .68, w * .165, w * .13, .05), (cy + 1.75 + .10 * (i == 0), z0 + .06, z0 + .42, w * .13, w * .10, .04)]).at((x + i * w * .345, 0, 0)) + t
        return m + t
    cr.pair("*HindPaw", paw(ANK[0], 2.34, HX, 1.20), cream(seed=2, planks=0), on="Cart")
    for s in (-1, 1): cr.pair("*HindPaw", M.rivet((HX + s * .82, ANK[0] + .1, 2.38), (0, 0, 1), .24, 5), iron_, on="Cart")
    cr.pair("*HindLower", slab(link(ANK, .38, HOCK, .50), HX - .28, HX + .28, .06, True), cream(seed=9, axis=(0, 0, 1), planks=0))
    thigh = [(-5.15, 3.86), (-4.60, 4.05), (-3.60, 4.30), (-2.72, 4.95), (-2.42, 5.85), (-2.68, 6.75), (-3.38, 7.32), (-4.30, 7.28), (-5.02, 6.75), (-5.26, 5.80), (-5.62, 4.72), (-5.60, 4.12)]
    cr.pair("*HindUpper", slab(thigh, HX - .40, HX + .46, .09), cream(haunch, seed=10, planks=0)); cr.pair("*HindUpper", bolt((HX + .44, *HIP), .26, .16), iron_)

    # ---- body: two halves, torn apart and stapled together again
    hc = [(y - .58 - .40 * max(z - 7.3, 0), z) for y, z in CRACK]; top, bot = hc[0], hc[-1]
    H0 = [(q[0], min(max(q[1], 4.75), 7.78)) for q in hc] + [(-3.0, 4.72), (-4.25, 4.78), (-5.10, 5.15), (-5.58, 5.95), (-5.42, 6.80), (-4.70, 7.45), (-3.40, 7.72)]
    H1 = [(q[0] - .06, 6.2 + (q[1] - 6.2) * .80) for q in H0[:9]] + [(-3.0, 5.02), (-4.15, 5.08), (-4.85, 5.40), (-5.20, 6.00), (-5.08, 6.65), (-4.50, 7.12), (-3.40, 7.34)]
    cr.add("Hips", terrace([(H0, .74), (H1, 1.16)], .07), cream(rump, raw=bare_h))
    cr.add("Hips", M.rod((-1.75, *HIP), (1.75, *HIP), .30, n=6), iron_)
    C0 = CRACK + [(.30, 3.80), (1.55, 3.55), (2.65, 3.95), (3.42, 4.85), (3.45, 6.05), (3.00, 7.25), (2.00, 8.15), (.70, 8.42), (-.35, 8.32)]
    C1 = [(q[0] + .05, 6.2 + (q[1] - 6.2) * .86) for q in CRACK] + [(.30, 4.12), (1.50, 3.90), (2.40, 4.25), (3.02, 5.00), (3.05, 5.95), (2.66, 6.95), (1.85, 7.70), (.70, 7.95), (-.30, 7.86)]
    C2 = [(q[0] + .10, 6.2 + (q[1] - 6.2) * .70) for q in CRACK] + [(.40, 4.55), (1.40, 4.40), (2.10, 4.70), (2.60, 5.25), (2.62, 5.85), (2.30, 6.60), (1.65, 7.20), (.70, 7.42), (-.20, 7.34)]
    cr.add("Chest", terrace([(C0, .90), (C1, 1.30), (C2, 1.62)], .07), cream(saddle, raw=bare_f))
    cr.add("Chest", M.lathe((0, 3.25, 5.35), (0, 3.66, 5.35), [(0, .62), (.75, .62), (.90, .30), (1, .16)], 8) + M.ring((0, 3.72, 4.98), .40, .09, (1, 0, 0), 8, 4), iron_)
    cr.pieces["Hips"].bare = True; cr.add("Glow_Core", M.loft([[(sx * w, y, z) for sx, z in ((.6, 4.98), (1, 5.3), (1, 6.7), (.6, 7.05), (-.6, 7.05), (-1, 6.7), (-1, 5.3), (-.6, 4.98))] for y, w in ((-2.4, .9), (-1.2, 1.0), (-.12, .86))]), works, on="Hips", weak=True, uv=.6)
    for s in (-1, 1):
        for z, a, e in ((6.78, 12, -.14), (5.40, -10, .14)): R = rot(a, 0, 0); cr.add("Hips", M.box((s * 1.72, -1.42, z), (.18, 1.60, .24), 0, R) + M.box((s * 1.46, -2.10, z + e), (.62, .22, .24), 0, R) + M.box((s * 1.56, -.76, z - e), (.44, .22, .24), 0, R), iron_)

    cr.add("Chest", M.rod((-2.44, *SHO), (2.44, *SHO), .38, n=6), iron_)

    # ---- front legs
    up = arc(SHO, 1.36, -42, 212, 9) + arc(ELB, .70, 170, 330, 5)
    cr.pair("*FrontUpper", slab(up, LX - .50, LX + .46, .10), cream(shoulder, seed=11, axis=(0, 0, 1), planks=0)); cr.pair("*FrontUpper", bolt((LX + .44, *SHO), .50, .18), iron_)
    cr.pair("*FrontLower", slab(link(ELB, .64, WRI, .60), LX - .36, LX + .36, .08, True), cream(sock, seed=12, axis=(0, 0, 1), planks=0)); cr.pair("*FrontLower", bolt((LX + .34, *ELB), .34, .20), iron_)
    cr.pair("*FrontPaw", paw(WRI[0] - .05, 0, LX, 1.80, 1.42), cream(seed=13, planks=0))
    for i in (-1, 0, 1): cr.pair("*FrontPaw", M.spike((LX + i * .62, 3.45 + .10 * (i == 0), .36), (LX + i * .70, 4.45 + .14 * (i == 0), .03), .15, 5), iron_)

    # ---- neck and rope collar
    N0 = arc(NECK, 1.35, 140, 250, 5) + [(3.2, 5.80), (4.4, 6.25)] + arc(HEAD, 1.0, -30, 90, 4) + [(3.2, 8.35)]
    N1 = [(3.25 + (y - 3.05) * .80, 7.0 + (z - 7.0) * .80) for y, z in N0]
    cr.add("Neck", terrace([(N0, .80), (N1, 1.14)], .07), cream(seed=14))

    # ---- head
    def smile(P, N, col): y, z = (P[:, 1] - HEAD[0]) / HS, (P[:, 2] - HEAD[1]) / HS; c = -.16 + .16 * np.clip((1.75 - y) / .8, 0, 1) ** 2; return mix(col, hx(RED), step(.075, .045, np.abs(z - c)))
    def chin(P, N, col): z = (P[:, 2] - HEAD[1]) / HS; return mix(col, hx(RED), step(.07, .04, np.abs(z + .97)))
    gum = raw_wood((0, 1, 0), "#6e2a20", "#2a0f0c", "#a8553c", seed=29)
    def maw(p, up): return blend(p, gum, lambda P, N, c: step(.6, .8, N[:, 2] * up) * step(.12, .06, np.abs((P[:, 2] - HEAD[1]) / HS - (-.64 if up > 0 else -.36))) * step(.45, .60, (P[:, 1] - HEAD[0]) / HS))
    ragged = lambda P: .16 * (noise(P * np.array([[1, 1, .2]], F), 2.2, 77) - .5)
    lipu = painted(CREAM, smile, seed=22, axis=(0, .15, 1), chip=.55, raw=lambda P, N: step(-.20, -.30, (P[:, 2] - HEAD[1]) / HS + ragged(P))); lipd = painted(CREAM, chin, seed=23, axis=(0, .15, 1), chip=.55, raw=lambda P, N: step(-.92, -.84, (P[:, 2] - HEAD[1]) / HS + ragged(P)))
    h = lambda q: [(HEAD[0] + y * HS, HEAD[1] + z * HS) for y, z in q]; H = lambda x, y, z: v(x * HS, HEAD[0] + y * HS, HEAD[1] + z * HS)
    F0 = [(.55, -.42), (1.60, -.34), (3.20, -.34), (3.50, .00), (3.46, .60), (3.05, .80), (1.72, .96), (1.44, 1.60), (.40, 1.86), (-.50, 1.55), (-.98, .75), (-.88, -.20), (-.25, -.72)]
    F1 = [(.50, -.25), (.95, -.12), (1.25, .10), (1.38, .32), (1.38, .58), (1.30, .80), (1.12, 1.02), (.80, 1.28), (.30, 1.42), (-.35, 1.20), (-.70, .65), (-.62, -.05), (-.15, -.45)]
    cr.add("Head", terrace([(h(F0), .74 * HS), (h(F1), 1.02 * HS)], .07), maw(cream(face, seed=15, planks=1.1), -1), uv=1.45)
    cr.add("Head", M.ball(H(0, 3.52, .56), v(.42, .34, .34) * HS, 8, 4), dark)
    J0 = [(-.10, -1.02), (.60, -1.40), (2.20, -1.56), (3.00, -1.42), (3.18, -.92), (3.05, -.66), (1.40, -.66), (.70, -.62), (.10, -.12), (-.30, -.20), (-.42, -.62)]
    cr.add("Jaw", slab(h(J0), -.60 * HS, .60 * HS, .08, True), maw(cream(seed=16, planks=0), 1), uv=1.2)
    for s in (-1, 1):
        lip = h([(.95, .16)] + splinters(.95, 3.36, lambda y: -.36, 6, .50, -1, 3 + s, big={4: 1.0}) + [(3.42, .12)]); cr.add("Head", slab(lip, s * .70 * HS, s * .86 * HS, .04), lipu)
        lo = h(splinters(.95, 3.08, lambda y: -.70, 5, .46, 1, 8 + s, big={4: .82}) + [(3.08, -1.05), (.95, -1.05)]); cr.add("Jaw", slab(lo, s * .54 * HS, s * .68 * HS, .04), lipd)
        e = H(s * .42, 1.72, 1.18); n = unit(v(s * .20, 1, .10)); cr.add("Head", M.lathe(e - n * .70, e + n * .12, [(0, .48), (.85, .48), (1, .38)], 10), navy); cr.add("Glow_Eyes", M.lathe(e + n * .02, e + n * .22, [(0, .34), (.5, .30), (1, .12)], 10), lens(e, n, .34), on="Head")
        cr.add("Head", M.box((0, 0, 0), (1.62, .40, .44), .06).at(H(s * .54, 1.72, 1.56), rot(-8, -s * 24, -s * 14)), navy)
        cr.add("Head", bolt(H(s * 1.0, .22, .20), .56, .18, (s, 0, 0)), iron_)
    front = lambda n, z, L, dn, seed, w: splinters(-w, w, z, n, L, dn, seed)
    fu = front(4, -.36, .42, -1, 31, .70) + [(.70, .05), (-.70, .05)]; cr.add("Head", M.plate([(x * HS, z * HS) for x, z in fu], .16).at((0, HEAD[0] + 3.42 * HS, HEAD[1])), lipu)
    fd = front(4, -.70, .40, 1, 35, .52) + [(.52, -1.10), (-.52, -1.10)]; cr.add("Jaw", M.plate([(x * HS, z * HS) for x, z in fd], .15).at((0, HEAD[0] + 3.10 * HS, HEAD[1])), lipd)
    hole = [(-.52, .45), (.52, .45), (.55, 1.5), (.40, 2.05), (.26, 1.72), (.10, 2.40), (-.06, 1.86), (-.24, 2.62), (-.36, 1.80), (-.55, 2.15), (-.56, 1.3)]
    def throat(P, N, c): y = (P[:, 1] - HEAD[0]) / HS; e = y + .5 * (fbm(P, 1.1, 5, 2) - .5) + .35 * np.abs(P[:, 0] / HS) ** 2; col = mix(hx("#eafffb") + 0 * P, hx("#35d6c4"), step(.75, 1.15, e)); col = mix(col, hx("#0b6f78"), step(1.3, 1.75, e)); return mix(col, hx("#05262b"), step(1.75, 2.2, e))
    throat.lit = 1.0; cr.add("Glow_Throat", M.loft([[H(x, y, z) for x, y in hole] for z in (-.30, -.47)]), throat, on="Head", uv=.8); 
    def gullet(P, N, c): d = np.hypot(P[:, 0] / HS / .50, ((P[:, 2] - HEAD[1]) / HS + .56) / .40) + .35 * (fbm(P, 1.6, 9, 2) - .5); col = mix(hx("#7df0e0") + 0 * P, hx("#2bb9ac"), step(.15, .50, d)); col = mix(col, hx("#0b5a63"), step(.50, .80, d)); return mix(col, hx("#041d21"), step(.78, 1.0, d))
    gullet.lit = 1.0; cr.add("Glow_Throat", M.box(H(0, .58, -.58), (1.04 * HS, .12, .74)), gullet, on="Head")

    # ---- ears
    cr.add("Head", M.rod((-EAR[0] - .12, *EAR[1:]), (EAR[0] + .12, *EAR[1:]), .22, n=6), iron_)
    ear = lambda L: link(EAR[1:], .38, (EAR[1] - .30, EAR[2] - L), .72, 5)
    splay = lambda s, m: m.at((0, 0, 0)).at(v(s * EAR[0], *EAR[1:]) - rot(0, -s * 14, s * -10) @ v(s * EAR[0], *EAR[1:]), rot(0, -s * 14, s * -10)); cr.add("RightEar", splay(1, slab(ear(2.05), EAR[0] - .10, EAR[0] + .18, .06, True)), navy)
    brk = [(EAR[1] - .52, EAR[2] - .95), (EAR[1] - .30, EAR[2] - 1.35), (EAR[1] - .12, EAR[2] - .92), (EAR[1] + .16, EAR[2] - 1.62), (EAR[1] + .32, EAR[2] - .85)]
    cr.add("LeftEar", splay(-1, slab(arc(EAR[1:], .40, -20, 200, 5) + brk, -EAR[0] + .10, -EAR[0] - .18, .05, True)), navy)

    # ---- tail
    T0 = [(-4.45, 6.90), (-4.95, 6.52), (-5.85, 7.25), (-6.40, 8.10), (-6.62, 9.10), (-6.40, 10.10), (-6.02, 9.45), (-5.80, 8.70), (-5.35, 8.00), (-4.80, 7.60)]
    cr.add("Tail", slab(T0, -.24, .24, .07, True), painted(NAVY, seed=17, axis=(0, 0, 1), chip=.6))

    # ---- rope
    def piece(a, b, more=.11): a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a) * more; return [a - d, b + d]
    for i in range(4): cr.add("Rope%d" % (i + 1), cord(piece(ROPE[i], ROPE[i + 1]), .18), twine([ROPE[i], ROPE[i + 1]]), ball=False, uv=.8)
    e = v(*ROPE[4]); cr.add("Rope4", M.lathe(e + (-.85, 0, 0), e + (.85, 0, 0), [(0, .28), (.24, .28), (.32, .16), (.68, .16), (.76, .28), (1, .28)], 7), painted(RED, seed=18, axis=(1, 0, 0), chip=.6, mud=0))
    on_back = [(-1.05, 2.4, 7.3), (-1.05, 1.0, 8.05), (-1.10, -.3, 7.95), (-1.05, -1.15, 7.62)]; cr.add("Chest", cord(on_back, .17), twine(on_back))
    on_hips = [(-1.05, -1.05, 7.62), (-1.0, -2.6, 7.55), (-1.02, -4.4, 7.50), ROPE[0], (-1.17, -5.60, 7.22)]; cr.add("Hips", cord(on_hips, .17), twine(on_hips))
    for k, (cy, r1, r2) in enumerate(((3.0, 1.30, 1.52), (3.35, 1.28, 1.45))): col = [(r1 * math.sin(a), cy - .28 * math.cos(a), 7.05 + r2 * math.cos(a)) for a in np.linspace(0, 2 * np.pi, 10, endpoint=False)]; cr.add("Neck", M.sweep(col, .20, 4, True), twine(col + col[:1]))
    return cr
