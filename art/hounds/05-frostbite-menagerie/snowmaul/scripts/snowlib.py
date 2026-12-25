"""Packed snow for Snowmaul: snowballs that were stamped flat, rolled over and caked on again, the things that froze into them, and torn ears."""
from kit import *
from icelib import *


class Snowball:
    """One ball of packed snow standing on the floor.  c: middle (x, y), r: radius, top: where the leg goes in.  Flats where it was stamped on, thick crusts that ended in a lip as it rolled, clods, and a broken collar round the leg.
    split: (direction, half width) a jagged crack from top to bottom on that side."""
    def __init__(self, c, r, seed, top, split=None, squash=.95):
        self.r, self.seed = r, seed; self.c = v(c[0], c[1], r * squash - .02); self.top = v(*top); g = np.random.default_rng(seed); u = lambda: nrm(g.normal(size=3)); self.crusts = []
        for k in range(2): d = u(); d[2] = abs(d[2]) * .8 + .25 - .5 * k; self.crusts.append((nrm(d).astype(F), g.uniform(.38, .55), g.uniform(.085, .115)))
        self.clods = []
        for i in range(4):                                                               # crumbs lie in heaps along the lips of the crusts, never one alone: a single one looks like an eye
            n, h, _ = self.crusts[i % 2]; n = E(n); w = u(); w = nrm(w - n * (w @ n)); w = w if w[2] > -.3 else nrm(w * [1, 1, -1] - n * ((w * [1, 1, -1]) @ n)); m = nrm(n * h + w * math.sqrt(1 - h * h)); a = nrm(np.cross(m, u()))
            for k, (o, z) in enumerate(((0, 1.0), (.23, .74), (-.19, .58))): d = nrm(m + a * o + n * .06 * k); self.clods.append((self.c + (d * r * .955).astype(F), g.uniform(.135, .175) * z, int(g.integers(1e6)), rot(*g.uniform(-60, 60, 3))))
        self.rim = []; a = nrm(E(self.top) - E(self.c)); M = E(frame(a)); hole = E(self.c) + a * r * .93
        for i in range(8): w = 2 * math.pi * (i + g.uniform(-.25, .25)) / 8; self.rim.append(((hole + M @ (math.cos(w) * .30, math.sin(w) * .30, g.uniform(-.03, .05))).astype(F), g.uniform(.10, .155), int(g.integers(1e6))))
        self.split = None
        if split: d, w = split; d = nrm(d); up = nrm(np.array([0, 0, 1.0]) - d * d[2]); self.split = (d.astype(F), up.astype(F), np.cross(up, d).astype(F), w)

    def zig(self, h): return np.interp(h / self.r, [-1.1, -.62, -.30, .02, .30, .62, 1.1], [.05, -.10, .09, -.07, .11, -.05, .08]).astype(F) * self.r * 1.25

    def crack(self, P):
        """-> across the crack (0 in its middle), height on the ball, how far out"""
        d, up, s, w = self.split; q = P - self.c; h = q @ up; return q @ s - self.zig(h), h, q @ d

    def __call__(self, P):
        r, c = self.r, self.c; q = P - c; R = length(q); low = r * .965 * (1 + .05 * (noise(P, 1.5, self.seed) - .5)); g1 = gem(P, c, (r * 1.055,) * 3, 24, self.seed); d = smax(R - low, g1, .018) - .034 * (fbm(P, 3.4, self.seed + 2, 2) - .5)
        for n, h, t in self.crusts:
            e = (cells(P, 2.7, self.seed + 5)[2] - .5) * .34 + noise(P, 3.2, self.seed + 6) * .10; d = smin(d, smax(smax(R - low - t, g1 - t * .85, .025), h * r + e - q @ n, .02), .006)
        for p, k, sd, M in self.clods: d = smin(d, gem(P, p, (k, k * .9, k * .8), 9, sd, M), .025)
        for p, k, sd in self.rim: d = smin(d, gem(P, p, (k, k, k * 1.05), 9, sd), .03)
        if self.split: a, h, o = self.crack(P); w = self.split[3] * np.clip(1.05 - (h / r) ** 2 * .55, .3, 1) * np.clip((o / r - .30) / .62, 0, 1.2); d = smax(d, -smax(np.abs(a) - w, .30 * r - o, .02), .015)
        return smax(d, -P[:, 2] + .004, .02)

    def on(self, d, off=0.0): p = E(self.c) + nrm(d) * self.r; return E(snap(self, p, off))


def packed(B, white="#f4f9fd", pale="#d3e4f5", shade="#9fc2e8", deep="#5f86c4", tint="#c0b4f0", dirt="#7f90c4", seed=0):
    """Snow pressed hard: one tone per stamped flat, scuffed and grainy, blue in the hollows and at the foot, white along every broken edge, glassy where it melted once."""
    def paint(P, N, c):
        q = (P - B.c) / F(B.r); face = noise(N * 3.4 + 5, 1.0, seed + 1); g = fbm(P, 2.8, seed, 4); gr = noise(P, 21, seed + 2); up = .5 + .5 * N[:, 2]; sc = stretched(P, (.75, .45, -.5), 13, 1.8, seed + 3, 2); sc2 = stretched(P, (-.5, .8, .3), 11, 1.6, seed + 5, 2)
        t = .40 * up + .26 * g + .26 * face + .16 * (sc - .5) + .16 * (sc2 - .5) + .10 * (gr - .5) + .04; col = mix(fillcol(P, shade), hx(pale), step(.26, .46, t)); col = mix(col, hx(white), step(.48, .66, t)); col = mix(col, hx(tint), step(.54, .70, fbm(P, 1.4, seed + 4, 2)) * .40 * step(.95, .5, up))
        col = mix(col, hx(dirt), step(.34, .0, P[:, 2] + .30 * (fbm(P, 3.4, seed + 6, 3) - .5)) * .60); gl = step(.60, .67, fbm(P, 2.1, seed + 9, 3)) * step(.95, .6, up); col = mix(col, hx("#8fc0ec"), gl * .55); col = mix(col, hx("#f4fbff"), gl * step(.62, .72, sc) * .6)
        d, _, i = cells(P, 8.5, seed + 11); col = mix(col, hx(deep), step(.18, .10, d) * (i > .93) * .5); col = mix(col, hx("#ffffff"), step(.20, .10, d) * (i < .16) * .85)      # grit, and hard white grains
        col = mix(col, hx(deep), np.clip(.34 * c["cav"] + .45 * (1 - c["ao"]), 0, .75)); col = mix(col, hx("#2f4a86"), np.clip(1.25 * (1 - c["ao"]) - .55, 0, .75)); col = mix(col, hx("#ffffff"), .80 * c["edge"])
        if B.split: a, h, o = B.crack(P); inside = step(.99, .90, length(q)) * step(B.split[3] * 1.5, B.split[3] * 1.0, np.abs(a)) * step(.2, .4, o / B.r); col = mix(col, hx("#6b3ed0"), inside * .85); col = mix(col, hx("#a98af0"), step(B.split[3] + .20, B.split[3] + .02, np.abs(a)) * step(.3, .6, o / B.r) * (1 - inside) * .45)
        return col
    return paint


def core(B, seed=3):
    """The violet ice in the split of a ball: a dark bed and crystals that lean out of it.  -> bed, crystals"""
    d, up, s, w = (E(x) if i < 3 else x for i, x in enumerate(B.split)); c, r = E(B.c), B.r; at = lambda h, a, o: c + up * h * r + s * (float(B.zig(np.array([h * r]))[0]) + a) + d * o * r; g = np.random.default_rng(seed); hs = np.linspace(-.66, .74, 7)
    dep = lambda h, k: math.sqrt(max(k * k - h * h, .02)); bed = mesh.loft([[at(h, -w * .95, dep(h, .74) - .30), at(h, -w * .75, dep(h, .74)), at(h, w * .75, dep(h, .74)), at(h, w * .95, dep(h, .74) - .30)] for h in hs]); out = None
    for i, (h, L, k) in enumerate(((-.44, 1.02, .085), (-.20, 1.16, .115), (.06, 1.04, .10), (.28, 1.20, .12), (.50, 1.06, .095), (.66, .96, .07))):
        a = g.uniform(-.25, .25) * w; o = dep(h, .60); tip = at(h + g.uniform(-.06, .16), a + g.uniform(-.09, .09), math.sqrt(max(L * L - h * h, .2))); m = mesh.shard(at(h, a * .3, o), tip, k, 5, i + seed); out = m if out is None else out + m
    return bed, out


# ---------------------------------------------------------------- what froze into them
def bunting(B, dirs, flags, per=5):
    """A string of show pennants that runs over a ball through the given directions.  flags: [(place 0..1 along it, colour, length, half width)]  -> cord, [(flag mesh, colour), ...]"""
    P = [B.on(d, .014) for d in spline([nrm(d) for d in dirs], per)]; cord = mesh.sweep(P, .032, 4); out = []; lay = lambda p, o: E(snap(B, p, o))
    for t, col, L, w in flags:
        x = t * (len(P) - 1); i = min(int(x), len(P) - 2); m = P[i] + (P[i + 1] - P[i]) * (x - i); al = nrm(P[i + 1] - P[i]); n = nrm(m - E(B.c)); dn = np.array([0, 0, -1.0]) - al * .15; dn = nrm(dn - n * (dn @ n)); sd = nrm(al - n * (al @ n)) * w
        out.append((mesh.sheet([[lay(m - sd, .03), lay(m + sd, .03)], [lay(m - sd * .52 + dn * L * .5, .05), lay(m + sd * .56 + dn * L * .5, .035)], [lay(m - sd * .10 + dn * L, .055), lay(m + sd * .10 + dn * L, .055)]], .03), col))
    return cord, out


def rag_ear(path, face, prof):
    """Hollow torn ear along a 3D path.  prof: one (left half width, right half width, depth) per point, so each edge can have its own bites taken out of it.  -> mesh, frame at the root"""
    P = [E(p) for p in path]; d = [nrm(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]) for i in range(len(P))]; n = nrm(E(face) - d[0] * (E(face) @ d[0])); n0 = n; R = []
    for i, (p, (a, b, q)) in enumerate(zip(P, prof)):
        if i:                                                                            # carry the open side along the bend
            ax = np.cross(d[i - 1], d[i]); w = np.linalg.norm(ax)
            if w > 1e-6: ax = ax / w; th = math.asin(min(w, 1)); n = n * math.cos(th) + np.cross(ax, n) * math.sin(th) + ax * (ax @ n) * (1 - math.cos(th))
            n = nrm(n - d[i] * (n @ d[i]))
        s = np.cross(d[i], n); R.append([p - s * a + n * q * .35, p - n * q * .25, p + s * b + n * q * .35, p - n * q * .95])
    return mesh.loft(R), d[0], n0


def torn_paint(root, d, n, L, fur, inside="#241f3c", flesh="#5a4a86", rime="#dcebf6"):
    """Outside like the coat, inside dark violet, the torn edges stiff with frost."""
    d, n, a = E(d).astype(F), E(n).astype(F), E(root).astype(F)

    def paint(P, N, c):
        t = (P - a) @ d / F(L); col = fur(P, N, c); inn = step(.10, .45, N @ n); st = stretched(P, d, 10, 1.1, 3, 2); i = mix(fillcol(P, inside), hx(flesh), step(.38, .72, st) * .75); col = mix(col, i, inn); col = mix(col, hx(rime), step(.62, 1.0, t + .35 * (st - .5)) * .85); return mix(col, hx(rime), .9 * c["edge"])
    return paint


# ---------------------------------------------------------------- violet ice
def crystal(seed=0, hot="#f3e8ff", mid="#a862ff", cool="#4c1cb4"):
    """Violet ice with the light inside it: every cut face has its own tone, the edges are the brightest."""
    def paint(P, N, c): f = noise(N * 3.1 + 2, 1.0, seed); t = .62 * f + .38 * fbm(P, 1.1, seed + 2, 2); col = mix(fillcol(P, cool), hx(mid), step(.26, .50, t)); col = mix(col, hx("#cf9dff"), step(.54, .72, t)); return mix(col, hx(hot), np.clip(1.2 * c["edge"], 0, .9))
    paint.lit = 1.0; return paint


def frozen_cloth(base, seed=0):
    """A rag that froze stiff: faded, blotched with damp, white with rime along the edges."""
    def paint(P, N, c): g = fbm(P, 5.0, seed, 3); col = fillcol(P, base) * (.72 + .55 * g)[:, None]; col = mix(col, hx("#cfe0ee"), step(.60, .76, fbm(P, 3.6, seed + 3, 3)) * .55); return mix(mix(col, hx("#232440"), .5 * (1 - c["ao"])), hx("#dcebf6"), .45 * c["edge"])
    return paint
