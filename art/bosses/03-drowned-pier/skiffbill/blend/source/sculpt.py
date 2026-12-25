"""Skiffbill: a hunched pelican as big as a bus shelter.  Its own lower bill broke off long ago, so it wears a wrecked rowing boat instead, lashed on with mooring rope, and carries its catch of cold glass floats in it."""
from pierwork import *
from skiff import *
from rig import add_leg
from moves import make_clips

HIP = A(0, -.30, 3.40); NAPE, NECK, SKULL = A(0, 1.30, 8.10), A(0, 3.25, 8.85), A(0, 4.65, 7.05); WING = A(2.70, .50, 9.10); TAIL = A(0, -4.05, 4.45)
NECKP = [A(0, .60, 7.60), A(0, 1.90, 8.62), A(0, 3.25, 8.85), A(0, 4.30, 8.15), A(0, 4.72, 6.95)]


def build_rig():
    r = Rig("biped", 11.0); r.size = dict(head=1.6, H=11.0)
    r.add("Root", None, HIP, "Body", dict(x=(-125, 60), y=(-70, 70), z=(-50, 50)), r=.9)
    r.add("Nape", "Root", NAPE, limits=dict(x=(-110, 70), y=(-60, 60), z=(-50, 50)), r=1.0)
    r.add("Neck", "Nape", NECK, limits=dict(x=(-110, 95), y=(-60, 60), z=(-60, 60)), r=.85)
    r.add("Head", "Neck", SKULL, limits=dict(x=(-95, 110), y=(-60, 60), z=(-60, 60)), r=.75)
    r.add("Jaw", "Head", HINGE, limits=dict(x=(-85, 6), y=(-6, 6), z=(-6, 6)), r=.45); r.heads.append(dict(neck="Neck", head="Head", jaw="Jaw", lag=0.0, side=1))
    r.add("Painter", "Jaw", BOW_RING, limits=dict(x=(-80, 80), y=(-20, 20), z=(-70, 70)), r=.10, dangle=dict(stiff=.75, damp=.16, hang=.92, max=62, clear=False), open=True)
    r.add("Tail", "Root", TAIL, limits=dict(x=(-45, 45), y=(-30, 30), z=(-25, 25)), r=.5)
    for s, n in ((1, "Right"), (-1, "Left")): r.add(n + "Wing", "Root", WING * A(s, 1, 1), limits=dict(x=(-70, 70), y=(-60, 60), z=(-20, 110) if s > 0 else (-110, 20)), r=.75)
    for s, n in ((-1, "Left"), (1, "Right")): add_leg(r, n, "Root", (s * 1.28, -.20, 3.15), (s * 1.42, .42, 1.98), (s * 1.50, -.12, .66), (.62, .36, .30), 2.86, "Foot", "Thigh", "Shank", 0.0 if s < 0 else .5, limits=(dict(x=(-112, 112), y=(-60, 60), z=(-80, 80)), dict(x=(-132, 132), y=(-6, 6), z=(-6, 6)), dict(x=(-125, 125), y=(-60, 60), z=(-74, 74))), hinge=(1, 0, 0))
    return r


# ---------------------------------------------------------------- flesh
def body(P):
    d = ellipsoid(P, (0, -.75, 5.15), (2.40, 2.95, 2.70)); d = smin(d, ellipsoid(P, (0, -.35, 8.20), (3.05, 2.55, 2.55)), 1.3); d = smin(d, ellipsoid(P, (0, 1.25, 6.75), (2.20, 1.75, 2.25)), 1.0); return smin(d, capsule(P, (0, -2.5, 5.1), (0, -4.5, 4.15), 1.30, .55), 1.0)


def nape(P): return curve(P, NECKP[:3], [1.60, 1.36, 1.08])
def neck(P): return curve(P, NECKP[2:], [1.05, .95, .90])


def skull(P):
    q = sym(P); d = ellipsoid(P, (0, 4.70, 6.95), (1.02, 1.22, 1.00)); d = smin(d, ellipsoid(P, (0, 5.30, 6.32), (.98, 1.05, .80)), .45); d = smin(d, capsule(q, (.92, 5.15, 5.45), (.66, 4.55, 6.2), .44, .5), .35); d = smin(d, ellipsoid(q, (.98, 5.42, 6.22), (.34, .46, .30)), .22)
    d = sub(d, ellipsoid(q, (1.10, 5.58, 6.80), (.52, .50, .36)), .10); return smin(d, capsule(q, (.36, 6.28, 6.98), (1.16, 5.02, 7.52), .19, .33), .12)


def jawbone(P):
    q = sym(P); d = capsule(q, (.72, 5.22, 5.22), (1.42, 6.05, 4.78), .42, .34); d = smin(d, capsule(q, (1.42, 6.05, 4.78), (1.80, 7.55, 4.50), .33, .20), .2); return smin(d, ellipsoid(P, (0, 4.72, 4.75), (1.10, .50, .92)), .45)


def wing(P):
    d = ellipsoid(P, (2.92, .60, 9.22), (1.30, 1.95, 1.66), rot(14, 0, 0)); d = smin(d, ellipsoid(P, (3.30, 1.95, 8.72), (.90, .98, 1.05)), .5); d = smin(d, capsule(P, (3.36, 1.95, 8.6), (3.02, 1.55, 6.25), .84, .42), .5); return smin(d, ellipsoid(P, (2.72, -.45, 7.95), (.95, 2.15, 1.75)), .6)


def lie(f, y, z, x1=5.2, off=0.0):
    """The point on the right-hand surface of f that is seen from the side at (y, z)."""
    xs = np.linspace(x1, 0, 105, dtype=F); d = f(np.stack([xs, xs * 0 + F(y), xs * 0 + F(z)], 1)); i = np.nonzero(d < off)[0]; return A(xs[i[0]] if len(i) else 0, y, z)


def make():
    rig = build_rig(); st = style("pier", k=2.0, look=Look(ao=.66, cav=.50, edge=.36, top=.16, cool=(.80, .96, 1.10), relief=.60))
    cr = Creature("Skiffbill", rig, st, kind="boss", asym="the boat has a hole in its LEFT side and a broken oar stuck in the left rowlock; the net hangs over its left shoulder", clips=make_clips(rig), hero=dict(clip="boat_slam", t=2.52, yaw=-37, pitch=6, attack="boat_slam"))
    slate, ash, mud, ink = H("#4d5a63"), H("#b3b0a0"), H("#6a5b40"), "#20262a"

    def coat(P):
        up = P[:, 2] + .30 * (P[:, 1] * -1) + 1.1 * (fbm(P, .5, 3, 2) - .5) * 2; col = mix(ash, slate, step(8.3, 10.2, up)); return mix(col, mud, step(5.0, 2.7, P[:, 2] + 1.2 * (fbm(P, .8, 9, 3) - .5)) * .85).astype(F)
    fb = plumage(from_point((0, 2.0, 8.1), (0, -3.0, -2.6), 20), coat, ink, h=.62, L=1.45, seed=1); crust = st("skin", 3, base="#48524c", amount=.75)
    fn = plumage(along(NECKP, 11), lambda P: mix(ash, slate, step(8.2, 9.3, P[:, 2] - .55 * (P[:, 1] - 3.2))), ink, h=.42, L=.95, seed=4); rope = st("rope")

    cr.add("Body", body, crusted(fb, crust, lambda P: 1.0 - length((P - v(1.3, -.9, 10.2)) * v(.7, .7, 1)) * .8, seed=2, amp=.34), detail=1.5)
    cr.add("Nape", nape, fn, detail=1.0); cr.add("Neck", neck, fn, detail=1.0)
    bare = lit_by(scaly("#b4683f", "#54281f", "#e0a271", 4.4, 3, crack=.42, weed=.22, fold=.55), [((0, 7.2, 5.0), 2.6, .5)]); fh = plumage(from_point((0, 5.9, 7.6), (0, -1, -.35), 13), lambda P: mix(ash, slate, step(6.9, 7.9, P[:, 2])), ink, h=.34, L=.75, seed=7)
    cr.add("Head", skull, blend(fh, bare, lambda P, N, c: step(.10, -.10, .72 * (4.95 - P[:, 1]) + .35 * (P[:, 2] - 7.35) + .16 * np.sin(P[:, 2] * 9))), detail=1.7)
    cr.add("Head", bill(), lit_by(horn("#c08d42", "#2f2620", "#e8c988", "#9a5228", t0=5.0, t1=16.2, seed=2), [((0, 7.0, 4.2), 3.4, .7), ((0, 9.2, 4.2), 3.2, .6)]), crease=34)
    cr.add("Jaw", jawbone, bare, detail=.8)
    build_boat(cr, st, rope); lashing(cr, rope); painter(cr, st)
    e = sum((M.ball((s * .86, 5.52, 6.86), .30, 10, 6) for s in (1, -1)), None)
    def iris(P, N, c): q = sym(P) - v(.86, 5.52, 6.86); d = q @ unit(v(.80, .60, .02)) / .30; return mix(mix(H("#1238a0"), H("#3f9bff"), step(.35, .62, d)), H("#e6f2ff"), step(.80, .90, d))
    iris.lit = 1.0; cr.add("Glow_Eyes", e, iris, on="Head", crease=80)

    # ---- wings: a crusted shoulder, loose feathers, and boardwalk planks for flight feathers
    fw = plumage(from_point((2.6, 1.9, 10.6), (.2, -.8, -1), 17), lambda P: mix(slate * .92, ash * .8, step(9.6, 6.6, P[:, 2])), ink, h=.46, L=1.05, seed=11)
    woods = [st("wood", 20 + i, base=b, axis=(0, .6, 1), wet=w) for i, (b, w) in enumerate((("#6b5a49", .3), ("#4c4138", .5), ("#7a6952", .25), ("#574a3b", .5), ("#6f6353", .3), ("#463d35", .5), ("#64533f", .4)))]
    cr.pair("*Wing", wing, fw, detail=1.1)
    for i in range(7):
        th = np.radians(-(96 + 9.5 * i)); d = A(0, cs(th), sn(th)); a = A(3.62 - .10 * i, .95 - .16 * i, 8.35 - .10 * i); Lp = (4.35, 4.95, 5.45, 5.9, 6.2, 6.25, 5.7)[i]; b = a + d * Lp; b[0] = (3.12, 3.05, 2.92, 2.72, 2.45, 2.15, 1.85)[i]
        cr.pair("*Wing", M.plank(a, b, (.86, .92, .98, .98, .94, .88, .80)[i], .17, up=(1, 0, 0), split=.55, seed=40 + i), woods[i], crease=30)
    for row, (r0, L0, n, x0) in enumerate(((1.75, 1.75, 8, 3.84), (.75, 1.75, 7, 3.98))):
        for i in range(n):
            th = np.radians(-(90 + 66 * (i + .5 * (row)) / (n - 1))); d = A(-.10, cs(th), sn(th)); p = A(x0 - .075 * i, 1.05, 8.55) + A(0, cs(th), sn(th)) * r0; cr.pair("*Wing", quill(p, d, (1, 0, .12), L0 * (1 + .12 * sn(i * 2.4)), .40, seed=60 + 10 * row + i, bend=.10, thick=.13), plumage(lambda P, p=p.astype(F), d=nrm(d).astype(F): ((P - p) @ d, (P - p) @ unit(np.cross(d, v(1, 0, 0))) * 1.1), "#5b666c" if row else "#8f9088", ink, h=9, L=L0 * 1.15, seed=i), crease=40)

    # ---- legs
    ft = plumage(lambda P: (3.9 - P[:, 2], np.arctan2(P[:, 0] - 1.35, P[:, 1]) / 6.283 * 9), lambda P: mix(ash * .75, mud, step(3.0, 2.0, P[:, 2])), ink, h=.36, L=.8, seed=15); leg = scaly("#a8652f", "#33231b", "#d8985a", 2.2, 5)
    H_, K_, A_ = (rig.at("Right" + n) for n in ("Thigh", "Shank", "Foot"))
    cr.pair("*Thigh", lambda P: smin(capsule(P, H_ + v(0, 0, .15), K_ + v(0, 0, -.05), .98, .56), sphere(P, K_, .5), .1), ft, detail=.8); cr.pair("*Shank", lambda P: smin(capsule(P, K_, A_, .40, .30), sphere(P, A_ + v(0, -.10, .05), .36), .2) + .03 * np.sin(P[:, 2] * 16), leg, detail=.6)
    toes = [(-34, 2.05), (0, 2.45), (34, 2.05)]; o = A(A_[0], A_[1], 0); web = []
    for k, (a, L) in enumerate(toes):
        q = np.radians(a + 5); web.append(o + A(sn(q), cs(q), 0) * L * .93)
        if k < 2: q = np.radians(a + 22); web.append(o + A(sn(q), cs(q), 0) * 1.52)
    pts = [o + A(-.30, -.45, 0)] + web + [o + A(.34, -.45, 0)]; rings = [[p * A(1, 1, 0) + A(0, 0, z) for p in pts] for z in (.0, .10)]; cr.pair("*Foot", M.loft(rings), scaly("#8a4c2a", "#3a241c", "#c47f48", 1.6, 8), crease=30)
    for a, L in toes:
        q = np.radians(a + 5); d = A(sn(q), cs(q), 0); n = A(d[1], -d[0], 0); R = [[o + d * L * t - n * w, o + d * L * t + n * w, o + d * L * t + n * w * .7 + A(0, 0, h), o + d * L * t - n * w * .7 + A(0, 0, h)] for t, w, h in ((-.04, .22, .56), (.30, .19, .40), (.42, .22, .44), (.70, .15, .28), (.80, .18, .32), (1.0, .10, .16))]; cr.pair("*Foot", M.loft(R), leg, crease=36); cr.pair("*Foot", M.sweep([o + d * L * .96 + A(0, 0, .12), o + d * L * 1.06 + A(0, 0, .15), o + d * L * 1.17 + A(0, 0, .03)], [.09, .085, .015], 4), "claw", crease=40)
    cr.pair("*Foot", lambda P: smin(sphere(P, A_ + v(0, 0, -.08), .42), capsule(P, (A_[0], A_[1] - .2, .25), (A_[0], A_[1] - .75, .14), .26, .14), .2), leg, tris=110)

    # ---- tail: five short boards
    for i, x in enumerate((0, -.55, .55, -1.05, 1.05)):
        a = TAIL + A(x * .55, .5, .10 - .05 * i); b = TAIL + A(x * 1.45, -2.25 + .28 * abs(x), -.75 - .06 * i); cr.add("Tail", M.plank(a, b, .72, .17, up=(0, 0, 1), split=.35, seed=80 + i), woods[(i * 2) % 7], crease=30)
    cr.add("Tail", lambda P: ellipsoid(P, TAIL + v(0, .05, .05), (.85, .85, .55)), fb, detail=.5)
    loose_feathers(cr, rig, slate, ash, mud, ink); wreckage(cr, rig, st, rope); return cr


def loose_feathers(cr, rig, slate, ash, mud, ink):
    """Feathers that stand off the coat, so that the outline is ragged: a mane on the neck, a ruff, the breast, the edge of the shoulders."""
    def own(p, d, L, base, tip=None): p, d = np.asarray(p, F), np.asarray(nrm(d), F); s = unit(np.cross(d, v(.3, .1, 1) if abs(d[2]) < .8 else v(1, 0, 0))); return plumage(lambda P: ((P - p) @ d, (P - p) @ s), base, ink, tip, h=9, L=L * 1.15, sharp=2)
    def put(part, p, d, n, L, w, base, seed, tip=None, **k): m = quill(p, d, n, L, w, seed=seed, **k); cr.add(part, m, own(p, d, L, base, tip), crease=40)
    sl, sh, mu = "#56636c", "#a9a698", "#7a6a4c"; rnd = np.random.default_rng(4); up = A(0, 0, 1)
    for i, (y, z, x, L, a) in enumerate(((3.50, 9.84, .05, 1.75, 118), (3.05, 9.95, .42, 1.75, 132), (3.0, 9.92, -.46, 1.95, 128), (4.02, 9.55, .28, 1.35, 104), (4.05, 9.50, -.32, 1.25, 98))): t = np.radians(a); put("Neck", A(x, y, z - .16), A(x * .5, cs(t), sn(t)), A(0, sn(t), -cs(t)), L, .30, sl, i, "#c9c3ad", bend=.14, rise=.0, thick=.12)
    for i, (y, z, x, L, a) in enumerate(((2.35, 9.96, .0, 2.1, 134), (1.85, 9.95, .62, 1.9, 142), (1.80, 9.95, -.66, 2.0, 146), (1.2, 9.75, .05, 2.0, 140))): t = np.radians(a); put("Nape", A(x, y, z - .18), A(x * .4, cs(t), sn(t)), A(0, sn(t), -cs(t)), L, .34, sl, 10 + i, "#c9c3ad", bend=.14, rise=.0, thick=.13)
    for i in range(11):                                                                  # the breast: long rags that hang down to the thighs
        a = np.radians(-62 + 12.4 * i); z = (6.1, 4.9)[i % 2]; p = np.asarray(snap(body, (sn(a) * 2.6, cs(a) * 3.0 - .2, z)), float); n = normal(body, p); put("Body", p - n * .06, A(.1 * sn(a), .22, -1), n, 2.35 if i % 2 else 1.85, .42, sh if i % 2 == 0 else mu, 20 + i, "#3a3830", bend=.03, rise=.05, thick=.13)
    for i in range(9):                                                                   # over the rump
        a = np.radians(-64 + 16 * i); p = np.asarray(snap(body, (sn(a) * 2.4, -2.9 - .4 * cs(a), 7.1 - 1.6 * abs(sn(a)))), float); n = normal(body, p); put("Body", p - n * .06, A(.15 * sn(a), -.62, -.9), n, 1.6, .46, sl if i % 2 else sh, 40 + i, bend=.0, rise=.08, thick=.13)
    for i, (y, z, dy, dz, L) in enumerate(((1.6, 10.2, -.75, .25, 1.35), (.5, 10.62, -1, .10, 1.5), (-.55, 10.35, -1, -.25, 1.6), (-1.35, 9.4, -1, -.75, 1.6), (2.55, 8.0, -.25, -1, 1.5), (2.3, 6.9, -.2, -1, 1.5))):
        q = lie(wing, y, z - .25); q[0] = max(q[0], 2.6); n = normal(wing, np.asarray(snap(wing, q), float)); p = np.asarray(snap(wing, q), float); cr.pair("*Wing", quill(p - n * .06, A(.12, dy, dz), n, L, .42, seed=60 + i, bend=.04, thick=.14), own(p, A(.12, dy, dz), L, sl), crease=40)


def wreckage(cr, rig, st, rope):
    """What the sea has left on it: barnacles, a torn net with cork floats, kelp and mooring rope."""
    X = A(-1, 1, 1); crust = st("skin", 3, base="#48524c", amount=.8)
    # right shoulder: a crust as thick as a hand, which breaks off
    cap = lambda P: smax(onion(wing(P) - .13, .12), length((P - v(3.6, .55, 9.7)) * v(.9, .85, 1)) - 1.55 + .22 * np.sin(P[:, 1] * 4.1 + P[:, 0] * 3) + .16 * np.sin(P[:, 2] * 5.3), .06) - .05 * step(.45, .15, cells(P, 1.7, 3)[0])
    cr.add("Armor_RightCrust", cap, crust, on="RightWing", crease=45, detail=.7); m, p = barnacles(lambda P: wing(P) - .24, (2.4, -.6, 8.8), (4.6, 1.8, 11.2), 10, (.20, .36), seed=5, gap=.42, where=lambda P, N: P[:, 0] < 4.05); cr.add("Armor_RightCrust", m, p, crease=35)
    m, p = barnacles(body, (.2, -2.4, 9.4), (2.4, .6, 11), 6, (.18, .32), seed=8, gap=.4); cr.add("Body", m, p, crease=35)
    m, p = barnacles(lambda P: cyl(P, (0, 6.2, 5.6), (0, 12, 5.62), .5), (-.5, 6.2, 5.9), (.5, 7.6, 6.6), 4, (.13, .22), seed=2, gap=.28); cr.add("Head", m, p, crease=35)
    # left shoulder: net and corks, which tear off
    N_, R_ = 6, 5; g = {}
    for i in range(R_ + 1):
        for j in range(N_ + 1): y, z = -1.05 + .52 * (j + .5 * (i % 2)) - .05 * i, 10.25 - .60 * i + .10 * np.sin(j * 2.1); q = lie(wing, y, z, off=.10); q[0] = max(q[0], 2.9) - .04; g[i, j] = q * X
    cords = [[g[i, min(max(j + (s if i % 2 else 0), 0), N_)] for i in range(R_ + 1 - ((j + s) % 3 == 0))] for j in range(N_ + 1) for s in (-1, 0) if j or s == 0]
    for k, q in enumerate(cords): cr.add("Armor_LeftNet", ropemesh(q, .055, 3), twisted(q, "#8f8259", twist=4, seed=k), on="LeftWing", crease=60)
    q = [g[0, j] + A(0, 0, .06) for j in range(N_ + 1)]; cr.add("Armor_LeftNet", ropemesh(q, .10, 5), twisted(q, seed=3), crease=60)
    for k, j in enumerate((0, 2, 4, 6)): c = g[0, j] + A(-.10, 0, .10); cr.add("Armor_LeftNet", M.lathe(c - A(0, .24, 0), c + A(0, .24, 0), [(0, .13), (.2, .23), (.8, .23), (1, .13)], 7), ("tin", dict(base="#c2592b" if k % 2 else "#cdbd92", chip=.45, seed=k)), crease=40)
    kelp = st("cloth", 2, base="#333a1e", light="#525a2a"); k2 = st("cloth", 5, base="#443d1f", light="#6b6230")
    for i, (y, z, L, w) in enumerate(((-.7, 7.4, 2.5, .50), (.3, 7.3, 2.0, .42), (1.3, 7.6, 1.6, .36))): q = lie(wing, y, z, off=.10) * X; cr.add("Armor_LeftNet", ribbon(q, L, w, (-1, 0, .1), seed=3 + i, rows=5), k2 if i % 2 else kelp, crease=60)
    for i, (t, s, L, w) in enumerate(((.30, 1, 1.15, .34), (.37, 1, .85, .26), (.70, 1, 1.0, .30), (.16, -1, 1.0, .32))): cr.add("Jaw", ribbon(hull(t, 0, .16, s) + A(0, 0, .12), L, w, (s, 0, 0), seed=20 + i, rows=5, wave=.10), k2 if i % 2 else kelp, crease=60)
