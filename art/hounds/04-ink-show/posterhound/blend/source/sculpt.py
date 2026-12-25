"""Posterhound: a lean hound folded from old show bills like a paper dart.  Nose, back and rump are one straight line; the ears are the dart's wings."""
from kit import *
from foldlib import *
import moves

S = 3.9
SHO, ELB, WRI = (.50, 1.12, 2.90), (.72, .56, 1.86), (.72, .84, .56)
HIP, KNE, ANK = (.24, -1.80, 3.46), (.76, -1.05, 2.05), (.78, -2.40, 1.24)
NECK, HEAD, JAW, EAR = (1.62, 3.30), (2.66, 3.24), (3.02, 2.90), (.22, 2.66, 3.48)
SLOPE = math.radians(17.2)                                                               # nose to rump


def skeleton():
    g = Rig("quad", S); g.size = dict(shoulder=S, length=1.2, width=.9, leg=.75, hip=1.12, belly=1.6, bulk=.8, chest_y=SHO[1], hip_y=HIP[1], head=1.25, paw=1.0, stance="dog"); p = lambda q, x=0: (x, *q)
    g.add("Root", None, (0, .70, 3.05), "Chest", dict(x=(-75, 75), y=(-180, 180), z=(-95, 95)), r=.3)
    g.add("Spine", "Root", (0, -.45, 3.62), "Hips", dict(x=(-38, 38), y=(-25, 25), z=(-24, 24)), r=.3)
    add_head(g, "Root", p(NECK), p(HEAD), p(JAW), (.24, .24, .12)); g.limit("Neck", x=(-78, 80)); g.limit("Head", x=(-70, 72)); g.limit("Jaw", x=(-62, 14))
    m = lambda q, s: (s * q[0], q[1], q[2]); fr = (dict(x=(-110, 110), y=(-60, 60), z=(-80, 80)), dict(x=(-150, 150), y=(-12, 12), z=(-12, 12)), dict(x=(-140, 140), y=(-70, 70), z=(-80, 80)))
    for s, n in ((-1, "Left"), (1, "Right")):
        ph = 0.0 if s < 0 else .5
        add_leg(g, n + "Front", "Root", m(SHO, s), m(ELB, s), m(WRI, s), (.22, .17, .15), .60, "Paw", phase=(ph + .10) % 1, hinge=(1, 0, 0), limits=fr)
        add_leg(g, n + "Hind", "Spine", m(HIP, s), m(KNE, s), m(ANK, s), (.24, .17, .14), 1.0, "Paw", phase=ph, hinge=(1, 0, 0), limits=fr)
    for s, n in ((-1, "Left"), (1, "Right")): g.add(n + "Ear", "Head", m(EAR, s), limits=dict(x=(-40, 40), y=(-60, 60), z=(-95, 95)), r=.14)
    g.add("Tail", "Spine", (0, -2.12, 4.18), limits=dict(x=(-60, 80), y=(-60, 60), z=(-60, 60)), r=.16)
    return g


# ---------------------------------------------------------------- what is printed where
side = lambda P: np.where(P[:, 0] >= 0, 1, -1).astype(F)


def along(P):
    """Picture plane of the flanks: u to the reader's right, v up, tilted with the dart line."""
    c, s = F(math.cos(SLOPE)), F(math.sin(SLOPE)); return side(P) * (P[:, 1] * c - P[:, 2] * s), P[:, 1] * s + P[:, 2] * c


def tint(P, h): return np.repeat(hx(h), len(P), 0).astype(F)
def tent(a, b, w, t0=0.0): return lambda P, t: mix(tint(P, a), hx(b), np.clip(.5 + (np.abs(((t - t0) / w) % 2 - 1) - .5) * w / .022, 0, 1))


def billing(text, ground, ink, rule, seed, s):
    """Show bill whose type grows with the wing: small at the neck, huge at the tail end."""
    V0, U0, U1, D0, D1 = 3.98, .95, -3.30, .22, 1.62; k = (D1 - D0) / (U0 - U1); q = np.zeros(1, F); L = sum(glyph(c, q, q)[1] for c in text) + .1 * (len(text) - 1)

    def paint(P, N, c):
        u, v = along(P); a = np.clip(U0 - s * u, .0, 5); d = D0 + k * a; h = (V0 - v) / d; w = np.log(d / D0) / k; col = paper_(P, tint(P, ground), seed); last = 5.12
        t = last - w if s > 0 else w - (last - .60 * L)
        col = mix(col, hx(rule), inked(P, on((np.abs(h - .10) - .028) * d), seed + 1, .3)); col = mix(col, hx(rule), inked(P, on((np.abs(h - .955) - .035) * d), seed + 2, .3)); col = mix(col, hx(BLACK), on((np.abs(h - .165) - .010) * d))
        col = mix(col, hx(ink), inked(P, on(word(t, (.875 - h), text, 0, 0, .64, .60 / .64) * d), seed + 3, .42))
        return finish(P, N, c, creases(col, u, v, (-s * .35, -s * -.55 - s * 0, -s * 1.9)), seed)
    return paint


def make():
    rig = skeleton(); rig.layers = [moves.wings]; st = style("ink", look=Look(ao=.55, cav=.0, edge=.0, top=.16, cool=(1, .95, .90), steps=0, relief=.2))
    cr = Creature("Posterhound", rig, st, size="M", asym="the tip of its LEFT ear is torn off", hero=dict(clip="bite", t=1.45, yaw=-38, pitch=8),
                  clips=dict(walk=dict(pace=1.45, stride=.88, neck=-3, head=1, jaw=-3), bite=dict(pace=1.45, rear=23, rear_head=-12, gape=42, neck=-3, reach=1.1), howl=dict(pace=1.25, neck=-3, up=32, up_head=28, gape=38), death=moves.death))

    def B(n, m, p, border=None, on=None, seed=0, amt=.85, inside=.085, **k): cr.add(n, m, worn(m, cr.paint(p), seed, amt, border=border, inside=inside), on=on, crease=1, **{"ball": False, **k})
    def D(n, m, p, border=None, on=None, seed=0, amt=.85, inside=.085, **k): cr.pair(n, m, worn(m, cr.paint(p), seed, amt, border=border, inside=inside), on=on, crease=1, **{"ball": False, **k})
    def flat(h, seed=0, stain=.3): return lambda P, N, c: paper_(P, tint(P, h), seed, stain if h in (CREAM, PALE) else 0)
    cream, black, red = flat(CREAM), flat(BLACK, 3), flat(RED, 5); half = lambda q: q[::-1]
    def tack(n, p, d, on=None): B(n, mesh.rivet(p, d, .055, 5), flat("#2c2622"), on=on, amt=.5, shadow=False)

    # ---- trunk: valley, ridge, side, keel
    def trunk(P, N, c):
        u, v = along(P); y, x = P[:, 1], np.abs(P[:, 0]); col = tent(CREAM, RED, .30, .12)(P, y + .36 * P[:, 2]); col = paper_(P, col, 2, .15); up = step(.25, .45, N[:, 2]); top = paper_(P, tint(P, CREAM), 2); top = mix(top, hx(BLACK), on(x - .085)); top = mix(top, hx(RED), on(np.abs(x - .145) - .018)); top = mix(top, hx(BLACK), inked(P, on(np.abs(((y / .34) % 1) - .5) * .34 + np.abs(x - .27) * 1.3 - .075), 2, .3))
        rear = step(-.4, -.6, N[:, 1]); return mix(mix(col, top, up), tint(P, RED) * .8, rear)
    B("Chest", rings(kite([(2.02, 3.32, .15, 3.44, .30, 3.18, 2.70), (1.42, 3.62, .32, 3.84, .70, 3.12, 1.56), (.45, 3.84, .36, 4.14, .74, 3.18, 1.84), (-.80, 4.06, .34, 4.42, .58, 3.50, 2.95)])), trunk, uv=.72)
    B("Hips", rings(kite([(-.20, 3.92, .28, 4.22, .52, 3.52, 3.04), (-1.10, 4.14, .36, 4.56, .62, 3.66, 2.98), (-2.25, 4.40, .42, 4.90, .66, 3.90, 2.90), (-2.70, 4.52, .46, 5.06, .70, 4.06, 3.16), (-2.68, 4.44, .38, 4.92, .58, 4.04, 3.30), (-2.36, 4.32, .28, 4.72, .42, 3.96, 3.44)])), trunk, uv=.72)
    s = Sheet(); a, b, d = s.p(0, 2.16, 2.62), s.p(0, 1.58, 1.34), s.p(0, .62, 1.62)                                                     # a second bill folded round the prow of the chest
    for q in (1, -1):
        a1, b1, d1 = s.p(.40 * q, 1.98, 3.06), s.p(.66 * q, 1.30, 2.62), s.p(.52 * q, .72, 2.34); r_ = s.ps(torn(s.V[d1], s.V[d], 3, .06, 60, (0, -1, 0))); f = [a, b, d, *half(r_), d1, b1, a1]; s.f(*(f if q > 0 else f[::-1]))

    def bib(P, N, c):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; col = paper_(P, tint(P, BLACK), 15); k = np.arctan2(y - .4, z - .9); return mix(col, hx(CREAM), inked(P, on(np.abs(((x * 1.0 + z * .62) / .27) % 1 - .5) * .27 - .055), 16, .35) * step(.10, .12, x * 0 + .2))
    B("Chest", s.mesh(.06), bib, seed=16)

    # ---- the wings folded down along the body: a black bill under a printed one
    for s_, n in ((1, "Right"), (-1, "Left")):
        x = lambda q: (q[0] * s_, q[1], q[2])
        def wing(f, r, m, l, seed, thick, n1=3, n2=6, amp=.10):
            s = Sheet(); F0, R0 = s.p(*x(f)), s.p(*x(r)); t1 = s.ps([x(q) for q in torn(r, m, n1, amp * .7, seed, (0, -1, 0))]); M0 = s.p(*x(m)); t2 = s.ps([x(q) for q in torn(m, l, n2, amp, seed + 3, (0, -1, 0))]); L0 = s.p(*x(l)); a, b = [F0, R0, *t1, M0], [F0, M0, *t2, L0]; s.f(*(a if s_ < 0 else a[::-1])).f(*(b if s_ < 0 else b[::-1])); return s.mesh(thick)
        B("Armor_%sWing" % n, wing((.26, 2.00, 3.56), (.42, -1.30, 4.70), (1.08, -1.72, 4.02), (1.36, -1.30, 2.86), 4 + s_, .055), facing(billing("MIDNIGHT" if s_ > 0 else "TONIGHT", CREAM, BLACK, RED, 20 + s_, s_), black, (s_, 0, .5)), on="Chest", seed=20 + s_, uv=1.25)
        B("Chest", wing((.22, 1.80, 3.50), (.38, -1.48, 4.62), (.96, -1.98, 3.96), (1.20, -1.66, 2.96), 24 + s_, .05, 3, 5, .12), facing(red, black, (s_, 0, .5)), seed=24)
        tack("Armor_%sWing" % n, x((.46, 1.10, 3.66)), (s_, 0, .8), on="Chest")

    def rump(P, N, c):
        u, v = along(P); a = np.abs(u); col = paper_(P, tint(P, RED), 9, 0); col = mix(col, hx(CREAM), inked(P, on(star2(a, v, 3.72, 3.50, .30)), 9, .4)); col = mix(col, hx(BLACK), inked(P, on(np.abs(v - 3.98) - .035), 8, .3)); return mix(col, hx(CREAM), inked(P, on(np.minimum(np.abs(v - 4.10) - .025, np.abs(v - 3.05) - .025)), 8, .3))
    def barb(f, r, m, l, seed, th, n1=3, n2=4, amp=.08): s = Sheet(); F0, R0 = s.p(*f), s.p(*r); t1 = s.ps(torn(r, m, n1, amp * .8, seed, (0, -1, 0))); M0 = s.p(*m); t2 = s.ps(torn(m, l, n2, amp, seed + 3, (0, -1, 0))); L0 = s.p(*l); s.f(*[F0, R0, *t1, M0][::-1]).f(*[F0, M0, *t2, L0][::-1]); return s.mesh(th)
    D("Armor_*Tailbill", barb((.34, -1.12, 4.62), (.50, -2.72, 5.18), (.98, -3.55, 4.62), (1.04, -2.62, 3.72), 14, .055), facing(rump, black, (1, 0, .5)), on="Hips", seed=14)
    D("*HindBill", barb((.36, -1.40, 4.50), (.42, -2.96, 5.10), (.84, -3.86, 4.44), (.86, -2.86, 3.70), 34, .05), facing(cream, black, (1, 0, .5)), on="Hips", border=BLACK, seed=34)

    # ---- neck: three collars, one inside the other
    B("Neck", rings(kite([(1.40, 3.42, .16, 3.58, .36, 3.18, 2.72), (2.10, 3.44, .18, 3.58, .34, 3.22, 2.78), (2.84, 3.38, .15, 3.50, .26, 3.18, 2.94)])), black, uv=.8)
    for i, (y, k, h) in enumerate(((1.66, 1.16, BLACK), (2.00, 1.06, CREAM), (2.30, .96, RED))):
        s = Sheet(); w = lambda q, y_, g: [(q * .20 * g, y_ + .02, 3.60 + .05 * g), (q * .42 * g, y_, 3.22), (0, y_ + .10, 3.18 - .50 * g)]; back, front = [], []
        for q in (1, -1): back.append(s.ps(w(q, y, k * 1.16)[:2])); front.append(s.ps(w(q, y + .46, k * .86)[:2]))
        kb, kf = s.p(*w(1, y, k * 1.16)[2]), s.p(*w(1, y + .46, k * .86)[2]); s.f(back[0][0], back[0][1], front[0][1], front[0][0]).f(back[0][1], kb, kf, front[0][1]).f(kb, back[1][1], front[1][1], kf).f(back[1][1], back[1][0], front[1][0], front[1][1]); B("Neck", s.mesh(.05), flat(h, 50 + i), seed=50 + i)

    # ---- head
    H = [(2.34, 3.54, .30, 3.64, .44, 3.12, 2.92), (3.04, 3.58, .32, 3.68, .56, 3.02, 2.80), (3.50, 3.36, .20, 3.42, .36, 2.96, 2.78), (4.98, 2.96, .07, 2.98, .11, 2.86, 2.80)]

    def mask(P, N, c):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; col = paper_(P, tint(P, CREAM), 30, .25); top = step(.30, .50, N[:, 2]); f = np.clip((y - 3.4) / 1.6, 0, 1)
        col = mix(col, hx(BLACK), inked(P, on(dots(y, z + .8 * x, .105, np.clip(.62 - 1.0 * f, 0, 1))), 30, .2) * (y > 3.3)); w = .19 - .13 * f; col = mix(col, hx(BLACK), top * on(x - w - .02)); col = mix(col, hx(RED), top * on(np.abs(x - w * .0) - .035 * (1 - f)) * (y > 3.4))
        col = mix(col, hx(BLACK), on(poly2(y, z, [(2.2, 3.80), (3.80, 3.42), (3.60, 3.12), (3.16, 3.06), (2.2, 3.00)]))); lip = 2.98 - .10 * (y - 3.5) / 1.48; col = mix(col, hx(RED), on(np.abs(z - lip - .045) - .022) * (y > 3.45) * (N[:, 2] > -.3)); return mix(col, hx("#3a0d0a"), step(-.35, -.5, N[:, 2]))
    B("Head", rings(kite(H)), mask, seed=30, uv=1.2)
    B("Head", rings([[(-.11, 4.90, 2.84), (.11, 4.90, 2.84), (.09, 4.88, 3.02), (-.09, 4.88, 3.02)], [(-.13, 5.02, 2.86), (.13, 5.02, 2.86), (.10, 5.04, 3.06), (-.10, 5.04, 3.06)], [(0, 5.20, 2.95)]]), black, amt=.4)

    def chin(P, N, c): x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; col = paper_(P, tint(P, RED), 31, 0); col = mix(col, hx(CREAM), inked(P, on(np.abs((y / .24) % 1 - .5) * .24 - .05), 31, .3) * (z < 2.66)); return mix(col, hx("#2a0a08"), step(.2, .4, N[:, 2]))
    B("Jaw", rings(kite([(2.78, 2.74, .20, 2.94, .30, 2.78, 2.56), (3.40, 2.56, .22, 2.78, .30, 2.62, 2.34), (3.62, 2.54, .20, 2.75, .27, 2.60, 2.36), (4.74, 2.64, .06, 2.72, .09, 2.64, 2.52)])), chin, seed=31); B("Jaw", mesh.rod((-.33, 3.02, 2.90), (.33, 3.02, 2.90), .10, n=6), black, amt=.4)
    s = Sheet(); i = s.ps([(.47, 3.54, 3.03), (.51, 3.16, 2.68), (.62, 2.66, 2.56), (.72, 2.14, 2.58), (.56, 2.56, 3.10)]); j = s.p(.57, 2.86, 2.88); s.f(i[0], j, i[1]).f(i[1], j, i[2]).f(i[2], j, i[3]).f(i[3], j, i[4]).f(i[4], j, i[0]); s.F = [f[::-1] for f in s.F]; s.F = [f[::-1] for f in s.F]; D("*Cheek", s.mesh(.05), facing(red, black, (1, 0, 0)), on="Head", seed=33)

    def saw_(p, q, down, n, big, out, seed=0):
        """Teeth cut from one strip of card."""
        p, q, d = E(p, float), E(q, float), E(down, float); r = np.random.default_rng(seed); s = Sheet(); a = [s.p(*(p - d * .10)), s.p(*(q - d * .10))]; L = []
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n; h = big * (1.15 if i == n - 2 else r.uniform(.42, .72)); L += [p + (q - p) * (t0 + .02), p + (q - p) * ((t0 + t1) / 2 + .10 / n) + d * h]
        L.append(q); idx = s.ps(L); s.f(*(idx + [a[1], a[0]])); return s.mesh(.05)
    tooth_ = flat(PALE, 8, .1)
    for q in (1, -1):
        B("Head", saw_((.37 * q, 3.46, 2.93), (.11 * q, 4.92, 2.85), (.02 * q, 0, -1), 7, .32, q, 1), tooth_, shadow=False, amt=0); B("Jaw", saw_((.25 * q, 3.56, 2.70), (.08 * q, 4.66, 2.70), (.05 * q, 0, 1), 6, .24, q, 2), tooth_, shadow=False, amt=0)

    # ---- eyes: slits under a folded brow
    def ember(P, N, c): y, z = P[:, 1], P[:, 2]; q = np.hypot((y - 3.30) / .20, (z - 3.245 + .45 * (y - 3.30)) / .055); return mix(tint(P, "#ff3a22"), hx("#ffe3a8"), step(1.25, .55, q))
    ember.lit = 1.0
    for q in (1, -1):
        e = [(.47, 3.06, 3.40), (.395, 3.58, 3.17), (.435, 3.34, 3.15), (.475, 3.12, 3.23)]; B("Glow_Eyes", rings([[(q * (x - .08), y, z) for x, y, z in e], [(q * (x + .055), y + .01, z) for x, y, z in e]]), ember, on="Head", amt=0)
        s = Sheet(); i = s.ps([(.13 * q, 2.72, 3.69), (.07 * q, 4.02, 3.26), (.40 * q, 3.58, 3.33), (.60 * q, 2.98, 3.53), (.44 * q, 2.44, 3.72)]); s.f(*(i if q > 0 else i[::-1])); B("Head", s.mesh(.055), cream, border=RED, inside=.085)
    B("Glow_Throat", mesh.box((0, 3.10, 2.80), (.34, .26, .10)), "glow", on="Head", amt=0)

    # ---- ears: the dart's wings
    def earup(P, N, c): x, y = np.abs(P[:, 0]), P[:, 1]; a = np.arctan2(3.7 - y, x + .06); return tent(RED, BLACK, .15, .04)(P, a)
    def eardown(P, N, c): x, y = np.abs(P[:, 0]), P[:, 1]; a = np.arctan2(3.7 - y, x + .06); return paper_(P, tent(CREAM, BLACK, .15, .11)(P, a), 41, .2)
    for q in (1, -1):
        s = Sheet(); X = lambda *w: (w[0] * q, w[1], w[2]); a, b = s.p(*X(.17, 3.30, 3.48)), s.p(*X(.22, 1.95, 3.54)); a2, b2 = s.p(*X(.33, 3.28, 3.76)), s.p(*X(.40, 1.80, 3.86)); m1 = s.p(*X(1.10, 2.42, 4.04)); m2 = s.p(*X(1.24, 1.10, 4.22))
        t1 = s.ps(torn(s.V[b2], s.V[m2], 4, .08, 5, (0, -1, 0)))
        if q > 0: tip = [s.p(*X(1.74, .96, 5.02))]; t2 = s.ps(torn(s.V[m2], s.V[tip[0]], 2, .05, 6, (0, -1, 0)))
        else: tip = s.ps([X(1.42, 1.86, 4.42), X(1.38, 1.70, 4.40), X(1.54, 1.46, 4.66), X(1.44, 1.24, 4.50)]); t2 = []
        f = ([a, a2, b2, b], [a2, m1, m2, *half(t1), b2], [m1, *tip, *half(t2), m2])
        for g in f: s.f(*(g if q > 0 else g[::-1]))
        B("RightEar" if q > 0 else "LeftEar", s.mesh(.055), facing(earup, eardown, (-.25 * q, 0, 1)), border=None, seed=40, ball=True)

    # ---- tail
    s = Sheet(); k0, k1 = s.p(0, -2.02, 4.02), s.p(0, -5.05, 5.72)
    for q in (1, -1): u0, u1 = s.p(.17 * q, -2.30, 4.78), s.p(.25 * q, -3.60, 5.48); s.f(*((k0, k1, u1, u0) if q < 0 else (k0, u0, u1, k1)))
    B("Tail", s.mesh(.08), lambda P, N, c: paper_(P, tent(CREAM, BLACK, .30, .1)(P, P[:, 1] - .8 * P[:, 2]), 45, .2), seed=45, ball=True)

    # ---- legs
    def strip(pts):
        R = []
        for (x, y, z), w, d in pts: R.append([(x + w, y, z), (x + .1 * w, y + d, z), (x - .7 * w, y, z), (x + .1 * w, y - d, z)])
        return rings(R)
    def harlequin(P, N, c): y, z = P[:, 1], P[:, 2]; a, b = y / .30 + z / .46, y / .30 - z / .46; k = (np.floor(a) + np.floor(b)) % 2; return np.where(k[:, None] > .5, paper_(P, tint(P, RED), 51, 0), paper_(P, tint(P, BLACK), 52, 0))
    D("*FrontUpper", rings([[(.56, 1.58, 2.94), (.86, 1.06, 3.14), (.66, .44, 3.26), (.22, .98, 3.10)], [(.62, 1.38, 2.40), (.94, .92, 2.44), (.72, .28, 2.40), (.44, .84, 2.42)], [(.70, .82, 1.72), (.90, .60, 1.70), (.74, .24, 1.74), (.56, .56, 1.72)]]), harlequin, border=CREAM, seed=51)

    def printed(h, ink, band):
        """A strip of small print running down the leg, with a band above the paw."""
        def paint(P, N, c): y, z = P[:, 1], P[:, 2]; col = paper_(P, tint(P, h), 53, .25); r = (z / .115) % 1; w = noise(np.stack([np.floor((y + .3 * P[:, 0]) / .13), np.floor(z / .115) * 3.1, 0 * z], 1), 1.0, 7); col = mix(col, hx(ink), inked(P, on(np.abs(r - .5) * .115 - .030) * (w < .60), 54, .3)); return mix(col, hx(band), on(z - .74))
        return paint
    D("*FrontLower", strip([((.72, .50, 2.08), .15, .24), ((.72, .60, 1.62), .18, .27), ((.72, .82, .52), .13, .17), ((.72, .82, .34), .09, .09)]), printed(CREAM, BLACK, RED), seed=53)

    def paw(x, y, w):
        m = rings([[(x - .8 * w, y - .34, 0), (x + .8 * w, y - .34, 0), (x + .95 * w, y - .16, .22), (x + .5 * w, y - .24, .70), (x - .5 * w, y - .24, .70), (x - .95 * w, y - .16, .22)], [(x - 1.1 * w, y + .30, 0), (x + 1.1 * w, y + .30, 0), (x + 1.1 * w, y + .22, .20), (x + .40 * w, y + .10, .58), (x - .40 * w, y + .10, .58), (x - 1.1 * w, y + .22, .20)]])
        for i in (-1, 0, 1): c = x + i * .82 * w; h = .42 * w; m = m + rings([[(c - h, y + .06, 0), (c + h, y + .06, 0), (c, y + .06, .42)], [(c - h + i * .02, y + .56, 0), (c + h + i * .02, y + .56, 0), (c + i * .02, y + .50 + .05 * (i == 0), .24)], [(c - .3 * h + i * .04, y + .70, 0), (c + .3 * h + i * .04, y + .70, 0), (c + i * .04, y + .68, .07)]])
        return m
    def instep(y0): return lambda P, N, c: mix(paper_(P, tint(P, CREAM), 55, .25), hx(BLACK), inked(P, on(np.abs(P[:, 1] - y0 - .40) - .035) * step(.25, .4, P[:, 1] * 0 + 1), 55, .3))
    claw_ = lambda x, y, w: sum((mesh.spike((x + i * .86 * w, y + .60, .08), (x + i * .95 * w, y + .96, .015), .075, 4) for i in (-1, 0, 1)), None)
    D("*FrontPaw", paw(.74, .92, .27), instep(.92), seed=55); D("*FrontPaw", claw_(.74, .92, .27), black, amt=.3)

    def thigh(P, N, c):
        y, z = P[:, 1], P[:, 2]; col = paper_(P, tint(P, CREAM), 56, .25); col = mix(col, hx(BLACK), inked(P, on(dots(y, z, .13, np.clip((2.95 - z) * .75, 0, .8))), 56, .2)); a, b = wheel_(y, z, -1.62, 3.12, .40); col = mix(col, hx(BLACK), inked(P, on(a), 57, .2)); return mix(col, hx(RED), inked(P, on(b), 58, .2))
    D("*HindUpper", rings([[(.54, -1.06, 3.50), (.88, -1.72, 3.80), (.62, -2.62, 3.86), (.02, -1.8, 3.8)], [(.62, -.84, 2.74), (.98, -1.42, 2.70), (.74, -2.16, 2.72), (.14, -1.6, 2.74)], [(.72, -.80, 2.02), (.92, -1.10, 1.92), (.76, -1.40, 1.98), (.58, -1.1, 2.0)]]), thigh, seed=56)
    shin = lambda P, N, c: mix(paper_(P, tint(P, BLACK), 59, 0), hx(CREAM), inked(P, on(np.abs(((P[:, 2] - .55 * P[:, 1]) / .30) % 1 - .5) * .30 - .030) * step(.2, .4, np.abs(N[:, 0])), 59, .3))
    D("*HindLower", rings([[(.76, -.78, 2.16), (.95, -1.06, 2.24), (.76, -1.38, 2.26), (.58, -1.06, 2.20)], [(.78, -1.62, 1.42), (.97, -1.84, 1.60), (.78, -2.12, 1.76), (.62, -1.86, 1.56)], [(.78, -2.22, 1.02), (.93, -2.42, 1.20), (.78, -2.78, 1.44), (.64, -2.42, 1.18)]]), shin, seed=59)
    D("*HindPaw", rings([[(.78, -2.16, 1.32), (.93, -2.40, 1.34), (.78, -2.70, 1.40), (.63, -2.40, 1.34)], [(.78, -1.74, .42), (.92, -1.94, .34), (.78, -2.18, .30), (.64, -1.94, .34)]]), printed(CREAM, BLACK, CREAM), seed=60); D("*HindPaw", paw(.78, -1.72, .25), instep(-1.72), seed=61); D("*HindPaw", claw_(.78, -1.72, .25), black, amt=.3)
    return cr.fill()
