"""What is printed and brushed on the pile."""
from pileform import *
from card import *
import card

S = card.cached(faces.drawn, faces.__file__)
LIGHT = unit(v(0, .40, .90)); lum = lambda c: c @ v(.3, .5, .2)
INSIDE = dict(Weeper=0, Gaoler=1, Sun=2, Lady=1, Snoop=2, Domino=0, Baby=1, Turncoat=2, Harlequin=0, Biter=1, BiterJaw=2)


def flat(col, var=.06):
    col = np.asarray(col, F) if not isinstance(col, str) else hexrgb(col); return lambda P, N, c: np.tile(col, (len(P), 1)) * (1 - var / 2 + var * noise(P, 2.3, 5))[:, None]


def grain(P, col, k=.10): return col * (1 - k * step(.55, .75, noise(P * v(1, 1, .35), 5.0, 4)))[:, None]


def mask_paint(n):
    """Front: the drawing.  Hollow side: scraps of old bills.  Rim: the bare torn edge of the card."""
    c, R_, s = seat(n); c0, Ri, sheet_, back = v(*c), R_.astype(F), S[n], S["inside%d" % INSIDE[n]]

    def paint(P, N, _):
        p = (P - c0) @ Ri / F(s); q = N @ Ri; fr = sheet_(p[:, 0] + sheet_.w / 2, p[:, 2] + sheet_.h / 2); bk = back(p[:, 0] % 6, (p[:, 2] + 3) % 6); edge = C * (.80 + .20 * step(.3, .6, noise(P, 6.0, 2)))[:, None]
        wear = step(.70, .78, noise(P, 1.3, 11) * .6 + noise(P, 4.5, 12) * .4) * step(.25, .10, lum(fr)); fr = mix(fr, C * .85, wear * .7); return np.where((q[:, 1] > .12)[:, None], grain(P, fr), np.where((q[:, 1] < -.12)[:, None], bk, edge)).astype(F)
    return paint


def bundled():
    """The post: black poster backs with cream torn edges running round it aslant."""
    def paint(P, N, c):
        h = P[:, 2] * .9 + P[:, 1] * .5 + .35 * P[:, 0] + .30 * noise(P, 1.1, 3); t = (h / .62) % 1; col = np.tile(K, (len(P), 1)); col = np.where((t < .16)[:, None], C * .9, col); k = np.floor(h / .62); col = np.where(((k % 4 == 1) & (t >= .16))[:, None], R * .75, col); col = np.where(((k % 4 == 3) & (t > .5) & ((P[:, 0] * 2.2 + P[:, 1]) % .5 < .22))[:, None], C * .7, col); return col.astype(F)
    return paint


def two_sided(out, inn, c0, ax):
    c0, ax = v(*c0), v(*unit3(ax)); out, inn = np.asarray(out, F), np.asarray(inn, F)

    def paint(P, N, c): q = P - c0; q = q - (q @ ax)[:, None] * ax; return np.where((np.einsum("ij,ij->i", q, N) > 0)[:, None], out, inn).astype(F)
    return paint


def pleats(a, b):
    """Collars: one colour on each face of the folds."""
    a, b = np.asarray(a, F), np.asarray(b, F); return lambda P, N, c: grain(P, np.where((noise(P, 1.7, 7) > .52)[:, None], a, a * .92) * 1.0) if b is None else grain(P, mix(np.tile(a, (len(P), 1)), b[None], step(.36, .30, c["ao"])))


def spiral_rod(): return lambda P, N, c: np.where((((P @ v(.9, 1.3, 1.1)) / .5) % 1 < .5)[:, None], C, K).astype(F)


def axes_(a, b):
    d = unit3(A(*b) - A(*a)); M_ = frame(d).astype(float); return v(*a), M_.astype(F), float(np.linalg.norm(A(*b) - A(*a)))


def scroll(a, b, rad, i):
    """A rolled sheet: printed outside, a spiral of layers on its ends."""
    a0, M_, L = axes_(a, b); col = (C, W, C, R * 1.0, C)[i % 5]

    def paint(P, N, c):
        q = (P - a0) @ M_; r = np.hypot(q[:, 0], q[:, 1]); th = np.arctan2(q[:, 1], q[:, 0]) / (2 * np.pi); end = np.abs(N @ M_[:, 2]) > .7; w = ((r / rad * 2.6 - th) % 1) < .42; e = np.where((w & (r > .06))[:, None], K, W)
        s_ = np.where((np.abs(q[:, 2] / L - .5) > .40)[:, None], K, np.where((((q[:, 2] / L * 5) % 1) < .18)[:, None], K, col)); s_ = np.where((np.abs(((th * 1.0 + .13 * i) % 1) - .5) < .035)[:, None], K * .8, s_); return np.where(end[:, None], e, s_).astype(F)
    return paint


def tube_pts(p): p = [A(*q) for q in p]; t = np.linspace(0, 1, 7); return [((1 - u) ** 3)[()] * p[0] + 3 * u * (1 - u) ** 2 * p[1] + 3 * u * u * (1 - u) * p[2] + u ** 3 * p[3] for u in t]


def taper(r): return [r * (1 - .80 * u) for u in np.linspace(0, 1, 7)]


def banded(pts, a, b, w=.55):
    a, b = np.asarray(a, F), np.asarray(b, F); p, q = A(*pts[0]), A(*pts[-1]); L = tube_pts(pts) if len(pts) == 4 else [p, q]; X = np.array(L, F); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))])

    def paint(P, N, c):
        best = np.full(len(P), 9e9, F); at = np.zeros(len(P), F)
        for i in range(len(X) - 1): d = X[i + 1] - X[i]; t = np.clip((P - X[i]) @ d / (d @ d), 0, 1); r = np.linalg.norm(P - X[i] - t[:, None] * d, axis=1); at = np.where(r < best, s[i] + t * np.linalg.norm(d), at); best = np.minimum(best, r)
        u = (at / w) % 1; col = np.where((u < .5)[:, None], a, b); return np.where((np.abs(u - .5) < .06)[:, None], C, col).astype(F)
    return paint


def fan_paint():
    o = v(*FAN[0]); Ri = FAN[1].astype(F)

    def paint(P, N, _):
        q = (P - o) @ Ri; r = np.hypot(q[:, 0], q[:, 2]); a = np.degrees(np.arctan2(q[:, 0], q[:, 2])); u = (a + 78) / 17.5; z = np.abs((u % 1) - .5) * 2; col = np.where((r < 1.15)[:, None], np.where((z > .55)[:, None], C, K), K * 1.2); col = np.where((r > 2.48)[:, None], R, col); col = np.where((np.abs(r - 2.42) < .05)[:, None], C, col); col = np.where((np.abs(r - 1.18) < .04)[:, None], C, col)
        d = np.abs((u % 1) - .5) * r * .305 + np.abs(r - 1.82) * .55; return np.where((d < .16)[:, None], C, col).astype(F)
    return paint


def lamp(P, N, c):
    """A paper lantern: light between black hoops and ribs."""
    q = P - v(*LAMP); r = np.hypot(q[:, 0] / LR[0], q[:, 2] / LR[2]) + .25 * (noise(P, 1.6, 3) - .5); col = mix(np.tile(hexrgb("#ffdca6"), (len(P), 1)), hexrgb("#ff4a32")[None], step(.25, .75, r)); col = mix(col, hexrgb("#a3150f")[None], step(.80, 1.0, r)); a = np.arctan2(q[:, 0], q[:, 1]) * 8 / (2 * np.pi) + .5
    t = np.minimum(np.abs((q[:, 2] / .42) % 1 - .5) * .42, np.abs(a % 1 - .5) * 2 * np.pi * np.hypot(q[:, 0], q[:, 1]) / 8); return mix(col, hexrgb("#1c0a08")[None], step(.055, .035, t))


lamp.lit = 1.0


def eyes():
    c, R_, s = seat("Biter"); return sum((mesh.ball(c + R_ @ A(k * .98, .88, .52), (.52, .20, .26), 9, 5, (R_ @ rot(0, -k * 24, 0).astype(float)).astype(F)) for k in (-1, 1)), None)


def eye_paint(P, N, _):
    c, R_, s = seat("Biter"); q = (P - v(*c)) @ R_.astype(F); x = np.abs(q[:, 0]) - .98; z = q[:, 2] - .52 - .42 * x; return mix(np.tile(hexrgb("#ffe0b0"), (len(P), 1)), hexrgb("#ff4326")[None], step(.05, .22, np.hypot(x * .55, z)))


eye_paint.lit = 1.0


def teeth(low=False):
    """Torn card, three-cornered, none like its neighbour."""
    c, R_, s = seat("Biter"); r = np.random.default_rng(7 + low); m = None; E = [(-x, z) for x, z in faces.UPLIP[::1]] + faces.UPLIP[::-1][1:] if not low else [(-1.5, -1.10), (-1.20, -1.18), (-.62, -1.06), (0, -1.02), (.62, -1.06), (1.20, -1.18), (1.5, -1.10)]
    E = np.array(sorted(E)); f = lambda x: np.interp(x, E[:, 0], E[:, 1]); n = 6 if low else 7; h = faces.M["BiterJaw" if low else "Biter"]["fn"](None, None)["h"]
    for i in range(n):
        x = -1.32 + 2.64 * (i + .5) / n if low else -1.36 + 2.72 * i / (n - 1); z = f(x); L = (r.uniform(.38, .62) if not low else r.uniform(.32, .56)) * (1.25 if i in ((1, 5) if not low else (1, 4)) else 1); w = 2.72 / n * r.uniform(.42, .50); d = -1 if not low else 1; y = float(h(np.array([x]), np.array([z - d * .05]))[0]) - .13; tip = x + r.uniform(-.08, .08); t = .10
        q = lambda x, y, z: c + R_ @ A(x, y, z); b = [q(x - w, y - t, z - d * .12), q(x + w, y - t, z - d * .12), q(x + w * .9, y + t * .6, z - d * .12), q(x - w * .9, y + t * .6, z - d * .12)]; g = mesh.loft([b, [q(tip, y - .12, z + d * L)]]); m = g if m is None else m + g
    return m


def gullet():
    """Floor of the mouth, with a torn strip of red poster for a tongue."""
    c, R_, s = seat("Biter"); q = lambda x, y, z: c + R_ @ A(x, y, z); T = [[q(-.42, .05, -1.42), q(0, .05, -1.46), q(.42, .05, -1.42)], [q(-.46, .60, -1.26), q(0, .62, -1.34), q(.46, .60, -1.26)], [q(-.40, 1.10, -1.12), q(.02, 1.12, -1.20), q(.42, 1.08, -1.12)], [q(-.26, 1.62, -1.10), q(.02, 1.50, -1.16), q(.32, 1.66, -1.10)], [q(-.28, 1.98, -1.36), q(.04, 1.82, -1.38), q(.22, 2.02, -1.40)]]
    return mesh.sheet(T, .09) + mesh.loft([[q(x * k, y, z) for x, y in ((-1.35, -.10), (1.35, -.10), (1.15, .62), (.5, 1.0), (-.5, 1.0), (-1.15, .62))] for k, z in ((1.0, -1.42), (.62, -2.0))])


def tights(P, N, c):
    """Black tights, brushed with cream rings that do not meet."""
    s = np.where(P[:, 0] > 0, 1, -1); q = P - v(*HIP) * np.stack([s, s * 0 + 1, s * 0 + 1], 1); d = v(*unit3(KNE - HIP)) * np.stack([s, s * 0 + 1, s * 0 + 1], 1); h = np.einsum("ij,ij->i", q, d) + .10 * noise(P, 1.5, 2); return grain(P, np.where(((h / .42) % 1 < .30)[:, None], C, K)).astype(F)


def stockings(P, N, c): z = P[:, 2] + .06 * noise(P, 2.0, 3); return np.where((((z + P[:, 0] * .25) / .34) % 1 < .45)[:, None], R, C).astype(F)


def boot_paint(P, N, c):
    x, y, z = np.abs(P[:, 0]) - ANK[0], P[:, 1] - ANK[1], P[:, 2]; col = np.tile(K, (len(P), 1)); toe = y > 1.05 + .25 * np.abs(x); col = np.where(toe[:, None], R, col); col = np.where((np.abs(y - 1.05 - .25 * np.abs(x)) < .05)[:, None], C, col); return np.where(((np.abs(x) < .28) & (((y - z * .4) / .27) % 1 < .32) & (y > .15) & (y < .95) & (N[:, 2] > .3))[:, None], C, col).astype(F)


def layers(P, N, c): z = P[:, 2]; k = np.digitize(z, [.17, .33, .48]); col = np.array([K, C, R, C], F)[k]; return np.where((N[:, 2] < -.5)[:, None], K, col).astype(F)


def ties():
    """Mask strings and corners of posters that stick out of the pile: part, hinge, (out, up), length, curl, colour."""
    q = place; o = lambda a, b, out, up: (A(*a), A(*b), (out, up))
    L = [("Base", place("Weeper", (-2.35, -.15, .9)), place("Weeper", (-2.3, -.15, 1.35)), (-1, -.5, .2), (0, -.2, -1), 2.0, 95, R), ("Low", (1.1, -2.0, 5.5), (.5, -2.15, 5.5), (.3, -1, .1), (.2, 0, -1), 2.2, 80, C), ("Mid", (.6, -2.6, 7.2), (1.15, -2.2, 7.4), (.8, -1, .2), (.5, -.2, -1), 1.7, 90, K), ("High", (.6, -1.6, 9.6), (.65, -1.0, 9.9), (1, .1, .5), (.3, 0, -1), 1.9, 110, R), ("Bend", (-.6, -.7, 10.8), (-.6, -.1, 11.0), (-1, 0, .6), (-.4, .1, -1), 1.6, 120, C)]
    a, b = place("Biter", (1.75, -.10, .45)), place("Biter", (1.75, -.10, .05)); a2, b2 = place("Biter", (-1.75, -.10, .05)), place("Biter", (-1.75, -.10, .45)); L += [("Head", a, b, (1, -.6, .1), (.2, -.8, -.7), 2.1, 60, K), ("Head", a2, b2, (-1, -.6, .1), (-.2, -.8, -.7), 1.6, 70, R)]
    return [(p, A(*a), A(*b), (out, up), l, cu, col) for p, a, b, out, up, l, cu, col in L]
