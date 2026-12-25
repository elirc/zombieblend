"""Helpers for The Pier King: weathered boards, piles, chain, kelp and cold light."""
from kit import *
from mesh import sheet, sweep, ring, rod, plate, barnacle, shard, ball, lathe, plank, link


def board(x0, x1, y, z, w=.62, t=.20, yaw=0.0, pitch=0.0, roll=0.0, rag=.3, seed=0):
    """Deck board lying across the pier."""
    a, b = np.array([x0, y - np.tan(np.radians(yaw)) * (x1 - x0) / 2, z - np.tan(np.radians(roll)) * (x1 - x0) / 2]), np.array([x1, y + np.tan(np.radians(yaw)) * (x1 - x0) / 2, z + np.tan(np.radians(roll)) * (x1 - x0) / 2])
    return plank(a, b, w, t, (0, -np.sin(np.radians(pitch)), np.cos(np.radians(pitch))), rag, seed)


def beam(a, b, w, h, up=(0, 0, 1), ch=.05):
    """Squared timber from a to b, w wide and h high."""
    a, b = np.asarray(a, float), np.asarray(b, float); return plate([(-w / 2, 0), (w / 2, 0), (w / 2, np.linalg.norm(b - a)), (-w / 2, np.linalg.norm(b - a))], h, ch=ch).at(a, frame(b - a, up))


def post(a, b, r, seed=0, broken=0.0, n=8, taper=.9):
    """Round pile from a to b, a little crooked and uneven.  broken > 0: the top is snapped off into splinters that long."""
    rnd = np.random.default_rng(seed); a, b = np.asarray(a, float), np.asarray(b, float); ax = b - a; L = np.linalg.norm(ax); M = frame(ax); R = []; ts = (0, .30, .66, 1.0)
    for k, t in enumerate(ts):
        c = a + ax * t + M @ np.array([*(rnd.normal(size=2) * .10 * r * (0 < k < 3)), 0]); q = r * (1 + (taper - 1) * t) * rnd.uniform(.94, 1.06); top = broken if k == 3 else 0
        R.append([c + M @ np.array([q * np.cos(2 * np.pi * (i + .5) / n), q * np.sin(2 * np.pi * (i + .5) / n), (rnd.uniform(.15, 1) * (1 if i % 2 else .25) - .5) * top]) for i in range(n)])
    if broken: R.append([a + ax * 1.0 - ax / L * broken * .35])
    return mesh.loft(R)


def chain_run(pts, L=.42, W=.27, r=.10, step=.60, nu=7, sag=0.0, closed=False, roll=0.0):
    """Heavy chain along a path: links of one size at even steps, each a quarter turn from the last."""
    P = [np.asarray(p, float) for p in pts]; P = P + [P[0]] if closed else P; Q = [P[0]]
    for a, b in zip(P, P[1:]):
        k = max(int(np.ceil(np.linalg.norm(b - a) / .12)), 1); Q += [a + (b - a) * i / k - np.array([0, 0, sag * 4 * (i / k) * (1 - i / k)]) for i in range(1, k + 1)]
    Q = np.array(Q); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n = max(int(round(s[-1] / step)), 2); at = np.linspace(0, s[-1], n + (0 if closed else 1), endpoint=not closed) if not closed else np.arange(n) * s[-1] / n; out = None
    for i, u in enumerate(at):
        p = np.array([np.interp(u, s, Q[:, k]) for k in range(3)]); d = np.array([np.interp(min(u + .1, s[-1]), s, Q[:, k]) - np.interp(max(u - .1, 0), s, Q[:, k]) for k in range(3)]); d = d / max(np.linalg.norm(d), 1e-9); q = np.cross(d, [0, 0, 1.0]); q = q / np.linalg.norm(q) if np.linalg.norm(q) > .15 else np.array([1.0, 0, 0]); w = np.cross(d, q); a = np.radians(45 + roll + 90 * (i % 2)); out = link(p, d, q * np.cos(a) + w * np.sin(a), L, W, r, nu, 3) + out
    return out


def coil(a, b, R, r, turns, n=9, m=4):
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
def timber(st, base, dark="#1d1712", light="#b3a68c", axis=(1, 0, 0), bleach=.6, slime=.25, seed=0, k=1.3):
    """Driftwood: long grain, dark splits, silver where sun and salt have been at it (the top side and the edges), green in the hollows."""
    from paint import stretched
    k = F(k); B, D, L = hexrgb(base)[None], hexrgb(dark)[None], hexrgb(light)[None]

    def paint(P, N, c):
        Q = P / k; g = stretched(Q, axis, 8.5, .42, seed, 3); col = mix(np.tile(D, (len(P), 1)), B, step(.26, .60, g)); col = col * (.82 + .36 * fbm(Q, .9, seed + 2, 2))[:, None]
        up = np.clip(N[:, 2] * .8 + .25, 0, 1); col = mix(col, L * (.62 + .55 * g)[:, None], np.clip(step(.42, .70, g) * (.25 + .75 * up) * bleach, 0, 1)); split = 1 - np.abs(2 * stretched(Q, axis, 2.6, .28, seed + 8) - 1)
        col = mix(col, hexrgb("#0d0a08")[None], step(.945, .98, split) * .85); col = mix(col, hexrgb("#3c4326")[None], step(.52, .72, fbm(Q, 1.3, seed + 4, 3) + .25 * c["cav"] + .15 * np.clip(-N[:, 2], 0, 1)) * slime)
        return mix(mix(col, L, .55 * c["edge"]), hexrgb("#100c09")[None], .55 * c["cav"])
    return paint


def crusted(a, b, where, soft=.10, amp=.28, k=1.0, seed=0):
    """Paint b over paint a wherever where(P) > 0, with a ragged border."""
    return blend(a, b, lambda P, N, c: step(-soft, soft, where(P) + amp * 2 * (fbm(P / F(k), 1.6, seed, 3) - .5)))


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


def striped(wood, a, d, pitch, crust_, line, cream="#b3a887", dark="#4a211b", seed=0, k=1.3):
    """Mooring post of a pleasure pier: a painted spiral, long since worn off to bare wood in most places, crusted at the foot."""
    a, d = np.asarray(a, F), unit(np.asarray(d, float)).astype(F); M = frame(d); C, D = hexrgb(cream)[None], hexrgb(dark)[None]

    def paint(P, N, c):
        q = (P - a) @ M; u = q[:, 2] / F(pitch) + np.arctan2(q[:, 1], q[:, 0]) / F(2 * np.pi); f = np.abs((u % 1) - .5) * 2; col = wood(P, N, c); g = fbm(P * np.array([1, 1, .35], F), 1.1, seed + 40, 3)
        old = mix(np.tile(D, (len(P), 1)), C, step(.46, .54, f)) * (.72 + .45 * g)[:, None]; flake = fbm(P * np.array([1, 1, .45], F), .42, seed + 60, 2); keep = step(.50, .55, .62 * g + .38 * flake + .16 * step(.0, 3.8, q[:, 2]) - .07 - .45 * c["edge"] - .2 * c["cav"]); drip = step(.55, .75, fbm(P * np.array([1, 1, .12], F), .5, seed + 80, 2)); return mix(col, old * (1 - .38 * drip)[:, None], .92 * keep)
    return crusted(paint, crust_, lambda P: (F(line) - P[:, 2]) * F(.9), k=k, seed=seed)
