"""Isinglass: a very old sturgeon, 22 studs from its shovel snout to the tip of its tail, that has learned to walk on its fins under the pier.  Copper sheathing from sunken hulls has grown on to its bony plates."""
from fish import *
from rig import add_leg
from moves import make_clips

GILL = A(1.12, 6.25, 3.02)
LEGS = dict(Front=(A(1.45, 3.90, 2.70), A(2.86, 3.72, 3.12), A(3.30, 3.60, 1.66)), Rear=(A(1.12, -3.30, 4.00), A(2.62, -3.52, 4.30), A(3.12, -3.75, 1.66)))
AHEAD, BEHIND = 1.10, 1.75                                                                  # how far the fan of a fin reaches along the floor from its wrist


def build_rig():
    r = Rig("multi", 12.0); r.size = dict(head=1.6, H=12.0); side = dict(x=(-45, 45), y=(-52, 52), z=(-45, 45))
    r.add("Root", None, (0, .30, 3.42), "Body", dict(x=(-60, 60), y=(-120, 120), z=(-60, 60)), r=1.0)
    r.add("Front", "Root", joint("Front"), limits=side, r=1.0); r.add("Head", "Front", joint("Head"), limits=dict(x=(-55, 60), y=(-52, 52), z=(-45, 45)), r=.9)
    r.add("Rear", "Root", joint("Rear"), limits=side, r=.9); r.add("Stalk", "Rear", joint("Stalk"), limits=dict(x=(-60, 60), y=(-60, 60), z=(-60, 60)), r=.7); r.add("Blade", "Stalk", joint("Blade"), limits=dict(x=(-60, 70), y=(-60, 60), z=(-100, 100)), r=.42)
    r.heads.append(dict(neck=None, head="Head", jaw=None, lag=0.0, side=1))
    for s, n in ((1, "Right"), (-1, "Left")): r.add(n + "Gill", "Head", GILL * A(s, 1, 1), limits=dict(x=(-12, 12), y=(-12, 12), z=(-6, 100) if s > 0 else (-100, 6)), r=.10, open=True)
    r.add("Barbels", "Head", (0, 9.05, 1.74), limits=dict(x=(-60, 112), y=(-20, 20), z=(-30, 30)), r=.08, open=True)
    wide_ = (dict(x=(-110, 110), y=(-85, 85), z=(-120, 120)), dict(x=(-110, 110), y=(-85, 85), z=(-140, 140)), dict(x=(-110, 110), y=(-85, 85), z=(-130, 130)))
    for end, ph in (("Front", 0.0), ("Rear", .5)):
        for s, n in ((-1, "Left"), (1, "Right")): h, k, a = (p * A(s, 1, 1) for p in LEGS[end]); add_leg(r, n + end, end, h, k, a, (.50, .34, .24), AHEAD, "Fin", "Arm", "Shin", (ph + (0 if s < 0 else .5)) % 1, limits=wide_)
    return r


# ---------------------------------------------------------------- flesh
def skull(P):
    q = sym(P); d = trunk_(P); d = smin(d, capsule(q, (.66, 8.20, 2.50), (1.12, 7.10, 2.86), .13, .25), .22); d = smin(d, ellipsoid(q, (1.02, 7.66, 2.40), (.26, .42, .30)), .14)      # brows and eye sockets
    d = smin(d, curve(P, [A(0, 10.55, 2.50), A(0, 9.60, 2.24), A(0, 8.80, 2.20), A(0, 7.9, 2.42)], [.09, .15, .19, .24]), .16); d = sub(d, ellipsoid(q, (1.60, 6.20, 2.28), (.44, .74, .66)), .07); return smin(d, ellipsoid(P, (0, 7.75, 1.52), (.55, .70, .30)), .2)


def lie(f, y, z, x1=5.0, off=0.0):
    """The point on the right-hand surface of f that is seen from the side at (y, z)."""
    xs = np.linspace(x1, 0, 201, dtype=F); d = f(np.stack([xs, xs * 0 + F(y), xs * 0 + F(z)], 1)); i = np.nonzero(d < off)[0]; return A(xs[i[0]] if len(i) else 0, y, z)


def ridge(y, ang, off=0.0):
    """A point on the skin at height y along the body, ang degrees round it (0 = its right flank, 90 = the back).  -> point, normal, backwards"""
    c, w, u, d = (at_(f, y) for f in (mid, wide, up_, down_)); q = A(cs(np.radians(ang)) * w, 0, sn(np.radians(ang)) * (u if ang > 0 else d)); p = np.asarray(snap(trunk_, A(0, y, c) + q), float); n = normal(trunk_, p); b = lambda t: A(cs(np.radians(ang)) * at_(wide, t), t, at_(mid, t) + sn(np.radians(ang)) * at_((up_ if ang > 0 else down_), t)); return p + n * off, np.asarray(n, float), nrm(b(y - .2) - b(y + .2))


def home(y): return "Head" if y > CUTS["Head"] else "Front" if y > CUTS["Front"] else "Body" if y > CUTS["Rear"] else "Rear" if y > CUTS["Stalk"] else "Stalk"


def fan(w, s=1, seed=0):
    """A fin that stands on the tips of its rays.  w: wrist.  -> mesh"""
    rnd = np.random.default_rng(seed); N = 11; G = []
    for u, dz, out in ((0, .10, .0), (.42, -.62, .26), (.80, -1.24, .52), (1.0, -1.58, .86)):
        row = []
        for j in range(N):
            v_ = 1 - 2 * j / (N - 1); L = AHEAD if v_ > 0 else BEHIND; tip = j % 2 == 0; y = .27 * v_ * (1 - u) + L * np.sign(v_) * abs(v_) ** .9 * u ** .8; z = w[2] + dz; x = w[0] + out + .16 * u * (1 - v_ * v_) + (.055 if tip else -.055) * (u > 0)
            if u == 1: z = .02 if tip else .30 + .12 * rnd.random(); x += .0 if tip else -.10; y *= 1 if tip else .93
            row.append((x, w[1] + y, z))
        G.append(row)
    m = M.sheet(G, .13); m.V[:, 2] = np.maximum(m.V[:, 2], 0); return m


def make():
    rig = build_rig(); st = style("pier", k=2.0, look=Look(ao=.66, cav=.50, edge=.36, top=.16, cool=(.80, .96, 1.10), relief=.60))
    cr = Creature("Isinglass", rig, st, kind="boss", asym="three rotten planks are nailed over its LEFT flank where the copper plates are gone; the frayed rope end hangs on the right of the tail", clips=make_clips(rig), hero=dict(clip="snout_drive", t=1.9, yaw=-38, pitch=5, attack="snout_drive"))
    lamps = [(tuple(A(s * 1.72, 6.2, 2.25)), 1.5, 1.0) for s in (1, -1)]; skin = hide(seed=2); lit = lit_by(skin, lamps)

    cr.add("Head", section(skull, None, "Head"), blend(lit, hide("#4c4843", "#8a7458", "#cbb894", 5, .35), lambda P, N, c: step(8.2, 9.8, P[:, 1])), detail=1.5, ball=False)
    for n, a, b, k in (("Front", "Head", "Front", 1.0), ("Body", "Front", "Rear", 1.0), ("Rear", "Rear", "Stalk", .9), ("Stalk", "Stalk", "Blade", .7)): cr.add(n, section(trunk_, a, b), skin, detail=k, ball=False)
    shields(cr); head_bits(cr, st, lamps); fins(cr, st); tail(cr, st); wreckage(cr, st); return cr


def shields(cr):
    """The saw edge down the back, the plates along both flanks and the small ones under them."""
    arm = dict(Head="Head", Front="Armor_FrontPlates", Body="Armor_MidPlates", Rear="Armor_RearPlates", Stalk="Stalk")
    ys = [6.75, 5.85, 4.75, 3.65, 2.72, 1.50, .32, -.82, -2.05, -3.15, -4.22, -5.42, -6.40, -7.22]
    for i, y in enumerate(ys):
        k = i / (len(ys) - 1); p, n, d = ridge(y, 90); n = nrm(n * A(0, 1, 1)); L, w, h = 1.32 + .30 * sn(k * 3.0), 1.02 - .42 * k ** 2, .42 + .98 * k ** .8; L *= .82 if i in (0, 12, 13) else 1; h *= (1, .84, 1.08, .94)[i % 4]; s = home(y); cr.add(arm[s], shield(p, d, n, L, w, h, hook=.16), copper(p, d, n, L, w, seed=i), on=s, crease=26)
    for s in (1, -1):
        X = A(s, 1, 1)
        for i, y in enumerate(np.arange(5.05, -7.2, -1.02)):
            if s < 0 and -1.4 < y < 2.1: continue
            if abs(y - 2.2) < .25 or abs(y + 1.6) < .25: continue
            p, n, d = ridge(y, 4); k = (5.05 - y) / 12.2; p, n, d = p * X, n * X, d * X; L, w, h = 1.12 - .22 * k, .80 - .36 * k, .30 - .06 * k; cr.add(home(y), shield(p, d, n, L, w, h, six=False), copper(p, d, n, L, w, seed=30 + i), crease=26)
        for i, y in enumerate((4.9, 3.0, 1.2, -.5, -2.6, -4.3)): p, n, d = ridge(y, -56); p, n, d = p * X, n * X, d * X; cr.add(home(y), shield(p, d, n, .95, .46, .16, six=False), copper(p, d, n, .95, .46, seed=60 + i), crease=26)


def head_bits(cr, st, lamps):
    # gill covers: one bony plate on each side, hinged along its upper edge
    c = A(1.45, 6.10, 2.25); e_ = lambda P: length(np.stack([(P[:, 1] - 6.12) / F(1.0) + .16 * (P[:, 2] - 2.25), (P[:, 2] - 2.24) / F(.92), P[:, 0] * 0], 1)) - 1; pc = copper(c, (0, -1, 0), (1, 0, .15), 2.3, 1.9, seed=77)
    cover = lambda P: smax(smax(onion(trunk_(P) - F(.17), F(.075)), e_(P) * F(.85), .05), F(.30) - P[:, 0], .02); cr.pair("*Gill", cover, lit_by(pc, lamps), detail=.9, crease=45)
    cr.pair("*Gill", M.rod(A(.86, 6.84, 2.99), A(1.42, 5.58, 3.05), .10, n=6), st("plate", 3), crease=40)
    for i, (y, z) in enumerate(((6.62, 2.0), (5.72, 2.1), (6.15, 2.42))): p = lie(cover, y, z); n = normal(cover, p); cr.pair("*Gill", M.ball(p, .085, 6, 4), st("plate", 4), crease=60)
    # gill slits
    ps = []
    for s in (1, -1):
        for k, y in enumerate((6.66, 6.34, 6.02, 5.72)):
            Q = [lie(skull, y + .30 * (t - .5) ** 2 * 4 * .55 - .10, 1.72 + 1.14 * t - .04 * k) for t in np.linspace(0, 1, 6)]; Q = [q * A(s, 1, 1) + np.asarray(normal(skull, q), float) * A(s, 1, 1) * .06 for q in Q]; ps.append(M.sweep(Q, [.03, .11, .14, .14, .11, .03], 6, ref=(0, 1, 0)))
    def cold(P, N, c): a = .5 + .5 * np.sin(P[:, 2] * 7 + P[:, 1] * 3); return mix(mix(H("#1238a0"), H("#3f9bff"), step(-.3, .5, np.abs(N[:, 0]) - .2)), H("#d8ebff"), step(.72, .98, np.abs(N[:, 0])) * (.55 + .4 * a))
    cold.lit = 1.0; cr.add("Weak_Gills", sum(ps, None), cold, on="Head", crease=80)
    e = [lie(skull, 7.72, 2.46) * A(s, 1, 1) - A(s * .05, 0, 0) for s in (1, -1)]
    def iris(P, N, c): q = sym(P) - np.asarray(e[0], F); return mix(mix(H("#1238a0"), H("#3f9bff"), step(.2, .6, q @ unit(v(.8, .5, .1)) / .19)), H("#e6f2ff"), step(.80, .92, q @ unit(v(.75, .55, .25)) / .19))
    iris.lit = 1.0; cr.add("Glow_Eyes", M.ball(e[0], .19, 9, 6) + M.ball(e[1], .19, 9, 6), iris, on="Head", crease=80)
    # the funnel mouth under the head, and four feelers in front of it
    a, b = A(0, 7.42, 1.52), A(0, 7.66, 1.12)
    def lips(P, N, c): r = np.sqrt(P[:, 0] ** 2 + (P[:, 1] - 7.60) ** 2 + .5 * (P[:, 2] - 1.18) ** 2); col = mix(H("#b98f78"), H("#6e4a40"), step(.4, .62, fbm(P, 3, 3, 3))); return mix(mix(col, H("#140d0f"), step(.26, .12, r)), H("#141010"), .5 * c["cav"])
    cr.add("Head", M.lathe(a, b, [(0, .34), (.55, .40), (.92, .50), (1.0, .44), (.82, .27), (.35, .12)], 10), lips, crease=50)
    for i, (x, y, L) in enumerate(((.28, 9.22, .68), (-.28, 9.22, .72), (.72, 8.96, .56), (-.72, 8.96, .52))):
        q = [A(x, y, 1.82), A(x * 1.10, y - .05, 1.82 - L * .30), A(x * 1.34, y + .02, 1.82 - L * .62), A(x * 1.62, y + .20, 1.82 - L * .88), A(x * 1.85, y + .46, 1.82 - L)]; cr.add("Barbels", M.sweep(q, [.075, .062, .05, .035, .012], 5), scaly("#5d4337", "#2a1d1a", "#8f6a54", 5, 9, crack=.4, weed=.2), crease=60)


def fins(cr, st):
    meat = scaly("#5d5143", "#2c2623", "#93805f", 3.6, 11, crack=.45, weed=.5, fold=.25)
    for end in ("Front", "Rear"):
        h, k, a = LEGS[end]; ax = nrm(k - h); out = nrm(np.cross(A(0, 1, 0), a - k)) * -1
        cr.pair("*" + end + "Arm", lambda P, h=h, k=k: smin(capsule(P, h - v(.15, 0, 0), k, .80, .50), ellipsoid(P, (h * .5 + k * .5) + v(0, -.30, -.10), (.80, .62, .42)), .3), meat, detail=.8)
        cr.pair("*" + end + "Shin", lambda P, k=k, a=a: smin(capsule(P, k, a, .47, .30), ellipsoid(P, (k * .55 + a * .45) + v(0, -.34, -.05), (.24, .50, np.linalg.norm(k - a) * .52)), .22), meat, detail=.8)
        p = k + A(.10, .02, .34); n = A(.32, .05, 1); cr.pair("*" + end + "Shin", shield(p, (.9, -.5, -.1), n, 1.18, .92, .42), copper(p, (.9, -.5, -.1), n, 1.18, .92, seed=90 + len(end)), crease=26)
        p = k * .42 + a * .58 + A(.34, .06, 0); n = A(1, .1, .15); cr.pair("*" + end + "Shin", shield(p, (0, -.1, -1), n, .92, .62, .24, six=False), copper(p, (0, -.1, -1), n, .92, .62, seed=95), crease=26)
        for i, (t, L) in enumerate(((.12, .92), (.42, 1.02), (.70, .82))): p = k * (1 - t) + a * t + A(0, -.18, 0); d_ = (.10, -1, -.42 - .2 * i); cr.pair("*" + end + "Shin", tine(p, d_, L, .27, .07, (1, 0, 0), .10), rays(p + A(0, .4, .3), d_, (0, .5, -1), 3, 40, reach=1.8, seed=i), crease=40)
        w = a; cr.pair("*" + end + "Fin", fan(w, seed=len(end)), rays(w + A(0, 0, .55), (.35, 0, -1), (0, 1, 0), 5, 62, reach=2.7, seed=len(end)), crease=24)
        cr.pair("*" + end + "Fin", M.sweep([w + A(0, .16, .12), w + A(.24, .50, -.60), w + A(.55, .86, -1.24), w + A(.86, 1.12, -1.55)], [.20, .17, .12, .06], 5), "claw", crease=40); cr.pair("*" + end + "Fin", lambda P, w=w: ellipsoid(P, w + v(.02, 0, .02), (.33, .42, .34)), meat, tris=110)


def tine(p, d, L, w, h, across, bend=0.0):
    """One hard ray that sticks out of the rim of a fin."""
    p, d, a = np.asarray(p, float), nrm(d), nrm(across); s = np.cross(d, a); R = []
    for t, k in ((0, 1), (.55, .75)): c = p + d * L * t + s * bend * t * t; R.append([c + s * w * k, c + a * h * k, c - s * w * k, c - a * h * k])
    return M.loft(R + [[p + d * L + s * bend]])


def tail(cr, st):
    web = rays((0, -5.9, 4.6), (0, -.62, .78), (0, .78, .62), 7, 26, ray="#43342b", web="#c08a45", reach=9.5, seed=5, blotch=.45); cr.add("Blade", blade(), web, crease=30)
    for i in range(10):
        k = .035 + .092 * i; p, t, s = blade_edge(k); L = 1.16 - .058 * i; h = (.62 - .035 * i) * (1, .82)[i % 2]; cr.add("Blade", shield(p - s * .06, t, s, L, .54 - .03 * i, h, hook=.2), copper(p, t, s, L, .5, seed=110 + i), crease=26)
    P = np.array(spline(SPINE, 6), float); T = np.gradient(P, axis=0)
    for i, (k, L) in enumerate(((.10, .95), (.19, 1.35), (.28, .80), (.36, 1.25), (.45, .70), (.53, 1.05), (.63, .60), (.72, .80))):
        j = int(k * (len(P) - 1)); t = nrm(T[j]); s = A(0, t[2], -t[1]); s = -s if s[1] > 0 else s; b = np.interp(k * 5, range(6), [q[1] for q in CHORD]); p = P[j] + s * (b - .36); d = s + t * (.95 + .1 * i); cr.add("Blade", tine(p, d, L + .3, .21, .06, (1, 0, 0), .16), web, crease=40)
    for i, (a, L) in enumerate(((-8, 2.05), (-24, 2.35), (-40, 2.0), (-57, 1.55), (-75, 1.15))):      # the short lower lobe
        d = A(0, -cs(np.radians(a)), sn(np.radians(a))); p = A(0, -7.55 + .10 * i, 6.05 - .11 * i); cr.add("Blade", tine(p, d, L, .34, .10, (1, 0, 0), .10), web, crease=40)
    cr.add("Blade", lambda P: smin(ellipsoid(P, joint("Blade"), (.50, .62, .66)), capsule(P, SPINE[0], SPINE[1], .50, .30), .2), hide(seed=2), detail=.6, ball=False)
    for i, (a, L) in enumerate(((-38, 1.15), (-50, 1.20), (-64, .95), (-80, .70))): d = A(0, -cs(np.radians(a)), sn(np.radians(a))); y = -5.75 - .16 * i; p = A(0, y, at_(mid, y) - at_(down_, y) + .22); cr.add("Stalk", tine(p, d, L, .26, .08, (1, 0, 0), .06), web, crease=40)      # a small fin under the tail


def girth(y, a, off, tilt=0.0):
    """A point `off` studs outside the skin, at the angle a round the body."""
    q = A(cs(a), 0, sn(a)); y = y + tilt * cs(a); c = A(0, y, at_(mid, y)); r = np.linspace(.1, 3, 291); d = trunk_((c + r[:, None] * q).astype(F)); return c + q * (r[np.nonzero(d < 0)[0][-1]] + off)


def wreckage(cr, st):
    """What the pier has left on it: planks nailed over a wound, a mooring rope round the tail, barnacles and kelp."""
    X = A(-1, 1, 1); woods = [st("wood", 20 + i, base=b, axis=(0, 1, 0), wet=w) for i, (b, w) in enumerate((("#7a6952", .3), ("#5d4c3d", .5), ("#6f5d46", .35)))]; nail = st("plate", 6)
    for i, (y0, y1, z, w, g) in enumerate(((1.95, -1.25, 3.98, .60, .10), (1.75, -1.40, 3.36, .66, -.06), (1.55, -1.05, 2.78, .58, .05))):
        a, b = (lie(trunk_, y, z + (.30 if y < 0 else -.12) + g * np.sign(y)) * X for y in (y0, y1)); m = lie(trunk_, (y0 + y1) / 2, z) * X; k = max(abs(m[0]) - (abs(a[0]) + abs(b[0])) / 2, 0) + .10; a, b = a - A(k, 0, 0), b - A(k, 0, 0); n = normal(trunk_, np.asarray(snap(trunk_, m), float)); cr.add("Armor_Planks", M.plank(a, b, w, .16, up=tuple(n), split=.5, seed=70 + i), woods[i], on="Body", crease=30)
        for t in (.12, .86): p = a + (b - a) * t + n * .08; cr.add("Armor_Planks", M.lathe(p - n * .05, p + n * .09, [(0, .10), (.6, .10), (1, .05)], 6), nail, crease=40)
    q = [girth(-5.86 - .30 * t / 3, 2 * pi * t + .4, .07, .12) for t in np.linspace(0, 3, 40)]; cr.add("Stalk", ropemesh(q, .105, 4), twisted(q, seed=3), crease=60)
    e = q[0]; r = [e, e + A(.18, .04, -.16), e + A(.30, .0, -.48), e + A(.30, -.10, -.82), e + A(.36, -.14, -1.08)]; cr.add("Stalk", M.sweep(r, [.10, .10, .095, .11, .05], 5), twisted(r, seed=5), crease=60)
    for i, (part, lo, hi, n, sz, wh) in enumerate((("Head", (-.9, 5.9, 2.9), (.9, 7.2, 3.7), 6, (.12, .22), None), ("Front", (.3, 2.6, 3.0), (1.9, 5.2, 4.6), 8, (.13, .28), None), ("Front", (-1.9, 3.4, 3.0), (-.4, 5.2, 4.4), 4, (.12, .22), None), ("Body", (.4, -1.0, 3.4), (1.9, 1.6, 5.0), 8, (.14, .30), None), ("Rear", (-1.6, -4.4, 3.9), (-.3, -2.2, 5.6), 5, (.12, .24), None))):
        clear = lambda P, N: (np.abs(P[:, 0]) > .42) & (np.abs(N[:, 0]) < .93); m, p = barnacles(skull if part == "Head" else trunk_, lo, hi, n, sz, seed=40 + i, gap=.36, where=clear); cr.add(part, m, p, crease=35)
    kelp = st("cloth", 2, base="#333a1e", light="#525a2a"); k2 = st("cloth", 5, base="#443d1f", light="#6b6230")
    for i, (y, a, s, L, w) in enumerate(((3.0, 22, -1, 1.6, .24), (.95, 16, 1, 1.75, .30), (.62, 12, 1, 1.25, .20), (-2.45, 20, 1, 1.95, .28), (-2.75, 14, 1, 1.35, .20), (-4.2, 14, -1, 1.7, .26))): p, n, d = ridge(y, a, .06); cr.add(home(y), ribbon(p * A(s, 1, 1), L, w, (s, 0, .1), seed=30 + i, rows=6, flare=.30, wave=.16), k2 if i % 2 else kelp, crease=60)
