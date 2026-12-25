"""Jack Colossus: a jack-in-the-box too big for its box.  Its legs have punched through the bottom, so it walks about still wearing it, and the rest of it sways above the rim on one great spring."""
from kit import *
from toylib import *
import moves

# box: half sizes, bottom and top.  The whole box sits crooked on the hips.
Z0, Z1 = 2.15, 5.20
BX, BY = 2.38, 2.10
CB, RB = v(0, 0, 3.7), rot(-2.5, 4.0, 0)

LINE = [(0, .40, 3.6), (0, .16, 4.70), (0, -.84, 6.05), (0, -1.02, 7.40), (0, -.18, 8.58)]      # centre line of the spring


def tilt(m): return m.at(CB - RB @ CB, RB)
def upright(pat): return lambda P, N: pat((P - CB) @ RB + CB, N @ RB)


def skeleton():
    g = Rig("biped", 13.4); H = g.H
    g.size = dict(height=H, legs=.29, foot=1.0, stance=1.0, hip_z=3.6, head=1.2, torso=(4.7, 9.5), shoulders=1.75, bulk=1.0, hunch=.6, H=H)
    g.add("Root", None, (0, 0, 3.7), "Box", dict(x=(-110, 95), y=(-180, 180), z=(-60, 60)), r=1.2)
    bend = dict(x=(-52, 46), y=(-62, 62), z=(-30, 30))
    g.add("Waist", "Root", LINE[1], "SpringLow", bend, r=.46); g.add("Spring2", "Waist", LINE[2], "SpringMid", bend, r=.44); g.add("Spring3", "Spring2", LINE[3], "SpringTop", bend, r=.42)
    g.add("Chest", "Spring3", LINE[4], "UpperTorso", bend, r=.46)
    g.add("Neck", "Chest", (0, .92, 9.95), "Head", dict(x=(-60, 65), y=(-80, 80), z=(-45, 45)), r=.50); g.add("Jaw", "Neck", v(0, -.13, -.54) * HU + HEAD, limits=dict(x=(-48, 10), y=(-8, 8), z=(-10, 10)), r=.24)
    g.heads.append(dict(neck=None, head="Neck", jaw="Jaw", lag=0.0, side=1))
    for s in (-1, 1): add_arm(g, s, "Chest", (s * 1.70, .25, 9.42), (s * 3.02, -.55, 7.48), (s * 3.42, .30, 5.35), (.52, .42, .40))
    for s, n in ((-1, "Left"), (1, "Right")):
        add_leg(g, n, "Root", (s * 1.15, -.05, 3.65), (s * 1.24, .14, 2.15), (s * 1.30, -.10, .95), (.52, .46, .38), 1.75, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5, hinge=(1, 0, 0))
        g.limit(n + "UpperLeg", x=(-88, 110)).limit(n + "LowerLeg", x=(-138, 20))
    g.add("Lid", "Root", tilt_(v(0, -BY - .10, Z1)), limits=dict(x=(-80, 60), y=(-6, 6), z=(-14, 14)), r=.2, dangle=dict(stiff=1.1, damp=.16, hang=0, max=30, gain=1.4), open=True)
    g.add("Crank", "Root", tilt_(v(BX + .05, -.55, 3.72)), limits=dict(x=(-2000, 2000), y=(0, 0), z=(0, 0)), r=.2, open=True)
    T = lambda *p: v(*p) * F(HU) + HEAD
    g.add("HornL", "Neck", T(-.70, -.18, .86), limits=dict(x=(-50, 50), y=(-40, 40), z=(-45, 45)), r=.46, dangle=dict(stiff=1.5, damp=.22, hang=0, max=26, gain=1.0))
    g.add("HornB", "Neck", T(0, -.66, .90), limits=dict(x=(-50, 50), y=(-40, 40), z=(-45, 45)), r=.46, dangle=dict(stiff=1.4, damp=.22, hang=0, max=26, gain=1.0))
    return g


HEAD, HU = v(0, 1.45, 11.0), 1.2
def tilt_(p): return RB @ (p - CB) + CB


def box(cr):
    """Four panels in a heavy frame with brass corners.  The front is split from the rim down to one corner."""
    red = enamel(RED, chip=.55, bare="#7a4c28", seed=4); blue = enamel("#2b5068", chip=.50, bare="#7a4c28", seed=6); cream = enamel("#cdbd94", chip=.42, under="#efe2bf", bare="#7a4c28", crackle=.7, seed=7); star = mesh.star(5, .98, .42)
    front = enamel(CREAM, upright(harlequin("#cfc09a", "#2b5068", "#a8362b", 1.16, 1.62, (0, 3.7), .025)), under="#efe2bf", bare="#7a4c28", chip=.36, crackle=.6, seed=5); W = BX * 2; D = BY * 2
    badge = lambda P, N: (lambda q: np.where((length(q) < 1.18)[:, None], np.where((poly2(q, [(x, y) for x, y in star]) < 0)[:, None], H(RED), H("#cfc09a")), H("#2b5068")))(np.stack([P[:, 1], P[:, 2] - 3.7], 1)); side = enamel(BLUE, upright(badge), under="#efe2bf", bare="#7a4c28", chip=.42, crackle=.5, seed=8)
    P = "Box"; add = lambda n, m, p, **k: cr.add(n, tilt(m), p, **k); zc = (Z0 + Z1) / 2; h = Z1 - Z0 - .3
    add(P, mesh.box((0, 0, 3.55), (W - .55, D - .75, 1.8), ch=.12), ("metal", dict(base="#2b2a2c", rusty=.6)))                                                  # the works inside
    posts = [(x, y) for x in (-BX, BX) for y in (-BY, BY)]
    add(P, sum((mesh.box((x, y, zc), (.44, .44, Z1 - Z0 - .1), ch=.06) for x, y in posts), None), red)
    rail = lambda a, b, s=0, k=0: mesh.plank(a, b, .46, .42, split=s, seed=k, ch=.05)
    add(P, rail((-BX, -BY, Z1), (BX, -BY, Z1)) + rail((-BX, -BY, Z0), (BX, -BY, Z0)) + rail((-BX, BY, Z0), (BX, BY, Z0)) + sum((rail((x, -BY, z), (x, BY, z)) for x in (-BX, BX) for z in (Z0, Z1)), None), red)
    add(P, rail((-BX, BY, Z1), (-.35, BY, Z1 - .10), .40, 2) + rail((BX, BY, Z1), (.42, BY + .06, Z1 + .20), .40, 5), red)                                          # the front rim has snapped
    add(P, sum((mesh.box((x, y, z), (.66, .66, .66), ch=.11) for x, y in posts for z in (Z0 + .06, Z1 - .02)), None), brass(6))
    add(P, rivets([(x + (.33 if x > 0 else -.33), y, z) for x, y in posts for z in (Z0 + .06, Z1 - .02)], (1, 0, 0), .11) + rivets([(x, y + (.33 if y > 0 else -.33), z) for x, y in posts for z in (Z0 + .06, Z1 - .02)], (0, 1, 0), .11), steel(seed=2))
    # sides: the right one carries the crank, the left one has lost half a board
    add(P, mesh.box((0, -BY + .04, zc), (W - .3, .20, h), ch=.03), blue)
    edge = lambda y0, y1, zz: mesh.plate([(y, z) for y, z in zz], .20, (0, 0, 0), rot(0, 0, 90))
    for i, (y0, y1) in enumerate(((-2.0, -.70), (-.65, .63), (.68, 2.0))):
        add(P, edge(y0, y1, [(y0, zc - h / 2), (y1, zc - h / 2), (y1, zc + h / 2), (y0, zc + h / 2)]).at((BX - .04, 0, 0)), side)
        zz = [(y0, zc - h / 2), (y1, zc - h / 2)] + ([(y1, zc + h / 2), (y0, zc + h / 2)] if i != 1 else jag([(y1, zc - .75), (y0, zc - .40)], 3, .28, 7)); add(P, edge(y0, y1, zz).at((-BX + .04, 0, 0)), side)
    add(P, edge(0, 0, jag([(-.65, zc + .75), (.63, zc + .60)], 3, .22, 9) + [(.63, zc + h / 2), (-.65, zc + h / 2)]).at((-BX + .04, 0, 0)), side)
    # front: two broken panels in front of gears and light
    crack = jag([(-.60, Z1 - .15), (-.05, 4.15), (.95, 3.40), (2.12, 2.70)], 2, .13, 11); up = jag([(.15, Z1 - .15), (.62, 4.42), (1.50, 3.85), (2.12, 3.40)], 2, .13, 12)
    add("Armor_PanelLow", mesh.plate([(2.12, Z0 + .15), (-2.12, Z0 + .15), (-2.12, Z1 - .15)] + crack, .22, (0, BY - .02, 0), ch=.03), front, on=P)
    add("Armor_PanelHigh", mesh.plate([(2.12, Z1 - .15)] + up, .22, (0, BY + .12, .0), rot(-4, 5, 0), ch=.03), front, on=P)
    gear = lambda x, z, n, r, y: mesh.plate(mesh.gear(n, r, r * .80), .16, (x, y, z)) + mesh.rod((x, y - .1, z), (x, y + .16, z), r * .30, n=8, ch=.03)
    add(P, gear(.62, 3.85, 11, .88, BY - .30) + gear(1.55, 3.0, 8, .56, BY - .28) + gear(-.22, 4.62, 8, .48, BY - .26), brass(8, .3))
    add("Glow_Works", mesh.box((.62, BY - .42, 3.7), (2.9, .10, 2.5)) + mesh.box((-BX + .22, 0, 3.75), (.10, 1.5, 1.9)) + mesh.rod((0, .05, 4.42), (0, .05, 4.52), 1.70, n=14), "glow", on=P)
    add(P, mesh.plate(mesh.gear(14, 1.86, 1.58), .14, (0, .05, 4.60), rot(90, 0, 0)), steel(seed=9, base="#4d4a47"))
    add(P, mesh.rod((BX, -.55, 3.72), (BX + .16, -.55, 3.72), .62, n=12, ch=.04) + rivets([(BX + .14, -.55 + .44 * np.cos(a), 3.72 + .44 * np.sin(a)) for a in np.arange(5) * 1.2566], (1, 0, 0), .08), brass(3))


def lid(cr):
    """Hangs open behind the figure, one corner torn off."""
    a = v(0, -BY - .10, Z1); R = rot(-42, 0, 0); L = lambda *p: tuple(a + R @ v(*p)); y = -3.6; blue = enamel("#2b5068", lambda P, N: np.where((np.abs(np.abs(P[:, 0]) - .78) < .34)[:, None], H("#cdbd94"), H("#2b5068")), chip=.46, bare="#7a4c28", seed=12, crackle=.4)
    edge = jag([(2.45, y + .3), (1.0, y - .30), (-.3, y + .30), (-1.2, y + 1.4), (-2.45, y + 1.2)], 2, .24, 21)
    m = mesh.plate([(-2.45, .0), (2.45, .0)] + edge, .28, a, R @ rot(-90, 0, 0), ch=.04); cr.add("Lid", tilt(m), blue)
    cr.add("Lid", tilt(mesh.rod((-1.95, a[1], a[2]), (1.95, a[1], a[2]), .17, n=6)), brass(4)); n = R @ v(0, 0, 1); cr.add("Lid", tilt(mesh.plank(L(-1.65, -.25, -.20), L(-1.65, y + 1.8, -.20), .44, .17, up=n) + mesh.plank(L(1.65, -.25, -.20), L(1.65, y + .65, -.20), .44, .17, up=n)), enamel(RED, chip=.55, bare="#7a4c28", seed=14))


def crank(cr):
    c = v(BX + .05, -.55, 3.72); d = unit(v(0, -.62, -.78)); e = c + v(.42, 0, 0); q = e + d * 1.40
    cr.add("Crank", tilt(mesh.rod(c, e + v(.10, 0, 0), .20, n=8, ch=.03) + mesh.box((e + q) / 2, (.14, .30, 1.65), ch=.03, R=frame(d, (0, 1, 0)))), steel(seed=5)); cr.add("Crank", tilt(mesh.lathe(q - v(.1, 0, 0), q + v(.72, 0, 0), [(0, .12), (.25, .18), (.6, .30), (.9, .26), (1, .12)], 8)), enamel(RED, seed=6))


def springs(cr):
    st = steel("#6f716e", seed=1, rusty=.45); parts = ("SpringLow", "SpringMid", "SpringTop"); full = spline(LINE, 6); part = lambda i: [tuple(p) for p in full[6 * i:6 * i + 7]]
    r, h = .175, .24; hoop = lambda i, R: mesh.ring(LINE[i], R, h, axis=(0, 0, 1), n=14, m=5)                       # the coils end exactly at the joints; a closed, level hoop hides the cut ends there however the spring bends or twists.  Thicker rods would hide the glowing drum
    cr.add("SpringLow", coil(part(0) + part(1)[1:], (1.52, 1.52), r, 2, per=14, ext=0, tip=.5), st); cr.add("SpringMid", coil(part(2), (1.52, 1.38), r, 1, per=14, ext=0, tip=.5) + hoop(2, 1.52), st)
    cr.add("SpringTop", coil(part(3), (1.38, 1.32, 1.26, 1.20, .74), r, 2, per=14, ext=0, tip=.5) + hoop(3, 1.38), st); w = turned(seed=8, k=1.1)      # its upper end winds inwards and stops inside the chest
    for i, n in enumerate(parts): a, b = np.array(LINE[i + 1], float), np.array(LINE[i + 2], float); cr.add(n, mesh.lathe(a, b, [(-.30, .22), (-.16, .42), (0, .50), (.16, .42), (.30, .26), (.50, .34 if i != 1 else .26), (.70, .24), (.86, .36), (1.0, .43), (1.14, .36), (1.24, .2)], 9), w)


def heart(cr):
    """The music drum: a pinned barrel that glows inside the coils."""
    a, b = np.array(LINE[2], float), np.array(LINE[3], float); d = b - a; a, b = a + d * .06, b - d * .06
    cr.add("Weak_MusicDrum", mesh.rod(a, b, 1.0, .94, n=12, ch=.12), "glow", on="SpringMid", note="the pinned drum of the music box, inside the coils: open to hits while it staggers")
    M = frame(d); pins = [(ang, t) for i, ang in enumerate(np.arange(9) * 2 * np.pi / 9) for t in ((.25, .7) if i % 2 else (.48,))]
    cr.add("SpringMid", mesh.ring(a, 1.0, .10, axis=d, n=12, m=4) + mesh.ring(b, .95, .10, axis=d, n=12, m=4), brass(9)); cr.add("SpringMid", sum((mesh.box(a + (b - a) * t + M @ v(1.0 * np.cos(q), 1.0 * np.sin(q), 0), (.10, .10, .13)) for q, t in pins), None), steel(seed=3, base="#3a3634"))


def chest(cr):
    c = v(0, -.22, 8.48); d = v(0, .70, 1.30); M = frame(d); red = "#a8362b"
    motley = lambda P, N: np.where((P[:, 0] > 0)[:, None], H(red), harlequin("#d8c8a0", BLUE, None, .85, 1.0, (0, 8.5), uv=lambda P, N: (np.arctan2(P[:, 0], P[:, 1] - .2) * 1.3, P[:, 2]))(P, N))
    cr.add("UpperTorso", mesh.lathe(c - d * .05, c + d, [(0, .66), (.06, .98), (.30, 1.25), (.62, 1.45), (.84, 1.34), (1, .84)], 14), enamel(RED, motley, chip=.40, seed=20)); cr.add("UpperTorso", mesh.sweep([c + M @ v(0, r, z) for z, r in ((.0, 1.0), (.35, 1.29), (.95, 1.49), (1.40, 1.31))], .09, 4, sec=[(-1, -.6), (1, -.6), (1, .6), (-1, .6)]), brass(2))
    cr.add("UpperTorso", sum((mesh.ball(c + M @ v(.02, r, z), .24, 8, 5) for z, r in ((.30, 1.30), (.82, 1.50))), None), enamel(CREAM, chip=.3, seed=22))
    cr.add("UpperTorso", zigzag(.55, -.36, .16, 1.20, 1.98, 7, .10, c, M, phase=.5), enamel(RED, segments((RED, "#d8c8a0"), 14, c, d), chip=.36, seed=23), crease=30)
    pts = [M @ v(1.98 * np.cos(a), 1.98 * np.sin(a), -.40) + c for a in (np.arange(7) + .25) * 2 * np.pi / 7]; cr.add("UpperTorso", sum((mesh.ball(p, .19, 7, 4) for p in pts), None), brass(5))
    n = c + d * .98; cr.add("Armor_Ruff", ruff(.58, 2.10, .19, 15, .10, n + v(0, .05, .02), M @ rot(-6, 0, 0)), enamel(CREAM, lambda P, N, n=n: np.where((length(P - n) > 1.84)[:, None], H(RED), H("#dccfa9")), chip=.26, seed=24), crease=20, on="UpperTorso")


def head(cr):
    """A crescent-moon face: hooked nose and chin almost meet over a grin of square wooden teeth."""
    u = HU; o = HEAD; T = lambda *p: v(*p) * F(u) + o; J = cr.rig.at("Jaw")
    grin = lambda p: -.30 + .34 * np.clip(np.abs(p[:, 0]) / .8, 0, 1.4) ** 2 - .10 * np.clip(p[:, 1] - .8, 0, 1)                                                     # height of the mouth line: the corners curl up

    def face(P):
        p = (P - o) / F(u); s = sym(p); d = ellipsoid(p, (0, -.02, .16), (.93, .92, 1.0)); d = smin(d, ellipsoid(p, (0, -.30, -.42), (.62, .55, .60)), .2); d = smin(d, sphere(s, (.52, .58, .04), .33), .10)
        d = smin(d, ellipsoid(s, (.36, .82, .60), (.36, .20, .13), rot(0, 22, -14)), .07); d = sub(d, ellipsoid(s, (.38, .98, .34), (.25, .30, .20), rot(0, 18, 0)), .04)
        d = smin(d, curve(p, [(0, .70, .30), (0, 1.12, .28), (0, 1.52, .12), (0, 1.74, -.18), (0, 1.72, -.36)], (.17, .21, .19, .14, .07)), .07)
        return sub(d, np.maximum(p[:, 2] - grin(p), .02 - p[:, 1]), .03) * F(u)

    def makeup(P, N):
        p = (P - o) / F(u); s = sym(p); col = flat(P, "#dccfa9"); ch = np.where(p[:, 1] > .2, length((s - v(.60, .82, .0))[:, [0, 2]]) - .22, 9); col = mix(col, H("#b23a2c"), step(.02, -.02, ch)); dia = np.abs(s[:, 0] - .38) / .27 + np.abs(p[:, 2] - .34) / .62; col = mix(col, H("#23384a"), step(1.04, .98, dia) * (p[:, 1] > .4))
        nose = step(1.38, 1.46, p[:, 1]); col = mix(col, H("#a8362b"), nose); lip = np.abs(p[:, 2] - grin(p)) - .07; return mix(col, H("#8c2a22"), step(.02, -.01, lip) * (p[:, 1] > .1))
    cr.add("Head", face, enamel(CREAM, makeup, under="#8a6a45", bare="#6d4526", chip=.34, crackle=1.0, seed=30, gloss=.15), detail=3.0)

    def jaw(P):
        p = (P - o) / F(u); d = curve(p, [(0, .25, -.62), (0, .80, -.84), (0, 1.30, -.86), (0, 1.62, -.62), (0, 1.70, -.42)], (.50, .46, .30, .18, .07)); s = sym(p); d = smin(d, curve(s, [(.55, .22, -.30), (.52, .60, -.52), (.10, 1.12, -.80)], (.20, .20, .22)), .10); return np.maximum(d, (p[:, 2] - grin(p) + .16)) * F(u)
    cr.add("Jaw", jaw, enamel(CREAM, makeup, under="#8a6a45", bare="#6d4526", chip=.40, crackle=1.0, seed=31, gloss=.15), detail=1.6)
    cr.add("Head", mesh.box(T(0, .42, -.26), (1.05 * u, .8 * u, .16 * u)), "#1a0f0c"); rows = []; low = []
    for i, x in enumerate(np.linspace(-.60, .60, 8)):
        y = .98 - .62 * x * x / .36 * .62; zt = -.30 + .34 * (abs(x) / .8) ** 2; w = .078; ln = (.23, .27, .22, .26, .25, .15, .27, .22)[i]; rows.append(mesh.box(T(x, y, zt - ln / 2 + .05), (w * 2 * u * .94, .15 * u, (ln + .1) * u), ch=.02, R=rot(0, 0, -x * 55)))
        if i in (0, 2, 3, 5, 6, 7): low.append(mesh.box(T(x * .92, y - .03, zt - .36), (w * 2 * u * .9, .13 * u, .24 * u), ch=.02, R=rot(0, 0, -x * 55)))
    cr.add("Head", sum(rows, None), enamel("#cbb588", chip=.35, under="#e6d7ae", bare="#5d3c22", seed=33)); cr.add("Jaw", sum(low, None), enamel("#cbb588", chip=.35, under="#e6d7ae", bare="#5d3c22", seed=34))
    cr.add("Glow_Eyes", sum((mesh.ball(T(s * .37, .78, .33), (.20 * u, .16 * u, .15 * u), 8, 5, rot(0, s * 18, 0)) for s in (-1, 1)), None), "eye", on="Head"); cr.add("Head", sum((mesh.ball(T(s * .36, .945, .30), .055 * u, 6, 4) for s in (-1, 1)), None), "dark")
    return u, o, T


def cap(cr, u, o, T):
    """Three-horned fool's cap.  The horn over its right eye has snapped off and only a spring is left."""
    two = lambda P, N: np.where((P[:, 0] > 0)[:, None], H(BLUE), H(RED)); hat = lambda sd, col: enamel(col, chip=.42, seed=sd)
    dome = lambda P: smax(ellipsoid((P - o) / F(u), (0, -.10, .42), (1.03, 1.02, .92)), .52 - (P[:, 2] - o[2]) / u - .16 * (P[:, 1] - o[1]) / u, .04) * F(u)
    cr.add("Head", dome, enamel(BLUE, two, chip=.42, seed=40), detail=1.0); M = frame(v(0, -.16, 1)); cr.add("Head", zigzag(.16, -.30, .02, 1.00 * u, 1.11 * u, 9, .09, T(0, -.10, .56), M, phase=.5), enamel(CREAM, lambda P, N: np.where((np.floor((np.arctan2(P[:, 0], P[:, 1] - o[1]) / (2 * np.pi)) * 18 + 100) % 2 < 1)[:, None], H(CREAM), H("#c9a24a")), chip=.35, seed=41), crease=25)
    L = [T(-.62, -.12, .95), T(-1.15, -.18, 1.62), T(-1.85, -.12, 1.88), T(-2.45, 0, 1.50), T(-2.62, .08, .92)]; cr.add("HornL", lambda P: curve(P, L, np.array((.52, .50, .36, .22, .10)) * u), enamel(RED, bands((RED, RED, CREAM), .30, (-1, 0, .25), L[0]), chip=.40, seed=42), detail=1.0); cr.add("HornL", bell(L[-1] + v(0, .02, -.24), .27), brass(7))
    B = [T(0, -.55, .98), T(.05, -1.05, 1.55), T(.10, -1.75, 1.62), T(.12, -2.30, 1.10), T(.12, -2.42, .52)]; cr.add("HornB", lambda P: curve(P, B, np.array((.50, .46, .34, .20, .10)) * u), enamel(CREAM, bands((CREAM, CREAM, BLUE), .30, (0, -1, 0), B[0]), chip=.40, seed=43), detail=.8); cr.add("HornB", bell(B[-1] + v(0, 0, -.24), .25), brass(8))
    s0, s1 = T(.60, -.12, .95), T(1.02, -.14, 1.50); k = unit(s1 - s0); cr.add("Head", mesh.lathe(s0, s1 + k * .08, [(0, .50 * u), (.55, .50 * u), (.92, .46 * u), (1, .50 * u), (.90, .30 * u)], 11), enamel(BLUE, chip=.75, seed=44)); a = s1 - k * .15; b = a + k * .8 + v(.35, .10, .15); cr.add("Head", mesh.spring(a, b, .15, .045, 4, 7, 3), steel(seed=11)); cr.add("Head", bell(b + v(.10, 0, .10), .24), brass(10))


def arms(cr):
    rig = cr.rig
    for s, n in ((-1, "Left"), (1, "Right")):
        a, b, w = rig.at(n + "UpperArm"), rig.at(n + "LowerArm"), rig.at(n + "Hand"); d = b - a; cols = (RED, CREAM) if s > 0 else (BLUE, CREAM); p = n + "UpperArm"
        cr.add(p, mesh.lathe(a - d * .20, a + d * .74, [(0, .44), (.10, .80), (.32, 1.05), (.58, .98), (.80, .66), (.90, .50), (.93, .66), (1, .64)], 14), enamel(RED, segments(cols, 10, a, d), chip=.42, seed=50 + s)); cr.add(p, mesh.rod(a + d * .5, b, .27, n=8) + mesh.ball(b, .40, 10, 6), turned(seed=51, dark="#57341a", k=1.1))
        e = w - b; q = n + "LowerArm"; cr.add(q, mesh.lathe(b - e * .15, w + e * .06, [(0, .22), (.08, .36), (.16, .45), (.24, .34), (.32, .30), (.46, .40), (.52, .30), (.80, .27), (.92, .36), (1, .30)], 10), turned(seed=52, base="#8a5a30", dark="#57341a", k=1.1))
        cr.add(q, zigzag(.15, -.78, -.34, .42, .98, 6, .09, b + e * .62, frame(-e), phase=.5), enamel(cols[0], segments((cols[0], CREAM), 12, b, -e), chip=.4, seed=53 + s), crease=30); cr.add(q, mesh.ring(b + e * .60, .42, .10, axis=e, n=10, m=5), brass(11))


def hands(cr):
    """Huge jointed wooden hands with steel thimbles for claws."""
    g = 1.42; w = cr.rig.at("RightHand"); X = lambda *p: w + v(*p) * F(g); wood = enamel("#cbb98c", under="#efe2bf", bare="#6d4526", chip=.50, crackle=.7, seed=60)
    cr.pair("*Hand", mesh.ball(w, .46, 10, 6) + mesh.box(X(.02, .05, -.60), (.66 * g, 1.24 * g, 1.02 * g), ch=.16, taper=.70, R=rot(180, 0, 0) @ rot(0, 0, 180)), wood); rows, tips, pegs = [], [], []
    for y, l1, l2, tl in ((-.46, .60, .50, -11), (.03, .70, .58, 0), (.52, .62, .52, 12)):
        a = X(.06, y, -1.12); R = rot(-tl, 0, 0); b = a + unit(R @ v(.26, 0, -1)) * F(l1 * g); d2 = unit(R @ v(-.45, 0, -1)); c = b + d2 * F(l2 * g); pegs += [a, b]; rows += [(a, b, .25, .23), (b, c, .235, .19)]; tips.append((c - d2 * .10, c + unit(d2 + v(-.35, 0, 0)) * F(.56 * g), .20))
    a = X(-.10, .62, -.42); b = a + unit(v(-.10, .85, -.55)) * F(.52 * g); d2 = unit(v(-.30, .30, -1)); c = b + d2 * F(.48 * g); pegs += [a, b]; rows += [(a, b, .27, .24), (b, c, .24, .19)]; tips.append((c - d2 * .10, c + unit(d2 + v(-.3, 0, 0)) * F(.48 * g), .20))
    cr.pair("*Hand", sum((mesh.lathe(p, q, [(.05, r0 * .8 * g), (.20, r0 * g), (.80, r1 * g), (.96, r1 * .75 * g)], 7) for p, q, r0, r1 in rows), None), wood); cr.pair("*Hand", sum((mesh.ball(p, .20 * g, 7, 4) for p in pegs), None), brass(12)); cr.pair("*Hand", sum((mesh.lathe(p, q, [(0, r * g), (.25, r * .95 * g), (1, 0)], 7) for p, q, r in tips), None), steel(seed=13, rusty=.25))


def legs(cr):
    r = cr.rig; h, k, a = r.at("RightUpperLeg"), r.at("RightLowerLeg"), r.at("RightFoot"); wood = turned(seed=70, k=1.1)
    cr.pair("*UpperLeg", mesh.lathe(h + (h - k) * .30, k, [(0, .2), (.10, .5), (.23, .60), (.36, .54), (.60, .46), (.80, .48), (1, .42)], 10), wood); cr.pair("*UpperLeg", mesh.ball(k, .44, 10, 6), brass(13))
    d = a - k; cr.pair("*LowerLeg", mesh.lathe(k - d * .28, a + d * .06, [(0, .24), (.08, .44), (.20, .55), (.34, .52), (.60, .42), (.86, .38), (1, .36)], 12), enamel(CREAM, bands((RED, CREAM), .27, (0, 0, 1), (0, 0, .1)), chip=.45, seed=71))
    cr.pair("*LowerLeg", zigzag(.10, -.46, -.12, .46, .80, 6, .08, a + v(0, 0, .52), None, phase=.5), enamel(BLUE, segments((BLUE, CREAM), 12, a), chip=.4, seed=72), crease=30)
    shoe = lambda P: smin(smin(ellipsoid(P, a + v(0, -.12, -.42), (.66, .84, .70)), ellipsoid(P, a + v(.02, .62, -.62), (.76, 1.02, .50)), .25), curve(P, [a + v(.02, 1.05, -.62), a + v(.04, 1.88, -.60), a + v(.06, 2.30, -.15), a + v(.06, 2.12, .30), a + v(.06, 1.82, .28)], (.50, .36, .25, .16, .10)), .22)
    cr.pair("*Foot", shoe, enamel(BLUE, lambda P, N: np.where((P[:, 2] < .17)[:, None], H("#5a3a20"), np.where((P[:, 1] > a[1] + .95)[:, None], H(RED), H(BLUE))), chip=.5, seed=73), detail=1.2); cr.pair("*Foot", bell(a + v(.06, 1.74, .08), .24), brass(14)); cr.pair("*Foot", mesh.ball(a + v(.06, .62, -.06), .20, 7, 4), enamel(CREAM, chip=.3, seed=74))


def make():
    rig = skeleton(); st = style("toybox", pal=dict(hot="#c8fff4", mid="#2fd0c0", cool="#0a6a74"))
    cr = Creature("Jack Colossus", rig, st, asym="the crank is on the RIGHT side of its box; the cap has a whole red horn on its LEFT and a snapped one with a spring on its RIGHT", clips=dict(walk=moves.walk, slam=moves.spring_slam, sweep=moves.spin, stagger=moves.stagger, death=moves.death), hero=dict(clip="slam", t=2.05, yaw=-34, pitch=3, light=1.12))
    box(cr); lid(cr); crank(cr); springs(cr); heart(cr); chest(cr); cap(cr, *head(cr)); arms(cr); hands(cr); legs(cr)
    return cr
