"""Wax helpers for this creature: layered wax paint, flames painted along their own axis, runs, poured coats, hanging drips."""
from kit import *

H_ = lambda h: hexrgb(h)[None]


def waxy(base="#d9c594", deep="#7a4418", light="#f6ebc8", warm=(), soot=.25, under=.55, seed=0, k=2.0):
    """Tallow that is pale where it bulges, amber where it is thick or shaded, with long runs, and lit from inside near flames.
    warm: [(point, radius, strength)] places where the wax glows through."""
    def paint(P, N, c):
        q = P / F(k); col = fillcol(P, base) * (.88 + .22 * fbm(q, 1.1, seed, 3))[:, None]
        r = stretched_(q, 5.0, .45, seed + 3); r2 = stretched_(q, 11.0, .7, seed + 8)
        col = mix(col, H_(light), step(.54, .68, r) * .65); col = mix(col, H_(deep), step(.44, .28, r) * .38); col = mix(col, H_(light), step(.62, .74, r2) * .35)
        col = mix(col, H_(light), .40 * step(.25, .9, N[:, 2])); col = mix(col, H_(deep), under * step(-.05, -.85, N[:, 2]))
        col = mix(col, H_(deep), np.clip(.80 * c["cav"] + .62 * (1 - c["ao"]), 0, .78)); col = mix(col, H_(light), .7 * c["edge"])
        col = mix(col, H_("#2f2218"), step(.62, .78, fbm(q, (1.6, 1.6, .7), seed + 9, 3)) * soot)
        for p, rad, a in warm: col = mix(col, H_("#ffb04a"), np.exp(-(length(P - np.asarray(p, F)) / rad) ** 2) * a)
        return col
    return paint


def stretched_(P, across, along, seed): return fbm(P * np.array([across, across, along], F), 1.0, seed, 2)


def flames(items, n=6):
    """items: [(base, direction, height, radius)] -> mesh and a paint coloured from root to tip, so flames may point any way in the rest pose."""
    m = None; A = []
    for b, d, h, r in items:
        b = np.asarray(b, float); d = unit(np.asarray(d, float)); A.append((b, d, h)); m = mesh.lathe(b - d * .05, b + d * h, [(0, 0), (.12, r * .70), (.34, r), (.64, r * .55), (1, 0)], n) + m

    def paint(P, N, c):
        best = np.full(len(P), 9e9); t = np.zeros(len(P), F)
        for b, d, h in A:
            q = P - F(b); u = q @ F(d); e = length(q - np.clip(u, 0, h)[:, None] * F(d)); w = e < best; best = np.where(w, e, best); t = np.where(w, u / h, t)
        col = mix(fillcol(P, "#fff3a8"), H_("#ffbe1e"), step(.10, .42, t)); return mix(col, H_("#f57a08"), step(.42, .95, t))
    paint.lit = 1.0; return m, paint


def hang(tops, seed=0, bead=1.35, k=.05, taper=.55):
    """Frozen drips: tops = [(point, length, radius)] -> shape."""
    rnd = np.random.default_rng(seed); s = []
    for p, L, r in tops:
        p = np.asarray(p, float); q = p + (rnd.normal() * .04 * L, rnd.normal() * .04 * L, -L); m = p + (q - p) * .72; s += [(p, m, r, r * taper), (m, q, r * taper, r * taper * bead), (q, q + (0, 0, -.02), r * taper * bead, r * taper * bead)]
    return seg_sdf(s, far=1.2, k=k)


def tongues(P, c, z0, drop, n=7, seed=0, sharp=2.6, R=None):
    """Lower edge of a poured coat: z0 with n tongues that run `drop` further down.  c: point the angle is measured round."""
    q = local(P, c, R); a = np.arctan2(q[:, 1], q[:, 0]); w = n * a + 1.1 * np.sin(2 * a + seed) + .7 * np.sin(3 * a + 2.1 * seed) + seed * 1.7
    return z0 - drop * (.5 + .5 * np.cos(w)) ** sharp * (.70 + .30 * np.sin(2 * a + seed * 2.3))


def coat(f, edge, t=.15, lip=.12, k=.07, axis=None):
    """A second layer of wax poured over f that ends at edge(P) in a fat rolled lip.  axis: "up" direction and origin when it does not run along z."""
    def g(P):
        h = (P[:, 2] if axis is None else (P - F(axis[0])) @ F(axis[1])) - edge(P); return smax(f(P) - t - lip * np.exp(-(np.clip(h, -.2, 9) / .30) ** 2), -h, k)
    return g


def runtube(path, rad, far=1.3):
    """Round tube along a polyline whose radius is a smooth function of the distance along it, so no joint shows."""
    A, B = path[:-1].astype(F), path[1:].astype(F); D = B - A; LL = np.maximum((D * D).sum(1), 1e-9); ln = np.sqrt(LL); S0 = np.concatenate([[0], np.cumsum(ln)[:-1]]); lo, hi = path.min(0) - far, path.max(0) + far
    def f(P):
        out = np.maximum(np.maximum(lo - P, P - hi).max(1), 0).astype(F) + F(far * .8); i = np.nonzero(((P > lo) & (P < hi)).all(1))[0]
        for k in range(0, len(i), 60000):
            m = i[k:k + 60000]; q = P[m][:, None, :] - A[None]; t = np.clip((q * D[None]).sum(2) / LL, 0, 1); d = np.sqrt(((q - t[..., None] * D[None]) ** 2).sum(2)); n = d.argmin(1); r = np.arange(len(m)); out[m] = d[r, n] - rad(S0[n] + t[r, n] * ln[n])
        return out
    return f


def runs(f, items, step=.28, hangs=.3, k=.09, off=.25):
    """Smooth, fat runs of wax: items = [(start, length, radius)].  Each follows the surface of f downhill, thins, lets go under an overhang and ends in a drop."""
    T = []
    for n_, (s, L, r) in enumerate(items):
        p = snap(f, s, 0); path = [p]; gone = 0.0; free = False
        while gone < L:
            n = normal(f, p); d = v(0, 0, -1) + n * n[2]; m = float(np.linalg.norm(d)); free = free or n[2] < -.40 or m < .30
            if free and gone > L - hangs: break
            q = p + v(0, 0, -step) if free else snap(f, p + d / m * step, r * off * min((gone + step) / .6, 1)); path.append(q); p = q; gone += step
            if free and gone > hangs + step and len(path) > 2 and L - gone > hangs: gone = L - hangs
        path = np.array(path) if len(path) > 2 else np.array([path[0], path[0] - (0, 0, .1), path[0] - (0, 0, .2)])
        for _ in range(3): path[1:-1] = path[1:-1] * .5 + (path[:-2] + path[2:]) * .25                      # iron out the wobble of the folds below
        path = spline(path, 4); Lp = float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum()); slim = (.70, .62, .76, .66)[n_ % 4]
        T.append(runtube(path, lambda x, r=r, Lp=Lp, slim=slim: r * (slim + (1.12 - slim) * np.exp(-(x / (.30 * Lp + .15)) ** 2) + .24 * np.exp(-((Lp - x - .06) / .26) ** 2))))
    return lambda P: np.minimum.reduce([g(P) for g in T])


def poured(mass, edge, items, t=.13, lip=.07, k=.10, base=None, top=None, hangs=.3):
    """mass with a coat of fresh wax on top (above edge) and runs below it, as ONE surface.  -> shape, mask for blend(old paint, new paint, mask)"""
    c0 = coat(mass, edge, t, lip, .14); rn = runs(mass, items, hangs=hangs); fresh = lambda P: smin(c0(P), rn(P), .24)
    return (lambda P: smin(mass(P), fresh(P), k)), (lambda P, N, c: step(.10, -.06, fresh(P) - mass(P)))


def leathery(base="#4c301d", worn="#8a6140", seed=0, k=2.0, splash=.5, stitch=None):
    """Old apron leather: long creases, rubbed edges, splashes of cold wax."""
    def paint(P, N, c):
        q = P / F(k); col = fillcol(P, base) * (.70 + .60 * fbm(q, 1.2, seed, 3))[:, None]; col = mix(col, H_(worn), step(.56, .74, stretched_(q, 5, .7, seed + 2)) * .35); col = mix(col, H_("#140b06"), step(.62, .80, fbm(q, 1.6, seed + 4, 2)) * .55)
        col = mix(col, H_("#140b06"), .7 * c["cav"]); col = mix(col, H_(worn), .8 * c["edge"]); d, _, cid = cells(q, (5.5, 5.5, 3.2), seed + 6); return mix(col, H_("#dcc793"), step(.24, .19, d / (.45 + .7 * cid)) * (cid > 1 - splash * .6) * .85)
    return paint


def drops(items, pull=None):
    """Runs that hang straight down from a rim: items = [(start, length, radius)].  pull(p, t) -> offset bends them towards a wall."""
    segs = []
    for s, L, r in items:
        ts = np.linspace(0, 1, 7); P = [np.asarray(s, float) + (0, 0, -L * t) + (np.zeros(3) if pull is None else np.asarray(pull(s, t * L), float)) for t in ts]
        rad = lambda t: r * (1 - .45 * min(t / .85, 1) + .36 * float(np.exp(-((t - 1) / .12) ** 2))); segs += [(P[i], P[i + 1], rad(ts[i]), rad(ts[i + 1])) for i in range(6)]
    return seg_sdf(segs, far=1.3, k=0)


def irises(eyes, hot="#fff2a0", mid="#ffb01c", rim="#a83c04", dark="#1a0a04", pupil=.0):
    """Eyes as mesh balls with a bright middle and a dark ring: eyes = [(centre, radius, look direction)] -> mesh, paint."""
    m = sum((mesh.ball(c, r, 10, 7, frame(d)) for c, r, d in eyes), None)

    def paint(P, N, c):
        best = np.full(len(P), 9e9); t = np.zeros(len(P), F)
        for e, r, d in eyes: q = P - F(e); l = length(q); w = l < best; best = np.where(w, l, best); t = np.where(w, np.degrees(np.arccos(np.clip(q @ unit(F(d)) / np.maximum(l, 1e-6), -1, 1))), t)
        col = mix(fillcol(P, hot), H_(mid), step(14, 32, t)); col = mix(col, H_(rim), step(36, 58, t)); return mix(col, H_(dark), step(62, 80, t)) if not pupil else mix(mix(col, H_(dark), step(62, 80, t)), H_(dark), step(pupil + 5, pupil, t))
    paint.lit = 1.0; return m, paint
