"""Forms and paints of Isinglass: one long tapering sturgeon body cut into five sections, copper shields, stiff fins and the tail blade.  Blender axes, studs."""
from pierwork import *

# the body from snout to tail: y, height of the middle, half width, height above and below the middle
TAB = [(10.98, 2.70, .30, .07, .09), (10.50, 2.44, .98, .16, .16), (9.70, 2.12, 1.16, .24, .22), (8.80, 1.96, .94, .38, .32), (8.00, 2.00, 1.04, .62, .54), (6.80, 2.24, 1.46, .98, .92), (5.60, 2.50, 1.66, 1.24, 1.18), (4.00, 2.82, 1.84, 1.46, 1.40), (2.20, 3.12, 1.92, 1.60, 1.56), (.40, 3.44, 1.86, 1.68, 1.62), (-1.60, 3.84, 1.70, 1.66, 1.60), (-3.40, 4.30, 1.46, 1.50, 1.42), (-5.00, 4.84, 1.14, 1.26, 1.16), (-6.50, 5.56, .82, 1.00, .94), (-7.60, 6.28, .60, .82, .80), (-8.40, 6.95, .42, .60, .60)]
_Y = [q[0] for q in TAB][::-1]; _C = [[q[k] for q in TAB][::-1] for k in range(1, 5)]
mid, wide, up_, down_ = ((lambda y, k=k: smooth_interp(np.asarray(y, F), _Y, _C[k])) for k in range(4))
at_ = lambda f, y: float(np.ravel(f(np.array([y], F)))[0])
top = lambda y: A(0, y, at_(mid, y) + at_(up_, y))
CUTS = dict(Head=5.60, Front=2.20, Rear=-1.60, Stalk=-5.00, Blade=-7.55)                   # where the sections bend
joint = lambda n: A(0, CUTS[n], at_(mid, CUTS[n]))

_FACES = [(47.5, .737), (-25, .866), (-90, .819)]


def trunk_(P):
    """The whole body, five-sided like a sturgeon: a ridge on the back, one along each flank, two under the belly."""
    y = P[:, 1]; w, c = wide(y), mid(y); dz = P[:, 2] - c; h = np.where(dz > 0, up_(y), down_(y)); q = np.stack([np.abs(P[:, 0]) / w, dz / h], 1); r = np.sqrt((q * q).sum(1)); p = np.max([(q[:, 0] * cs(np.radians(a)) + q[:, 1] * sn(np.radians(a))) / k for a, k in _FACES], 0); e = np.maximum(P[:, 1] - 10.98, -8.6 - P[:, 1])
    return np.maximum((.56 * r / .95 + .44 * p - 1) * np.minimum(w, h) * .92, e).astype(F)


def section(f, front, back):
    """The part of f between two bends.  Past each bend it goes on as a ball that lies just under the skin of its neighbour, so nothing opens when the body bends."""
    def g(P):
        slab = np.full(len(P), -9.0, F)
        if front: slab = np.maximum(slab, P[:, 1] - F(CUTS[front]))
        if back: slab = np.maximum(slab, F(CUTS[back]) - P[:, 1])
        d0 = f(P); d = smax(d0, slab, .03)
        for n in (front, back):
            if n: j = joint(n); w = at_(wide, j[1]); d = np.minimum(d, np.maximum(d0 + F(.07), ellipsoid(P, j, (w * 1.02, w * .98, at_(up_, j[1]) * 1.05))))
        return d
    return g


# ---------------------------------------------------------------- copper shields
def shield(p, d, n, L, w, h, hook=.10, six=True):
    """One bony plate, sheathed in copper: kite-shaped foot, a ridge that climbs backwards to a hooked point.  p: middle of its foot, d: which way it points (backwards), n: up from the skin."""
    p, n = np.asarray(p, float), nrm(n); d = nrm(np.asarray(d, float) - n * (np.asarray(d, float) @ n)); s = np.cross(d, n); K = ((-.52, 0, .10), (-.18, .5, .10), (.26, .42, .12), (.50, 0, .46), (.26, -.42, .12), (-.18, -.5, .10)) if six else ((-.52, 0, .10), (0, .5, .14), (.50, 0, .46), (0, -.5, .14))
    low = [p - n * .14 + d * u * L + s * v_ * w for u, v_, _ in K]; mid_ = [p + n * max(z * h, .05) + d * u * L * .86 + s * v_ * w * .80 for u, v_, z in K]; return M.loft([low, mid_, [p + d * L * (.52 + hook) + n * h]])


def copper(p, d, n, L, w, seed=0, k=1.0):
    """Old copper sheathing: pale and dark green rust in growth lines, brown metal worn bare on ridge and rim, white salt in the hollows."""
    p = np.asarray(p, F); n_ = np.asarray(nrm(n), F); d_ = np.asarray(nrm(np.asarray(d, float) - np.asarray(n_, float) * (np.asarray(d, float) @ np.asarray(n_, float))), F); s_ = np.cross(d_, n_)

    def paint(P, N, c):
        q = P - p; a, b, z = q @ d_ / F(L), q @ s_ / F(w), q @ n_; r = np.sqrt((a - .42) ** 2 + (b * .9) ** 2); an = np.arctan2(b, .42 - a); g = .5 + .5 * np.sin(r * 34 + 1.6 * noise(P, 2.2, seed)); rad = .5 + .5 * np.sin(an * 13 + seed); m = fbm(P, 1.5, seed + 3, 3)
        col = mix(H("#38604f"), H("#6f9d86"), step(.25, .72, m + .22 * g - .10 * rad)); col = mix(col, H("#a6c3a8"), step(.60, .80, fbm(P, 2.6, seed + 5, 3) + .12 * rad) * .65); col = mix(col, H("#1c2c27"), step(.80, .98, 1 - g) * .45)
        bare = step(.52, .66, .55 * step(.16, .02, np.abs(b)) + .30 * c["edge"] + .38 * fbm(P, 2.0, seed + 8, 3) + .22 * step(.40, .5, np.abs(b) + .5 * np.abs(a))); metal = mix(H("#5b3420"), H("#c07d47"), step(.3, .8, .5 * c["edge"] + .6 * stretched(P, d, 5, .7, seed, 2))); col = mix(col, metal, bare * .92)
        run = stretched(P, (0, 0, 1), 5, .5, seed + 2, 2); col = mix(col, H("#3a2a1e"), step(.58, .78, run) * .40 * step(.35, -.05, z)); return np.clip(mix(mix(col, H("#121512"), .65 * c["cav"]), H("#d8dcb4"), .30 * c["edge"]), 0, 1).astype(F)
    return paint


# ---------------------------------------------------------------- skin
def hide(back="#3a3b40", flank="#6e6253", belly="#c5b592", seed=0, weed=.5):
    """Leathery sturgeon skin: dark back, muddy flanks, pale belly, thousands of little bony stars, salt and weed."""
    def paint(P, N, c):
        y = P[:, 1]; dz = P[:, 2] - mid(y); t = np.where(dz > 0, dz / up_(y), dz / down_(y)); n1 = fbm(P, .75, seed, 3); t = t + .55 * (n1 - .5) + .10 * np.sin(y * 2.3 + 4 * n1); col = mix(H(belly), H(flank), step(-.62, -.10, t)); col = mix(col, H(back), step(.02, .52, t)); col = col * (.78 + .44 * fbm(P, 2.4, seed + 2, 3))[:, None]
        d, gap, cid = cells(P, (3.4, 2.8, 3.4), seed + 4); star = step(.24, .10, d) * step(.32, .55, cid); col = mix(col, np.minimum(col * 1.45 + .03, 1), star * .60); col = mix(col, col * .55, step(.36, .27, d) * step(.24, .30, d) * step(.32, .55, cid) * .35); d2, g2, id2 = cells(P, 1.15, seed + 9); col = mix(col, col * .68, step(.34, .22, d2 + .10 * n1) * step(.45, .6, id2) * .75)
        fold = np.abs(np.sin(y * 4.4 + 2.5 * fbm(P, .9, seed + 6, 2))); col = mix(col, col * .6, step(.16, .02, fold) * .55 * step(.35, -.35, t)); cut = np.min([np.abs(y - F(q)) for q in CUTS.values()], 0); col = mix(col, col * .45, step(.24, .03, cut + .10 * (n1 - .5))); run = stretched(P, (0, 0, 1), 3.4, .35, seed + 3, 2); col = mix(col, H("#a9a48f"), step(.62, .80, run) * .30 * step(-.2, .3, t)); col = mix(col, H("#3c4224"), step(.55, .74, fbm(P, 1.05, seed + 7, 3) + .25 * c["cav"]) * weed)
        return np.clip(mix(mix(col, H("#121214"), .62 * c["cav"]), np.minimum(col * 1.4 + .06, 1), .40 * c["edge"]), 0, 1).astype(F)
    return paint


def rays(root, axis, across, n, span, ray="#4a3a2e", web="#bd8a4a", dark="#241c1a", seed=0, reach=3.0, blotch=.5, rim_=.22):
    """Stiff fin: hard rays that spread out from root, amber skin like old isinglass between them, split and stained towards the rim."""
    o, a_, b_ = np.asarray(root, F), np.asarray(nrm(axis), F), np.asarray(nrm(across), F)

    def paint(P, N, c):
        q = P - o; u, w = q @ a_, q @ b_; r = np.sqrt(u * u + w * w); an = np.degrees(np.arctan2(w, u)) / span * n; f = np.abs(an - np.round(an)) * 2; t = np.clip(r / reach, 0, 1); col = mix(H(web), H(web) * .55, step(.2, 1.0, t + .4 * (fbm(P, 1.2, seed, 3) - .5))); band = .5 + .5 * np.sin(r * 5.5 + 3 * noise(P, 1.1, seed + 3)); col = col * (.80 + .30 * band)[:, None]
        col = mix(col, H(ray), step(.62, .34, f)); seg = step(.86, .98, np.sin(r * 17 + np.round(an) * 1.7)); col = mix(col, H(dark), seg * step(.5, .3, f) * .55); col = mix(col, H(dark), step(.50, .62, f) * step(.78, .62, f) * .8); col = mix(col, H(dark), step(.55, .74, fbm(P, 1.0, seed + 5, 3)) * blotch); col = mix(col, H("#40472a"), step(.60, .76, fbm(P, 1.3, seed + 6, 3)) * .45)
        return np.clip(mix(mix(col, H("#131010"), .6 * c["cav"]), H("#d8b878"), rim_ * c["edge"]), 0, 1).astype(F)
    return paint


# ---------------------------------------------------------------- the tail blade
SPINE = [A(0, -7.05, 5.85), A(0, -8.10, 6.75), A(0, -9.05, 8.05), A(0, -9.72, 9.55), A(0, -10.12, 10.95), A(0, -10.62, 12.04)]
CHORD = [(.78, .85, .56), (1.02, 1.30, .40), (.90, 1.18, .30), (.62, .82, .23), (.34, .42, .16), (.02, .03, .03)]      # in front of and behind the spine, half thickness


def blade():
    """Upper lobe of the tail: a scythe that sweeps up and back, thick at the front edge and thin behind."""
    P = spline(SPINE, 2); n = len(P); R = []; T = np.gradient(np.array(P, float), axis=0); at = np.linspace(0, len(SPINE) - 1, n); C = np.array([[np.interp(x, range(len(SPINE)), [q[k] for q in CHORD]) for k in range(3)] for x in at])
    for i, (p, t, (f, b, h)) in enumerate(zip(P, T, C)):
        t = nrm(t); s = A(0, -t[2], t[1]) * -1; s = s if s[1] > 0 else -s; b *= 1 + .16 * (i % 2) * (i < n - 2)
        R.append([p + s * f + A(.05, 0, 0), p + s * f * .35 + A(h, 0, 0), p - s * b * .35 + A(h * .55, 0, 0), p - s * b + A(.045, 0, 0), p - s * b + A(-.045, 0, 0), p - s * b * .35 + A(-h * .55, 0, 0), p + s * f * .35 + A(-h, 0, 0), p + s * f + A(-.05, 0, 0)])
    return M.loft(R)


def blade_edge(k):
    """Point and directions on the front edge of the blade, k = 0 at the stalk .. 1 at the tip.  -> point, along, outwards"""
    P = np.array(spline(SPINE, 6), float); T = np.gradient(P, axis=0); x = k * (len(P) - 1); i = int(min(x, len(P) - 2)); p = P[i] + (P[i + 1] - P[i]) * (x - i); t = nrm(T[i]); s = A(0, -t[2], t[1]) * -1; s = s if s[1] > 0 else -s; f = np.interp(k * (len(SPINE) - 1), range(len(SPINE)), [q[0] for q in CHORD]); return p + s * f, t, s
