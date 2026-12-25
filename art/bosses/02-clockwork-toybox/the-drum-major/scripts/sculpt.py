"""The Drum Major: a tin soldier whose chest is a bass drum.  The drumskin has burst and its clockwork heart shines through; he marches on one boot and one cotton reel and beats time with two mauls."""
from kit import *
from toylib import *
import moves

DC, DR = v(0, .10, 6.80), 2.42                                                           # middle and radius of the drum
PIT = 8.0; A = v(0, np.cos(np.radians(PIT)), np.sin(np.radians(PIT))); U = v(0, -np.sin(np.radians(PIT)), np.cos(np.radians(PIT)))      # it leans back a little: chest out
FRONT, BACK = 1.72, -1.45
at = lambda a, r, h: DC + A * F(h) + (v(1, 0, 0) * F(np.cos(a)) + U * F(np.sin(a))) * F(r)
STICK = unit(v(-.10, .80, -.60)); GRIP = v(0, .14, -.56)
SKIN = "#e8c69e"; NAVY = "#24405a"


def drumwise(P):
    """Angle, radius and depth of points on the drum."""
    q = P - DC; h = q @ A; x, z = q[:, 0], q @ U; return np.arctan2(z, x), np.hypot(x, z), h


def skeleton():
    g = Rig("biped", 13.6); H = g.H
    g.size = dict(height=H, legs=.33, foot=1.0, stance=1.0, hip_z=4.25, head=.9, torso=(4.9, 9.0), shoulders=2.35, bulk=1.0, hunch=0, H=H)
    g.add("Root", None, (0, -.05, 4.55), "LowerTorso", dict(x=(-110, 110), y=(-180, 180), z=(-60, 60)), r=.9)
    g.add("Waist", "Root", (0, 0, 4.95), "UpperTorso", dict(x=(-62, 50), y=(-70, 70), z=(-30, 30)), r=.85)
    g.add("Neck", "Waist", (0, .12, 9.72), "Head", dict(x=(-60, 65), y=(-80, 80), z=(-45, 45)), r=.50); g.add("Jaw", "Neck", (0, .30, 10.42), limits=dict(x=(-42, 8), y=(-6, 6), z=(-6, 6)), r=.24); g.heads.append(dict(neck=None, head="Neck", jaw="Jaw", lag=0.0, side=1))
    for s in (-1, 1): add_arm(g, s, "Waist", (s * 2.42, .0, 8.72), (s * 3.12, -.34, 6.98), (s * 3.34, .22, 5.36), (.54, .44, .38))
    for n in ("Right", "Left"): g.limit(n + "UpperArm", x=(-110, 215), y=(-120, 120)).limit(n + "LowerArm", x=(-8, 145), y=(-80, 80)).limit(n + "Hand", x=(-100, 100), y=(-75, 75), z=(-85, 85))
    for s, n in ((-1, "Left"), (1, "Right")):
        add_leg(g, n, "Root", (s * .92, -.05, 4.25), (s * 1.06, .14, 2.62), (s * 1.16, -.08, .92), (.52, .42, .36), 1.50 if s > 0 else .98, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5, hinge=(1, 0, 0)); g.limit(n + "UpperLeg", x=(-88, 118)).limit(n + "LowerLeg", x=(-140, 20))
    g.add("Hat", "Neck", (0, .05, 11.30), "Shako", dict(x=(-30, 30), y=(-20, 20), z=(-30, 30)), r=.50)
    g.add("Plume", "Hat", (-1.12, .18, 11.72), limits=dict(x=(-50, 50), y=(-20, 20), z=(-45, 45)), r=.22, dangle=dict(stiff=1.8, damp=.20, hang=0, max=24, gain=1.0))
    for s, n in ((1, "TailR"), (-1, "TailL")): g.add(n, "Root", (s * .62, -.92, 4.75), limits=dict(x=(-80, 60), y=(-10, 10), z=(-20, 20)), r=.24, dangle=dict(stiff=1.2, damp=.25, hang=.3, max=36, gain=1.0))
    return g


def drum(cr):
    P = "UpperTorso"; n = 24
    def shell_pat(P_, N):
        a, r, h = drumwise(P_); saw = np.abs(((a / (2 * np.pi) * 12) % 1) - .5) * 2; col = flat(P_, NAVY); col = np.where((h > .62 + .62 * saw)[:, None], H("#d2c29a"), col); col = np.where((h < -.42 - .62 * saw)[:, None], H("#d2c29a"), col); return np.where(((np.abs(h - .12) < .09))[:, None], H("#b98f3a"), col)
    cr.add(P, revolve([(BACK, 2.22), (BACK, DR), (FRONT - .12, DR), (FRONT - .12, 2.22)], n, at), enamel(NAVY, shell_pat, chip=.40, crackle=.3, seed=3), crease=30)
    candy = lambda P_, N: (lambda q: np.where(((q[0] / (2 * np.pi) * 24 + q[2] * .9) % 2 < 1)[:, None], H(RED), H("#dccda6")))(drumwise(P_)); hoop = lambda h0, h1: revolve([(h0, DR - .05), (h0, DR + .24), (h0 + .07, DR + .31), (h1 - .07, DR + .31), (h1, DR + .24), (h1, DR - .05)], n, at)
    cr.add("Hoops", hoop(FRONT - .30, FRONT + .14) + hoop(BACK - .12, BACK + .30), enamel(RED, candy, chip=.42, seed=4), crease=30, on=P)
    k = 12; hooks = [2 * np.pi * (i + .5) / k for i in range(k)]; mid = [2 * np.pi * i / k for i in range(k)]; r = DR + .10
    cr.add(P, sum((mesh.rod(at(a, r, FRONT - .25), at(b, r, BACK + .25), .070, n=4) for i, a in enumerate(hooks) for b in (mid[i], mid[i] + 2 * np.pi / k)), None), ("rope", dict(base="#cdb98a", twist=3)))
    cr.add(P, sum((mesh.box(at(a, r, -.55), (.30, .26, .42), ch=0, R=frame(A, at(a, 1, 0) - DC), taper=.7) for a in mid), None), enamel("#5a3a22", chip=.2, seed=5))
    cr.add("Hoops", sum((mesh.box(at(a, DR + .27, FRONT - .02), (.26, .16, .46), ch=.04, R=frame(A, at(a, 1, 0) - DC)) for a in hooks), None), brass(5), on=P)
    # back skin with a printed candy swirl, and the dark inside
    disc = lambda h, R_, t, m=n: mesh.rod(DC + A * F(h), DC + A * F(h + t), R_, n=m)
    def back_pat(P_, N):
        a, r, h = drumwise(P_); w = (a / (2 * np.pi) * 7 + .95 * r) % 1; col = np.where((w < .46)[:, None], H(RED), H("#cdbb8e")); col = np.where(((w > .66) & (w < .78))[:, None], H("#b98f3a"), col); col = np.where((r < .34)[:, None], H(NAVY), col)
        rim = r > 1.86; dia = np.abs(((a / (2 * np.pi) * 18) % 1) - .5) * .80 + np.abs(r - 2.12) < .17; return np.where(rim[:, None], np.where(dia[:, None], H("#cdbb8e"), H(NAVY)), col)
    cr.add(P, disc(BACK - .02, DR, .12), enamel(CREAM, back_pat, chip=.12, crackle=.6, seed=6, bare="#5a4a36", under="#e9dcb8")); teal = lambda P_, N, c: mix(flat(P_, "#0c1a1f"), H("#1d8f8c"), np.clip(1.2 - drumwise(P_)[1] / 1.9, 0, 1) ** 1.5 * .9)
    cr.add(P, disc(BACK + .16, 2.30, .06, 16), teal)
    # the works: a brass wheel round the glowing heart, held by three arms
    cr.add(P, mesh.plate(mesh.gear(16, 1.55, 1.34), .16).at(DC + A * F(-.35), np.stack([v(1, 0, 0), A, U], 1)) + sum((mesh.rod(at(a, .7, -.30), at(a, 2.28, -.30), .13, n=5) for a in np.radians((90, 210, 330))), None), brass(7, .25)); cr.add(P, mesh.plate(mesh.gear(9, .62, .46), .14).at(at(np.radians(200), 1.72, .10), np.stack([v(1, 0, 0), A, U], 1)) + mesh.plate(mesh.gear(8, .52, .38), .14).at(at(np.radians(335), 1.78, .0), np.stack([v(1, 0, 0), A, U], 1)), steel(seed=8))
    cr.add("Weak_DrumHeart", mesh.ball(DC + A * F(.25), (.98, .62, .98), 14, 8, np.stack([v(1, 0, 0), A, U], 1)), "glow", on=P, note="the clockwork heart behind the burst drumskin")
    cr.add(P, mesh.ring(DC + A * F(.25), 1.03, .10, axis=A, n=14, m=4) + mesh.ring(DC + A * F(.25), .98, .07, axis=(1, 0, 0), n=14, m=4, squash=.70), brass(9))


def drumskin(cr):
    """The front skin, burst open from the inside.  It breaks off."""
    n = 32; rnd = np.random.default_rng(5); c = v(-.28, 0, 0) - U * F(.18); rad = np.array([(1.62 if i % 4 == 0 else 1.05 if i % 4 == 2 else 1.26) * rnd.uniform(.88, 1.10) for i in range(n)])
    def skin(P_, N):
        a, r, h = drumwise(P_); w = (a / (2 * np.pi) * 16) % 1; col = flat(P_, "#d9c79c"); col = np.where(((r > 1.98) & (r < 2.16))[:, None], H(RED), col); return np.where(((r > 1.60 + .26 * np.abs(w - .5) * 2) & (r < 1.90))[:, None], H(NAVY), col)
    # ragged edge drawn round its own middle, so work with real points instead of radii
    V = []
    for i in range(n):
        a = 2 * np.pi * i / n; d = v(1, 0, 0) * F(np.cos(a)) + U * F(np.sin(a)); e = c + d * F(rad[i]); f = min(1, 2.15 / float(np.linalg.norm(e))); V += [at(a, DR - .02, FRONT - .06), at(a, DR - .02, FRONT + .03), DC + A * F(FRONT + .03) + e * F(f), DC + A * F(FRONT - .06) + e * F(f)]
    T = []
    for i in range(n):
        for k in range(4): p, q, r_, s = i * 4 + k, ((i + 1) % n) * 4 + k, ((i + 1) % n) * 4 + (k + 1) % 4, i * 4 + (k + 1) % 4; T += [(p, q, r_), (p, r_, s)]
    base = enamel(CREAM, skin, chip=-.45, crackle=.7, seed=11, bare="#7a5c3a", rust="#8a5a34", under="#f0e6c8", gloss=.1, fade=.15)
    def glowing(P_, N, col, e=c): a = np.arctan2((P_ - DC - e) @ U, (P_ - DC - e)[:, 0]); r = np.hypot((P_ - DC - e) @ U, (P_ - DC - e)[:, 0]); R_ = np.interp((a / (2 * np.pi) * n) % n, np.arange(n + 1), np.r_[rad, rad[0]]); return mix(mix(col, H("#5a4128"), step(.42, .10, r - R_) * .55), H("#7fd8c8"), step(.12, .0, r - R_) * .55)
    cr.add("Armor_DrumSkin", mesh.Mesh(V, T), lambda P_, N, col: glowing(P_, N, base(P_, N, col)), on="UpperTorso", crease=30)
    flaps = None
    for i in range(2, n, 4):                                                             # points of skin curl outwards
        a = 2 * np.pi * i / n; d = v(1, 0, 0) * F(np.cos(a)) + U * F(np.sin(a)); t = np.cross(A, d); e = DC + A * F(FRONT + .0) + c + d * F(rad[i] + .10); L = rnd.uniform(.40, .72); w = rnd.uniform(.24, .34); tip = e - d * F(L * .45) + A * F(L * .85); m = (e + tip) / 2 - d * F(L * .16)
        flaps = mesh.loft([[e + t * F(w) - A * F(.05), e - t * F(w) - A * F(.05), e - t * F(w) + A * F(.03) + d * F(.03), e + t * F(w) + A * F(.03) + d * F(.03)], [m + t * F(w * .6) - A * F(.03), m - t * F(w * .6) - A * F(.03), m - t * F(w * .6) + A * F(.03) + d * F(.05), m + t * F(w * .6) + A * F(.03) + d * F(.05)], [tip]]) + flaps
    cr.add("Armor_DrumSkin", flaps, base)


def coat(cr):
    """Red tin shoulders riveted over the top of the drum, a stiff collar, hips and coat tails."""
    P = "UpperTorso"
    def yoke(p): s = sym(p); d = ellipsoid(p, (0, -.02, 8.72), (2.35, 1.12, 1.02)); d = smin(d, ellipsoid(s, (2.18, 0, 8.72), (.86, .92, .80)), .30); return smax(d, 8.10 - p[:, 2], .06)
    def tunic(P_, N): x, y, z = P_.T; col = flat(P_, RED); col = np.where(((np.abs(np.abs(x) - .62 - .25 * (z - 9)) < .16) & (y > 0))[:, None], H("#d8c89c"), col); return np.where(((np.abs(x) > 1.50) & (np.abs(x) < 1.66))[:, None], H("#b98f3a"), col)
    cr.add(P, yoke, enamel(RED, tunic, chip=.42, seed=20), detail=1.1); cr.add(P, mesh.lathe((0, .05, 9.38), (0, .12, 10.05), [(0, 1.18), (.25, 1.02), (.80, .96), (.88, 1.06), (1, 1.04)], 14), enamel(NAVY, lambda P_, N: np.where(((P_[:, 2] > 9.86) | (np.abs(P_[:, 2] - 9.55) < .06))[:, None], H("#b98f3a"), H(NAVY)), chip=.35, seed=21))
    cr.add(P, rivets([(x, .98 - .10 * abs(x), 8.98 + .05 * abs(x)) for x in (-1.15, -.38, .38, 1.15)], (0, .8, .6), .15), brass(12))
    cr.add("LowerTorso", mesh.lathe((0, -.05, 3.72), (0, -.05, 5.10), [(0, .82), (.12, 1.18), (.55, 1.32), (.62, 1.40), (.84, 1.40), (.90, 1.22), (1, .95)], 14), enamel(CREAM, lambda P_, N: np.where((P_[:, 2] > 4.52)[:, None], H("#4a2f1c"), H("#d2c29a")), chip=.40, seed=22)); cr.add("LowerTorso", mesh.box((0, 1.32, 4.72), (.86, .18, .62), ch=.06) + rivets([(.0, 1.42, 4.72)], (0, 1, 0), .20), brass(13))
    for s, n in ((1, "TailR"), (-1, "TailL")):
        a = cr.rig.at(n); lit = enamel(RED, lambda P_, N, a=a: np.where((np.abs(P_[:, 0] - a[0]) > .46)[:, None], H("#b98f3a"), np.where((N[:, 1] > .2)[:, None], H("#d2c29a"), H(RED))), chip=.5, seed=23 + s); R = rot(-24, 0, 0)
        cr.add(n, mesh.plate([(-.60, .24), (.60, .24), (.66, -1.7), (.40 * s + .1, -2.55 if s > 0 else -2.0), (-.62, -1.9)], .16, a, R, ch=.03), lit); cr.add(n, mesh.ball(a, .27, 7, 4) + rivets([a + R @ v(x, -.10, -.35) for x in (-.3, .3)], R @ v(0, -1, 0), .13), brass(14))


def head(cr):
    """Lithographed tin head: painted cheeks, a dented temple, a curled moustache and a nutcracker jaw."""
    c = v(0, .18, 10.55); u = .92; T = lambda *p: c + v(*p) * F(u)

    def face(P):
        p = (P - c) / F(u); s = sym(p); d = cyl(p, (0, 0, -.78), (0, 0, .95), .93, .22); d = smin(d, ellipsoid(s, (.50, .62, -.08), (.34, .36, .30)), .10); d = smin(d, ellipsoid(p, (0, 1.10, .02), (.20, .34, .22)), .08); d = smin(d, box(s, (.36, .90, .46), (.34, .12, .09), .04, rot(0, 17, -12)), .06)
        d = sub(d, ellipsoid(s, (.36, 1.00, .24), (.23, .34, .17)), .03); d = sub(d, ellipsoid(p, (.98, .30, .52), (.34, .42, .34)), .10); return sub(d, box(p, (0, .62, -.60), (.62, .60, .26), .04), .03) * F(u)

    def print_(P, N):
        p = (P - c) / F(u); s = sym(p); col = flat(P, SKIN); hair = (p[:, 1] < -.02 + .12 * np.sin(p[:, 2] * 9)) & (p[:, 2] < .8); col = np.where(hair[:, None], H("#3a2a20"), col); ch = length((s - v(.60, 0, -.10))[:, [0, 2]]) - .24; col = mix(col, H("#b8402f"), step(.03, -.03, ch) * (p[:, 1] > .2)); col = np.where(((length((s - v(.36, 0, .24))[:, [0, 2]]) < .245) & (p[:, 1] > .3))[:, None], H("#2a2628"), col); return np.where(((p[:, 1] > 1.18) & (np.abs(p[:, 2]) < .3))[:, None], H("#b8402f"), col)
    tin = enamel(SKIN, print_, chip=.32, crackle=.5, seed=30, under="#f4e6c6", grime=.28); cr.add("Head", face, tin, detail=2.6)
    cr.add("Glow_Eyes", sum((mesh.ball(T(s * .36, .80, .24), (.19 * u, .14 * u, .14 * u), 8, 5) for s in (-1, 1)), None), "eye", on="Head"); cr.add("Moustache", mesh.box(T(0, .34, -.58), (1.12 * u, .6 * u, .50 * u)), "#140c0a", on="Head")
    tash = lambda s: mesh.sweep(spline([T(s * .04, 1.10, -.24), T(s * .42, 1.12, -.34), T(s * .88, .98, -.30), T(s * 1.28, .84, -.02), T(s * 1.36, .80, .30), T(s * 1.16, .82, .42)], 2), [q * u for q in (.10, .17, .20, .21, .20, .17, .14, .11, .08, .06, .035)], 6); cr.add("Moustache", tash(1) + tash(-1), enamel("#4b3222", chip=.40, seed=31, under="#8a6a45"), on="Head")   # a mesh of its own: in the head's mesh it would shade the whole face
    cr.add("Moustache", sum((mesh.box(T(x, .92 - .25 * x * x, -.46), (.155 * u, .16 * u, .22 * u), ch=.02) for x in np.linspace(-.42, .42, 6)), None), enamel("#e0d2ac", chip=.3, seed=32), on="Head")
    def jaw(P): p = (P - c) / F(u); d = box(p, (0, .52, -.86), (.52, .50, .17), .08); d = smin(d, curve(p, [(0, .92, -.90), (0, 1.12, -1.22), (0, 1.22, -1.66)], (.30, .24, .05)), .10); return smin(d, capsule(p, (0, .20, -.45), (0, .30, -.80), .24, .28), .1) * F(u)
    cr.add("Jaw", jaw, enamel(SKIN, lambda P, N: np.where((((P - c)[:, 2] < -.98 * u) | ((P - c)[:, 1] > .98 * u))[:, None], H("#4b3222"), H(SKIN)), chip=.36, seed=33, under="#f4e6c6", grime=.3), detail=1.2); cr.add("Jaw", sum((mesh.box(T(x, .90 - .25 * x * x, -.68), (.155 * u, .14 * u, .20 * u), ch=.02) for x in np.linspace(-.42, .42, 6)[[0, 1, 2, 4, 5]]), None), enamel("#e0d2ac", chip=.3, seed=34))
    # shako: a bell-topped hat, cocked and dented
    a, d = v(0, .02, 11.28), unit(v(.10, -.02, 1)); M = frame(d); b = a + d * F(1.72)
    hat = lambda P, N: (lambda t: np.where(((t < .24) | (t > 1.40))[:, None], H("#b98f3a"), np.where(((t > 1.18) & (t < 1.32))[:, None], H(RED), H("#22303f"))))((P - a) @ d)
    cr.add("Shako", mesh.lathe(a - d * F(.10), b, [(0, .94), (.03, 1.00), (.18, .97), (.20, .90), (.80, 1.20), (.83, 1.32), (.98, 1.34), (1, 1.18)], 16), enamel(NAVY, hat, chip=.42, seed=35)); cr.add("Shako", mesh.plate([(.98 * np.cos(q), .98 * np.sin(q) * 1.05) for q in np.linspace(np.pi, 0, 9)], .10).at(a + v(0, .62, .02), rot(-72, 0, 0) @ rot(0, 0, 180)), "#17181b")
    f = a + d * F(.84) + v(0, 1.05, 0); cr.add("Shako", mesh.plate(mesh.star(8, .58, .36), .12).at(f, rot(-9, 0, 0)) + mesh.rod(f + v(0, .04, 0), f + v(0, .20, 0), .26, n=10, ch=.05), brass(15)); loop = lambda s, z, sag: mesh.sweep([a + d * F(z - sag * np.sin(np.pi * t)) + M @ v(1.16 * np.sin(s * (.25 + 1.25 * t)), 1.16 * np.cos(.25 + 1.25 * t), 0) for t in np.linspace(0, 1, 6)], .075, 4)
    cr.add("Shako", loop(1, 1.16, .52) + loop(-1, 1.16, .62), ("rope", dict(base="#d6c79a")))
    p0 = cr.rig.at("Plume"); up = unit(v(-.22, -.05, 1)); cr.add("Plume", mesh.lathe(p0 - up * F(.42), p0 + up * F(.42), [(0, .08), (.25, .22), (.5, .30), (.8, .22), (1, .30)], 9), brass(16)); cr.add("Plume", tiers(p0 + up * F(.30), p0 + v(-.50, -.10, 2.05), .52, .34, 4, 6), enamel(RED, lambda P, N: np.where((P[:, 2] > p0[2] + 1.15)[:, None], H("#dccda6"), H(RED)), chip=.3, seed=36), crease=25)
    strap = [T(s * x, y, z) for s, x, y, z in ((1, .96, .10, .75), (1, .98, .26, .1), (1, .80, .48, -.62), (1, .40, .74, -1.08))]; cr.add("Moustache", mesh.sweep(strap[:3], .07, 4) + mesh.sweep([q * v(-1, 1, 1) for q in strap[:3]], .07, 4), brass(17), on="Head")


def arms(cr):
    rig = cr.rig; red = enamel(RED, chip=.42, seed=40); r = lambda n: rig.at("Right" + n); a, b, w = r("UpperArm"), r("LowerArm"), r("Hand"); d = b - a; e = w - b
    cr.pair("*UpperArm", mesh.ball(a, .60, 10, 6), steel(seed=18)); cr.pair("*UpperArm", mesh.lathe(a - d * .02, b, [(0, .50), (.12, .70), (.45, .66), (.80, .54), (.84, .62), (.94, .62), (1, .44)], 12), enamel(RED, lambda P, N: (lambda t: np.where(((t > 1.56) & (t < 1.86))[:, None], H("#d8c89c"), H(RED)))((P - a) @ unit(d)), chip=.42, seed=41)); cr.pair("*UpperArm", mesh.rod(b - v(.48, 0, 0), b + v(.48, 0, 0), .27, n=8, ch=.05) + mesh.ball(b, .42, 8, 5), brass(18))
    cuff = lambda P, N: (lambda t: np.where((t < .62)[:, None], H(NAVY), np.where((t < .80)[:, None], H("#b98f3a"), H("#d8c89c"))))((P - b) @ unit(e)); cr.pair("*LowerArm", mesh.lathe(b - e * .10, w + e * .04, [(0, .30), (.08, .46), (.34, .56), (.36, .90), (.42, .92), (.70, .70), (.94, .50), (1, .36)], 12), enamel(RED, cuff, chip=.42, seed=42))
    g = w + GRIP; M = frame(STICK, (0, 0, 1)); C = lambda *p: g + M @ v(*p)
    glove = enamel("#d6c8a2", chip=.40, crackle=.5, seed=43); cr.pair("*Hand", mesh.ball(w, .40, 9, 5) + mesh.box(C(.12, .06, 0), (.62, .84, 1.12), ch=.12, R=M), glove); cr.pair("*Hand", sum((mesh.box(C(-.34, .02, z), (.44, .92, .25), ch=.08, R=M) for z in (-.41, -.135, .14, .415)), None) + mesh.box(C(-.02, .52, .16), (.84, .30, .34), ch=.09, R=M), glove)


def shoulder_pieces(cr):
    a = cr.rig.at("RightUpperArm"); c = a + v(.12, 0, .46); up = unit(v(.34, 0, 1)); M = frame(up); n = 14; ring_ = [c + M @ v(1.16 * np.cos(q), 1.16 * np.sin(q), -.02) for q in 2 * np.pi * np.arange(n) / n]
    cr.add("Armor_Epaulette", mesh.lathe(c - up * F(.10), c + up * F(.46), [(0, 1.08), (.10, 1.26), (.34, 1.24), (.44, 1.02), (.80, .74), (1, .30)], 14) + sum((mesh.rod(p + up * F(.05), p * F(1) + (p - c) * F(.10) - up * F(.62 if i % 3 else .44), .125, .10, n=5) for i, p in enumerate(ring_) if i != 4), None), brass(20), on="RightUpperArm")
    b = cr.rig.at("LeftUpperArm"); cr.add("UpperTorso", zigzag(.10, -.40, -.05, .70, 1.02, 6, .08, b + v(.20, 0, .10), frame(v(1, 0, .25)), phase=.5), enamel(RED, chip=.8, seed=44), crease=25)      # the left one has been torn off; only its bent root is left
    cr.add("LeftUpperArm", mesh.plate(mesh.gear(10, .66, .52), .14).at(b + v(-.62, 0, .06), rot(0, 0, 90)) + mesh.rod(b + v(-.5, 0, .06), b + v(-.80, 0, .06), .22, n=8, ch=.04), brass(21, .3))


def mauls(cr):
    """Bass drum beaters as big as a man: striped shafts, padded heads bound in brass and studded."""
    for s, n in ((1, "Right"), (-1, "Left")):
        g = cr.rig.at(n + "Hand") + GRIP; d = STICK * v(s, 1, 1); q = lambda t: g + d * F(t); W = "Weapon_%sMaul" % n; k = q(moves.REACH); M = frame(d)
        cr.add(W, mesh.lathe(q(-1.55), q(moves.REACH - .6), [(0, .12), (.03, .27), (.08, .27), (.11, .17), (.5, .19), (.86, .25), (.90, .36), (.96, .36), (1, .26)], 8), enamel(RED, segments((RED, "#d8c89c"), 4, g, d, twist=.42), chip=.45, seed=50), on=n + "Hand")
        pad = "#c9b88e" if s > 0 else "#7d2b23"; other = RED if s > 0 else "#c9b88e"; cr.add(W, mesh.lathe(k - d * F(1.0), k + d * F(1.02), [(0, .40), (.10, .78), (.30, 1.0), (.52, 1.06), (.74, .94), (.92, .60), (1, .28)], 14), enamel(pad, lambda P, N, k=k, M=M, pad=pad, other=other: (lambda z: np.where((np.abs(z - .06) < .20)[:, None], H(other), H(pad)))(((P - k) @ M)[:, 2]), chip=.34, crackle=.8, seed=52 if s > 0 else 58, bare="#5d3c22", gloss=.1)); cr.add(W, mesh.ring(k - d * F(.80), .62, .12, axis=d, n=12, m=4), brass(22))      # seed 50 painted a chip like a cross on the red head: look at both heads close up after changing a seed
        cr.add(W, sum((mesh.lathe(k + d * F(.06) + M @ v(1.02 * np.cos(a), 1.02 * np.sin(a), 0), k + d * F(.06) + M @ v(1.34 * np.cos(a), 1.34 * np.sin(a), 0), [(0, .19), (.35, .15), (1, 0)], 6) for a in 2 * np.pi * np.arange(8) / 8), None), steel(seed=23, rusty=.2))


def legs(cr):
    r = cr.rig; h, k, a = r.at("RightUpperLeg"), r.at("RightLowerLeg"), r.at("RightFoot"); stripe = lambda P, N: np.where((np.abs(P[:, 1] - .03) < .17)[:, None], H(RED), H(NAVY))
    cr.pair("*UpperLeg", mesh.ball(h, .58, 10, 6) + mesh.lathe(h, k, [(0, .46), (.12, .66), (.40, .62), (.84, .46), (.94, .46), (1, .30)], 12), enamel(NAVY, stripe, chip=.42, seed=60)); cr.pair("*UpperLeg", mesh.rod(k - v(.52, 0, 0), k + v(.52, 0, 0), .30, n=9, ch=.05) + mesh.ball(k, .41, 8, 5), brass(24))
    d = a - k; cr.add("RightLowerLeg", mesh.lathe(k - d * .16, a + d * .10, [(0, .30), (.07, .50), (.18, .56), (.20, .70), (.30, .70), (.34, .52), (.60, .47), (.86, .44), (1, .36)], 12), enamel("#1d2024", lambda P, N: np.where((P[:, 2] > 2.12)[:, None], H("#b98f3a"), H("#23262b")), chip=.5, seed=61, under="#6d5a44"))
    boot = lambda P: smin(box(P, a + v(0, .42, -.58), (.60, 1.12, .40), .26), ellipsoid(P, a + v(0, .0, -.18), (.50, .62, .62)), .18); cr.add("RightFoot", boot, enamel("#23262b", lambda P, N: np.where((P[:, 1] > a[1] + .92)[:, None], H("#b98f3a"), np.where((P[:, 2] < .20)[:, None], H("#6b4a2c"), H("#23262b"))), chip=.5, seed=62, under="#6d5a44"), detail=1.1); cr.add("RightFoot", rivets([a + v(x, .98, -.17) for x in (-.36, 0, .36)], (0, .1, 1), .11), steel(seed=25))
    # the left leg is a repair: a chair leg on a cotton reel
    K, B = r.at("LeftLowerLeg"), r.at("LeftFoot"); D = B - K; wood = turned(seed=63, dark="#57341a", k=1.1); cr.add("LeftLowerLeg", mesh.lathe(K - D * .16, B + D * .10, [(0, .30), (.08, .46), (.16, .34), (.26, .50), (.40, .54), (.52, .36), (.62, .30), (.74, .42), (.82, .30), (1, .34)], 10), wood); cr.add("LeftLowerLeg", mesh.ring(K + D * .30, .53, .09, axis=D, n=10, m=4), brass(26))
    f = v(B[0], B[1] + .06, 0); reel = [(0, .86), (.13, .94), (.22, .94), (.27, .62), (.73, .62), (.78, .88), (.88, .88), (.94, .70), (1, .30)]; thread = lambda P, N: np.where(((P[:, 2] > .30) & (P[:, 2] < .82))[:, None], H("#a8362b") * (.72 + .28 * np.abs(np.sin(P[:, 2] * 34)))[:, None].astype(F), H("#b98a54")); cr.add("LeftFoot", mesh.lathe(f, f + v(0, 0, 1.12), reel, 16) + mesh.ball(B, .40, 9, 5), enamel("#b98a54", thread, chip=.34, seed=64, under="#d9b888", bare="#5d3c22"))


def make():
    rig = skeleton(); st = style("toybox", look=Look(ao=.48, cav=.42, edge=.50, top=.14, relief=.35), pal=dict(hot="#c8fff4", mid="#2fd0c0", cool="#0a6a74"))
    cr = Creature("The Drum Major", rig, st, asym="the brass epaulette is on its RIGHT shoulder and the boot on its RIGHT foot; the LEFT foot is a cotton reel", clips=moves.CLIPS, hero=dict(clip="slam", t=1.7, yaw=24, pitch=2, light=1.15),
                  notes=["drumroll hurts everyone within 9 studs, far beyond the mauls: game code must draw a ring that runs out over the floor to hitRadius, from the ShockRing event (3.5 s) to the end of hitWindow (3.72 s)"])
    drum(cr); drumskin(cr); coat(cr); head(cr); arms(cr); shoulder_pieces(cr); mauls(cr); legs(cr)
    return cr
