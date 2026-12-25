"""The Bearkeeper: a trainer who froze on his feet inside the biggest fur coat of the whole menagerie.
Under the coat there is no chest left, only an empty iron cage with one lump of cold light in it, and with his left hand he holds the coat shut over it.
In his right he carries the last thing the show owned: the painted ball the animals balanced on, iced over, on five links of chain."""
from kit import *
from keeperlib import *
import mesh as M
from acts import make_clips

# ---------------------------------------------------------------- key places (Blender axes, studs; x > 0 is his right)
HIP, WAIST, NK, HC = A(0, -.15, 5.05), A(0, -.10, 6.05), A(0, .70, 10.55), A(0, 1.30, 11.45)
SH = {1: A(2.15, .10, 9.60), -1: A(-2.15, .10, 9.60)}; EL = {1: A(3.28, -.45, 7.70), -1: A(-3.12, 1.05, 7.75)}; WR = {1: A(3.02, 1.72, 6.95), -1: A(-1.55, 2.95, 7.95)}
LH = {s: A(s * 1.10, -.10, 4.75) for s in (1, -1)}; LK = {s: A(s * 1.38, .40, 2.75) for s in (1, -1)}; LA = {s: A(s * 1.55, -.15, .95) for s in (1, -1)}
FIST = {1: A(2.92, 2.36, 6.95), -1: A(-.72, 3.05, 8.12)}
GRIP = unit(A(.02, .80, .60)); BUTT, TIP = FIST[1] - GRIP * 1.15, FIST[1] + GRIP * 2.05          # the handle, held forward and up
NL, LINK, RBALL, LEYE = 5, .74, 1.22, 1.42; LINKS = [TIP + A(0, 0, -LINK * i) for i in range(NL + 1)]; BALL = LINKS[-1] + A(0, 0, -LEYE)
LAPEL = {s: A(s * 1.95, 1.05, 8.05) for s in (1, -1)}
SKIRTS = dict(Tail=(180, 46, 5.75), LeftSide=(-112, 40, 5.75), RightSide=(112, 40, 5.75), LeftFront=(-50, 36, 5.75), RightFront=(50, 36, 5.75))      # panel: middle and half width in degrees, height of the hinge


# ---------------------------------------------------------------- the coat
def coat0(P):
    """Upper half of the coat, buttoned up."""
    d = tube(P, [(5.6, 0, -.05, 2.02, 1.72), (6.3, 0, 0, 2.22, 1.88), (7.4, 0, .06, 2.55, 2.04), (8.6, 0, .02, 2.60, 1.98), (9.6, 0, -.10, 2.25, 1.72), (10.3, 0, -.05, 1.55, 1.34), (11.0, 0, 0, 1.15, 1.05)], 2.3); return smax(d, np.maximum(5.70 - P[:, 2], P[:, 2] - 10.75), .25)


def front(x, z):
    """Where the front of the buttoned coat is."""
    return float(ray(coat0, A(x, 0, z), (0, 1, 0))[1])


def bell(a, z):
    """Radius of the skirts of the coat in the direction a (degrees) at height z."""
    t = np.clip((5.75 - z) / 4.75, 0, 1.1); rx, ry = 2.00 + 1.30 * t ** .8, 1.72 + (1.15 if abs(a) > 90 else .75) * t ** .8; a = np.radians(a); return 1 / np.sqrt((sn(a) / rx) ** 2 + (cs(a) / ry) ** 2)


def on_bell(a, z): r = bell(a, z); return A(r * sn(np.radians(a)), r * cs(np.radians(a)) - .10, z)


def build_rig():
    r = Rig("biped", 13.4); r.size.update(height=13.4, head=1.2, torso=(6.05, 9.9), shoulders=2.2, bulk=1.2, hunch=.3, H=13.4)
    r.add("Root", None, HIP, "LowerTorso", dict(x=(-110, 100), y=(-180, 180), z=(-100, 100)), r=1.2)
    r.add("Waist", "Root", WAIST, "UpperTorso", dict(x=(-60, 60), y=(-65, 65), z=(-45, 45)), r=1.3); r.add("Neck", "Waist", NK, "Head", dict(x=(-45, 45), y=(-60, 60), z=(-35, 35)), r=.60)
    r.heads = [dict(neck=None, head="Neck", jaw=None, lag=0.0, side=1)]; wide = dict(x=(-720, 720), y=(-720, 720), z=(-720, 720))
    for s, n in ((-1, "Left"), (1, "Right")):
        for j, p, q, rr in (("UpperArm", "Waist", SH, .85), ("LowerArm", n + "UpperArm", EL, .70), ("Hand", n + "LowerArm", WR, .45)): r.add(n + j, p, q[s], limits=dict(wide), r=rr)
        r.arms.append(dict(side=s, sh=n + "UpperArm", el=n + "LowerArm", wr=n + "Hand", hand=n + "Hand", lag=0.0, gain=1.0, splay=0.0))
        add_leg(r, n, "Root", LH[s], LK[s], LA[s], (.75, .62, .52), 1.45, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5, hinge=(1, 0, 0)); r.limit(n + "UpperLeg", x=(-140, 140), z=(-80, 80)); r.limit(n + "LowerLeg", x=(-160, 100)); r.limit(n + "Foot", x=(-125, 125))
        r.add(n + "Lapel", "Waist", LAPEL[s], limits=dict(x=(-20, 20), y=(-135, 135), z=(-20, 20)), r=.22)
    for n, (a, w, z) in SKIRTS.items(): r.add("Coat" + n, "Root", on_bell(a, z) * A(.93, .93, 1), limits=dict(x=(-95, 95), y=(-30, 30), z=(-95, 95)), r=.24, dangle=dict(stiff=.95, damp=.32, hang=.60, max=60))
    r.rope("Chain", "RightHand", LINKS, r=.12); free = {k: (-1440, 1440) for k in "xyz"}; [r.limit(j, **free) for j in r.ropes[-1]["joints"]]; r.add("Ball", "Chain%d" % NL, LINKS[-1], limits=dict(free), r=.12, dangle=dict(rope=True, clear=False))
    q = r.ropes[-1]; q["links"] = list(q["joints"]); q["joints"] = q["joints"] + ["Ball"]
    r.flail = Flail(LINKS, BALL, GRIP, RBALL + .22, thick=.19, block=[("LowerTorso", A(0, -.1, 3.6), 2.3), ("LowerTorso", A(0, .1, 2.0), 2.75), ("UpperTorso", A(0, 0, 7.6), 2.5), ("Head", HC, 1.3)]); motion.drag = r.flail; return r


def paints():
    st = style("frost", k=1.6, pal=dict(hot="#e2c4ff", mid="#a65cff", cool="#5b1fd6"), look=Look(ao=.62, cav=.42, edge=.40, top=.20, cool=(.86, .95, 1.12), relief=.55))

    def under(P, N, c):
        """Short fur between the clumps."""
        s = stretch(P); col = mix(fillcol(P, "#130e10"), H("#5a453c"), step(.34, .64, s)); col = mix(col, H("#a9bccb"), step(.66, .80, s + .22 * np.clip(N[:, 2], 0, 1)) * .7); return mix(col, H("#120e10"), .6 * c["cav"])

    def stretch(P): return fbm(P * np.array([1, 1, .20], F), 4.0, 7, 3)

    def lining(P, N, c):
        """Quilted silk, the only warm thing on him."""
        x, z = P[:, 0] + .4 * P[:, 1], P[:, 2]; q = np.minimum(np.abs(((x + z) * 1.45) % 1 - .5), np.abs(((x - z) * 1.45) % 1 - .5)); col = mix(fillcol(P, "#7a2338"), H("#4b1526"), step(.45, .7, fbm(P, 1.2, 3, 3))); col = mix(col, H("#2a0c17"), step(.09, .02, q) * .85); col = mix(col, H("#c4cfdc"), step(.60, .78, fbm(P, 1.6, 9, 3)) * .55); return mix(col, H("#1b0911"), .6 * c["cav"])

    def flesh(P, N, c):
        col = mix(fillcol(P, "#8fa7bb"), H("#5f7893"), step(.35, .7, fbm(P, 1.5, 31, 3))); col = mix(col, H("#6a5a86"), step(.50, .75, fbm(P, 1.9, 32, 2)) * .60); col = mix(col, H("#dbe7ef"), .55 * c["edge"] + .35 * step(.55, .9, N[:, 2])); return mix(col, H("#1f2a40"), .80 * c["cav"])
    p = dict(under=under, lining=lining, flesh=flesh, ice=st("ice", 4, base="#9fcbe0", deep="#2c5f88", tint="#8d80d0", snow=.8), deepice=st("ice", 6, base="#6fa6c6", deep="#1d4468", tint="#7d6cc8", snow=.4), icicle=st("ice", 2, base="#c9e4ef", deep="#6f9fc0", snow=.3), snow=st("snow", 3), iron=st("metal", 5, base="#453f42", rust="#8a4c28", dark="#19171b", shine="#a9b4bd", rusty=.85), leather=st("leather", 3, base="#33231f", worn="#93816f"), breech=st("cloth", 5, base="#2d3a63", dirt="#aebfd0", stain="#1b2340", fade=.2), felt=st("cloth", 8, base="#4d4a52", dirt="#c3d0db", stain="#2c2a31", hem=0.0, hem_h=1.0), brass=st("verdigris", 4, base="#9c7838", amount=.25, green="#5f8f94", dark="#2c2210", shine="#ecd9a4"), wood=st("wood", 5, base="#6b4a36", light="#b9c6d2"), glow=st("glow", 5, hot="#d9b6ff", mid="#a65cff", cool="#6a28e6", freq=.8), eye=st("glow", 2, hot="#d9b6ff", mid="#b878ff", cool="#8a3dff", freq=1.0), dark=st("plain", 1, base="#0d0b12", var=.3))
    return st, p


LIGHT = A(0, 1.45, 8.10)


def lit(f, reach=2.1, k=.85):
    """Paint f with the cold light of the cage lying on it."""
    def g(P, N, c):
        d = LIGHT.astype(F) - P; r = np.linalg.norm(d, axis=1); w = np.clip(1 - r / reach, 0, 1) ** 1.3 * np.clip(.35 + .65 * np.einsum("ij,ij->i", N, d) / np.maximum(r, .01), 0, 1); return mix(f(P, N, c), H("#a865ff"), k * w)
    return g


FUR = dict(root="#150f12", mid="#553f37", tip="#b4c8d7", frost=.50, edge=.16, calm=.30); TRIM = dict(root="#4c5361", mid="#a5b1be", tip="#eef5fa", frost=.62)


# ---------------------------------------------------------------- body
def body(cr, p, st):
    hole = lambda P: ellipsoid(P, (0, 1.95, 8.05), (1.42, 1.45, 1.72)); f = lambda P: sub(coat0(P), hole(P), .10) + lumps(P, 4, .05, 1.1)
    cr.add("UpperTorso", f, blend(p["under"], lit(p["lining"], 2.4, 1.0), lambda P, N, c: step(.10, .02, hole(P))), tris=500, voxel=.10)
    # the cage: ribs of a travelling cage where his own should be
    bars = None
    for z, w in ((6.95, 1.05), (7.55, 1.28), (8.20, 1.36), (8.85, 1.28), (9.40, 1.02)): bars = M.sweep([A(w * sn(a) * 1.08, .95 + (1.05 + .10 * (z < 8.9)) * cs(a) ** .8 - .12 * abs(z - 8.1), z - .14 * cs(a)) for a in np.radians([-88, -52, -18, 18, 52, 88])], .095, 5) + bars
    for x in (-.72, 0, .72): bars = M.sweep([A(x * .86, 1.60, 6.55), A(x, 2.02, 7.3), A(x, 2.08, 8.2), A(x * .92, 1.92, 9.0), A(x * .75, 1.55, 9.75)], .085, 5) + bars
    cr.add("Cage", bars, lit(p["iron"], 1.9, .8), on="UpperTorso", crease=60); cr.add("Cage", M.box((.02, 2.22, 7.42), (.62, .26, .56), .07) + M.sweep([A(-.17, 2.22, 7.65), A(-.17, 2.22, 7.95), A(.02, 2.22, 8.06), A(.21, 2.22, 7.95), A(.21, 2.22, 7.65)], .07, 5), p["brass"], on="UpperTorso", crease=45)
    cr.add("Weak_ColdLight", lambda P: gem(P, (0, 1.12, 8.10), (.74, .56, .92), 15, 5), p["glow"], on="UpperTorso", tris=110, flat=True, note="the one lump of cold light in the empty cage; bare while he staggers and the coat flies open")
    # clumps of fur, back and flanks: two rows under the shoulder cape, and the cape itself
    K = Locks(); fur_row(K, coat0, 7.55, np.linspace(62, 298, 17), 1.65, .30, .17, seed=1, lift=.20); fur_row(K, coat0, 8.55, np.linspace(66, 294, 15), 1.55, .31, .17, seed=2, lift=.22)
    cr.add("Fur_Back", K.mesh(), K.paint(**FUR, seed=1), on="UpperTorso", crease=50)
    K = Locks(); fur_row(K, coat0, 9.75, np.linspace(74, 286, 14), 1.80, .36, .20, seed=3, lift=.30, sink=.2); fur_row(K, coat0, 10.25, np.linspace(80, 280, 10), 1.5, .36, .20, seed=4, lift=.30, sink=.2); cr.add("Fur_Back", K.mesh(), K.paint(**{**FUR, "frost": .62}, seed=2), on="UpperTorso", crease=50)
    # the collar: a roll of white fur that stands up behind his head
    path = [A(1.35, 1.72, 9.35), A(1.70, 1.10, 9.95), A(1.80, .20, 10.45), A(1.25, -.80, 10.85), A(0, -1.20, 11.00), A(-1.25, -.80, 10.95), A(-1.85, .20, 10.55), A(-1.74, 1.10, 10.00), A(-1.38, 1.72, 9.35)]
    cr.add("Fur_Collar", lambda P: curve(P, path, [.38, .54, .66, .74, .78, .74, .66, .54, .38], 3) + lumps(P, 9, .06, 1.3), lit(K0(p, TRIM)), on="UpperTorso", tris=320, voxel=.085)
    K = Locks(); rnd = np.random.default_rng(6); S = spline(path, 5)
    for i in range(2, len(S) - 2, 2):
        d = unit(S[i + 1] - S[i - 1]); c = S[i]; o = unit(c - A(0, .5, 10.0) + A(0, 0, .30)); o = unit(o - d * (o @ d)); back = float(np.clip((.9 - c[1]) / 2, 0, 1))
        for k, tw in enumerate((-46, 8, 58) if i % 4 else (-18, 34)):
            g = np.array(axis_rot(d, tw), float) @ o; L = (.55 + 1.05 * back) * rnd.uniform(.70, 1.30); K.add(c + g * .40, c + g * (.62 + L) + d * rnd.uniform(-.25, .25) + A(-.10, -.22, -.06) * back, np.cross(d, g), .32 + .10 * back, .20, .03)
    cr.add("Fur_Collar", K.mesh(), lit(K.paint(**TRIM, seed=5)), on="UpperTorso", crease=50)
    K = Locks(); rnd = np.random.default_rng(8)
    for s in (-1, 1):
        for (x, y, z), (dx, dy, dz), w in (((1.62, 1.55, 9.95), (.55, .75, .10), .36), ((1.30, 2.02, 9.55), (.15, .70, -.35), .34), ((1.88, 1.10, 9.75), (.95, .35, -.35), .36), ((1.75, .95, 10.45), (.55, .62, .55), .34), ((1.45, 1.95, 9.15), (.35, .55, -.75), .30), ((1.12, 1.75, 9.95), (-.35, .70, .25), .30)):
            d = unit(A(s * dx, dy, dz) + rnd.uniform(-.14, .14, 3)); q = A(s * x, y, z); K.add(q - d * .32, q + d * .68 * rnd.uniform(.8, 1.25), np.cross(d, unit(A(s * .3, .2, 1))), w, .20, .04)
    cr.add("Fur_Collar", K.mesh(), lit(K.paint(**TRIM, seed=18)), on="UpperTorso", crease=50)
    # lower body: breeches, and the collar of the last animal for a belt
    cr.add("LowerTorso", lambda P: smin(smin(ellipsoid(P, (0, -.15, 5.15), (1.78, 1.45, .95)), capsule(sym(P), LH[1], LH[1] + A(.05, .1, -.4), .80), .3), cyl(P, (0, -.1, 5.4), (0, -.1, 6.1), 1.75, .1), .15), p["breech"], tris=330, voxel=.10)
    ring_ = lambda z, k, o=0: [A((coat_r(a, z) + o) * sn(a), (coat_r(a, z) + o) * cs(a) - .02, z) for a in np.linspace(0, 2 * pi, k, endpoint=False)]
    n = 22; R = [ring_(z, n, o) for z, o in ((5.62, -.05), (5.62, .20), (6.34, .20), (6.34, -.05))]; T = [(k * n + i, k * n + (i + 1) % n, ((k + 1) % 4) * n + (i + 1) % n) for k in range(4) for i in range(n)] + [(k * n + i, ((k + 1) % 4) * n + (i + 1) % n, ((k + 1) % 4) * n + i) for k in range(4) for i in range(n)]; cr.add("UpperTorso", M.Mesh([q for g in R for q in g], T), p["leather"], crease=40, ball=False)
    st_ = [A((coat_r(a, 5.98) + .13) * sn(a), (coat_r(a, 5.98) + .13) * cs(a) - .02, 5.98) for a in np.radians(np.arange(24, 350, 24))]; cr.add("UpperTorso", sum((M.rivet(q, unit(q * A(1, 1, 0)), .15, 5) for q in st_), None) + M.ring((0, front(0, 5.98) + .42, 5.72), .40, .10, (0, 1, .25), 10, 4) + M.box((0, front(0, 5.98) + .24, 6.02), (.66, .20, .82), .06), p["brass"], crease=45)


def coat_r(a, z): return float(np.linalg.norm((ray(coat0, A(0, 0, z), (sn(a), cs(a), 0)))[:2]))
def K0(p, t): return lambda P, N, c: mix(mix(mix(fillcol(P, t["root"]), H(t["mid"]), step(.40, .70, fbm(P * np.array([1, 1, .35], F), 3.0, 3, 3))), H(t["tip"]), step(.62, .85, fbm(P, 2.4, 5, 3) + .15 * np.clip(N[:, 2], 0, 1))), H("#262b36"), .6 * c["cav"])


def lapels(cr, p, st):
    for s, n in ((-1, "Left"), (1, "Right")):
        J = LAPEL[s]; rows = []; Z = (6.35, 7.2, 8.05, 8.9, 9.65)
        for z in Z:
            x1 = {6.35: .04, 7.2: .16, 8.05: .34, 8.9: .58, 9.65: .95}[z]; x0 = 1.98 if z < 9 else 1.75; rows.append([A(s * x, front(min(x, 1.9), z) + .16 if x < 1.9 else 1.10, z) for x in np.linspace(x0, x1, 5)])
        sh = M.sheet(rows, .22); inner = lambda P, N, c: step(.1, -.3, N[:, 1]); cr.add(n + "Lapel", sh, blend(p["under"], lit(p["lining"], 2.4, 1.0), inner), crease=50); cr.add(n + "Lapel", M.ball(J, (.24, .24, .34), 6, 4), p["under"], ball=False)
        K = Locks(); rnd = np.random.default_rng(20 + s)
        for z, x, L in [(z, x, L) for z, xs, L in ((9.45, (1.55, 1.10), 1.35), (8.55, (1.70, 1.22, .72), 1.35), (7.55, (1.72, 1.24, .74), 1.25)) for x in xs]: x += rnd.uniform(-.08, .08); y = front(x, z) + .20; y1 = front(x, max(z - L, 5.9)) + .30; K.add(A(s * x, y, z), A(s * (x - .05), y1 + rnd.uniform(.10, .28), z - L * rnd.uniform(.85, 1.15)), (0, 1, 0), .29, .15, .06)
        cr.add(n + "Lapel", K.mesh(), K.paint(**FUR, seed=7 + s), crease=50)
        e = [r[-1] + A(0, .04, 0) for r in rows]; K = Locks(); E = spline(e, 3)
        for i, c in enumerate(E[:-1]): K.add(c + A(s * .14, .02, .10), c + A(s * (.02 if i % 2 else .40), .30, -.62 - .15 * (i % 3)), (0, 1, 0), .22, .17, .05)
        cr.add(n + "Lapel", K.mesh(), lit(K.paint(**TRIM, seed=9 + s), 2.0, .8), crease=50)


def skirts(cr, p, st):
    for n, (a, w, z0) in SKIRTS.items():
        rnd = np.random.default_rng(int(abs(a)) + (a < 0)); back = abs(a) > 90; lo = {"Tail": .95, "LeftSide": 1.25, "RightSide": 1.35, "LeftFront": 1.75, "RightFront": 1.95}[n]; Z = np.linspace(z0, lo, 5); rows = [[on_bell(b, z) * A(1 - .06 * (k == 0), 1 - .06 * (k == 0), 1) + A(0, 0, rnd.uniform(-.12, .12) if k == 4 else 0) for b in np.linspace(a - w, a + w, 5)] for k, z in enumerate(Z)]
        out = A(sn(np.radians(a)), cs(np.radians(a)), 0).astype(F); cr.add("Coat" + n, M.sheet(rows, .22), blend(p["under"], p["lining"], lambda P, N, c, o=out: step(.05, -.25, N @ o)), crease=55, ball=False); cr.add("Coat" + n, M.ball(cr.rig.at("Coat" + n), (.30, .30, .26), 6, 4), p["under"], ball=False)
        K = Locks(); m = 5 if n == "Tail" else 4
        for z, L, k in ((5.55, 1.75, 0), (4.20, 1.70, 1), (2.90, 1.60, 0)):
            if z - L < lo - .5: L = z - lo + .35
            for i in range(m + k):
                b = a + w * (-.88 + 1.76 * i / (m + k - 1)) + rnd.uniform(-3, 3); d = A(sn(np.radians(b)), cs(np.radians(b)), 0); zz = z + rnd.uniform(-.25, .25); q = on_bell(b, zz); e = on_bell(b + rnd.uniform(-9, 9), max(zz - L * rnd.uniform(.68, 1.22), .45)) + d * rnd.uniform(.18, .55); K.add(q, e, d + .55 * rnd.uniform(-1, 1) * A(d[1], -d[0], 0), .35 * rnd.uniform(.75, 1.25), .17, .08)
        cr.add("Coat" + n, K.mesh(), K.paint(**FUR, seed=int(abs(a))), crease=50, ball=False)
        ice = None                                                                       # the hem is still locked in the ice it broke out of
        for i in range(5 if n == "Tail" else 4): b = a + w * (-.85 + 1.7 * i / (4 if n == "Tail" else 3)); q = on_bell(b, lo + .12); d = A(sn(np.radians(b)), cs(np.radians(b)), 0); ice = M.shard(q + A(0, 0, .55) + d * .03, q + d * rnd.uniform(.0, .22) + A(0, 0, -rnd.uniform(.55, 1.0) if lo > 1.1 else -.85), rnd.uniform(.26, .40), 5, i + int(abs(a))) + ice
        cr.add("Coat" + n, ice, p["ice"], crease=30, ball=False)


# ---------------------------------------------------------------- head
def head(cr, p, st):
    c = lambda x, y, z: HC + A(x, y, z)

    def skull(P):
        q = sym(P); d = ellipsoid(P, HC, (.80, .88, .98)); d = smin(d, ellipsoid(P, c(0, .28, -.72), (.62, .60, .46)), .22); d = smin(d, ellipsoid(P, c(0, .74, -.98), (.34, .20, .19)), .14); d = smin(d, ellipsoid(q, c(.46, .54, -.14), (.27, .28, .22)), .14); d = smin(d, capsule(P, c(0, .82, .20), c(0, .95, -.04), .10, .13), .10); d = smin(d, ellipsoid(P, c(0, .98, -.12), (.22, .17, .15)), .07); d = smin(d, ellipsoid(q, c(.19, .90, -.17), (.12, .12, .11)), .06); d = sub(d, ellipsoid(q, c(.36, .92, .08), (.25, .30, .19)), .07); d = sub(d, ellipsoid(q, c(.52, .72, -.52), (.18, .22, .28)), .12); d = smin(d, capsule(q, c(.10, .90, .24), c(.66, .66, .40), .15, .11), .08); return smin(d, capsule(P, NK + A(0, -.1, -.2), HC + A(0, -.1, -.4), .58, .55), .15)
    cr.add("Head", skull, p["flesh"], tris=500, voxel=.045); cr.add("Glow_Eyes", sum((M.ball(c(s * .35, .74, .08), (.17, .15, .14), 8, 5) for s in (-1, 1)), None), p["eye"], on="Head")
    # moustache: two horns of ice that grew where his breath froze
    ice = None
    for s in (-1, 1):
        ice = M.sweep([c(s * .02, 1.10, -.44), c(s * .44, 1.10, -.50), c(s * .92, .92, -.86), c(s * 1.30, .86, -1.42), c(s * (1.42 if s > 0 else 1.55), .94, -2.05)], [.20, .27, .24, .16, 0], 5) + ice; ice = M.sweep([c(s * .16, .88, .34), c(s * .52, .84, .46), c(s * .92, .62, .42), c(s * 1.18, .46, .20)], [.12, .16, .12, 0], 4) + ice
        for i, (x, L) in enumerate(((.42, .42), (.74, .62), (1.02, .50))): ice = M.shard(c(s * x, 1.02 - .16 * x, -.55 - .30 * x), c(s * (x + .02), 1.04 - .10 * x, -.75 - .30 * x - L), .13, 4, i) + ice
    cr.add("Head", ice, p["icicle"], crease=32)
    # the hat: a low trapper's hat, tipped back, with the flaps still where the wind left them on the last night: one straight up in the air, one torn and hanging
    up = unit(A(.16, -.26, 1)); o = c(0, -.08, .40); e1 = unit(np.cross(A(0, 1, 0), up)); B = np.stack([e1, unit(np.cross(up, e1)), up], 1); at = lambda x, y, z: o + B @ A(x, y, z)
    crown = M.lathe(at(0, 0, -.05), at(0, 0, 1), [(0, .98), (.30, 1.06), (.72, 1.04), (1.00, .82), (1.10, .3)], 9, B[:, 1]); cr.add("Head", crown, p["under"], crease=45); K = Locks(); rnd = np.random.default_rng(12); D = Locks()
    for i, a in enumerate(np.linspace(0, 2 * pi, 13, endpoint=False)): r = 1.06; fr = cs(a) > .2; K.add(at(r * sn(a), r * cs(a), .02 if not fr else .04), at((r + .22) * sn(a + .1), (r + .24) * cs(a + .1), (.50 if not fr else .92) + rnd.uniform(-.10, .14)), B @ A(sn(a), cs(a), 0), .32, .20, .06)
    for z, m, r, dr, L, w in ((.42, 8, 1.02, .22, .80, .48), (.92, 5, .60, .10, .55, .46)):
        for i in range(m): a = 2 * pi * (i + .5 * (z < .6)) / m + rnd.uniform(-.10, .10); D.add(at(r * sn(a), r * cs(a), z), at((r + dr) * sn(a + .25), (r + dr) * cs(a + .25), z + L * rnd.uniform(.78, 1.12)), B @ A(sn(a), cs(a), 0), w, .20, .07)
    cr.add("Head", D.mesh(), D.paint(**{**FUR, "frost": .36}, seed=16), crease=50); silk = lambda P, N, k: step(.0, .3, N[:, 1])
    for path, W in (([at(-.88, .05, .22), at(-1.46, .02, .60), at(-2.04, -.04, .92), at(-2.72, -.12, 1.10)], (.40, .56, .60, .36)), ([at(.86, .10, .24), at(1.40, .22, -.10), at(1.72, .42, -.78), at(1.76, .60, -1.50)], (.38, .46, .48, .30))):
        T = [unit(path[min(i + 1, 3)] - path[max(i - 1, 0)]) for i in range(4)]; E = [unit(np.cross(t, A(0, 1, 0))) for t in T]; cr.add("Head", M.sheet([[q + e * y * w + A(0, .10 * (1 - y * y), 0) for y in (-1, 0, 1)] for q, e, w in zip(path, E, W)], .20), blend(p["leather"], p["lining"], silk), crease=50)
        for i in (1, 2, 3):
            for y in (-1, 1): q = path[i] + E[i] * y * (W[i] - .06) + T[i] * (-.22 if i < 3 else -.10); K.add(q, q + T[i] * rnd.uniform(.42, .60) + E[i] * y * rnd.uniform(.16, .30), A(0, 1, .2), .21, .16, .03)
        q = path[3] - T[3] * .10; K.add(q, q + T[3] * .62, A(0, 1, .2), .28, .17, .03)
    cr.add("Head", K.mesh(), K.paint(**TRIM, seed=15), crease=50); cr.add("Head", M.shard(at(.34, -.10, .85), at(.52, -.22, 1.52), .36, 5, 3) + M.shard(at(.62, .20, .75), at(.92, .22, 1.28), .28, 5, 4), p["ice"], crease=30)


# ---------------------------------------------------------------- arms
def sleeve(cr, n, a, b, r0, r1, p, seed, rows, bulge=.0, cap=False):
    d = unit(b - a); L = float(np.linalg.norm(b - a)); f = lambda P: smin(capsule(P, a, b, r0, r1), ellipsoid(P, a + d * L * .35, (r0 + bulge,) * 3), .2) + lumps(P, seed, .05, 1.2); cr.add(n, f, p["under"], tris=180, voxel=.09); K = Locks(); B = np.asarray(frame(d), float); rnd = np.random.default_rng(seed)
    for t, m, l in rows:
        for i in range(m):
            q = 2 * pi * (i + .5 * (int(t * 10) % 2)) / m + rnd.uniform(-.12, .12); g = B @ A(cs(q), sn(q), 0); r = r0 + (r1 - r0) * t + bulge * .5; fall = unit(d * .8 + A(0, 0, -.45)); fall = unit(fall - g * min(fall @ g, 0)); K.add(a + d * L * t + g * (r - .12), a + d * L * t + g * (r + .10) + fall * l * rnd.uniform(.8, 1.2) + g * .12, g, .31, .16, .06)
    if cap:                                                                              # the round of the shoulder shows as soon as the arm swings out
        for i in range(6): q = 2 * pi * (i + .3) / 6; g = B @ A(cs(q), sn(q), 0); K.add(a - d * r0 * .80 + g * .30, a - d * .05 + g * (r0 + .22), g - d, .46, .20, n=1)
    cr.add(n, K.mesh(), K.paint(**FUR, seed=seed), crease=50, ball=False); return d, L, B


def fist(C, X, S, k=1.0):
    """Closed mitten: X across the grip towards the knuckles, S along the handle."""
    U = np.cross(S, X); fr = np.stack([S, X, U], 1).astype(F); q = lambda a, b, c: C + (S * a + X * b + U * c) * k

    def f(P):
        d = ellipsoid(P, q(0, -.12, .18), (.58 * k, .54 * k, .42 * k), fr)
        for i, a in enumerate((-.38, -.12, .14, .38)): r = (.18, .20, .20, .17)[i] * k; d = smin(d, curve(P, [q(a, .05, .42), q(a, .46, .26), q(a, .48, -.18), q(a, .10, -.36)], [r, r * 1.05, r, r * .95], 2), .05 * k)
        return smin(d, curve(P, [q(.45, -.40, .10), q(.52, -.42, -.26), q(.34, -.08, -.46)], [.20 * k, .20 * k, .17 * k], 2), .06 * k)
    return f, q


def arms(cr, p, st):
    for s, n in ((-1, "Left"), (1, "Right")):
        sleeve(cr, n + "UpperArm", SH[s], EL[s], 1.02, .84, p, 30 + s, ((.05, 7, 1.45), (.52, 6, 1.35)), .10, True); d, L, B = sleeve(cr, n + "LowerArm", EL[s], WR[s] - unit(WR[s] - EL[s]) * .30, .84, .86, p, 34 + s, ((.06, 6, 1.05), (.42, 6, 1.0)))
        c = WR[s] - d * .42; K = Locks()                                                 # cuffs of white fur
        cr.add(n + "LowerArm", M.ring(c, .80, .27, d, 12, 5), K0(p, TRIM), crease=70, ball=False)
        for i in range(11): q = 2 * pi * i / 11; g = B @ A(cs(q), sn(q), 0); K.add(c + g * .86 - d * .1, c + g * 1.12 + d * (.52 if i % 2 else .30), g, .26, .17, .05)
        cr.add(n + "LowerArm", K.mesh(), K.paint(**TRIM, seed=40 + s), crease=50, ball=False)
    X = unit(FIST[1] - WR[1]); f, q = fist(FIST[1], unit(A(-.15, .62, -.80) - GRIP * (A(-.15, .62, -.80) @ GRIP)), GRIP, 1.12); cr.add("RightHand", lambda P: smin(f(P), capsule(P, WR[1], FIST[1] - X * .1, .46, .42), .12), p["leather"], tris=350, voxel=.055)
    S = unit(A(.10, .25, 1)); g, q = fist(FIST[-1], unit(A(1, .12, 0) - S * (A(1, .12, 0) @ S)), S, 1.12); cr.add("LeftHand", lambda P: smin(g(P), capsule(P, WR[-1], FIST[-1], .46, .42), .12), p["leather"], tris=350, voxel=.055)
    # icicles under the right sleeve, a drift of ice on the left shoulder
    ice = None; a, b = EL[1], WR[1]
    for i, (t, L) in enumerate(((.05, .85), (.24, 1.30), (.42, .95), (.60, 1.45), (.78, .80))): c = a + (b - a) * t + A(.05 * (-1) ** i, 0, -.72); ice = M.shard(c, c + A(.02, .04, -L), .20, 5, 50 + i) + ice
    cr.add("RightLowerArm", ice, p["icicle"], crease=32, ball=False)
    c = SH[-1]; G = [((-.10, -.10, .72), (1.02, .92, .52), 1), ((-.62, -.20, 1.05), (.60, .58, 1.15), 2), ((-.12, -.42, 1.35), (.50, .50, 1.55), 3), ((-1.02, .25, .62), (.42, .50, .80), 4)]
    rock = lambda P, c=c: np.min([gem(P, c + A(*q), r, 13, k, rot(-8 * k, -16, 20 * k)) for q, r, k in G], 0); cr.add("Armor_IceShoulder", lambda P, c=c: smax(rock(P), -(sphere(P, c, .86)), .03), p["ice"], on="LeftUpperArm", tris=330, flat=True)
    c = SH[1]; cr.add("Armor_IcePlate", lambda P, c=c: smax(np.minimum(gem(P, c + A(.15, 0, .74), (.98, .90, .42), 12, 7, rot(0, 12, 10)), gem(P, c + A(.62, -.15, .78), (.42, .46, .58), 11, 8, rot(0, 22, 0))), -(sphere(P, c, .86)), .03), p["ice"], on="RightUpperArm", tris=190, flat=True)


def legs(cr, p, st):
    for s, n in ((-1, "Left"), (1, "Right")):
        h, k, a = LH[s], LK[s], LA[s]
        cr.add(n + "UpperLeg", lambda P, h=h, k=k: smin(capsule(P, h, k, .86, .68), ellipsoid(P, h + (k - h) * .42 + A(s * .12, .02, 0), (.96, .92, 1.0)), .2) + .035 * np.sin(P[:, 2] * 7 + 2 * np.sin(P[:, 0] * 2)), p["breech"], tris=230, voxel=.085)
        cr.add(n + "LowerLeg", lambda P, k=k, a=a: smin(smin(capsule(P, k, k + (a - k) * .3, .66, .66), cyl(P, k + (a - k) * .22, k + (a - k) * .9, .70, .10, .62), .06), capsule(P, k, a, .5, .52), .05) + lumps(P, 5, .03, 1.6), blend(p["felt"], p["breech"], lambda P, N, c, k=k: step(k[2] - .30, k[2] - .22, P[:, 2])), tris=240, voxel=.075)
        cr.add(n + "LowerLeg", sum((M.ring(k + (a - k) * t, r, .085, a - k, 10, 4) for t, r in ((.34, .74), (.66, .68))), None), p["leather"], crease=60, ball=False)

        def foot(P, a=a):
            q = P - v(a[0], a[1], 0); d = capsule(q, (0, 0, .95), (0, 0, .62), .58, .60); d = smin(d, ellipsoid(q, (0, .50, .50), (.62, .88, .50)), .25); d = smin(d, ellipsoid(q, (0, 1.02, .52), (.72, .66, .54)), .20); return smax(d, -q[:, 2], .04)
        cr.add(n + "Foot", foot, p["felt"], tris=200, voxel=.075); sp = lambda x, y: M.spike(A(a[0] + x, a[1] + y, .30), A(a[0] + x * 1.55, a[1] + y * 1.05, .0), .13, 4)
        cr.add(n + "Foot", M.box((a[0], a[1] + .42, .17), (1.34, 1.90, .20), .05) + sum((sp(x, y) for x, y in ((-.62, 1.2), (.62, 1.2), (-.62, .1), (.62, .1))), None), p["iron"], crease=45, ball=False)


# ---------------------------------------------------------------- the flail
def flail(cr, p, st):
    cr.add("Weapon_Handle", M.lathe(BUTT, TIP, [(0, .16), (.04, .25), (.10, .25), (.13, .15), (.60, .17), (.80, .20), (.84, .27), (.97, .27), (1, .18)], 9), blend(p["wood"], p["iron"], lambda P, N, c: np.maximum(step(1.42, 1.50, (P - FIST[1].astype(F)) @ GRIP.astype(F)), step(-.72, -.80, (P - FIST[1].astype(F)) @ GRIP.astype(F)))), on="RightHand", crease=40)
    cr.add("Weapon_Handle", M.ball(TIP, .24, 7, 4), p["iron"], on="RightHand")
    for k in range(NL): a, b = LINKS[k], LINKS[k + 1]; cr.add("Chain%d" % (k + 1), M.link((a + b) / 2, b - a, A(1, 0, 0) if k % 2 else A(0, 1, 0), np.linalg.norm(b - a) / 2 + .05, .27, .125, nu=10, nv=4), p["iron"], crease=62, ball=False)
    c, r = BALL, RBALL; E = LINKS[-1]; q = lambda x, y, z: c + A(x, y, z) * r

    def paint(P, N, k):
        """The painted ball of the act: wedges of red and cream, a blue band, cracked like an old drum skin."""
        d = unit(P - c.astype(F)); X = np.stack([d @ TB[:, i].astype(F) for i in range(3)], 1); a = np.arctan2(X[:, 1], X[:, 0]); w = np.sin(a * 5); col = np.where((w > 0)[:, None], H("#a92f2c"), H("#dccfae")).astype(F); col = mix(col, H("#2b2b33"), step(.10, .03, np.abs(w)) * .7); col = mix(col, H("#2f4c78"), step(.24, .21, np.abs(X[:, 2]))); col = mix(col, H("#d8b45a"), step(.035, .02, np.abs(np.abs(X[:, 2]) - .23)))
        col = col * (.78 + .42 * fbm(P, 1.6, 3, 3))[:, None]; n = fbm(P, 1.9, 6, 4); col = mix(col, H("#4a3527"), step(.60, .63, n)); col = mix(col, H("#bcd3e2"), step(.52, .72, fbm(P, 1.3, 11, 3) + .16 * N[:, 2]) * .75); col = mix(col, H("#191419"), step(.945, .975, ridge(P, 1.0, 14, 2)) * .8); return mix(col, H("#e8f1f6"), .4 * k["edge"])
    TB = np.asarray(frame(unit(A(.55, .35, .75))), float); cr.add("Weapon_Ball", lambda P: sphere(P, c, r) + .03 * np.sin(fbm(P, .8, 2, 2) * 9), paint, on="Ball", tris=350, voxel=.07)
    cr.add("Ball", M.lathe(E + A(0, 0, .02), c + A(0, 0, .55), [(0, .12), (.10, .24), (.30, .30), (.36, .62), (.60, .74), (1, .60)], 9), p["iron"], crease=42, ball=False); cr.add("Ball", M.ball(E, .23, 7, 4), p["iron"], ball=False)
    ice = None; rnd = np.random.default_rng(17); D = [unit(d) for d in rnd.normal(size=(200, 3))]; keep = []
    for d in D:
        if d[2] < .45 and all(np.arccos(np.clip(d @ e, -1, 1)) > .62 for e in keep): keep.append(d)
    for i, d in enumerate(keep[:15]): L = rnd.uniform(.30, .66); t = unit(d + A(0, 0, -.15)); ice = M.shard(c + d * r * .80, c + d * r * .98 + t * L * (.6 if d[2] < -.7 else 1), rnd.uniform(.26, .42), 5, 60 + i) + ice
    cr.add("Weapon_BallIce", ice, p["ice"], on="Ball", crease=30); cr.rig.flail.spikes = ice.V - c


def make():
    rig = build_rig(); st, p = paints(); cr = Creature("The Bearkeeper", rig, st, asym="the flail with the painted ball is in his RIGHT hand; his LEFT hand holds the coat shut, and the tall drift of ice is on his LEFT shoulder", clips=make_clips(rig, dict(SH=SH, EL=EL, WR=WR, FIST=FIST, GRIP=GRIP)), hero=dict(clip="whirl", t=3.13, yaw=-26, pitch=4, attack="balldrop"))
    body(cr, p, st); lapels(cr, p, st); skirts(cr, p, st); head(cr, p, st); arms(cr, p, st); legs(cr, p, st); flail(cr, p, st); return cr
