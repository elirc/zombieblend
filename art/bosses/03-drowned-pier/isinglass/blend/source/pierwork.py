"""Drowned Pier work: feathers, wet planks, old boat paint, rope, barnacles, net and cold glass.  Shapes are in Blender axes, studs."""
from kit import *
from paint import H, fillcol, lighten, stretched
import mesh as M

A = lambda *q: np.array(q, float)
sn, cs, pi = np.sin, np.cos, np.pi


def nrm(a): a = np.asarray(a, float); return a / max(np.linalg.norm(a), 1e-9)


# ---------------------------------------------------------------- feathers
def plumage(coord, base, edge="#23282b", tip=None, h=.55, L=1.25, sharp=1.7, line=.05, shaft=.45, var=.20, seed=0, soft=.75):
    """Painted feathers in overlapping rows.  coord(P) -> (a, b): a runs along the feathers in studs, b counts feathers across.  base, tip: a hex colour or f(P) -> colours."""
    col_ = lambda q, P: q(P) if callable(q) else fillcol(P, q)

    def paint(P, N, c):
        a, b = coord(P); B = col_(base, P); Tp = col_(tip, P) if tip is not None else None; E = col_(edge, P); col = B * .50; done = np.zeros(len(P), bool); k0 = np.floor((a - L) / h).astype(int)
        for i in range(int(np.ceil(L / h)) + 2):
            k = k0 + i; t = (a - k * h) / L; j = np.floor(b + .5 * (k % 2)); bc = j + .5 - .5 * (k % 2); q = np.sin(j * 127.1 + k * 311.7 + seed * 17.3) * 43758.5; q = q - np.floor(q); t = t + .16 * (q - .5); u = np.abs(b - bc) / .54; half = np.clip(1 - np.clip((t - .30) / .70, 0, 1) ** sharp, 0, 1) ** (1 / sharp); ok = (t >= -.09) & (t < 1) & (u <= half) & ~done
            if not ok.any(): continue
            e = B * (1 - var + 2 * var * q)[:, None] * (.62 + .50 * np.clip(t * 1.25, 0, 1))[:, None]
            if Tp is not None: e = mix(e, Tp, step(.50, .92, t + .12 * (1 - u)) * soft)
            e = mix(e, E, step(.055, .015, np.abs(b - bc)) * step(.85, .7, t) * shaft); barb = np.sin((a * 9 - np.abs(b - bc) * 26) + q * 6) * .5 + .5; e = e * (.93 + .12 * barb)[:, None]
            rim_ = np.minimum((half - u) * .54, (1 - t) * L); e = mix(e, E, step(line * 1.5, line * .5, rim_) * .85); col[ok] = e[ok]; done |= ok
        col = col * (.84 + .32 * fbm(P, .9, seed + 5, 3))[:, None]; return np.clip(mix(mix(col, H("#15191b"), .55 * c["cav"]), np.minimum(col * 1.35 + .06, 1), .45 * c["edge"]), 0, 1).astype(F)
    return paint


def from_point(q, axis, n, up=(0, 0, 1)):
    """Feather coordinates that spread out from the point q like water from a spring; n feathers go round the axis."""
    B = np.asarray(frame(np.asarray(axis, float), up), F); q = np.asarray(q, F)
    def f(P): d = (P - q) @ B; return np.sqrt((d * d).sum(1)), np.arctan2(d[:, 0], d[:, 1]) / (2 * np.pi) * n
    return f


def along(pts, n, back=False, ref=(1, 0, 0), sub=5):
    """Feather coordinates along a bent path; n feathers go round it."""
    S = np.asarray(spline(pts, sub), F); D = S[1:] - S[:-1]; Ls = np.r_[0, np.cumsum(np.linalg.norm(D, axis=1))].astype(F); r = np.asarray(ref, F)
    def f(P):
        best = np.full(len(P), 9e9, F); a = np.zeros(len(P), F); b = np.zeros(len(P), F)
        for i in range(len(D)):
            w = P - S[i]; t = np.clip(w @ D[i] / (D[i] @ D[i]), 0, 1) if 0 < i < len(D) - 1 else w @ D[i] / (D[i] @ D[i]); t = np.clip(t, None if i == 0 else 0, None if i == len(D) - 1 else 1); o = w - t[:, None] * D[i]; d = (o * o).sum(1); m = d < best; u = unit(D[i]); s = np.cross(u, r); s = s / np.linalg.norm(s); g = np.cross(s, u); best = np.where(m, d, best); a = np.where(m, Ls[i] + t * (Ls[i + 1] - Ls[i]), a); b = np.where(m, np.arctan2(o @ g, o @ s) / (2 * np.pi) * n, b)
        return (Ls[-1] - a if back else a), b
    return f


def quill(p, d, n, L, w, bend=.18, rise=.05, thick=.10, seed=0, fat=(.62, 1.0, .72)):
    """One loose feather lying off the surface: root p, direction d, surface normal n.  16 triangles."""
    p, d, n = np.asarray(p, float), nrm(d), nrm(n); d = nrm(d - n * (d @ n) * .8); s = np.cross(d, n); R = []; q = np.random.default_rng(seed).uniform(-1, 1, 3)
    for t, k in zip((0, .42, .80), fat): c = p + d * L * t + n * (rise * t * 2 - bend * L * t * t + .02) + s * q[0] * .10 * L * t * t; R.append([c - s * w * k, c + n * thick * (1 - .5 * t), c + s * w * k])
    return M.loft(R + [[p + d * L + n * (rise * 2 - bend * L) + s * q[0] * .10 * L]])


def tufts(f, spots, flow, L, w, seed=0, **kw):
    """Loose feathers standing on the surface of f at the given places.  flow(p) -> which way they lie."""
    rnd = np.random.default_rng(seed); out = None
    for i, p in enumerate(spots): p = np.asarray(snap(f, p), float); n = normal(f, p); out = quill(p - n * .05, flow(p), n, L * rnd.uniform(.8, 1.25), w * rnd.uniform(.85, 1.15), seed=seed * 100 + i, **kw) + out
    return out


# ---------------------------------------------------------------- old boat paint and wet wood
def boatpaint(st, base, wood="#5a4633", chip=.35, slime=.25, axis=(0, 1, .05), seed=0, dark="#1c1410", under=None, k=1.35):
    """Old gloss paint on wet timber: worn off in slivers along the grain and at the edges, a little weed low down.  under: an older coat that shows round the chips."""
    w = st("wood", seed, base=wood, axis=axis); B = hexrgb(base)[None]; U = hexrgb(under)[None] if under else None; k = F(k)

    def paint(P, N, c):
        Q = P / k; col = np.tile(B, (len(P), 1)) * (.82 + .32 * fbm(Q, 1.0, seed + 1, 3))[:, None]; fine = stretched(Q, axis, 9, .7, seed + 3, 2); col = col * (.84 + .28 * fine)[:, None]
        m = .24 * fbm(Q, 1.1, seed + 4, 3) + .76 * stretched(Q, axis, 5.5, .38, seed + 5, 3) + .38 * c["edge"]; t = .78 - .26 * chip
        if under: col = mix(col, np.tile(U, (len(P), 1)) * (.8 + .4 * fine)[:, None], step(t - .045, t - .03, m))
        col = mix(col, H(dark), step(t - .02, t, m) * .7); col = mix(col, w(P, N, c), step(t, t + .02, m)); run = stretched(Q, (0, 0, 1), 4, .4, seed + 9, 2); col = mix(col, H("#2a251b"), step(.56, .74, run) * .45); col = mix(col, H("#3d4425"), step(.56, .74, fbm(Q, 1.3, seed + 6, 3) + .3 * c["cav"]) * slime)
        return mix(col, H("#120d0a"), .6 * c["cav"])
    return paint


def crusted(a, b, where, soft=.10, amp=.28, k=1.0, seed=0):
    """Paint b over paint a wherever where(P) > 0, with a ragged border."""
    return blend(a, b, lambda P, N, c: step(-soft, soft, where(P) + amp * 2 * (fbm(P / F(k), 1.6, seed, 3) - .5)))


def lit_by(p, lamps, colour="#3f9bff", gain=1.0):
    """Cold light painted on to whatever stands near a lamp.  lamps: [((x, y, z) or a distance function, reach in studs, strength)]"""
    Lc = hexrgb(colour)[None]

    def paint(P, N, c):
        col = p(P, N, c); a = np.zeros(len(P), F)
        for src, reach, amt in lamps:
            if callable(src): a = np.maximum(a, amt * np.clip(1 - src(P) / reach, 0, 1) ** 1.6); continue
            d = np.asarray(src, F) - P; r = length(d) + 1e-4; a = np.maximum(a, amt * np.clip(1 - r / reach, 0, 1) ** 1.3 * np.clip((N * d).sum(1) / r * .8 + .35, 0, 1))
        a = (a * gain)[:, None]; return np.clip(col * (1 - .35 * a) + (Lc * .75 + col * .5) * a, 0, 1)
    return paint


def horn(base="#b98a45", tip="#3a2c22", light="#e2c483", root="#7c3f22", axis=(0, 1, 0), t0=0.0, t1=1.0, k=1.6, seed=0):
    """Old beak horn: long growth streaks, flaking layers, a dark worn tip.  t0..t1: where along the axis it goes from root to tip."""
    ax = np.asarray(nrm(axis), F)

    def paint(P, N, c):
        Q = P / F(k); t = np.clip((P @ ax - t0) / (t1 - t0), 0, 1); s = stretched(Q, axis, 7, .5, seed, 3); g = stretched(Q, axis, 2.2, .35, seed + 4, 2); col = mix(H(root), H(base), step(.0, .34, t)) * (.66 + .62 * s)[:, None]; col = mix(col, H(light), step(.56, .74, g) * .55 * step(1.0, .7, t)); col = mix(col, H(tip), step(.70, 1.0, t + .25 * (g - .5)) * .88)
        flake = step(.60, .635, .55 * fbm(Q, (3, 1.1, 3), seed + 7, 3) + .45 * g + .22 * c["edge"]); col = mix(col, np.minimum(col * 1.32 + .05, 1), flake * .6); crack = step(.965, .99, 1 - np.abs(2 * stretched(Q, axis, 3.0, .28, seed + 9) - 1)); col = mix(col, H("#22170f"), crack * .75); col = mix(col, H("#39402a"), step(.60, .76, fbm(Q, 1.5, seed + 12, 3) + .15 * np.clip(-N[:, 2], 0, 1)) * .45)
        return np.clip(mix(mix(col, H("#17110d"), .65 * c["cav"]), H("#efdcae"), .42 * c["edge"]), 0, 1).astype(F)
    return paint


def scaly(base="#a86a35", dark="#33241c", light="#d59a58", freq=2.6, seed=0, k=1.0, crack=.80, weed=.5, fold=0.0):
    """Bird leg skin: pebbled scales with dark joints, muddy low down.  crack: how dark the joints are.  fold: soft wrinkles, for bare skin."""
    def paint(P, N, c):
        d, gap, cid = cells(P / F(k), (freq, freq, freq * 1.5), seed); col = fillcol(P, base) * (.70 + .45 * cid)[:, None] * (.78 + .44 * fbm(P, 1.1, seed + 2, 3))[:, None]; col = mix(col, H(light), step(.34, .10, d) * .40); col = mix(col, H(dark), step(.12, .03, gap) * crack); col = mix(col, H(dark), step(.80, .97, np.abs(np.sin(P[:, 2] * 5.5 + P[:, 1] * 2.2 + 5 * fbm(P, .8, seed + 8, 3)))) * fold); col = mix(col, H("#3b4130"), step(.55, .75, fbm(P, .9, seed + 6, 3)) * weed); return mix(mix(col, H("#14110f"), .6 * c["cav"]), H(light), .5 * c["edge"])
    return paint


# ---------------------------------------------------------------- rope, net, barnacles
def twisted(pts, base="#a08a5e", dark="#2e261b", twist=2.6, seed=0, weed=.45):
    """Rope paint that turns round a bent rope: the lay follows the nearest point of the path."""
    S = np.asarray(pts, F); D = np.r_[S[1:] - S[:-1], S[-1:] - S[-2:-1]]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))].astype(F)

    def paint(P, N, c):
        i = np.concatenate([((P[a:a + 4000, None] - S[None]) ** 2).sum(2).argmin(1) for a in range(0, len(P), 4000)]); d = unit(D[i]); t = L[i] + ((P - S[i]) * d).sum(1); u = unit(np.cross(d, v(.31, .2, .93))); w = np.cross(d, u); q = P - S[i]; an = np.arctan2((q * w).sum(1), (q * u).sum(1)) / (2 * np.pi)
        z = np.abs(((t * twist + an * 3) % 1) - .5) * 2; col = mix(fillcol(P, base), H(dark), step(.45, .12, z) * .85) * (.75 + .5 * noise(P, 5, seed))[:, None]; col = mix(col, H("#3d4a28"), step(.55, .72, fbm(P, 1.3, seed + 2, 2)) * weed); return mix(col, H("#171411"), .5 * c["cav"])
    return paint


def coil(c, axis, r1, r2, r, turns, n=12, m=5, tilt=0.0, seed=0, wob=.05, squash=(1, 1)):
    """Rope wound `turns` times round an axis, from radius r1 to r2; the ends are tucked in.  -> path"""
    c, axis = np.asarray(c, float), nrm(axis); B = np.asarray(frame(axis), float); k = int(turns * n); out = []
    for i in range(k + 1):
        t = i / k; a = 2 * pi * turns * t; q = r1 + (r2 - r1) * t; e = 1 - .16 * (i in (0, k)); h = (t - .5) * turns * r * 2.05 + wob * sn(a * 1.7 + seed) + tilt * cs(a); out.append(c + B @ A(q * e * cs(a) * squash[0], q * e * sn(a) * squash[1], h))
    return np.array(out)


def ropemesh(path, r, m=5): return M.sweep(path, [r] * len(path), m)


def barnacles(f, lo, hi, n, r=(.16, .34), seed=0, where=None, gap=.30, k=5, points=None, lean=.16):
    """Barnacles scattered over a surface.  -> mesh, paint (ribbed walls, pale worn rims, black mouths)"""
    P, N = scatter(f, lo, hi, n, seed, where, gap) if points is None else points; rnd = np.random.default_rng(seed + 1); out = None; I = []
    for i, (p, q) in enumerate(zip(P, N)):
        R = rnd.uniform(*r) * (1 if i % 4 else 1.3); h = R * rnd.uniform(.80, 1.20); u = unit(q + rnd.normal(size=3) * lean); c = p - u * .05; out = M.lathe(c, p + u * h, [(0, R), (.55, R * .80), (1, R * .50), (.60, R * .26)], k, phase=rnd.uniform()) + out; I.append((c, u, R, h))
    C, U = np.array([q[0] for q in I], F), np.array([q[1] for q in I], F); RR, HH = np.array([q[2] for q in I], F), np.array([q[3] for q in I], F)

    def paint(P, N, c):
        i = np.concatenate([np.linalg.norm(P[a:a + 40000, None] - C[None], axis=2).argmin(1) for a in range(0, len(P), 40000)]); d = P - C[i]; h = (d * U[i]).sum(1); q = d - U[i] * h[:, None]; r_ = np.linalg.norm(q, axis=1) / RR[i]; an = np.arctan2((q * np.cross(U[i], v(.3, .5, .8))).sum(1), q @ v(.7, .6, -.2)); t = np.clip(h / (HH[i] + .05), 0, 1)
        col = mix(fillcol(P, "#5a5744"), H("#c0b594"), step(.0, .95, t)) * (.55 + .58 * np.abs(np.sin(an * 5 + i)))[:, None] * (.8 + .4 * fbm(P, 5, 3, 2))[:, None]; col = mix(col, H("#4a5530"), step(.52, .66, fbm(P, 3.1, 8, 2)) * .5); col = mix(col, H("#e0d7ba"), step(.88, .98, t) * step(.38, .46, r_) * .7); return mix(col, H("#1b1d1c"), step(.44, .30, r_) * step(.4, .7, t))
    return out, paint


def ribbon(p, L, w, face=(0, 1, 0), wave=.18, seed=0, rows=6, thick=.06, flare=.0, turns=1.2):
    """Kelp blade hanging from p."""
    rnd = np.random.default_rng(seed); f = nrm(face); s = nrm(np.cross(f, [0, 0, 1.0])); ph = rnd.uniform(0, 6); G = []
    for k in range(rows):
        u = k / (rows - 1); c = np.asarray(p, float) + A(0, 0, -L * u) + f * (flare * u ** 1.5 + wave * np.sin(ph + u * turns * 6.28) * u) + s * wave * .8 * np.sin(ph * 2 + u * 5) * u; h = w * (.55 + .9 * np.sin(np.pi * min(u * .8 + .12, 1)) * (1 - .25 * (k % 2))) * (1 - u ** 4 * .85); G.append([c - s * h / 2, c + s * h / 2])
    return M.sheet(G, thick)


# ---------------------------------------------------------------- cold glass
def glass(balls, hot="#e6f2ff", mid="#4aa2ff", cool="#1238a0", seed=0):
    """Glass net floats lit from inside: a hot heart, a deep rim, one bright window on each.  balls: [(centre, radius)]"""
    C = np.array([q[0] for q in balls], F); R = np.array([q[1] for q in balls], F)

    def paint(P, N, c):
        i = np.linalg.norm(P[:, None] - C[None], axis=2).argmin(1); d = (P - C[i]) / R[i][:, None]; up = d[:, 2]; col = mix(H(cool), H(mid), step(-.75, .25, up + .35 * (fbm(P, 1.5, seed, 2) - .5))); s = np.abs(np.sin(d[:, 0] * 3 + d[:, 1] * 4 + 5 * fbm(P, 1.1, seed + 3, 2) + i)); col = mix(col, H("#8cc6ff"), step(.72, .95, s) * .45); return mix(col, H(hot), step(.80, .93, d @ unit(v(-.55, .35, .75))) * .9)
    paint.lit = 1.0; return paint
