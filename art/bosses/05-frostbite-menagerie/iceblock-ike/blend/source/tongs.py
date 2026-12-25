"""Forged iron for Iceblock Ike: flat bars, twisted bars, knuckle bolts, the split block of ice, and their paints."""
from kit import *
from icework import hull, chunk, crystal, icicle, join, seams, solid, rimed
from icelib import rust, sheet_ice, icicle_ice, glow_ice

A = lambda *p: np.array(p, float)
FLAT = [(-.80, -.62), (-.52, -1), (.52, -1), (.80, -.62), (.80, .62), (.52, 1), (-.52, 1), (-.80, .62)]      # forged flat bar: broad side in the plane of the tongs


def smooth(pts, n=3): return [np.asarray(p, float) for p in spline(np.asarray(pts, F), n)]


def bar(pts, r, n=3, sec=FLAT, ref=(0, 1, 0)):
    """Forged bar along a smooth line; r: half its broad side, one number or one per point of pts."""
    P = smooth(pts, n); r = np.ones(len(pts)) * r; u = np.linspace(0, len(pts) - 1, len(P)); return mesh.sweep(P, list(np.interp(u, np.arange(len(pts)), r)), sec=sec, ref=ref)


def twisted(a, b, r, turns=1.5, per=10):
    """Square bar twisted about itself like a poker, with plain ends."""
    a, b = A(*a), A(*b); M = frame(b - a, (0, 1, 0)).astype(float); R = []; n = int(per * turns) + 1
    for u, k, t in [(0, 1.05, 0), (.10, 1.05, 0)] + [(.13 + .74 * i / (n - 1), 1.0, i / (n - 1)) for i in range(n)] + [(.90, 1.05, 1), (1, 1.05, 1)]:
        th = np.radians(45 + 360 * turns * t); R.append([a + (b - a) * u + M @ A(r * k * np.cos(th + q), r * k * np.sin(th + q), 0) for q in np.arange(4) * np.pi / 2])
    return mesh.loft(R)


def collar(c, d, r, h, n=8):
    """Forged band round a bar."""
    c, d = A(*c), unit(A(*d)).astype(float); return mesh.lathe(c - d * h, c + d * h, [(0, r * .90), (.18, r), (.82, r), (1, r * .90)], n)


def knuckle(c, axis, r, h, n=10, head=.45):
    """Two flat cheeks on a bolt: the joint of a pair of tongs."""
    c, a = A(*c), unit(A(*axis)).astype(float); return mesh.lathe(c - a * h, c + a * h, [(0, r * .82), (.14, r), (.86, r), (1, r * .82)], n) + sum(mesh.lathe(c + a * s * h * .9, c + a * s * (h + head * r), [(0, r * .50), (.6, r * .50), (1, r * .30)], 6) for s in (-1, 1))


def half_block(x0, x1, y, z, seed=3, n=8):
    """Half a sawn block of ice: four sawn faces, and one broken face towards x0 that is splintered into slanting shelves and hollows."""
    q = np.random.default_rng(seed); R = []; hs = (0, .13, .30, .47, .64, .82, 1); deep = noise(np.array([[i * .55, h * 3.1, seed] for i in range(n) for h in hs], F), 1.0, seed).reshape(n, len(hs)); deep = (deep - deep.min()) / np.ptp(deep)
    for i in range(n):
        yy = -y + 2 * y * i / (n - 1); e = i in (0, n - 1); inner = []
        for j, h in enumerate(hs): d = deep[i, j] * 1.15 + q.uniform(-.10, .10) + (.12 if e else 0) + .25 * h; zz = h * z + (q.uniform(-.11, .11) + .10 * np.sin(i * 1.7) if 0 < j < 6 else 0); inner.append((x0 + (d if j else .45 * d), zz))
        o = .06 if e else 0; ring = [(x1 - .10 - o, 0.0), (x1 - o, .12), (x1 - o, z * .5), (x1 - .02 - o, z * .91), (x1 - .16 - o, z)] + inner[::-1]; R.append([(a, yy, b) for a, b in ring])
    return mesh.loft(R)


# ---------------------------------------------------------------- paints
hx = lambda h: hexrgb(h)[None]


def forged(seed=0, frost=.45, base="#4b4347", rusty="#8f4a28", bright="#b8703c", dark="#2a2226", shine="#c9d3da"):
    """Old tong iron: dark hammered metal with broad sheets of orange rust that thin out towards the polished edges, fine pits, and rime on whatever faces up."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.82 + .36 * fbm(P, 2.6, seed, 3))[:, None]; f = fbm(P, 1.15, seed + 4, 4) + .05 * (noise(P, 8, seed + 5) - .5); r = mix(fillcol(P, rusty), hx(bright), step(.50, .72, fbm(P, 2.4, seed + 7, 3)) * .8); r = r * (.88 + .24 * noise(P, 5, seed + 8))[:, None]
        col = mix(col, r, step(.42, .54, f) * .92); col = mix(col, hx(dark), step(.50, .36, f) * .35); col = col * (1 - .22 * step(.66, .78, noise(P, 11, seed + 9)))[:, None]; return mix(mix(col, hx(dark), .55 * c["cav"]), hx(shine), .62 * c["edge"])
    return rimed(paint, frost * .85, seed + 2)


def rivet_paint(c, seed=0, hot="#f7ecff", mid="#b884ff", cool="#6a26e6", dark="#2b0f73"):
    """The glowing head of the rivet: hottest in the middle, hammered into flats, with dark cracks running out to the rim."""
    c = np.asarray(c, F)

    def paint(P, N, k):
        x, z = P[:, 0] - c[0], P[:, 2] - c[2]; r = np.hypot(x, z); a = np.arctan2(z, x); w = r + .10 * (noise(P, 5.0, seed) - .5); col = mix(mix(fillcol(P, hot), hx(mid), step(.12, .36, w)), hx(cool), step(.40, .66, w)); col = col * (.88 + .24 * noise(N * 5 + 3, 1.0, seed + 1))[:, None]
        u = (x * .80 + z * .60) * 1.9 + .5 * (noise(P, 2.6, seed + 8) - .5); w2 = (z * .80 - x * .60) * .85 + .4 * (noise(P, 2.2, seed + 9) - .5); _, g, cid = cells(np.stack([u, x * 0, w2], 1).astype(F) + v(3.1, 0, 7.7), 1.75, seed + 3); col = col * (.86 + .28 * cid)[:, None]; col = mix(col, hx(dark), step(.075, .025, g + .03 * noise(P, 9, seed + 5)) * step(.05, .22, r) * .9)      # shattered like a windscreen, in uneven plates
        return col
    paint.lit = 1.0; return paint


def knit(c, a="#b23346", b="#472243", n=11, along=None, wide=.36, seed=0):
    """Striped knitted scarf: bars across the wool, ribs along it, frost on top.  Wound round the axis through c, or lying along the line `along`."""
    c = np.asarray(c, F)

    def paint(P, N, k):
        u = np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]) / (2 * np.pi) * n if along is None else (P - c) @ unit(np.asarray(along, F)) / (2 * wide); u = u + .16 * (noise(P, 2.2, seed) - .5); s = np.abs((u % 1) - .5) * 2; col = mix(fillcol(P, a), hx(b), step(.50, .60, s)); rib = np.abs(np.sin((u * 7 if along is None else u * 7) * np.pi)); col = col * (.70 + .36 * rib)[:, None] * (.86 + .28 * fbm(P, 2.4, seed + 2, 2))[:, None]
        return mix(mix(col, hx("#241226"), np.clip(.55 * (1 - k["ao"]) + .45 * k["cav"], 0, .75)), hx("#eef4fa"), .4 * k["edge"])
    return rimed(paint, .35, seed + 5)


def block_ice(core=(1.6, 0, 1.2), seed=0, deep="#1f5b8c", base="#6fb0d6", pale="#d3ebf6", violet="#7d62d8"):
    """Clear block ice: nearly black-blue in the thick of it, milky towards the sawn edges, saw lines across the flat faces, strings of bubbles frozen on their way up, and white fracture lines."""
    c0 = np.asarray(core, F)

    def paint(P, N, c):
        d = length((P - c0) * v(.8, .8, .9)); t = step(.7, 1.9, d + .5 * (fbm(P, 1.0, seed, 3) - .5)); col = mix(fillcol(P, deep), hx(base), t); col = mix(col, hx(pale), step(1.45, 2.2, d) * .55); face = noise(N * 3.3 + 7, 1.0, seed + 1); col = col * (.80 + .42 * face)[:, None]
        flat = step(.90, .97, np.abs(N).max(1)); saw = np.abs(((P[:, 2] * 3.3 + .25 * P[:, 1] + .3 * noise(P, 1.2, seed + 2)) % 1) - .5) * 2; col = mix(col, hx(pale), step(.86, .97, saw) * flat * .10)
        b, _, cid = cells(P * v(3.4, 3.4, 1.5), 1.0, seed + 5); col = mix(col, hx("#f2fbff"), step(.20, .10, b) * (cid > .62) * .75)
        _, g, k = cells(P * v(1, .85, .7), .62, seed + 9); col = mix(col, hx("#f6fcff"), step(.050, .014, g) * .85); col = mix(col, hx(violet), step(.60, .80, fbm(P, .7, seed + 4, 2)) * .35); up = step(.35, .85, N[:, 2]) * step(.32, .55, fbm(P, 1.9, seed + 6, 3)); col = mix(col, hx("#eaf4fa"), up * .85)
        return mix(mix(col, hx("#123456"), np.clip(.30 * (1 - c["ao"]) + .3 * c["cav"], 0, .6)), hx("#ffffff"), .8 * c["edge"])
    return paint


def lit_ice(at, reach=1.6, seed=0, amt=.75, **k):
    """Plate ice with the violet of the rivet shining into it."""
    b = sheet_ice(seed=seed, **k); at = np.asarray(at, F)

    def paint(P, N, c): col = b(P, N, c); d = length(P - at); g = step(reach, reach * .25, d + .5 * (fbm(P, 1.6, seed + 60, 2) - .5)); return mix(col, mix(np.repeat(hx("#7c48e8"), len(P), 0), hx("#d9c2ff"), step(reach * .55, reach * .1, d)), g * amt)
    return paint
