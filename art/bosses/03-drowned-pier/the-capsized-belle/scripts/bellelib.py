"""Helpers for The Capsized Belle: the shape of the hull, planks, boat paint, rope and kelp."""
from kit import *
from mesh import sheet, sweep, ring, rod, plate, barnacle, shard, ball, lathe

# ---------------------------------------------------------------- hull lines.  t: 0 at the stern (floor end) .. 1 at the bow.  s: 0 at the gunwale .. 1 at the keel
T_ = [0, .20, .40, .60, .78, .90, 1]
KY = [-1.35, -1.95, -2.30, -2.02, -.75, 1.10, 3.35]; KZ = [2.20, 4.3, 6.6, 9.0, 11.20, 12.20, 12.42]
SW = [1.90, 2.50, 2.80, 2.70, 1.88, .86, .12]; SY = [.95, 1.10, 1.10, 1.25, 1.95, 2.85, 3.70]; SZ = [2.20, 4.3, 6.4, 8.4, 10.35, 11.45, 11.98]
_i = lambda y, t: float(smooth_interp(np.array([t], F), T_, y)[0])


def hull0(t, s):
    a = np.clip(s, 0, 1) * np.pi / 2; w, d = _i(SW, t), np.sin(a) ** 1.15; y0, z0 = _i(SY, t), _i(SZ, t)
    return np.array([w * max(np.cos(a), 0) ** .72, y0 + (_i(KY, t) - y0) * d, z0 + (_i(KZ, t) - z0) * d])


def hull(t, s, off=0.0, side=1):
    """Point on the hull, `off` studs outside it."""
    p = hull0(t, s)
    if off:
        e = .012; dt = hull0(min(t + e, 1), s) - hull0(max(t - e, 0), s); ds = hull0(t, min(s + e, 1)) - hull0(t, max(s - e, 0)); n = np.cross(ds, dt); n = n / max(np.linalg.norm(n), 1e-9); c = np.array([0, (_i(SY, t) + _i(KY, t)) / 2, p[2]]); n = n if n @ (p - c) > 0 else -n; p = p + n * off
    return p * np.array([side, 1, 1])


NS = 6                                                                                   # planks per side


def strake(side, i, t0, t1, seed=0, gaps=(), rows=8, thick=.15, lap=.14, rag0=.05, rag1=0.0, kick=0.0, base=0.0):
    """One plank of the hull.  Its keel-side edge lies over the next plank.  gaps: [(t from, t to, how far the edge is split open 0..1)].  rag0, rag1: how torn the ends are.  kick: how far the lower end has sprung outwards."""
    rnd = np.random.default_rng(seed); s0, s1 = i / NS, (i + 1) / NS + .03 * (i < NS - 1); G = []; r0, r1 = rnd.uniform(0, rag0, 3), rnd.uniform(0, rag1, 3) if rag1 else np.zeros(3); r0[1] *= .2 if rag0 else 1; r1[1] *= .2
    for k in range(rows):
        u = k / (rows - 1); row = []
        for j, f in enumerate((0, .5, 1)):
            t = t0 + (t1 - t0) * u + r0[j] * (1 - u) ** 3 - r1[j] * u ** 3; a, b = s0, s1
            for ga, gb, w in gaps: q = np.sin(np.pi * np.clip((t - ga) / (gb - ga), 0, 1)); b = b - w * (s1 - s0) * q; a = a + .35 * w * (s1 - s0) * q * (i > 0)
            row.append(hull(t, a + (b - a) * f, base + lap * f + kick * (1 - u) ** 2.2, side))
        G.append(row)
    return sheet(G, thick)


def liner(side, t0, t1, s0, s1, off=-.13, rows=5):
    """Light behind a split."""
    return sheet([[hull(t0 + (t1 - t0) * k / (rows - 1), s0 + (s1 - s0) * f, off, side) for f in (0, 1)] for k in range(rows)], .06)


def frame_rib(t, off=-.20, r=.13, n=9):
    """Bent timber inside the hull from gunwale to gunwale."""
    p = [hull(t, s, off, 1) for s in np.linspace(0, 1, n)] + [hull(t, s, off, -1) for s in np.linspace(1, 0, n)[1:]]; return sweep(p, r, 4, sec=[(-1, -1.2), (1, -1.2), (1, 1.2), (-1, 1.2)], ref=(0, 0, 1))


def coil(a, b, R, r, turns, n=9, m=4):
    """Rope wound round a post: closed rings side by side, each a little askew."""
    a, b = np.asarray(a, float), np.asarray(b, float); ax = b - a; out = None; rnd = np.random.default_rng(int(abs(a[0] * 97 + a[2] * 31)))
    for i in range(turns): out = ring(a + ax * (i + .5) / turns, R * rnd.uniform(.97, 1.05), r, ax + rnd.normal(size=3) * .10 * np.linalg.norm(ax), n, m) + out
    return out


def ribbon(p, L, w, face=(0, 1, 0), wave=.18, seed=0, rows=6, thick=.05, flare=.0, turns=1.2):
    """Kelp blade hanging from p."""
    rnd = np.random.default_rng(seed); f = unit(np.asarray(face, float)); s = np.cross(f, [0, 0, 1.0]); s = s / np.linalg.norm(s); ph = rnd.uniform(0, 6); G = []
    for k in range(rows):
        u = k / (rows - 1); c = np.asarray(p, float) + np.array([0, 0, -L * u]) + f * (flare * u ** 1.5 + wave * np.sin(ph + u * turns * 6.28) * u) + s * wave * .8 * np.sin(ph * 2 + u * 5) * u; h = w * (.55 + .9 * np.sin(np.pi * min(u * .8 + .12, 1)) * (1 - .25 * (k % 2))) * (1 - u ** 4 * .85); G.append([c - s * h / 2, c + s * h / 2])
    return sheet(G, thick)


# ---------------------------------------------------------------- paint
def boatpaint(st, base, wood="#5a4633", chip=.35, slime=.25, axis=(0, .15, 1), seed=0, dark="#1c1410", under=None, k=1.35):
    """Old gloss paint on wet timber: worn off in slivers along the grain and at the edges, a little green low down.  under: colour of an older coat that shows round the chips."""
    from paint import stretched
    w = st("wood", seed, base=wood, axis=axis); B = hexrgb(base)[None]; U = hexrgb(under)[None] if under else None; k = F(k)

    def paint(P, N, c):
        Q = P / k; col = np.tile(B, (len(P), 1)) * (.84 + .30 * fbm(Q, 1.0, seed + 1, 3))[:, None]; fine = stretched(Q, axis, 9, .7, seed + 3, 2); col = col * (.86 + .26 * fine)[:, None]
        m = .24 * fbm(Q, 1.1, seed + 4, 3) + .76 * stretched(Q, axis, 5.5, .38, seed + 5, 3) + .38 * c["edge"]; t = .78 - .26 * chip
        if under: col = mix(col, np.tile(U, (len(P), 1)) * (.8 + .4 * fine)[:, None], step(t - .045, t - .03, m))
        col = mix(col, hexrgb(dark)[None], step(t - .02, t, m) * .7); col = mix(col, w(P, N, c), step(t, t + .02, m))
        run = stretched(Q, (0, 0, 1), 4, .4, seed + 9, 2); col = mix(col, hexrgb("#2a251b")[None], step(.56, .74, run) * .45); col = mix(col, hexrgb("#3d4425")[None], step(.56, .74, fbm(Q, 1.3, seed + 6, 3) + .3 * c["cav"]) * slime)
        return mix(col, hexrgb("#120d0a")[None], .6 * c["cav"])
    return paint


def crusted(a, b, where, soft=.10, amp=.28, k=1.0, seed=0):
    """Paint b over paint a wherever where(P) > 0, with a ragged border."""
    return blend(a, b, lambda P, N, c: step(-soft, soft, where(P) + amp * 2 * (fbm(P / F(k), 1.6, seed, 3) - .5)))


def pennants(side, ts, L=.62, w=.46, seed=0):
    """Little flags nailed along the inside of the gunwale, so that they hang into the opening like a fringe.  -> three meshes, one per colour"""
    rnd = np.random.default_rng(seed); out = [None] * 3
    for k, t in enumerate(ts):
        a = hull(t - .5 * w / 11.5, 0, -.10, side); b = hull(t + .5 * w / 11.5, 0, -.10, side); m = (a + b) / 2; l = L * rnd.uniform(.8, 1.25) * (.62 if t > .70 else 1); inn = np.array([-side * .55, .28, -.80]); tip = m + inn / np.linalg.norm(inn) * l; f = np.array([0, .16, 0]); mid = (m + tip) / 2 + f * .5
        out[k % 3] = sheet([[a + f, (a + b) / 2 + f, b + f], [(a + tip) / 2 + f * 1.3, mid + f * .8, (b + tip) / 2 + f * 1.3], [tip + f * .6 - (b - a) * .06, tip + f * .6, tip + f * .6 + (b - a) * .06]], .05) + out[k % 3]
    return out


def lit_by(p, lamps, colour="#3f9bff", gain=1.0):
    """Cold light painted on to whatever stands near a lamp.  lamps: [((x, y, z) or a distance function, reach in studs, strength)]"""
    L = hexrgb(colour)[None]

    def paint(P, N, c):
        col = p(P, N, c); a = np.zeros(len(P), F)
        for src, reach, amt in lamps:
            if callable(src): a = np.maximum(a, amt * np.clip(1 - src(P) / reach, 0, 1) ** 1.6); continue
            d = np.asarray(src, F) - P; r = length(d) + 1e-4; a = np.maximum(a, amt * np.clip(1 - r / reach, 0, 1) ** 1.3 * np.clip((N * d).sum(1) / r * .8 + .35, 0, 1))
        a = (a * gain)[:, None]; return np.clip(col * (1 - .35 * a) + (L * .75 + col * .5) * a, 0, 1)
    return paint


# ---------------------------------------------------------------- texture: the inside of the hull is in the dark, so it gets less of it
import geom
_project = geom.project


def _less_inside(V, T, ch):
    uv, boxes = _project(V, T, ch); H_ = np.array([hull(t, s, 0, side) for t in np.linspace(0, 1, 26) for s in np.linspace(0, 1, 13) for side in (1, -1)]); cr = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); mid = V[T].mean(1)
    for c in boxes:
        m = ch == c; w = np.linalg.norm(cr[m], axis=1) + 1e-9; p = (mid[m] * w[:, None]).sum(0) / w.sum(); n = cr[m].sum(0); n = n / max(np.linalg.norm(n), 1e-9)
        if w.sum() < .5 or np.linalg.norm(H_ - p, axis=1).min() > .55: continue            # small pieces and everything that is not a plank
        t = np.interp(p[2], KZ[:5], T_[:5]); axis = np.array([0, (_i(SY, t) + _i(KY, t)) / 2, p[2] - .5 * (p[2] > 9)]); out = p - axis
        if n @ out / max(np.linalg.norm(out), 1e-6) < -.35: uv[m] *= F(.55); boxes[c] = boxes[c] * .55
    return uv, boxes


geom.project = _less_inside
