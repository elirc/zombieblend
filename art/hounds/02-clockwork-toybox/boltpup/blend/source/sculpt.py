"""Boltpup: a very long, very low tin dachshund made of six hex nuts threaded on a line of lights, with bolts standing up along its back."""
import math
from kit import *
from tintools import *
import moves

CHEST, NECK, HEAD, JAW = (2.32, 1.70), (2.78, 2.02), (3.06, 2.92), (3.36, 2.66)
JY = [1.62, .50, -.62, -1.74, -2.86]; JZ = 1.70                                          # the five joints of the back
NAMES = ["Seg1", "Seg2", "Seg3", "Seg4", "Hips"]
SHO, ELB, WRI = (.86, 2.30, 1.62), (1.10, 1.88, 1.02), (1.16, 2.22, .46)
HIP, KNE, ANK = (.77, -3.44, 1.62), (1.08, -3.02, 1.08), (1.14, -3.60, .46)
TAIL, EAR = (-3.84, 2.13), (.48, 3.14, 3.62)
SPAN = [(1.76, 2.98, 1.12), (.64, 1.48, .98), (-.50, .38, .88), (-1.62, -.74, .84), (-2.74, -1.86, .90), (-4.00, -2.98, 1.04)]      # each nut: from y, to y, radius


def skeleton():
    S = 2.7; g = Rig("quad", S); g.size = dict(shoulder=S, length=2.4, width=1.1, leg=.6, hip=1.0, belly=.75, bulk=1.0, chest_y=SHO[1], hip_y=HIP[1], head=1.2, paw=1.0, stance="sprawl"); p = lambda q, x=0: (x, *q)
    g.add("Root", None, p(CHEST), "Chest", dict(x=(-75, 75), y=(-180, 180), z=(-95, 95)), r=.4)
    for i, n in enumerate(NAMES): g.add(n, "Root" if i == 0 else NAMES[i - 1], (0, JY[i], JZ), limits=dict(x=(-70, 70), y=(-50, 50), z=(-90, 90)), r=.30)
    add_head(g, "Root", p(NECK), p(HEAD), p(JAW), (.32, .30, .12)); g.limit("Neck", x=(-84, 80)); g.limit("Head", x=(-75, 75))
    wide = (dict(x=(-150, 150), y=(-75, 75), z=(-85, 85)), dict(x=(-150, 150), y=(-10, 10), z=(-10, 10)), dict(x=(-150, 150), y=(-80, 80), z=(-85, 85))); m = lambda q, s: (s * q[0], q[1], q[2])
    for s, n in ((-1, "Left"), (1, "Right")):
        ph = 0.0 if s < 0 else .5
        add_leg(g, n + "Front", "Root", m(SHO, s), m(ELB, s), m(WRI, s), (.24, .17, .15), .82, "Paw", phase=(ph + .25) % 1, hinge=(1, 0, 0), limits=wide); add_leg(g, n + "Hind", "Hips", m(HIP, s), m(KNE, s), m(ANK, s), (.24, .17, .15), .82, "Paw", phase=ph, hinge=(1, 0, 0), limits=wide)
    for s, n in ((-1, "Left"), (1, "Right")): g.add(n + "Ear", "Head", (s * EAR[0], *EAR[1:]), limits=dict(x=(-80, 80), y=(-30, 30), z=(-90, 90)), r=.12, dangle=dict(stiff=1.3, damp=.25, hang=.7, max=55))
    g.add("Tail", "Hips", p(TAIL), limits=dict(x=(-60, 95), y=(-60, 60), z=(-60, 60)), r=.14)
    return g


def make():
    rig = skeleton(); st = style("toybox")
    cr = Creature("Boltpup", rig, st, size="S", asym="a tin plate is torn open on its RIGHT flank, and the bolt before it is knocked over to its LEFT", clips=dict(walk=moves.walk, bite=moves.bite, howl=moves.howl, death=moves.death), hero=dict(clip="bite", t=1.5, yaw=-46, pitch=8))
    iron_, bra, dark = steel(seed=7), brass(seed=5), "dark"
    ends = lambda a, b, r: (lambda P: step(.10, .0, np.minimum(P[:, 1] - a, b - P[:, 1])))

    def coat(i, base, mark, colour, seed):                                               # a nut painted like a toy block: bare turned ends, brass strap, a printed disc on each side
        a, b, r = SPAN[i]; m = (a + b) / 2

        def f(P, N, col):
            y, z = P[:, 1], P[:, 2]; side = step(.7, .9, np.abs(N[:, 0])); d = np.hypot(y - m, z - 1.70)
            if mark: col = mix(col, hx(CREAM if base != CREAM else NAVY), side * step(.40, .38, d)); c = (0, m, 1.70); col = np.where(side[:, None] > .5, star(P, col, c, .32, colour, 0) if mark == "star" else mix(col, hx(colour), step(.02, -.02, (np.abs(y - m) + np.abs(z - 1.70)) - .30 if mark == "diamond" else np.maximum(np.abs(y - m), np.abs(z - 1.70)) - .20 if mark == "square" else np.abs(d - .20) - .08)), col)
            e = np.minimum(y - a, b - y); col = mix(col, hx(CREAM if base != CREAM else RED), step(.03, .015, np.abs(e - .24))); return col
        p = enamel(base, f, seed=seed, chip=.55); return blend(p, iron_, lambda P, N, c: step(.13, .10, np.minimum(P[:, 1] - a, b - P[:, 1])))
    looks = [(RED, "star", BLUE), (CREAM, "ring", BLUE), (BLUE, "diamond", RED), (RED, None, CREAM), (CREAM, "square", RED), (BLUE, "star", RED)]
    parts = ["Chest"] + NAMES
    for i, (n, (a, b, r)) in enumerate(zip(parts, SPAN)):
        z = 1.70; cr.add(n, pointy(a, b, z, r), coat(i, *looks[i], seed=11 + i), ball=False)
        if i: cr.add(n, M.rod((0, JY[i - 1] + .30, JZ), (0, b - .3, JZ), .30, n=6), iron_, ball=False)
        if i < 5: cr.add("Glow_Link%d" % (i + 1), M.ball((0, JY[i], JZ), (.60, .42, .60), 8, 4), "glow", on=n, uv=.6)

    # ---- bolts along the back
    def spine(n, y, h, lean=(0, -.12), r=.15, head=.33, seed=0): t = 1.70 + SPAN[parts.index(n)][2]; cr.add(n, bolt((0, y, t - .25), (lean[0], y + lean[1], t + h), r, head, .24, 3), steel(seed=30 + seed), ball=False)
    spine("Seg1", 1.06, .62, seed=1); spine("Seg2", -.06, .50, lean=(-.55, .05), seed=2); spine("Seg3", -1.18, .95, seed=3); spine("Seg4", -2.30, .70, seed=4)

    # ---- torn plate on the right flank
    c = v(.84 * .866, -1.18, 1.70); cr.add("Weak_Core", M.lathe(c - (.10, 0, 0), c + (.03, 0, 0), [(0, .40), (1, .40)], 9), lens(c, (1, 0, 0), .46, slit=0), on="Seg3", weak=True)
    d = lambda t, q, x: c + v(x, q * math.cos(t), q * math.sin(t))
    for k, L in enumerate((.42, .24, .50, .30, .56, .26)):
        a = 2 * math.pi * (k + .2) / 6; w = 2 * math.pi / 6 * .44; h = .24 + .08 * (k % 3)
        cr.add("Seg3", M.loft([[d(a - w, h, -.04), d(a + w, h + .05, -.04), d(a + w, h + .14, .02), d(a - w, h + .12, .02)], [d(a - w * .5, h + .14, .24), d(a + w * .5, h + .16, .24), d(a + w * .5, h + .20, .20), d(a - w * .5, h + .18, .20)], [d(a + .12, h + .16 + L * .7, .20 + L * .35)]]), enamel(RED, seed=40 + k, chip=.9), ball=False)

    # ---- tail: one long bolt
    cr.add("Tail", bolt((0, -3.62, 1.80), (0, -5.05, 3.95), .17, .40, .30, 6, depth=.30), iron_, ball=False)

    # ---- neck and head
    cr.add("Neck", bolt((0, 2.55, 1.62), (0, 3.18, 3.10), .46, 0, 0, 4, 8, .22), iron_)
    f = v(0, 2.92, 1.30); cr.add("Chest", M.lathe(f, f + (0, .20, 0), [(0, .46), (.55, .46), (1, .34)], 8), bra, ball=False); cr.add("Chest", M.box((0, 3.10, 1.30), (.62, .09, .13)).at((0, 0, 0)), dark, ball=False)
    cr.add("Hips", M.lathe((0, -3.90, 2.22), (0, -4.10, 2.40), [(0, .36), (.6, .36), (1, .28)], 6), bra, ball=False)
    cr.add("Head", M.lathe((0, 2.74, 3.22), (0, 2.53, 3.22), [(0, .26), (.6, .26), (1, .18)], 6), bra, ball=False)
    cr.add("Head", bolt((0, 3.10, 3.70), (0, 2.96, 4.24), .13, .27, .19, 2), steel(seed=36), ball=False)
    def skull(P, N, col):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; col = mix(col, hx(CREAM), step(.02, -.02, x - .10 - .10 * np.clip(y - 3.3, 0, 1)) * step(.4, .6, N[:, 2])); return studs(P, col, [(s * .62, 3.02 + .0 * i, zz) for s in (-1, 1) for i, zz in enumerate((2.86, 3.14))], .05)
    def snout(P, N, col): z = P[:, 2] - 2.92 + .10 * (P[:, 1] - 4); col = mix(col, hx(RED), step(.035, .02, np.abs(z + .10)) * step(.5, .7, np.abs(N[:, 0]))); return mix(col, hx(NAVY), step(.10, .08, np.abs(P[:, 0])) * step(.5, .7, N[:, 2]))
    cr.add("Head", ybox([(2.62, 2.70, 3.56, .46, .38, .12), (2.90, 2.56, 3.86, .70, .54, .20), (3.56, 2.56, 3.92, .74, .56, .20), (4.00, 2.64, 3.54, .62, .48, .15)]), enamel(NAVY, skull, seed=20), uv=1.35)
    cr.add("Head", ybox([(3.72, 2.66, 3.48, .58, .46, .10), (4.18, 2.68, 3.40, .53, .40, .11), (5.42, 2.72, 3.18, .42, .31, .09), (5.62, 2.80, 3.10, .32, .24, .07)]), enamel(CREAM, snout, seed=21), uv=1.35)
    cr.add("Head", M.lathe((0, 5.48, 3.10), (0, 6.00, 3.13), [(0, .24), (.38, .28), (.80, .17), (1, .06)], 6), dark)
    cr.add("Jaw", ybox([(3.12, 2.26, 2.64, .42, .46, .09), (3.60, 2.10, 2.58, .50, .54, .12), (5.16, 2.26, 2.58, .39, .41, .10), (5.38, 2.36, 2.56, .29, .31, .07)]), enamel(BLUE, seed=22), ball=False)
    cut = [(3.80, 2.98, 3.32), (3.18, 2.75, 3.54), (2.50, 2.62, 3.66), (1.88, 2.76, 3.57), (1.52, 3.10, 3.28)]; leaf = [(a, z) for z, a, b in cut] + [(b, z) for z, a, b in cut[::-1]]      # the ear, cut from sheet tin: height, back edge, front edge
    rim = np.array(leaf, F); rim2 = np.roll(rim, -1, 0)

    def earprint(P, N, col):                                                              # cream line inside the edge of the tin, and a star
        w = P[:, None, 1:3] - rim[None]; e = (rim2 - rim)[None]; t = np.clip((w * e).sum(2) / (e * e).sum(2), 0, 1); d = np.sqrt(((w - t[..., None] * e) ** 2).sum(2)).min(1); col = mix(col, hx(CREAM), step(.015, -.015, np.abs(d - .13) - .035)); return star(P, col, (0, 3.16, 2.26), .27, CREAM, 0)
    for s in (-1, 1):
        cr.add("Head", saw((s * .555, 3.72, 2.80), (s * .42, 5.42, 2.82), (0, 0, -.06), 7, .27, .04, (s, 0, 0), rag=.35, seed=1), iron_); cr.add("Jaw", saw((s * .50, 3.70, 2.46), (s * .37, 5.20, 2.48), (0, 0, .10), 6, .22, .04, (s, 0, 0), rag=.3, seed=2), iron_)
        cr.add("Head", M.spike((s * .33, 5.36, 2.86), (s * .36, 5.46, 2.22), .10, 4), iron_); cr.add("Jaw", M.spike((s * .26, 5.20, 2.48), (s * .29, 5.33, 3.00), .085, 4), iron_)
        cr.add("Head", M.rod((s * .56, 3.36, 2.70), (s * .86, 3.36, 2.70), .29, n=6), bra)
        e = v(s * .42, 3.98, 3.58); n = unit(v(s * .42, 1, .12)); cr.add("Head", M.lathe(e - n * .22, e + n * .10, [(0, .31), (1, .31)], 6), bra); cr.add("Glow_Eyes", M.lathe(e + n * .05, e + n * .18, [(0, .23), (.5, .20), (1, .08)], 9), lens(e, n, .23, slit=.22), on="Head")
        cr.add("Head", M.loft([[(-.36, -.36, -.05), (.36, -.36, -.05), (.36, -.36, .05), (-.36, -.36, .05)], [(-.41, .27, -.06), (.41, .27, -.06), (.41, .27, .06), (-.41, .27, .06)]]).at((s * .43, 3.96, 3.84), rot(-27, -s * 23, -s * 14)), enamel(RED, seed=23))
    bow = lambda z: .76 + .32 * max(3.7 - z, 0) ** 1.05
    cr.pair("*Ear", M.loft([[(bow(z) - .03, a, z), (bow(z) - .03, b, z), (bow(z) + .03, b, z), (bow(z) + .03, a, z)] for z, a, b in cut]), enamel(RED, earprint, seed=24, chip=-.1, scratch=0, rust=.3)); cr.pair("*Ear", M.rod((.34, *EAR[1:]), (.95, *EAR[1:]), .17, n=6), bra)
    cr.add("Jaw", M.rod((-.56, *JAW), (.56, *JAW), .20, n=6), iron_, ball=False)
    cr.add("Glow_Throat", M.box((0, 3.95, 2.64), (.72, .80, .10)), "glow", on="Head")

    # ---- legs
    sq = [(1, .7), (.7, 1), (-.7, 1), (-1, .7), (-1, -.7), (-.7, -1), (.7, -1), (1, -.7)]
    for e, a, b, c_, col, col2 in (("Front", SHO, ELB, WRI, CREAM, NAVY), ("Hind", HIP, KNE, ANK, CREAM, NAVY)):
        a, b, c_ = v(*a), v(*b), v(*c_); q = "*%s" % e
        cr.pair(q + "Upper", M.rod(a - (.40, 0, 0), a + (.32, 0, 0), .40, n=6, ch=.05), bra); cr.pair(q + "Upper", wingnut(a + (.30, 0, 0), .30, tilt=35 if e == "Front" else -30), iron_); cr.pair(q + "Upper", M.sweep([a + (.05, 0, .1), b - (0, 0, .12)], [.27, .23], sec=sq), enamel(RED, seed=25))
        cr.pair(q + "Lower", M.sweep([b + (0, 0, .15), (b + c_) / 2 + (0, 0, .05), c_ - (0, 0, .12)], [.18, .22, .30], sec=sq), enamel(col, seed=26, mud=.8))
        cr.pair(q + "Lower", M.rod(b - (.26, 0, 0), b + (.28, 0, 0), .17, n=6), bra)
        y = float(c_[1])
        paw = ybox([(y - .34, 0, .40, .28, .24, .07), (y + .05, 0, .64, .36, .26, .09), (y + .52, 0, .42, .42, .32, .08)])
        for k in (-1, 0, 1): paw = paw + ybox([(y + .44, 0, .36, .125, .11, .03), (y + .84 + .06 * (k == 0), 0, .27, .125, .10, .03)]).at((k * .275, 0, 0))
        R = rot(0, 0, -10); T = lambda m: m.at(v(0, -y, 0)).at((c_[0], y, 0), R)
        cr.pair(q + "Paw", T(paw), enamel(col2, seed=27, mud=.25)); cr.pair(q + "Paw", T(sum((M.spike((k * .275, y + .80, .14), (k * .30, y + 1.14 + .06 * (k == 0), .02), .075, 4) for k in (-1, 0, 1)), None)), iron_)
    return cr


def pointy(a, b, z, r, ch=.17, end=.60):
    """Hex nut lying along the body with a ridge on top and flat, upright sides; turned-down ends."""
    ring = lambda y, q: [(q * math.cos(math.radians(30 + 60 * i)), y, z + q * math.sin(math.radians(30 + 60 * i))) for i in range(6)]; return M.loft([ring(a, r * end), ring(a + ch * .4, r * .88), ring(a + ch, r), ring(b - ch, r), ring(b - ch * .4, r * .88), ring(b, r * end)])
