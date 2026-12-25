"""The paint: a tiger printed from three blocks (blood red, black, paper) with the stripes brushed on by hand, and the prints on hoop and poster."""
from kit import *
from blockprint import *
from tigerform import *

LIGHT = unit(v(0, .40, .90)); lum = lambda c: c @ v(.3, .5, .2); INK = K * F(.95); RED = hexrgb("#a11c15")


def woodcut(base, along, pitch=.26, dark=1.0, light=1.0, seed=0, lift=0.0):
    """Shadows cut into the block: black lines that widen until they meet.  along(P): studs along which the lines are counted."""
    def paint(P, N, c):
        col = base(P, N, c); tone = np.clip(.5 + .5 * (N @ LIGHT), 0, 1) * (.42 + .58 * c["ao"]) + lift; h = along(P) / pitch + .55 * noise(P, .9, seed + 3); t = np.abs(h - np.floor(h) - .5) * 2; long_ = noise(P + 7, 2.1, seed + 5)
        s = step(.44, .02, tone + .10 * (long_ - .5)) * dark; k = step(s + .10, s - .10, t) * step(.02, .12, s); col = mix(col, K[None], k)
        g = step(.70, 1.0, tone) * light * .30 * step(.42, .56, long_); w = step(g + .08, g - .08, 1 - t) * step(.02, .08, g) * step(.22, .10, lum(col)); return mix(col, C[None] * .95, w)
    return paint


def flat(col, var=.05):
    col = np.asarray(col, F) if not isinstance(col, str) else hexrgb(col); return lambda P, N, c: np.tile(col, (len(P), 1)) * (1 - var / 2 + var * noise(P, 2.3, 5))[:, None]


# ================================================================ the brush
def brush(P, N, pts, w, seed=0, dry=.55, blunt=.10):
    """How far a point is covered by one stroke through pts (3D): it lands blunt, swells, and runs dry towards its point."""
    pts = np.asarray(pts, F); lo, hi = pts.min(0) - w, pts.max(0) + w; out = np.zeros(len(P), F); i = np.nonzero(((P > lo) & (P < hi)).all(1))[0]
    if not len(i): return out
    p, n = P[i], N[i]; L = np.linalg.norm(np.diff(pts, axis=0), axis=1); S = np.r_[0, np.cumsum(L)]; best = np.full(len(p), 9e9, F); u = np.zeros(len(p), F); off = np.zeros(len(p), F)
    for a, b, l, s0 in zip(pts, pts[1:], L, S):
        d = (b - a) / l; q = p - a; t = np.clip(q @ d, 0, l); e = q - t[:, None] * d; r = np.linalg.norm(e, axis=1); m = r < best; best = np.where(m, r, best); u = np.where(m, (s0 + t) / S[-1], u); off = np.where(m, np.einsum("ij,ij->i", e, np.cross(n, d)), off)
    wid = w / 2 * np.clip(u / blunt + .45, 0, 1) * (1 - np.clip((u - .30) / .70, 0, 1) ** 1.7) ** .9; ln = u * S[-1]; rag = noise(np.stack([off * 0 + seed, ln * 3.0, np.sign(off) * 5], 1), 1.0, seed + 1) - .5
    d = np.abs(off) * .75 + best * .25 - wid * (1 + .55 * rag); c = step(.035, -.02, d); hair = noise(np.stack([off * 11, ln * .55, off * 0 + seed * 1.7], 1), 1.0, seed + 2); c = c * step(-.02, .06, hair - (u - .35) * dry - .12); out[i] = c * (best < w); return out


def strokes(base, S, col=INK):
    """Lays the strokes S = [(pts, width, seed, dry)] over a paint."""
    def paint(P, N, c):
        out = base(P, N, c); m = np.zeros(len(P), F)
        for k, (pts, w, *r) in enumerate(S): m = np.maximum(m, brush(P, N, pts, w, *(r or (k,))))
        return mix(out, np.asarray(col, F)[None], m)
    return paint


# ================================================================ trunk
MID = lambda y: float(np.interp(y, [q[0] for q in CHEST], [q[1] for q in CHEST]))


def onbody(y, a):
    """Skin of the trunk at y, a degrees from straight up."""
    t = np.radians(a); return shoot(body, (0, y, MID(y)), (np.sin(t), 0, np.cos(t)), 4)


def body_stripes():
    S = []; sd = 0
    for s in (-1, 1):
        for y, a0, a1, w, back, fork in ((-.10, 6, 96, .40, .30, 0), (.72, 3, 118, .46, .35, 1), (1.60, 8, 100, .50, .45, 0), (2.52, 4, 84, .52, .35, 1), (3.45, 7, 76, .50, .20, 0)):
            y = y + (.10 if s > 0 else -.08); P = [onbody(y - back * t + .10 * np.sin(5 * t + sd), s * (a0 + (a1 - a0) * t)) for t in np.linspace(0, 1, 7)]; S.append((P, w, sd + 1, .5)); sd += 1
            if fork: P = [onbody(y - .42 - back * t - .20 * np.sin(np.pi * t), s * (a0 + 30 + (a1 - a0 - 48) * t)) for t in np.linspace(0, 1, 5)]; S.append((P, w * .62, sd + 1, .6)); sd += 1
        for y, a0, a1, w in ((.35, 150, 112, .26), (1.18, 152, 108, .30), (2.05, 148, 104, .28)): P = [onbody(y - .16 * t, s * (a0 + (a1 - a0) * t)) for t in np.linspace(0, 1, 5)]; S.append((P, w, sd + 1, .7)); sd += 1
    return S


HOLE = [(1.30, .98, .95), (1.02, 1.25, .55)]                                                  # where the paint has come off his left flank: y, z from the middle, size


def trunk_base(P, N, c):
    """Red above, paper below, the edge between them brushed; near the torn end the paint has come off and old bills show."""
    y, z = P[:, 1], P[:, 2]; a = np.degrees(np.arctan2(np.abs(P[:, 0]), z - 5.25)); fr = noise(np.stack([y * 5.5, a * .012, np.sign(P[:, 0]) * 3], 1), 1.0, 5) - .5; e = a - 118 - 24 * fr - 26 * step(3.2, 4.4, y); col = mix(RED[None], C[None], step(-3, 3, e))
    g = y + .52 - .95 * noise(P * v(1, .35, 1), 1.15, 17) - .30 * noise(P, 4.5, 18); u = np.where(P[:, 0] > 0, y + 2.0, 6.0 - y); b = SHEETS["wall"](u, z - 2.6); col = mix(b, col, step(-.10, -.06, g)); return mix(col, W[None], step(.11, .08, np.abs(g + .02)))


def trunk():
    b = strokes(trunk_base, body_stripes())
    def paint(P, N, c):
        out = b(P, N, c); inside = (N[:, 0] * P[:, 0] + N[:, 2] * (P[:, 2] - 5.3) < -.05) & (P[:, 1] < .6); near = step(.12, .05, np.abs(rip_hole_edge(P))); out = mix(out, W[None], near); return np.where(inside[:, None], W * .80, out).astype(F)
    return paint


def rip_hole_edge(P): q = P - v(*BREAST); d = poly2(np.stack([q[:, 0], q @ v(*RU)], 1), RIP); return np.where(q @ v(*RN) > -.6, d - .06, 9)


def neck_paint():
    S = []
    for k, (y, w, a1) in enumerate(((4.05, .42, 104), (4.75, .40, 92))):
        for s in (-1, 1): S.append(([shoot(neck, (0, y, 5.75), (np.sin(np.radians(s * a)), 0, np.cos(np.radians(a))), 4) - A(0, .25 * a / 90, 0) for a in np.linspace(6, a1, 6)], w, 40 + 2 * k + s, .5))
    def base(P, N, c): a = np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 2] - 5.6)); return mix(RED[None], C[None], step(-3, 3, a - 112 - 26 * (noise(P * v(1, 3.5, 1), 1.3, 7) - .5)))
    return strokes(base, S)


# ================================================================ limbs
def limb_paint(a, b, rows, cut_, seed, wrist=None):
    """Stripes that come round a limb from the back.  rows: (0..1 down the limb, degrees where it starts and ends counted from straight out sideways towards the front, width, slant)."""
    a, b = A(*a), A(*b); z = unit3(b - a); f = unit3(A(0, 1, 0) - z * z[1]); o = unit3(np.cross(z, f)); o = o if o[0] > 0 else -o; S = []
    for k, (t, a0, a1, w, sl) in enumerate(rows):
        pts = []
        for u in np.linspace(0, 1, 6): g = np.radians(a0 + (a1 - a0) * u); pts.append(shoot(cut_, a + (b - a) * (t + sl * u), o * np.cos(g) + f * np.sin(g), 2.5))
        S.append((pts, w, seed + k, .55))

    def base(P, N, c):
        q = P - v(*a); h = q @ v(*z); ang = np.degrees(np.arctan2(q @ v(*f), q @ v(*o))); inner = np.abs(ang) - 128 - 26 * (noise(np.stack([h * 3.0, ang * .01, 0 * h], 1), 1.0, seed) - .5); col = mix(RED[None], C[None], step(-4, 4, inner))
        if wrist is not None: col = mix(col, C[None], step(-.03, .03, h - wrist - .42 * (np.abs(((ang / 27) % 1) - .5) * 2 - .5) - .16 * (noise(P, 4, seed) - .5)))
        return col
    return strokes(base, S)


def shoulder_paint(): return limb_paint(SHO + A(0, 0, 1.2), ELB, [(.16, -112, 34, .40, .06), (.38, -120, 62, .46, .05), (.60, -118, 30, .42, .04), (.80, -125, 48, .36, .03), (.30, 98, 40, .26, .03), (.69, 105, 58, .26, .02)], shoulder, 60)
def forearm_paint(): return limb_paint(ELB, WRI, [(.20, -130, 40, .34, .04), (.44, -132, 58, .34, .04), (.66, -130, 26, .28, .03)], forearm, 70, wrist=1.92)


def paw_paint(P, N, c):
    """Paper mitt with black grooves between the toes and two short strokes over them."""
    x, y, z = P[:, 0] - WRI[0], P[:, 1] - WRI[1], P[:, 2]; col = np.tile(C, (len(P), 1)); up = N[:, 2] > -.35
    for g, a in ((-.51, 8), (0, 0), (.51, -9)): t = np.radians(a); u = x - g + (y - 1.1) * np.tan(t); col = mix(col, INK[None], step(.085, .05, np.abs(u) - .05 * step(.7, 1.6, y)) * step(.52, .72, y - .10 * np.sin(g * 9)) * up)
    for g, l in ((-.80, .22), (-.27, .52), (.27, .50), (.80, .20)): u = np.abs(x - g + (y - .6) * g * .16); col = mix(col, INK[None], step(.02, -.02, u - .085 * np.clip((y + .15) / .5, 0, 1)) * step(l + .10, l + .06, y) * step(-.2, -.1, y) * (N[:, 2] > .2))
    sole = (N[:, 2] < -.6); pad = (np.hypot(x / .62, (y - .55) / .50) < 1); col = np.where((sole & pad)[:, None], RED * .8, col); return col.astype(F)


# ================================================================ head
def onhead(p, d):
    """Skin of the head outwards from local point p along d."""
    return shoot(skull, HC + A(*p) * HS, d, 3.5)


def face_strokes():
    S = []; add = lambda pts, w, sd, dry=.45: S.append((pts, w * HS, sd, dry)); sph = lambda x, y, z: onhead((0, .1, 0), (x, y, z))
    for s in (-1, 1):
        j = .03 * s
        for k, (z0, x1, z1, y0, w) in enumerate(((.62, .62, .98, 1.10, .20), (.86, .50, 1.16, .74, .18), (1.02, .36, 1.18, .30, .16))):       # chevrons climbing from the brow, broken in the middle
            S.append(([sph(s * (.13 + .02 * k + (x1 - .13) * t), y0 - .30 * t * (k > 0), z0 + j + (z1 - z0) * t ** .8) for t in np.linspace(0, 1, 5)][::-1], w * HS, 80 + 2 * k + s, .4))
        add([onhead((s * .30, 1.0, z), (s * .75, .8, .1)) for z in (-.02, .06, .14)], .05, 90)
        tear_ = [HC + A(s * x, y, z) * HS for x, y, z in ((1.12, .98, .46), (.92, 1.20, .30), (.66, 1.42, .12), (.42, 1.62, -.02), (.30, 1.86, -.20))]; S.append(([np.asarray(snap(skull, p), float) for p in tear_], .24 * HS, 92 + s, .15, .3))            # the line through the eye, down beside the nose
        for k, (z0, z1, x0, x1, y0, y1, w) in enumerate(((-.02, .18, .78, 1.22, .92, -.10, .22), (-.28, -.18, .82, 1.30, .92, -.10, .23), (-.52, -.55, .74, 1.20, .95, .05, .20))):       # three strokes across each cheek
            S.append(([np.asarray(snap(skull, HC + A(s * (x0 + (x1 - x0) * np.sin(np.pi / 2 * t)), y0 + (y1 - y0) * t, z0 + (z1 - z0) * t) * HS), float) for t in np.linspace(0, 1, 6)][::-1], w * HS, 100 + 2 * k + s, .5))
    return S


def head_base(P, N, c):
    p = hd(P); x, y, z = p.T; ax = np.abs(x); n = .16 * (noise(p * v(1, 1, 1), 3.2, 3) - .5); col = np.tile(RED, (len(P), 1))
    muz = (y > 1.12 + .55 * step(.30, .10, ax) + n) & (z < .10 + .10 * ax); cheek = (z < -.22 + .30 * (ax - .8) + n * 1.6) & (ax > .45); eye = np.hypot((ax - .60) / .30, (z - .56 - .10 * (ax - .6)) / .15) + n * 1.4 < 1; eye &= y > .7; ear = (np.hypot(ax - 1.03, (z - 1.13)) < .36) & (N[:, 1] > .1) & (y < .3) & (z > .72)
    col = np.where((muz | cheek | eye)[:, None], C, col); col = np.where(ear[:, None], W * .8, col); back = (z > .95) & (N[:, 1] < -.05) & (y < .1) & (ax > .6); col = np.where(back[:, None], INK, col); rim = (z > 1.0) & (ax > .66) & (y < .25) & ~ear & ~back; col = np.where(rim[:, None], INK, col)
    for k, (yy, zz) in enumerate(((1.62, -.24), (1.86, -.34), (1.60, -.44), (1.84, -.52))): col = np.where((np.hypot(y - yy, z - zz) < .050)[:, None] & (ax > .3)[:, None], INK, col)          # where the whiskers sit
    lip = (np.abs(x) < .035) & (y > 1.9) & (z < -.25); col = np.where(lip[:, None], INK, col); pit = (z < -.66) | ((N[:, 2] < -.5) & (z < -.5)); return np.where(pit[:, None], RED * .38, col).astype(F)


def jaw_paint(P, N, c): p = hd(P); z = p[:, 2]; ax = np.abs(p[:, 0]); col = np.tile(C, (len(P), 1)); col = np.where(((z > -.86) & (N[:, 2] > .3) & (ax < .47))[:, None], RED * .38, col); lip = (z > -.93) & (N[:, 2] < .6) & (p[:, 1] > .2); return np.where(lip[:, None], INK, col).astype(F)


def eye_paint(P, N, c):
    p = hd(P); s = np.sign(p[:, 0]); x = np.abs(p[:, 0]) - .66; z = p[:, 2] - .20; a = np.radians(16); u, w = x * np.cos(a) + z * np.sin(a), -x * np.sin(a) + z * np.cos(a); col = mix(np.tile(hexrgb("#ffeec4"), (len(P), 1)), hexrgb("#ff4326")[None], step(.45, 1.0, np.hypot(u / .23, w / .12))); return mix(col, hexrgb("#1a0806")[None], step(.055, .035, np.abs(u + .02)) * step(.12, .10, np.abs(w)))


eye_paint.lit = 1.0


def ember(c0, axis, pitch=.52, rib=.075):
    """Firelight behind black ribs: a paper lantern."""
    c0, ax = v(*c0), v(*unit3(axis))
    def paint(P, N, c):
        q = P - c0; h = q @ ax; n = noise(P, 1.5, 3); r = np.linalg.norm(q - h[:, None] * ax, axis=1); col = mix(np.tile(hexrgb("#ffd79a"), (len(P), 1)), hexrgb("#ff4a2c")[None], step(.30, .62, n + .10)); col = mix(col, hexrgb("#b01a10")[None], step(.62, .80, n + .06)); t = np.abs((h / pitch + .15 * (noise(P, .7, 9) - .5)) % 1 - .5) * pitch; return mix(col, hexrgb("#1c0a08")[None], step(rib, rib - .03, t))
    paint.lit = 1.0; return paint


# ================================================================ hoop and poster
def hoop_paint(P, N, c):
    """Barber bands that run round the ring, a black line on every edge."""
    q = P - v(*C0); x, t, d = q @ v(*HX), q @ v(*HU), q @ v(*HN); r = np.hypot(x, t); a = np.arctan2(x, t) / (2 * np.pi); side = np.abs(N @ v(*HN)) > .6; s = np.where(side, (r - (RO + RI) / 2) * 1.1, d * .8); k = a * 26 + s / .95 + .06 * (noise(P, 2, 3) - .5); f = np.abs((k % 1) - .5) * 2; col = mix(C[None], RED[None], step(.47, .53, f))
    edge_ = np.where(side, np.minimum(RO - r, r - RI), HALF - np.abs(d)); col = mix(col, INK[None], step(.085, .055, edge_)); m = noise(P, 1.1, 21) + .25 * noise(P, 5, 22); return mix(col, INK[None], step(.93, .98, m)).astype(F)


def sheets():
    """The show bill in the hoop (u from his right to his left, as the crowd reads it) and the bills under his paint."""
    c = Canvas(8.8, 6.0, RED); c = c.at(4.4, 4.6)                                              # origin: the middle of the hoop
    for i in range(20):
        a0, a1 = np.radians(i * 18 + 4), np.radians(i * 18 + 13); c.poly([(.3 * np.sin(a0), .3 * np.cos(a0)), (5 * np.sin(a0), 5 * np.cos(a0)), (5 * np.sin(a1), 5 * np.cos(a1)), (.3 * np.sin(a1), .3 * np.cos(a1))], C)
    c.disc((0, 0), 4.5, K, 2.92); c.disc((0, 0), 3.02, C, 2.90); c.disc((0, 0), 4.5, C, 3.84); word = "ONE NIGHT ONLY"; wd = [WIDE.get(q, 1.0) + .30 for q in word]; full = sum(wd); s = -full / 2; sp = 137 / full
    for q, g in zip(word, wd):
        m = (s + (g - .30) / 2 + .15) * sp; s += g
        if q != " ": h = .66; ww = .60 * WIDE.get(q, 1.0) * h; d = c.at(3.72 * np.sin(np.radians(m)), -3.72 * np.cos(np.radians(m)), 1, m); d.text(q, -ww / 2, 0, h, C, w=.60, t=.44)
    for m in (-83, -75, 75, 83): c.star((3.38 * np.sin(np.radians(m)), -3.38 * np.cos(np.radians(m))), .25, C)
    return dict(bill=c, wall=wall(8.2, 5.6, 5, dark=.30, red=.05, size=(1.1, 1.8)))


SHEETS = cached(sheets)


def poster_paint(P, N, c):
    q = P - v(*C0); x, t = q @ v(*HX), q @ v(*HU); f = N @ v(*HN) > 0; col = SHEETS["bill"](4.4 - x, t + 4.6); r = np.hypot(x, t); ang = np.degrees(np.arctan2(x, -t)); na, nr = np.array(NOTCH, F).T; e = r - np.interp(ang, na, nr) - .10 * noise(P, 3, 4); col = mix(col, W[None], step(.16, .12, e) * f)
    back = C * (.90 + .10 * noise(P, 1.6, 8))[:, None]; g = noise(np.stack([x * 1.1, t * 7, 0 * x], 1), 1.0, 12); back = mix(back, hexrgb("#a8925f")[None], step(.62, .70, g) * .5); return np.where(f[:, None], col, back).astype(F)


# ================================================================ blank half
def blank(seed=0):
    """Bare poster paper: glue marks and a black line where it was torn."""
    def paint(P, N, c): n = noise(P, 1.3, seed); col = np.tile(C, (len(P), 1)) * (.92 + .12 * n)[:, None]; g = noise(P * v(5, .6, .6), 1.0, seed + 4); return mix(col, hexrgb("#ab9663")[None], step(.66, .74, g) * .45)
    return paint


def hide_paint(P, N, c):
    """Blank outside with a bare torn edge along every stripe, dark inside."""
    out = N[:, 0] * P[:, 0] + N[:, 2] * (P[:, 2] - 5.45) > 0; return np.where(out[:, None], blank(2)(P, N, c), hexrgb("#7d2a1c")).astype(F)


def flap_paint(P, N, c): return np.where((N @ v(*RN) > .1)[:, None], W, RED).astype(F)
