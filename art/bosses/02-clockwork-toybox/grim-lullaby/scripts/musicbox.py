"""Every piece of the music box: pegged drum, gear train, crank, governor, yoke and comb.  Blender axes; the drum turns about the X axis through AX."""
from kit import *
from toylib import *
from paint import H, stretched, lighten, fillcol

YD, R, HD = 3.40, 4.5, 3.25                                                                  # drum axle: y; radius over the pins; half width
AX = np.array([0, YD, R]); RS = 4.06                                                         # RS: outside of the staves
N_ST = 24                                                                                    # staves; everything on the drum repeats three times round it, so the walk loops after a third of a turn
CRANK = np.array([4.02, YD, 7.5]); ARM = 3.5
GOV = np.array([-3.75, YD, 7.05])
HITCH = np.array([0, YD - 5.35, 1.55])                                                       # ball hitch between the yoke and the comb
CASTER = dict(LeftCaster=(-3.74, HITCH[1] - 7.45, .75), RightCaster=(3.74, HITCH[1] - 5.55, .75)); RC = .75
HINGE = HITCH[1] - 1.98                                                                      # line on which the tooth plates flex
PIN = HITCH + np.array([-3.05, 0, 0])                                                        # left end of the cross bar: it holds when the right end breaks off in the death


def rx(a): a = math.radians(a); return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def on_drum(x, r, deg):
    """Point on the drum: deg counted from straight ahead, over the top."""
    a = math.radians(deg); return np.array([x, YD + r * math.cos(a), R + r * math.sin(a)])


def tangent(deg): a = math.radians(deg); return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])      # columns: along the axle, outwards, along the turn


# ---------------------------------------------------------------- paint
def fold3(paint):
    """The same paint on each third of the drum, so that a third of a turn cannot be seen."""
    def f(P, N, c):
        a = np.arctan2(P[:, 2] - R, P[:, 1] - YD); k = np.floor(a / (2 * np.pi / 3) + 1e-4); t = -k * 2 * np.pi / 3; co, si = np.cos(t), np.sin(t); y, z = P[:, 1] - YD, P[:, 2] - R
        Q = np.stack([P[:, 0], y * co - z * si + YD, y * si + z * co + R], 1).astype(F); M = np.stack([N[:, 0], N[:, 1] * co - N[:, 2] * si, N[:, 1] * si + N[:, 2] * co], 1).astype(F); return paint(Q, M, c)
    f.lit = getattr(paint, "lit", 0); return f


def polished(base="#8f9290", seed=0, scuffs=.45, rust=.35, k=1.0, along=(0, 1, 0), axis=None):
    """Big flat steel: even, with fine brush lines, a few straight scratches, dull patches and rust that creeps out of the corners.  axis: brush lines run round this axis through AX."""
    def paint(P, N, c):
        q = P / F(k); A = np.repeat(unit(np.asarray(along, F))[None], len(P), 0)
        if axis is not None: r = P - AX.astype(F); r = r - (r @ np.asarray(axis, F))[:, None] * np.asarray(axis, F); A = np.cross(np.asarray(axis, F)[None], r); A = A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-6)
        col = fillcol(P, base) * (.90 + .20 * fbm(q, .55, seed, 2))[:, None]; t = (q * A).sum(1); across = q - t[:, None] * A; col = col * (.94 + .12 * noise(across * F(15) + (t * F(.6))[:, None] * A, 1.0, seed + 3))[:, None]
        dull = step(.50, .74, fbm(q, .8, seed + 5, 3)); col = mix(col, col * np.array([.70, .72, .76], F), dull * .55); rnd = np.random.default_rng(seed)
        for i in range(3):
            d = unit(rnd.normal(size=3)).astype(F); e = unit(np.cross(d, rnd.normal(size=3))).astype(F); u, w = q @ e, q @ d; n = noise(np.stack([u * 13, w * .55, u * 0 + i], 1).astype(F), 1.0, seed + 20 + i); col = mix(col, np.minimum(col * 1.35 + .08, 1), step(.86, .93, n) * scuffs)
        in_ = np.clip(1 - c["ao"] + .9 * c["cav"], 0, 1); r = in_ * 1.1 + .55 * fbm(q, 1.5, seed + 9, 3); col = mix(col, H("#6e452a"), step(.62, .95, r) * rust * 1.6); col = mix(col, H("#241c18"), in_ * .50); return mix(col, H("#e2e1d6"), .85 * c["edge"])
    return paint


def lined(base, line=CREAM, chip=.45, seed=0, w=.07, inset=.16, dist=None, **k):
    """Enamel with a thin painted line that keeps the same distance from the edge.  dist(P) -> studs to the edge."""
    def pat(P, N): d = dist(P); return np.where(((np.abs(d - inset) < w / 2) & (np.abs(N[:, 0]) > .7))[:, None], H(line), H(base)).astype(F)
    return enamel(base, pat, chip=chip, seed=seed, **k)


# ---------------------------------------------------------------- drum
BROKEN = {3: (-.95, .95), 4: (-2.05, -.70)}                                                    # stave in each third -> the stretch that is missing
STAVE = [BLUE, CREAM, BLUE, "#a2352a", BLUE, CREAM, BLUE, "#a2352a"]


PHASE = 60                                                                                   # degrees: turns the pattern so that a broken patch looks straight ahead at rest and in the stagger


def stave_deg(i): return 360 * (i + .5) / N_ST - PHASE


def staves():
    """Twenty-four boards round the drum; in every third one is broken through and its neighbour has a hole, so that the light inside shows."""
    L, w, out = HD - .33, .505, None
    for i in range(N_ST):
        d = stave_deg(i); M = tangent(d); c = on_drum(0, RS - .14, d); k = i % 8; rnd = np.random.default_rng(k)
        def board(a, b, ja, jb):
            p = [(a, -w)]
            if jb: p += [(b - .10, -w), (b + .30, -w * .45), (b - .15, w * .10), (b + .22, w * .55), (b - .02, w)]
            else: p += [(b, -w), (b, w)]
            if ja: p += [(a + .05, w), (a - .26, w * .5), (a + .14, w * .05), (a - .20, -w * .5)]
            else: p += [(a, w)]
            return mesh.plate(p, .28, ch=.05).at(c, M)
        if k in BROKEN: q = board(-L, BROKEN[k][0], 0, 1) + board(BROKEN[k][1], L, 1, 0)
        else: q = board(-L, L, 0, 0)
        out = q + out
    return out


def stave_paint(seed=0):
    C = np.concatenate([H(q) for q in STAVE])
    def pat(P, N):
        a = np.degrees(np.arctan2(P[:, 2] - R, P[:, 1] - YD)) % 360; i = np.floor((a + PHASE) / (360 / N_ST)).astype(int) % 8; col = C[i]; x = np.abs(P[:, 0]); e = (x > 2.52) & (x < 2.62) | (x > 2.70) & (x < 2.75); inv = np.where((i % 2 == 1)[:, None], H(DEEP), H(CREAM)); return np.where(e[:, None], inv, col).astype(F)
    return fold3(enamel(BLUE, pat, chip=.46, fade=.18, grime=.7, seed=seed, bare="#7a5a3a", rust="#4c3018"))


def tyre(s):
    """Steel hoop at one end of the drum, the part that rolls on the floor."""
    x = s * (HD - .17); prof = [(-.17 * s, 3.72), (.11 * s, 3.72), (.17 * s, 3.80), (.17 * s, 4.14), (.09 * s, 4.21), (-.17 * s, 4.21)]; prof = prof if s > 0 else prof[::-1]
    return toy_revolve(prof, 36, x)


def toy_revolve(prof, n, x0): return revolve([(h, r) for h, r in prof], n, lambda a, r, h: (x0 + h, YD + r * math.cos(a), R + r * math.sin(a)))


def petals(s):
    """End of the drum: six slices with thin gaps between them."""
    out = None; x = s * (HD - .30)
    for i in range(6):
        a0, a1 = 60 * i + 1.6, 60 * i + 58.4; b = [(3.74 * math.cos(math.radians(a)), 3.74 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 5)] + [(.98 * math.cos(math.radians(a)), .98 * math.sin(math.radians(a))) for a in (60 * i + 53, 60 * i + 7)]
        out = mesh.plate(b, .20, ch=.05).at((x, YD, R), np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])) + out
    return out


def petal_paint(seed=0):
    """Twelve narrow wedges round the end, red, cream, blue, cream: a fairground wheel.  Never three red ones on a pale ground, which looked like a radiation sign."""
    C = np.concatenate([H("#a2352a"), H(CREAM), H(BLUE), H(CREAM)])

    def pat(P, N):
        y, z = P[:, 1] - YD, P[:, 2] - R; r = np.hypot(y, z); a = np.degrees(np.arctan2(z, y)) % 120; i = np.floor(a / 30).astype(int) % 4; edge = np.minimum(a % 30, 30 - a % 30) * np.pi / 180 * r
        ln = (i % 2 == 0) & ((r > 3.30) & (r < 3.40) & (edge > .17) | (np.abs(edge - .215) < .045) & (r < 3.36) & (r > 1.46) | (r > 1.40) & (r < 1.50) & (edge > .17)); return np.where(ln[:, None], H(CREAM), C[i]).astype(F)
    return fold3(enamel("#a2352a", pat, chip=.10, fade=.15, grime=.6, seed=seed + 40, rust="#9a7a50"))


TUNE = [(0, -2.2), (0, -.35), (0, 1.75), (1, -1.35), (1, .55), (1, 2.2), (2, -2.2), (2, -.35), (2, 1.2), (3, -1.7), (3, 1.75), (4, .25), (4, 2.2), (5, -1.95), (5, -.60), (5, .95), (6, -1.35), (6, .30), (6, 1.95), (7, -2.2), (7, -.75), (7, 1.2)]      # stave in each third, place across


def pins(side):
    """Brass pegs that play the tune: short, blunt cones that the drum rolls on.  side: -1 those left of the middle, +1 the others."""
    out = None
    for t in range(3):
        for j, (i, x) in enumerate(TUNE):
            if (x > 0) != (side > 0): continue
            d = stave_deg(i + 8 * t) + (1.1 if j % 3 == 0 else -1.1 if j % 3 == 1 else 0); r = .175 if j % 4 else .215; out = mesh.lathe(on_drum(x, 3.92, d), on_drum(x, R - .005, d), [(0, r * 1.35), (.36, r * 1.35), (.42, r), (.88, r * .90), (1, r * .60)], 6) + out
        for i, x in ((2, .45),) if side > 0 else ((6, -.42),):                                                   # long notes: a staple across two staves
            d = stave_deg(i + 8 * t) + 6; pts = [on_drum(x, 3.98, d - 11), on_drum(x, 4.28, d - 9.5), on_drum(x, 4.31, d), on_drum(x, 4.28, d + 9.5), on_drum(x, 3.98, d + 11)]; out = mesh.sweep(pts, .085, 4, ref=(1, 0, 0)) + out
    return out


# ---------------------------------------------------------------- gears, frame, crank, governor
SIDE = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])                                        # drawing (y, z) cut out along x


def cut(pts, x0, x1, at, ch=.04, R_=None): return mesh.plate(pts, x1 - x0, ch=ch).at(((x0 + x1) / 2, at[1], at[2]), SIDE if R_ is None else SIDE @ R_)


def spun(pts, deg): a = math.radians(deg); return [(y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)) for y, z in pts]


def splinters():
    """Pieces of the broken boards that still stick out beside the holes."""
    out = None
    for t in range(3):
        for i, xr, x0, x1, side, sink, up in ((3, -.80, -1.05, .35, -.20, .06, 9), (4, -2.40, -2.65, -1.15, .20, .13, 8)):      # xr: where it is still rooted in its board; from there it bends outwards
            d = stave_deg(i + 8 * t) + side * 14; w = .13; out = mesh.plate([(x0 - xr, -w), (x1 - .1 - xr, -w), (x1 + .18 - xr, -w * .1), (x1 - .15 - xr, w * .8), (x0 - xr, w)], .13, ch=.03).at(on_drum(xr, RS - sink, d), tangent(d) @ rot(0, 0, up)) + out
    return out


def gear_paint(seed=0):
    """Brass wheel with a turned groove and six dark, sunk rounds."""
    base = brass(seed, .16)
    def f(P, N, c):
        y, z = P[:, 1] - YD, P[:, 2] - R; r = np.hypot(y, z); a = np.degrees(np.arctan2(z, y)) % 60 - 30; d = np.hypot(r * np.cos(np.radians(a)) - 1.52, r * np.sin(np.radians(a))); side = np.abs(N[:, 0]) > .7; col = base(P, N, c)
        col = mix(col, H("#33240f"), (side & (np.abs(r - 1.97) < .035)) * .8); col = mix(col, H("#241a0d"), side * step(.31, .27, d) * .92); return mix(col, H("#f0d590"), side * (np.abs(d - .335) < .03) * .8)
    return fold3(f)


def big_gear(): return cut(spun(mesh.gear(18, 2.43, 2.04, .46), 90 - 360 / 18 * .29), 3.90, 4.10, AX, .035)
def pinion(): return cut(spun(mesh.gear(6, .93, .55, .42), -90 + 360 / 6 * .5 - 360 / 6 * .27), 3.88, 4.12, CRANK, .035)


CHEEK_R = [(-1.30, -.60), (-.60, -1.30), (.60, -1.30), (1.30, -.60), (1.22, .45), (.66, 1.35), (.50, 2.25), (.74, 2.75), (.74, 3.25), (.34, 3.72), (-.34, 3.72), (-.74, 3.25), (-.74, 2.75), (-.50, 2.25), (-.66, 1.35), (-1.22, .45)]
CHEEK_L = [(-1.30, -.60), (-.60, -1.30), (.60, -1.30), (1.30, -.60), (1.12, .50), (.72, 1.02), (1.18, 1.62), (1.42, 2.25), (1.42, 2.90), (1.02, 3.62), (.34, 3.98), (-.34, 3.98), (-1.02, 3.62), (-1.42, 2.90), (-1.42, 2.25), (-1.18, 1.62), (-.72, 1.02), (-1.12, .50)]


def edge_of(poly):
    """dist(P) for lined(): how far a point lies inside a drawing (y, z) round the drum axle."""
    A = np.array(poly, F); return lambda P: -poly2(np.stack([P[:, 1] - YD, P[:, 2] - R], 1).astype(F), A)


def crank_arm():
    """Bent flat arm with a counterweight at the short end."""
    p = [(-.44, -.55), (-.74, -1.05), (-.52, -1.62), (.52, -1.62), (.74, -1.05), (.48, -.50), (.54, .30), (.78, 1.10), (.76, 1.95), (.50, 2.70), (.52, 3.30), (.30, 3.82), (-.30, 3.82), (-.54, 3.30), (-.46, 2.70), (-.12, 1.95), (-.10, 1.15), (-.48, .35)]
    return cut(p, 4.14, 4.36, CRANK, .05)


def grip():
    """Turned wooden knob on the end of the crank."""
    c = CRANK + (0, 0, ARM); return mesh.lathe(c * (0, 1, 1) + (4.34, 0, 0), c * (0, 1, 1) + (4.82, 0, 0), [(0, .24), (.12, .40), (.30, .36), (.62, .56), (.86, .52), (1, .28)], 10)


def paddles():
    """Governor: a ring round the glowing core with two broad blades that beat the air to keep the tune slow."""
    out = toy_ring(GOV, .98, 1.16, -4.12, -3.94, 16) + mesh.rod(GOV * (0, 1, 1) + (-4.14, 0, 0), GOV * (0, 1, 1) + (-3.70, 0, 0), .20, n=8)
    for s in (1, -1): out = out + cut([(s * .10, 0), (s * 1.05, -.12), (s * 1.05, .12)] if s > 0 else [(-.10, 0), (-1.05, .12), (-1.05, -.12)], -4.13, -4.04, GOV, 0) + cut([(s * 1.08, -.17), (s * 1.45, -.17), (s * 1.62, -.62), (s * 2.55, -.55), (s * 2.68, 0), (s * 2.55, .55), (s * 1.62, .62), (s * 1.45, .17), (s * 1.08, .17)], -4.10, -4.00, GOV, .02)
    return out


def toy_ring(c, r0, r1, x0, x1, n): return revolve([(x0, r0), (x1, r0), (x1, r1), (x0, r1)], n, lambda a, r, h: (h, c[1] + r * math.cos(a), c[2] + r * math.sin(a)))


# ---------------------------------------------------------------- yoke and comb
def yoke_arm(s):
    """Side arm from the axle to the cross bar, bent once like a pump handle."""
    d = (HITCH - AX)[1:]; L = np.linalg.norm(d); u = d / L; n = np.array([-u[1], u[0]]); at = lambda t, w: tuple(u * t + n * w)
    p = [at(-.78, -.40), at(-.78, .40), at(-.40, .80), at(.45, .80), at(1.2, .42), at(L * .55, .30), at(L - .55, .36), at(L - .1, .46), at(L + .40, .22), at(L + .40, -.22), at(L - .1, -.46), at(L - .55, -.36), at(L * .55, -.42), at(1.2, -.55), at(.45, -.80), at(-.40, -.80)]
    a, b = sorted((s * 3.34, s * 3.60)); return cut(p, a, b, AX, .05), p


def tooth_bar(x, y0, L, w, t0, t1, curl, seed=0, snapped=False):
    """One tooth of the comb: flat steel tongue, thinner towards the end, the tip turned up into a point."""
    z = 1.62; f = [0, .30, .62, .80, .92, 1.0]; rnd = np.random.default_rng(seed); rows = []
    for k, q in enumerate(f):
        y = y0 - L * q; lift = curl * max(0, (q - .55) / .45) ** 2; h = t0 + (t1 - t0) * min(q / .8, 1); hw = w / 2 * (1 - .12 * q) * (1 if q < .9 else .82 if q < 1 else .22); h = h if q < 1 else .05
        rows.append([(x - hw, y, z + lift - h / 2), (x + hw, y, z + lift - h / 2), (x + hw, y, z + lift + h / 2), (x - hw, y, z + lift + h / 2)])
    if snapped: rows = rows[:3]; rows[-1] = [(p[0], p[1] + (.38 if i in (0, 3) else -.12), p[2]) for i, p in enumerate(rows[-1])]
    return mesh.loft([r[::-1] for r in rows])


PITCH = .575; TEETH = [6.25, 6.05, 5.80, 5.50, 5.20, 4.85, 4.50, 4.15, 3.85, 3.55, 3.30]      # long, low notes on the left
XT = [PITCH * (i - 5) for i in range(11)]; GROUPS = dict(Low=range(0, 4), Mid=range(4, 8), High=range(8, 11)); STUB = 6


def tooth_plate(g):
    """Some neighbouring teeth on one spring plate, with lead weights under the long ones."""
    I = GROUPS[g]; x0, x1 = XT[I[0]] - PITCH * .47, XT[I[-1]] + PITCH * .47; c = (x0 + x1) / 2; y0 = HINGE
    out = mesh.box((c, y0 - .30, 1.62), (x1 - x0, .70, .34), .05) + mesh.rod((x0 + .04, y0, 1.62), (x1 - .04, y0, 1.62), .25, n=8)
    for i in I: out = out + tooth_bar(XT[i], y0 - .35, TEETH[i] - .35, .47, .30, .17, .95, i, i == STUB)
    return out


def weights():
    """Lead weights hung under the low teeth."""
    r = {}
    for g, I in GROUPS.items(): q = [mesh.box((XT[i], HINGE - TEETH[i] * .60, 1.56 - (.62 - .05 * i) / 2), (.40, 1.10 - .09 * i, .62 - .05 * i), .06) for i in I if i < 6]; r[g] = sum(q, None) if q else None
    return r


BAR = [(-.42, .36), (-.42, -.30), (-.70, -.46), (-1.95, -.46), (-2.14, -.30), (-2.14, .20), (-1.72, .26), (-1.58, .46), (-.62, .52)]      # section (y, z) of the comb's heavy back, seen from the side, round the hitch


def comb_plate(): return mesh.box((0, HITCH[1] - 1.10, HITCH[2] + .53), (5.7, .78, .14), .04)


def comb_back(): return mesh.loft([[(x, HITCH[1] + y, HITCH[2] + z) for y, z in q] for x, q in ((-3.18, mesh._inset(BAR, .06)), (-3.12, BAR), (3.12, BAR), (3.18, mesh._inset(BAR, .06)))])


def rail(s):
    """Outrigger from the end of the comb's back to a small wheel."""
    c = np.array(CASTER["RightCaster" if s > 0 else "LeftCaster"]); y0 = HITCH[1] - .75; x = s * 3.34; w = -c[1] + y0
    p = [(y0 + .30, 1.98), (y0 + .30, 1.12), (y0 - .95, 1.10), (c[1] + .75, 1.30), (c[1] + .30, .52), (c[1] - .22, .48), (c[1] - .42, .82), (c[1] + .10, 1.74), (y0 - 1.05, 1.86)]
    a, b = sorted((x - .14, x + .14)); return mesh.plate(p, b - a, ch=.04).at((x, 0, 0), SIDE)


def caster(n):
    c = np.array(CASTER[n]); return mesh.wheel(c, RC, .34, (1, 0, 0), 18, 6, .24, .30)
