"""Longshade: a shadow-puppet hound that got off its screen.  A small flat body cut from blackened hide, lit red from inside, on pinned stilts three times too long for it; it folds the front pair to bite."""
from kit import *
from cutlib import *
import moves

S, UP = 8.9, .5                                                                          # the body cards are drawn .5 lower than they hang
SHO, ELB, WRI = (.66, .92, 8.08), (.92, .26, 4.42), (1.08, .86, .84)
HIP, KNE, ANK = (.68, -1.28, 8.02), (1.12, -.60, 5.46), (1.50, -1.96, 2.78)
SPI, NCK, HED = (0, -.32, 8.26), (0, 1.42, 8.26), (0, 2.02, 8.12)
TILT, HS = math.radians(-42), .92; EU, EV = np.array([0, math.cos(TILT), math.sin(TILT)]), np.array([0, -math.sin(TILT), math.cos(TILT)])      # the head's own axes: along the muzzle, and up
hd = lambda u, v, x=0.0: np.array(HED) + EU * u * HS + EV * v * HS + np.array([x, 0, 0])
JAWP, EARP = hd(.42, -.30), hd(-.10, .80, .46)
FLAT = dict(y=(-4, 4), z=(-6, 6))


def skeleton():
    g = Rig("quad", S); g.size = dict(shoulder=S, length=1, width=.4, leg=.90, hip=1.0, belly=6.6, bulk=.5, chest_y=SHO[1], hip_y=HIP[1], head=2.4, paw=1.0, stance="dog")
    g.add("Root", None, (0, .45, 8.20), "Chest", dict(x=(-75, 75), y=(-180, 180), z=(-100, 100)), r=.3)
    g.add("Spine", "Root", SPI, "Hips", dict(x=(-45, 45), **FLAT), r=.3)
    add_head(g, "Root", NCK, HED, JAWP, (.3, .3, .2)); g.limit("Neck", x=(-80, 95), y=(-25, 25), z=(-20, 20)); g.limit("Head", x=(-75, 90), y=(-25, 25), z=(-20, 20)); g.limit("Jaw", x=(-62, 10), **FLAT)
    m = lambda q, s: (s * q[0], q[1], q[2]); L = (dict(x=(-150, 150), y=(-40, 40), z=(-60, 60)), dict(x=(-165, 165), **FLAT), dict(x=(-170, 170), y=(-40, 40), z=(-60, 60)))
    for s, n in ((-1, "Left"), (1, "Right")):
        ph = 0.0 if s < 0 else .5
        add_leg(g, n + "Front", "Root", m(SHO, s), m(ELB, s), m(WRI, s), (.3, .3, .25), .9, "Paw", phase=(ph + .10) % 1, hinge=(1, 0, 0), limits=L)
        add_leg(g, n + "Hind", "Spine", m(HIP, s), m(KNE, s), m(ANK, s), (.3, .3, .25), 1.1, "Paw", phase=ph, hinge=(1, 0, 0), limits=L)
        g.add(n + "Ear", "Head", m(EARP, s), limits=dict(x=(-80, 80), y=(-60, 60), z=(-85, 85)), r=.2)
    g.add("Rod", "Root", (-1.05, *SHO[1:]), limits=dict(x=(-80, 80), **FLAT), r=.15, dangle=dict(stiff=.9, damp=.22, hang=0, max=16, clear=False))
    g.add("Tail", "Spine", (0, -1.82, 8.12), limits=dict(x=(-80, 80), **FLAT), r=.2)
    g.add("TailTip", "Tail", (0, -3.72, 8.60), limits=dict(x=(-80, 80), **FLAT), r=.2)
    return g


def make():
    rig = skeleton(); st = style("ink", look=Look(ao=.45, cav=.0, edge=.0, top=.16, cool=(1, .95, .90), steps=0, relief=.2))
    cr = Creature("Longshade", rig, st, size="XL", asym="the snapped control rod is pinned to its LEFT shoulder",
                  hero=dict(clip="bite", t=2.17, yaw=-42, pitch=5), clips=dict(walk=dict(pace=1.45, stride=.72, lift=1.35, sway=.45, neck=-3, head=1, jaw=-3), bite=moves.bite, howl=moves.howl, death=moves.death)); rig.layers = [moves.flatten]
    B = lambda n, m, p, on=None, **k: cr.add(n, m, p, on=on, **{"crease": 20, "ball": False, **k})
    def D(n, m, p, on=None, **k): (cr.pair(n, m, p, on=on, **{"crease": 20, "ball": False, **k}) if "*" in n else cr.add(n, m + m.flip(), p, on=on, **{"crease": 20, "ball": False, **k}))
    def board(n, out, x, holes=(), thick=.13, paint=None, on=None, both=False, **k):
        """A card in the side plane, outline in (y, z)."""
        c = Card(out, holes, thick, (x, 0, UP), tol=.016); (D if both else B)(n, c.mesh(), paint or cut(c, **k), on=on); return c
    def pin(n, p, x0, x1, r=.13, cap=.21, on=None, both=True):
        """Split pin through the cards, with a domed head outside."""
        p = E(p, float); a, b = E([x0, p[1], p[2]]), E([x1, p[1], p[2]]); L = x1 + .13 - x0; m = mesh.lathe(a, b + [.13, 0, 0], [(0, r), (1 - .09 / L, cap), (1, cap * .55)], 7); (D if both else B)(n, m, brad(p, cap), on=on)

    # ---- chest: two cards with a lamp between them
    crest = lambda a, t, b, k=.14: [(*a, 1), ((a[0] + t[0]) / 2 + k * .8, (a[1] + t[1]) / 2 + k), (*t, 1), ((t[0] + b[0]) / 2 + k * .5, (t[1] + b[1]) / 2 - k * .3), (*b, 1)]
    ch = smooth(crest((1.50, 8.18), (.78, 9.02), (.92, 8.40))[:-1] + crest((.92, 8.40), (.02, 9.06), (.28, 8.44))[:-1] + crest((.28, 8.44), (-.66, 8.84), (-.28, 8.32)) + [(-.84, 8.05), (-.94, 7.72), (-.76, 7.32), (-.35, 7.14), (.25, 6.98), (.72, 6.80), (1.10, 6.55, 1), (1.52, 7.0), (1.88, 7.44, 1), (1.76, 7.92)], 2)
    ribs = [leaf((1.36 - .38 * i, 7.96 + .02 * i), (1.10 - .40 * i, 7.00 + .12 * i), .15, -.08, 3) for i in range(3)]
    c = Card(ch, ribs, .13, (.24, 0, UP), tol=.02); ridge = mesh.loft([[(-.20, y, z), (.20, y, z), (.20, y, z - .30), (-.20, y, z - .30)] for y, z in ((1.42, 8.60), (.92, 8.86), (.28, 8.90), (-.28, 8.78), (-.80, 8.48))])
    B("Chest", c.mesh() + c.mesh().flip() + ridge, cut(c, seed=1, dots=.16))              # one piece, so that the height of the back is measured on it
    gl = Card(smooth([(1.45, 7.86), (.5, 8.10), (-.4, 7.98), (-.70, 7.7), (-.3, 7.30), (.6, 7.02), (1.10, 6.80), (1.65, 7.45)], 1), (), .35, (0, 0, UP)); B("Glow_Body", gl.mesh(), lamp((0, .85, 8.1), 1.4), on="Chest")
    def bib(P, N, c): t = (P[:, 2] * .9 - P[:, 1] * .25) / .30; f = t % 1; x = np.abs(P[:, 0]); col = hidecard(P, tint(P, BLACK), 44, .4); d = x - .125 * f; return mix(mix(col, hx(RED), on(d)), hx(CREAM), on(np.abs(d) - .012))
    B("Chest", mesh.loft([[(-.19, y, z), (.19, y, z), (.19, y - .14, z), (-.19, y - .14, z)] for y, z in ((1.62, 8.52), (1.80, 8.30), (1.86, 7.96), (1.52, 7.50), (1.16, 7.14))]), bib)      # folded down between the two breast edges
    # ---- hips
    hp = smooth([(.26, 7.72), (.10, 8.10)] + crest((-.25, 8.30), (-1.14, 8.70), (-.92, 8.18))[:-1] + crest((-.92, 8.18), (-1.78, 8.34), (-1.42, 7.98)) + [(-1.92, 7.76), (-2.08, 7.38), (-1.86, 6.98), (-1.34, 6.80), (-.75, 6.98), (-.30, 7.10), (.12, 7.28)], 2)
    hh = [leaf((-.82, 7.98), (-.62, 7.22), .14, -.06), leaf((-1.84, 7.50), (-1.52, 7.04), .13, -.05)]
    for x in (.40, -.40): board("Hips", hp, x, hh, seed=2, dots=.16)
    gl = Card(smooth([(-.95, 7.98), (-1.6, 7.72), (-1.86, 7.36), (-1.36, 7.0), (-.98, 7.12)], 1), (), .66, (0, 0, UP)); B("Glow_Hips", gl.mesh(), lamp((0, -1.0, 8.0), 1.4), on="Hips")
    B("Chest", mesh.rod((-.5, *SPI[1:]), (.5, *SPI[1:]), .15, n=6), "bone"); pin("Chest", SPI, .40, .49, .1, .24); D("Hips", mesh.rod((.29, *SPI[1:]), (.36, *SPI[1:]), .34, n=7), "dark")

    # ---- neck
    nk = smooth([(2.44, 7.52), (2.36, 7.98)] + crest((2.12, 8.14), (1.52, 8.80), (1.52, 8.26)) + [(1.06, 8.08), (.90, 7.70), (1.12, 7.24), (1.65, 7.02), (2.22, 7.12)], 2)
    for x in (.40, -.40): board("Neck", nk, x, [leaf((1.86, 7.98), (1.66, 7.28), .13, -.08)], seed=3, dots=.16)
    B("Neck", mesh.rod((-.40, *NCK[1:]), (.40, *NCK[1:]), .16, n=6) + mesh.rod((-.40, *HED[1:]), (.40, *HED[1:]), .20, n=5), "dark")

    # ---- head: a folded box, narrow at the nose, with the eyes on the forward facing fold
    xs = lambda u: np.interp(u, [-1.0, .45, 1.55, 4.4], [.54, .86, .33, .16]); e1, e2, h0 = EU.astype(F), EV.astype(F), np.array(HED, F); put = lambda xf=xs: (lambda a, b, c: np.array(HED) + np.outer(a, EU) * HS + np.outer(b, EV) * HS + np.outer(xf(a) + c, [1, 0, 0])); back = lambda P: ((P - h0) @ e1 / F(HS), (P - h0) @ e2 / F(HS))
    def fold(out, holes, th, folds, xf): c = Card(out, holes, th, HED, EU, EV, folds=folds, put=put(xf), back=back); c.n = np.array([1.0, 0, 0]); return c
    side_ = thin(smooth([(-.78, .05), (-.70, .52), (-.30, .92, 1), (.20, 1.02), (.62, 1.10, 1), (1.05, .74), (1.55, .50), (2.6, .42), (3.5, .47), (4.10, .54), (4.38, .30, 1), (4.22, .02, 1), (3.6, -.04), (2.6, .04), (1.7, -.10), (1.05, -.16, 1), (.62, -.62), (.12, -.86, 1), (-.45, -.55)], 2), .012)
    eye = [(.60, .28), (1.00, .20), (1.44, .36), (1.12, .54), (.70, .66)]
    slots = [leaf((-.38, .48), (.30, .28), .17, .06), leaf((-.42, .10), (.36, -.38), .17, -.06), leaf((1.78, .30), (2.55, .20), .12, .03), leaf((2.75, .25), (3.45, .28), .11, .02)]
    hc = fold(side_, [eye] + slots, .12, (.45, 1.55), xs); D("*Mask", hc.mesh(), cut(hc, seed=4, dots=.15), on="Head")
    strip_ = lambda L, w, d: mesh.loft([[hd(u, v, -w(u) - .02), hd(u, v, w(u) + .02), hd(u, v + d, w(u) + .02), hd(u, v + d, -w(u) - .02)] for u, v in L])
    def crown(P, N, c):
        """Forehead and bridge of the nose: scored like the rest, with a row of cut teeth that shrinks towards the nose."""
        u = (P - h0) @ e1 / F(HS); x = np.abs(P[:, 0]); w = xs(u).astype(F); col = hidecard(P, tint(P, BLACK), 41, .4); g = step(4.0, 3.7, u); k = .40 - .06 * np.clip(u, 0, 4); s_ = (u + .55) / .52; f = s_ % 1; tri = x - w * .46 * (1 - f) * step(.0, .06, f)
        col = mix(col, hx(RED), on(tri) * (u > -.5) * g); col = mix(col, hx(CREAM), on(np.abs(tri) - .014) * (u > -.5) * (x < w * .5) * g); col = mix(col, hx(CREAM), on(np.abs(w - x - .16) - .015) * g); return col
    B("Head", strip_([(-.70, .50), (-.28, .84), (.20, .94), (.60, .98), (1.05, .66), (1.55, .44), (2.6, .36), (3.5, .41), (4.08, .46)], xs, -.16), crown)
    B("Head", strip_([(-.55, -.40), (.4, -.35), (1.05, -.02), (1.7, .02), (2.6, .14), (3.6, .08), (4.0, .10)], xs, -.10), lambda P, N, c: mix(tint(P, DEEP), hx("#1d0705"), on(np.abs((((P - h0) @ e1 / .34) % 1) - .5) * .34 - .05, .03)))
    B("Glow_Head", mesh.loft([[hd(u, a, -xs(u) + .09), hd(u, a, xs(u) - .09), hd(u, b, xs(u) - .09), hd(u, b, -xs(u) + .09)] for u, a, b in [(-.60, -.25, .45), (.45, -.25, .78), (1.05, .06, .60), (1.55, .10, .36), (3.6, .14, .36)]]), lamp(hd(.2, .2), 1.3, power=.7), on="Head")
    B("Head", mesh.loft([[hd(4.0, .0, -.20), hd(4.0, .0, .20), hd(4.0, .58, .17), hd(4.0, .58, -.17)], [hd(4.44, .06, -.25), hd(4.44, .06, .25), hd(4.38, .64, .19), hd(4.38, .64, -.19)], [hd(4.66, .20, -.12), hd(4.66, .20, .12), hd(4.60, .48, .10), hd(4.60, .48, -.10)]]), "dark")
    c_ = np.mean(eye, 0)
    def gaze(P, N, c):
        a, b = (P - h0) @ e1 / F(HS) - F(c_[0]), (P - h0) @ e2 / F(HS) - F(c_[1]); r = np.hypot(a * .9, b * 1.5); col = mix(tint(P, "#fff1c4"), hx("#ffb84e"), step(.16, .34, r)); col = mix(col, hx("#e2401c"), step(.32, .50, r)); return mix(col, hx("#160504"), on(np.hypot((a - .03) / .075, (b - .02) / .25) * .1 - .1, .012))
    gaze.lit = 1.0
    for q in (1, -1): B("Glow_Eyes", mesh.loft([[hd(u, v, q * (xs(u) - .10)) for u, v in eye], [hd(u, v, q * (xs(u) + .04)) for u, v in eye], [hd(c_[0] + .1 + .45 * (u - c_[0]), c_[1] + .45 * (v - c_[1]), q * (xs(c_[0]) + .20)) for u, v in eye]]), gaze, on="Head")
    saw = lambda L, base: sum(([(u0, base(u0)), ((u0 + u1) / 2 + s, tip), (u1 - .03, base(u1))] for u0, u1, s, tip in L), [])
    up = fold(saw([(1.35, 1.70, .06, -.34), (1.74, 2.12, .06, -.38), (2.16, 2.56, .06, -.32), (2.60, 3.00, .06, -.46), (3.04, 3.42, .06, -.36), (3.46, 4.02, .02, -.92)], lambda u: -.02) + [(4.02, .20), (1.35, .16)], (), .09, (), lambda u: xs(u) - .085); D("*Fangs", up.mesh(), "bone", on="Head")

    # ---- jaw
    xj = lambda u: np.interp(u, [-.2, .55, 1.6, 4.0], [.46, .60, .24, .12]); jw = thin(smooth([(.05, -.10), (.55, -.05, 1), (1.05, -.34), (1.9, -.40), (3.0, -.30), (3.86, -.14, 1), (3.98, -.36, 1), (3.5, -.62), (2.4, -.78), (1.5, -1.00), (.86, -1.28, 1), (.36, -.98), (.05, -.55)], 2), .012)
    jc = fold(jw, [leaf((.72, -.62), (1.52, -.72), .17, .04), leaf((1.78, -.62), (2.95, -.49), .12, .03)], .11, (.55, 1.6), xj); D("*Chin", jc.mesh(), cut(jc, seed=5, line=.08), on="Jaw")
    B("Jaw", strip_([(.45, -.95), (.9, -1.10), (1.5, -.88), (2.4, -.68), (3.5, -.53), (3.9, -.36)], xj, .12), "dark")
    B("Glow_Jaw", mesh.loft([[hd(u, a, -xj(u) + .08), hd(u, a, xj(u) - .08), hd(u, b, xj(u) - .08), hd(u, b, -xj(u) + .08)] for u, a, b in ((.9, -.92, -.50), (1.6, -.82, -.50), (3.2, -.56, -.38))]), lamp(hd(1.2, -.7), 1.6), on="Jaw")
    B("Jaw", mesh.loft([[hd(u, v, -w), hd(u, v + .05, 0), hd(u, v, w), hd(u, v - .07, 0)] for u, v, w in ((.95, -.44, .20), (1.7, -.36, .19), (2.4, -.24, .15), (2.95, -.16, .12), (3.35, -.22, .07), (3.55, -.34, .015))]), lambda P, N, c: mix(tint(P, "#b52a1c"), hx(DEEP), on(np.abs(P[:, 0]) - .012, .02) * .8))
    dn = fold(saw([(1.62, 1.98, .08, -.02), (2.04, 2.44, .08, .04), (2.50, 2.92, .08, -.02), (3.24, 3.78, .06, .46)], lambda u: -.36) + [(3.78, -.50), (1.62, -.54)], (), .09, (), lambda u: xj(u) - .08); D("*Teeth", dn.mesh(), "bone", on="Jaw")
    B("Jaw", mesh.rod(JAWP - [.68, 0, 0], JAWP + [.68, 0, 0], .16, n=5), "dark"); pin("Head", JAWP, .58, .86, .12, .19)

    # ---- ears
    ax = unit(E([.36, .02, 1.0])).astype(float); wd = E([.45, .9, 0]); ec = Card(smooth([(-.30, -.26), (-.32, .20), (.30, .40), (1.2, .38), (2.0, .16), (2.90, -.30, 1), (2.1, -.26), (1.75, -.52, 1), (1.45, -.32), (1.0, -.58, 1), (.6, -.34)], 2), [leaf((.35, .05), (2.05, -.02), .24, .05, 4)], .12, EARP, ax, wd); D("*Ear", ec.mesh(), cut(ec, seed=6, line=.09))
    q = E(EARP); D("Head", mesh.rod(q - [.12, 0, .45], q + [0, 0, .12], .16, n=5), "dark")

    # ---- legs
    def shank_line(L):
        def art(a, b, P, col, d): return mix(col, hx(CREAM), np.maximum(on(np.abs(b) - .020 - .012 * np.sin(a * 5)) * (a > .42) * (a < L - .42), on(np.hypot((((a / .17) % 1) - .5) * .17, np.abs(b) - .065) - .020) * (a > .55) * (a < L - .8) * (d > .02)) * .9)
        return art
    def leg(up, low, pts, blade, shank, cuts, seed):
        A_, B_, C_ = (E(q, float) for q in pts); f = limb(A_, B_); L1 = np.linalg.norm(B_ - A_); out = smooth(blade(L1), 2); c = Card(out, cuts(L1), .12, A_ + [.19, 0, 0], f["u"], f["w"], tol=.02); D(up, c.mesh(), cut(c, seed=seed, dots=.15))
        i = Card(thin(out, .09), (), .11, A_ - [.16, 0, 0], f["u"], f["w"]); D(up, i.mesh(), cut(i, seed=seed + 1, line=0)); D(up, mesh.rod(A_ - [.13, 0, 0], A_ + [.16, 0, 0], .30, n=5), "dark"); pin(up, B_, B_[0] - .23, B_[0] + .27)
        g = limb(B_, C_); L2 = np.linalg.norm(C_ - B_); h, hs = shank(L2); c = Card(smooth(h, 2), hs, .18, B_, g["u"], g["w"], tol=.015); D(low, c.mesh(), cut(c, seed=seed + 2, line=0, art=shank_line(L2))); pin(low, C_, C_[0] - .23, C_[0] + .23, .12, .17)
    fu = lambda L: [(-.80, .10, 1), (-.40, .46), (0, .52), (.60, .38), (1.15, .19), (2.6, .15), (L - .25, .20), (L + .02, .27), (L + .28, .0), (L - .02, -.32), (L - .38, -.62, 1), (L - .62, -.18), (1.35, -.17), (.72, -.32), (.1, -.52), (-.42, -.38)]
    fl = lambda L: ([(-.30, 0), (-.18, .25), (.14, .28), (.75, .14), (1.8, .11), (L - .35, .14), (L - .02, .24), (L + .23, -.03), (L - .12, -.24), (2.55, -.13), (2.15, -.52, 1), (1.98, -.13), (1.55, -.46, 1), (1.35, -.13), (.7, -.18), (.1, -.30), (-.22, -.20)], [])
    hu = lambda L: [(-.58, .02), (-.44, .42), (0, .62), (.60, .52), (1.25, .25), (L - .3, .24), (L + .05, .28), (L + .30, .02), (L + .12, -.26), (L - .4, -.24), (1.05, -.32), (.45, -.62), (-.12, -.62), (-.48, -.36)]
    hl = lambda L: ([(-.30, 0), (-.20, .25), (.14, .29), (.8, .16), (1.7, .11), (L - .35, .14), (L, .24), (L + .24, .0), (L + .02, -.25), (L - .45, -.13), (1.85, -.50, 1), (1.68, -.14), (.9, -.18), (.1, -.31), (-.22, -.20)], [])
    leg("*FrontUpper", "*FrontLower", (SHO, ELB, WRI), fu, fl, lambda L: [flame((-.24, -.14), (.98, .10), .34, -.08), leaf((1.40, .0), (2.75, .01), .10, 0)], 10)
    leg("*HindUpper", "*HindLower", (HIP, KNE, ANK), hu, hl, lambda L: [flame((-.18, .16), (1.16, -.02), .40, -.10), leaf((.0, -.42), (.88, -.24), .11, -.04)], 14)
    D("Glow_*Shoulder", Card([(-.42, .05), (-.15, .38), (.55, .28), (1.0, .10), (1.0, -.14), (.4, -.36), (-.25, -.36)], (), .30, E(SHO) + [.01, 0, 0], **{k: q for k, q in limb(SHO, ELB).items() if k != "o"}).mesh(), lamp(SHO, 1.3, 11), on="*FrontUpper")
    D("Glow_*Thigh", Card([(-.38, .05), (-.15, .46), (.6, .40), (1.18, .14), (1.12, -.2), (.4, -.50), (-.25, -.46)], (), .30, E(HIP) + [.01, 0, 0], **{k: q for k, q in limb(HIP, KNE).items() if k != "o"}).mesh(), lamp(HIP, 1.4, 12), on="*HindUpper")
    pin("Chest", SHO, .1, SHO[0] + .33, .15, .24); pin("Hips", HIP, .3, HIP[0] + .33, .15, .24)

    # ---- paws: toes are cards fanned out like a hand of cards
    def paw(n, at, out, toe, seed):
        at = E(at, float)
        for k, a in ((1, 11), (-1, -11)): u = rot(0, 0, -a) @ v(0, 1, 0); c = Card(out, (), .11, (at[0] + k * .19, at[1], 0), u, (0, 0, 1), tol=.015); D(n, c.mesh(), cut(c, seed=seed + k, line=.075, lw=.014))
        c = Card(toe, (), .13, (at[0], at[1], 0), (0, 1, 0), (0, 0, 1)); D(n, c.mesh(), cut(c, seed=seed + 3, line=0)); D(n, mesh.box((at[0], at[1] + .22, .15), (.42, .8, .24)), "dark"); D(n, mesh.rod(at - [.16, 0, 0], at + [.16, 0, 0], .22, n=5), "dark")
    paw("*FrontPaw", WRI, smooth([(-.26, .82), (-.08, 1.08), (.16, 1.04), (.28, .80), (.42, .56), (.80, .50), (1.08, .30, 1), (1.42, .0, 1), (1.0, .0, 1), (-.32, .0, 1), (-.36, .24), (-.22, .50)], 2), [(-.2, .0), (1.22, .0), (1.68, .0), (1.34, .36), (1.0, .60), (.50, .60), (.1, .4), (-.2, .4)], 20)
    paw("*HindPaw", ANK, smooth([(-.26, 2.55), (-.56, 2.98, 1), (-.06, 2.88), (.17, 2.76), (.26, 2.45), (.17, 1.6), (.32, .76), (.80, .52), (1.12, .30, 1), (1.46, .0, 1), (1.02, .0, 1), (-.10, .0, 1), (-.16, .28), (.0, .90), (-.06, 1.75), (-.20, 2.20)], 2), [(-.0, .0), (1.26, .0), (1.72, .0), (1.38, .36), (1.04, .60), (.55, .62), (.2, .45), (.0, .4)], 24)

    # ---- tail
    t1 = smooth([(-1.62, 7.80), (-1.58, 7.46), (-2.2, 7.16), (-2.95, 7.24), (-3.60, 7.80), (-3.90, 8.12), (-3.72, 8.30), (-3.50, 8.14), (-2.95, 7.56), (-2.25, 7.46)], 2); board("Tail", t1, 0, thick=.16, seed=30, line=.07)
    t2 = smooth([(-3.54, 8.02), (-3.52, 8.26), (-3.78, 8.9), (-3.86, 9.6), (-3.60, 10.3), (-2.95, 10.8, 1), (-3.55, 10.74), (-4.05, 10.45, 1), (-3.98, 10.05), (-4.44, 10.0, 1), (-4.18, 9.4), (-4.50, 9.15, 1), (-4.10, 8.5), (-3.88, 8.02)], 2)
    board("TailTip", t2, 0, [leaf((-3.94, 8.9), (-3.92, 10.10), .13, .08)], .14, seed=31, line=.08)
    B("Hips", mesh.rod((-.4, -1.82, 8.12), (.4, -1.82, 8.12), .14, n=5), "dark"); B("Tail", mesh.rod((-.25, -3.72, 8.60), (.25, -3.72, 8.60), .14, n=6), "bone")
    # ---- the rod it was worked by, snapped off
    p, d = E([-1.16, SHO[1], SHO[2]]), unit(E([-.10, -.62, 1.0])).astype(float); k = 4.1; B("Rod", mesh.lathe(p - d * .45, p + d * k, [(0, .06), (.02, .085), (.36, .075), (.365, .10), (.385, .10), (.39, .075), (1, .075)], 5) + mesh.spike(p + d * (k - .08) + [0, .03, 0], p + d * (k + .55) + [0, .10, 0], .05, 4) + mesh.spike(p + d * (k - .08) - [0, .03, 0], p + d * (k + .28) - [0, .12, 0], .05, 4) + mesh.rod(p - [.10, 0, 0], p + [.16, 0, 0], .20, n=6), "bone")
    return cr
