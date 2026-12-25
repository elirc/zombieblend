"""Sea growth for the Drowned Pier: barnacles that are sculpted and painted from one pattern, whelk shells wound along any path, kelp blades, and wet paints."""
import math
from kit import *

hx = lambda h: hexrgb(h)[None]


# ---------------------------------------------------------------- crowds of small barnacles
def colony(P, freq, seed):
    """One pattern for sculpt and paint: big barnacles with smaller ones between them -> (distance from the middle in shell radii, shell radius in studs, id)"""
    d, _, cid = cells(P, freq, seed, .8); r = .36 + .20 * cid; q = d / r; d2, _, c2 = cells(P, freq * 1.9, seed + 31, .8); r2 = .34 + .18 * c2; q2 = d2 / r2; small = q > 1.02
    return np.where(small, q2, q), np.where(small, r2 / (freq * 1.9), r / freq).astype(F), np.where(small, c2, cid)


def growth(P, where, freq=3.2, seed=0, tall=.55):
    """Height in studs that a crowd of barnacles adds.  where: 0..1 per point.  Subtract it from a distance."""
    q, r, _ = colony(P, freq, seed); up = np.clip((1 - q) / .60, 0, 1) ** .8; pit = step(.40, .16, q); return where * (.035 + r * tall * (up - 1.15 * pit))


def growth_paint(base, where, freq=3.2, seed=0, shell="#c4b795", tip="#efe6cc", mouth="#0d1218", bed="#1f2826", tint="#a07c62"):
    """The same crowd as paint over `base`."""
    def paint(P, N, c):
        col = base(P, N, c); w = where(P); q, r, cid = colony(P, freq, seed); on = step(.40, .62, w + .25 * (cid - .5)); rib = .66 + .50 * noise(P, freq * 6.5, seed + 3)
        sh = mix(fillcol(P, shell), hx(tint), step(.30, .85, (cid * 7.7) % 1) * .75) * rib[:, None]; sh = mix(sh, hx(tip), step(.66, .44, q) * .75); sh = mix(sh, hx("#3a382e"), step(.68, 1.0, q) * .65); sh = mix(sh, hx(mouth), step(.38, .29, q))
        col = mix(col, hx(bed), step(.30, .50, w) * .85); return mix(col, sh, on * step(1.04, .96, q))
    return paint


# ---------------------------------------------------------------- one large barnacle
def cone(c, n, r, h, seed=0, plates=6, pit=.62, mouth=.40):
    """Big volcano-shaped barnacle standing on c along n, with overlapping plates and a deep mouth.  -> shape f(P)"""
    c, n = np.asarray(c, F), unit(np.asarray(n, F)); M = frame(n, (.2, 1, .3)); k = np.random.default_rng(seed); ph, tilt = k.uniform(0, 6), k.uniform(-.12, .12, 2); far = 1.6 * max(r, h) + .3

    def f(P):
        q = (P - c) @ M; out = length(q) - max(r, h) * 1.15; o = np.maximum(out, .05).astype(F); m = out < far
        if not m.any(): return o
        q = q[m]; a = np.arctan2(q[:, 1], q[:, 0]) + ph; rho = np.hypot(q[:, 0], q[:, 1]); top = h * (1 + tilt[0] * q[:, 0] / r + tilt[1] * q[:, 1] / r) * (1 + .07 * np.cos(plates * a)); z = q[:, 2]; t = np.clip(z / h, -.3, 1)
        saw = (a * plates / (2 * np.pi)) % 1; R = r * (1 - .56 * np.clip(t, 0, 1) ** .85) * (.94 + .13 * step(0, .75, saw) * step(1, .90, saw)); d = (rho - R) * .80; d = smax(d, (z - top) * .9, .02); d = smax(d, -(z + .22 * r), .02)
        w = r * mouth * (.55 + .55 * np.clip((z - h * (1 - pit)) / (h * pit), 0, 1.3)); d = sub(d, smax((rho - w) * .85, (h * (1 - pit) - z), .02), .015); o[m] = d; return o
    f.c, f.n, f.r, f.h, f.pit, f.mouth = c, n, r, h, pit, mouth; return f


def cones(fs, k=.05):
    def f(P):
        d = fs[0](P)
        for g in fs[1:]: d = smin(d, g(P), k)
        return d
    return f


def cone_paint(fs, shell="#cbbf9f", rust="#94694a", tip="#f0e8d0", mouth="#0b1016", seed=0):
    """Chalky shell with ribs, dark at the foot and inside the mouth."""
    def paint(P, N, c):
        D = np.stack([length(P - g.c) / g.r for g in fs], 1); i = D.argmin(1); C = np.stack([g.c for g in fs])[i]; A = np.stack([g.n for g in fs])[i]; R = np.array([g.r for g in fs], F)[i]; Hh = np.array([g.h for g in fs], F)[i]; q = P - C; z = (q * A).sum(1) / Hh; rho = length(q - (q * A).sum(1)[:, None] * A) / R
        rib = fbm(P * v(1, 1, 1), 7.5, seed, 2); col = fillcol(P, shell) * (.70 + .52 * rib)[:, None]; col = mix(col, hx(rust), step(.45, .72, fbm(P, 1.7, seed + 2, 2)) * .55); col = mix(col, hx("#39443f"), step(.42, .02, z) * .75); col = mix(col, hx(tip), step(.72, .98, z) * .6)
        inn = step(.50, .40, rho) * step(.35, .55, z) * step(.95, .55, (N * A).sum(1) * 0 + z * .8); col = mix(col, hx(mouth), np.clip(step(.36, .25, rho) * step(.1, .3, z), 0, 1)); return mix(mix(col, hx("#1a1f20"), .55 * c["cav"]), hx(tip), .45 * c["edge"])
    return paint


# ---------------------------------------------------------------- whelk shell wound along a path
class Whelk:
    """A spire of whorls that follows any curve, so that a shell can curl like a ram's horn.
    pts: the curve, mouth first.  prof: [(0..1 along the curve, radius) ...].  out: the direction that points away from the head.  step: width of a whorl in local radii.  flat: thickness along `out` against height."""
    def __init__(self, pts, prof, out=(1, 0, 0), step=.85, flat=.9, knobs=7, cut=None, turn=0.0, seed=0):
        s = spline(pts, 10).astype(F); D = s[1:] - s[:-1]; L = length(D); self.s, self.D, self.LL = s, D, (D * D).sum(1); self.S = np.r_[0, np.cumsum(L)].astype(F); self.L = float(self.S[-1]); self.prof, self.flat, self.knobs, self.turn, self.seed, self.cut = prof, flat, knobs, turn, seed, cut
        T = unit(D); o = np.asarray(out, F); A = unit(o[None] - (T @ o)[:, None] * T); self.A, self.B, self.T = A, np.cross(T, A), T; self.big = max(r for _, r in prof); pad = self.big * 1.5; self.lo, self.hi = s.min(0) - pad, s.max(0) + pad
        u = np.linspace(0, 1, 200, dtype=F); r = np.maximum(self.radius(u), .10); self.u, self.ph = u, np.r_[0, np.cumsum(.5 * (1 / r[1:] + 1 / r[:-1]) * np.diff(u))] * self.L / step

    def radius(self, t): return smooth_interp(np.asarray(t, F), [p[0] for p in self.prof], [p[1] for p in self.prof])

    def near(self, P):
        t = np.empty(len(P), F); e = np.empty((len(P), 2), F); al = np.empty(len(P), F)
        for a in range(0, len(P), 30000):
            q = P[a:a + 30000][:, None] - self.s[None, :-1]; u = np.clip((q * self.D[None]).sum(2) / self.LL, 0, 1); g = q - u[..., None] * self.D[None]; d = (g * g).sum(2); j = d.argmin(1); i = np.arange(len(j)); g = g[i, j]; t[a:a + 30000] = (self.S[j] + u[i, j] * (self.S[j + 1] - self.S[j])) / self.L; e[a:a + 30000] = np.stack([(g * self.A[j]).sum(1), (g * self.B[j]).sum(1)], 1); al[a:a + 30000] = (g * self.T[j]).sum(1)
        return t, e, al

    def whorls(self, t, e):
        """-> place within the whorl 0..1 (0 = shoulder), angle round the shell, local radius, number of the whorl"""
        r = self.radius(t); a = np.arctan2(e[:, 1], e[:, 0]); ph = np.interp(t, self.u, self.ph).astype(F) + a / (2 * np.pi) + self.turn; return ph % 1, a, r, np.floor(ph)

    def __call__(self, P):
        away = length(P - np.clip(P, self.lo, self.hi)); o = (away + .08).astype(F); m = away < .25
        if not m.any(): return o
        Q = P[m]; t, e, al = self.near(Q); f, a, r, k = self.whorls(t, e); prof = .80 + .32 * (1 - f) ** 1.1 * step(0, .12, f)                          # stepped whorls: a shoulder, a slope, a groove
        kn = np.clip(np.cos(self.knobs * a + 1.3 * k), 0, 1) ** 2 * np.exp(-((f - .13) / .10) ** 2) * step(-.35, .15, np.sin(a)); R = r * (prof + 0.30 * kn + .012 * np.sin(a * 23)); g = np.sqrt((e[:, 0] / self.flat) ** 2 + e[:, 1] ** 2 + al ** 2); d = (g - R) * .72
        if self.cut is not None: d = self.cut(Q, d, t)
        o[m] = d; return o

    def paint(self, cream="#d9c8a4", rust="#8e4c2c", dark="#2c1c18", flame="#b5744a", pearl="#c7b2b8", deep="#182238", mouth=None, moss="#3b4633", seed=0):
        def paint(P, N, c):
            t, e, _ = self.near(P); f, a, r, k = self.whorls(t, e); col = fillcol(P, cream) * (.88 + .24 * fbm(P, 2.6, seed, 3))[:, None]; g = noise(np.stack([a * 8.0 + k * 3.1, f * .8, k * 0], 1).astype(F), 1.0, seed + 2)
            band = step(.30, .44, f + .10 * (g - .5)) * step(.88, .78, f + .10 * (g - .5)); col = mix(col, mix(fillcol(P, rust), hx(flame), step(.35, .75, g) * .55), band * .92); col = col * (1 - .16 * step(.62, .74, noise(np.stack([a * 16 + k, k * 0, k * 0], 1).astype(F), 1.0, seed + 6)))[:, None]
            col = mix(col, hx("#f4ead0"), step(.26, .12, f) * step(.02, .06, f) * .7); col = mix(col, hx(dark), np.clip(step(.05, .0, f) + step(.95, .995, f), 0, 1) * .9)
            col = mix(col, hx(moss), step(.60, .74, fbm(P, 1.4, seed + 7, 3) + .14 * np.clip(-N[:, 2], 0, 1) + .10 * c["cav"]) * .6); col = mix(mix(col, hx(dark), .5 * c["cav"]), hx("#f8efd8"), .6 * c["edge"])
            if mouth is not None: w = mouth(P); col = mix(col, hx(pearl) * (.8 + .3 * noise(P, 3, seed + 8))[:, None], step(.02, -.02, w)); col = mix(col, hx(deep), step(-.05, -.30, w))
            return col
        return paint


# ---------------------------------------------------------------- ribbons of weed
def blade(pts, w, thick=.05, side=(1, 0, 0), ripple=.06, seed=0, n=2):
    """Kelp blade: a wavy strip through pts, w wide (one number or one per point)."""
    p = spline(pts, n); m = len(p); w = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(np.atleast_1d(w))), np.atleast_1d(w)); s = np.asarray(side, float); rnd = np.random.default_rng(seed); rows = []
    for i, q in enumerate(p):
        d = p[min(i + 1, m - 1)] - p[max(i - 1, 0)]; u = s - d * (s @ d) / max(d @ d, 1e-9); u /= np.linalg.norm(u); o = np.cross(d, u); o /= max(np.linalg.norm(o), 1e-9); k = ripple * math.sin(i * 2.4 + seed); rows.append([q - u * w[i] / 2 + o * k, q + u * w[i] / 2 - o * k * .6])
    return mesh.sheet(rows, thick)


# ---------------------------------------------------------------- wet hide
def hide(dark="#3f4b50", mid="#627077", pale="#b9bdae", patch=None, blotch="#2a3034", pink="#7e6a68", brindle=.75, seed=0, wet=.55):
    """Drowned coat: slate brindle and dead white.  patch(P, N) -> 0..1 says where the coat is white."""
    def paint(P, N, c):
        s = stretched(P, (.15, -.75, -.65), 5.5, .8, seed, 3); col = mix(fillcol(P, dark), hx(mid), step(.36, .60, s)); bar = stretched(P, (.1, .25, 1), 3.1, .5, seed + 17, 2); col = mix(col, hx(blotch) * .8, step(.55, .64, bar) * brindle); col = mix(col, hx(blotch), step(.52, .70, fbm(P, 1.3, seed + 3, 3)) * .7)
        if patch is not None:
            w = step(.40, .60, patch(P, N) + .55 * (fbm(P, 2.2, seed + 5, 3) - .5)); wc = fillcol(P, pale) * (.80 + .34 * s)[:, None]; wc = mix(wc, hx(pink), step(.55, .72, fbm(P, 1.8, seed + 9, 3)) * .40); wc = mix(wc, hx("#6d7468"), step(.50, .75, fbm(P, 3.1, seed + 12, 2)) * .5); col = mix(col, wc, w)
        d, _, cid = cells(P, 2.6, seed + 21, .9); rr = .14 + .20 * ((cid * 9.1) % 1); some = (cid > .70) * step(.42, .56, noise(P, 3.4, seed + 27)); col = mix(col, hx("#8d958c"), step(.05, .015, np.abs(d - rr)) * some * .42); col = mix(col, hx("#1e2629"), step(rr, rr - .08, d) * some * .30)       # where barnacles have come off
        col = mix(col, hx("#14191c"), np.clip(.75 * c["cav"] + .30 * (1 - c["ao"]), 0, .9)); g = np.clip(N[:, 2], 0, 1) ** 2 * step(.52, .70, fbm(P, (3, 3, 1.2), seed + 15, 2)); return mix(col, hx("#a9bcc4"), np.clip(.40 * c["edge"] + wet * .55 * g, 0, .8))
    return paint


def ring_on(f, c, M, r, n=16, off=0.0, lift=None):
    """Closed path that hugs the surface of f round the frame M at c, starting r studs out."""
    P = np.array([np.asarray(c, float) + M @ (r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0) for i in range(n)], F); return snap(f, P, off)


def hawser(path, base="#9a8258", dark="#2f2519", weed="#3b4a26", twist=3.4, seed=0):
    """Three-strand rope along a path: the strands wind round it."""
    p = np.asarray(path, F); p = np.concatenate([p, p[:1]]) if np.linalg.norm(p[0] - p[-1]) < 1.6 * np.linalg.norm(p[1] - p[0]) else p; D = p[1:] - p[:-1]; L = (D * D).sum(1); S = np.r_[0, np.cumsum(np.sqrt(L))]

    def paint(P, N, c):
        q = P[:, None] - p[None, :-1]; u = np.clip((q * D[None]).sum(2) / L, 0, 1); g = q - u[..., None] * D[None]; j = (g * g).sum(2).argmin(1); i = np.arange(len(j)); g = g[i, j]; T = unit(D)[j]; A = unit(np.cross(T, v(.31, .22, .9))); B = np.cross(T, A); a = np.arctan2((g * B).sum(1), (g * A).sum(1)); s = S[j] + u[i, j] * np.sqrt(L[j]); k = (s * twist + 3 * a / (2 * np.pi)) % 1; w = np.abs(k - .5) * 2
        col = fillcol(P, base) * (.72 + .5 * noise(np.stack([s * 9, a * 1.2, a * 0], 1).astype(F), 1.0, seed))[:, None]; col = mix(col, hx("#cdb685"), step(.45, .05, w) * .55); col = mix(col, hx(dark), step(.70, .98, w) * .85); col = mix(col, hx(weed), step(.52, .68, fbm(P, 1.6, seed + 3, 3)) * .6); return mix(col, hx(dark), .5 * c["cav"])
    return paint


def orb(at, look, r, hot="#e6f3ff", mid="#3f9bff", cool="#0d2f8a", slit=0.0):
    """An eye or lamp that is hottest where it faces."""
    c, d = np.asarray(at, F), unit(np.asarray(look, F)); s = unit(np.cross(d, v(0, 0, 1)))

    def paint(P, N, c_): q = P - c; a = q @ d; e = q - a[:, None] * d; x = length(e) / r; col = mix(mix(fillcol(P, hot), hx(mid), step(.18, .50, x)), hx(cool), step(.74, 1.1, x)); return mix(col, hx("#04102e"), step(slit, slit * .5, np.abs(e @ s) / r) * step(.8, .6, x)) if slit else col
    paint.lit = 1.0; return paint


def toes(rig, part, w=.52, long=.95, r=.20, n=4, high=.62, spread=.9):
    """Broad wet paw: a knuckled ridge with separate toes, cut flat at the floor.  -> (shape, claws)"""
    a = rig.at(rig.by_part[part]); o = v(a[0], a[1], 0); k = rig.j[rig.by_part[part]]["r"]; T = []
    for i in range(n): u = (i - (n - 1) / 2) / ((n - 1) / 2); y = long * (1 - .22 * u * u); T.append((u * w * .62, u * w * spread, y, r * (1.06 - .14 * abs(u))))

    def f(P):
        q = P - o; d = capsule(q, (0, -.02, a[2]), (0, .14, high * .62), k * 1.02, k * 1.18); d = smin(d, ellipsoid(q, (0, .18, .24), (w * .98, .50, .38)), .16); t = None
        for x0, x1, y, rr in T: e = curve(q, [(x0 * .9, y * .32, high * .62), (x0 * 1.25, y * .62, high * .60), (x1, y * .92, rr * 1.25), (x1 * 1.02, y, rr * .80)], [rr * .9, rr * 1.12, rr * 1.14, rr * .85], 3); t = e if t is None else smin(t, e, .05)
        return smax(smin(d, t, .16), .012 - P[:, 2], .02)
    return f, sum((mesh.spike(o + v(x1 * 1.02, y + rr * .35, rr * 1.0), o + v(x1 * 1.12, y + rr * .5 + .34, .015), rr * .62, 4) for _, x1, y, rr in T), None)


# ---------------------------------------------------------------- single barnacles as exact meshes: crisp at any size, about 40 triangles
def _rings(c, n, r, h, prof, k, seed, bend=.10):
    """Turned shape with uneven plates.  prof: [(height 0..1, radius 0..1) ...]"""
    c, n = np.asarray(c, float), np.asarray(unit(np.asarray(n, F)), float); M = np.asarray(frame(n, (.2, 1, .3)), float); g = np.random.default_rng(seed + 100); wob = g.uniform(.90, 1.10, k); ph = g.uniform(0, 6.28); lean = g.uniform(-bend, bend, 2); R = []
    for t, q in prof:
        o = c + n * h * t + M @ (lean[0] * r * t * 2, lean[1] * r * t * 2, 0)
        R.append([o] if q < 1e-6 else [o + M @ (r * q * w * math.cos(ph + 2 * math.pi * i / k), r * q * w * math.sin(ph + 2 * math.pi * i / k), 0) for i, w in enumerate(wob)])
    return mesh.loft(R)


def bud(c, n, r, h, seed=0, k=7):
    """Barnacle that is shut: a wall of plates, and a beak that closes it to a point."""
    return _rings(c, n, r, h, [(-.12, 1.04), (.66, .64), (.57, .50), (1, 0)], k, seed)


def volcano(c, n, r, h, seed=0, k=6):
    """Open barnacle with a sunken mouth."""
    return _rings(c, n, r, h, [(-.15, 1.16), (.45, .82), (1, .50), (.55, .26)], k, seed)


def _one(fs, P):
    D = np.stack([length(P - (c + n * h * .35)) / r for c, n, r, h in fs], 1); i = D.argmin(1); C, A = np.stack([q[0] for q in fs])[i], np.stack([q[1] for q in fs])[i]; R, Hh = np.array([q[2] for q in fs], F)[i], np.array([q[3] for q in fs], F)[i]; q = P - C; a = (q * A).sum(1); return a / Hh, length(q - a[:, None] * A) / R


def bud_paint(fs, seed=0, shell="#cbbf9f", rust="#94694a", tip="#f0e8d0"):
    """Chalky ribbed plates with a pale rim; the shut beak inside it is as pale as the plates, so it never looks like a hole."""
    Ms = np.stack([frame(n, (.2, 1, .3)) for _, n, _, _ in fs]).astype(F); Cs = np.stack([q[0] for q in fs]).astype(F)

    def paint(P, N, c):
        z, rho = _one(fs, P); i = np.stack([length(P - (q + n * h * .35)) / r for q, n, r, h in fs], 1).argmin(1); L = np.einsum("ij,ijk->ik", (P - Cs[i]).astype(F), Ms[i]); a = np.arctan2(L[:, 1], L[:, 0]) / (2 * np.pi) + i * .13
        rib = np.abs(((a * 13) % 1) - .5) * 2; seam = np.abs(((a * 5 + .06 * np.sin(z * 9)) % 1) - .5) * 2; col = fillcol(P, shell) * (.74 + .30 * rib + .22 * fbm(P, 8.5, seed, 2))[:, None]; col = mix(col, hx(rust), step(.45, .70, fbm(P, 2.1, seed + 2, 2)) * .45); col = mix(col, hx("#4c4337"), step(.90, .97, seam) * step(.62, .5, z) * .8)
        col = mix(col, hx("#5a5546"), step(.25, -.02, z) * .75); col = mix(col, hx(tip), step(.46, .60, z) * step(.53, .58, rho) * .85); beak = step(.55, .50, rho); b = hx("#d3c5a6") * (.86 + .36 * noise(P, 9, seed + 5))[:, None]; b = mix(b, hx("#a59679"), step(.82, .95, np.abs(((a * 2 + .1) % 1) - .5) * 2) * .7); b = mix(b, hx("#a59679"), step(.42, .50, rho) * .6); return mix(col, mix(b, hx("#efe6cc"), step(.82, .98, z) * .8), beak)
    return paint


def volcano_paint(fs, seed=0, shell="#c8bc9b", rust="#94694a"):
    def paint(P, N, c):
        z, rho = _one(fs, P); col = fillcol(P, shell) * (.66 + .56 * fbm(P, 8.5, seed, 2))[:, None]; col = mix(col, hx(rust), step(.45, .72, fbm(P, 2.1, seed + 2, 2)) * .5); col = mix(col, hx("#39443f"), step(.40, .02, z) * .75); col = mix(col, hx("#f0e8d0"), step(.80, .98, z) * .6); return mix(col, hx("#10161a"), step(.40, .30, rho) * step(.45, .55, z))
    return paint
