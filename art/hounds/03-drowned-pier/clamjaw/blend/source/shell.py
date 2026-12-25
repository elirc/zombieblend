"""The two valves of a giant clam as a muzzle: ribbed fans that grow from one hinge line and meet in a deep zigzag."""
from kit import *
from mesh import Mesh

hx = lambda h: hexrgb(h)[None]
H0 = np.array([0, 1.06, 1.76])                                                           # middle of the hinge
STEP = 14.0                                                                              # degrees from a ridge to the next valley
TILT = dict(up=7.0, low=-7.0)                                                            # the mouth stands ajar at rest


def outline(ph):
    s, c = math.sin(math.radians(ph)), math.cos(math.radians(ph)); return np.array([1.63 * math.copysign(abs(s) ** .72, s), 2.72 * abs(c) ** .58 if c > 0 else -.8 * abs(c)])


def fold(ph): f = math.cos(math.pi * ph / STEP); return math.copysign(abs(f) ** .85, f)


PROF = dict(up=[(0, .20), (.22, .60), (.48, .78), (.76, .60), (1, .09)], low=[(0, -.18), (.22, -.50), (.48, -.62), (.76, -.48), (1, -.03)])


def at(which, ph, u, off=0.0, amp=.30):
    """A point of a valve: ph degrees round the fan (0 = the nose), u 0..1 from hinge to lip.  off: studs further into the mouth."""
    L = outline(ph); f = fold(ph); w = u ** 1.5; x = .62 * math.sin(math.radians(ph)) * (1 - u) + L[0] * u * (1 + .03 * f * w); y = L[1] * u * (1 + .045 * f * w); amp = amp * (1 - .45 * math.exp(-(ph / 8) ** 2)) if which == "up" else amp; z = np.interp(u, *zip(*PROF[which])) + amp * f * w;  s = 1 if which == "up" else -1
    return tilt(which, np.array([x, y, z - s * off]) + H0)


def tilt(which, p, back=False):
    R = rot(TILT[which] * (-1 if back else 1), 0, 0).astype(float); return (np.asarray(p, float) - H0) @ R.T + H0


def valve(which, coarse, fine, inner=.55, thick=.19, chip=None):
    """The shell itself: ribs with rounded crests at the lip (rows `fine`), simple folds towards the hinge (rows `coarse`) and on the inside, where nobody looks closely.  chip(ph) -> 0..1: how much of the edge has broken away there."""
    n = 14; F3 = np.linspace(-98, 98, 3 * n + 1); F1 = F3[::3]; h = thick / 2; cut = lambda p, u: u * (1 - (chip(p) if chip else 0) * u ** 4); V, R, T = [], [], []

    def row(ps, u, off): R.append(list(range(len(V), len(V) + len(ps)))); V.extend(at(which, p, cut(p, u), off) for p in ps)
    for u in coarse: row(F1, u, -h)
    for u in fine: row(F3, u, -h * (.75 if u == 1 else 1))
    row(F3, 1, h * .75); row(F1, inner, h); row(F1, coarse[0], h)
    dist = lambda a, b: np.linalg.norm(V[a] - V[b])
    for a, b in zip(R, R[1:] + R[:1]):                                                   # once round the cross-section: outside, lip, inside, hinge
        if len(a) == len(b):
            for k in range(len(a) - 1): p, q, r, s = a[k], a[k + 1], b[k + 1], b[k]; T += [(p, q, r), (p, r, s)] if dist(p, r) <= dist(q, s) else [(p, q, s), (q, r, s)]
        else:
            f, c, turn = (a, b, True) if len(a) > len(b) else (b, a, False)
            for k in range(n): t = [(c[k], f[3 * k + 1], f[3 * k]), (c[k], f[3 * k + 2], f[3 * k + 1]), (c[k], c[k + 1], f[3 * k + 2]), (c[k + 1], f[3 * k + 3], f[3 * k + 2])]; T += [q[::-1] for q in t] if turn else t
    for e, turn in ((0, True), (-1, False)):                                             # the two ends beside the hinge
        o, q = [r[e] for r in R[:-3]], [R[-1][e], R[-2][e], R[-3][e]]; uo, ui = [*coarse, *fine], [coarse[0], inner, 1]; x = y = 0; t = []
        while x < len(o) - 1 or y < 2:
            if y == 2 or (x < len(o) - 1 and uo[x + 1] <= ui[y + 1]): t.append((o[x], q[y], o[x + 1])); x += 1
            else: t.append((o[x], q[y], q[y + 1])); y += 1
        T += [k[::-1] for k in t] if turn else t
    return Mesh(V, T)


def crater(c, n, r, h, k=7, seed=0):
    """A large barnacle: an uneven, leaning cone with a deep mouth."""
    g = np.random.default_rng(seed); M = frame(unit(np.asarray(n, F)), (.2, 1, .3)); c = np.asarray(c, float); lean = g.uniform(-.16, .16, 2) * h; w = g.uniform(.84, 1.14, k); a = 2 * np.pi * (np.arange(k) + g.uniform(-.16, .16, k)) / k + seed; top = g.uniform(.86, 1.10, k)
    ring = lambda z, q, u: [c + M @ np.array([q * r * (1 + (w[i] - 1) * u) * math.cos(a[i]) + lean[0] * z, q * r * (1 + (w[i] - 1) * u) * math.sin(a[i]) + lean[1] * z, z * h * (top[i] if z > .5 else 1)]) for i in range(k)]
    return mesh.loft([ring(-.35, 1.16, 1), ring(.42, .72, 1), ring(1, .42, .8), ring(.95, .28, .8), ring(.35, .15, 0)])


def frill(which, step=8.0, u0=.70, u1=.95, seed=0):
    """The mantle: a wavy lip of flesh just inside the edge, flat against the shell and swollen towards the mouth."""
    ph = np.arange(-91, 91.1, step); n = len(ph); s = 1 if which == "up" else -1; rows = [[at(which, p, u0, .12) for p in ph], [at(which, p, (u0 + u1) / 2, .32 + .08 * math.sin(p * .55 + seed)) for p in ph], [at(which, p, u1 + .02 * math.sin(p * .8 + seed), .20 + .06 * math.sin(p * .55 + 2 + seed)) for p in ph], [at(which, p, u1 - .03, .06) for p in ph]]; T = []
    for a in range(4):
        for k in range(n - 1): p, q, r, z = a * n + k, a * n + k + 1, ((a + 1) % 4) * n + k + 1, ((a + 1) % 4) * n + k; T += [(p, q, r), (p, r, z)]
    return Mesh(np.concatenate(rows), T + [(3 * n, 2 * n, n), (3 * n, n, 0), (n - 1, 2 * n - 1, 3 * n - 1), (n - 1, 3 * n - 1, 4 * n - 1)])


def polar_of(P, which):
    """Points -> (degrees round the fan, 0..1 from hinge to lip, height over the hinge)"""
    q = tilt(which, P, True) - H0; best = None; ph = np.linspace(-98, 98, 99); L = np.array([outline(p) for p in ph]); hx_ = .62 * np.sin(np.radians(ph)); d = None
    a = L[None] - np.stack([hx_, hx_ * 0], 1)[None]; r = np.stack([q[:, 0][:, None] - hx_[None], q[:, 1][:, None] + 0 * hx_[None]], 2); u = np.clip((r * a).sum(2) / (a * a).sum(2), .02, 1.15); e = ((r - u[..., None] * a) ** 2).sum(2) / u ** 1.2; i = e.argmin(1); j = np.arange(len(P)); return ph[i], u[j, i], q[:, 2]


def shell_paint(which, chalk="#cdb8a0", coral="#b0553f", plum="#5a2f3c", weed="#3d4524", pearl="#d9cbd6", rose="#b98a9c", deep="#1c2440", seed=0):
    """Outside: chalky ribs banded in coral and plum, green in the grooves.  Inside: mother-of-pearl that darkens towards the hinge."""
    s = 1 if which == "up" else -1; R = rot(TILT[which], 0, 0)

    def paint(P, N, c):
        ph, u, z = polar_of(P.astype(float), which); f = np.cos(np.pi * ph / STEP); out = (N @ R)[:, 2] * s; wob = .05 * (fbm(P, 2.4, seed, 2) - .5) + .012 * f; band = noise(np.stack([(u + wob) * 9.0, u * 0 + seed, u * 0], 1).astype(F), 1.0, 5); fine = np.sin((u + wob) * 95)
        col = mix(fillcol(P, chalk), hx(coral), step(.42, .60, band) * .85); col = mix(col, hx(plum), step(.66, .78, band) * .75); col = mix(col, hx("#eadfc6"), step(.45, .95, f) * .42); col = col * (1 + .10 * fine)[:, None]; col = mix(col, hx("#3a2a28"), step(-.45, -.98, f) * step(.1, .5, u) * .65)
        col = mix(col, hx(weed), step(.52, .70, fbm(P, 1.7, seed + 3, 3) + .18 * step(-.2, -1, f) - .25 * step(.6, 1, u)) * .75); col = mix(col, hx("#efe3c8"), step(.90, .97, u) * .7); col = col * (.80 + .40 * fbm(P, 3.5, seed + 7, 2))[:, None]
        inn = mix(fillcol(P, pearl), hx(rose), step(.35, .65, noise(np.stack([u * 7, ph * .03, u * 0], 1).astype(F), 1.0, seed + 9)) * .7); inn = mix(inn, hx("#8fb4e0"), step(.55, .75, noise(np.stack([u * 5 + 3, ph * .05, u * 0], 1).astype(F), 1.0, seed + 12)) * .5); inn = mix(inn, hx(deep), step(.72, .25, u) * .92)
        col = mix(col, inn, step(.08, -.12, out)); return mix(mix(col, hx("#1d1616"), .55 * c["cav"]), hx("#f6ecd6"), .5 * c["edge"])
    return paint


def mantle_paint(seed=0):
    """Cold blue flesh with a row of bright eye-spots, as scallops have."""
    def paint(P, N, c): n = fbm(P, 2.6, seed, 2); d, _, cid = cells(P, 3.4, seed + 3, .7); col = mix(fillcol(P, "#143fae"), hx("#3f9bff"), step(.36, .56, n)); col = mix(col, hx("#0f2f86"), step(.30, .26, d) * .8); return mix(col, hx("#e4f1ff"), step(.20, .13, d))
    paint.lit = 1.0; return paint
