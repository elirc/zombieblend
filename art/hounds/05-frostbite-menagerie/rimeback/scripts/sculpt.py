"""Rimeback: a frozen hound that leans into a wind that is no longer there.  Everything on it was blown straight back and froze that way, above all the long flat blades of ice on its shoulders and haunches."""
from kit import *
from icelib import *
import moves

WIND = (0, -1, -.10)                                    # the way everything was blown
R_ = lambda a: rot(*a)


# ---------------------------------------------------------------- the ice on its back
TOP = Blade((.22, .90, 4.74), (.40, -5.90, 5.26), .98, (.45, 0, .89), .22, seed=3)
SECOND = Blade((.50, 1.00, 4.26), (1.00, -4.60, 4.36), .96, (.70, 0, .72), .30, seed=5)
THIRD = Blade((.76, 1.05, 3.74), (1.40, -3.40, 3.62), .80, (.86, 0, .50), .20, seed=8)
SLIVER = Blade((.60, .70, 4.60), (.80, -2.20, 4.98), .42, (.75, 0, .66), .15, seed=14)
STUB = Blade((.50, 1.00, 4.26), (.70, -1.24, 4.30), .96, (.70, 0, .72), .30, seed=5, slant=.30, prof=[(0, .34, .34), (.30, .50, .46), (.62, .50, .47), (.80, .34, .46), (1, .10, .38)])
HAUNCH = [Blade((.22, -1.35, 3.50), (.38, -7.60, 3.58), .84, (.45, 0, .89), .20, seed=21), Blade((.46, -1.40, 3.12), (1.02, -6.40, 2.92), .82, (.75, 0, .66), .28, seed=24), Blade((.66, -1.45, 2.66), (1.36, -5.15, 2.30), .62, (.88, 0, .48), .18, seed=27)]


def skeleton():
    """Every leg slants backwards, as if it were pushing a cart; the head hangs low in front."""
    r = quadruped(shoulder=5.0, length=1.10, width=.72, leg=.66, hip=.92, neck=1.3, neck_up=-24, head=1.08, stance="dog", bulk=.92)
    for n in ("Left", "Right"): r.drop(n + "FrontUpper"); r.drop(n + "HindUpper")
    r.move("Root", at=(0, .35, 3.25)); r.move("Spine", at=(0, -.55, 3.25)); r.move("Neck", at=(0, 1.80, 3.50)); r.move("Head", at=(0, 3.45, 2.50)); r.move("Jaw", at=(0, 3.58, 2.28)); r.move("Tail", at=(0, -2.50, 3.35))
    for s, n in ((-1, "Left"), (1, "Right")):
        ph = 0.0 if s < 0 else .5
        add_leg(r, n + "Front", "Root", (s * .72, 1.45, 3.20), (s * .86, .48, 2.14), (s * .84, .58, .74), (.40, .31, .25), 1.0, "Paw", phase=(ph + .10) % 1, hinge=(1, 0, 0))
        add_leg(r, n + "Hind", "Spine", (s * .60, -1.72, 2.95), (s * .82, -1.62, 1.86), (s * .78, -3.10, 1.05), (.42, .29, .20), 1.0, "Paw", phase=ph, hinge=(1, 0, 0))
        r.add("Glow_%sShoulderRoot" % n, "Root", (s * .44, .52, 4.38), limits=dict(x=(-40, 20), y=(-30, 30), z=(-30, 30)), r=.26)
        r.add("Glow_%sHaunchRoot" % n, "Spine", (s * .40, -1.66, 3.28), limits=dict(x=(-40, 20), y=(-30, 30), z=(-30, 30)), r=.26)
    r.add("Lead", "Root", (0, .02, 1.90), limits=dict(x=(-70, 70), y=(-40, 40), z=(-20, 20)), r=.10); r.limit("Neck", x=(-50, 70)); return r


def make():
    rig = skeleton(); rig.layers = [moves.stillness]; st = style("frost")
    cr = Creature("Rimeback", rig, st, size="L", asym="the second ice blade on its RIGHT shoulder is snapped off short; the left one is whole", clips=moves.CLIPS, hero=dict(clip="bite", t=1.75, yaw=-46, pitch=10, warm=(1.0, .94, .86)))
    back = (0, -1, .15); up_ = (0, -.85, .50); down = ((0, -.45, -1), lambda P: step(1.25, 1.95, P[:, 1] + .30 * (3.2 - P[:, 2]))); fur = coat(back, crust=.52, turn=down); mane = coat(up_, crust=.46); legfur = coat((0, -.38, -1), crust=.55, low=(.25, 1.0)); o, u = rig.at("Head"), rig.size["head"]
    skin = lambda f, a=.08, s=0, fl=WIND, turn=None: lambda P: f(P) - ruffle(P, fl, a, seed=s, turn=turn)

    # ---- body: a wedge that is pushed forward, high at the withers, narrow behind
    def chest(P):
        q = sym(P); d = ellipsoid(P, (0, .62, 3.22), (.92, 1.62, 1.36), rot(-8, 0, 0)); d = smin(d, ellipsoid(P, (0, .92, 4.28), (.52, 1.15, .78), rot(-6, 0, 0)), .5); d = smin(d, ellipsoid(P, (0, 1.80, 2.80), (.50, .70, 1.02), rot(24, 0, 0)), .4)
        d = smin(d, ellipsoid(q, (.68, 1.32, 3.30), (.36, .62, .98), rot(-28, 0, 0)), .2); return smin(d, capsule(P, (0, .1, 3.2), (0, -.75, 3.22), .82, .70), .4)

    def hips(P):
        q = sym(P); d = capsule(P, (0, -.5, 3.24), (0, -1.85, 3.02), .70, .66); d = smin(d, ellipsoid(P, (0, -1.80, 3.10), (.64, .92, .66)), .35); return smin(d, ellipsoid(q, (.58, -1.75, 2.75), (.38, .70, .86), rot(8, 0, 0)), .2)
    a, b = rig.at("Neck"), rig.at("Head")
    def neck(P): return smin(curve(P, [a + v(0, -.35, .10), a + v(0, .55, -.14), b + v(0, .10, .02)], [.74, .56, .44], 4), ellipsoid(P, (a + b) / 2 + v(0, -.15, -.25), (.36, .85, .42), rot(-30, 0, 0)), .3)
    cr.add("Chest", skin(chest, .065, 0, back, down), fur); cr.add("Hips", skin(hips, .065, 0, back), coat(back, crust=.52)); cr.add("Neck", skin(neck, .055, 0, up_), mane)

    # ---- frozen hair
    FL = (0, -1, -.06); T = {n: Tufts() for n in ("Chest", "Hips", "Neck", "Head", "FrontUpper", "HindUpper", "HindLower", "FrontLower", "Tail")}; rnd = np.random.default_rng(4)
    n_, m_ = b - a, None
    for t, k in ((.05, 5), (.38, 5), (.70, 4)):                                             # mane: rings round the neck, open at the throat
        for ang in np.linspace(-115, 115, k): c = a + n_ * t; T["Neck"].crowd(neck, c + v(math.sin(math.radians(ang)) * .8, 0, math.cos(math.radians(ang)) * .8), FL, 1.10, .25, seed=int(ang * 7 + t * 100) % 997, lift=.13)
    for y in (2.35, 1.6, .8, 0.0, -.7): T["Chest"].crowd(chest, [(0, y, .8)], (0, -1, -.35), .85, .20, seed=int(y * 10) + 50, lift=.05)              # keel
    for y, z in ((2.3, 2.2), (2.2, 3.0), (1.3, 1.9), (.3, 2.1), (.4, 2.9), (-.4, 2.6)):
        for s in (-1, 1): T["Chest"].crowd(chest, [(s * 1.4, y, z + s * .1)], FL, .85, .19, seed=int(y * 31 + z * 7 + s) % 997, lift=.10)
    for y, z in ((-1.1, 2.6), (-2.3, 3.2), (-2.3, 2.5), (-1.4, 3.6)):
        for s in (-1, 1): T["Hips"].crowd(hips, [(s * 1.4, y, z + s * .08)], FL, .85, .19, seed=int(y * 31 + z * 7 + s) % 997, lift=.10)
    legs = {p: shapes.dog_leg(rig, "Right" + p, 1.0, 1.1) for p in ("FrontUpper", "FrontLower", "HindUpper", "HindLower")}
    at = lambda j: rig.at("Right" + j)
    T["FrontUpper"].crowd(legs["FrontUpper"], [at("FrontLower") + v(.0, -.5, .35), at("FrontLower") + v(.35, -.3, .55), at("FrontLower") + v(-.2, -.5, .05)], (0, -1, -.05), .80, .18, seed=5, lift=.05)
    T["FrontLower"].crowd(legs["FrontLower"], [at("FrontPaw") + v(0, -.4, .45), at("FrontPaw") + v(.1, -.4, .85)], (0, -1, -.05), .55, .14, seed=6, lift=.05)
    T["HindUpper"].crowd(legs["HindUpper"], [at("HindLower") + v(.1, -.6, .75), at("HindLower") + v(.3, -.4, .45), at("HindLower") + v(-.1, -.6, .30)], (0, -1, -.05), .85, .18, seed=7, lift=.05)
    T["HindLower"].crowd(legs["HindLower"], [at("HindPaw") + v(0, -.2, .35), at("HindPaw") + v(.1, .2, .65)], (0, -1, .10), .55, .13, seed=8, lift=.05)
    for part in legs: cr.pair("*" + part, skin(legs[part], .05, 4, (0, -.38, -1)), legfur); cr.pair("*" + part, T[part].mesh(), tuft_paint(T[part], seed=3))
    for k, kw in (("Front", dict(w=.50, long=1.02, r=.25)), ("Hind", dict(w=.43, long=.92, r=.21, toe=.155, back=.02))):
        q = at(k + "Paw"); f, cl = snow_paw((q[0], q[1], 0), float(q[2]), **kw); cr.pair("*%sPaw" % k, lambda P, f=skin(f, .02, 5, (0, .3, -1)): smax(f(P), .016 - P[:, 2], .01), legfur); cr.pair("*%sPaw" % k, cl, icicle_ice("#6f9fc0", "#dcecf5", "#24435f"))
    e = rig.at("Tail"); tail = lambda P: curve(P, [e + v(0, .2, 0), e + v(0, -.5, .02), e + v(0, -1.0, -.02)], [.24, .24, .12], 3); cr.add("Tail", tail, fur, detail=.5)
    for i in range(7): g = i / 7 * 6.28; T["Tail"].add(e + v(math.cos(g) * .12, -.15 - .13 * i, math.sin(g) * .12), (math.cos(g) * .10, -1, math.sin(g) * .10), (math.cos(g), 0, math.sin(g)), 1.35 - .05 * i, .15, .03)
    for n in ("Chest", "Hips", "Neck", "Tail"): cr.add(n, T[n].mesh(), tuft_paint(T[n], seed=2))

    # ---- head: a long, flat wedge, squinting, with everything pressed back
    def head(P):
        p = (P - o) / F(u); q = sym(p); t = np.clip((p[:, 1] - .42) / .90, 0, 1); d = ellipsoid(p, (0, .20, .17), (.41, .54, .37)); d = smin(d, ellipsoid(q, (.27, .28, -.02), (.19, .34, .26)), .12)
        w, h, z0 = .300 - .110 * t, .250 - .085 * t, .015 - .040 * t; e = np.stack([np.abs(p[:, 0]) - (w - .08), np.abs(p[:, 2] - z0) - (h - .08)], 1); m = length(np.maximum(e, 0)) + np.minimum(e.max(1), 0) - .08; m = smax(m * .9, np.maximum(p[:, 1] - 1.30, .10 - p[:, 1]), .07); d = smin(d, m, .10)
        d = smin(d, ellipsoid(q, (.20, .60, .300), (.19, .27, .080), rot(-16, -30, 12)), .035); d = smin(d, box(p, (0, .72, .235), (.045, .34, .04), .03, rot(-12, 0, 0)), .07)                                      # hard brows, pulled down
        d = sub(d, ellipsoid(q, (.285, .70, .195), (.11, .16, .075), rot(-14, 0, 14)), .02); d = smin(d, ellipsoid(p, (0, 1.325, .085), (.120, .085, .085)), .025); d = sub(d, sphere(q, (.062, 1.395, .070), .032), .015)
        d = d - .014 * np.sin(p[:, 1] * 36 + 5 * np.abs(p[:, 0])) * step(.72, .90, p[:, 1]) * step(1.22, 1.08, p[:, 1]) * step(.02, .12, p[:, 2]); lip = -.165 - .030 * t + .040 * np.sin(p[:, 1] * 10.5 - 1.2) * step(.5, .8, p[:, 1]); return smax(d, lip - p[:, 2], .03) * F(u)
    nose = lambda P: length((P - o) / F(u) - v(0, 1.36, .085)); face0 = coat((0, -1, .10), crust=.70, wind=(0, .62, .78), seed=4)
    def face(P, N, c):
        col = face0(P, N, c); q = (sym(P - o.astype(F)) / F(u) - v(.27, .66, .20)) / v(.20, .34, .17); m = step(1.15, .55, length(q) + .5 * (fbm(P, 3.0, 31, 2) - .5)); col = mix(col, hx("#1f2436"), m * .88); return mix(col, mix(fillcol(P, "#11131f"), hexrgb("#5d6f8d")[None], .7 * c["edge"]), step(.150, .118, nose(P)))
    cr.add("Head", skin(head, .020, 4, (0, -1, .10)), face, detail=2.4)
    for s in (-1, 1):                                                                        # ears: hollow leaves, blown back, one of them torn
        r0 = o + v(s * .27, .10, .34) * u; d = unit(v(s * .30, -.52, .80)); open_ = v(s * .62, .70, .36); torn = s < 0; prof = [(0, .20, .12), (.28, .255, .17), (.60, .19 if not torn else .21, .11), (.68, .165 if not torn else .10, .09), (1, .012, .01)]; m = ear_leaf(r0, d, open_, 1.12 * u, [(t, w * u, q * u) for t, w, q in prof]); cr.add("Head", m, ear_paint(r0, d, open_, 1.12 * u, face0))
    for s in (-1, 1): T["Head"].crowd(head, [o + v(s * .60, .22, -.10) * u, o + v(s * .58, .04, .14) * u, o + v(s * .46, .10, -.30) * u, o + v(s * .56, .38, -.20) * u, o + v(s * .50, -.12, -.12) * u], (s * .22, -1, -.12), .86, .19, seed=9 + s, lift=.14)
    cr.add("Head", T["Head"].mesh(), tuft_paint(T["Head"], seed=2)); teeth = icicle_ice()
    j = (rig.at("Jaw") - o) / u

    def jaw(P):
        p = (P - o) / F(u); t = np.clip((p[:, 1] - j[1]) / 1.10, 0, 1); w, z1 = .250 - .085 * t, -.195 - .030 * t; hh = .175 - .085 * t ** .7; e = np.stack([np.abs(p[:, 0]) - (w - .06), np.abs(p[:, 2] - (z1 - hh)) - (hh - .05)], 1); d = length(np.maximum(e, 0)) + np.minimum(e.max(1), 0) - .055; d = smax(d * .9, np.maximum(p[:, 1] - 1.20, -.02 - p[:, 1]), .06); q = sym(p); d = smin(d, ellipsoid(q, (.19, .22, -.34), (.11, .26, .17), rot(-10, 0, 6)), .06); return smin(d, ellipsoid(p, (0, 1.05, -.335), (.14, .15, .115)), .06) * F(u)
    T["Jaw"] = Tufts().crowd(jaw, [o + v(0, .95, -.6) * u, o + v(.10, .62, -.6) * u, o + v(-.10, .62, -.6) * u, o + v(0, .34, -.6) * u], (0, -1, -.45), .70, .15, seed=3, lift=.05)
    cr.add("Jaw", skin(jaw, .018, 4, (0, -1, .10)), face0, detail=1.2); cr.add("Jaw", T["Jaw"].mesh(), tuft_paint(T["Jaw"], seed=2))
    up, lo_ = [], []
    for s in (-1, 1):
        for i in range(5): y = .60 + .150 * i; w = .300 - .110 * (y - .42) / .90 - .035; L = (.10, .15, .12, .34, .13)[i]; up.append((o + v(s * w, y, -.10) * u, o + v(s * w * 1.03, y - .055, -.17 - L) * u, .040 * u * (1.4 if i == 3 else 1), .034 * u))
        for i in range(4): y = .66 + .150 * i; w = .250 - .090 * (y - j[1]) / 1.10 - .03; L = (.10, .12, .14, .25)[i]; lo_.append((o + v(s * w, y, -.28) * u, o + v(s * w, y - .03, -.18 + L) * u, .036 * u * (1.4 if i == 3 else 1), .030 * u))
    cr.add("Head", mesh.teeth(up), teeth); cr.add("Jaw", mesh.teeth(lo_), teeth)
    eye = [o + v(s * .278, .715, .190) * u for s in (-1, 1)]; cr.add("Glow_Eyes", sum((mesh.ball(p, (.075 * u, .130 * u, .060 * u), 8, 5, rot(-24, -14 * s, 0)) for p, s in zip(eye, (-1, 1))), None), lambda P, N, c: None, on="Head")
    L_, R2 = orb(eye[0] + v(-.05, .05, 0), (-.7, .7, 0), .20), orb(eye[1] + v(.05, .05, 0), (.7, .7, 0), .20); ep = lambda P, N, c: np.where(P[:, :1] < 0, L_(P, N, c), R2(P, N, c)); ep.lit = 1.0; cr.pieces["Glow_Eyes"].groups[0].layers = [(None, ep)]

    # ---- ice: three long blades and a sliver on each shoulder, three on each haunch.  One on the right has snapped off.
    for part, a_, b_, r_ in (("Glow_*ShoulderRoot", (.40, 1.05, 4.30), (.52, -1.15, 4.66), .27), ("Glow_*HaunchRoot", (.36, -1.20, 3.20), (.52, -2.95, 3.32), .25)): cr.pair(part, mesh.lathe(a_, b_, [(0, r_ * .55), (.26, r_), (.62, r_ * .80), (1, 0)], 5), glow_ice(seed=4), weak=True, note="the violet root of the ice, bare once the blades have broken off")      # violet light in the roots of the ice; it stays when the blades break off
    crust = sheet_ice(seed=5); plates = lambda Q: [slab(poly(k, r, s, 1.0), t, c, n, (0, -1, .1)) for c, n, r, k, s, t in Q]
    P1 = plates((((.48, 1.02, 4.70), (.75, .30, .70), .56, 6, 1, .22), ((.88, 1.12, 4.06), (1, .30, .35), .60, 6, 2, .22), ((.98, 1.46, 3.40), (1, .50, .05), .54, 5, 3, .20), ((.76, .28, 4.34), (.85, -.1, .6), .42, 5, 4, .18)))
    P2 = plates((((.44, -1.25, 3.50), (.6, .35, .8), .46, 6, 5, .20), ((.76, -1.32, 2.96), (1, .35, .35), .50, 6, 6, .20)))
    for n, B in (("Left", [TOP, SECOND, THIRD, SLIVER]), ("Right", [TOP, STUB, THIRD, SLIVER])):
        side = (lambda m: m) if n == "Right" else (lambda m: m.flip()); fx = (lambda p: p) if n == "Right" else (lambda p: lambda P, N, c: p(P * np.array([-1, 1, 1], F), N * np.array([-1, 1, 1], F), c)); q = "Armor_%sShoulderIce" % n
        cr.add(q, side(sum((b_.mesh() for b_ in B), None)), fx(blade_paint(B, seed=1)), on="Glow_%sShoulderRoot" % n)
        for m in P1: cr.add(q, side(m), crust)
    cr.pair("Armor_*HaunchIce", sum((q.mesh() for q in HAUNCH), None), blade_paint(HAUNCH, seed=2), on="Glow_*HaunchRoot")
    for m in P2: cr.pair("Armor_*HaunchIce", m, crust, on="Glow_*HaunchRoot")

    # ---- the last of the menagerie: an iron girth, and a lead that froze while it was still flying in the wind
    iron = rust(seed=3); g, _ = band(lambda P: chest(P), (0, .02, 3.15), (0, 1, .06), 1.5, 14, .13, .06, .03); cr.add("Chest", g, iron)
    ring = v(0, .02, 1.78); pts = spline([(0, -.18, 1.62), (-.04, -1.2, 1.38), (-.10, -2.45, 1.46)], 3); cr.add("Lead", mesh.box(v(0, .02, 1.95), (.16, .24, .34), .03) + mesh.ring(ring, .17, .05, (1, 0, 0), 8, 4), iron, ball=False); cr.add("Lead", mesh.chain_links(pts, .29, .17, .060, nu=6, nv=3), iron)
    return cr.fill()
