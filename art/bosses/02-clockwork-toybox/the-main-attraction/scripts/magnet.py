"""The horseshoe itself: three iron plates bolted together, steel pole shoes, the crack and its strap.
Everything is measured in the YZ plane: YC, ZC is the middle of the bend, RO and RI its outer and inner radius, Y1 the front end of both arms."""
from kit import *
from toylib import *
from paint import H, stretched, lighten, fillcol

YC, ZC, RO, RI, Y1 = -1.55, 7.62, 4.88, 2.22, 5.55
FACE = 6.10                                                                                  # front of the pole shoes
HW = 2.0                                                                                     # half width of the iron
SX = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])                                          # drawing (y, z) cut out along x
CRACK = [(1.0, 124.5), (.83, 129.5), (.865, 132), (.70, 131.5), (.665, 134.5), (.545, 139.5), (.72, 138.5), (.76, 142.5), (.90, 141.5), (1.0, 148)]      # share of the outer radius, degrees from straight ahead
TIP = 5                                                                                      # the deepest point of the crack


def polar_(r, deg): a = math.radians(deg); return (YC + r * math.cos(a), ZC + r * math.sin(a))


def outline(inset=0.0, crack=True, y1=Y1, n=22, m=14):
    ro, ri = RO - inset, RI + inset; o = [(y1 - inset, ZC - ro)]; C = [(min(k * RO - (inset * .25 if j == TIP else 0), ro), g + math.degrees(inset * .22 / (k * RO)) * np.sign(j - TIP)) for j, (k, g) in enumerate(CRACK)][::-1] if crack else []      # the crack opens a little wider on the higher layers
    a = np.linspace(270, 90, n + 1); keep = [x for x in a if not (crack and CRACK[0][1] - 3 < x < CRACK[-1][1] + 3)]
    pts = [polar_(ro, x) for x in keep if x > 140] + [polar_(*c) for c in C] + [polar_(ro, x) for x in keep if x <= 140] if crack else [polar_(ro, x) for x in a]
    o += pts + [(y1 - inset, ZC + ro), (y1 - inset, ZC + ri)] + [polar_(ri, x) for x in np.linspace(90, 270, m + 1)] + [(y1 - inset, ZC - ri)]; return o


def slab(x0, x1, inset=0.0, ch=.07, **k): return mesh.plate(outline(inset, **k), x1 - x0, ch=ch).at(((x0 + x1) / 2, 0, 0), SX)


def arm_side(x0, x1, x2, inner=.0, outer=.34, ch=.07):
    """One red side of the magnet as a single skin: a wide plate (x0 to x1) with a smaller, raised panel (to x2) on top.  No faces are buried between the two, so the texture goes where it shows."""
    rows = [(x0, inner + ch), (x0 + ch, inner), (x1 - ch, inner), (x1, inner + ch), (x1, outer), (x2 - ch, outer), (x2, outer + ch)]
    return mesh.loft([[(x, y, z) for y, z in outline(i)] for x, i in rows])


OUT, BAR = np.array(outline(0, False), F), (ZC + (RO + RI) / 2, ZC - (RO + RI) / 2)          # upper and lower arm, middle height


def depth2(P):
    """How far a point is inside the horseshoe outline, in studs (cracks do not count)."""
    return -poly2(P[:, 1:3], OUT)


def along(P):
    """Length along the middle of the bar: 0 at the back of the bend, + along the upper arm, - along the lower one."""
    y, z = P[:, 1] - YC, P[:, 2] - ZC; r = (RO + RI) / 2; a = np.arctan2(z, -y); return np.where(y > 0, np.sign(z) * (r * np.pi / 2 + y), a * r)


def print_(P, N):
    """The enamel: darker red on the wide plate, on the raised panel bright red with a cream line round the edge, and sawtooth bunting in cream and blue where the arms end."""
    d = depth2(P); s = along(P); x = np.abs(P[:, 0]); low = x < 1.70; col = np.where(low[:, None], H("#81261f"), H("#a92f25")); side = (np.abs(N[:, 0]) > .6) & ~low
    end = Y1 - P[:, 1]; bar = np.where(P[:, 2] > ZC, P[:, 2] - BAR[0], P[:, 2] - BAR[1]); w = 2 * np.abs(((bar + 10.02) / .668) % 1 - .5)
    tri_ = side & (end < 2.62 - .62 * w) & (end > -1); col = np.where(tri_[:, None], H("#d8c8a0"), col); col = np.where((side & (end < 2.42 - .62 * w))[:, None], H("#2c5873"), col); col = np.where((side & (end < 1.62))[:, None], H("#d8c8a0"), col); col = np.where((side & (end < 1.50))[:, None], H("#a92f25"), col)
    line = side & (d > .60) & (d < .72) & (end > 2.62); return np.where(line[:, None], H("#dccfa8"), col).astype(F)


def enamel_red(seed=0, **k): return enamel("#a92f25", print_, **{**dict(chip=.46, fade=.14, grime=.55, seed=seed, bare="#7f827f"), **k})


def polished(base="#8f9290", seed=0, scuffs=.6, rust=.35, face=None, k=1.0):
    """Big flat steel: an even, rolled surface with fine brush lines, scattered straight scratches, dull patches and a little rust that creeps in from the corners.  face(P) -> 0..1 where years of hammering have polished it bright."""
    def paint(P, N, c):
        q = P / F(k); ax = np.abs(N); A = np.where((ax[:, 1] > .6)[:, None], np.array([0, 0, 1], F), np.array([0, 1, 0], F)); rnd = np.random.default_rng(seed)
        col = fillcol(P, base) * (.90 + .20 * fbm(q, .55, seed, 2))[:, None]
        t = (q * A).sum(1); across = q - t[:, None] * A; g = noise(across * F(17) + (t * F(.8))[:, None] * A, 1.0, seed + 3); col = col * (.94 + .12 * g)[:, None]                          # brush lines
        dull = step(.50, .74, fbm(q, .8, seed + 5, 3)); col = mix(col, col * np.array([.70, .72, .76], F), dull * .55)
        for i in range(3):                                                                                       # families of parallel scratches
            d = unit(rnd.normal(size=3)).astype(F); e = unit(np.cross(d, rnd.normal(size=3))).astype(F); u, w = q @ e, q @ d; n = noise(np.stack([u * 13, w * .55, u * 0 + i], 1).astype(F), 1.0, seed + 20 + i); col = mix(col, np.minimum(col * 1.35 + .08, 1), step(.86, .93, n) * scuffs)
            n = noise(np.stack([u * 11 + 40, w * .45, u * 0 + i], 1).astype(F), 1.0, seed + 40 + i); col = mix(col, col * .58, step(.88, .94, n) * scuffs)
        if face: f = face(P); col = mix(col, np.minimum(col * 1.18 + .05, 1), f * .8)
        in_ = np.clip(1 - c["ao"] + .9 * c["cav"], 0, 1); r = in_ * 1.1 + .55 * fbm(q, 1.5, seed + 9, 3); col = mix(col, H("#6e452a"), step(.62, .95, r) * rust * 1.6); col = mix(col, H("#241c18"), in_ * .55)
        return mix(col, H("#dfded2"), .80 * c["edge"])
    return paint


def pole_paint(z, seed):
    """Pole shoe: polished in the middle of the striking face, a dark ground line round its rim."""
    w, h = HW + .28, (RO - RI) / 2 + .27
    def face(P): d = np.maximum(np.abs(P[:, 0]) / w, np.abs(P[:, 2] - z) / h); return np.where(P[:, 1] > FACE - .1, step(1.0, .30, d), 0)
    base = polished("#92958f", seed, .38, face=face)
    def paint(P, N, c):
        col = base(P, N, c); d = np.maximum(w - np.abs(P[:, 0]), -9), h - np.abs(P[:, 2] - z); e = np.minimum(d[0], d[1]); on = (N[:, 1] > .7) & (e > .30) & (e < .37); return mix(col, H("#4b4c4c"), on * .75)
    return paint


def shoe(z, seed=0):
    """Steel pole shoe: a big square block round the end of an arm, chamfered, with its corners knocked off by years of hammering."""
    w, h = HW + .28, (RO - RI) / 2 + .27; rnd = np.random.default_rng(seed); p = []
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        a, b = rnd.uniform(.12, .62, 2) * (1.15 if rnd.random() > .5 else .7); c1, c2 = (sx * w, sz * (h - b)), (sx * (w - a), sz * h); m = (sx * (w - a * .42), sz * (h - b * .36)); q = [c1, m, c2]; p += q if sx * sz > 0 else q[::-1]
        if sx * sz > 0: x = rnd.uniform(-.7, .7); p += [(x + sx * .22, sz * h), (x + sx * .10, sz * (h - .13)), (x - sx * .12, sz * (h - .10)), (x - sx * .24, sz * h)]      # a nick in the edge
    return mesh.plate(p, 1.30, ch=.15).at((0, FACE - .65, z)) + mesh.box((0, FACE - 1.30 - .20, z), (2 * HW + .30, .62, 2 * h - .22), .08)


def bolt_(c, s, r=.30):
    """Through-bolt: washer and hexagon nut on one side of the magnet."""
    c = np.asarray(c, float); x = np.array([s, 0, 0]); return mesh.rod(c - x * .06, c + x * .10, r * 1.45, n=10, ch=.03) + mesh.rod(c + x * .04, c + x * .30, r * .92, n=6, ch=.05)


def strap(a0, a1, r0, w, t=.13, n=6):
    """Bent iron band over the outside of the bend."""
    p = [polar_(r0, a) for a in np.linspace(a0, a1, n)]; return mesh.sweep([(0, y, z) for y, z in p], 1.0, sec=[(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)], ref=(1, 0, 0))
