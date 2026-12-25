"""Frozen things for the Frostbite Menagerie: long flat blades of ice, cracked plates, tufts of stiff frozen fur, icicles, and the paints that go with them.
Everything can lean along one wind direction.  Blender axes, studs."""
import math
from kit import *

hx = lambda h: hexrgb(h)[None]
E = lambda a: np.asarray(a, float)


def nrm(a): a = E(a); return a / max(np.linalg.norm(a), 1e-9)


# ---------------------------------------------------------------- blades
class Blade:
    """Flat blade of ice from a to b.  w: greatest width.  n: which way its flat side looks.  t: thickness.
    prof: [(0..1 along it, left half width, right half width) ...] in shares of w, so that both edges can have steps where a chip broke off."""
    def __init__(self, a, b, w, n, t=.20, prof=None, ridge=.12, seed=0, slant=.10):
        self.a, self.b, self.w, self.t = E(a), E(b), w, t; d = self.b - self.a; self.L = float(np.linalg.norm(d)); self.d = d / self.L
        n = E(n); n = n - self.d * (n @ self.d); self.n = nrm(n); self.s = np.cross(self.d, self.n); self.seed, self.ridge, self.slant = seed, ridge, slant
        g = np.random.default_rng(seed); j = lambda x: x * g.uniform(.94, 1.06)
        self.prof = prof or [(0, .34, .34), (.16, j(.50), j(.46)), (.52, j(.50), j(.44)), (.56, j(.36), j(.45)), (.86, j(.27), j(.30)), (1, .04, .16)]

    def at(self, u):
        """A point in the thickest part of the blade, u of the way along it."""
        i = int(np.clip(np.searchsorted([q[0] for q in self.prof], u), 1, len(self.prof) - 1)); (a, l0, r0), (b, l1, r1) = self.prof[i - 1:i + 1]; k = (u - a) / (b - a); off = lambda j, l, r: (r - l) / 2 + self.ridge * (l + r) * (1 if j % 2 else -.4) - .05 * (l + r); return self.a + self.d * self.L * u + self.s * (off(i - 1, l0, r0) * (1 - k) + off(i, l1, r1) * k) * self.w

    def mesh(self):
        R = []; m = len(self.prof)
        for i, (u, l, r) in enumerate(self.prof):
            c = self.a + self.d * self.L * u; k = min(1.0, (l + r) / .62) * (1 - .35 * u); h = self.t / 2 * max(k, .22); q = (r - l) / 2 + self.ridge * (l + r) * (1 if i % 2 else -.4); s1 = self.slant * self.w * (1 if i == m - 1 else .15 * (-1) ** i)
            R.append([c - self.s * l * self.w + self.d * s1, c + self.s * q * self.w + self.n * h, c + self.s * r * self.w - self.d * s1, c + self.s * (q - .1 * (l + r)) * self.w - self.n * h])
        return mesh.loft(R)


def slab(pts, thick, c, n, front=(0, 0, 1), ch=.07, bow=0.0):
    """Cracked ice plate: polygon pts [(across, up) ...] standing on c with its face along n.  Its rim is bevelled, and its middle is pushed out by `bow`."""
    n = nrm(n); M = np.stack([np.cross(nrm(E(front) - n * (E(front) @ n)), n), nrm(E(front) - n * (E(front) @ n)), n], 1); p = [E(q) for q in pts]; m = E(p).mean(0); h = thick / 2; put = lambda q, z: E(c) + M @ (q[0], q[1], z)
    a = [put(m + (q - m) * .93, -h) for q in p]; b = [put(q, h - ch) for q in p]; e = [put(m + (q - m) * (1 - ch * 2.2 / max(np.linalg.norm(q - m), ch * 3)), h + bow * .5) for q in p]
    return mesh.loft([a, b, e, [put(m, h + bow)]]) if bow else mesh.loft([a, b, e])


def poly(k, r, seed, squash=1.0, jag=.22):
    """Uneven polygon for slab()."""
    g = np.random.default_rng(seed); a = np.sort((np.arange(k) + g.uniform(-.28, .28, k)) / k * 2 * np.pi); q = r * (1 + g.uniform(-jag, jag, k)); return [(q[i] * math.cos(a[i]), q[i] * squash * math.sin(a[i])) for i in range(k)]


# ---------------------------------------------------------------- tufts
class Tufts:
    """Stiff pointed locks of frozen fur: each is a flat wedge with a ridge, four triangles, or eight when it is bent.  Add them one by one or in crowds on a surface, all combed along one flow."""
    def __init__(self): self.q = []

    def add(self, p, d, n, L, w, lift=0.0, t=.34, bend=None):
        """p: root on the surface, d: direction, n: outward normal, w: half width, lift: how far the tip stands off, bend: direction of the outer half"""
        self.q.append((E(p), nrm(d), nrm(n), float(L), float(w), float(lift), float(t), None if bend is None else nrm(bend))); return self

    def crowd(self, f, P, flow, L, w, seed=0, lift=.14, sink=.16, spread=.16, jit=.28, t=.34):
        """One tuft at every point of P (snapped to the surface of f)."""
        g = np.random.default_rng(seed)
        for p in np.atleast_2d(E(P)):
            p = E(snap(f, p)); n = E(normal(f, p)); fl = E(flow(p)) if callable(flow) else E(flow); d = fl - n * min(fl @ n, 0) * 1.0 - n * max(fl @ n, 0) * .3; d = nrm(nrm(d) + g.normal(size=3) * spread * .5); k = g.uniform(1 - jit, 1 + jit); self.add(p - n * sink * w * 2 - d * .25 * L * k, d, n, L * k, w * g.uniform(.85, 1.15), lift * L * k, t)
        return self

    def mesh(self):
        out = None
        for p, d, n, L, w, lift, t, bend in self.q:
            s = np.cross(d, n); s = s / max(np.linalg.norm(s), 1e-9); up = np.cross(s, d); up = up if up @ n > 0 else -up; base = [p - s * w - up * w * .1, p + up * w * t * 2, p + s * w - up * w * .1]
            if bend is None: r = [base, [p + d * L + n * lift]]
            else: m = p + d * L * .52 + n * lift * .3; r = [base, [m - s * w * .72, m + up * w * t * 1.5, m + s * w * .72], [m + bend * L * .5 + n * lift * .3]]
            q = mesh.loft(r); out = q if out is None else out + q
        return out

    def __call__(self, P):
        """-> 0 at the root .. 1 at the tip of the nearest tuft, its number, side -1..1 across it"""
        A = np.array([q[0] for q in self.q], F); D = np.array([(q[1] * q[3] + q[2] * q[5]) for q in self.q], F); LL = (D * D).sum(1); S = np.array([np.cross(q[1], q[2]) for q in self.q], F); W = np.array([q[4] for q in self.q], F); t = np.empty(len(P), F); i = np.empty(len(P), int); x = np.empty(len(P), F)
        for a in range(0, len(P), 20000):
            q = P[a:a + 20000][:, None] - A[None]; u = np.clip((q * D[None]).sum(2) / LL, 0, 1); g = q - u[..., None] * D[None]; e = (g * g).sum(2) / (W[None] ** 2) * (.4 + u); j = e.argmin(1); r = np.arange(len(j)); t[a:a + 20000] = u[r, j]; i[a:a + 20000] = j; x[a:a + 20000] = (g[r, j] * S[j]).sum(1) / W[j]
        return t, i, x


# ---------------------------------------------------------------- frozen locks as relief and paint
def locks(P, flow, across=4.3, along=.50, seed=0):
    """Pattern of overlapping locks combed along `flow` -> gap to the next lock (0 in the groove), place along the lock 0..1 (1 = tip), id 0..1"""
    f = nrm(flow); a = nrm(np.cross(f, (.31, .2, .93) if abs(f[2]) < .8 else (1, 0, 0))); b = np.cross(f, a); Q = np.stack([P @ a.astype(F) * across, P @ b.astype(F) * across, P @ f.astype(F) * along], 1) + np.array([seed * 3.17, seed * 1.93, seed * 2.71], F); Q = Q + F(.35) * np.stack([noise(P, 1.3, seed + 1), noise(P, 1.3, seed + 2), noise(P, .9, seed + 3)], 1); c = np.floor(Q); t = Q - c; i = c.astype(np.int32); d1 = np.full(len(P), 9, F); d2 = d1.copy(); s = np.zeros(len(P), F); cid = s.copy(); from_ = np.random.default_rng(1307).random((64, 64, 64), dtype=F).ravel() if not hasattr(locks, "T") else locks.T; locks.T = from_
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            for oz in (-1, 0, 1):
                k = (((i[:, 0] + ox) & 63) << 12) + (((i[:, 1] + oy) & 63) << 6) + ((i[:, 2] + oz) & 63); x = ox + .5 + (from_.take(k) - .5) * .9 - t[:, 0]; y = oy + .5 + (from_.take((k + 7919) & 262143) - .5) * .9 - t[:, 1]; z = oz + .5 + (from_.take((k + 104729) & 262143) - .5) * .9 - t[:, 2]; n = np.sqrt(x * x + y * y) * (1 - .55 * np.clip(-z, -.8, .8)) + np.abs(z) * .62; m = n < d1; d2 = np.where(m, d1, np.minimum(d2, n)); d1 = np.where(m, n, d1); s = np.where(m, -z, s); cid = np.where(m, from_.take((k + 50021) & 262143), cid)
    return d2 - d1, np.clip(s * .62 + .5, 0, 1), cid


def ruffle(P, flow, amp=.07, across=4.3, along=.50, seed=0, turn=None):
    """Studs that the locks stand out: subtract from a distance.  turn: (second flow, mask(P) 0..1) where the hair lies another way, for instance down the front of the chest and the legs."""
    def one(fl, sd): g, s, i = locks(P, fl, across, along, sd); return amp * (step(0, .30, g) * (.35 + .65 * s) * (.7 + .5 * i) - .35)
    if turn is None: return one(flow, seed)
    w = turn[1](P); return one(flow, seed) * (1 - w) + one(turn[0], seed + 1) * w


def coat(flow=(0, -1, -.2), dark="#2a3148", base="#505c7a", tip="#8fa4be", rime="#dbeaf4", shade="#93b2cd", wind=(0, 1, .12), crust=.5, across=4.3, along=.50, seed=0, low=None, tint="#5d4d86", turn=None):
    """Frozen fur in stiff locks.  Whatever looks into the wind is plastered white with rime, which feathers out along the flow; the lee side stays dark.
    crust: how far the rime reaches round.  low: (z0, z1) snow caked on the lowest part.  turn: see ruffle()."""
    wd = nrm(wind).astype(F)

    def paint(P, N, c):
        g, s, i = locks(P, flow, across, along, seed); st = stretched(P, flow, 9.0, .9, seed + 5, 2)
        if turn is not None: w = turn[1](P); g2, s2, i2 = locks(P, turn[0], across, along, seed + 1); st2 = stretched(P, turn[0], 9.0, .9, seed + 6, 2); k = w > .5; g, s, i, st = np.where(k, g2, g), np.where(k, s2, s), np.where(k, i2, i), st * (1 - w) + st2 * w
        col = mix(fillcol(P, dark), hx(base), step(.18, .72, .50 * st + .50 * s * (.6 + .6 * i))); col = mix(col, hx(tint), step(.55, .75, fbm(P, .8, seed + 8, 2)) * .32); col = mix(col, hx(tip), step(.60, .98, s) * step(.46, .68, st) * .45); col = mix(col, hx(dark) * .85, step(.10, .02, g) * .35)
        w = N @ wd + .42 * (st - .5) + .50 * (stretched(P, flow, 3.2, .45, seed + 11, 2) - .5) + .22 * (s - .5); m = step(.72 - .7 * crust, 1.04 - .7 * crust, w); grain = fbm(P, 6.5, seed + 13, 2); r = mix(fillcol(P, shade), hx(rime), step(.24, .60, .5 * grain + .5 * st + .10)); r = mix(r, hx("#b3a6e0"), step(.60, .80, fbm(P, 1.4, seed + 14, 2)) * .22); col = mix(col, r, m * .97)
        if low is not None: q = step(low[1], low[0], P[:, 2] + .5 * (fbm(P, 2.2, seed + 15, 2) - .5)); m = np.maximum(m, q); col = mix(col, r, q)
        dim = np.clip(.30 * c["cav"] + .42 * (1 - c["ao"]), 0, .75) * (1 - .45 * m); col = mix(col, mix(np.repeat(hx("#141726"), len(P), 0), hx("#4d6d90"), m), dim); return mix(col, hx("#e8f4fb"), (.14 + .22 * m) * c["edge"])
    return paint


def tuft_paint(T, dark="#262c42", base="#4e5a78", tip="#b9cede", rime="#e0eef7", seed=0, frosty=.55, tint="#5d4d86"):
    """Dark roots, strands, tips stiff with frost."""
    def paint(P, N, c):
        t, i, x = T(P); k = (i * .37) % 1; st = stretched(P, (0, -1, -.15), 13, 1.0, seed, 1); col = mix(fillcol(P, dark), hx(base), step(.02, .42, t + .35 * (st - .5))); col = mix(col, hx(tint), .35 * step(.5, .9, k)); f = step(.80 - .55 * frosty, 1.05 - .40 * frosty, t + .34 * (st - .5) + .16 * k + .16 * np.clip(N[:, 2], -.5, 1)); col = mix(col, mix(fillcol(P, tip), hx(rime), step(.7, .95, t)), f); col = mix(col, hx(rime), step(.16, .05, np.abs(x)) * step(.12, .5, t) * .45); return mix(col, hx("#141726"), np.clip(.45 * (1 - c["ao"]), 0, .6))
    return paint


# ---------------------------------------------------------------- ice paint
def blade_paint(B, deep="#2a5f8e", base="#8cc0dc", pale="#bfdcec", white="#cbe4f6", glow="#8a5cf0", heat=.55, seed=0, rusty=None):
    """Ice of a blade: violet light trapped at the root, deep blue in the thick middle, milky towards the tip, with cracks and bubbles inside and a bright broken edge."""
    A = np.array([b.a for b in B], F); D = np.array([b.d for b in B], F); L = np.array([b.L for b in B], F); S = np.array([b.s for b in B], F); W = np.array([b.w for b in B], F); Nn = np.array([b.n for b in B], F)

    def paint(P, N, c):
        q = P[:, None] - A[None]; u = (q * D[None]).sum(2) / L; g = q - np.clip(u, 0, 1)[..., None] * (D * L[:, None])[None]; j = (g * g).sum(2).argmin(1); r = np.arange(len(P)); u = np.clip(u[r, j], 0, 1); x = (g[r, j] * S[j]).sum(1) / W[j]; Lj = L[j]; y = u * Lj
        q2 = np.stack([x * W[j] * 1.0 + j * 7.7, y * .55, (g[r, j] * Nn[j]).sum(1) * 2.0], 1).astype(F); band = fbm(q2, (2.6, 1.2, 1), seed, 3); face = noise(np.concatenate([N * 2.3 + j[:, None] * 1.7], 1).astype(F), 1.0, seed + 1)
        col = mix(fillcol(P, deep), hx(base), step(.24, .60, .55 * band + .45 * face)); col = mix(col, hx(pale), step(.35, .95, u + .5 * (band - .5)) * .75); streak = fbm(q2 * np.array([5.5, .9, 1], F), 1.0, seed + 3, 2); col = mix(col, hx(white), step(.62, .74, streak) * .42); col = mix(col, hx(deep) * .75, step(.36, .27, streak) * .5)
        k = y * .9 + 1.1 * x * np.sign(np.sin(j * 5.0 + 1)) + .55 * noise(q2, 2.6, seed + 6); cr = np.abs(((k * .52 + j * .31) % 1) - .5) * 2; col = mix(col, hx(white), step(.955, .985, cr) * .85); col = mix(col, hx(base), step(.90, .955, cr) * step(.99, .95, cr) * .25)                     # cracks straight across, at a slant
        d, _, cid = cells(np.stack([q2[:, 0] * 1.0, y, q2[:, 2] * 0], 1).astype(F), 3.2, seed + 9); col = mix(col, hx(white), step(.16, .08, d) * (cid > .72) * .55)
        col = mix(col, hx(glow), step(1.35, .1, y) * heat); col = mix(col, hx("#d9c6ff"), step(.34, .0, y) * heat * .6); rim_ = step(.36, .47, np.abs(x)) * (.25 + .5 * noise(q2, 3.1, seed + 8)); col = mix(col, hx(white), np.clip(rim_, 0, .7)); return mix(mix(col, hx("#17304f"), .35 * (1 - c["ao"])), hx("#d6ecfa"), .55 * c["edge"])
    return paint


def sheet_ice(deep="#275a86", base="#7fb5d4", pale="#cfe6f1", white="#fbffff", violet="#8468d8", snow=.6, seed=0, crack=1.0, freq=1.0):
    """Cracked plate ice with crisp crossing cracks, one tone per cut face and frost blown on to whatever looks up or into the wind."""
    def paint(P, N, c):
        f = noise(N * 2.9 + 3, 1.0, seed + 1); t = .5 * fbm(P, .9 * freq, seed, 3) + .5 * f; col = mix(fillcol(P, deep), hx(base), step(.28, .62, t)); col = mix(col, hx(violet), step(.58, .80, fbm(P, .8 * freq, seed + 4, 2)) * .40); col = mix(col, hx(pale), step(.60, .82, t) * .7)
        d, g, cid = cells(P + .22 * np.stack([noise(P, 1.7, seed + 21), noise(P, 1.7, seed + 22), noise(P, 1.7, seed + 23)], 1).astype(F), .95 * freq, seed + 7, 1.0); col = col * (.90 + .20 * cid)[:, None]; col = mix(col, hx(white), step(.055, .018, g) * .9 * crack); col = mix(col, hx(deep) * .8, step(.12, .06, g) * step(.03, .06, g) * .35 * crack)
        s = step(.50, .80, .60 * N[:, 2] + .55 * N[:, 1] + .65 * (fbm(P, 3.1, seed + 10, 3) - .35)) * snow; col = mix(col, hx("#eef6fa"), s); return mix(mix(col, hx("#17304f"), np.clip(.45 * c["cav"] + .35 * (1 - c["ao"]), 0, .7)), hx("#ffffff"), .75 * c["edge"])
    return paint


def icicle_ice(top="#7fb4d3", tip="#f2fbff", deep="#2f6591", seed=0):
    """Small icicles, teeth and claws: glassy streaks that run along them."""
    def paint(P, N, c): s = noise(P, (7, 7, 2.2), seed); col = mix(fillcol(P, deep), hx(top), step(.2, .6, s + .15 * N[:, 2])); col = mix(col, hx(tip), step(.45, .75, s) * .8); return mix(mix(col, hx(deep) * .6, .4 * (1 - c["ao"])), hx("#ffffff"), .8 * c["edge"])
    return paint


def orb(at, look, r, hot="#f4e9ff", mid="#b076ff", cool="#43189c", slit=0.0):
    """An eye or a light that is hottest where it faces."""
    c, d = np.asarray(at, F), nrm(look).astype(F); s = nrm(np.cross(d, (0, 0, 1))).astype(F)

    def paint(P, N, c_): q = P - c; a = q @ d; e = q - a[:, None] * d; x = length(e) / r; col = mix(mix(fillcol(P, hot), hx(mid), step(.20, .55, x)), hx(cool), step(.78, 1.15, x)); return mix(col, hx("#1a0848"), step(slit, slit * .5, np.abs(e @ s) / r)) if slit else col
    paint.lit = 1.0; return paint


def glow_ice(hot="#f0e4ff", mid="#a86bff", cool="#4a1aa8", seed=0, freq=1.6):
    """Violet light behind cracked ice."""
    def paint(P, N, c): n = fbm(P, freq, seed, 2); r = ridge(P, freq * .8, seed + 3, 2); col = mix(fillcol(P, cool), hx(mid), step(.25, .52, n)); return mix(col, hx(hot), step(.80, .97, r))
    paint.lit = 1.0; return paint


def rust(base="#4b4142", rusty="#8a4a26", bright="#96603f", dark="#1d1819", shine="#b9c2c9", frost=.35, seed=0):
    """Old cage iron: flaking rust over dark metal, a little frost on top."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.70 + .6 * fbm(P, 4.0, seed, 3))[:, None]; f = fbm(P, 2.6, seed + 4, 4); col = mix(col, hx(rusty), step(.42, .56, f) * .9); col = mix(col, hx(bright), step(.56, .68, f + .1 * noise(P, 9, seed + 5)) * .75); col = mix(col, hx(dark), step(.56, .70, fbm(P, 5.2, seed + 9, 2)) * .7); col = mix(col, hx("#dfebf2"), step(.55, .80, N[:, 2] * .8 + .8 * (fbm(P, 3.3, seed + 12, 3) - .4)) * frost); return mix(mix(col, hx(dark), .6 * c["cav"]), hx(shine), .5 * c["edge"])
    return paint


# ---------------------------------------------------------------- feet
def snow_paw(o, ankle, r, w=.50, long=.98, n=4, high=.46, toe=.17, spread=1.0, splay=.10, back=.10):
    """Broad paw with separate knuckled toes, pressed into the snow.  o: the ankle's place on the floor, ankle: its height.  -> shape, claws"""
    o = E(o); T = []
    for i in range(n): u = (i - (n - 1) / 2) / ((n - 1) / 2); T.append((u * w * .55, u * w * spread + splay * u, long * (1 - .20 * u * u), toe * (1.06 - .12 * abs(u))))

    def f(P):
        q = P - o.astype(F); d = capsule(q, (0, 0, ankle), (0, .10, high * .8), r, r * 1.10); d = smin(d, ellipsoid(q, (0, .22 - back, .20), (w * .92, .46, .32)), .14); t = None
        for x0, x1, y, rr in T: e = curve(q, [(x0 * .85, y * .25, high * .72), (x0 * 1.2, y * .60, high * .92), (x1, y * .90, rr * 1.35), (x1 * 1.03, y, rr * .75)], [rr * .85, rr * 1.10, rr * 1.18, rr * .8], 3); t = e if t is None else smin(t, e, .035)
        return smax(smin(d, t, .12), .012 - P[:, 2], .02)
    return f, sum((mesh.spike(o + (x1 * 1.03, y + rr * .30, rr * 1.05), o + (x1 * 1.14, y + rr * .5 + .25, .03), rr * .62, 4) for _, x1, y, rr in T), None)


def band(f, c, axis, r, n=16, w=.14, t=.05, off=.02, start=0.0, turn=360.0):
    """Flat iron strap that hugs the surface of f round the axis through c.  -> mesh, its middle line"""
    M = E(frame(axis)); A = nrm(axis); closed = turn >= 360; a = [math.radians(start + turn * i / (n if closed else n - 1)) for i in range(n)]; P = [E(snap(f, E(c) + M @ (r * math.cos(q), r * math.sin(q), 0), off)) for q in a]; P = [p - A * ((p - E(c)) @ A) for p in P]; R = []
    for i, p in enumerate(P): d = nrm(p - E(c)); R.append([p - A * w + d * t * .2, p - A * w + d * t * 1.5, p + A * w + d * t * 1.5, p + A * w + d * t * .2])
    if not closed: return mesh.loft(R), P
    V = np.concatenate(R); m = len(R); tr = []
    for i in range(m):
        for k in range(4): a_, b_, c_, d_ = i * 4 + k, i * 4 + (k + 1) % 4, ((i + 1) % m) * 4 + (k + 1) % 4, ((i + 1) % m) * 4 + k; tr += [(a_, b_, c_), (a_, c_, d_)]
    return mesh.Mesh(V, tr), P


def ear_leaf(a, d, face, L, prof):
    """Hollow leaf-shaped ear from a along d, open towards `face`.  prof: [(0..1 along it, half width, depth of the hollow) ...]"""
    d = nrm(d); n = nrm(E(face) - d * (E(face) @ d)); s = np.cross(d, n); R = []
    for t, w, q in prof: c = E(a) + d * L * t; R.append([c - s * w + n * q * .35, c - n * q * .25, c + s * w + n * q * .35, c - n * q * .95])
    return mesh.loft(R)


def ear_paint(a, d, face, L, fur, inside="#2a2840", rim_="#d3e5f1"):
    d = nrm(d).astype(F); n = nrm(E(face) - E(d) * (E(face) @ E(d))).astype(F); s = np.cross(d, n)

    def paint(P, N, c):
        col = fur(P, N, c); t = (P - E(a).astype(F)) @ d / F(L); inn = step(.15, .5, N @ n); g = stretched(P, d, 9, 1.0, 3, 2); i = mix(fillcol(P, inside), hx("#5c587c"), step(.4, .7, g) * .6); i = mix(i, hx(rim_), step(.72, .98, t + .3 * (g - .5)) * .8); return mix(col, i, inn)
    return paint
