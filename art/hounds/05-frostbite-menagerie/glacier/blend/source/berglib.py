"""The iceberg Glacier is made of: cliff blocks, the keel, and the paint that turns from snow at the top to old black ice at the point.  Blender axes, studs."""
from kit import *
from icelib import hx, E, nrm, stretched, slab, poly

TOP, WATER = 8.30, 5.55                                       # height of the flat back, and of the old waterline


def crack_y(x, z):
    """Where the berg has split: a zigzag across the back and down both flanks."""
    zig = np.interp(z, [4.4, 5.2, 5.9, 6.7, 7.5, 8.4], [-.62, -.98, -.55, -1.02, -.62, -.92]); return zig + np.interp(x, [-2.3, -1.2, -.2, .7, 1.5, 2.3], [.18, -.20, .26, -.16, .22, -.10])


def gap(z): return np.interp(z, [4.4, 5.3, 6.0, 7.0, 7.7, 8.4], [-.30, -.12, .16, .26, .38, .52])


PLAN = dict(front=[(2.02, .4), (1.92, 2.0), (2.02, 3.5), (1.72, 4.50), (.60, 4.82), (-.62, 4.75), (-1.76, 4.42), (-2.00, 3.2), (-1.92, 1.7), (-2.04, .3)], rear=[(1.98, -2.0), (1.90, -3.6), (1.66, -5.05), (.5, -5.28), (-.62, -5.22), (-1.70, -4.98), (-1.96, -3.5), (-1.92, -2.0)])


def block(front):
    """The heart of one half of the berg.  The columns stand round it; its inner side is the zigzag of the crack."""
    s = 1 if front else -1; X = [-1.0, -.52, -.02, .46, 1.0]; R = []
    for z, k in ((4.62, .62), (5.35, .86), (7.75, .93), (TOP - .06, .88)):
        e = [(x * 2.02 * k, crack_y(x * 2.02, z) + s * gap(z) / 2, z) for x in X]; m = 1.6 if front else -2.9; R.append(e + [(x * k, m + (y - m) * (.5 + .5 * k), z) for x, y in PLAN["front" if front else "rear"]])
    return mesh.loft(R)


def column(x, y, face, w, d, zt, zb, seed, lean=.5, top=1.0):
    """One pillar of a cliff: flat on top, split off its neighbours, broken to a slanting point below.  face: compass angle its outside looks (0 = forward, 90 = to its right).  lean: how far the point is drawn in under the belly."""
    g = np.random.default_rng(seed); a = math.radians(face); n = np.array([math.sin(a), math.cos(a)]); t = np.array([n[1], -n[0]]); j = lambda q=.12: g.uniform(1 - q, 1 + q); o = np.array([x, y]); k = g.uniform(-.22, .22)
    sec = [(-.50 * j(), -1.0), (-.50 * j(), .30 * j()), (k - .20, 1.0 * j()), (k + .22, .80 * j()), (.50 * j(), .10 * j()), (.50 * j(), -1.0)]; H = zt - zb; R = []; tip = g.uniform(-.30, .30); lv = g.uniform(.20, .40); off = g.uniform(-.09, .09); slope = g.uniform(-.09, .09)
    for i, (u, sw, sd, inn) in enumerate(((0, .92 * top, .80 * top, .0), (.05, 1.0, 1.03, .0), (lv, 1.02, 1.08, .0), (lv + .045, .94, .80, .0), (.60 * j(.08), .98, .92, .12), (.76, .80, .84, .48), (.92, .42, .54, .82))):
        c = o - n * d * lean * inn + t * w * (tip * u ** 2 + (off if i in (3, 4) else 0)); R.append([(*(c + t * p * w * sw + n * q * d * sd), zt - u * H + (0 if i < 2 else g.uniform(-.035, .035) * H) + (slope * H * p * 2 if i in (2, 3) else 0)) for p, q in sec])
    e = o - n * d * lean * 1.1 + t * w * tip * 1.2; return mesh.loft(R + [[(*e, zb)]])


# (x, y, face, width, depth, top, point, seed, lean).  The four cliffs beside the crack can be shot off.
FRONT = [(1.72, 3.85, 72, 1.75, .56, TOP, 4.62, 1, .7), (1.80, 2.25, 92, 1.75, .52, TOP - .02, 4.25, 2, .8), (-1.76, 3.55, -76, 2.05, .56, TOP - .01, 4.42, 4, .7), (1.05, 4.55, 22, 1.55, .52, TOP - .02, 4.80, 5, .5), (-1.02, 4.48, -18, 1.60, .55, TOP - .03, 4.62, 6, .5), (.02, 4.70, 2, 1.15, .66, TOP - .01, 6.95, 7, .3)]
REAR = [(1.68, -4.15, 100, 1.90, .55, TOP - .02, 4.45, 11, .7), (-1.72, -3.95, -98, 2.1, .54, TOP - .02, 4.35, 13, .7), (.98, -5.02, 165, 1.60, .50, TOP - .01, 4.70, 14, .5), (-.88, -5.00, 192, 1.75, .52, TOP - .03, 4.95, 15, .5)]
CLIFFS = dict(RightCliff=("Chest", [(1.90, .52, 86, 1.75, .62, TOP - .03, 3.20, 21, 1.0)]), LeftCliff=("Chest", [(-1.88, 1.70, -88, 1.80, .60, TOP - .02, 3.80, 22, .9), (-1.94, .16, -94, 1.10, .56, TOP - .05, 3.35, 23, 1.0)]), RightQuarter=("Hips", [(1.90, -2.42, 94, 1.90, .60, TOP - .02, 3.62, 24, .9)]), LeftQuarter=("Hips", [(-1.92, -2.22, -90, 1.62, .60, TOP - .03, 3.70, 25, .9)]))


def cap(front):
    """Snow packed hard on the flat top; it overhangs here and there and has broken away elsewhere."""
    g = np.random.default_rng(31 if front else 32); s = 1 if front else -1; X = [-.96, -.5, 0, .46, .97]; e = [(x * 2.05, crack_y(x * 2.05, TOP) + s * (gap(TOP) / 2 + .04)) for x in X]; P = [(x * g.uniform(1.00, 1.17), y * g.uniform(.985, 1.05)) for x, y in PLAN["front" if front else "rear"]]; m = np.mean(e + P, 0); ring = lambda k, z, q: [(*(m + (np.array(p) - m) * (k + g.uniform(-q, q) * (i > 4))), z + g.uniform(-.03, .03)) for i, p in enumerate(e + P)]
    return mesh.loft([ring(.93, TOP - .30, .02), ring(1.02, TOP - .16, .02), ring(1.0, TOP + .01, .0), [(*q[:2], TOP + .12) for q in ring(.955, TOP, .0)]])


def core():
    """Violet ice deep inside the crack: the dark bed, and the crystals that lean out of it on both flanks and on top."""
    X = [-1.0, -.52, -.02, .46, 1.0]; bed = mesh.loft([[(x * w, crack_y(x * w, z) + t, z) for x in X] + [(x * w, crack_y(x * w, z) - t, z) for x in X[::-1]] for z, w, t in ((4.72, 1.40, .40), (5.45, 1.60, .50), (6.60, 1.62, .52), (7.40, 1.55, .46))]); m = None
    for s in (-1, 1):
        g = np.random.default_rng(7 + s)
        for i, z0 in enumerate((4.98, 5.38, 5.82, 6.28, 6.72, 7.10)): p = v(s * 1.28, crack_y(s * 1.9, z0) + (.17 if i % 2 else -.17), z0); m = mesh.shard(p, p + v(s * g.uniform(.62, .92), g.uniform(-.12, .12), g.uniform(.30, .85)), g.uniform(.31, .40), 5, 70 + i + 10 * s) + m
    for i, (x, dx, h) in enumerate(((-.95, -.22, .78), (-.25, .10, .92), (.42, -.12, .72), (1.05, .20, .84))): p = v(x, crack_y(x, 7.3), 7.10); m += mesh.shard(p, p + v(dx, .06, h), .32, 5, 80 + i)
    return bed, m


def keel():
    """The point below the waterline: splinters of old ice that all run down to one spike at knee height."""
    q = [(5.20, 1.58, 2.45, -2.75), (4.40, 1.46, 2.25, -2.55), (3.62, 1.10, 1.45, -1.80), (3.40, .92, 1.15, -1.60), (2.72, .56, .62, -.86)]; R = []
    for i, (z, w, y1, y0) in enumerate(q):
        g = np.random.default_rng(50 + i); a = [(.05, 1.0), (.70, .62), (1.0, -.05), (.62, -.74), (-.10, -1.0), (-.80, -.52), (-1.0, .10), (-.58, .72)]; m, h = (y1 + y0) / 2, (y1 - y0) / 2; R.append([(x * w * g.uniform(.86, 1.10), m + y * h * g.uniform(.92, 1.06), z + g.uniform(-.14, .14) * (i > 0)) for x, y in a])
    out = mesh.loft(R + [[(.05, -.02, 1.66)]])
    for i, (a, b, r) in enumerate((((.45, 1.85, 4.75), (.30, 1.35, 2.86), .60), ((-.62, 1.30, 4.75), (-.46, .72, 2.42), .60), ((.66, -1.35, 4.75), (.42, -1.02, 2.52), .60), ((-.50, -2.05, 4.8), (-.30, -1.75, 3.00), .60), ((.10, 2.35, 4.8), (.02, 2.08, 3.72), .46), ((.94, .20, 4.7), (.78, .05, 2.84), .50), ((-.98, -.45, 4.7), (-.80, -.52, 2.98), .50), ((.30, -2.45, 4.9), (.24, -2.36, 3.78), .44))): out += mesh.shard(a, b, r, 5, 60 + i)
    return out


def flight(pts, w, d, seed=0, n=6):
    """A frozen fall of water: faceted, flat, thinner towards the end.  pts: path, w and d: half width and half depth at each point (one fewer than pts: the last one is the tip)."""
    P = [E(p) for p in pts]; R = []; g = np.random.default_rng(seed)
    for i in range(len(P) - 1):
        t = nrm(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); o = nrm(np.cross(t, (1, 0, 0))); s = np.cross(o, t); R.append([P[i] + s * math.cos(a) * w[i] * g.uniform(.86, 1.14) + o * math.sin(a) * d[i] * g.uniform(.8, 1.2) for a in np.arange(n) / n * 2 * math.pi + .3])
    return mesh.loft(R + [[P[-1]]])


def wagon_wheel(c, axis, r, seed=0):
    """Wheel of one of the show's wagons.  -> iron (tyre, hub band), wood (rim, spokes, hub).  One spoke is gone."""
    A = nrm(axis); M = E(frame(A)); c = E(c); at = lambda a, q, h=0: c + M @ (q * math.cos(a), q * math.sin(a), h); n = 14; sec = lambda hw, r0, r1: [(r0, -hw), (r1, -hw), (r1, hw), (r0, hw)]

    def hoop(hw, r0, r1):
        V = np.array([at(2 * math.pi * i / n, q, h) for i in range(n) for q, h in sec(hw, r0, r1)]); T = []
        for i in range(n):
            for k in range(4): a, b, d, e = i * 4 + k, i * 4 + (k + 1) % 4, ((i + 1) % n) * 4 + (k + 1) % 4, ((i + 1) % n) * 4 + k; T += [(a, b, d), (a, d, e)]
        return mesh.Mesh(V, T)
    iron = hoop(.155, r * .93, r) + mesh.rod(c - A * .27, c + A * .27, r * .155, n=6); wood = hoop(.115, r * .78, r * .945) + mesh.lathe(c - A * .21, c + A * .21, [(0, r * .17), (.5, r * .23), (1, r * .17)], 7)
    for i in range(8):
        a = 2 * math.pi * i / 8 + .2
        if i != 2: wood += mesh.rod(at(a, r * .10), at(a, r * .82), .082, .064, 4)
        else: wood += mesh.shard(at(a, r * .10), at(a + .10, r * .46), .075, 4, 3)
    return iron, wood


def berg_ice(inner=None, seed=0, z0=0.0, squeeze=1.0, snowy=1.0, strata=1.0, violet=None, shift=0.0, lines=1.0, cell=.85, lit=(.25, .72, .30)):
    """Tabular ice from the top down: wind-packed snow, chalky firn, blue layers, the polished waterline, deep blue, and nearly black at the point.
    inner(P): distance to the dark body frozen inside.  z0, squeeze: maps a small piece on to the heights of the whole berg.  violet(P) -> 0..1 where light leaks through.  shift: how far this pillar has slipped, so its layers no longer meet the next one's.  lit: the facets that look this way are pale, the others deep blue."""
    lit = nrm(lit).astype(F)

    def paint(P, N, c):
        z = (P[:, 2] - z0) * squeeze; wob = (fbm(P, .55, seed + 1, 2) - .5) * .9; h = z + wob * .7 + shift; f = noise(N * 2.7 + 4, 1.0, seed + 2); fc = np.clip(.52 + .62 * (N * np.array([0, 1, 1], F) @ lit) + .22 * np.abs(N[:, 0]) + .5 * (f - .5), 0, 1.15)
        col = mix(fillcol(P, "#0d1838"), hx("#143c6e"), step(2.4, 3.6, h)); col = mix(col, hx("#22669f"), step(3.7, 5.1, h)); col = mix(col, hx("#4f9bca"), step(5.45, 5.75, h + .15 * (f - .5))); col = mix(col, hx("#7fb9da"), step(5.9, 7.0, h)); col = mix(col, hx("#aed2e6"), step(6.9, 7.9, h))
        col = mix(col * np.array([.50, .62, .80], F), col * 1.10 + F(.045), fc)
        t = z + shift * 1.6 + .10 * P[:, 1] * np.where(P[:, 1] > -.7, 1, -1.3) + .22 * (fbm(P, .8, seed + 5, 2) - .5); b = (t * 1.55) % 1; k = noise(np.stack([np.floor(t * 1.55) * 3.7, P[:, 0] * .3, P[:, 1] * .3], 1).astype(F), 1.0, seed + 6); air = step(4.6, 5.3, z)
        col = mix(col, hx("#1d649e"), step(.11, .03, np.abs(b - .5)) * step(.45, .62, k) * .70 * strata * air); col = mix(col, hx("#f1f8fc"), step(.07, .03, np.abs(b - .22)) * step(.46, .64, k) * .55 * strata); col = mix(col, hx("#4d5270"), step(.040, .015, np.abs(b - .78)) * step(.62, .72, k) * .75 * strata * air)            # blue refrozen layers, white ones, thin lines of old ash
        Q = np.stack([P[:, 0], P[:, 1], P[:, 2] * .30], 1).astype(F) + .10 * np.stack([noise(P, 1.5, seed + 21), noise(P, 1.5, seed + 22), noise(P, 1.5, seed + 23)], 1).astype(F); _, g, cid = cells(Q, cell, seed + 7, .95); side = step(.75, .45, np.abs(N[:, 2])) * step(.40, .58, fbm(P, .75, seed + 24, 2)) * lines; col = col * (.93 + .14 * cid)[:, None]
        col = mix(col, hx("#17508a"), step(.14, .05, g) * side * .60); col = mix(col, hx("#ffffff"), step(.040, .015, g) * side * .85)                                                                                                          # where the cliffs want to calve
        if inner is not None: d = inner(P); m = step(1.05, .45, d + .45 * (fbm(P, 1.1, seed + 9, 2) - .5)); col = mix(col, hx("#0f2350"), m * .50 * step(7.6, 6.8, z) * step(4.4, 5.0, z))                                                            # the hound inside
        d1, _, cid = cells(P, 2.3, seed + 12); col = mix(col, hx("#d8edf9"), step(.16, .09, d1) * (cid > .78) * .55 * step(6.4, 4.8, z) * strata)                                                                                                        # trapped air
        foam = step(.13, .05, np.abs(h - 5.52 - .16 * (fbm(P, 3.0, seed + 15, 2) - .5))); col = mix(col, hx("#eaf5fb"), foam * .7 * strata)
        s = step(.42, .72, N[:, 2] + .55 * (fbm(P, 1.9, seed + 10, 3) - .5)) * snowy; s = np.maximum(s, step(7.56, 7.74, z + 1.5 * (fbm(P, (1.5, 1.5, .35), seed + 11, 2) - .5)) * snowy); rip = stretched(P, (.35, 1, 0), 3.4, .7, seed + 13, 2); sn = mix(fillcol(P, "#93b4d2"), hx("#f4f8fb"), step(.30, .66, .50 * rip + .30 * fc + .20 * np.clip(N[:, 2], 0, 1) + .06)); sn = mix(sn, hx("#a797dc"), step(.58, .80, fbm(P, .7, seed + 14, 2)) * .28); col = mix(col, sn, s)
        if violet is not None: w = violet(P); col = mix(col, hx("#7a45e8"), w * .75 * (1 - .6 * s)); col = mix(col, hx("#d9beff"), step(.75, 1.0, w) * .45 * (1 - s))
        return mix(mix(col, hx("#0c1f42"), np.clip(.45 * c["cav"] + .50 * (1 - c["ao"]), 0, .80) * (1 - .35 * s)), hx("#ffffff"), .70 * c["edge"])
    return paint


def crystal(seed=0, hot="#f3e8ff", mid="#a862ff", cool="#4c1cb4"):
    """Violet ice with the light inside it: every cut face has its own tone, the edges are the brightest."""
    def paint(P, N, c): f = noise(N * 3.1 + 2, 1.0, seed); t = .62 * f + .38 * fbm(P, 1.1, seed + 2, 2); col = mix(fillcol(P, cool), hx(mid), step(.26, .50, t)); col = mix(col, hx("#cf9dff"), step(.54, .72, t)); return mix(col, hx(hot), np.clip(1.2 * c["edge"], 0, .9))
    paint.lit = 1.0; return paint
