"""Puts the prints on the body and cuts the shadows into them the way a woodcut does: lines that swell until they meet."""
from kit import *
from muralform import *
import prints
from prints import K, C, R, W

LIGHT = unit(v(0, .40, .90))
S = prints.cached(prints.sheets)
lum = lambda c: c @ v(.3, .5, .2)


def woodcut(base, along, pitch=.25, dark=1.0, light=1.0, seed=0):
    """base: paint.  along(P): studs along which the shading lines are counted.  Shadows are cut as black lines that widen, light on black as thin bare strokes."""
    def paint(P, N, c):
        col = base(P, N, c); tone = np.clip(.5 + .5 * (N @ LIGHT), 0, 1) * (.42 + .58 * c["ao"]); h = along(P) / pitch + .55 * noise(P, .9, seed + 3); t = np.abs(h - np.floor(h) - .5) * 2; long_ = noise(P * v(1, 1, 1) + 7, 2.1, seed + 5)
        s = step(.44, .02, tone + .10 * (long_ - .5)) * dark; k = step(s + .10, s - .10, t) * step(.02, .12, s); col = mix(col, K[None], k)
        g = step(.70, 1.0, tone) * light * .34 * step(.42, .56, long_); w = step(g + .08, g - .08, 1 - t) * step(.02, .08, g) * step(.22, .10, lum(col)); return mix(col, C[None] * .95, w)
    return paint


def flat(col, var=.05):
    col = np.asarray(col, F) if not isinstance(col, str) else hexrgb(col); return lambda P, N, c: np.tile(col, (len(P), 1)) * (1 - var / 2 + var * noise(P, 2.3, 5))[:, None]


def axis_(a, b):
    a, b = A(*a), A(*b); d = unit3(b - a); return lambda P: (P - v(*a)) @ v(*d)


def onlimb(sheet, a, b, front, side, r, v0=0.0, u0=0.0):
    """Sheet rolled round a limb from b (lower end, v = 0) to a.  front: direction in the middle of the sheet, side: 1 when it is read from the right side of the body, -1 from the left."""
    a, b = A(*a), A(*b); z = unit3(a - b); f = A(*front); f = unit3(f - z * (f @ z)); g = np.cross(z, f); c = S[sheet]

    def paint(P, N, _):
        q = P - v(*b); x, y = q @ v(*f), q @ v(*g); return c(c.w / 2 + u0 + np.arctan2(y, x) * r, q @ v(*z) + v0)
    return paint


def torso(P, N, _):
    """Belly and chest from below, flanks from the side."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2] - 7.85; a = np.degrees(np.arctan2(np.abs(x), -z)); f = S["front"](2.7 - x * 1.0, (y + 2.35) * 1.0); r = S["flankR"](y + 5.0, (a - 46) * .0415); l = S["flankL"](4.6 - y, (a - 46) * .0415); s = mix(l, r, (x > 0).astype(F))
    e = a - 50 - 9 * (noise(P, 1.7, 41) - .5) - 5 * (noise(P, 5, 42) - .5); out = mix(f, s, (e > 0).astype(F)); out = mix(out, W[None], (np.abs(e - 1.2) < 1.3).astype(F)); return mix(out, K[None], (np.abs(e + .8) < .7).astype(F))


STARS = [(.55, .15, .34), (1.55, .75, .42), (2.75, .25, .36), (3.7, .95, .40), (.9, 1.75, .38), (2.2, 1.65, .46), (3.4, 2.15, .36), (1.4, 2.75, .40), (2.6, 2.95, .34), (.3, 3.0, .32), (3.9, 3.35, .42), (.95, 3.85, .36), (2.05, 4.0, .40), (3.2, 4.2, .34)]


def starry(P, N, _, seed=0):
    """The trunks: a night sky of cut stars, laid on from the nearest side."""
    n = np.abs(N); m = n.argmax(1); q = np.where((m == 0)[:, None], np.stack([P[:, 1], P[:, 2]], 1), np.where((m == 1)[:, None], np.stack([P[:, 0], P[:, 2]], 1), np.stack([P[:, 0], P[:, 1]], 1))); q = q + v(20 + seed * 1.3, 20.4); d = np.full(len(P), 9.0, F); q = np.stack([q[:, 0] % 4.3, q[:, 1] % 4.6], 1)
    for x, y, r in STARS:
        e = q - v(x, y); a = np.arctan2(e[:, 0], e[:, 1]) + x * 3; w = np.pi / 5; a = np.abs((a + w) % (2 * w) - w); l = np.hypot(e[:, 0], e[:, 1]); d = np.minimum(d, (l * np.cos(a) + l * np.sin(a) * 1.05 - r * .62))      # five straight-sided points
    return mix(np.tile(K, (len(P), 1)), C[None], step(.018, -.018, d))


def hips_paint(P, N, c):
    y = P[:, 1] + .05 * np.sin(P[:, 0] * 3); out = mix(starry(P, N, c), torso(P, N, c), step(-1.98, -1.94, y)); b = (y < -1.95) & (y > -2.42); out = np.where(b[:, None], R, out); t = np.abs(P[:, 1] + 2.19); g = np.arctan2(P[:, 0], P[:, 2] - 7.85) * 3.2; return np.where((b & (np.hypot((g % .5) - .25, t) < .10) | (np.abs(y + 1.95) < .04) | (np.abs(y + 2.42) < .04))[:, None], C, out)


def thigh_paint():
    ax = axis_(HIP, KNE); L = float(np.linalg.norm(KNE - HIP)); w = onlimb("shin", KNE, ANK, (.75, .66, 0), 1, .95, .2, 1.4)
    def paint(P, N, c): t = ax(P) / L; s = starry(P, N, c, 1); st_ = R * F(1); stripe = (np.abs((P - v(*(HIP + (KNE - HIP) * .4))) @ v(0, .90, .44)) < .20) & (P[:, 0] > 1.6); s = np.where(stripe[:, None], st_, s); return mix(s, w(P, N, c), step(.60, .62, t))
    return paint


def snake(P, N, c):
    """A long snake wound round the right forearm, its head on the back of the wrist."""
    z = unit3(WRI - ELB); f = unit3(A(1, .45, 0) - z * (A(1, .45, 0) @ z)); g = np.cross(z, f); q = P - v(*ELB); s = q @ v(*z); a = np.arctan2(q @ v(*g), q @ v(*f)); L = float(np.linalg.norm(WRI - ELB)); pt = 1.28
    h = s / pt - a / (2 * np.pi) + .10; k = np.floor(h + .5); d = (h - k) * pt; run = (k + a / (2 * np.pi)) ; hw = .40 * step(-.6, .3, s) * step(L + .02, L - .75, s) + .10; body = np.abs(d) / hw
    u = (a / (2 * np.pi) + k) * 7; dia = np.abs((u % 1) - .5) * 2 + np.abs(d) / hw * 1.15; col = np.tile(K, (len(P), 1)); fleck = noise(np.stack([a * 2.2, s * 9, k * 0], 1), 1.0, 3) > .74; col = np.where((fleck & (body > 1.25))[:, None], C * .9, col); col = np.where((body < 1.16)[:, None], C, col)
    col = np.where((body < .96)[:, None], R, col); col = np.where((dia < .86)[:, None] & (body < .96)[:, None], K, col); col = np.where((dia < .46)[:, None] & (body < .96)[:, None], C, col); return col.astype(F)


def hand_paint(side):
    """Old bills pasted round the heel and the edges of the hand; dark on top, with the tendons cut out of the block."""
    def paint(P, N, _):
        x, y = P[:, 0] * side - 3.0, P[:, 1] - 3.30; a = np.arctan2(x, y); r = np.hypot(x, y); z = P[:, 2]; low = N[:, 2] < -.55
        up = S["back"](1.4 + x, 4.35 - P[:, 1] + .30); out = S["heel"](4.0 - side * a * 1.24, z + .30 * np.clip(1.2 - r, 0, 1)); m = step(.50, .56, N[:, 2]) * step(1.12, 1.02, np.abs(x)) * step(-.55, -.45, y)
        c = mix(out, up, m); edge = (np.abs(m - .5) < .42); c = np.where(edge[:, None], W, c); knuckle = (P[:, 1] > 4.02) & (N[:, 2] > .2); c = np.where(knuckle[:, None], C, c); return np.where(low[:, None], K, c).astype(F)
    return paint


def finger_paint(word, side):
    """One big letter on every finger, to be read by whoever stands in front of him; two bars across the first joint."""
    order = {j: q for j, q in zip((3, 2, 1, 0) if side > 0 else (0, 1, 2, 3), word)}

    def paint(P, N, _):
        x = P[:, 0] * side - KNU[0]; i = np.clip(np.digitize(x - .04 * (P[:, 1] - KNU[1]) * np.sign(x), [-.58, 0, .57]), 0, 3); f = np.array(FING, F)[i]; dx = x - f[:, 0]; dy = P[:, 1] - KNU[1]; g = np.radians(f[:, 2]); ln = -dx * np.sin(g) + dy * np.cos(g); ly = ln / f[:, 1]; lx = dx * np.cos(g) + dy * np.sin(g); top = N[:, 2] > .12
        col = np.tile(C, (len(P), 1)); u = .5 - lx * side / (f[:, 3] * 1.86); w = 1.2 * (1.06 - ly) / .54
        for j, q in order.items(): k = (i == j) & top & (u > .01) & (u < .99) & (w > .01) & (w < 1.19); col[k] = S["letter" + q](u[k], w[k])
        bar = (np.abs(ly - .455) < .028) | (np.abs(ly - .37) < .028); col = np.where((bar & top)[:, None], K, col); return np.where((N[:, 2] < -.4)[:, None], K, col).astype(F)
    return paint


def thumb_paint(side):
    """Two bars across the joint, like the fingers, and a star on the last joint; dark underneath."""
    def paint(P, N, _):
        x, y = P[:, 0] * side, P[:, 1]; s = (y - 3.0) * .85 + (2.28 - x) * .50; lat = (x - np.where(y < 4.22, 1.82 - .50 * (y - 3.62), 1.52 - .04 * (y - 4.22))) * .89; col = np.tile(C, (len(P), 1)); col = np.where(((np.abs(s - .84) < .04) | (np.abs(s - .98) < .04))[:, None], K, col)
        a = np.arctan2(lat, s - 1.46); w = np.pi / 5; a = np.abs((a + w) % (2 * w) - w); l = np.hypot(lat, s - 1.46); d = l * np.cos(a) + l * np.sin(a) * 1.05 - .30 * .62; col = np.where(((d < 0) & (N[:, 2] > .1))[:, None], K, col); return np.where((N[:, 2] < -.4)[:, None], K, col).astype(F)
    return paint


def flap_paint(P, N, c):
    """Print outside, bare paper inside."""
    y = P[:, 1]; col = S["flap"](P[:, 0] + 2.6, P[:, 2] - 4.90); return np.where((N[:, 1] < .15)[:, None], col, W * .9).astype(F)


def head_paint(P, N, _):
    p = (P - v(*HEAD)) / F(HS); x, y, z = p.T; f = S["face"](2 + x, 2.3 + z); col = np.where((N[:, 1] > .18)[:, None] & (y > .6)[:, None], f, C)
    line = .98 - .55 * np.clip(.95 - y, 0, 2) + .22 * np.abs(x); hair = z > line; part = np.abs(x) < .05; a = np.arctan2(x, y + .4) * 7; gouge = (np.abs((a % 1) - .5) < .10) & (noise(P * v(1.2, 1.2, .5), 1.6, 9) > .5); col = np.where(hair[:, None], K, col); col = np.where((hair & (part | gouge))[:, None], C, col); return np.where((z < -.60)[:, None] & (N[:, 2] < -.5)[:, None], R * .35, col).astype(F)


def jaw_paint(P, N, _):
    p = (P - v(*HEAD)) / F(HS); x, y, z = p.T; col = np.where((N[:, 1] > .18)[:, None], S["face"](2 + x, 2.3 + z), C); return np.where((z > -.90)[:, None] & (N[:, 2] > .4)[:, None], R * .4, col).astype(F)


def boot_paint(P, N, c):
    z = P[:, 2]; y = P[:, 1]; x = P[:, 0] - ANK[0]; col = np.tile(K, (len(P), 1)); col = np.where((z < .33)[:, None], R, col); col = np.where((np.abs(z - .34) < .045)[:, None], C, col); s = (z * .8 - y * .6); lace = (N[:, 1] > .2) & (np.abs(x) < .42) & (z > .75) & (np.abs(((s / .30) % 1) - .5) < .13) & (np.abs(x) < .34); return np.where(lace[:, None], C, col).astype(F)


def title_paint(P, N, c):
    x, y, z = P[:, 0], P[:, 1], P[:, 2] - 7.9; a = np.degrees(np.arctan2(np.abs(x), z)); out = N[:, 0] * x + N[:, 2] * z > 0; w = np.clip((np.where(x > 0, 82, np.where(y > -1.17, 71, 80)) - a) * .0475, 0, 3.8); col = np.where((x > 0)[:, None], S["titleR"](y + 4.7, w), S["titleL"](3.5 - y, w)); return np.where(out[:, None], col, W * .92).astype(F)


def two_sided(front, back, c0, axis=None):
    """Cuffs: print outside, bare paper inside."""
    c0 = v(*c0); ax = v(*unit3(axis)) if axis is not None else None

    def paint(P, N, c):
        q = P - c0; q = q - (q @ ax)[:, None] * ax if ax is not None else q; return np.where((np.einsum("ij,ij->i", q, N) > 0)[:, None], front(P, N, c), back(P, N, c)).astype(F)
    return paint


def rays(c0, axis, a, b, n=9):
    M = frame(axis)
    def paint(P, N, c): q = (P - v(*c0)) @ M; t = np.arctan2(q[:, 1], q[:, 0]) / (2 * np.pi) * n; return np.where(((t % 1) < .5)[:, None], a, b).astype(F) * np.ones((len(P), 1), F)
    return paint


def ember(P, N, c):
    """The light inside him, behind the hoops and slats he is built on."""
    y, z = P[:, 1] + .15, P[:, 2] - 7.42; h = .5 + .5 * np.sin(y * 2.1 + 1.2) * np.cos(z * 1.7); g = z - .45 * y; r = np.abs(g + .25) + .35 * (noise(P, 1.8, 3) - .5); col = mix(np.tile(hexrgb("#ffd9a0"), (len(P), 1)), hexrgb("#ff4a32")[None], step(.05, .42, r)); col = mix(col, hexrgb("#a3150f")[None], step(.50, .95, r))
    t = np.abs(((y + .10 * z) / .46) % 1 - .5) * .46; q = np.abs((z - .16 * y) / .78 % 1 - .5) * .78; return mix(col, hexrgb("#1c0a08")[None], np.maximum(step(.085, .055, t), step(.075, .045, q)))


ember.lit = 1.0


def eye_paint(P, N, c):
    """Burning slits: white-hot along the middle."""
    p = (P - v(*HEAD)) / F(HS); x = np.abs(p[:, 0]) - .47; z = p[:, 2] - .24 - .32 * x; r = np.hypot(x / .22, z / .085); return mix(np.tile(hexrgb("#ffe9bd"), (len(P), 1)), hexrgb("#ff3a22")[None], step(.35, .95, r))


eye_paint.lit = 1.0
