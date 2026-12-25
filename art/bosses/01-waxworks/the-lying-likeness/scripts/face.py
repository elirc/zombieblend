"""The colossal wax face.  It lies on its back: chin towards +Y, crown towards -Y, nose straight up.  All shapes are distance functions in studs."""
from kit import *
from waxwork import *

EYE, EYE_R = v(1.86, -.72, 7.10), 1.12                                                       # right eyeball
JAW = v(0, .70, 5.10)                                                                        # hinge of the jaw, below the ears
MOUTH = v(0, 3.92, 7.70)
ROWS = [(2.45, 3.80), (2.72, -.25), (2.35, -4.20)]; CHEST = 3.72                             # where the bearers' chests go into the wax: front, middle, back
HOLLOW = v(0, -7.35, 5.85)


def droop(P):
    """The left half of the face has run: everything there sits lower and further out."""
    w = step(.3, -1.7, P[:, 0]); y = P[:, 1]; q = P.copy(); q[:, 2] += w * (.50 * np.exp(-((y - 1.7) / 1.8) ** 2) + .26 * np.exp(-((y + 1.9) / 1.0) ** 2)); q[:, 1] -= w * (.42 * np.exp(-((y + 2.2) / .9) ** 2) - .26 * np.exp(-((y - 3.9) / .8) ** 2)); q[:, 0] += w * .16 * np.exp(-((y - 1.6) / 1.6) ** 2); return q


def neck(P):
    """The neck, cut off flat like the foot of a bust and closed with smooth wax."""
    x, y, z = P[:, 0] / 1.95, P[:, 1], P[:, 2]; w = 1 + .10 * step(3.4, 4.3, y); r = ((np.abs(x) / w) ** 2.5 + (np.abs(z - 4.0) / (1.55 * w)) ** 2.5 + 1e-9) ** (1 / 2.5); return smax((r - 1) * 1.55, y - 4.55, .50)


def skull(P, stump=True):
    s = sym(P); d = ellipsoid(P, (0, -1.8, 5.40), (3.78, 5.0, 2.80)); d = smin(d, ellipsoid(s, (1.85, 2.0, 5.35), (1.75, 2.4, 2.05)), .9)      # back of the head, jowls
    d = smin(d, ellipsoid(P, (0, -1.6, 3.95), (1.60, 3.8, 1.75)), .7); return smin(d, neck(P), .45) if stump else d      # the heavy underside hangs between the two rows


def collars(P):
    s = sym(P); return np.minimum.reduce([capsule(s, (x, y, 4.35), (x, y, 3.52), 1.02, .80) for x, y in ROWS])


def ears(P):
    """Soft, half-melted ears."""
    s = sym(P); R = rot(0, 0, -14); d = ellipsoid(s, (3.86, .05, 5.70), (.34, 1.08, .78), R); d = sub(d, ellipsoid(s, (4.16, .0, 5.82), (.26, .66, .44), R), .10); return smin(d, ellipsoid(s, (3.92, .86, 5.15), (.30, .36, .40)), .16)


NY = (-2.0, -1.45, -.6, .3, 1.0, 1.6, 2.2, 2.9); NZ = (8.20, 8.02, 8.22, 8.80, 9.58, 10.22, 10.46, 10.3); NW = (.62, .58, .68, .84, 1.02, 1.18, 1.24, 1.18); NE = (2, 2, 1.9, 1.9, 2.05, 2.3, 2.4, 2.4)


def nose(P):
    """A snub, slightly turned-up nose with a round tip.  Its base slopes from the tip down to the lip."""
    y = P[:, 1]; h = smooth_interp(y, NY, NZ) - 7.0; w = smooth_interp(y, NY, NW); e = smooth_interp(y, NY, NE); a, b = np.abs(P[:, 0]) / w + 1e-4, np.maximum(P[:, 2] - 7.0, 0) / h + 1e-4; r = (a ** e + b ** e) ** (1 / e); g = r ** (1 - e) * np.hypot(a ** (e - 1) / w, b ** (e - 1) / h); d = (r - 1) / np.maximum(g, .2)
    d = smax(d, plane(P, (0, 2.60, 9.5), (0, 1, .42)), .85); d = smax(d, -1.9 - y, .3); s = sym(P)
    return smin(d, ellipsoid(s, (1.02, 2.12, 8.46), (.50, .66, .60)), .18)                   # wings


def nostrils(P): return ellipsoid(sym(P), (.50, 2.84, 8.80), (.33, .60, .48), rot(-26, 0, 16))


LIP = [v(0, 3.50, 8.32), v(.36, 3.38, 8.40), v(.88, 3.60, 8.14), v(1.52, 3.90, 7.58)]; UNDER = [v(0, 4.32, 8.18), v(.52, 4.28, 8.10), v(1.02, 4.12, 7.86), v(1.52, 3.94, 7.56)]


def upperlip(P): return curve(sym(P), LIP, [.24, .28, .22, .10])
def lowerlip(P): return curve(sym(P), UNDER, [.30, .29, .22, .10])


def mouthline(P):
    """> 0: belongs to the lower jaw.  The line runs from the mouth past its corners down to the hinge."""
    n = unit(v(0, MOUTH[2] - JAW[2], -(MOUTH[1] - JAW[1]))); z = P[:, 2]; a = (P - MOUTH) @ n; b = P[:, 1] - MOUTH[1] - .06 * np.cos(P[:, 0] * 1.8); return smax(a, b, .35) + .10 * np.sin(P[:, 0] * 2.2 + z * 1.6) * step(7.4, 6.4, z)


def whole(P):
    """The finished face with everything on it, mouth shut."""
    s = sym(P); d = skull(P, False); d = smin(d, ellipsoid(P, (0, -3.75, 6.30), (3.05, 2.45, 2.12)), .7)      # forehead
    d = smin(d, ellipsoid(s, (2.35, 1.45, 6.70), (1.40, 1.75, 1.36)), .5)                    # round cheeks
    d = smin(d, ellipsoid(P, (0, 3.00, 6.80), (1.95, 1.50, 1.48)), .5)                        # the mound that carries the lip
    d = smin(d, ellipsoid(P, (0, 4.95, 6.05), (1.72, 1.58, 1.36)), .9); d = smin(d, ellipsoid(P, (0, 5.80, 6.80), (1.46, 1.12, 1.02)), .5); d = smin(d, capsule(s, (1.05, 4.65, 6.05), (2.45, 1.4, 5.2), 1.20, 1.15), .7); d = smin(d, ellipsoid(P, (0, 4.4, 6.62), (1.65, .9, 1.22)), .5)      # jaw and chin
    d = smin(d, capsule(s, (.80, -2.45, 8.22), (3.0, -2.05, 7.25), .70, .54), .5)            # brow
    d = sub(d, ellipsoid(s, EYE + v(.0, .10, 1.28), (1.50, 1.26, 1.18)), .42)                 # sockets
    d = smin(d, nose(P), .28); d = sub(d, nostrils(P), .10); e = EYE
    low = smax(np.abs(sphere(s, e, EYE_R + .13)) - .15, -(P[:, 1] - e[1] - .66), .08); low = smax(low, np.abs(s[:, 0] - e[0]) - 1.25, .10); d = smin(d, low, .22)      # lower lids
    d = smin(d, ellipsoid(s, e + v(.05, 1.55, -.05), (1.0, .42, .55)), .35)                   # bags under the eyes
    d = smin(d, upperlip(P), .14); d = smin(d, lowerlip(P), .14); d = smin(d, capsule(s, (.20, 2.80, 8.24), (.27, 3.26, 8.32), .12), .14); return d + .06 * np.exp(-(length((P - v(0, 5.95, 7.55)) * v(1, 1, .6)) / .48) ** 2)


def slot(P):
    """Room for the open mouth."""
    return smin(ellipsoid(P, (0, 3.70, 6.55), (1.50, .70, 1.15)), curve(sym(P), [v(0, 3.92, 8.22), v(.75, 3.90, 8.02), v(1.20, 3.93, 7.55)], [.11, .09, .03]), .15)


def edge(P):
    """Lower edge of the ivory face: a poured mask with long tongues."""
    x, y = P[:, 0], P[:, 1]; g = np.tanh(x * 1.4); w = y * 1.75 + 1.3 * g + .8 * np.sin(y * .9 + 2 * g); f = step(3.3, 4.6, y)
    return 5.10 + .05 * y - .95 * (.5 + .5 * np.cos(w)) ** 2.2 * (.75 + .35 * np.sin(1.7 * y + 1.0 * g)) * (1 - f) + .9 * step(-3.6, -6.6, y) - 1.3 * step(4.0, 5.0, y) - .95 * f * (.5 + .5 * np.cos(4.1 * x + .7 * np.sin(1.9 * x) - .9)) ** 1.5


def crown(P):
    """> 0: past the raw, melted rim where the head stops."""
    a = np.arctan2(P[:, 2] - 5.7, P[:, 0]); return -(P[:, 1] + 5.45 + .10 * (P[:, 2] - 5.7) + .34 * np.sin(3 * a + .6) + .22 * np.sin(5 * a + 2.0) + .10 * np.sin(9 * a))


def hollow(P): return ellipsoid(P, HOLLOW, (2.95, 3.55, 2.15)) + lumps(P, 6, .10, 1.1)


_tears = []


def tears(P):
    """Wax that ran from the outer corners of the eyes down the temples while it lay there."""
    if not _tears: _tears.append(runs(lambda p: whole(droop(p)) - .12, [((2.95, -.35, 7.4), .95, .19), ((3.0, -1.22, 7.2), 1.9, .18), ((-2.95, -.35, 7.0), .80, .22), ((-3.05, -1.32, 6.9), 3.1, .26), ((-3.0, .5, 6.9), .75, .20), ((-2.3, -4.35, 8.0), 5.2, .26), ((-3.0, -4.5, 7.2), 3.0, .20), ((2.4, -4.4, 8.0), 4.2, .22)], hangs=.35))
    return _tears[0](P)


def hairline(P):
    """> 0: towards the crown, where unpainted wax was poured over the forehead and ran down in scallops."""
    a = np.arctan2(P[:, 0], P[:, 2] - 5.2); return -P[:, 1] - 4.55 + .75 * (.5 + .5 * np.cos(9 * a + .9 * np.sin(3 * a + 1.0))) ** 1.6 * (.8 + .3 * np.sin(4 * a + .5)) - .25 * np.abs(a)


def coat_(P):
    d = whole(droop(P)); h = P[:, 2] - edge(P); hl = hairline(P); t = .13 + .09 * step(-.04, .06, hl) + .07 * np.exp(-((hl - .14) / .14) ** 2) + .09 * np.exp(-(np.clip(h, -.2, 9) / .32) ** 2); return smax(d - t, -h, .09)


def mask(P):
    """The ivory face, lower jaw left out."""
    d = smin(coat_(P), tears(P), .14); d = smax(d, crown(P), .12); d = sub(d, hollow(P), .08); return smax(sub(d, slot(P), .08), mouthline(P) - .03, .07)


BEARD = [((.35, 5.95), .95, .24), ((-.75, 5.75), 1.45, .27), ((1.35, 5.20), .75, .21), ((-1.70, 4.70), .90, .22)]; _beard = []


def beard(P):
    """Frozen drips under the chin, each rooted in the wax above it."""
    if not _beard:
        T = []
        for (x, y), L, r in BEARD:
            z = np.linspace(3.6, 6.2, 60); i = int(np.argmax(coat_(np.stack([np.full(60, x), np.full(60, y), z], 1).astype(F)) < 0)); T.append(((x, y, float(z[i]) + .12), L + .12, r))
        _beard.append(hang(T, 3, 1.25, .10, .60))
    return _beard[0](P)


def jaw(P):
    """Chin and lower lip, with frozen drips under the chin."""
    return smin(smax(sub(coat_(P), slot(P), .08), .03 - mouthline(P), .07), beard(P), .22)


def back(P):
    """The unpainted back of the head with the closed neck and the collars that swallow the bearers' shoulders."""
    d = smax(skull(P), whole(droop(P)) + .30 * step(4.7, 5.5, P[:, 2]), .05); d = smin(d, collars(P), .55); d = smin(d, ears(P), .12); d = smax(d, crown(P) + .10, .12); return sub(d, hollow(P), .08)


# ------------------------------------------------------------------ paint: the sort of face that is painted on a doll
ARCH = [v(.62, -2.42, 0), v(1.25, -2.90, 0), v(2.05, -3.02, 0), v(2.80, -2.62, 0), v(3.25, -2.05, 0)]


def made_up(base, raw):
    S = spline(ARCH, 6).astype(F)[:, :2]
    def paint(P, N, c):
        q = droop(P); s = sym(q); col = base(P, N, c); wear = fbm(P, 2.2, 21, 3)
        col = mix(col, H_("#c8705a"), .50 * np.exp(-(length((s - v(2.50, 1.35, 7.75)) * v(1, 1, .7)) / 1.05) ** 2) * step(.25, .55, wear))
        lip = np.minimum(upperlip(q), lowerlip(q)); col = mix(col, H_("#a9574c") * (.85 + .3 * wear)[:, None], step(.13, .03, lip) * .85 * step(.30, .42, wear + .14)); col = mix(col, H_("#4a1f18"), step(.10, .02, slot(P)) * step(1.20, .85, np.abs(P[:, 0])) * .8)
        d = np.sqrt(((s[:, None, :2] - S[None]) ** 2).sum(2)); t = d.argmin(1) / (len(S) - 1); w = .17 * np.sin(np.pi * np.clip(t * .9 + .10, 0, 1)) ** .6; strokes = .5 + .5 * np.sin(s[:, 0] * 16 + s[:, 1] * 9 + 3 * noise(P, 3, 4)); col = mix(col, H_("#5a3720"), step(w, w * .45, d.min(1)) * step(6.6, 7.2, P[:, 2]) * (.70 + .25 * strokes) * step(.28, .40, wear))
        col = mix(col, H_("#9c6a58"), .30 * np.exp(-((length(s - EYE.astype(F)) - 1.42) / .20) ** 2) * step(-.2, .6, q[:, 1] - EYE[1])); m = step(-.03, .05, hairline(P)); return mix(col, raw(P, N, c), m)
    return paint
