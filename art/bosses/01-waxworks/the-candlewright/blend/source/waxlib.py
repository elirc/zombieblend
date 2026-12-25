"""Wax helpers for this creature: layered wax paint, flames painted along their own axis, hanging drips."""
from kit import *
import creature as _creature


def _shade(self, P, N, gi, look, field=None):
    """The kit's shade(), but texels that did not land on the sculpt are walked out to it first (they came out as dark specks),
    and faces that bridge a gap between two drips get an even half-shadow."""
    g = self.groups[gi]; k = self.scale; far = None
    if g.mesh is None:
        d = g.sdf(P); i = np.nonzero(np.abs(d) > .004 * k)[0]; P0 = P
        if len(i):
            P, N = P.copy(), N.copy(); q = P[i]
            for _ in range(8): h = grad(g.sdf, q, .012 * k); q = q - h * np.clip(g.sdf(q) / np.maximum((h * h).sum(1), .25), -.12 * k, .12 * k)[:, None]
            P[i] = q; N[i] = unit(grad(g.sdf, q, .015 * k))
        far = step(.07, .12, length(P - P0) / k)
    c = self.measure(P, N, field)
    if far is None: c = {**c, "ao": 1 - (1 - c["ao"]) * .45}                                      # distances to ready meshes are lower bounds, which shades them too dark
    else: c = {n: a.astype(F) for n, a in dict(ao=np.maximum(c["ao"], .22) * (1 - far) + .55 * far, cav=np.minimum(c["cav"], .8) * (1 - far) + .12 * far, edge=c["edge"] * (1 - far)).items()}
    rgb, lit = g.colour(P, N, c); return np.where(lit[:, None] > 0, np.clip(rgb, 0, 1), look(rgb, N, c))


_creature.Piece.shade = _shade


def _crowded(uv, fs, gap=.05, res=220):
    """Faces that lie right beside a face they are not joined to in the same patch (a drip and the cloth it hides): they would share edge texels, so one side has to move out."""
    q = uv[fs]; s = res / max(q.reshape(-1, 2).max(), 1e-6); own = np.full((res + 2, res + 2), -1); near = [set() for _ in fs]; at = {}
    for i, t in enumerate(np.round(q, 4)):
        for c in t: at.setdefault((float(c[0]), float(c[1])), []).append(i)
    for m in at.values():
        for i in m: near[i].update(m)
    for i, t in enumerate(q * s):
        x0, y0 = np.floor(t.min(0)).astype(int); x1, y1 = np.ceil(t.max(0)).astype(int); X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); a, b, c = t; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-6: continue
        w0 = ((b[1] - c[1]) * (X + .5 - c[0]) + (c[0] - b[0]) * (Y + .5 - c[1])) / den; w1 = ((c[1] - a[1]) * (X + .5 - c[0]) + (a[0] - c[0]) * (Y + .5 - c[1])) / den; m = (w0 >= 0) & (w1 >= 0) & (w0 + w1 <= 1) & (X <= res) & (Y <= res); own[Y[m], X[m]] = i
    r = int(np.clip(round(gap * s), 1, 12)); pairs = set()
    for dy, dx in ((0, r), (r, 0), (r, r), (r, -r)):
        A = own[:res + 2 - dy, max(-dx, 0):res + 2 - max(dx, 0)]; B = own[dy:, max(dx, 0):res + 2 - max(-dx, 0)]; m = (A >= 0) & (B >= 0) & (A != B)
        if m.any(): pairs.update(map(tuple, np.unique(np.stack([A[m], B[m]], 1), axis=0)))
    pairs = [(a, b) for a, b in pairs if b not in near[a] and not (near[a] & near[b])]; bad = set()
    while pairs:
        n = np.bincount(np.array(pairs).ravel()); k = int(n.argmax()); bad.add(k); pairs = [p for p in pairs if k not in p]
    return fs[sorted(bad)]

try:                                                                                     # thin drips in front of a big surface: the kit looks for overlapping texture patches on a 48 x 48 grid and misses them
    import geom as _geom
    if not getattr(_geom, "fine", False):
        _of, _ch = _geom.overlap_faces, _geom.charts; _geom.overlap_faces = lambda uv, fs, res=48: _of(uv, fs, 220); _geom.fine = True

        def _split(V, T, limit):
            """The kit's patches, then every piece that overlaps, crowds or is seen edge-on moves to a patch of its own."""
            ch, axes = _ch(V, T, min(limit, 66.0)); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); fn = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
            for _ in range(8):
                uv, _b = _geom.project(V, T, ch); nx = ch.max() + 1; moved = False
                for c in np.unique(ch):
                    fs = np.nonzero(ch == c)[0]
                    if len(fs) < 2: continue
                    ax = np.cross(V[T[fs, 1]] - V[T[fs, 0]], V[T[fs, 2]] - V[T[fs, 0]]).sum(0); ax = ax / max(np.linalg.norm(ax), 1e-12)
                    bad = set(np.concatenate([_of(uv, fs, 220), _crowded(uv, fs), fs[fn[fs] @ ax < .16]]).astype(int).tolist())
                    if not bad or len(bad) == len(fs): continue
                    edge = {}
                    for f in bad:
                        for a, b in ((0, 1), (1, 2), (2, 0)): edge.setdefault(tuple(sorted((int(T[f, a]), int(T[f, b])))), []).append(f)
                    nb = {f: set() for f in bad}
                    for m in edge.values():
                        for f in m: nb[f].update(m)
                    while bad:
                        todo = [bad.pop()]
                        while todo:
                            f = todo.pop(); ch[f] = nx
                            for g in nb[f] & bad: bad.discard(g); todo.append(g)
                        nx += 1
                    moved = True
                if not moved: break
            return ch, axes
        _geom.charts = _split
except ImportError: pass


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
    return z0 - drop * (.5 + .5 * np.cos(w)) ** sharp * (.70 + .30 * np.sin(1.7 * a + seed * 2.3))


def coat(f, edge, t=.15, lip=.12, k=.07, axis=None):
    """A second layer of wax poured over f that ends at edge(P) in a fat rolled lip.  axis: "up" direction and origin when it does not run along z."""
    def g(P):
        h = (P[:, 2] if axis is None else (P - F(axis[0])) @ F(axis[1])) - edge(P); return smax(f(P) - t - lip * np.exp(-(np.clip(h, -.2, 9) / .30) ** 2), -h, k)
    return g


def tube(path, rad, far=1.3):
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
        T.append(tube(path, lambda x, r=r, Lp=Lp, slim=slim: r * (slim + (1.12 - slim) * np.exp(-(x / (.30 * Lp + .15)) ** 2) + .24 * np.exp(-((Lp - x - .06) / .26) ** 2))))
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
