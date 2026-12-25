"""Wooden-toy helpers for Pull-Along: stacked-board solids, splinters and chipped paint over raw timber (plain numpy).
Built on the kit's mesh and paint modules; the enamel and brass paints follow the ones Keywound and Springjaw use, so the wave belongs together."""
import math
from kit import *

M = mesh
RED, BLUE, NAVY, CREAM, BRASS, STEEL, DARK = "#a8332a", "#2f5a78", "#1d3243", "#d8caa0", "#a87c2f", "#8b8f8d", "#15181b"
RAW, GRAIN, PALE = "#9a6b3c", "#4a2c16", "#d9b27c"


def hx(h): return hexrgb(h)[None]


# ---------------------------------------------------------------- shapes
def ccw(p):
    p = [tuple(map(float, q)) for q in p]; return p if sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) > 0 else p[::-1]


def inset(p, d): return M._inset(ccw(p), d)


def yz(p, x): return [(x, a, b) for a, b in p]


def terrace(layers, ch=.06):
    """Boards stacked outwards from the middle and carved from one block.  layers: [(outline [(y, z) ...], outer half width) ...], all with the same number of points in the same order.
    One closed surface: the steps have no hidden faces, so nothing is wasted on them."""
    out = []; ls = [(ccw(p), x) for p, x in layers]
    for p, x in ls: out += [yz(p, x - ch), yz(inset(p, ch * .8), x)]
    return M.loft([[(-x, a, b) for x, a, b in r] for r in out[::-1]] + out)


def slab(p, x0, x1, ch=.05, both=False):
    """One board: outline in (y, z), from x0 to x1.  Its outer rim (and the inner one too if both) is bevelled."""
    p = ccw(p); q = inset(p, ch); s = 1 if x1 > x0 else -1; r = ([yz(q, x0), yz(p, x0 + s * ch)] if both else [yz(p, x0)]) + [yz(p, x1 - s * ch), yz(q, x1)]; return M.loft(r)


def arc(c, r, a0, a1, n): return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


def link(a, ra, b, rb, n=5, bulge=None):
    """Outline of a flat lever: a round eye of radius ra at a and rb at b, joined by straight edges.  bulge: extra points [(share of the way, sideways) ...] on the side that lies left of a -> b."""
    a, b = np.asarray(a, float), np.asarray(b, float); t = math.degrees(math.atan2(*(b - a)[::-1])); p = arc(a, ra, t + 90, t + 270, n) + arc(b, rb, t - 90, t + 90, n)
    if bulge: d = b - a; w = np.array([-d[1], d[0]]) / np.linalg.norm(d); p += [tuple(a + d * u + w * s) for u, s in bulge]
    return p


def splinters(y0, y1, z, n, long, down=-1, seed=0, base=.16, lean=.35, big=()):
    """A torn edge: outline points (y, z) of n uneven splinters between y0 and y1.  long: their usual length; big: {index: length}."""
    r = np.random.default_rng(seed); ys = np.linspace(0, 1, n + 1); ys[1:-1] += r.uniform(-.28, .28, n - 1) / n; z = z if callable(z) else (lambda y, z=z: z); out = []; big = dict(big)
    for i in range(n):
        a, b = y0 + (y1 - y0) * ys[i], y0 + (y1 - y0) * ys[i + 1]; L = big.get(i, long * r.uniform(.45, 1.15)); m = a + (b - a) * (.5 + lean * r.uniform(-.6, 1)); out += [(a, z(a) + down * base * r.uniform(.2, 1)), (m, z(m) + down * L)]
    return out + [(y1, z(y1) + down * base * .5)]


def ring8(hx_, hy, ch): return [(hx_ - ch, -hy), (hx_, -hy + ch), (hx_, hy - ch), (hx_ - ch, hy), (-hx_ + ch, hy), (-hx_, hy - ch), (-hx_, -hy + ch), (-hx_ + ch, -hy)]


def ybox(st):
    """Block running forwards.  st: [(y, z low, z high, half width low, half width high, corner cut) ...]"""
    return M.loft([[(h0 - c, y, z0), (h0, y, z0 + c), (h1, y, z1 - c), (h1 - c, y, z1), (-h1 + c, y, z1), (-h1, y, z1 - c), (-h0, y, z0 + c), (-h0 + c, y, z0)] for y, z0, z1, h0, h1, c in st])


def bolt(c, r, w=.10, axis=(1, 0, 0), n=7):
    """Domed bolt head on a washer.  c: point on the board."""
    a = np.asarray(axis, float); c = np.asarray(c, float); return M.lathe(c - a * .05, c + a * w, [(0, r), (.50, r * .94), (.55, r * .58), (1, r * .30)], n)


def disc(c, r, w, axis=(1, 0, 0), n=14, ch=.05): a = np.asarray(axis, float); c = np.asarray(c, float); return M.lathe(c - a * w, c, [(0, r), (1 - ch / w, r), (1, r - ch)], n)


def cord(pts, r=.14, n=5): return M.sweep(pts, r, n)


# ---------------------------------------------------------------- paints
def raw_wood(axis=(0, 1, 0), base=RAW, dark=GRAIN, light=PALE, seed=0, dirt=.6):
    """Torn, unpainted timber: long grain, pale where it is freshly broken."""
    ax = unit(np.asarray(axis, F))

    def paint(P, N, c):
        t = P @ ax; q = P - t[:, None] * ax; g = fbm(q * 2.6 + (t * .30)[:, None] * ax, 1.0, seed, 3); s = noise(q * 7 + (t * .5)[:, None] * ax, 1.0, seed + 3); col = mix(hx(dark) + 0 * P, hx(base), step(.26, .58, .6 * g + .4 * s)); col = mix(col, hx(light), step(.52, .72, g) * .75); return mix(mix(col, hx("#1a100a"), np.clip(dirt * (.8 * c["cav"] + .5 * (1 - c["ao"])), 0, .9)), hx("#ecd2a0"), .55 * c["edge"])
    return paint


def painted(base=CREAM, pattern=None, chip=.5, fade=.25, grime=.6, axis=(0, 1, 0), seed=0, gloss=.35, grain=.35, planks=0.0, wood=RAW, raw=None, mud=1.7):
    """Old toy paint on timber: pattern(P, N, col) -> col is the print.  Edges and knocks are worn down to the wood, long flakes follow the grain, dirt sits in the joints.  raw(P, N) -> 0..1: places where the wood is bare anyway."""
    timber = raw_wood(axis, wood, seed=seed + 40); ax = unit(np.asarray(axis, F))

    def paint(P, N, c):
        col = hx(base) + 0 * P; col = pattern(P, N, col) if pattern else col; col = col * (.84 + .30 * fbm(P, .8, seed, 3))[:, None]; col = mix(col, col.mean(1, keepdims=True) * np.array([[1.14, 1.06, .90]], F) + .05, fade * step(.42, .70, fbm(P, .6, seed + 2, 2) + .2 * np.clip(N[:, 2], 0, 1)))
        t = P @ ax; q = P - t[:, None] * ax; run = fbm(q * 1.7 + (t * .42)[:, None] * ax, 1.0, seed + 4, 4); w = .70 * run + .30 * fbm(P, 1.5, seed + 5, 3) + .30 * c["edge"]; lim = .77 - .22 * chip
        col = mix(col, np.minimum(col * 1.35 + .06, 1), gloss * step(.50, .75, fbm(P, .7, seed + 12, 2)) * np.clip(.3 + N[:, 2], 0, 1)); col = mix(col, col * np.array([[.72, .66, .58]], F), grain * step(.50, .70, noise(q * 5 + (t * .35)[:, None] * ax, 1.0, seed + 9)))
        if planks:                                                                       # glued boards: a dark joint with a worn lip
            u = q[:, 2] if abs(ax[2]) < .5 else q[:, 1]; e = np.abs((u / planks + .37) % 1 - .5) * planks; e = np.where(np.abs(N[:, 0]) > .5, e, 9); col = mix(col, hx("#2a1a10"), .72 * step(.075, .03, e)); w = w + .10 * step(.20, .05, e)
        if raw is not None: w = w + .6 * raw(P, N)
        col = mix(col, hx("#efe2bd") * .86, step(lim - .045, lim - .025, w) * .75); col = mix(col, timber(P, N, c), step(lim - .010, lim + .010, w)); col = mix(col, hx("#2b2018"), .80 * step(.15, .75, 1.15 * np.clip(1 - P[:, 2] / mud, 0, 1) + .9 * (fbm(P, 1.3, seed + 15, 3) - .5))) if mud else col; return mix(col, hx("#17110d"), np.clip(grime * (.75 * c["cav"] + .45 * (1 - c["ao"])), 0, .88))
    return paint


def enamel(base=RED, pattern=None, chip=.5, fade=.25, rust=.5, grime=.5, seed=0, metal=STEEL, under="#c9bc98"):
    """Printed tin with chips down to rusty metal."""
    def paint(P, N, c):
        col = hx(base) + 0 * P; col = pattern(P, N, col) if pattern else col; col = col * (.86 + .28 * fbm(P, .8, seed, 3))[:, None]; col = mix(col, col.mean(1, keepdims=True) * np.array([[1.16, 1.08, .92]], F) + .06, fade * step(.40, .70, fbm(P, .6, seed + 2, 2) + .22 * np.clip(N[:, 2], 0, 1)))
        w = .72 * fbm(P, 1.5, seed + 4, 4) + .28 * noise(P, 5, seed + 5) + .34 * c["edge"]; t = .82 - .20 * chip; bare = hx(metal) * (.50 + .6 * noise(P, 4, seed + 7))[:, None]; bare = mix(bare, hx("#6e3d22"), step(.44, .60, fbm(P, 2.1, seed + 8, 3)) * (.35 + rust))
        col = mix(col, hx(under) * .8, step(t - .035, t - .02, w) * .8); col = mix(col, bare, step(t - .008, t + .008, w)); return mix(col, hx("#1a1512"), np.clip(grime * (.75 * c["cav"] + .40 * (1 - c["ao"])), 0, .85))
    return paint


def steel(base="#565a5c", rusty=.5, shine="#d2d6d0", seed=0):
    """Dull iron with a painted highlight and rust."""
    def paint(P, N, c):
        n = N[:, 2] + .25 * N[:, 1]; col = hx(base) * (.75 + .45 * fbm(P, 1.8, seed, 3))[:, None]; col = mix(col, hx("#1c1f22"), .55 * step(.25, -.35, n)); col = mix(col, hx(shine), .60 * step(.45, .85, n)); col = mix(col, hx("#7a4425"), rusty * step(.48, .64, fbm(P, 1.7, seed + 4, 3))); return mix(mix(col, hx("#121314"), .6 * c["cav"]), hx(shine), .6 * c["edge"])
    return paint


def twine(path, twist=1.5, base="#b39660", dark="#4a3517", seed=0):
    """Rope laid along a path of points: slanting strands that follow every bend."""
    Q = np.asarray(path, float); d = np.diff(Q, axis=0); L = np.linalg.norm(d, axis=1); D = d / L[:, None]; s0 = np.r_[0, np.cumsum(L)[:-1]]

    def paint(P, N, c):
        P = np.asarray(P, float); best = np.full(len(P), 9e9); s = np.zeros(len(P)); a = np.zeros(len(P))
        for i in range(len(D)):
            t = np.clip((P - Q[i]) @ D[i], 0, L[i]); e = P - Q[i] - t[:, None] * D[i]; r = (e * e).sum(1); m = r < best; u = np.cross(D[i], [.37, .21, .9]); u /= np.linalg.norm(u); w = np.cross(D[i], u); best[m] = r[m]; s[m] = (s0[i] + t)[m]; a[m] = np.arctan2(e @ w, e @ u)[m]
        f = (s * twist + a / (2 * np.pi)) % 1; col = hx(base) * (.78 + .4 * noise(P, 3, seed))[:, None]; col = mix(col, hx("#d8c18c"), step(.25, .5, f) * step(.75, .5, f) * .6); col = mix(col, hx(dark), step(.17, .06, np.minimum(f, 1 - f)) * .9); return mix(col, hx("#221a10"), np.clip(.5 * step(.52, .72, fbm(P, 1.1, seed + 3, 3)) + .4 * (1 - c["ao"]), 0, .8))
    return paint


def lens(c, axis, r, hot="#f0fffb", mid="#35d6c4", cool="#0b6f78", dark="#04282d"):
    """Glowing eye: white-hot in the middle, dark at the rim."""
    a = unit(np.asarray(axis, F))

    def paint(P, N, k): q = P - np.asarray(c, F); q = q - (q @ a)[:, None] * a; d = length(q) / r; col = mix(hx(hot) + 0 * P, hx(mid), step(.20, .55, d)); col = mix(col, hx(cool), step(.60, .88, d)); return mix(col, hx(dark), step(.88, 1.02, d))
    paint.lit = 1.0; return paint


def star(P, col, c, r, colour, axis=0, n=5, inner=.45, phase=90):
    i, j = [(1, 2), (0, 2), (0, 1)][axis]; x, y = P[:, i] - c[i], P[:, j] - c[j]; a = (np.degrees(np.arctan2(y, x)) - phase) % (360 / n); a = np.minimum(a, 360 / n - a) / (180 / n); R = r / (a * (1 / inner - 1) + 1); return mix(col, hx(colour), step(R + .03, R - .03, np.hypot(x, y)))


def band(col, d, r, w, colour, soft=.025): return mix(col, hx(colour), step(w + soft, w - soft, np.abs(d - r)))
