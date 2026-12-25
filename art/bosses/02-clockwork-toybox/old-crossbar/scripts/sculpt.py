"""Old Crossbar: a giant carved marionette that took its own control bar away from whoever held it.  The right hand carries the bar over its head, so it works itself:
the bar tilts and a knee jumps.  The strings are cut, but the stumps on its joints still stand up as if somebody were pulling, and the left arm still hangs from its elbow.
The chest is a giant bobbin; where the thread has worn through, the teal core shows."""
from kit import *
from toylib import *
import mesh as M
from clips import make_clips

RED, BLUE, CREAM, THREAD = "#a8332a", "#33607e", "#dccda4", "#c9b283"
WOOD = dict(base="#855530", dark="#331c0e", light="#a87443")

# ---------------------------------------------------------------- key places (Blender axes, studs; x > 0 is its right)
NJ = A(0, .80, 9.72); HM = np.asarray(rot(-11, -6, 5), float); hp = lambda x, y, z: NJ + HM @ A(x, y, z)          # head space: y out of the face, z out of the crown
face = lambda P: (P - NJ.astype(F)) @ HM.astype(F)
RS, RE, RW = A(1.95, 0, 9.20), A(3.52, -.42, 10.72), A(1.72, -.78, 12.02)                                                # right arm: raised, the hand above the crown
LS, LE, LW = A(-1.95, 0, 9.20), A(-3.66, -.30, 10.34), A(-3.76, .06, 7.74)                                               # left arm: held up by the elbow, the rest dangles
GRIP = A(1.06, -.86, 12.52); BU = unit(A(-.17, .95, .215)); BE = unit(np.cross(BU, A(0, 0, 1))); BW = np.cross(BE, BU)       # the bar: BU along the handle, BE to its right, BW up
YOKE, ROCK = GRIP + BU * 3.35, GRIP - BU * 1.20; RE2 = unit(BE * np.cos(np.radians(32)) + BW * np.sin(np.radians(32)))
yoke = lambda s: YOKE + BE * 3.05 * s - BW * 1.05 * abs(s) ** 1.8 - BU * 1.15 * s * s
rock = lambda s: ROCK + RE2 * 1.75 * s + BU * -.50 * s * s + np.cross(RE2, BU) * .30 * s * s
STRINGS = {"StringA": (yoke(.88), 3.7), "StringB": (yoke(-.88), 3.2), "StringC": (rock(.86), 2.3), "StringD": (rock(-.86), 2.6)}


def build_rig():
    r = humanoid(height=12.6, legs=.40, jaw=True); wide = dict(x=(-200, 200), y=(-120, 120), z=(-180, 180))
    r.move("Root", (0, 0, 6.15)); r.j["Root"]["r"] = .5; r.limit("Root", x=(-110, 110), y=(-400, 400), z=(-60, 60)); r.move("Waist", (0, 0, 7.05)); r.j["Waist"]["r"] = .34; r.limit("Waist", x=(-70, 60), y=(-230, 230), z=(-40, 40))
    r.move("Neck", NJ); r.j["Neck"]["r"] = .42; r.limit("Neck", x=(-65, 70), y=(-80, 80), z=(-45, 45)); r.move("Jaw", hp(0, .40, .06)); r.j["Jaw"]["r"] = .24
    for s, n, q in ((1, "Right", (RS, RE, RW)), (-1, "Left", (LS, LE, LW))):
        for j, p, rr in zip(("UpperArm", "LowerArm", "Hand"), q, (.42, .36, .26)): r.move(n + j, p); r.j[n + j]["r"] = rr; r.j[n + j]["limits"] = dict(wide)
        r.move(n + "UpperLeg", (s * .80, 0, 5.80)).move(n + "LowerLeg", (s * .66, .52, 3.42)).move(n + "Foot", (s * 1.24, -.12, .98))
        for j, rr in (("UpperLeg", .40), ("LowerLeg", .34), ("Foot", .28)): r.j[n + j]["r"] = rr
        r.limit(n + "UpperLeg", x=(-120, 165), y=(-60, 60), z=(-80, 80)).limit(n + "LowerLeg", x=(-150, 30), y=(-20, 20), z=(-20, 20))
    for l in r.legs: l["toe"] = 1.30; l["hinge"] = [1.0, 0.0, 0.0]
    r.j["LeftLowerArm"]["dangle"] = dict(stiff=.62, damp=.16, hang=.9, max=85, clear=False); r.j["LeftHand"]["dangle"] = dict(stiff=1.1, damp=.22, hang=.5, max=50, clear=False)
    for s, n in ((-1, "Left"), (1, "Right")): r.add(n + "Tail", "Root", (s * .46, -.58, 6.78), limits=dict(x=(-80, 95), y=(-30, 30), z=(-40, 40)), r=.14, dangle=dict(stiff=.85, damp=.22, hang=.55, max=60))
    for k, (p, ln) in STRINGS.items(): r.add(k, "RightHand", p, limits=dict(x=(-1100, 1100), y=(-1100, 1100), z=(-1100, 1100)), r=.08, open=True, dangle=dict(stiff=.5, damp=.12, hang=1, max=170, clear=False)); r.j[k]["len"] = ln
    return r


# ---------------------------------------------------------------- paints
def paints():
    st = style("toybox", k=1.5, pal=dict(red=RED, blue=BLUE, cream=CREAM, hot="#c9fff5", mid="#2fe0cd", cool="#0a7a83"), look=Look(ao=.60, cav=.48, edge=.40, top=.16, cool=(.92, .98, 1.06), relief=.40)); bare = dict(metal="#8a5f38", primer="#38210f", rust="#6b4423")
    p = dict(cream=st("tin", 3, base=CREAM, chip=.34, fade=.15, **bare), red=st("tin", 5, base=RED, chip=.36, fade=.22, **bare), blue=st("tin", 7, base=BLUE, chip=.34, fade=.20, **bare), iron=st("metal", 6, base="#4b4a4c", rusty=.5, shine="#b9b6ae"), brass=st("verdigris", 4, base="#a87a38", amount=.24, green="#4c7f70", dark="#33240f", shine="#e6c785"),
             dark=st("plain", 1, base="#17120f"), bone=st("tin", 9, base="#e8dfc4", chip=.30, fade=.1, **bare), rope=st("rope", 2, base="#d9c493", dark="#6b5230", twist=2.4), glow=st("glow", 2, freq=1.1), eye=st("glow", 2, hot="#d4fff6", mid="#46ead7", cool="#14a5a2", freq=.8), shaving=st("wood", 8, base="#d0a56c", dark="#8a5d31", light="#f0d9a8"))
    return st, p


def wood(st, axis, seed=2, **k): return st("wood", seed, axis=tuple(unit(np.asarray(axis, float))), **{**WOOD, **k})
def around(c, axis, front=(0, 1, 0)): R = np.asarray(frame(axis, front), F); c = np.asarray(c, F); return lambda P: (lambda q: np.arctan2(q[:, 1], q[:, 0]))((P - c) @ R)
def along(a, b): a, x = np.asarray(a, F), unit(np.asarray(b, float) - a).astype(F); return lambda P: (P - a) @ x
def paned(a, b, front, n, one, other, ph=0.0): g = around(a, np.asarray(b) - a, front); return blend(one, other, lambda P, N, c: step(-.16, .16, np.sin(g(P) * n / 2 + ph)))


def turned(a, b, prof, n=10):
    """Lathe work with the profile in studs from a."""
    L = np.linalg.norm(np.asarray(b, float) - a); return M.lathe(a, b, [(t / L, r) for t, r in prof], n)


def puff(a, b, prof, n=8, deep=.10):
    """Fluted balloon sleeve: every second edge is drawn in."""
    a, b = np.asarray(a, float), np.asarray(b, float); R = np.asarray(frame(b - a, (0, 1, 0)), float); x = unit(b - a)
    return M.loft([[a + x * t + R @ A(q * np.cos(np.pi * i / n), q * np.sin(np.pi * i / n), 0) for i in range(2 * n) for q in [r * (1 if i % 2 else 1 - deep)]] for t, r in prof])


def eye_screw(p, d, side, r=.17, h=.22):
    p, d = np.asarray(p, float), unit(np.asarray(d, float)); return M.rod(p - d * .10, p + d * h, .055, n=5) + M.ring(p + d * (h + r * .8), r, .055, side, 8, 4)


def stump(cr, part, p, pts, st, r=.062):
    """Cut cord that still stands up from its eye-screw; the frayed end has gone teal."""
    q = [np.asarray(p, float) + A(*x) for x in pts]; e, d = q[-1], unit(q[-1] - q[-2]); top = q[-1][2]; path = spline(q, 2)
    m = M.ball(q[0], r * 2.1, 6, 4) + M.sweep(path, [r] * len(path), 5) + sum((M.spike(e - d * .06, e + unit(d + A(*k)) * L, r * .62, 4) for k, L in (((.45, .1, 0), .30), ((-.35, .3, .1), .36), ((0, -.45, 0), .26))), None)
    c = st("rope", 2, base="#dccb9f", dark="#6b5230", twist=8); cr.add(part, m, over(c, lambda P, N, cc, col: mix(col, H("#4ff0dc"), step(.42, .06, np.linalg.norm(P - (e + d * .12).astype(F), axis=1) - .10))), crease=50)


# ---------------------------------------------------------------- head
def head(cr, p, st):
    def shape(P):
        q = face(P); a = sym(q); d = ellipsoid(q, (0, .40, 1.66), (1.08, 1.20, 1.18)); d = smin(d, box(q, (0, .80, .62), (.84, .64, .86), .22), .30)
        d = smin(d, ellipsoid(a, (.78, 1.12, .92), (.36, .44, .27)), .16)                        # cheekbones
        d = smin(d, capsule(a, (.10, 1.62, 1.52), (.80, 1.24, 1.78), .22, .13), .12)              # brow, a hard V
        d = smin(d, ellipsoid(a, (.26, 1.44, .52), (.46, .26, .22)), .10)                         # upper lip
        d = sub(d, ellipsoid(a, (.47, 1.66, 1.20), (.40, .42, .33)), .06)                         # eye hollows
        d = sub(d, capsule(a, (.40, 1.72, .84), (.80, 1.52, .30), .085), .05)                     # folds from nose to mouth
        d = sub(d, cyl(q, (.47, 1.0, 1.20), (.47, 2.2, 1.20), .30), .02)                          # its right eye was drilled out
        d = smin(d, curve(q, [(0, 1.42, 1.56), (0, 1.92, 1.22), (.03, 2.40, .98), (.07, 2.70, .58), (.06, 2.62, .24)], [.17, .25, .30, .23, .09]), .09)
        return sub(d, box(q, (0, 1.30, -.12), (.635, 1.45, .46)), .02)                            # room for the jaw
    def colour(P, N, c, col):
        q = face(P); x, y, z = q.T; f = step(.5, .9, y)
        for s in (1, -1): col = mix(col, H(RED), step(.31, .25, np.hypot(x - s * .84, (z - .82) * 1.05)) * f * .85)            # rouge, stamped on
        col = mix(col, H(RED), step(1.98, 2.10, y + .25 * (z - .9)) * .92)                        # nose
        col = mix(col, H("#8c2a24"), step(.045, .02, np.abs(z - .40)) * step(.74, .66, np.abs(x)) * f)                         # lip line
        for k, (h, w) in enumerate(((2.16, .80), (2.36, .66), (2.54, .46))): col = line(col, z - h - .07 * np.cos(x * 3.4 + k), .024, dark="#5a3a20", amt=.75 * f.astype(F) * step(w, w - .15, np.abs(x)))[...] if False else mix(col, H("#5a3a20"), step(.040, .015, np.abs(z - h - .07 * np.cos(x * 3.4 + k))) * step(w, w - .15, np.abs(x)) * f * .8)
        r = np.hypot(x - .47, z - 1.20); col = mix(col, H("#22130a"), step(.40, .31, r) * f * .92)                             # charred rim of the drilled eye
        cr_ = .47 + (z - 1.3) * .10 + .13 * np.sin(z * 7.0) + .06 * np.sin(z * 17); w = .035 + .055 * np.clip((z - 1.4) / 1.4, 0, 1); d = np.abs(x - cr_); on = step(1.40, 1.55, z)
        col = mix(col, H("#1c0f08"), step(w + .05, w, d) * on); col = mix(col, H("#46f0dc"), step(w * .55, w * .25, d) * on * step(2.95, 2.5, z))              # the split from eye to crown
        mouth = step(.655, .63, np.abs(x)) * step(.36, .33, z) * step(.05, .0, -N @ HM[:, 2].astype(F) * 0 + 0 * x + .0) ; inside = step(.55, .75, np.maximum(-N @ HM[:, 2].astype(F), -N @ HM[:, 1].astype(F) * 0 + 0 * x)) * step(.70, .62, np.abs(x)) * step(.42, .38, z)
        col = mix(col, H("#1a0f0b"), inside * .95); return col
    cr.add("Head", shape, over(p["cream"], colour), tris=1750, crease=42, uv=1.45, focus=lambda P: step(.6, 1.1, face(P)[:, 1]))
    # teeth: loose blocks, one gone
    cr.add("Head", sum((M.box(hp(x, 1.50, .24), (w, .20, h), 0, HM @ np.asarray(rot(180, 0, r), float), .86) for x, w, h, r in ((-.45, .27, .36, 3), (-.16, .27, .42, -2), (.14, .27, .36, 0))), None), p["bone"], crease=30)
    # its left eye is only painted: a ball with a lid that will not open
    c = hp(-.47, 1.40, 1.20); ball_ = face
    def painted(P, N, cc):
        q = face(P) - A(-.47, 1.40, 1.20).astype(F); col = p["bone"](P, N, cc); r = np.hypot(q[:, 0] - .03, q[:, 2] + .05); f = step(0, .1, q[:, 1]); col = mix(col, H("#2d5876"), step(.18, .155, r) * f); col = mix(col, H("#120d0a"), step(.10, .08, r) * f); return mix(col, H(BLUE) * .9, step(-.02, .02, q[:, 2] - .03 + .22 * q[:, 0]))
    cr.add("Head", M.ball(c, .31, 10, 6, HM @ np.asarray(rot(90, 0, 0), float)), painted, crease=60)
    cr.add("Head", M.sweep([hp(-.47 + .35 * np.cos(t), 1.40 + .06 + .33 * abs(np.sin(t)) * .9, 1.245 + .10 * np.sin(t) * 0 - .22 * .35 * np.cos(t)) for t in np.linspace(0, np.pi, 7)], .045, 4), p["blue"])
    # eyebrows: two thick wedges, the left one slipped
    for s, dz, tilt in ((1, 0, 27), (-1, .17, 9)):
        R = HM @ np.asarray(rot(0, -s * tilt, 0), float) @ np.asarray(rot(0, 0, -s * 24), float); cr.add("Head", M.box((0, 0, 0), (.98, .24, .26), .06).at(hp(s * .56, 1.60, 1.74 + dz), R), p["dark"], crease=25)
    for s in (1, -1): cr.add("Head", disc(hp(s * .98, .42, 1.02), HM @ A(s, .10, 0), .44, .22, 12, .07, .06), bands(p["cream"], p["red"], lambda P: np.hypot(face(P)[:, 1] - .42, face(P)[:, 2] - 1.02), [(-1, .20)]))         # turned ears
    top = hp(-.05, .35, 2.80); cr.add("Head", M.lathe(top - HM[:, 2] * .12, top + HM[:, 2] * .10, [(0, .34), (.5, .34), (1, .20)], 10) + eye_screw(top, HM[:, 2], HM @ A(.3, 1, 0), .18, .16), p["iron"])
    # what is left of its hair: curls of planed wood
    for i, (s, y, z, r, ln, tw) in enumerate(((1, .10, 1.62, .40, 1.5, 20), (1, -.35, 1.10, .46, 1.6, -5), (1, -.10, .55, .34, 1.4, -30), (-1, .10, 1.60, .44, 1.6, 15), (-1, -.35, 1.05, .40, 1.5, -10), (-1, -.05, .52, .36, 1.5, -35))):
        o = A(s * (.86 if z > 1.4 else .80), y, z); out = unit(A(s, -.55, .25)); up = unit(A(-.1 * s, -.25, 1)); nrm = unit(np.cross(out, up)); up = np.cross(nrm, out); path = []
        for t in np.linspace(0, 1, 13):
            a = np.radians(tw) + t * 2 * np.pi * ln * .82; q = r * (1 - .72 * t); path.append(o + out * (r * .95 + q * np.sin(a - 1.2) * 1.0) + up * (q * np.cos(a - 1.2) * -1.0) + nrm * .25 * t)
        cr.add("Shavings", M.sweep([NJ + HM @ q for q in path], 1.0, sec=[(-.15, -.035), (.15, -.035), (.15, .035), (-.15, .035)], ref=HM @ nrm), p["shaving"], on="Head", crease=60)

    # jaw: a slab in two slots, like a ventriloquist's doll
    J = lambda P: smin(box(face(P), (0, .98, -.12), (.56, .72, .34), .10), ellipsoid(face(P), (0, 1.60, -.40), (.46, .36, .36)), .16)
    trough = lambda P: sub(J(P), box(face(P), (0, .85, .30), (.38, .62, .20)), .02)
    def jc(P, N, c, col):
        q = face(P); col = mix(col, H("#1a0f0b"), step(.10, .13, q[:, 2]) * step(.45, .40, np.abs(q[:, 0])) * step(1.60, 1.50, q[:, 1])); col = mix(col, H("#8c2a24"), step(.05, .025, np.abs(q[:, 2] - .12)) * step(1.35, 1.5, q[:, 1])); return line(col, np.hypot(q[:, 0], (q[:, 2] + .42) * .8) - .20, .022, dark="#5a3a20", amt=.7)
    cr.add("Jaw", trough, over(p["cream"], jc), tris=460, crease=42, uv=1.3)
    cr.add("Jaw", sum((M.box(hp(x, 1.52, .30), (w, .20, h), 0, HM @ np.asarray(rot(0, 0, r), float), .84) for x, w, h, r in ((-.38, .24, .30, 0), (-.12, .25, .34, 4), (.38, .25, .32, -3))), None), p["bone"], crease=30)
    def pupil(P, N, c):
        q = face(P); r = np.hypot(q[:, 0] - .47, q[:, 2] - 1.20); col = mix(p["eye"](P, N, c), H("#0b6f78"), step(.17, .27, r) * .75); return mix(mix(col, H("#07464e"), step(.125, .105, r)), H("#e6fffa"), step(.065, .045, r))
    cr.add("Glow_Eye", M.ball(hp(.47, 1.30, 1.20), (.27, .12, .27), 10, 6, HM), pupil, on="Head")


# ---------------------------------------------------------------- body
def torso(cr, p, st):
    o = A(0, 0, 0); z = A(0, 0, 1); w = wood(st, (0, 0, 1), 4); g = around(o, z)
    flange = lambda z0, z1, r: turned(z * z0, z * z1, [(0, r - .10), (.09, r), (z1 - z0 - .09, r), (z1 - z0, r - .10)], 18)
    rim_ = lambda P: np.hypot(P[:, 0], P[:, 1]); fl = bands(w, p["cream"], rim_, [(.98, 1.18)])
    cr.add("UpperTorso", flange(6.86, 7.16, 1.38) + flange(8.72, 9.02, 1.42), bands(fl, p["red"], rim_, [(1.30, 2)], line_col=None), crease=34)
    coil = lambda z0, n, r: turned(z * z0, z * (z0 + n * .21), [q for i in range(n) for q in ((i * .21 + .012, r - .08), (i * .21 + .06, r + .02 * (i % 2)), (i * .21 + .155, r + .02 * (i % 2)))] + [(n * .21 - .005, r - .08)], 14)
    tilted = lambda P, N, c: st("rope", 3, base=THREAD, dark="#4b3820", twist=3.4, axis=(1, .2, .3))(P, N, c)
    cr.add("UpperTorso", coil(7.10, 3, 1.14) + coil(8.30, 2, 1.16), p["rope"], crease=70)
    cr.add("UpperTorso", M.rod(z * 7.0, z * 8.9, .76, n=10), p["dark"])
    for c, ax, r in ((7.98, (.17, .12, 1), 1.03), (8.10, (-.20, .05, 1), 1.05), (7.92, (.02, -.25, 1), 1.04)): cr.add("UpperTorso", M.ring(z * c, r, .062, ax, 14, 4), p["rope"], crease=70)         # the last threads across the gap
    cr.add("Weak_Spool", turned(z * 7.62, z * 8.40, [(0, .86), (.12, .96), (.66, .96), (.78, .86)], 14), p["glow"], on="UpperTorso")
    # shoulders: a coat hanger on a post
    hang = [(-1.95, 0, 9.20), (-1.32, 0, 9.44), (-.62, -.03, 9.60), (0, -.05, 9.66), (.62, -.03, 9.60), (1.32, 0, 9.44), (1.95, 0, 9.20)]
    cr.add("UpperTorso", skin([(A(*q), r, h, 3) for q, r, h in zip(hang, (.20, .26, .30, .34, .30, .26, .20), (.20, .24, .26, .28, .26, .24, .20))], 8, side=(0, 1, 0)), wood(st, (1, 0, 0), 6), crease=40)
    cr.add("UpperTorso", turned(z * 8.92, z * 9.70, [(0, .52), (.14, .42), (.30, .30), (.78, .26)], 10) + M.rod(A(0, 0, 9.45), NJ, .27, .30, n=8), w); cr.add("UpperTorso", M.ball(NJ, .44, 10, 5), w)
    for s in (1, -1): cr.add("UpperTorso", M.ball(RS * A(s, 1, 1), .42, 8, 5), wood(st, (1, 0, 0), 6))
    # waistcoat: two shells of painted wood, open in front and behind
    for s, n in ((1, "Right"), (-1, "Left")):
        ang = np.radians((21, 36, 55, 78, 102, 124)); rows = []
        for h, r, dip in ((9.12, 1.44, 0), (8.62, 1.60, 0), (7.80, 1.56, 0), (7.10, 1.56, 0), (6.62, 1.80, 1)): rows.append([A(s * r * np.sin(a), r * np.cos(a) * .98, h - dip * (.52 * np.clip(1 - i / 2.2, 0, 1) + (.25 if i == 5 else 0)) - (.36 if h > 9 and i in (2, 3, 4) else 0)) for i, a in enumerate(ang)])
        G = np.array(rows); m = sheet(G if s < 0 else G[:, ::-1], .15); a_ = lambda P, s=s: np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 1])); low = lambda P: P[:, 2] - 5.62 - .55 * step(20, 62, np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 1])))
        cloth_ = blend(p["red"], p["cream"], lambda P, N, c, s=s: step(.10, .055, np.abs(((a_(P) + 4) / 17 + .5) % 1 - .5) * .46) * .9 * step(.4, .5, np.hypot(P[:, 0], P[:, 1]) - 1.05))
        cr.add("Armor_%sWaistcoat" % n, m, bands(cloth_, p["blue"], lambda P: np.minimum(a_(P) - 19, 127 - a_(P)) * .03, [(-9, .17)]), on="UpperTorso", crease=36)
        e = [G[k][0] * A(1.03, 1.03, 1) for k in range(5)]
        if s > 0: cr.add("Armor_RightWaistcoat", sum((M.lathe(q * A(1, 1, 1) + unit(q * A(1, 1, 0)) * .02, q + unit(q * A(1, 1, 0)) * .17, [(0, .17), (.6, .17), (1, .09)], 8) for q in (A(.78, 1.40, 8.42), A(.77, 1.37, 7.80), A(.77, 1.37, 7.18))), None), p["brass"])
    # crooked wooden bow tie
    R = np.asarray(rot(-14, 13, 0), float); c = A(.10, 1.36, 9.10); wing = [(.10, .13), (.92, .42), (1.0, 0), (.92, -.42), (.10, -.13)]; q_ = lambda P: (P - c.astype(F)) @ R.astype(F)
    dots_ = lambda P, N, cc: step(.11, .08, np.hypot(((q_(P)[:, 0] / .36 + .5) % 1 - .5) * .36, ((q_(P)[:, 2] / .36 + .5) % 1 - .5) * .36))
    cr.add("UpperTorso", M.plate(wing, .20, c, R, ch=.05) + M.plate([(-x, z_) for x, z_ in wing], .20, c, R, ch=.05), blend(p["blue"], p["cream"], dots_), crease=30); cr.add("UpperTorso", M.box(c, (.30, .34, .36), .06, R), p["red"], crease=30)
    cr.add("UpperTorso", M.rod(c - R[:, 1] * .05, A(0, .2, 9.0), .10, n=6), p["iron"])

    # hips: the seat of the breeches, a rope for a belt
    cr.add("LowerTorso", rings([(5.28, 0, -.02, .70, .46), (5.52, 0, -.02, 1.04, .72), (5.95, 0, -.02, 1.12, .80), (6.45, 0, 0, 1.02, .78), (6.76, 0, 0, .94, .76), (7.28, 0, 0, .76, .70)], 16, 2.4), p["blue"], crease=40)
    belt = [A(1.03 * np.cos(t), .85 * np.sin(t), 6.60 + .07 * np.sin(3 * t)) for t in np.linspace(0, 2 * np.pi, 16, endpoint=False)]; cr.add("LowerTorso", M.sweep(belt, .115, 5, True, ref=(0, 0, 1)), p["rope"], crease=70)
    k = A(.48, .82, 6.56); cr.add("LowerTorso", M.ball(k, .19, 8, 5) + tube([k, k + A(.10, .10, -.4), k + A(.02, .06, -.95)], [.09, .08, .11], 5) + tube([k, k + A(-.16, .10, -.3), k + A(-.24, .08, -.62)], [.09, .08, .10], 5), p["rope"], crease=60)


# ---------------------------------------------------------------- limbs
def arms(cr, p, st):
    for n, (S, E, W_), s in (("Right", (RS, RE, RW), 1), ("Left", (LS, LE, LW), -1)):
        x = unit(E - S); L = np.linalg.norm(E - S); a = S - x * .34; wd = wood(st, x, 11 + s)
        cr.add(n + "UpperArm", turned(S, E, [(0, .30), (.9, .30), (1.25, .24), (1.45, .31), (L - .5, .26), (L - .32, .34), (L, .30)], 10), wd, crease=60); cr.add(n + "UpperArm", M.ball(E, .40, 10, 6), wd)
        cr.add(n + "UpperArm", puff(a, E, [(0, .34), (.12, .60), (.55, .80), (.95, .72), (1.28, .44)], 9), paned(a, E, (0, 1, 0), 9, p["blue"], p["cream"]), crease=44)
        cr.add(n + "UpperArm", turned(a + x * 1.22, E, [(0, .40), (.05, .50), (.20, .50), (.25, .38)], 14), p["red"])
        pin = unit(np.cross(x, unit(W_ - E))); cr.add(n + "UpperArm", M.rod(E - pin * .48, E + pin * .48, .12, n=6), p["iron"])
        y = unit(W_ - E); L2 = np.linalg.norm(W_ - E); wf = wood(st, y, 15 + s)
        cr.add(n + "LowerArm", turned(E, W_, [(0, .30), (.42, .30), (.55, .22), (.70, .22), (.80, .33), (1.05, .37), (1.55, .31), (L2 - .52, .22), (L2 - .42, .31), (L2 - .26, .31), (L2 - .14, .20), (L2 + .18, .20)], 10), wf, crease=60); cr.add(n + "LowerArm", M.ball(E, .34, 8, 5), wf)
        cr.add(n + "LowerArm", turned(E + y * .86, W_, [(0, .355), (.03, .385), (.20, .385), (.23, .35)], 10), p["red"])
        cr.add(n + "LowerArm", turned(W_ - y * .62, W_, [(0, .22), (.10, .52), (.17, .50), (.30, .20)], 12), p["cream"], crease=30)            # frilled cuff
    up = A(0, 0, 1); q = LE + A(0, 0, .34); cr.add("LeftUpperArm", eye_screw(q, up, (0, 1, 0)), p["iron"]); stump(cr, "LeftUpperArm", q + up * .36, [(0, 0, 0), (.05, .02, .45), (-.05, .06, .90), (.06, .10, 1.45)], st)

    # right hand: closed round the handle
    t = unit((RW - GRIP) - BU * ((RW - GRIP) @ BU)); s_ = np.cross(BU, t); R = np.stack([s_, BU, t], 1); wd = wood(st, BU, 21); B = lambda c, size, ch=.05: M.box((0, 0, 0), size, ch).at(GRIP + R @ A(*c), R)
    m = B((.02, 0, .42), (.86, .98, .30), .07) + B((.45, 0, .08), (.24, .94, .74), .06)
    for i in range(4): m = m + B((.06, -.375 + .25 * i, -.44), (.84, .22, .28), .04) + B((-.42, -.375 + .25 * i, -.14), (.25, .21, .66), .0)
    cr.add("RightHand", m + B((-.30, .52, .30), (.34, .26, .60), .05), wd, crease=30); cr.add("RightHand", M.rod(RW - unit(GRIP - RW) * .20, GRIP + t * .38, .25, .32, n=8), wd)

    # left hand: long, limp, jointed fingers
    y = unit(LW - LE); d = unit(A(.03, .16, -1)); w_ = unit(np.cross(d, unit(A(-.62, .78, 0)))); f = np.cross(d, w_); R = np.stack([w_, f, d], 1); f_ = 1.22; wd = wood(st, d, 23); B = lambda c, size, ch=.0, r=(0, 0, 0), tp=1.0: M.box((0, 0, 0), size, ch, None, tp).at(LW + R @ A(*c) * f_, R @ np.asarray(rot(*r), float), f_)
    cr.add("LeftHand", M.ball(LW, .27, 8, 5) + B((0, 0, .58), (.94, .34, .84), .08, tp=1.1), wd, crease=30); fin = None
    for i, (x, L, sp, cu) in enumerate(((-.36, .56, -9, 10), (-.12, .66, -3, 16), (.13, .64, 4, 8), (.36, .50, 11, 20))):
        q = A(x, 0, .98); r1, r2 = np.asarray(rot(cu, sp, 0), float), np.asarray(rot(cu * 2.8, sp * 1.4, 0), float)
        for r_, ln, wd_ in ((r1, L, .205), (r2, L * .92, .175)):
            e = q + r_ @ A(0, 0, ln); fin = M.loft([[LW + R @ (c + r_ @ A(a * k, b * k, 0)) * f_ for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c, k in ((q - r_ @ A(0, 0, .05), wd_ * .42), (q + r_ @ A(0, 0, ln * .25), wd_ * .62), (e - r_ @ A(0, 0, .10), wd_ * .56), (e, wd_ * .40))]) + fin; q = e
    q = A(.44, .05, .42)
    for r_, ln in ((np.asarray(rot(12, 42, 0), float), .50), (np.asarray(rot(28, 14, 0), float), .48)): e = q + r_ @ A(0, 0, ln); fin = fin + M.loft([[LW + R @ (c + r_ @ A(a * k, b * k, 0)) * f_ for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c, k in ((q, .10), (q + r_ @ A(0, 0, ln * .3), .125), (e, .085))]); q = e
    cr.add("LeftHand", fin, wd, crease=30); cr.add("LeftHand", M.rod(LW + R @ A(-.53, 0, .93) * f_, LW + R @ A(.53, 0, .93) * f_, .085, n=6), p["iron"])


def legs(cr, p, st):
    HI, KN, AN = cr.rig.at("RightUpperLeg").astype(float), cr.rig.at("RightLowerLeg").astype(float), cr.rig.at("RightFoot").astype(float)
    x = unit(KN - HI); L = np.linalg.norm(KN - HI); a = HI - x * .30; wd = wood(st, x, 31)
    cr.pair("*UpperLeg", turned(HI, KN, [(0, .32), (1.0, .30), (1.35, .27), (L - .62, .25), (L - .46, .35), (L, .30)], 10), wd, crease=60); cr.pair("*UpperLeg", M.ball(KN, .42, 10, 6), wd)
    cr.pair("*UpperLeg", puff(a, KN, [(0, .38), (.14, .62), (.60, .80), (1.06, .74), (1.42, .44)], 9), paned(a, KN, (0, 1, 0), 9, p["blue"], p["cream"], 1.2), crease=44)
    cr.pair("*UpperLeg", turned(a + x * 1.36, KN, [(0, .40), (.05, .50), (.21, .50), (.26, .38)], 13), p["red"])
    y = unit(AN - KN); L2 = np.linalg.norm(AN - KN); wf = wood(st, y, 33)
    cr.pair("*LowerLeg", turned(KN, AN, [(0, .31), (.46, .31), (.58, .22), (.74, .22), (.86, .33), (1.15, .38), (1.75, .30), (L2 - .30, .22), (L2 - .18, .32), (L2 + .02, .32), (L2 + .16, .22)], 10), wf, crease=60); cr.pair("*LowerLeg", M.ball(KN, .35, 8, 5), wf)
    cr.pair("*LowerLeg", turned(KN + y * .98, AN, [(0, .37), (.03, .40), (.22, .40), (.25, .37)], 10), p["red"])
    cr.pair("*UpperLeg", M.rod(KN - A(.50, 0, 0), KN + A(.50, 0, 0), .13, n=6), p["iron"])                     # the peg the knee turns on
    k = KN + A(0, .38, .10); cr.pair("*UpperLeg", eye_screw(k, (0, 1, .35), (1, 0, 0)), p["iron"])
    for s, n in ((-1, "Left"), (1, "Right")): q = k * A(s, 1, 1) + unit(A(0, 1, .35)) * .36; stump(cr, n + "UpperLeg", q, [(0, 0, 0), (.02 * s, .10, .40), (-.05, .02, .80), (.05 * s, .08, 1.10 if s > 0 else 1.32)], st)
    # clogs
    T = np.asarray(rot(0, 0, -13), float); o = A(AN[0], AN[1], 0); put = lambda m: m.at(o, T)
    body = rings([(-.78, 0, .44, .30, .24), (-.60, 0, .52, .50, .38), (-.10, 0, .60, .56, .46), (.42, 0, .60, .64, .46), (.95, .02, .54, .72, .40), (1.42, .04, .52, .62, .36), (1.72, .05, .58, .38, .27), (1.86, .05, .66, .16, .14)], 14, 2.6, axis="y")
    cr.pair("*Foot", put(body), over(st("tin", 12, base=RED, chip=.22, fade=.22, metal="#8a5f38", primer="#38210f", rust="#6b4423"), lambda P, N, c, col: mix(col, H(CREAM), step(.05, .02, np.abs(((P - o.astype(F)) @ T.astype(F))[:, 1] - .92 - .20 * np.cos(2.2 * P[:, 2]))) * .85)), crease=42)
    out = [(-.36, -.78), (.36, -.78), (.54, -.50), (.52, .1), (.70, .85), (.62, 1.36), (.34, 1.62), (-.26, 1.62), (-.56, 1.36), (-.66, .85), (-.50, .1), (-.54, -.50)]
    cr.pair("*Foot", put(M.loft([[A(q[0], q[1], h) for q in out] for h in (0, .24)])), wood(st, (0, 1, 0), 35), crease=30)
    cr.pair("*Foot", put(M.lathe(A(0, .02, .86), A(0, .02, 1.10), [(0, .50), (.6, .50), (1, .38)], 12)), p["cream"], crease=30); cr.pair("*Foot", M.ball(AN, .30, 8, 5), p["dark"])


# ---------------------------------------------------------------- the control bar
def tails(cr, p, st):
    """Two long coat tails, all that is left of the coat behind."""
    for s, n in ((-1, "Left"), (1, "Right")):
        J = cr.rig.at(n + "Tail").astype(float); G = []
        for h, y, w0, w1 in ((.22, -.02, -.34, .30), (-.55, -.20, -.36, .44), (-1.5, -.30, -.33, .58), (-2.45, -.42, -.24, .70), (-3.25 - (.45 if s < 0 else 0), -.46, .10, .62)): G.append([J + A(s * (w0 + (w1 - w0) * u), y - .22 * (1 - (2 * u - 1) ** 2), h + (.22 * u if h < -3 else 0)) for u in (0, .5, 1)])
        G = np.array(G) if s > 0 else np.array(G)[:, ::-1]; edge = lambda P, s=s, J=J: np.minimum(.72 - .06 * (P[:, 2] - J[2] + 2.6) - s * (P[:, 0] - J[0]), P[:, 2] - J[2] + 3.2 + (.45 if s < 0 else 0))
        cr.add(n + "Tail", sheet(G[:, ::-1], .13), bands(p["blue"], p["red"], lambda P: P[:, 2] + .55 * s * P[:, 0], [(3.7, 3.95), (4.10, 4.20)]), crease=40); cr.add(n + "Tail", M.rod(J - A(.26, 0, 0), J + A(.26, 0, 0), .15, n=6), p["iron"])


# ---------------------------------------------------------------- the control bar
def bar(cr, p, st):
    wd = wood(st, BU, 41); a, b = GRIP - BU * 2.0, GRIP + BU * 4.1; n = "Weapon_Crossbar"
    cr.add(n, turned(a, b, [(0, .16), (.10, .30), (.34, .33), (.50, .22), (.62, .24), (1.05, .24), (1.30, .20), (2.75, .20), (2.86, .30), (3.02, .30), (3.12, .21), (4.0, .22), (4.5, .24), (4.62, .33), (4.80, .33), (4.9, .27), (5.8, .27), (6.1, .20)], 10), bands(wd, p["red"], along(a, b), [(-1, .46), (2.80, 3.07), (4.56, 4.86)]), on="RightHand", crease=38)
    S = np.linspace(-1, 1, 13); cr.add(n, skin([(yoke(s), .30 - .10 * abs(s), .25 - .07 * abs(s), 4) for s in S], 8, side=BU), bands(p["red"], p["cream"], lambda P: np.abs((P - YOKE.astype(F)) @ BE.astype(F)), [(.62, .82), (1.02, 1.12), (2.06, 2.26)]), crease=34)
    for s in (1, -1):                                                              # iron shoes, ground to points
        q = [yoke(s * k) for k in (.90, 1.0)]; d = unit(q[1] - q[0]); e = q[1] + d * .15; cr.add(n, skin([(q[0], .245, .225, 4), (q[1], .235, .215, 4), (e + d * .10, .18, .17, 4), (e + d * .50 - BW * .10, .035, .035, 4)], 8, side=BU), p["iron"], crease=30)
    cr.add(n, skin([(rock(s), .23 - .06 * abs(s), .19 - .04 * abs(s), 4) for s in np.linspace(-1, 1, 9)], 8, side=BU), bands(p["blue"], p["cream"], lambda P: np.abs((P - ROCK.astype(F)) @ RE2.astype(F)), [(.98, 1.14)]), crease=34)
    for c, e, h in ((YOKE, BE, .50), (ROCK, RE2, .40)):                                # lashings, crossed over each joint
        w = np.cross(e, BU)
        for s in (1, -1): x = unit(BU + e * s); cr.add(n, M.sweep([c + frame(x) @ A(h * np.cos(t), h * .86 * np.sin(t), 0) for t in np.linspace(0, 2 * np.pi, 9, endpoint=False)], .115, sec=[(-1.7, -.6), (1.7, -.6), (1.7, .6), (-1.7, .6)], closed=True, ref=x), p["rope"], crease=70)
    q = GRIP + BU * 4.0; hk = [q, q + BU * .30, q + BU * .50 + BW * .16, q + BU * .40 + BW * .36, q + BU * .10 + BW * .42, q - BU * .12 + BW * .32]; cr.add(n, tube(hk, [.13, .13, .12, .11, .09, .05], 6, steps=2), p["iron"], crease=60)
    for i, (k, (c, ln)) in enumerate(STRINGS.items()):
        cr.add(n, M.ring(c - A(0, 0, .30) * (1 if i < 2 else .75), .15, .05, BU, 8, 3) , p["iron"])
        e = c - A(0, 0, ln); w = .10 * (-1) ** i; path = spline([c - A(0, 0, .02), c + A(w, .04, -ln * .30), c + A(-w, -.05, -ln * .62), e], 2); m = M.sweep(path, .068, 4) + M.ball(c - A(0, 0, .52), .13, 6, 4)
        if i in (0, 3): m = m + M.ring(e - A(0, 0, .20), .20, .055, (.3, 1, 0), 10, 4)                                                                              # one still has its ring
        else: m = m + M.ball(e, .12, 6, 4) + sum((M.spike(e, e + unit(A(x, y, -1)) * L, .05, 4) for x, y, L in ((.3, .1, .42), (-.35, .15, .36), (.05, -.35, .46))), None)
        cr.add(k, m, over(st("rope", 2, base="#dccb9f", dark="#6b5230", twist=8), lambda P, N, cc, col, e=e: mix(col, H("#4ff0dc"), step(.30, .0, P[:, 2] - e[2]) * (.0 if i in (0, 3) else .8))), crease=60)


def make():
    rig = build_rig(); st, p = paints(); np.random.seed(1)
    cr = Creature("Old Crossbar", rig, st, kind="boss", asym="its RIGHT eye is a drilled hole that glows, the left one is only painted; the control bar is in its RIGHT hand", clips=make_clips(rig), k=1.5, hero=dict(clip="slam", t=1.42, yaw=13, pitch=1, attack="slam", fill=.97))
    head(cr, p, st); torso(cr, p, st); arms(cr, p, st); legs(cr, p, st); tails(cr, p, st); bar(cr, p, st); return cr
