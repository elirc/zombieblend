"""The Lamprey Queen: a lamprey that has learned to stand.  Two short webbed feet, a stem that leans back like a court lady, and then one long flare into a ring mouth as wide as a cart.
She wears what lay under the boardwalk: a corset of rotten planks laced with mooring rope, a ragged apron of kelp and torn net down to her knees, a tiara torn from the ticket booth's railing, a scallop on one shoulder and a train of net with the season's catch still in it."""
from kit import *
from queenlib import *
import mesh as M
from moves import make_clips

# ---------------------------------------------------------------- key places (Blender axes, studs; x > 0 is her right)
HIP, WAIST, NECK, HEAD = A(0, -.10, 2.02), A(0, -.60, 3.30), A(0, -1.66, 6.00), A(0, -1.52, 8.06)
R_HIP, R_WAIST, R_NECK, R_HEAD = .78, .84, .94, 1.04
TH = np.radians(71); AX = A(0, np.cos(TH), np.sin(TH)); UPV = A(0, -np.sin(TH), np.cos(TH)); XV = A(1, 0, 0)          # the bell: its axis, the way to the top of its rim, her right
RIM = 3.36; DEEP = 4.0                                                                                             # rim radius, distance from the head joint to the rim
rim = lambda r, phi, h: HEAD + AX * h + (XV * sn(phi) + UPV * cs(phi)) * r                                         # phi 0 is the top of the rim, 90 degrees her right
SH, EL, WR = A(1.00, -1.30, 4.98), A(3.00, -1.92, 5.72), A(3.66, .12, 3.16); TIP = A(3.80, .78, 1.42)
FX = unit(TIP - WR); FS = unit(A(.35, 1, .25) - FX * (A(.35, 1, .25) @ FX)); PALM = np.cross(FS, FX); PALM = PALM * (1 if PALM[0] < 0 else -1)               # her right hand: along the fingers, across them, out of the palm
NET = [A(0, -1.90, 4.02), A(0, -2.72, 2.42), A(0, -4.10, .98), A(0, -5.98, .17), A(0, -7.92, .15), A(0, -9.80, .14)]; NW = [.60, .98, 1.46, 1.92, 2.28, 2.50]; SLV = EL + (WR - EL) * .42 + A(0, -.06, -.02)
APRON = Apron(3)
STEM = [HIP, WAIST, A(0, -1.24, 4.62), NECK, HEAD]; STEM_R = [R_HIP, R_WAIST, .93, R_NECK, R_HEAD]
_S = spline(STEM, 8).astype(F)


def middle(P):
    """Nearest point of the stem's centre line, carried on along the bell's axis."""
    z = np.clip(P[:, 2], _S[0, 2], _S[-1, 2]); q = np.stack([P[:, 0] * 0, np.interp(z, _S[:, 2], _S[:, 1]).astype(F), P[:, 2]], 1); h = (P - HEAD.astype(F)) @ AX.astype(F); b = HEAD.astype(F) + np.maximum(h, 0)[:, None] * AX.astype(F); t = step(-.3, .5, h)[:, None]; return q * (1 - t) + b * t


def hoop(prof, c, n=24):
    """Closed ring round the bell's axis.  prof: closed outline [(distance along the axis from c, radius) ...]"""
    m = len(prof); V = [c + AX * h + (XV * sn(2 * pi * i / n) + UPV * cs(2 * pi * i / n)) * r for i in range(n) for h, r in prof]; T = []
    for i in range(n):
        for k in range(m): a, b, d, e = i * m + k, i * m + (k + 1) % m, ((i + 1) % n) * m + (k + 1) % m, ((i + 1) % n) * m + k; T += [(a, b, d), (a, d, e)]
    return M.Mesh(V, T)


def bellspace(P):
    """-> distance from the bell's axis, distance along it, angle from the top of the rim (clockwise towards her right)"""
    q = P - HEAD.astype(F); h = q @ AX.astype(F); x, u = q[:, 0], q @ UPV.astype(F); return np.hypot(x, u), h, np.arctan2(x, u)


def build_rig():
    r = Rig("biped", 13.9); r.size.update(height=13.9, head=1.55, torso=(3.45, 6.0), shoulders=1.10, bulk=1.0, hunch=.3, H=13.9)
    r.add("Root", None, HIP, "LowerTorso", dict(x=(-110, 60), y=(-180, 180), z=(-100, 100)), r=.85)
    r.add("Waist", "Root", WAIST, "UpperTorso", dict(x=(-62, 48), y=(-50, 50), z=(-48, 48)), r=.9); r.add("Neck", "Waist", NECK, "Neck", dict(x=(-62, 62), y=(-50, 50), z=(-48, 48)), r=1.0); r.add("Head", "Neck", HEAD, "Head", dict(x=(-70, 70), y=(-55, 55), z=(-50, 50)), r=1.1)
    for n, h in (("RingA", 2.8), ("RingB", 1.9)): r.add(n, "Head", rim(0, 0, h), limits=dict(x=(-4000, 4000), y=(-4000, 4000), z=(-4000, 4000)), r=.3, open=True)
    r.heads = [dict(neck="Neck", head="Head", jaw=None, lag=0.0, side=1)]; wide = dict(x=(-300, 300), y=(-300, 300), z=(-300, 300))
    for s, n in ((-1, "Left"), (1, "Right")):
        m = A(s, 1, 1)
        for j, p, q, rr in (("UpperArm", "Waist", SH, .46), ("LowerArm", n + "UpperArm", EL, .36), ("Hand", n + "LowerArm", WR, .28)): r.add(n + j, p, q * m, limits=dict(wide), r=rr)
        r.arms.append(dict(side=s, sh=n + "UpperArm", el=n + "LowerArm", wr=n + "Hand", hand=n + "Hand", lag=0.0, gain=1.0, splay=0.0))
        r.add(n + "Sleeve", n + "LowerArm", SLV * m, limits=dict(x=(-80, 80), y=(-60, 60), z=(-80, 80)), r=.10, dangle=dict(stiff=.75, damp=.22, hang=.85, max=70, clear=False))
        add_leg(r, n, "Root", (s * .48, -.10, 1.96), (s * .68, .34, 1.18), (s * .74, -.08, .46), (.44, .40, .34), 1.62, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5, hinge=(1, 0, 0)); r.limit(n + "UpperLeg", x=(-125, 125), z=(-80, 80)); r.limit(n + "LowerLeg", x=(-150, 30))
    r.add("Apron", "Root", APRON.at(0, .04, -.04), limits=dict(x=(-80, 75), y=(-20, 20), z=(-40, 40)), r=.10, dangle=dict(stiff=1.05, damp=.32, hang=.80, max=70))
    for s, n in ((-1, "Left"), (1, "Right")): r.add(n + "Apron", "Root", APRON.at(88 * s, .04, -.04), limits=dict(x=(-70, 70), y=(-20, 20), z=(-75, 75)), r=.10, dangle=dict(stiff=1.15, damp=.32, hang=.80, max=70))
    r.rope("Net", "Waist", NET, r=.12); r.ropes[-1].update(thick=.13); return r


def paints():
    st = style("pier", k=1.5, look=Look(ao=.66, cav=.46, edge=.40, top=.16, cool=(.84, .95, 1.12), relief=.60)); bk = dict(k=1.35, middle=middle)
    front = lambda P: .34 + .34 * step(8.2, 5.2, P[:, 2]).astype(F)          # the lower on her body, the further the dark back reaches round to the front
    p = dict(skin=eel(seed=4, crust=.45, reach=.53, belly="#a7a27c", wrap=front, **bk), crust=eel(seed=4, crust=.60, reach=.47, belly="#8f8d68", wrap=.80, **bk), limb=eel(back="#2f383b", flank="#66623f", belly="#b9ab86", seed=9, k=1.0, crust=.35, reach=.55, tide=1.7), leg=eel(back="#253030", flank="#465038", belly="#6d6c48", spot="#10181a", seed=9, k=.9, crust=.70, reach=.50, wrap=.55, middle=lambda P: np.stack([np.sign(P[:, 0]) * F(.62), P[:, 0] * 0 - F(.12), P[:, 2]], 1)), brass=st("verdigris", 4, base="#a27a34", amount=.42, green="#5f8f86", dark="#2c2210", shine="#e9cc86"), horn=st("bone", 5, base="#d69a45", root="#5a3216"), shell=st("bone", 3, base="#c9bd9f", root="#4a4637"),
             barn=st("bone", 7, base="#c6bca0", root="#3c3a30"), mussel=st("plain", 2, base="#1f2634", var=.6), rope=st("rope", 2, base="#93815a", dark="#2b241a", twist=2.4), cork=st("plain", 3, base="#a5673a", var=.5), kelp=st("kelp", 3, base="#3d4a24", light="#8a8c44", dark="#161a0f"), weed=weed(APRON), frond=st("kelp", 7, base="#34391f", light="#6c6a35", dark="#14170e"), cord=st("rope", 6, base="#a3966f", dark="#40392a", twist=2.0), glow=st("glow", 2, hot="#8cc4ff", mid="#3f9bff", cool="#1a4fd0", freq=.9), lamp=st("glow", 5, hot="#a6d0ff", mid="#4fa3ff", cool="#1d5ae0", freq=.8), gill=st("glow", 3, hot="#7dbbff", mid="#3f9bff", cool="#1a50cc", freq=1.2), pupil=st("plain", 1, base="#0b1016"), net=st("rope", 6, base="#8d8364", dark="#3a3528", twist=2.0))
    return st, p


# ---------------------------------------------------------------- the bell
OUT = [(-1.18, .01), (-1.12, .60), (-.58, .94), (0, R_HEAD), (.8, 1.08), (1.6, 1.24), (2.3, 1.54), (2.85, 1.97), (3.30, 2.48), (3.66, 3.00), (3.84, RIM + .10)]; INN = [(4.06, 3.16), (3.78, 2.70), (3.36, 2.08), (2.85, 1.59), (2.20, 1.22), (1.40, .92), (.70, .72), (.30, .01)]
inner = lambda h: float(np.interp(h, [q[0] for q in INN[::-1]], [q[1] for q in INN[::-1]]))


ripple = lambda a, h: 1 + (.030 * cs(9 * a + 1) + .024 * cs(5 * a + 2.2)) * step(2.2, 3.9, h)                                  # the rim is not quite round


def bell(P):
    r, h, a = bellspace(P); wave = ripple(a, h); q = np.stack([r / wave, h], 1)
    o = poly2(q, [(0.0, h_) if r_ < .02 else (r_, h_) for h_, r_ in OUT] + [(3.40, 4.08), (3.22, 4.20), (0.0, 4.22)]) - .02
    i = poly2(q, [(r_, h_) for h_, r_ in [(5.0, 3.40)] + INN[:-1]] + [(0.0, .30), (0.0, 5.0)]); d = sub(o, i, .16)
    b = P - HEAD.astype(F); c = polar(np.stack([b @ UPV.astype(F), b[:, 0], h], 1), 26); d = smin(d, capsule(c, (3.22, 0, 3.98), (3.56, 0, 4.06), .20, .16), .22)      # the fringe of the lip
    return d + .035 * np.sin(a * 13 + 2 * np.sin(h * 1.7)) * step(1.4, 3.0, h) * step(.2, .0, np.abs(d))


def head(cr, p, st):
    eye = lambda s: rim(1.20, s * np.radians(84), .55); eo = lambda s: unit((XV * s * sn(np.radians(84)) + UPV * cs(np.radians(84))) + AX * .22)

    def shape(P):
        d = bell(P)
        for s in (-1, 1): e = eye(s).astype(F); o = eo(s).astype(F); d = smin(d, sphere(P, e - o * .16, .58), .34); d = sub(d, sphere(P, e + o * .46, .38), .07)
        return d - warts(P, 1.7, .09, 9, .47) * step(3.3, 2.7, bellspace(P)[1]) * step(.25, .0, np.abs(d))
    lip, deep = hexrgb("#a59a92"), hexrgb("#111c36")

    def skin(P, N, c):
        col = p["skin"](P, N, c); r, h, a = bellspace(P); inner = r < np.interp(h, [q[0] for q in OUT[1:]], [q[1] - .30 for q in OUT[1:]]) + .16 * step(3.8, 4.15, h); t = step(4.2, 2.6, h)[:, None]; g = lip * (1 - t) + deep * t; g = g * (.72 + .5 * fbm(np.stack([a * 5, h * .8, r * .3], 1).astype(F), 1.0, 7, 3))[:, None]; g = mix(g, hexrgb("#2a3048")[None], step(.35, .85, np.abs(np.sin(a * 13.5))) * .5); g = mix(g, hexrgb("#0c1220")[None], .6 * c["cav"])
        return np.where((inner & (h > .1))[:, None], g, col)
    cr.add("Head", shape, skin, tris=1170, voxel=.075); cr.add("Head", sum((M.ring(eye(s) + eo(s) * .15, .45, .165, eo(s), 12, 4) for s in (-1, 1)), None), p["skin"], crease=70)
    T = []; rnd = np.random.default_rng(5)                                               # outer tooth ring: long and short in turn, hooked inwards
    for i in range(24):
        a = 2 * pi * (i + .3) / 24 + rnd.normal() * .03; L = (1.02 if i % 2 == 0 else .62) * rnd.uniform(.86, 1.12); r0 = 2.82; w = .20 if i % 2 == 0 else .15; b0 = rim(r0 + .08, a, 3.70); b1 = rim(r0 - .20 * L, a, 3.76 + .40 * L); b2 = rim(r0 - .78 * L, a, 3.80 + .68 * L)
        if i == 7: b2 = b1 * .8 + b0 * .2; b1 = b0 * .5 + b1 * .5                       # one is broken off
        T.append(M.sweep([b0, b1, b2], [w, w * .72, 0 if i != 7 else w * .55], 4))
    cr.add("Head", sum(T, None), p["horn"], crease=60)
    # tiara: a piece of the ticket booth's iron railing, grown into the top of the rim
    top = lambda a, z, back=0.0: rim(3.16 + z, a, 3.62 - back); band = [top(a, .06) for a in np.linspace(-.78, .78, 9)]; m = M.sweep(band, .13, 5); band2 = [top(a, .46, .06) for a in np.linspace(-.66, .66, 8)]; m = m + M.sweep(band2, .085, 4)
    for a, L in ((-.60, .62), (-.36, .92), (-.12, 1.30), (.12, .52), (.36, .98), (.60, .66)):
        o = lambda z, da=0: top(a + da, z, z * .10); m = m + M.rod(o(0), o(.46), .085, n=4)
        if a != .12: m = m + M.loft([[o(.40)], [o(.50, -.055), o(.50) + AX * .10, o(.50, .055), o(.50) - AX * .10], [o(.42 + L * .42, -.085), o(.42 + L * .42) + AX * .08, o(.42 + L * .42, .085), o(.42 + L * .42) - AX * .08], [o(.42 + L)]])
        else: m = m + M.rod(o(.40), o(.62), .10, .07, 5)                                  # snapped spike
    cr.add("Head", m, p["brass"], crease=35)
    # a mooring ring through the lip on her right, with three links of chain
    a = np.radians(112); c = rim(3.44, a, 3.86); m = M.ring(c + A(.06, 0, -.34), .42, .085, (.9, .45, 0), 11, 4); q = c + A(.06, .0, -.98); m = m + M.chain_links([q, q + A(.02, .03, -.42), q + A(.0, .05, -.84)], .28, .16, .065, True, nu=8, nv=3); cr.add("Head", m, p["brass"], crease=45)
    where = lambda P, N: (bellspace(P)[1] < 3.3) & (N @ AX.astype(F) < .15) & (np.abs(np.degrees(bellspace(P)[2])) > 20)
    cr.add("Head", *barnacles(bell, (-3.4, -3.4, 7.2), (3.4, 2.8, 12.4), 8, (.18, .34), 11, where, .5, 8), crease=62)
    cr.add("Glow_BackEyes", sum((M.ball(eye(s) + eo(s) * .13, .41, 9, 5) for s in (-1, 1)), None), over(p["lamp"], lambda P, N, c, col: mix(col, hexrgb("#07101f")[None], step(.17, .13, np.min([np.hypot((P - eye(s).astype(F)) @ AX.astype(F), .42 * ((P - eye(s).astype(F)) @ np.cross(AX, eo(s)).astype(F))) for s in (-1, 1)], 0)))), on="Head")
    # inside: a glow that shows only between the rings, two rings that turn against each other, and the bulb at the bottom of the throat
    f = HEAD; ax = lambda h: f + AX * h
    cup = [(.42, .30), (.42, .58), (2.70, 1.50), (3.32, 2.10), (3.32, 1.94), (2.70, 1.33), (1.80, .86), (.62, .36)]
    cup = M.lathe(ax(0), ax(1), cup, 18, UPV); V = np.asarray(cup.V, float); q = V - HEAD; h = q @ AX; x, u = q @ XV, q @ UPV; k = ripple(np.arctan2(x, u), h) * .985; cup.V = np.asarray(HEAD + np.outer(h, AX) + np.outer(x * k, XV) + np.outer(u * k, UPV), np.asarray(cup.V).dtype)
    cr.add("Glow_Throat", cup, p["glow"], on="Head", crease=60)
    for n, h0, h1, k, L, w, off in (("RingA", 2.50, 3.26, 19, .60, .15, .0), ("RingB", 1.50, 2.26, 12, .46, .13, .2)):
        a, b = inner(h0) - .27, inner(h1) - .27; band = hoop([(h0, a + .12), (h0 - .02, a - .06), ((h0 + h1) / 2, (a + b) / 2 - .10), (h1 + .10, b - .02), (h1 + .02, b + .14)], HEAD, 24 if n == "RingA" else 18); cr.add(n, band, blend(st("plain", 3, base="#2b2d42", var=.7), st("plain", 4, base="#75697a", var=.5), lambda P, N, c: step(.2, .9, np.abs(np.sin(bellspace(P)[2] * 10)))), crease=40, ball=False)
        rm, hm = (a + b) / 2 - .06, (h0 + h1) / 2 + .05; cr.add(n, sum((M.sweep([rim(rm + .06, g, hm - .04), rim(rm - .18 * L, g, hm + .62 * L), rim(rm - .74 * L, g, hm + .90 * L)], [w, w * .72, 0], 4) for g in 2 * pi * (np.arange(k) + off) / k), None), p["horn"], crease=40, ball=False)
    cr.add("Weak_Throat", M.ball(ax(1.26), (.62, .62, .62), 12, 7), p["lamp"], on="Head", note="the light at the bottom of the throat; it shows whenever the mouth is turned to the players, longest in the stagger")


# ---------------------------------------------------------------- stem
folds = lambda P: .034 * np.sin(P[:, 2] * 8.6 + .5 * np.sin(P[:, 0] * 2.5)) * step(-.1, .6, (P - middle(P))[:, 1])      # rings of muscle down the front of the throat


def stem(cr, p, st):
    def part(i, j, extra=None):
        pts = _S[i * 8:j * 8 + 1:2]; z = np.linspace(i, j, len(pts)); rs = np.interp(z, range(5), STEM_R); g = lambda P: curve(P, pts, list(rs), 2); return (lambda P: extra(P, g(P))) if extra else g
    low = part(0, 1); cr.add("LowerTorso", lambda P: smin(low(P), ellipsoid(sym(P), (.40, -.16, 1.98), (.46, .56, .46)), .30) + lumps(P, 3, .06, 1.3) - warts(P, 2.0, .10, 3, .42), p["crust"], tris=200, voxel=.075)          # nearly all of it is behind the apron
    mid = part(1, 3); sh = SH.astype(F); cr.add("UpperTorso", lambda P: smin(mid(P), ellipsoid(sym(P), sh + v(-.12, .02, .02), (.52, .50, .50)), .40) + lumps(P, 6, .06, 1.2) - warts(P, 2.0, .10, 5, .44), p["crust"], tris=350, voxel=.08, focus=lambda P: .25 + .75 * step(4.7, 5.0, P[:, 2]))          # the corset hides the lower half
    G = [(z, ang) for z, ang in zip(np.linspace(6.06, 7.86, 7), np.linspace(33, 22, 7))]; pts = []                  # seven gill ports a side
    up_ = part(3, 4)
    for z, ang in G:
        y = float(np.interp(z, _S[:, 2], _S[:, 1])); c = A(0, y, z); d = A(cs(np.radians(ang)), sn(np.radians(ang)), .0); pts.append((snap(up_, c + d * 1.7), unit(d)))

    def gills(P, d):
        q = sym(P)
        for c, n in pts: d = smin(d, torus(q, c + n.astype(F) * .02, .19, .07, frame(n)), .06); d = sub(d, sphere(q, c + n.astype(F) * .05, .15), .03)
        return d
    cr.add("Neck", lambda P: gills(P, up_(P) + folds(P)) - warts(P, 2.2, .08, 8, .47), p["skin"], tris=650, voxel=.06)
    cr.add("Glow_Gills", sum((M.lathe((c - n * .10) * A(s, 1, 1), (c + n * .11) * A(s, 1, 1), [(0, .14), (.60, .20), (1, 0)], 5) for c, n in pts for s in (-1, 1)), None), p["gill"], on="Neck")
    cr.add("LowerTorso", *barnacles(low, (-1.4, -1.8, 1.3), (1.4, .2, 3.2), 2, (.16, .28), 21, lambda P, N: (P[:, 2] > 1.5) & (N[:, 1] < -.3), .30), crease=62)
    # a double belt of mooring rope over the waist joint; the apron hangs from it
    d = unit(WAIST - HIP); path = coil(WAIST + d * .02, d, .97, .97, .16, 2.0, 12, 5, .02, 3); cr.add("LowerTorso", ropemesh(path, .16, 4), twisted(st, path, twist=1.7), crease=60)
    return mid, up_


def corset(cr, p, st, mid):
    """Nine boards round the middle, laced shut with rope.  The board over her left front is snapped, so the light skin shows."""
    B, W = [], []; rnd = np.random.default_rng(8)
    for i in range(9):
        a = np.radians(90 + 40 * i); short = i == 1; z0, z1 = 3.50 + rnd.uniform(-.12, .10), 5.00 + rnd.uniform(-.14, .20) - (.80 if short else 0); side = abs(np.cos(a)); z1 -= .52 * step(.55, .95, np.array([side]))[0]; rows = []
        for t in np.linspace(0, 1, 4):
            z = z0 + (z1 - z0) * t; y = float(np.interp(z, _S[:, 2], _S[:, 1])); R = float(np.interp(z, [3.3, 4.62, 6.0], [.84, .93, .99])) + .10 + .10 * (t - .5) ** 2 * 4; c = A(R * np.cos(a), y + R * np.sin(a), z); s = A(-np.sin(a), np.cos(a), 0); w = (.30 + .07 * t) * rnd.uniform(.92, 1.0); j = (0 if t in (0, 1) else 0); e = rnd.uniform(-.14, .14, 3) if t in (0, 1) else np.zeros(3); rows.append([c - s * w + A(0, 0, e[0]), c + A(np.cos(a), np.sin(a), 0) * .05 + A(0, 0, e[1]), c + s * w + A(0, 0, e[2])])
        B.append((M.sheet(rows, .16), i))
    for m, i in B: cr.add("Armor_Corset", m, st("wetwood", 3 + i, base=("#6d5a44", "#5a4a3a", "#75664f")[i % 3], dark="#1f1711", slime="#46552d", axis=(0, .1, 1), wet=.4, k=1.0), on="UpperTorso", crease=45)
    for z, s in ((3.94, 1), (4.52, 2)):
        y = float(np.interp(z, _S[:, 2], _S[:, 1])); R = float(np.interp(z, [3.3, 4.62, 6.0], [.84, .93, .99])) + .29; path = coil((0, y, z), (0, -.18 if z < 5 else -.10, 1), R, R, .115, 1.4, 12, 4, .06, s); cr.add("Armor_Corset", ropemesh(path, .115, 4), twisted(st, path, twist=2.2, seed=s), on="UpperTorso", crease=60)


def jewels(cr, p, st, mid, up_):
    # necklace of net floats: one glass ball that has kept its light, cork and brass on either side
    c, d = NECK + A(0, .02, -.18), unit(A(0, -.12, 1)); R = 1.13; F_ = np.asarray(frame(d), float); at = lambda a, r=R, z=0: c + F_ @ A(r * sn(a), r * cs(a), z - .34 * (1 + cs(a)) / 2)
    path = np.array([at(a) for a in np.linspace(0, 2 * pi, 17)]); cr.add("Neck", M.sweep(path[:-1], .115, 3, True), twisted(st, path, twist=2.2), crease=60)
    g = at(0, R + .24, -.32); cr.add("Glow_Pendant", M.ball(g, .42, 10, 6), p["lamp"], on="Neck")
    cage = sum((M.ring(g, .435, .045, x, 9, 3) for x in ((1, 0, 0), (.5, .87, 0), (-.5, .87, 0))), None) + M.rod(g + A(0, 0, .36), at(0) + A(0, .02, .05), .10, .14, 6); cr.add("Neck", cage, p["net"], crease=60)
    for a, r, k in ((.42, .24, "cork"), (-.42, .24, "cork"), (.78, .20, "brass"), (-.78, .20, "brass"), (1.10, .19, "cork"), (-1.10, .19, "cork")): cr.add("Neck", M.ball(at(a, R + .10, -.10), (r, r, r * 1.06), 6, 4), p[k], crease=70)
    # the scallop on her LEFT shoulder: a fan that stands up like half a collar
    s0 = SH * A(-1, 1, 1) + A(-.02, -.18, .24); up = unit(A(-.62, -.10, 1.0)); fr = unit(A(-.42, .88, -.10)); fr = unit(fr - up * (fr @ up)); sd = np.cross(up, fr); n = 9; rows = []
    for t in (.10, .55, .90, 1.0):
        r = 1.50 * t; row = []
        for j in range(2 * n + 1): b = np.radians(-78 + 156 * j / (2 * n)); q = r * (1 + (.035 if j % 2 else -.02) * (t > .9)); row.append(s0 + up * (q * cs(b) + .06) + sd * (q * sn(b) + .16 * sn(b)) + fr * (.30 * sn(pi * min(t, 1) * .85) + (.055 if j % 2 else -.055) * t))
        rows.append(row)
    rib = lambda P, N, c: step(-.4, .5, np.cos(np.degrees(np.arctan2((P - s0.astype(F)) @ sd.astype(F), (P - s0.astype(F)) @ up.astype(F))) / 156 * 9 * 2 * pi + pi))
    ringed = blend(blend(st("bone", 3, base="#8b6a55", root="#3c2c25"), p["shell"], rib), st("plain", 6, base="#55474a", var=.5), lambda P, N, c: step(.62, .9, np.sin(np.linalg.norm(P - s0.astype(F), axis=1) * 9.5)) * .55)
    cr.add("Armor_Scallop", M.sheet(rows, .12), ringed, on="LeftUpperArm", crease=30); cr.add("Armor_Scallop", M.ball(s0 + up * .06, (.36, .30, .26), 7, 4), p["shell"], crease=40)
    # barnacles and mussels on the other shoulder
    f = lambda P: smin(mid(P), ellipsoid(sym(P), SH.astype(F) + v(-.12, .02, .02), (.52, .50, .50)), .40); cr.add("UpperTorso", *barnacles(f, (.5, -2.4, 4.7), (1.8, -.3, 5.8), 4, (.18, .29), 31, lambda P, N: N[:, 2] > -.1, .28), crease=62)


# ---------------------------------------------------------------- limbs
def arms(cr, p, st):
    d = unit(EL - SH); cr.pair("*UpperArm", lambda P: smin(curve(P, [SH, (SH + EL) / 2 + A(.10, .02, .16), EL], [.44, .38, .33], 3), ellipsoid(P, SH + d * .85 + A(0, .10, .02), (.36, .38, .60), frame(d)), .3) + lumps(P, 4, .035, 2.0), p["limb"], tris=160)
    e = unit(WR - EL); cr.pair("*LowerArm", lambda P: smin(curve(P, [EL, EL + (WR - EL) * .30 + A(.06, 0, .10), (EL + WR) / 2 + A(.04, .02, .06), WR], [.36, .42, .35, .28], 3), ellipsoid(P, EL + A(.10, -.16, .10), (.28, .32, .30)), .15) + lumps(P, 7, .03, 2.0), p["limb"], tris=160)
    # hand: four long webbed fingers and a thumb, hooked at the ends
    x, side, pal, W = FX, FS, PALM, WR; q = lambda a, b, c: W + side * a + x * b + pal * c; F4 = [(-.58, 1.62), (-.20, 1.95), (.20, 1.98), (.58, 1.66)]; path = lambda a, L: [A(*z) for z in (q(a * .42, .42, .02), q(a * .95, .42 + .42 * (L - .42), -.12), q(a * 1.32, .42 + .78 * (L - .42), .02), q(a * 1.42, L, .30))]

    def hand(P):
        d = capsule(P, W, q(0, .42, 0), .30, .27); d = smin(d, ellipsoid(P, q(0, .52, .02), (.34, .50, .20), np.stack([side, x, pal], 1).astype(F)), .16)
        for a, L in F4: d = smin(d, curve(P, path(a, L), [.17, .145, .12, .075], 3), .06)
        return smin(d, curve(P, [q(-.22, .20, .10), q(-.62, .55, .34), q(-.74, .95, .52)], [.17, .14, .08], 3), .07)
    cr.pair("*Hand", hand, p["limb"], tris=500, voxel=.045)
    webs = M.sheet([[W + (np.array(path(a, L)[k]) - W) * f_ if k == 0 else path(a, L)[k] * (1 - f_) + np.array(path(a, L)[1]) * f_ for a, L in F4] for k, f_ in ((0, .9), (1, 0), (2, .25))], .05); cr.pair("*Hand", webs, st("plain", 3, base="#8f8a72", var=.6), crease=50)
    cr.pair("*Hand", sum((M.sweep([path(a, L)[3] - unit(np.array(path(a, L)[3]) - path(a, L)[2]) * .10, path(a, L)[3] + x * .20 + pal * .12, path(a, L)[3] + x * .34 + pal * .36], [.085, .065, 0], 4) for a, L in F4), None) + M.spike(q(-.72, .90, .50), q(-.72, 1.22, .74), .08, 4), "claw", crease=50)
    # sleeves of kelp hang from the forearms
    j = SLV; e = unit(WR - EL)
    for i, (t, L, w) in enumerate(((-.62, 1.55, .26), (-.18, 2.05, .30), (.26, 1.75, .27), (.66, 1.20, .22))): c = j + e * t; cr.pair("*Sleeve", blade(c, (.05 * (i - 1.5), -.18, -1), e + A(.25, 0, 0) * (i % 2), L, w, (0, -.10, 0), 3, .05, .10 * (-1) ** i, 40 + i), p["kelp"], crease=60, ball=False)
    cr.pair("*Sleeve", M.sweep([j + e * t for t in (-.80, 0, .85)], .085, 5), p["rope"], ball=False)
    ring = coil(j + e * .02 + A(0, .06, .02), e, .46, .43, .09, 1.3, 9, 4, 0, 5, .02); cr.pair("*LowerArm", ropemesh(ring, .09, 4), "rope", crease=60)


def legs(cr, p, st):
    H, K_, N_ = A(.48, -.10, 1.96), A(.68, .34, 1.18), A(.74, -.08, .46)
    d, e = unit(K_ - H), unit(N_ - K_); u, l = np.linalg.norm(K_ - H), np.linalg.norm(N_ - K_)
    cr.pair("*UpperLeg", stump(H - d * .30, K_ + d * .30, [(0, .26), (.10, .44), (.40, .56), (.44, .44), (.76, .55), (.80, .42), (1, .26)], 8, .11, 4), p["leg"], crease=32)
    cr.pair("*LowerLeg", stump(K_ - e * .34, N_ + e * .22, [(0, .24), (.10, .42), (.32, .56), (.36, .44), (.60, .53), (.64, .41), (.86, .50), (.90, .38), (1, .26)], 8, .13, 6), p["leg"], crease=32)
    shin = lambda P: capsule(P, K_, N_, .50, .46); cr.pair("*LowerLeg", *barnacles(shin, (.2, -.6, .55), (1.4, .9, 1.35), 2, (.15, .22), 17, lambda P, N: N[:, 1] > .1, .34), crease=62)
    toes = [(-.52, .98, .20), (-.02, 1.30, .22), (.50, 1.02, .20)]

    def foot(P):
        q = P - v(N_[0], N_[1], 0); d = capsule(q, (0, 0, .46), (0, .20, .26), .38, .34); d = smin(d, ellipsoid(q, (0, .22, .16), (.52, .62, .26)), .2)
        for x_, y_, r_ in toes: d = smin(d, chain(q, [(x_ * .45, .28, .24), (x_ * .85, y_ * .68, .23), (x_, y_, .13)], [.24, r_, r_ * .85], .05), .09)
        web = smax(poly2(q[:, :2], [(-.30, .1), (-.58, .82), (-.30, .74), (-.02, 1.02), (.28, .76), (.56, .86), (.30, .1)]), np.abs(q[:, 2] - .13) - .06, .03); return smin(d, web, .05) - .035 * np.abs(np.sin(np.arctan2(q[:, 0], q[:, 1] + .3) * 5)) * step(.2, .5, q[:, 2])
    cr.pair("*Foot", foot, p["leg"], tris=290, voxel=.05)
    cr.pair("*Foot", sum((M.spike(A(N_[0] + x_, N_[1] + y_ + r_ * .55, .17), A(N_[0] + x_ * 1.06, N_[1] + y_ + r_ + .22, .04), .10, 5) for x_, y_, r_ in toes), None), "claw", crease=50)


def apron(cr, p, st):
    """Weed and torn net from the belt to the knees, in three panels that swing: one across the front, one over each hip.  At the back the train takes over."""
    ap = APRON; J = [ap.at(a, .04, -.04) for a in (0, 88)]
    cr.add("Apron", ap.cloth(-57, 57, 11), p["weed"], crease=40, ball=False); cr.add("Apron", M.ball(J[0], .13, 6, 3), p["rope"], ball=False)
    cr.add("Apron", ap.net(-52, 52, 6, .90, .20, r=.058), p["cord"], crease=70, ball=False)
    for i, (a, L, w) in enumerate(((-41, 1.02, .30), (9, .74, .34), (36, 1.10, .27))): cr.add("Apron", ap.frond(a, L, w, .08, seed=i + 2), p["frond"], crease=60, ball=False)
    for i, (a, t, k) in enumerate(((-48, .80, "cork"), (-17, .92, "brass"), (24, .82, "cork"), (52, .90, "cork"))): cr.add("Apron", M.ball(ap.at(a, t, .16), (.15, .15, .17), 6, 3), p[k], crease=70, ball=False)
    for a, t, L in ((-6, .47, .42), (0, .53, .36)): c = ap.at(a, t, .13); n = unit(A(sn(np.radians(a)), cs(np.radians(a)), .1)); cr.add("Apron", mussel(c, A(.25 * a / 6, .25, -1), n, L, .13), p["mussel"], crease=50, ball=False)
    cr.pair("*Apron", ap.cloth(47, 142, 8, -.06, (1.22, 1.80)), p["weed"], crease=40, ball=False); cr.pair("*Apron", M.ball(J[1], .13, 6, 3), p["rope"], ball=False)
    cr.pair("*Apron", ap.net(62, 136, 4, .84, .11, r=.056), p["cord"], crease=70, ball=False); cr.pair("*Apron", ap.frond(84, .98, .30, .05, 9), p["frond"], crease=60, ball=False)


def train(cr, p, st):
    """The catch of the season: torn net, floats along the hem, and what was in it."""
    tears = {2: ((0, 0), (1, 0)), 4: ((1, 3), (0, 3)), 1: ((1, 3),)}
    for i in range(5):
        a, b = NET[i], NET[i + 1]; d = unit(b - a); up = np.cross(d, XV); up = up * (1 if up[2] > 0 else -1); n = "Net%d" % (i + 1); lines, L_, R_ = netlines(a, b, NW[i], NW[i + 1], 4 if i < 4 else 3, 2, tears.get(i, ()), i, up)
        cr.add(n, sum((M.sweep(q, .062, 3) for q in lines), None), p["net"], crease=70, ball=False)
        for e in (L_, R_): x = unit(e[-1] - e[0]); cr.add(n, M.sweep([e[0] - x * .05, e[1], e[2] + x * .05], .11, 5), p["rope"], crease=70, ball=False)
        cr.add(n, M.rod(a - XV * NW[i], a + XV * NW[i], .10, n=4), p["rope"], ball=False)
        [cr.add(n, M.ball(b + XV * x, .15, 5, 3), p["rope"], ball=False) for x in ((0,) if i < 3 else (0, -.9, .9) if i == 3 else ())]
        if i == 0: cr.add(n, M.rod(a - XV * (NW[0] + .22), a + XV * (NW[0] + .22), .15, n=6, ch=.04) + sum((M.ball(a + XV * s * (NW[0] + .24), .21, 5, 3) for s in (-1, 1)), None), p["brass"], ball=False)
    f = lambda i, t, x, z=.0: NET[i] + (NET[i + 1] - NET[i]) * t + A(x * (NW[i] + (NW[i + 1] - NW[i]) * t), 0, z)
    end = NET[5]; cr.add("Net5", M.sweep([end + A(x * NW[5], -.10 * cs(x * 7), .02) for x in np.linspace(-1, 1, 7)], .115, 4), p["rope"], crease=70, ball=False)
    for k, x in enumerate((-.92, -.55, -.12, .30, .70, .98)): cr.add("Net5", M.ball(end + A(x * NW[5], -.10, .10), (.23, .17, .20), 5, 3), p["cork" if k % 3 else "brass"], crease=70, ball=False)
    for i, xs in ((1, (1,)), (2, (-1, 1)), (3, (-1, 1))): [cr.add("Net%d" % (i + 1), M.ball(f(i, .5, x, .06), (.18, .22, .18), 6, 3), p["cork"], crease=70, ball=False) for x in xs]
    # lifebuoy, its paint nearly gone
    c = f(3, .50, .28, .22); R = np.asarray(rot(7, -8, 20), float); cr.add("Net4", M.ring((0, 0, 0), .78, .22, (0, 0, 1), 13, 5).at(c, R), over(st("plain", 3, base="#cbbf9f", var=.5), lambda P, N, c_, col: mix(mix(col, hexrgb("#9c4433")[None], step(-.1, .1, np.sin(4 * np.arctan2(*(((P - c.astype(F)) @ R.astype(F))[:, [1, 0]].T)) + .4)) * .85), hexrgb("#4a4632")[None], step(.52, .68, fbm(P, 2.2, 3, 3)) * .7)), crease=60, ball=False)
    # a rotten board, a starfish, a crab's shell, weed
    a, b = f(2, .10, -.70, .16), f(2, .85, -.10, .24); cr.add("Net3", M.plank(a, b, .46, .14, (0, 0, 1), .22, 4), st("wetwood", 9, base="#6d5a44", axis=tuple(unit(b - a)), k=1.0), crease=40, ball=False)
    s = M.plate(M.star(5, .52, .18), .13, ch=.03).at((0, 0, 0), rot(90, 0, 0)); cr.add("Net3", s.at(f(2, .62, .55, .14), rot(20, 6, 30)), st("plain", 5, base="#b2603c", var=.7), crease=30, ball=False)
    for i, t, x, L, sd in ((0, .55, .5, 1.3, 1), (1, .2, -.5, 1.6, 2), (2, .1, .15, 1.8, 3), (3, .1, -.75, 1.7, 4), (4, .05, .62, 1.6, 5), (4, .2, -.45, 1.4, 6)): d = unit(NET[i + 1] - NET[i]); up = np.cross(d, XV); up = up * np.sign(up[2]); cr.add("Net%d" % (i + 1), blade(f(i, t, x) + up * .13, d + A(.12 * (-1) ** sd, 0, 0), XV, L, .26, (0, 0, 0), 3, .05, .1, 60 + sd), p["kelp"], crease=60, ball=False)
    q = f(4, .45, .05, .14); cr.add("Net5", M.ball(q, (.44, .33, .22), 8, 4) + sum((M.sweep([q + A(s * .30, .06 * k, .0), q + A(s * .60, .13 * k, .10), q + A(s * .76, .20 * k, -.10)], [.07, .06, .02], 3) for s in (-1, 1) for k in (-1.4, .2, 1.6)), None), st("plain", 8, base="#8a4f38", var=.8), crease=50, ball=False)


def make():
    rig = build_rig(); st, p = paints(); clips = make_clips(rig, TIP, PALM, AX)
    cr = Creature("The Lamprey Queen", rig, st, asym="the scallop shell stands on her LEFT shoulder; the mooring ring with its chain hangs from the RIGHT side of her lip", clips=clips, hero=dict(clip="trawl", t=2.04, yaw=-30, pitch=5, attack="engulf"))
    mid, up_ = stem(cr, p, st); head(cr, p, st); corset(cr, p, st, mid); jewels(cr, p, st, mid, up_); arms(cr, p, st); legs(cr, p, st); apron(cr, p, st); train(cr, p, st); return cr
