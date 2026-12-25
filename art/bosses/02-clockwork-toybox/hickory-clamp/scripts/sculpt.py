"""Hickory Clamp: a lever nutcracker carved as a long, low crocodile.  The upper jaw stands open at one end, the straight tail stands up at the other, and four bowed legs carry the flat body between them.
A rod runs along the back from the jaw to the works under the tail: when the tail beats down behind, the jaw shuts in front."""
from kit import *
from toylib import steel, brass, turned, H
from tinwork import closed, ccw, slab, A_, lamp
from woodwork import *
from rig import add_leg, Rig
from moves import make_clips

RED, BLUE, CREAM, OCHRE, INK, HICK, DARK, PALE = "#a33a2b", "#33607a", "#dccda4", "#b98a3c", "#20242a", "#8f5b2e", "#3d2412", "#caa06a"
PIN, OPEN = A_(0, 3.3, 4.55), 68.0                               # hinge of the jaw, and how far it stands open at rest
TP, BACK = A_(0, -8.1, 4.75), 78.0                              # pivot of the tail; it is drawn lying flat behind and stood up by this much
DR = A_(0, -6.1, 3.45)                                          # the turned drum the tail stands on
RJ = np.asarray(rot(OPEN, 0, 0), float); RT = np.asarray(rot(-BACK, 0, 0), float)
hd = lambda x, s, h: PIN + RJ @ A_(x, s, h)                      # a point of the closed jaw (s ahead of the pin, h above it), as it stands open
tl = lambda x, u, d: TP + RT @ A_(x, -u, d)                      # a point of the flat tail (u behind the pivot, d above it), as it stands up
wave = lambda y: .14 * np.sin((y - 4.4) * 1.35)                  # the mouth line runs in a slow curve, like a crocodile's
EYE, EX = (1.95, 1.08), 2.13                                      # on the jaw (ahead of the pin, above it), and how far out the eyeball sits
# an eye is a flat, slanting brow and a cornered cup behind the ball: seen in black it is a wedge with its point up and out, never a ball.  (x from the ball outwards, [(y, z) ...])
BROW = [(-.50, [(.74, .02), (.62, .44), (-.60, .60), (-.52, .10)]), (.24, [(.78, .25), (.64, .74), (-.58, .92), (-.52, .20)]), (.72, [(.48, .50), (.40, .93), (-.56, 1.08), (-.48, .34)]), (1.18, [(-.06, 1.08), (-.10, 1.20), (-.50, 1.26), (-.46, 1.10)])]
CUP = [(-.50, [(-.05, -.70), (-.32, -.64), (-.64, -.28), (-.66, .40), (-.05, .40)]), (.20, [(-.05, -.74), (-.32, -.68), (-.64, -.30), (-.66, .50), (-.05, .50)]), (.72, [(-.05, -.36), (-.30, -.34), (-.60, -.12), (-.62, .70), (-.05, .70)]), (1.02, [(-.12, .36), (-.25, .36), (-.54, .44), (-.55, 1.02), (-.14, 1.02)])]
LEGS = {"RightFront": ((1.95, .95, 3.30), (3.42, 1.30, 2.62), (2.95, 1.00, .70)), "RightHind": ((1.95, -4.55, 3.30), (3.48, -4.25, 2.66), (3.0, -4.70, .70))}


def J(m): return M.Mesh((m.V - PIN.astype(F)) @ RJ.T.astype(F) + PIN.astype(F), m.T)
def T(m): return M.Mesh((m.V - TP.astype(F)) @ RT.T.astype(F) + TP.astype(F), m.T)
def jp(p): return turned_back(p, PIN, RJ)
def tp(p): return turned_back(p, TP, RT)


def build_rig():
    r = Rig("quad", 12.0); r.size = dict(shoulder=5.0, head=1.4, H=12.0)
    r.add("Root", None, (0, -1.8, 3.4), "Body", dict(x=(-50, 50), y=(-60, 60), z=(-60, 60)), r=.6)
    r.add("Head", "Root", PIN, limits=dict(x=(-68, 42), y=(-3, 3), z=(-3, 3)), r=.6); r.heads.append(dict(neck=None, head="Head", jaw=None, lag=0.0, side=1))
    r.add("Jaw", "Root", (0, 3.55, 2.70), limits=dict(x=(-10, 12), y=(-6, 6), z=(-6, 6)), r=.5)
    r.add("Eyes", "Head", hd(0, *EYE), limits=dict(x=(-150, 150), y=(-40, 40), z=(-40, 40)), r=.2, level=True)
    r.add("Rod", "Head", hd(0, *LUG), limits=dict(x=(-120, 120), y=(-5, 5), z=(-5, 5)), r=.12)
    r.add("Drum", "Root", DR, limits=dict(x=(-3, 3), y=(-75, 135), z=(-3, 3)), r=.6)
    r.add("Tail", "Drum", TP, limits=dict(x=(-60, 135), y=(-4, 4), z=(-4, 4)), r=.45)
    wide = dict(x=(-150, 150), y=(-85, 85), z=(-150, 150))
    for n, ph in (("LeftHind", 0.0), ("LeftFront", .24), ("RightHind", .5), ("RightFront", .74)):
        q = LEGS["Right" + n.replace("Left", "").replace("Right", "")]; s = -1 if n[0] == "L" else 1; add_leg(r, n, "Root", *[(s * x, y, z) for x, y, z in q], (.55, .42, .30), 1.82, "Foot", "Thigh", "Shank", ph, limits=(wide, wide, wide))
    r.layers = [lambda name, t, T_, pose: pose.__setitem__("Rod", np.array([rod_angle(float(np.ravel(pose.get("Head", 0))[0])), 0.0, 0.0]))]
    return r


LUG, GUIDE = (-.35, 1.46), A_(0, -3.4, 4.86)


def rod_angle(h):
    """The rod always points through its guide on the back, whatever the jaw does."""
    R = np.asarray(rot(OPEN + h, 0, 0), float); L = PIN + R @ A_(0, *LUG); d = GUIDE - L; L0 = hd(0, *LUG); d0 = GUIDE - L0; a = np.degrees(np.arctan2(-d[2], -d[1])); a0 = np.degrees(np.arctan2(-d0[2], -d0[1])); return a - a0 - h


def paints():
    st = style("toybox", k=2.0, pal=dict(red=RED, blue=BLUE, cream=CREAM), look=Look(ao=.55, cav=.45, edge=.40, top=.14, relief=.35))
    p = dict(iron=steel("#6d6f70", 3), dark=st("plain", 1, base="#14100c"), brass=brass(4), claw=steel("#8d8a80", 6, rusty=.35), hick=timber(HICK, seed=1), hickz=timber(HICK, axis=(0, 0, 1), seed=2), pale=timber(PALE, "#5a3a1e", seed=3), palex=timber("#d9b47c", "#7a4e28", "#f1dcae", axis=(1, 0, 0), seed=4, dirt=.7), oakx=timber("#c8995c", "#66401f", "#ecd09c", axis=(1, 0, 0), seed=9, dirt=.7))
    p["cord"] = st("rope", 1); 
    for k, c in dict(red=RED, blue=BLUE, cream=CREAM, ochre=OCHRE).items(): p[k] = milk(c, seed=len(p))
    return st, p


# ---------------------------------------------------------------- body
def flank(P, N):
    """Painted sides: cream belly, a red line, blue above with rows of cut scales and a cream saw-tooth border."""
    y, z = P[:, 1], P[:, 2]; col = np.repeat(H(BLUE), len(P), 0).astype(F); u, w = y / .62, (z - 2.80) / .46; k = np.floor(w); a = (u + .5 * (k % 2)) % 1 - .5; f = w - k
    e = np.abs(np.hypot(a * 1.05, (1 - f) * .95) - .52); col = mix(col, H("#22465c"), step(.10, .30, f) * .0 + step(.62, .45, np.hypot(a, 1 - f)) * .55); col = mix(col, H(CREAM), step(.075, .045, e) * (z < 4.02))
    saw = 4.10 + .20 * np.abs(((y / .36) % 1) * 2 - 1); col = np.where((z > saw)[:, None], H(CREAM), col); col = np.where(((z > 4.02) & (z <= 4.10))[:, None], H(INK), col)
    col = np.where((z > 4.345)[:, None], H(RED), col); col = np.where((z > 4.40)[:, None], H("#7d4d28") * (.86 + .22 * noise(np.stack([np.floor(P[:, 0] / .37), y * 0, y * 0], 1).astype(F), 1.7, 3))[:, None], col); col = np.where(((z > 4.40) & (np.abs((P[:, 0] / .37) % 1 - .5) > .455))[:, None], H("#2a180c"), col); col = np.where((z < 2.80)[:, None], H(RED), col); col = np.where((z < 2.62)[:, None], H(CREAM), col); col = np.where((np.abs(z - 2.36) < .03)[:, None], H("#7a5c38"), col); return col


def body(cr, p):
    sec = [(1.78, 1.52, 1.90, 1.98, 4.42), (1.2, 1.55, 2.02, 1.92, 4.55), (-.35, 1.70, 2.36, 1.84, 4.66), (-2.95, 1.70, 2.36, 1.84, 4.66), (-4.1, 1.55, 2.00, 1.92, 4.52), (-4.62, 1.50, 1.90, 1.98, 4.42)]; R = []
    for y, wt, wm, zb, zt in sec: R.append([(x, y, z) for x, z in ((-wm + .34, zb), (wm - .34, zb), (wm - .04, zb + .42), (wm, zt - .85), (wt, zt - .12), (wt - .16, zt), (.44, zt), (.38, zt - .22), (-.38, zt - .22), (-.44, zt), (-wt + .16, zt), (-wt, zt - .12), (-wm, zt - .85), (-wm + .04, zb + .42))])
    cr.add("Body", M.loft(R), milk(BLUE, flank, seed=5, wear=.55), crease=30, detail=1.2)
    # the front end is cut down to a trough, with a cheek on each side for the pin
    F_ = [[(x, y, z) for x, z in ((-1.52, 1.95), (1.52, 1.95), (1.84, 2.35), (1.84, 3.22), (1.70, 3.32), (-1.70, 3.32), (-1.84, 3.22), (-1.84, 2.35))] for y in (1.5, 4.15)]; cr.add("Body", M.loft(F_), milk(BLUE, flank, seed=6), crease=30)
    ck = [(1.35, 2.55), (1.30, 4.30), (1.62, 5.10), (2.25, 5.72), (3.05, 5.95), (3.95, 5.82), (4.58, 5.25), (4.78, 4.45), (4.72, 3.55), (4.35, 2.75), (3.8, 2.45)]
    for s in (1, -1):
        cr.add("Body", slab(ck, s * 1.70, s * 2.30, .10), milk(BLUE, lambda P, N: np.where((np.abs(np.hypot(P[:, 1] - 3.3, P[:, 2] - 4.55) - 1.22) < .06)[:, None], H(CREAM), H(BLUE)), seed=7, wear=.6), crease=30)
        cr.add("Body", M.lathe(PIN + A_(s * 2.20, 0, 0), PIN + A_(s * 2.62, 0, 0), [(0, 1.06), (.62, 1.06), (1, .92)], 6), p["brass"], crease=25)
        cr.add("Weak_Pin", M.lathe(PIN + A_(s * 2.50, 0, 0), PIN + A_(s * 2.80, 0, 0), [(0, .80), (.72, .80), (1, .70)], 14), lamp(at=(3.3, 4.55), r=.95, seed=3), on="Body", crease=40)
        cr.add("Body", M.box(PIN + A_(s * 2.74, 0, 0), (.18, .34, 1.55), .03, np.asarray(rot(52, 0, 0), float)), p["iron"], crease=20)
    cr.add("Weak_Pin", M.rod(PIN - A_(2.45, 0, 0), PIN + A_(2.45, 0, 0), .78, n=14), pin_glow(PIN), on="Body", crease=40)
    # a split in the LEFT flank with the light behind it, clamped by three iron staples
    y0, z0, x0 = -1.65, 3.28, 2.36; up, dn = [(1.20, .02), (.95, .15), (.62, .10), (.40, .27), (.05, .17), (-.25, .31), (-.55, .16), (-.85, .24), (-1.22, .05)], [(-.92, -.10), (-.62, -.24), (-.30, -.13), (.0, -.28), (.34, -.14), (.66, -.25), (.95, -.08)]; ol = [(y0 + a, z0 + b + .10 * a) for a, b in up + dn]
    cr.add("Glow_Split", slab(ol, -(x0 - .25), -(x0 + .012), 0), lamp(at=(y0, z0), r=1.2, seed=6), on="Body")
    m = np.array(ol); c = m.mean(0)
    for i in range(len(ol)):
        a, b = m[i - 1], m[i]; o = (a + b) / 2 - c; o = o / np.linalg.norm(o) * A_(.35, 1); cr.add("Body", M.loft([[(-(x0 - .08), *a), (-(x0 - .08), *b), (-(x0 - .08), *((a + b) / 2 + o * .22))], [(-(x0 + .07 + .05 * (i % 3)), *(a * .75 + b * .25 - o * .04)), (-(x0 + .07 + .05 * (i % 3)), *(a * .25 + b * .75 - o * .04)), (-(x0 + .04), *((a + b) / 2 + o * .10))]]), p["pale"], crease=15)
    for q in (-.72, .08, .82):
        z1 = z0 + .10 * q; cr.add("Body", M.box((-(x0 + .14), y0 + q, z1), (.13, .17, 1.02), .03, np.asarray(rot(8 if q else -6, 0, 0), float)), p["iron"], crease=20)
        for w in (.44, -.44): cr.add("Body", M.box((-(x0 + .04), y0 + q - .0, z1 + w), (.24, .24, .20), .03), p["iron"], crease=20)
    # the seat of the drum behind
    cr.add("Body", M.lathe(A_(0, -6.1, 1.95), A_(0, -6.1, 3.46), [(0, 1.55), (.16, 1.88), (.80, 1.92), (.92, 1.80), (1, 1.80)], 16), milk(BLUE, flank, seed=8), crease=35)
    # scutes: two rows of wedges down the back
    for i in range(7):
        y = 1.05 - .84 * i; h = (.60, .80, .94, 1.00, .94, .80, .60)[i]; zt = 4.50 + .10 * np.sin(np.pi * (i + .5) / 7)
        cr.add("Body", both(M.loft([[(.66, y + .36, zt - .12), (1.46, y + .36, zt - .12), (1.46, y - .38, zt - .12), (.66, y - .38, zt - .12)], [(.70, y + .33, zt + .08), (1.42, y + .33, zt + .08), (1.42, y - .36, zt + .08), (.70, y - .36, zt + .08)], [(1.00, y - .26, zt + h), (1.12, y - .26, zt + h), (1.12, y - .36, zt + h), (1.00, y - .36, zt + h)]])), p["red"] if i % 2 else p["hickz"], crease=20)
    for y in (-3.55, .15):
        for s in (1, -1): cr.add("Body", M.rod((s * 2.05, y, 3.10), (s * 2.42, y, 3.10), .13, n=7, ch=.03), p["pale"], crease=30)
    # the guide the rod slides through
    cr.add("Body", M.box((0, -3.5, 4.72), (.80, 1.7, .74), .07), p["brass"], crease=25)
    for s in (1, -1):
        for y in (-2.85, -4.15): cr.add("Body", M.rivet((s * .40, y, 4.88), (s, 0, 0), .10, 6), p["iron"])


# ---------------------------------------------------------------- upper jaw, drawn closed
def head(cr, p):
    lip = lambda s: -.30 + float(wave(s + 3.3)); S = [(.82, .92, 1.56, .50, 1.40), (1.7, .92, 1.58, .56, 1.52), (2.45, .80, 1.52, .48, 1.22), (3.5, .70, 1.40, .38, .90), (4.8, .62, 1.22, .32, .74), (5.65, .58, 1.08, .30, .68), (6.2, .56, 1.00, .28, .66), (6.92, .52, .92, .24, .58), (7.14, .38, .72, .06, .34)]; R = []        # half widths (third number) only ever get smaller: a jaw that widens again looks wrong in black
    for s, wt, ws, hs, ht in S: b = lip(min(s, 6.75)); R.append([(x, PIN[1] + s, PIN[2] + h) for x, h in ((-ws + .10, b), (ws - .10, b), (ws, b + .12), (ws, hs), (wt, ht), (-wt, ht), (-ws, hs), (-ws, b + .12))])
    cr.add("Head", J(M.loft(R)), jp(milk(BLUE, scalp, seed=11, wear=.6)), crease=28, detail=1.3)
    arm = [(1.35, -.26), (1.35, 1.36), (.35, 1.40), (-.55, 1.16), (-1.00, .45), (-.92, -.42), (-.30, -.98), (.50, -.92), (.95, -.40)]
    for s in (1, -1): cr.add("Head", J(slab([(PIN[1] + a, PIN[2] + b) for a, b in arm], s * .94, s * 1.63, .08)), jp(milk(BLUE, scalp, seed=12)), crease=28)
    cr.add("Head", J(M.box(PIN + A_(0, -.25, 1.03), (2.0, .72, .58), .06)), p["iron"], crease=25)
    for s in (1, -1): cr.add("Head", J(slab([(PIN[1] + LUG[0] + a, PIN[2] + LUG[1] + b) for a, b in ((-.30, -.34), (.30, -.34), (.24, .10), (.0, .26), (-.24, .10))], s * .16, s * .30, .02)), p["iron"], crease=25)
    cr.add("Head", J(M.rod(PIN + A_(-.38, *LUG), PIN + A_(.38, *LUG), .13, n=6)), p["brass"])
    cr.add("Head", J(ridges(+1)), jp(p["palex"]), crease=20)
    for s in (1, -1):
        cr.add("Head", J(M.lathe(PIN + A_(s * 1.30, *EYE), PIN + A_(s * 1.66, *EYE), [(0, .72), (.7, .72), (1, .60)], 12)), p["red"], crease=30); cr.add("Head", J(M.rod(PIN + A_(s * 1.5, *EYE), PIN + A_(s * 1.9, *EYE), .18, n=6)), p["brass"])
        cr.add("Head", J(M.loft([[(PIN[0] + s * x, PIN[1] + q, PIN[2] + h) for x, h in ((a, .36), (b, .36), (b - .04, t - .16), (b - .16, t - .05), (a + .10, t), (a, t - .12))] for q, a, b, t in ((5.70, .46, .92, .78), (6.40, .34, .93, 1.10), (7.04, .32, .88, 1.26), (7.28, .36, .84, 1.12))])), jp(milk(BLUE, seed=31, wear=.7)), crease=25)        # nostrils: two square knobs on the corners of the snout
        cr.add("Head", J(M.box(PIN + A_(s * .61, 7.24, .92), (.20, .14, .34), .0, np.asarray(rot(14, 0, -s * 8), float))), p["dark"])
        cr.add("Head", J(M.loft([[(PIN[0] + s * (x + a), PIN[1] + q, PIN[2] + h + b) for a, b in ((-.17, -.16), (.17, -.16), (.07, .13), (-.07, .13))] for q, x, h in ((2.0, .74, 1.36), (2.6, .68, 1.14), (3.6, .60, .88), (4.8, .54, .74), (5.5, .52, .69))])), p["red"], crease=20)
    # eyes that hang level, like a doll's
    E = hd(0, *EYE)
    for s in (1, -1):
        e = E + A_(s * EX, 0, 0); f = unit(A_(s * .30, 1, -.04)).astype(float); wedge = lambda secs: M.loft([[e + A_(s * x, y, z) for y, z in q] for x, q in secs])
        cr.add("Eyes", M.ball(e, .60, 12, 7, frame(f)), milk(CREAM, seed=13, wear=.30), crease=60); cr.add("Glow_Eyes", M.lathe(e + f * .44, e + f * .66, [(0, .42), (.4, .38), (1, .16)], 12), slit(e, f), on="Eyes")
        cr.add("Eyes", wedge(BROW), milk(RED, seed=14, wear=.5), crease=25); cr.add("Eyes", wedge(CUP), milk(BLUE, seed=32, wear=.5), crease=25)
    cr.add("Eyes", M.rod(E - A_(1.72, 0, 0), E + A_(1.72, 0, 0), .12, n=6), p["iron"])


def scalp(P, N):
    """Top of the upper jaw: blue, a cream lip with a red line, scales cut in rows across the snout."""
    s, h, x = P[:, 1] - 3.3, P[:, 2] - 4.55, P[:, 0]; col = np.repeat(H(BLUE), len(P), 0).astype(F); u, w = x / .46, s / .52; k = np.floor(w); a = (u + .5 * (k % 2)) % 1 - .5; f = w - k; up = N[:, 2] > .45
    e = np.abs(np.hypot(a * 1.05, f * .95) - .52); col = mix(col, H("#22465c"), step(.50, .35, np.hypot(a, f)) * .5 * up); col = mix(col, H(CREAM), step(.075, .045, e) * up * (s > 1.0) * (s < 5.8)); b = h - (-.30 + wave(P[:, 1]))
    col = np.where((b < .34)[:, None], H(RED), col); col = np.where((b < .24)[:, None], H(CREAM), col); return np.where(((N[:, 2] < -.5) & (s > .9))[:, None], H(RED), col)


def ridges(way):
    """The wooden cracking plate of one jaw: a row of blunt ridges across it.  The two plates fit into each other when the mouth is shut."""
    R = []; n, y0, pitch = 8, 4.55, .66
    hw = lambda y: float(np.interp(y, *(zip(*[(4.2, 1.44), (5.85, 1.38), (6.8, 1.27), (8.1, 1.09), (8.95, .95), (9.5, .88), (10.1, .79)]) if way > 0 else zip(*[(4.2, 1.48), (5.85, 1.36), (6.8, 1.25), (8.1, 1.07), (8.95, .94), (9.5, .86), (9.95, .79)]))))
    z0, zv, zp = (4.36, 4.10, 3.64) if way > 0 else (3.26, 3.52, 3.98); off = 0 if way > 0 else pitch / 2; ring_ = lambda y, z: [(-hw(y), y, z0 + wave(y)), (hw(y), y, z0 + wave(y)), (hw(y), y, z + wave(y)), (hw(y) - .10, y, z + (.05 * way * -1) + wave(y)), (-hw(y) + .10, y, z + (.05 * way * -1) + wave(y)), (-hw(y), y, z + wave(y))]
    R.append(ring_(y0 + off - .18, zv))
    for i in range(n - (way < 0)): y = y0 + off + pitch * i; R += [ring_(y, zv), ring_(y + pitch * .42, zp), ring_(y + pitch * .58, zp), ring_(y + pitch * .985, zv)]
    return M.loft(R)


def lower(cr, p):
    S = [(3.05, 1.60, 1.66, 1.98, 3.30), (4.4, 1.56, 1.62, 1.95, 3.32), (5.85, 1.44, 1.50, 2.02, 3.32), (7.2, 1.27, 1.33, 2.12, 3.32), (8.6, 1.07, 1.13, 2.18, 3.32), (9.4, .95, 1.01, 2.24, 3.32), (10.0, .87, .93, 2.42, 3.32), (10.24, .68, .73, 2.72, 3.26)]; R = []
    for y, wt, ws, zb, zt in S: w = float(wave(y)) if y > 4 else 0; R.append([(x, y, z) for x, z in ((-ws + .30, zb), (ws - .30, zb), (ws, zb + .34), (ws, zt + w - .12), (wt, zt + w), (-wt, zt + w), (-ws, zt + w - .12), (-ws, zb + .34))])
    def chin(P, N): b = P[:, 2] - 3.32 - wave(P[:, 1]); col = np.repeat(H(CREAM), len(P), 0).astype(F); col = np.where((b > -.34)[:, None], H(RED), col); col = np.where((b > -.24)[:, None], H(BLUE), col); col = np.where((np.abs(b + .62) < .03)[:, None], H("#7a5c38"), col); return np.where((N[:, 2] > .5)[:, None], H(RED), col)
    cr.add("Jaw", M.loft(R), milk(CREAM, chin, seed=15, wear=.55), crease=28); cr.add("Jaw", ridges(-1), p["oakx"], crease=20)
    strap = lambda y0, y1, g: M.loft([[(x, y, z) for x, z in ((-w - g + .30, 2.18 - g), (w + g - .30, 2.18 - g), (w + g, 2.52 - g), (w + g, 3.34), (w - .10, 3.34), (-w + .10, 3.34), (-w - g, 3.34), (-w - g, 2.52 - g))] for y in (y0, y1) for w in (float(np.interp(y, [7.2, 8.6, 9.4], [1.33, 1.13, 1.01])),)])
    cr.add("Jaw", strap(8.05, 8.42, .055), p["iron"], crease=25)
    for s in (1, -1): cr.add("Jaw", M.rivet((s * 1.20, 8.23, 2.92), (s, 0, 0), .12, 6), p["brass"])


# ---------------------------------------------------------------- tail, drawn flat behind
def tail(cr, p):
    cr.add("Drum", M.lathe(A_(0, -6.1, 3.40), A_(0, -6.1, 4.25), [(0, 1.42), (.12, 1.62), (.36, 1.62), (.44, 1.46), (.62, 1.46), (.70, 1.60), (.92, 1.58), (1, 1.46)], 16), milk(RED, lambda P, N: np.where((np.abs(P[:, 2] - 3.86) < .13)[:, None], H(CREAM), H(RED)), seed=16), crease=30)
    yk = [(-5.15, 4.10), (-5.35, 4.75), (-6.4, 5.05), (-7.45, 5.42), (-8.05, 5.52), (-8.60, 5.28), (-8.84, 4.75), (-8.60, 4.24), (-8.05, 4.02), (-7.4, 4.06)]
    for s in (1, -1): cr.add("Drum", slab(yk, s * .60, s * .98, .06), p["iron"], crease=28); cr.add("Drum", M.rod(TP + A_(s * .95, 0, 0), TP + A_(s * 1.22, 0, 0), .40, n=6, ch=.05), p["brass"], crease=25)
    Q = lambda S: M.loft([[TP + A_(x, -u, d) for x, d in ((-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c))] for u, w, h, c in S])
    cr.add("Tail", T(M.rod(TP - A_(.52, 0, 0), TP + A_(.52, 0, 0), .60, n=12, ch=.05)), p["hick"], crease=30)
    cr.add("Tail", T(Q([(.0, .50, .54, .12), (.6, .52, .56, .12), (2.6, .47, .50, .12), (4.9, .40, .42, .10), (6.6, .36, .38, .10)])), tp(p["hick"]), crease=25)
    # the mallet: a block set crosswise on the end of the lever, square-cut on every side
    at, long, wide, deep = 7.24, 1.56, 2.20, 1.30; stripe = lambda P, N: np.where((np.abs(TP[1] - P[:, 1] - at) < .17)[:, None], H(CREAM), np.where((np.abs(TP[1] - P[:, 1] - at) < .23)[:, None], H(INK), H(BLUE)))
    cr.add("Tail", T(M.box(TP + A_(0, -at, 0), (wide, long, deep), .13)), tp(milk(BLUE, stripe, axis=(1, 0, 0), seed=18, wear=.55)), crease=25)
    for s in (1, -1): cr.add("Tail", T(M.box(TP + A_(s * .77, -at, 0), (.21, long + .09, deep + .09), .05)), p["iron"], crease=25)
    for x in (.77, -.77):
        for s in (1, -1): cr.add("Tail", T(M.rivet(TP + A_(x, -at + .48, s * (deep / 2 + .03)), (0, 0, s), .09, 6)), p["brass"])
    cr.add("Tail", T(M.box(TP + A_(0, -at - long / 2, 0), (.52, .14, .54), .03)), p["pale"], crease=25)
    # crest: paired near the root, single further out
    for i in range(10):
        u = .95 + .52 * i; w = float(np.interp(u, [0, 2.6, 4.9, 6.6], [.56, .50, .42, .38])); h = .66 - .035 * i
        for x in ((-.27, .27) if i < 3 else (0,)): cr.add("Tail", T(M.loft([[TP + A_(x + a, -u - b, w - .10) for a, b in ((-.15, -.05), (.15, -.05), (.15, .44), (-.15, .44))], [TP + A_(x + a, -u - b, w + h) for a, b in ((-.04, .40), (.04, .40), (.04, .52), (-.04, .52))]])), p["red"] if i % 2 else p["hickz"], crease=20)
    # a split in the lever, held with a splint on its left
    cr.add("Tail", T(M.box(TP + A_(-.50, -3.0, -.02), (.16, 2.3, .52), .04)), p["iron"], crease=20)
    for u in (2.1, 2.7, 3.3, 3.9): cr.add("Tail", T(M.rivet(TP + A_(-.58, -u, -.02), (-1, 0, 0), .13, 6)), p["brass"])
    for u in (2.25, 3.75): cr.add("Tail", T(Q([(u - .13, .56 - u * .02, .59 - u * .02, .10), (u + .13, .56 - u * .02, .59 - u * .02, .10)])), p["iron"], crease=20)
    cr.add("Rod", M.rod(hd(0, *LUG), hd(0, *LUG) + unit(GUIDE - hd(0, *LUG)).astype(float) * 6.2, .13, n=7), p["brass"], crease=40); cr.add("Rod", M.rod(hd(-.15, *LUG), hd(.15, *LUG), .24, n=8), p["brass"], crease=30)


# ---------------------------------------------------------------- legs
def legs(cr, p):
    for n, (a, k, f) in LEGS.items():
        a, k, f = A_(*a), A_(*k), A_(*f); m = "*" + n[5:]; o = A_(1, 0, 0); b_ = 1.14 if n.endswith("Hind") else 1.0; f_ = 1.12
        ringed = milk(RED, lambda P, N, a=a: np.where((np.abs(np.hypot(P[:, 1] - a[1], P[:, 2] - a[2]) - .84) < .06)[:, None], H(CREAM), H(RED)), seed=20)
        for s in (1, -1): cr.add("Body", M.lathe(A_(s * (a[0] - .45), a[1], a[2]), A_(s * (a[0] + .24), a[1], a[2]), [(0, .98), (.86, 1.0), (1, .92)], 14), ringed, crease=30)
        cr.pair(m + "Thigh", M.ball(a + o * .06, .74, 12, 7, frame(o)), p["red"], crease=60)
        d = k - a; cr.pair(m + "Thigh", M.sweep(spline([a + o * .05 + A_(0, 0, -.05), a + d * .5 + A_(0, 0, .16), k], 3), [b_ * f_ * q for q in (.62, .68, .71, .71, .66, .59, .54)], 8), timber(HICK, axis=tuple(d), seed=21 + len(n)), crease=38)
        cr.pair(m + "Shank", M.ball(k, .60 * f_ + .06 * (b_ > 1), 10, 6), p["red"], crease=50); cr.pair(m + "Shank", M.sweep(spline([k, (k + f) / 2 + A_(.12, 0, .05), f], 3), [b_ * f_ * q for q in (.54, .54, .49, .43, .37, .34, .35)], 8), p["hickz"], crease=38)
        toes = []; g = A_(f[0], f[1], 0); front = n.endswith("Front")
        for ang, L in ((-18, 1.46), (11, 1.70 * b_), (40, 1.58 * b_), (70, 1.24)):
            q = np.radians(ang); e = A_(np.sin(q), np.cos(q), 0); w = A_(e[1], -e[0], 0); R = []
            for t, hw, z1 in ((0, .34, .58), (.42, .28, .46), (.52, .23, .34), (.72, .31, .40), (.92, .22, .25)): c = g + e * L * t; R.append([c - w * hw, c + w * hw, c + w * hw * .7 + A_(0, 0, z1), c - w * hw * .7 + A_(0, 0, z1)])
            toes.append(M.loft(R)); tip = g + e * L; cr.pair(m + "Foot", M.sweep([tip - e * .34 + A_(0, 0, .17), tip - e * .06 + A_(0, 0, .22), tip + e * .14 + A_(0, 0, .13), tip + e * .20 + A_(0, 0, .02)], [.15, .15, .09, .02], 5), p["claw"], crease=40)
        cr.pair(m + "Foot", sum(toes, None), p["hick"], crease=30); cr.pair(m + "Foot", M.lathe(g + A_(0, 0, .01), g + A_(0, 0, f[2] + .16), [(0, .62), (.45, .62), (1, .42)], 10), p["hick"], crease=30)


def make():
    rig = build_rig(); st, p = paints()
    cr = Creature("Hickory Clamp", rig, st, kind="boss", asym="the LEFT flank is split open and stapled, and the split tail lever carries an iron splint on its LEFT side", clips=make_clips(rig), hero=dict(clip="clamp", t=.6, yaw=-38, pitch=4, attack="clamp"))
    body(cr, p); head(cr, p); lower(cr, p); tail(cr, p); legs(cr, p); return cr
