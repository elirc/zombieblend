"""Toy helpers for Springjaw: turned wood, barrel staves, coil springs, and the paints for them (plain numpy; the enamel part is shared with Keywound)."""
import math
from kit import *

M = mesh
RED, BLUE, NAVY, CREAM, BRASS, STEEL, DARK = "#a8332a", "#2f5a78", "#1d3243", "#d8caa0", "#a87c2f", "#8b8f8d", "#15181b"


# ---------------------------------------------------------------- shapes
def ring8(hx, hy, ch):
    return [(hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch), (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch), (-hx + ch, -hy)]


def zbox(st):
    """Folded box running upwards.  st: [(z, cx, cy, half x, half y, corner cut) ...]"""
    return M.loft([[(cx + x, cy + y, z) for x, y in ring8(hx, hy, ch)] for z, cx, cy, hx, hy, ch in st])


def ybox(st):
    """Folded box running forwards.  st: [(y, z low, z high, half width low, half width high, corner cut) ...]"""
    R = []
    for y, z0, z1, h0, h1, ch in st:
        R.append([(h0 - ch, y, z0), (h0, y, z0 + ch), (h1, y, z1 - ch), (h1 - ch, y, z1), (-h1 + ch, y, z1), (-h1, y, z1 - ch), (-h0, y, z0 + ch), (-h0 + ch, y, z0)])
    return M.loft(R)


def saw(p, q, down, n, depth, thick, out, top=None, skew=.5, rag=0.0, seed=0):
    """Strip of sheet metal cut into n saw teeth along its lower edge.  p, q: the two ends of its upper edge.  down: vector from the upper edge to where the teeth begin.
    depth: length of the teeth.  out: the side its face looks to.  skew: 0..1 where along the tooth its point sits.  -> Mesh"""
    p, q, down = (np.asarray(a, float) for a in (p, q, down)); L = np.linalg.norm(q - p); e = (q - p) / L; d = np.linalg.norm(down); w = down / d; nrm = np.cross(e, w); nrm = nrm / np.linalg.norm(nrm); nrm = nrm if nrm @ np.asarray(out, float) > 0 else -nrm; rnd = np.random.default_rng(seed)
    pts = [(0, 0), (L, 0)]
    for i in range(n, 0, -1): pts += [(i / n * L, d), ((i - 1 + skew) / n * L, d + depth * (1 - rag * rnd.random()))]
    pts.append((0, d)); P = np.array([p + e * a + w * b for a, b in pts]); return M.loft([[tuple(x) for x in P], [tuple(x) for x in P + nrm * thick]])


def cuff(top, bot, rt, rb, n=4, depth=.24, front=.0, back=.0, thick=.07, hollow=.5, ch=.3):
    """Square trouser leg of sheet metal that flares out and ends in saw teeth all round.  top, bot: centres of the upper and lower rim.  rt, rb: half sizes (x, y) there.  n teeth per side.  front, back: how much shorter it is there."""
    top, bot = np.asarray(top, float), np.asarray(bot, float); per = []
    for s in range(4):
        a, b = [(1, -1), (1, 1), (-1, 1), (-1, -1)][s], [(1, 1), (-1, 1), (-1, -1), (1, -1)][s]
        for i in range(n): u = i / n; per.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    k = lambda p: p if max(abs(p[0]), abs(p[1])) < 1 or min(abs(p[0]), abs(p[1])) < .99 else (p[0] * .90, p[1] * .90)      # corners knocked in a little
    per = [k(p) for p in per]; rng = lambda c, r, dz=lambda i, y: 0: [(c[0] + x * r[0], c[1] + y * r[1], c[2] + dz(i, y)) for i, (x, y) in enumerate(per)]
    lift = lambda i, y: (depth if i % 2 else 0) + (front if y > 0 else back) * abs(y); mid = top + (bot - top) * .45; rm = [rt[j] + (rb[j] - rt[j]) * .30 for j in (0, 1)]; ri = [r - thick for r in rb]
    return M.loft([rng(top, rt), rng(mid, rm), rng(bot, rb, lift), rng(bot + (0, 0, .015), ri, lift), [tuple(bot + (top - bot) * hollow)]])


def disc(c, r, w, axis=(1, 0, 0), n=14, ch=.03, hub=.32, bump=.05):
    """Riveted pivot plate with a domed bolt in the middle.  c: centre of its outer face."""
    a = np.asarray(axis, float); c = np.asarray(c, float); m = M.lathe(c - a * w, c, [(0, r), (1 - ch / w, r), (1, r - ch)], n)
    return m + (M.lathe(c - a * .02, c + a * bump, [(0, r * hub), (.55, r * hub * .86), (1, 0)], 7) if hub else M.Mesh(np.zeros((0, 3)), np.zeros((0, 3), int)))


def rivets(ps, n, r=.05, k=5): return sum((M.rivet(p, n, r, k) for p in ps), None)


def line(a, b, n): return [np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * i / max(n - 1, 1) for i in range(n)]


# ---------------------------------------------------------------- paints
def hx(h): return hexrgb(h)[None]


def flat_uv(P, N):
    """Coordinates on whichever side of the box a point sits: (along, up)."""
    a = np.abs(N); s = a[:, 0] >= np.maximum(a[:, 1], a[:, 2]); t = (a[:, 2] > np.maximum(a[:, 0], a[:, 1])); u = np.where(s | t, P[:, 1], P[:, 0]); w = np.where(t, P[:, 0], P[:, 2]); return u, w


def enamel(base=RED, pattern=None, chip=.5, fade=.25, rust=.5, grime=.5, scratch=.5, gloss=.5, under="#c9bc98", metal=STEEL, seed=0):
    """Printed tin: pattern(P, N, col) -> col is the print; over it come sun fade, scratches, chips with a pale primer rim and bare rusty metal, dirt in the folds and a soft lacquer shine."""
    def paint(P, N, c):
        col = fillcol(P, base); col = pattern(P, N, col) if pattern else col; col = col * (.88 + .26 * fbm(P, 1.3, seed, 3))[:, None]
        f = fade * step(.40, .70, fbm(P, 1.0, seed + 2, 2) + .22 * np.clip(N[:, 2], 0, 1)); col = mix(col, col.mean(1, keepdims=True) * np.array([[1.16, 1.08, .92]], F) + .07, f)
        s = noise(P * np.array([[9, 1.6, 9]], F), 1.0, seed + 6); g = step(.45, .75, fbm(P * np.array([[.8, .5, 2.2]], F), 1.0, seed + 13, 2)); col = mix(col, np.minimum(col * 1.38 + .07, 1), gloss * .55 * g * np.clip(.35 + N[:, 2] + .4 * np.abs(N[:, 0]), 0, 1))
        col = mix(col, np.minimum(col * 1.5 + .1, 1), step(.80, .86, s) * scratch * .5)
        w = .72 * fbm(P, 2.6, seed + 4, 4) + .28 * noise(P, 8, seed + 5) + .34 * c["edge"] + .05 * (1 - c["ao"]); t = .82 - .20 * chip; bare = hx(metal) * (.50 + .6 * noise(P, 7, seed + 7))[:, None]; bare = mix(bare, hx("#6e3d22"), step(.44, .60, fbm(P, 3.6, seed + 8, 3)) * (.35 + rust))
        run = fbm(P * np.array([[7, 7, .8]], F), 1.0, seed + 11, 2) + .5 * np.clip(w - t + .10, 0, .12); col = mix(col, hx("#7a4425"), step(.62, .78, run) * rust * .45 * step(.3, -.2, N[:, 2]))
        col = mix(col, hx(under) * .80, step(t - .030, t - .018, w) * .8); col = mix(col, bare, step(t - .006, t + .006, w)); return mix(col, hx("#1a1512"), np.clip(grime * (.75 * c["cav"] + .35 * (1 - c["ao"])), 0, .85))
    return paint


def brass(base=BRASS, green="#4f8a76", dark="#3a2408", shine="#ffe7a0", age=.3, seed=0, polish=1.0, sky="#d9a848", floor="#c98a3a"):
    """Polished brass with a painted reflection: bright sky above, a dark horizon, a warm floor below; brown in the hollows, a little green."""
    def paint(P, N, c):
        n = N[:, 2] + .30 * N[:, 1] + .22 * (fbm(P, .9, seed + 9, 2) - .5); col = hx(base) * (.80 + .36 * fbm(P, 2.2, seed, 3))[:, None]
        col = mix(col, hx(dark) * 1.15, polish * .62 * step(.30, .05, np.abs(n + .12))); col = mix(col, hx(sky), polish * .75 * step(.22, .50, n)); col = mix(col, hx(shine), polish * .72 * step(.62, .80, n) * step(1.10, .95, n)); col = mix(col, hx(floor), polish * .45 * step(-.45, -.8, n))
        g = fbm(P, 2.6, seed + 3, 4) + .20 * c["cav"] + .10 * (1 - c["ao"]); t = .80 - .3 * age; col = mix(col, hx(dark), step(t - .10, t, g) * .55); col = mix(col, hx(green) * (.7 + .5 * noise(P, 8, seed + 5))[:, None], step(t + .02, t + .07, g) * .8)
        s = noise(P * np.array([[3, 3, 14]], F), 1.0, seed + 6); col = mix(col, hx(shine), step(.80, .88, s) * .35); return mix(mix(col, hx(dark), .75 * c["cav"]), hx(shine), .7 * c["edge"])
    return paint


def iron(base="#4b4f52", seed=0, rusty=.5): return RECIPES["metal"](base=base, rust="#7a4425", dark="#17191b", shine="#c4c8c4", rusty=rusty, seed=seed)


def tartan(P, N, col, size=.86, base=BLUE, dark=NAVY, red="#8e2f28", light="#d8caa0", off=(0, 0)):
    """Woven check printed on the coat."""
    u, w = flat_uv(P, N); out = hx(base) + 0 * col
    for q, o in ((u, off[0]), (w, off[1])):
        t = ((q + o) / size) % 1; out = mix(out, hx(dark), .62 * step(.24, .22, np.abs(t - .5))); out = mix(out, hx(red), .80 * step(.055, .043, np.abs(t - .5)))
    for q, o in ((u, off[0]), (w, off[1])): t = ((q + o) / size) % 1; out = mix(out, hx(light), .85 * step(.026, .016, np.abs(((t + .5) % 1) - .5)))
    return out


def lens(c, axis, r, hot="#eafffb", mid="#35d6c4", cool="#0b6f78", dark="#06343a", slit=.0):
    """Glowing glass eye: white-hot in the middle, dark at the rim, so it does not read as a flat dot."""
    a = unit(np.asarray(axis, F))

    def paint(P, N, k):
        q = P - np.asarray(c, F); q = q - (q @ a)[:, None] * a; d = length(q) / r; col = mix(fillcol(P, hot), hx(mid), step(.22, .55, d)); col = mix(col, hx(cool), step(.62, .90, d)); col = mix(col, hx(dark), step(.90, 1.02, d)); return mix(col, hx(dark), step(slit, slit * .5, np.abs(q[:, 2]) / r)) if slit else col
    paint.lit = 1.0; return paint


def star_print(P, col, c, r, colour, axis=0, n=5, inner=.45, phase=90):
    """A flat star printed on a face that looks along `axis` (0 = x, 1 = y, 2 = z)."""
    i, j = [(1, 2), (0, 2), (0, 1)][axis]; x, y = P[:, i] - c[i], P[:, j] - c[j]; a = (np.degrees(np.arctan2(y, x)) - phase) % (360 / n); a = np.minimum(a, 360 / n - a) / (180 / n); d = np.hypot(x, y); R = r / (a * (1 / inner - 1) + 1); return mix(col, hx(colour), step(R + .012, R - .012, d))


def ringmark(col, d, r, w, colour, soft=.012): return mix(col, hx(colour), step(w + soft, w - soft, np.abs(d - r)))


def studs(P, col, pts, r=.06, dark=None):
    """Rivets printed or punched into the sheet: shadow below, light above.  With `dark` just flat dots of that colour."""
    for p in pts:
        q = P - np.asarray(p, F); d = length(q)
        if dark is not None: col = mix(col, dark, .9 * step(r + .012, r - .012, d)); continue
        m = d < r * 2.4
        if m.any(): e = d[m] / r; up = q[m][:, 2] / r; c = mix(col[m], col[m] * .32, .85 * step(1.75, 1.05, e)); c = mix(c, np.minimum(col[m] * 1.25 + .10, 1), step(1.08, .85, e)); c = mix(c, hx("#fff4dc"), .75 * step(.55, .2, np.hypot(e, up - .35))); col = col.copy(); col[m] = c
    return col


# ---------------------------------------------------------------- springs, barrels, turned wood
def steel(seed=0, age=.35, base="#73787a"): return brass(base, green="#7a4425", dark="#14171a", shine="#f6fbfa", sky="#b9c2c4", floor="#6d6a68", age=age, seed=seed)


def coil(a, b, R0, R1, r, turns=2.0, per=9, m=4, start=-90, side=(1, 0, 0)):
    """Steel spring from a to b whose wire starts and ends at the angle `start`, so that one coil can follow the next.  R0, R1: coil radius at both ends."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a); x = np.asarray(side, float); x = x - d * (x @ d); x = x / np.linalg.norm(x); y = np.cross(d, x); n = int(round(turns * per)); out = []
    for i in range(n + 1): u = i / n; w = math.radians(start + 360 * turns * u); q = R0 + (R1 - R0) * u; out.append(a + (b - a) * u + (x * math.cos(w) + y * math.sin(w)) * q)
    return M.sweep(out, r, m, ref=d)


def turned(a, b, prof, n=9): return M.lathe(a, b, prof, n)


class Barrel:
    """Barrel of n staves along a -> b.  prof: [(t, radius)].  gap: number of the stave that is missing (None = whole); it is sunk by `deep`."""
    def __init__(self, a, b, prof, n=14, gap=None, deep=.2):
        self.a, self.b, self.n, self.gap, self.deep = np.asarray(a, float), np.asarray(b, float), n, gap, deep; self.prof = list(prof); self.L = np.linalg.norm(self.b - self.a); self.d = (self.b - self.a) / self.L; self.x = np.array([1.0, 0, 0]); self.y = np.cross(self.x, self.d); self.y *= np.sign(self.y[2])

    def r(self, t): q = [p for i, p in enumerate(self.prof) if i == 0 or p[0] > max(k[0] for k in self.prof[:i])]; return float(np.interp(t, [p[0] for p in q], [p[1] for p in q]))
    def edge(self, j): return 360 / self.n * (j - .5)
    def at(self, t, deg, r): w = math.radians(deg); return tuple(self.a + (self.b - self.a) * t + (self.x * math.cos(w) + self.y * math.sin(w)) * r)

    def mesh(self):
        R = []
        for t, r in self.prof:
            g = []
            for j in range(self.n):
                g.append(self.at(t, self.edge(j), r))
                if j == self.gap: g += [self.at(t, self.edge(j), r - self.deep), self.at(t, self.edge(j + 1), r - self.deep)]
            R.append(g)
        return M.loft(R)

    def patch(self, pts, lift, thick):
        """Bent board on the barrel.  pts: [(degrees, t)]; its outside lies `lift` above the staves."""
        c = math.cos(math.pi / self.n); return M.loft([[self.at(t, w, (self.r(t) + lift - q) * (1 if abs((w / 360 * self.n + .5) % 1) < .02 or abs((w / 360 * self.n + .5) % 1) > .98 else c + .02)) for w, t in pts] for q in (thick, 0)])

    def hoop(self, t, w, up=.045, thick=.12):
        r0, r1 = self.r(t - w / 2 / self.L), self.r(t + w / 2 / self.L); g = []
        for tt, r in ((t - w / 2 / self.L, r0 - thick), (t - w / 2 / self.L, r0 + up), (t + w / 2 / self.L, r1 + up), (t + w / 2 / self.L, r1 - thick)): g.append([self.at(tt, self.edge(j), r) for j in range(self.n)])
        V = [p for q in g for p in q]; T = []; n = self.n
        for k in range(4):
            for i in range(n): p, q, e, s = k * n + i, k * n + (i + 1) % n, ((k + 1) % 4) * n + (i + 1) % n, ((k + 1) % 4) * n + i; T += [(p, q, e), (p, e, s)]
        return M.Mesh(V, T)

    def polar(self, P):
        """-> t along the barrel, stave number, 0..1 across the stave"""
        q = P - self.a.astype(F); t = q @ self.d.astype(F) / self.L; w = np.degrees(np.arctan2(q @ self.y.astype(F), q @ self.x.astype(F))) / 360 * self.n + .5; return t, np.floor(w).astype(int) % self.n, w % 1


def grain(P, axis, across, along, seed, oct=2):
    a = unit(np.asarray(axis, F)); t = P @ a; return fbm((P - t[:, None] * a) * across + (t * along)[:, None] * a, 1.0, seed, oct)


def painted(base=BLUE, pattern=None, axis=(0, 1, 0), chip=.5, wood="#8b6038", deep="#3a2313", fade=.25, grime=.5, gloss=.4, seed=0):
    """Painted wood: brush-streaked colour that has flaked off along the grain, worst on the edges, with the bare timber below."""
    def paint(P, N, c):
        g = grain(P, axis, 8, .55, seed, 3); col = fillcol(P, base); col = pattern(P, N, col) if pattern else col; col = col * (.84 + .20 * fbm(P, 1.2, seed + 1, 3) + .16 * g)[:, None]
        col = mix(col, col.mean(1, keepdims=True) * np.array([[1.14, 1.07, .93]], F) + .06, fade * step(.42, .70, fbm(P, 1.0, seed + 2, 2) + .2 * np.clip(N[:, 2], 0, 1))); col = mix(col, np.minimum(col * 1.4 + .06, 1), gloss * step(.55, .95, N[:, 2]) * step(.42, .66, fbm(P, 1.4, seed + 3, 2)))
        w = .55 * grain(P, axis, 4.2, .8, seed + 4, 3) + .45 * fbm(P, 4.5, seed + 5, 3) + .32 * c["edge"] + .06 * (1 - c["ao"]); t = .80 - .20 * chip
        bare = mix(hx(deep) + 0 * P, hx(wood), step(.30, .62, g)); bare = mix(bare, hx("#c39a66"), step(.62, .80, g) * .5); col = mix(col, hx("#d8cdb0") * .85, step(t - .030, t - .018, w) * .8); col = mix(col, bare, step(t - .006, t + .006, w))
        return mix(col, hx("#17110c"), np.clip(grime * (.8 * c["cav"] + .38 * (1 - c["ao"])), 0, .85))
    return paint


def pegs(rows): return sum((M.spike(a, b, r, 4) for a, b, r in rows), None)
