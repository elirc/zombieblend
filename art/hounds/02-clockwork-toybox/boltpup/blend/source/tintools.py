"""Tin-toy helpers for Boltpup: nuts, bolts and folded sheet metal, with chipped enamel and bright threads (plain numpy).
The enamel, brass and saw-tooth helpers follow the ones Keywound uses, so the wave belongs together."""
import math
from kit import *

M = mesh
RED, BLUE, NAVY, CREAM, BRASS, STEEL, DARK = "#a8332a", "#2f5a78", "#1d3243", "#d8caa0", "#a87c2f", "#8b8f8d", "#15181b"


def hx(h): return hexrgb(h)[None]


# ---------------------------------------------------------------- shapes
def ybox(st):
    """Folded box running forwards.  st: [(y, z low, z high, half width low, half width high, corner cut) ...]"""
    return M.loft([[(h0 - c, y, z0), (h0, y, z0 + c), (h1, y, z1 - c), (h1 - c, y, z1), (-h1 + c, y, z1), (-h1, y, z1 - c), (-h0, y, z0 + c), (-h0 + c, y, z0)] for y, z0, z1, h0, h1, c in st])


def hexbar(st, cx=0.0):
    """Six-sided bar running forwards, flat on top.  st: [(y, centre z, half width across the corners[, squash of the height]) ...]"""
    return M.loft([[(cx + q[2] * math.cos(math.radians(60 * i)), q[0], q[1] + q[2] * (q[3] if len(q) > 3 else 1) * math.sin(math.radians(60 * i))) for i in range(6)] for q in st])


def nut(y0, y1, z, r, ch=.18, band=0.0, end=.60):
    """A big hex nut lying along the body, with turned-down ends and, if band > 0, a raised strap round the middle."""
    m = (y0 + y1) / 2; s = [(y0, z, r * end), (y0 + ch * .35, z, r * .86), (y0 + ch, z, r)]; w = (y1 - y0) * .13
    if band: s += [(m - w - .02, z, r), (m - w, z, r + band), (m + w, z, r + band), (m + w + .02, z, r)]
    return hexbar(s + [(y1 - ch, z, r), (y1 - ch * .35, z, r * .86), (y1, z, r * end)])


def bolt(a, b, r, head=.0, hh=.0, turns=4, n=6, depth=.24):
    """Threaded bolt from a (sunk) to b (top), with a hex head of radius `head` and height hh, slightly crowned."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = float(np.linalg.norm(b - a)); p = [(0, r)]; e = 1 - hh / L
    for i in range(turns): p += [((i + .30) / turns * e, r), ((i + .75) / turns * e, r * (1 - depth))]
    p += [(e, r * (1 - depth))]
    if head: p += [(e + .001, head), (1 - .22 * hh / L, head), (1, head * .72)]
    return M.lathe(a, b, p, n)


def wingnut(c, r, s=1, tilt=20):
    """Wing nut on the outside of a joint, axis along x.  c: point on the plate."""
    c = np.asarray(c, float); R = rot(tilt, 0, 0); w = lambda k: M.loft([[(x, k * a, b) for x, a, b in q] for q in ([(0, r * .25, -r * .24), (.02, r * .25, r * .24), (r * .55, r * .25, r * .20), (r * .55, r * .25, -r * .20)], [(r * .30, r * 1.15, -r * .34), (r * .32, r * 1.15, r * .34), (r * .92, r * 1.15, r * .26), (r * .92, r * 1.15, -r * .26)], [(r * .55, r * 1.50, -r * .16), (r * .56, r * 1.50, r * .16), (r * .96, r * 1.50, r * .12), (r * .96, r * 1.50, -r * .12)])])
    m = M.lathe((-.05, 0, 0), (r * .85, 0, 0), [(0, r * .62), (.7, r * .50), (1, r * .26)], 7) + w(1) + w(-1); m = m.at(c, R); return m if s > 0 else m


def saw(p, q, down, n, depth, thick, out, skew=.5, rag=0.0, seed=0):
    """Strip of sheet metal cut into n saw teeth along its lower edge (see Keywound)."""
    p, q, down = (np.asarray(a, float) for a in (p, q, down)); L = np.linalg.norm(q - p); e = (q - p) / L; d = np.linalg.norm(down); w = down / d; nrm = np.cross(e, w); nrm = nrm / np.linalg.norm(nrm); nrm = nrm if nrm @ np.asarray(out, float) > 0 else -nrm; rnd = np.random.default_rng(seed); pts = [(0, 0), (L, 0)]
    for i in range(n, 0, -1): pts += [(i / n * L, d), ((i - 1 + skew) / n * L, d + depth * (1 - rag * rnd.random()))]
    pts.append((0, d)); P = np.array([p + e * a + w * b for a, b in pts]); return M.loft([[tuple(x) for x in P], [tuple(x) for x in P + nrm * thick]])


def sheet(pts, thick, bend=None):
    """Cut-out of sheet metal: outline [(y, z) ...] standing in the YZ plane, `thick` along x.  bend(y, z) -> how far the sheet is pushed out along x."""
    b = bend or (lambda y, z: 0.0); p = pts if sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) > 0 else pts[::-1]; return M.loft([[(b(y, z) - thick / 2, y, z) for y, z in p], [(b(y, z) + thick / 2, y, z) for y, z in p]])


# ---------------------------------------------------------------- paints
def enamel(base=RED, pattern=None, chip=.5, fade=.25, rust=.5, grime=.5, scratch=.5, gloss=.5, under="#c9bc98", metal=STEEL, seed=0, mud=0.0, k=1.0):
    """Printed tin: pattern(P, N, col) -> col is the print; over it sun fade, scratches, chips with a pale rim and rusty metal, dirt in the folds.  mud: height in studs up to which the floor has dirtied it.  k: size of the wear."""
    def paint(P, N, c):
        Q = P / F(k); col = hx(base) + 0 * P; col = pattern(P, N, col) if pattern else col; col = col * (.88 + .26 * fbm(Q, 1.3, seed, 3))[:, None]; f = fade * step(.40, .70, fbm(Q, 1.0, seed + 2, 2) + .22 * np.clip(N[:, 2], 0, 1)); col = mix(col, col.mean(1, keepdims=True) * np.array([[1.16, 1.08, .92]], F) + .07, f)
        s = noise(Q * np.array([[9, 1.6, 9]], F), 1.0, seed + 6); g = step(.45, .75, fbm(Q * np.array([[.8, .5, 2.2]], F), 1.0, seed + 13, 2)); col = mix(col, np.minimum(col * 1.38 + .07, 1), gloss * .55 * g * np.clip(.35 + N[:, 2] + .4 * np.abs(N[:, 0]), 0, 1)); col = mix(col, np.minimum(col * 1.5 + .1, 1), step(.80, .86, s) * scratch * .5)
        w = .72 * fbm(Q, 2.6, seed + 4, 4) + .28 * noise(Q, 8, seed + 5) + .34 * c["edge"] + .05 * (1 - c["ao"]); t = .82 - .20 * chip; bare = hx(metal) * (.50 + .6 * noise(Q, 7, seed + 7))[:, None]; bare = mix(bare, hx("#6e3d22"), step(.44, .60, fbm(Q, 3.6, seed + 8, 3)) * (.35 + rust))
        run = fbm(Q * np.array([[7, 7, .8]], F), 1.0, seed + 11, 2) + .5 * np.clip(w - t + .10, 0, .12); col = mix(col, hx("#7a4425"), step(.62, .78, run) * rust * .45 * step(.3, -.2, N[:, 2])); col = mix(col, hx(under) * .80, step(t - .030, t - .018, w) * .8); col = mix(col, bare, step(t - .006, t + .006, w))
        if mud: col = mix(col, hx("#2b2018"), .8 * step(.15, .75, 1.15 * np.clip(1 - P[:, 2] / mud, 0, 1) + .9 * (fbm(Q, 2.4, seed + 15, 3) - .5)))
        return mix(col, hx("#1a1512"), np.clip(grime * (.75 * c["cav"] + .35 * (1 - c["ao"])), 0, .85))
    return paint


def steel(base="#6a6f72", rusty=.4, shine="#e6e8e0", seed=0, axis=None, pitch=.0):
    """Plated iron: a painted sky above, a dark horizon, rust in the hollows.  With axis and pitch the threads are drawn round it."""
    def paint(P, N, c):
        n = N[:, 2] + .25 * N[:, 1] + .18 * (fbm(P, 1.2, seed + 9, 2) - .5); col = hx(base) * (.78 + .4 * fbm(P, 3.0, seed, 3))[:, None]; col = mix(col, hx("#191d21"), .65 * step(.30, .02, np.abs(n + .12))); col = mix(col, hx("#aeb6b6"), .7 * step(.15, .45, n)); col = mix(col, hx(shine), .75 * step(.62, .85, n))
        if axis is not None: t = (P @ unit(np.asarray(axis, F))) / pitch; col = mix(col, hx("#1b1a19"), .7 * step(.30, .12, np.abs(t % 1 - .5)))
        col = mix(col, hx("#7a4425"), rusty * step(.46, .62, fbm(P, 2.8, seed + 4, 3) + .25 * c["cav"])); return mix(mix(col, hx("#121314"), .7 * c["cav"]), hx(shine), .6 * c["edge"])
    return paint


def brass(base=BRASS, green="#4f8a76", dark="#3a2408", shine="#ffe7a0", age=.35, seed=0):
    def paint(P, N, c):
        n = N[:, 2] + .30 * N[:, 1] + .22 * (fbm(P, .9, seed + 9, 2) - .5); col = hx(base) * (.80 + .36 * fbm(P, 2.2, seed, 3))[:, None]; col = mix(col, hx(dark) * 1.15, .62 * step(.30, .05, np.abs(n + .12))); col = mix(col, hx("#d9a848"), .75 * step(.22, .50, n)); col = mix(col, hx(shine), .72 * step(.62, .80, n) * step(1.10, .95, n))
        g = fbm(P, 2.6, seed + 3, 4) + .20 * c["cav"] + .10 * (1 - c["ao"]); t = .80 - .3 * age; col = mix(col, hx(dark), step(t - .10, t, g) * .55); col = mix(col, hx(green) * (.7 + .5 * noise(P, 8, seed + 5))[:, None], step(t + .02, t + .07, g) * .8); return mix(mix(col, hx(dark), .75 * c["cav"]), hx(shine), .7 * c["edge"])
    return paint


def lens(c, axis, r, hot="#f0fffb", mid="#35d6c4", cool="#0b6f78", dark="#04282d", slit=0.0):
    """Glowing glass eye: white-hot in the middle, dark at the rim; slit: half width of an upright pupil, as a share of r."""
    a = unit(np.asarray(axis, F)); side = unit(np.cross(a, v(0, 0, 1)))

    def paint(P, N, k):
        q = P - np.asarray(c, F); q = q - (q @ a)[:, None] * a; d = length(q) / r; col = mix(hx(hot) + 0 * P, hx(mid), step(.22, .55, d)); col = mix(col, hx(cool), step(.62, .90, d)); col = mix(col, hx(dark), step(.90, 1.02, d)); return mix(col, hx(dark), step(slit * 1.4, slit * .7, np.abs(q @ side) / r)) if slit else col
    paint.lit = 1.0; return paint


# ---------------------------------------------------------------- prints
def star(P, col, c, r, colour, axis=0, n=5, inner=.45, phase=90, soft=.014):
    i, j = [(1, 2), (0, 2), (0, 1)][axis]; x, y = P[:, i] - c[i], P[:, j] - c[j]; a = (np.degrees(np.arctan2(y, x)) - phase) % (360 / n); a = np.minimum(a, 360 / n - a) / (180 / n); R = r / (a * (1 / inner - 1) + 1); return mix(col, hx(colour), step(R + soft, R - soft, np.hypot(x, y)))


def studs(P, col, pts, r=.06):
    """Rivets punched into the sheet: shadow below, light above."""
    for p in pts:
        q = P - np.asarray(p, F); d = length(q); m = d < r * 2.4
        if m.any(): e = d[m] / r; up = q[m][:, 2] / r; c = mix(col[m], col[m] * .32, .85 * step(1.75, 1.05, e)); c = mix(c, np.minimum(col[m] * 1.25 + .10, 1), step(1.08, .85, e)); c = mix(c, hx("#fff4dc"), .75 * step(.55, .2, np.hypot(e, up - .35))); col = col.copy(); col[m] = c
    return col
