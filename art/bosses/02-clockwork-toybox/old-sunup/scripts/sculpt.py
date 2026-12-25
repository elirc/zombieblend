"""Old Sunup: a tin rooster off a pecking toy, grown to thirteen and a half studs.  The flat pressed body tips on one axle between two peg legs, and a flat iron seat hangs across the shins from the same axle:
when the seat falls back the beak goes down like a pick."""
from kit import *
from toylib import enamel, steel, brass, turned, bands, flat, rivets, zigzag, H
from tinwork import *
from rig import add_leg
from moves import make_clips

RED, BLUE, CREAM, OCHRE, INK, RUST = "#a8342a", "#2c5a78", "#e0d1a8", "#c48d38", "#1b2126", "#7c3320"
AZ = 7.40; AX = A_(0, 0, AZ)                                    # the axle everything turns on
LX, RX = 1.46, 2.08                                             # legs and seat rods: how far out
at = lambda *q: (q[0] * .96, AZ + (q[1] - 6.5) * .86)            # the body is drawn for an axle at 6.5
W = lambda pts: [at(*q) for q in pts]

BODY = W([(.75, 9.6), (1.75, 9.9), (2.75, 9.55), (3.35, 8.65), (3.40, 7.65), (2.85, 6.65), (1.85, 5.85), (.6, 5.42), (-.7, 5.45), (-1.9, 5.95), (-2.9, 6.85), (-3.55, 7.9), (-3.45, 9.05), (-2.55, 9.2), (-1.4, 8.75), (-.2, 8.95)])
SPINE = W([(1.75, 8.3), (.9, 7.55), (-.6, 7.15), (-2.35, 7.85)])
NECK = W([(.45, 8.6), (.75, 9.7), (1.45, 10.6), (2.05, 11.35), (2.9, 11.75), (3.65, 11.2), (3.70, 10.5), (3.70, 9.7), (3.75, 8.9), (3.05, 8.15), (1.7, 7.9)])
NSPINE = W([(2.1, 8.9), (2.45, 10.0), (2.95, 10.9)])
SKULL = W([(1.90, 10.75), (1.85, 11.6), (2.4, 12.25), (3.25, 12.4), (4.05, 12.0), (4.40, 11.3), (4.10, 10.6), (3.2, 10.28), (2.4, 10.3)])
TAILS = dict(TailA=([(-2.35, 8.6), (-2.75, 10.5), (-3.65, 12.1), (-5.2, 13.10), (-6.95, 12.75), (-8.1, 11.3)], 1.06, .36),
             TailB=([(-2.70, 8.35), (-3.45, 10.2), (-4.65, 11.55), (-6.1, 11.95), (-7.4, 11.2), (-8.05, 9.7)], .98, -.46),
             TailC=([(-2.90, 8.05), (-3.95, 9.35), (-5.1, 10.1), (-5.95, 10.22)], .90, .34),
             TailD=([(-2.95, 7.70), (-4.15, 8.5), (-5.4, 8.65), (-6.5, 8.05), (-7.1, 6.8)], .82, -.38),
             TailE=([(-2.85, 7.30), (-3.9, 7.5), (-4.9, 7.1), (-5.6, 6.2), (-5.9, 5.1)], .70, .24))
TAILS = {k: (W(p), w, x) for k, (p, w, x) in TAILS.items()}


def build_rig():
    r = Rig("biped", 13.5); r.size = dict(head=1.25, H=13.5)
    r.add("Root", None, AX, "Body", dict(x=(-125, 70), y=(-60, 60), z=(-40, 40)), r=.5)
    r.add("Neck", "Root", (0, *at(1.90, 8.9)), limits=dict(x=(-60, 45), y=(-35, 35), z=(-25, 25)), r=.5)
    r.add("Head", "Neck", (0, *at(3.00, 10.85)), limits=dict(x=(-60, 50), y=(-40, 40), z=(-35, 35)), r=.4)
    r.add("Jaw", "Head", (0, *at(3.70, 10.92)), limits=dict(x=(-45, 6), y=(-4, 4), z=(-4, 4)), r=.2); r.heads.append(dict(neck="Neck", head="Head", jaw="Jaw", lag=0.0, side=1))
    r.add("Wattle", "Head", (0, *at(4.12, 10.45)), limits=dict(x=(-8, 90), y=(-30, 30), z=(-40, 40)), r=.14, dangle=dict(stiff=1.0, damp=.30, hang=.85, max=75, clear=False))
    for n, (p, w, x) in TAILS.items(): r.add(n, "Root", (0, *p[0]), limits=dict(x=(-45, 88), y=(-25, 25), z=(-25, 25)), r=.22)
    for s, n in ((-1, "Left"), (1, "Right")): r.add(n + "Wing", "Root", (s * .90, *at(1.05, 8.45)), limits=dict(x=(-60, 60), y=(-40, 40), z=(-12, 100) if s > 0 else (-100, 12)), r=.22)
    r.add("Weight", "Root", AX + A_(RX, 0, 0), limits=dict(x=(-60, 200), y=(-2, 2), z=(-2, 2)), r=.4)
    for s, n in ((-1, "Left"), (1, "Right")): add_leg(r, n, "Root", (s * LX, 0, AZ), (s * LX, -.12, 3.95), (s * LX, 0, .62), (.42, .28, .26), 2.25, "Foot", "Thigh", "Shank", 0.0 if s < 0 else .5, limits=(dict(x=(-150, 150), y=(-60, 60), z=(-80, 80)), dict(x=(-20, 165), y=(-6, 6), z=(-6, 6)), dict(x=(-125, 125), y=(-60, 60), z=(-80, 80))), hinge=(1, 0, 0))
    return r


def paints():
    st = style("toybox", k=2.0, pal=dict(red=RED, blue=BLUE, cream=CREAM), look=Look(ao=.55, cav=.45, edge=.42, top=.14, relief=.35))
    p = dict(iron=steel("#6d6f70", 3), dark=st("plain", 1, base="#14181b"), brass=brass(4), beak=steel("#8d8a80", 6, rusty=.35), glow=cog(lamp(at=(0, AZ), r=1.55)), eye=None)
    p.update(red=enamel(RED, seed=2), blue=enamel(BLUE, seed=5), cream=enamel(CREAM, seed=8, chip=.35), ochre=enamel(OCHRE, seed=11), comb=enamel("#b8382a", seed=12, chip=.5))
    return st, p


def cog(light, teeth=11):
    """The light in the axle slot, with the works dark in front of it: a toothed wheel on the axle and a second one that it drives."""
    def paint(P, N, c):
        col = light(P, N, c)
        for (y, z), r0, r1, n, ph in (((0, AZ), .70, .86, teeth, 0), ((-1.18, AZ + .24), .34, .47, 7, .2)):
            q, w = P[:, 1] - y, P[:, 2] - z; r = np.hypot(q, w); a = (np.arctan2(w, q) / (2 * np.pi) * n + ph) % 1; e = r0 + (r1 - r0) * step(.16, .24, np.abs(a - .5)) ; m = step(e + .02, e - .02, r) * step(r0 * .50, r0 * .56, r); col = mix(col, H("#0a4b52"), m * .92); col = mix(col, H("#0a4b52"), step(r0 * .16, r0 * .12, r) if n == 7 else 0 * r)
        return col
    paint.lit = 1; return paint


def bullseye(e, nrm, look):
    """Pressed toy eye: a hot ring round a small pupil that is set forward and low."""
    M_ = np.asarray(frame(nrm, (0, 0, 1)), F); e = np.asarray(e, F)
    def paint(P, N, c):
        q = (P - e) @ M_; r = np.hypot(q[:, 0], q[:, 1]); o = np.hypot(*(P[:, 1:3] - e[1:] - np.array(look, F)).T); col = mix(np.repeat(H("#38e2d0"), len(P), 0), H("#0b7f88"), step(.23, .29, r)); col = mix(col, H("#06262b"), step(.155, .135, o)); return mix(col, H("#d8fff8"), step(.070, .050, o))
    paint.lit = 1; return paint


def body(cr, p):
    out = closed(BODY, 3); PROF_ = [(0, .05), (.05, .34), (.17, .60), (.38, .82), (.66, .93)]; sh = shell(out, SPINE, PROF_); pr = feathers(RED, CREAM, tip="#c9543a", w=.70, h=.50, L=1.05, flow=-155, seed=1, line=.05)
    cr.add("Body", sh, enamel(RED, side(pr, RED), seed=2, chip=.36), crease=34)
    rim = M._inset(ccw(out), -.17); cr.add("Body", slab(rim, -.06, .06, .02), p["cream"], crease=30)              # the folded seam, held by bent tabs
    for i in range(2, len(rim), 4):
        a, b = A_(*rim[i - 1]), A_(*rim[(i + 1) % len(rim)]); d = (b - a) / np.linalg.norm(b - a); q = A_(-d[1], d[0]); c = A_(*rim[i]) + q * .06; s = 1 if i % 8 < 4 else -1
        cr.add("Body", slab([tuple(c + d * u * .20 + q * v_) for u, v_ in ((-1, -.13), (1, -.13), (.8, .17), (-.8, .17))], -.11, .11, .0), p["iron"], crease=20)
    cr.add("Body", M.rod(AX - A_(2.40, 0, 0), AX + A_(2.40, 0, 0), .24, n=8), p["iron"])
    for s in (1, -1): cr.add("Body", M.rod(AX + A_(s * 2.28, 0, 0), AX + A_(s * 2.50, 0, 0), .38, n=6, ch=.04) + M.lathe(AX + A_(s * 2.48, 0, 0), AX + A_(s * 2.74, 0, 0), [(0, .24), (.5, .20), (1, 0)], 8), p["brass"], crease=30)
    # the axle slot: a long opening with a steel lip, teal inside
    c = A_(*at(-.10, 6.62)); a = np.radians(-12); d = A_(np.cos(a), np.sin(a)); q = A_(-d[1], d[0]); st_ = lambda L, r: [tuple(c + d * s * L + (q * np.cos(t) * s + d * np.sin(t) * s) * r) for s in (1, -1) for t in np.linspace(0, np.pi, 7)]
    for s in (1, -1):
        cr.add("Weak_AxleSlot", slab(st_(.86, .54), s * .70, s * 1.00, .02), p["glow"], on="Body")
        o, m, i = st_(.86, .84), st_(.86, .72), st_(.86, .50); n = len(o); ring_ = ((.62, o), (1.00, m), (1.10, m), (1.10, i), (.62, i)); cr.add("Body", M.Mesh([(s * x, *k) for x, pts in ring_ for k in pts], [t for r_ in range(5) for j in range(n) for t in ((r_ * n + j, r_ * n + (j + 1) % n, ((r_ + 1) % 5) * n + (j + 1) % n), (r_ * n + j, ((r_ + 1) % 5) * n + (j + 1) % n, ((r_ + 1) % 5) * n + j))]), p["iron"], crease=30)
    # torn open on the left of the breast: petals of tin, a gear and the light behind it
    on = drape(sh); c = A_(*at(2.10, 6.98)); rnd = np.random.default_rng(5); jag_ = [tuple(c + A_(np.cos(t), np.sin(t) * .84) * (r + rnd.uniform(-.05, .05))) for t, r in ((2 * np.pi * i / 14, .74 if i % 2 else .50) for i in range(14))]; x = float(on([c])[0])
    cr.add("Glow_Breast", slab(jag_, -(x - .22), -(x + .035), .0), lamp(at=tuple(c), r=.75, seed=4), on="Body")
    for i in range(1, 14, 2):
        a, m, b = A_(*jag_[i - 1]), A_(*jag_[i]), A_(*jag_[(i + 1) % 14]); a, b = a + (m - a) * .04, b + (m - b) * .05; o = m + (m - c) * .10; xs = -on([a, o, b]); tip = c + (m - c) * (.80 + .25 * (i % 4 == 1)); cr.add("Body", M.Mesh([(xs[0] + .06, *a), (xs[1] + .10, *(o + (m - c) * .10)), (xs[2] + .06, *b), (-x - .30 - .10 * (i % 3), *tip), (xs[0] - .05, *a), (xs[2] - .05, *b)], [(0, 1, 2), (4, 3, 1), (4, 1, 0), (5, 1, 3), (5, 2, 1), (4, 5, 3), (0, 2, 5), (0, 5, 4)]), p["red"], crease=20)
    g = A_(-(x + .10), *(c + A_(-.12, .06))); cr.add("Body", M.plate(M.gear(8, .40, .29), .10, g, np.asarray(rot(0, 0, 90), float)) + M.rod(g - A_(.12, 0, 0), g + A_(.40, 0, 0), .10, n=6), p["brass"], crease=25)
    return sh


def head(cr, p, sh):
    ns = shell(closed(NECK, 3), NSPINE, [(0, .06), (.10, .40), (.34, .64), (.66, .72)]); pr = feathers(CREAM, RUST, tip=OCHRE, w=.42, h=.55, L=1.35, flow=-104, sharp=1.3, seed=4); on = drape(ns, sh)
    cr.add("Neck", ns, enamel(CREAM, side(pr, OCHRE), seed=7, chip=.32), crease=34)
    # hackles: three tiers of cut tin points
    tiers = [((.62, 9.55), (3.86, 9.35), (-.55, 7.55), (3.95, 7.25), 7, .34, "#b3602c", RUST, None, .06), ((1.05, 10.20), (3.86, 10.05), (.05, 8.55), (4.30, 8.30), 6, .32, OCHRE, "#6e3517", CREAM, .13), ((1.75, 10.95), (3.86, 10.75), (.95, 9.50), (4.42, 9.25), 5, .30, CREAM, RUST, OCHRE, .20)]
    for s in (1, -1):
        for ti, (a0, a1, b0, b1, n, w, col, edge, tip, off) in enumerate(tiers):
            for i in range(n):
                u = (i + .5) / n; a = A_(*a0) + (A_(*a1) - A_(*a0)) * u; b = A_(*b0) + (A_(*b1) - A_(*b0)) * u + A_(0, -.34 * (i % 2) - .25 * np.sin(np.pi * u)); a, b = at(*a), at(*b); bow = .10 * (.5 - u)
                cr.add("Neck", plume(a, b, w, on, off + .035 * (i % 2), .07, s, bow), enamel(col, feather_ink(a, b, w, col, edge, tip, bow=bow), seed=30 + ti, chip=.16, gloss=.25, grime=.8), crease=30)
    # skull
    cr.add("Head", shell(closed(SKULL, 3), W([(2.75, 11.35), (3.55, 11.35)]), [(0, .06), (.10, .42), (.36, .66), (.70, .72)]), p["red"], crease=34)
    comb = W([(1.55, 11.20), (.55, 11.55), (1.45, 11.95), (.70, 12.70), (1.80, 12.45), (1.55, 13.35), (2.45, 12.72), (2.65, 13.55), (3.15, 12.72), (3.75, 13.25), (3.75, 12.50), (4.55, 12.55), (4.35, 11.90), (4.75, 11.45), (4.2, 11.35), (3.4, 11.9), (2.4, 11.8)])
    cr.add("Head", slab(comb, -.13, .13, .05), p["comb"], crease=25)
    # beak: the head of a pick
    secs = [(at(3.75, 11.36), .56, .60), (at(4.50, 11.48), .50, .54), (at(5.25, 11.34), .39, .43), (at(5.95, 10.98), .28, .32), (at(6.45, 10.42), .16, .20), (at(6.66, 9.85), .03, .04)]; R = []
    for i, ((y, z), w, h) in enumerate(secs):
        d = A_(*secs[min(i + 1, 5)][0]) - A_(*secs[max(i - 1, 0)][0]); d /= np.linalg.norm(d); q = A_(-d[1], d[0]); R.append([(sx * w, y + q[0] * k * h, z + q[1] * k * h) for sx, k in ((-.30, 1), (.30, 1), (1, .20), (.88, -.8), (-.88, -.8), (-1, .20))])
    cr.add("Head", M.loft(R), p["beak"], crease=34)
    for q in (1, -1): cr.add("Head", M.loft([[(q * x, y, z) for x, (y, z) in zip((.30, .44, .50, .40), (at(4.55 + d, 11.62 - d * .20 + k), at(4.55 + d, 11.52 - d * .20), at(4.55 + d, 11.40 - d * .20), at(4.55 + d, 11.42 - d * .20)))] for d, k in ((0, 0), (.18, .10), (.55, .02))]), p["dark"], crease=30)
    J = [(at(3.60, 10.76), .49, .22), (at(4.45, 10.66), .40, .25), (at(5.15, 10.50), .24, .18), (at(5.75, 10.25), .04, .05)]
    cr.add("Jaw", M.loft([[(sx * w, y, z + k * h) for sx, k in ((-1, .8), (1, .8), (.7, -1), (-.7, -1))] for (y, z), w, h in J]), p["beak"], crease=34)
    cr.add("Jaw", M.rod((-.62, *at(3.70, 10.92)), (.62, *at(3.70, 10.92)), .22, n=8, ch=.03), p["brass"], crease=30)
    for s in (1, -1):
        e = A_(s * .68, *at(3.50, 11.52)); nrm = unit(A_(s, .50, .05)).astype(float)
        cr.add("Head", M.lathe(e - nrm * .25, e + nrm * .16, [(0, .52), (.7, .52), (1, .41)], 14), p["cream"], crease=30); cr.add("Glow_Eyes", M.lathe(e + nrm * .10, e + nrm * .34, [(0, .32), (.45, .28), (1, .10)], 12), bullseye(e, nrm, (.04, -.04)), on="Head")
        R = []
        for (y, z), x, w, h in ((at(2.35, 12.42), .98, .26, .16), (at(3.10, 12.18), 1.00, .34, .24), (at(3.95, 11.80), .80, .34, .26), (at(4.62, 11.52), .46, .26, .18)): R.append([(s * (x + w), y, z - h * .1), (s * (x + w * .5), y, z + h), (s * (x - w), y, z + h * .8), (s * (x - w), y, z - h * .8), (s * (x + w * .6), y, z - h * .9)])
        cr.add("Head", M.loft(R), p["comb"], crease=25)
        w_ = W([(4.10, 10.55), (4.62, 10.05), (4.72, 9.25), (4.42, 8.45), (4.02, 9.15), (3.85, 10.05)]); cr.add("Wattle", slab(closed(w_, 2), s * .14, s * .30, .03), p["comb"], crease=30)
    q = at(4.12, 10.45); cr.add("Wattle", M.rod((-.44, *q), (.44, *q), .13, n=6), p["iron"])


def wings(cr, p, sh):
    on = drape(sh); J = cr.rig.at("RightWing").astype(float); o = (1.05, 8.45)
    for s, n in ((-1, "Left"), (1, "Right")): q = J * A_(s, 1, 1); cr.add(n + "Wing", M.rod(q - A_(s * .30, 0, 0), q + A_(s * .42, 0, 0), .30, n=8, ch=.05), p["brass"], crease=30)
    # long quills, then coverts, then the shoulder plate
    tips = [(-1.0, 5.95), (-1.95, 6.05), (-2.75, 6.45), (-3.45, 7.05), (-4.0, 7.75), (-4.2, 8.45)]
    for i, t in enumerate(tips):
        a, b = at(o[0] - .55, o[1] - .35 + .10 * i), at(*t); cr.pair("Armor_*Wing", plume(a, b, .36, on, .05 + .035 * i, .07, 1, -.12, n=4, far=.16), enamel(BLUE, feather_ink(a, b, .36, BLUE, INK, CREAM if i % 2 else None, bow=-.12), seed=40 + i, chip=.40), on="*Wing", crease=28)
    for i, t in enumerate([(-.35, 6.75), (-1.15, 6.95), (-1.75, 7.40), (-2.1, 7.95), (-2.0, 8.45)]):
        a, b = at(o[0] - .15, o[1] - .25 + .10 * i), at(*t); cr.pair("Armor_*Wing", plume(a, b, .33, on, .24 + .03 * i, .07, 1, -.08, n=3), enamel(CREAM, feather_ink(a, b, .33, CREAM, RUST, RED, bow=-.08), seed=50 + i, chip=.36), on="*Wing", crease=28)
    x = float(on([at(*o)])[0]); cr.pair("Armor_*Wing", slab(closed(W([(1.85, 8.75), (1.0, 9.15), (.0, 8.75), (-.35, 8.25), (.2, 7.75), (1.1, 7.70), (1.75, 8.1)]), 2), x - .10, x + .52, .10), enamel(BLUE, side(feathers(BLUE, CREAM, w=.44, h=.34, L=.70, flow=-160, seed=9, line=.045), BLUE), seed=5, chip=.36), on="*Wing", crease=28)


def tail(cr, p):
    for i, (n, (path, w, x)) in enumerate(TAILS.items()):
        P_ = [(0, .50), (.12, .72), (.45, 1.0), (.75, .74), (.93, .30), (1, .03)] if n != "TailC" else [(0, .5), (.2, .8), (1, 1.0)]; f = along_path(path); a, b = ((BLUE, CREAM), (RED, OCHRE), (CREAM, RUST), (BLUE, CREAM), (RED, OCHRE))[i]
        def pr(P, N, f=f, a=a, b=b, w=w, P_=P_): t, o = f(P); half = np.interp(t, *zip(*P_)) * w * .5; c = fillcol(P, a) * (.75 + .35 * t)[:, None]; c = mix(c, H(b), step(.20, .15, half - np.abs(o)) * .95); return np.clip(mix(c, H(b), step(.05, .025, np.abs(o))), 0, 1).astype(F)
        cr.add(n, blade(path, [(t, w * q) for t, q in P_], [(0, .17), (.6, .13), (1, .05 if n != "TailC" else .11)], (x * .25, x * 2.0), 3), enamel(a, pr, seed=20 + i, chip=.42), crease=22)
        J = A_(0, *path[0]); cr.add(n, M.rod(J - A_(.34, 0, 0), J + A_(.34, 0, 0), .26, n=8), p["iron"])


def legs(cr, p):
    H_, K, A = (cr.rig.at("Right" + n).astype(float) for n in ("Thigh", "Shank", "Foot"))
    band = lambda P, N: C_[np.select([P[:, 2] > AZ - .9, (P[:, 2] > 4.6) & (P[:, 2] < 5.0), (P[:, 2] > 2.55) & (P[:, 2] < 2.95), (P[:, 2] > 5.12) & (P[:, 2] < 5.22), (P[:, 2] > 3.07) & (P[:, 2] < 3.17)], [1, 1, 1, 2, 2], 0)]; C_ = np.concatenate([H(OCHRE), H(RED), H(CREAM)]); peg = enamel(OCHRE, band, seed=11, chip=.46)
    cr.pair("*Thigh", M.rod(H_ - A_(.27, 0, 0), H_ + A_(.27, 0, 0), .50, n=12, ch=.05), p["ochre"], crease=30)
    cr.pair("*Thigh", M.lathe(H_, K, [(0, .24), (.12, .30), (.87, .21), (.91, .30), (1, .30)], 9), peg, crease=40); cr.pair("*Thigh", M.rod(K - A_(.36, 0, 0), K + A_(.36, 0, 0), .30, n=9, ch=.04), p["iron"], crease=30)
    cr.pair("*Shank", M.lathe(K + A_(0, 0, .16), A - A_(0, 0, .14), [(0, .20), (.09, .22), (.12, .28), (.82, .21), (.91, .27), (1, .27)], 9), peg, crease=40)
    b = A_(LX, -.15, 2.55); cr.pair("*Shank", M.sweep(spline([b, b + A_(0, -.65, -.04), b + A_(0, -1.30, .30), b + A_(0, -1.62, 1.00)], 2), [.27, .26, .24, .20, .15, .09, .02], 6), p["beak"], crease=50)
    toes = []
    for a, L in ((-32, 1.60), (0, 2.05), (32, 1.60), (180, 1.0)):
        q = np.radians(a); d = A_(np.sin(q), np.cos(q), 0); n = A_(d[1], -d[0], 0); o = A_(A[0], A[1], 0); R = []
        for t, w, z0, z1 in ((-.04 if a == 180 else 0, .24 if a == 180 else .26, .0, .50 if a == 180 else .52), (.50, .27, .0, .40), (.58, .20, .0, .32), (.78, .27, .0, .34), (1.0, .03, .0, .06)): c = o + d * L * t; R.append([c - n * w + A_(0, 0, z0), c + n * w + A_(0, 0, z0), c + n * w * .7 + A_(0, 0, z1), c - n * w * .7 + A_(0, 0, z1)])
        toes.append(M.loft(R))
    cr.pair("*Foot", sum(toes, None), p["ochre"], crease=30); cr.pair("*Foot", M.lathe(A_(A[0], A[1], 0), A + A_(0, 0, .12), [(0, .42), (.6, .42), (1, .30)], 9), p["ochre"], crease=30)


def weight(cr, p):
    E = A_(0, 1.04, 1.78)
    for s in (1, -1):
        a, b = A_(s * RX, 0, AZ), A_(s * RX, E[1], E[2]); d = unit(b - a).astype(float)
        cr.add("Weight", M.rod(a - A_(.13, 0, 0), a + A_(.13, 0, 0), .46, n=10, ch=.03), p["iron"], crease=30); cr.add("Weight", M.plank(a + d * .2, b + d * .1, .22, .36, up=(0, 1, 0)), p["iron"], crease=30)
        cr.add("Weight", M.box(b + A_(0, 0, 0), (.56, .90, .86), .05), p["iron"], crease=30); cr.add("Weight", M.box(E + A_(s * 2.72, 0, 0), (.60, 1.62, .66), .07), p["iron"], crease=30)
    cr.add("Weight", M.box(E, (5.9, 1.50, .50), .07), enamel(RED, lambda P, N: mix(fillcol(P, RED), H(CREAM), step(.03, .0, np.abs(np.abs(P[:, 0]) - 1.15) - .20) + step(.02, .0, np.abs(np.abs(P[:, 0]) - .72) - .07)), seed=17, chip=.5), crease=30)


def extras(cr, p):
    for s in (1, -1):                                             # the rump bracket that holds the five blades
        pts = W([(-2.05, 8.75), (-2.35, 9.05), (-2.85, 8.75), (-3.30, 8.05), (-3.30, 7.35), (-2.95, 6.95), (-2.55, 7.25), (-2.45, 7.95)]); cr.add("Body", slab(closed(pts, 1), s * .36, s * .50, .03), p["brass"], crease=28)
        for q in ((-2.30, 8.72), (-3.05, 8.28), (-3.12, 7.55), (-2.62, 7.45)): cr.add("Body", M.rivet(A_(s * .50, *at(*q)), (s, 0, 0), .10), p["iron"])
        for q in (-.17, .17): cr.add("Weight", M.rivet(A_(s * 2.86, 1.04 + q * 2.4, 2.10), (0, 0, 1), .11, 6), p["brass"])
        cr.add("Weight", M.rivet(A_(s * 3.02, 1.04, 1.78), (s, 0, 0), .16, 6), p["brass"])
    A = cr.rig.at("RightFoot").astype(float)
    for a, L in ((-32, 1.60), (0, 2.05), (32, 1.60), (180, 1.0)):
        q = np.radians(a); d = A_(np.sin(q), np.cos(q), 0); o = A_(A[0], A[1], 0) + d * L; cr.pair("*Foot", M.sweep([o - d * .42 + A_(0, 0, .20), o - d * .10 + A_(0, 0, .30), o + d * .16 + A_(0, 0, .20), o + d * .26 + A_(0, 0, .03)], [.13, .15, .10, .02], 5), p["beak"], crease=40)


def make():
    rig = build_rig(); st, p = paints()
    cr = Creature("Old Sunup", rig, st, kind="boss", asym="the middle tail blade is snapped off short; the breast is torn open on its LEFT side", clips=make_clips(rig), hero=dict(clip="walk", t=.9, yaw=-42, pitch=2, attack="peck"))
    sh = body(cr, p); head(cr, p, sh); wings(cr, p, sh); tail(cr, p); legs(cr, p); weight(cr, p); extras(cr, p); return cr
