"""Patchwork Prizes (wave 10): prizes nobody won.  Felt, corduroy, plush worn bald, patchwork, odd buttons and coarse stitches in pastels gone grey, clumped stuffing, and a pale rose night light behind the seams.  Fat, soft, lumpy shapes pinched in at every seam, some overstuffed and some empty."""
from paint import *
from rig import *
from rig import _top
import mesh, motion, sdf, shapes

WAVE = 10

ROSE, SKY, BUTTER, SAGE, LILAC, COTTON = "#b8858c", "#7f96ad", "#cdb878", "#8a9d86", "#8f7f9c", "#d3c8b2"
PLUM, THREAD, LEAK = "#33242f", "#eee4cd", "#ff9fb8"


# ---------------------------------------------------------------- what the recipes share
def _near(P, f=1.0, seed=0):
    """The nearest of many scattered points, f per stud.  -> the way from it to P in studs, its random number 0..1, how clearly it is the nearest in studs"""
    q = P * F(f) + np.array([seed * 3.17 + .4, seed * 1.93 + .8, seed * 2.71 + .2], F); g = np.floor(q); t = (q - g).astype(F); i = g.astype(np.int32); d1 = np.full(len(P), 9, F); d2 = d1.copy(); cid = np.zeros(len(P), F); D = np.zeros((len(P), 3), F); T = sdf._T
    for o in np.stack(np.meshgrid((-1, 0, 1), (-1, 0, 1), (-1, 0, 1), indexing="ij"), -1).reshape(-1, 3):
        k = (((i[:, 0] + o[0]) & 63) << 12) + (((i[:, 1] + o[1]) & 63) << 6) + ((i[:, 2] + o[2]) & 63); c = np.stack([T.take((k + s) & 262143) for s in (0, 7919, 104729)], 1); e = t - (o + .5 + (c - .5) * .8).astype(F); d = length(e); m = d < d1
        d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); D = np.where(m[:, None], e, D); cid = np.where(m, T.take((k + 50021) & 262143), cid)
    return D / F(f), cid, (d2 - d1) / F(f)


def _flat(D, N, up=(.15, -.35, .92), turn=0):
    """Offsets D laid out on the surface: x across, y along `up`, and how far off the surface they started."""
    r = unit(np.asarray(up, F)); e1 = unit(r - (N @ r)[:, None] * N); e2 = np.cross(N, e1); y, x = (D * e1).sum(1), (D * e2).sum(1); c, s = np.cos(turn), np.sin(turn); return x * c + y * s, y * c - x * s, np.abs((D * N).sum(1))


def _cloth(P, N, grain=(0, 0, 1), about=None):
    """How cloth lies on a stuffed toy.  -> u (studs across the grain), v (studs along it), edge (how far from the next panel: 0 on the seam, counted in turn of the surface)
    Without about the shape is cut like a real toy: two side panels, and one that runs over the back and down the front.  about=(x, y, z): the cloth is wrapped round the line through that point along the grain instead (limbs, sleeves, barrels)."""
    g = unit(np.asarray(grain, F)); x = v(1, 0, 0) if abs(g[0]) < .8 else v(0, 1, 0); e1 = unit(x - g * (x @ g)); e2 = np.cross(g, e1)
    if about is not None: q = P - np.asarray(about, F); a, b = q @ e1, q @ e2; r = np.hypot(a, b); return np.arctan2(b, a), P @ g, r
    a, b, t = np.abs(N @ e1), np.abs(N @ e2), np.abs(N @ g); side, end = a > np.maximum(b, t), t > np.maximum(a, b); return np.where(side, P @ e2, P @ e1), np.where(end, P @ e2, P @ g), np.abs(a - np.maximum(b, t))


def _used(P, N, c, col, seed=0, amt=.35):
    """Years on the prize shelf: colour gone out in patches, a grey stain or two, dirt in every fold, dust on top."""
    f = fbm(P, .8, seed + 31, 3); g = col.mean(1, keepdims=True); col = mix(col, g * np.array([1.05, 1.0, .97], F), step(.46, .66, f) * .55); s = fbm(P, .7, seed + 37, 3); t = .74 - .18 * amt
    col = mix(col, col * np.array([.72, .66, .68], F), step(t, t + .10, s) * .8); col = mix(col, H(PLUM), np.clip(.80 * c["cav"] + .38 * (1 - c["ao"]), 0, .88)); return mix(col, H(THREAD), .38 * c["edge"])


def _hash(*q): return ((np.sin(sum(np.asarray(a, np.float64) * w for a, w in zip(q, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453) % 1).astype(F)


def _bar(x, half, soft=.012): return step(half + soft, half - soft, np.abs(x))


def _wale(t, v, seed=0):
    """One row of corduroy ribs, t counting ribs: brightness, and how deep in the groove."""
    x = t % 1; return .66 + .52 * np.sin(np.pi * np.clip((x - .12) / .88, 0, 1)) ** .8 * (.86 + .28 * noise(np.stack([np.floor(t) * 1.7, v * 1.6, v * 0], 1).astype(F), 1.0, seed)) + .10 * step(.45, .8, x), step(.22, .10, x) + step(.93, .99, x)


PRINTS = ("felt", "check", "dot", "cord", "stripe", "sprig")


def _print(kind, u, v, a, b, s=1.0):
    """Colours of a printed cloth at cloth coordinates u, v (studs).  kind: a name from PRINTS; a: the ground, b: the print, both (n, 3)."""
    if kind == "check": s = s * .30; x, y = (u / s) % 2 > 1, (v / s) % 2 > 1; return np.where((x & y)[:, None], b, np.where((x | y)[:, None], a * .52 + b * .48, a))
    if kind == "dot": s = s * .56; r = np.floor(v / s); x = u / s + .5 * (r % 2); return mix(a, b, step(.30, .25, np.hypot(x - np.floor(x) - .5, v / s - r - .5)))
    if kind == "cord": h, d = _wale(u / (s * .24), v); return mix(b * h[:, None], b * .34, d * .85)
    if kind == "stripe": x = (u / (s * .72)) % 1; return mix(a, b, np.maximum(_bar(x - .30, .17, .02), _bar(x - .76, .045, .02)))
    if kind == "sprig":
        s = s * .74; r = np.floor(v / s); x = u / s + .5 * (r % 2); q = np.floor(x); x, y = x - q - .5, v / s - r - .5; n = np.hypot(x, y); w = np.arctan2(y, x) + 6 * _hash(q, r); return mix(mix(a, b, step(.03, -.03, n - .24 - .13 * np.cos(5 * w))), H("#d8bd66"), step(.13, .09, n))
    return a


# ---------------------------------------------------------------- the surfaces
@recipe(studs=("about",))
def corduroy(base=LILAC, dark="#30263a", pale="#c9bfc4", wale=.25, grain=(0, 0, 1), about=None, n=22, worn=.5, seed=0):
    """Corduroy: fat ribs with a dark groove between them, rubbed bald and pale where it has been hugged most.  The ribs run along `grain` on both sides and lengthwise over the back, with a stitched seam where they meet.
    about=(x, y, z): n ribs run along the grain round that line instead (legs, sleeves, tails).  wale: studs from rib to rib."""
    def paint(P, N, c):
        u, w, e = _cloth(P, N, grain, about)
        if about is None: t = u / wale + .10 * (noise(P, .9, seed + 2) - .5); thin = 1.0
        else: t = u / (2 * np.pi) * n; thin = step(.06, .13, e * 2 * np.pi / n)
        h, d = _wale(t, w, seed); f = fbm(P, .75, seed + 5, 3) + .10 * c["edge"]; lo = .68 - .24 * worn; bald = step(lo, lo + .06, f); h = 1 + (h - 1) * thin * (1 - .55 * bald); col = mix(fillcol(P, base), H(pale), bald * .8) * h[:, None]; col = mix(col, H(dark), d * thin * (1 - .80 * bald) * .88)
        if about is None: g = np.asarray(grain, F); s = P[:, 1] + P[:, 2] if abs(g[2]) > .7 else P @ unit(g); col = mix(col, H(dark), step(.10, .06, e) * .9); col = mix(col, H(THREAD), step(.13, .10, e) * _bar((s / .46) % 1 - .5, .20, .03))
        return _used(P, N, c, col, seed, .3)
    return paint


@recipe
def felt(base=ROSE, dark=PLUM, thread=BUTTER, leak=None, holes=.26, darns=.40, seed=0):
    """Thick felt: one flat colour, rubbed thin and greyer in places, squares darned over in odd wool, and ragged moth holes with loose threads across them.  holes, darns: 0 to 1, how many.  leak: a colour for light behind the holes."""
    def paint(P, N, c):
        f = fbm(P, 1.4, seed, 3); col = fillcol(P, base) * (.78 + .40 * f)[:, None]; col = col * (1 + .16 * (noise(P, 8, seed + 3) - .5))[:, None]; col = mix(col, H(base) * .62, step(.045, .015, np.abs(fbm(P, .9, seed + 21, 2) - .5)) * .30)
        D, i, _ = _near(P, .92, seed + 5); x, y, off = _flat(D * F(1.14), N); a = i * 40; x, y = x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a); here = off < .50
        dn = here & (i < darns); rag = .10 * (noise(P, 5, seed + 9) - .5); sq = np.maximum(np.abs(x) / .42, np.abs(y) / .34) + rag; weave = np.where(np.floor(x / .15) % 2 == np.floor(y / .15) % 2, _bar((x / .15) % 1 - .5, .36, .10), _bar((y / .15) % 1 - .5, .36, .10))
        W = np.array([hexrgb(q) for q in (thread, SKY, COTTON)], F)[np.minimum((((i * 91) % 1) * 3).astype(int), 2)] if thread else H(base); col = mix(col, H(dark), dn * step(1.24, 1.02, sq) * .65); col = mix(col, W * (.50 + .56 * weave)[:, None], dn * step(1.02, .96, sq))
        ho = here & (i > 1 - holes); w = np.arctan2(y, x); r = np.hypot(x, y * 1.5) - .05 * np.abs(((w * 5 / 6.283 + i * 9) % 1) * 2 - 1) + .30 * (noise(P, 2.8, seed + 13) - .5); R = .15 + .13 * ((i * 57) % 1); col = mix(col, np.minimum(H(base) * 1.25 + .08, 1), ho * step(R + .10, R + .02, r) * .6); col = mix(col, H(leak or dark), ho * step(R + .015, R - .015, r)); q = (x / .17 + .6 * y) % 1 - .5; col = mix(col, H(base) * .85, ho * step(R + .02, R - .01, r) * _bar(q, .14, .05))
        return _used(P, N, c, col, seed)
    return paint


@recipe
def patchwork(cloths=(LILAC, BUTTER, SKY, COTTON, ROSE, SAGE), dark=PLUM, thread=THREAD, leak=LEAK, size=1.5, prints=.62, open=.18, seed=0):
    """Scraps of every cloth on the stall sewn edge to edge: a dark, pulled-in seam round every scrap with coarse pale stitches across it, and a seam here and there gone slack with light in it.
    size: of a scrap in studs; prints: share of the scraps with a pattern; open: share of the seams with light in them."""
    R = rot(11, -17, 24); W = [H(q)[0] for q in cloths]

    def paint(P, N, c):
        q = (P + .10 * (np.stack([noise(P, .9, seed + 3 + i) for i in range(3)], 1) - .5)) @ R / F(size) + F(40 + seed * 3.3); n = N @ R; iz = np.floor(q[:, 2]); x = q[:, 0] + .73 * iz; ix = np.floor(x); y = q[:, 1] + .41 * iz + .57 * ix; iy = np.floor(y)      # bricks: every row starts somewhere else
        fr = np.stack([x - ix, y - iy, q[:, 2] - iz], 1); near = np.where(fr > .5, fr - 1, fr) * size; d = near / np.sqrt(np.maximum(1 - n * n, .004)); j = np.abs(d).argmin(1); r = np.arange(len(P)); gap = d[r, j]; h = lambda s: _hash(ix, iy, iz, s + seed)
        k = np.abs(n).argmax(1); u, w = np.where(k == 0, q[:, 1], q[:, 0]) * size, np.where(k == 2, q[:, 1], q[:, 2]) * size; a = h(1) * 6.28; u, w = u * np.cos(a) + w * np.sin(a), w * np.cos(a) - u * np.sin(a)
        C = np.array(W, F); m = len(C); i = np.minimum((h(2) * m).astype(int), m - 1); base = C[i]; two = C[(i + 1 + np.minimum((h(3) * (m - 1)).astype(int), m - 2)) % m]; two = np.where((np.abs(base.mean(1) - two.mean(1)) < .13)[:, None], two * .42 + H(PLUM) * .52 + .06, two); kind = h(4); col = base.copy(); p = [z for z in PRINTS if z != "felt"]
        for z, name in enumerate(p): mm = (kind < prints) & (np.floor(kind / prints * len(p)) == z); col[mm] = _print(name, u[mm], w[mm], base[mm], two[mm])
        g = np.abs(gap); col = col * (.80 + .28 * noise(P, 2.4, seed + 7))[:, None] * (.58 + .48 * step(.0, .34, g))[:, None]; b, e = np.where(j == 0, 1, 0), np.where(j == 2, 1, 2); T = np.cross(N, R.T[j]); s = np.where(np.abs((T * R.T[b]).sum(1)) > np.abs((T * R.T[e]).sum(1)), q[r, b], q[r, e]) * size + .45 * gap
        lit = (_hash(np.where(j == 0, np.round(x), ix), np.where(j == 1, np.round(y), iy), np.where(j == 2, np.round(q[:, 2]), iz), j + 7) < open); wide = .055 + .035 * lit; col = mix(col, H(dark), step(wide + .015, wide - .015, g) * .95)
        if leak: col = mix(col, H(leak), lit * step(.060, .035, g))
        z = (s / .40) % 1 - .5; long = .155; col = mix(col, H(dark), _bar(z - .07, .15, .03) * step(long + .03, long, g) * .8); return _used(P, N, c, mix(col, H(thread), _bar(z, .125, .03) * step(long, long - .025, g)), seed)
    return paint


@recipe(studs=("about",))
def quilt(base=SKY, second=COTTON, dark="#262b3e", knot=ROSE, size=1.0, grain=(0, 0, 1), about=None, n=8, printed=.30, seed=0):
    """Quilting: a soft pillow in every diamond, light on top and dark below, running stitches down the grooves, and a knot of wool where they cross.  Some of the pillows are cut from a second cloth.
    about=(x, y, z): n diamonds run round that line (a body, a sleeve).  quilted() gives a shape the same pillows; pass it the same settings."""
    def paint(P, N, c):
        a, b, w, e = _diamonds(P, N, size, grain, about, n); fa, fb = a % 1, b % 1; ia, ib = np.floor(a), np.floor(b); puff = np.sin(np.pi * fa) * np.sin(np.pi * fb); up = fa - fb
        col = np.where((_hash(ia, ib, seed) < printed)[:, None], H(second), H(base)) * (.82 + .30 * noise(P, 1.6, seed + 4))[:, None]; col = col * (.42 + .66 * puff ** .5 + .34 * up * puff ** .3)[:, None]; col = mix(col, np.minimum(col * 1.35 + .10, 1), step(.45, .75, puff) * step(.05, .35, up) * .6)
        da, db = np.minimum(fa, 1 - fa) * w, np.minimum(fb, 1 - fb) * w; g = np.minimum(da, db); s = np.where(da < db, fb, fa); col = mix(col, H(dark), step(.070, .025, g) * .9); col = mix(col, H(THREAD), step(.042, .022, g) * _bar((s * 3) % 1 - .5, .27, .04)); x = np.hypot(da, db); col = mix(mix(col, H(dark), step(.145, .11, x)), H(knot), step(.105, .08, x)); return _used(P, N, c, np.minimum(col, 1), seed, .3)
    return paint


def _diamonds(P, N, size, grain, about, n):
    """-> two diagonal counts (the first grows upwards, the second downwards), the width of a diamond in studs across the flats, distance to the seam between panels"""
    u, z, e = _cloth(P, N, grain, about); z = z / (size * 1.35)
    if about is not None: x = u / (2 * np.pi) * n; return x + z, x - z, size * .80, e * 0 + 9
    return u / size + z, u / size - z, size * .80, e


@recipe
def plush(base="#a897b0", dark="#58465e", tip="#eadfe6", backing="#b39c78", lock=.26, flow=(0, -.45, -.9), bald=.42, seed=0):
    """Toy plush: long pile in dark and pale strokes, all combed one way, worn down to the bare canvas in patches.  flow: the way it was stroked; lock: width of one lock in studs; bald: 0 to 1."""
    fl = unit(np.asarray(flow, F))

    def paint(P, N, c):
        W = np.stack([noise(P, 1.0, seed + 40 + i) for i in range(3)], 1) - .5; Q = P + .5 * W; Q = Q - .55 * (Q @ fl)[:, None] * fl; col = fillcol(P, base) * (.62 + .62 * fbm(P + .5 * W, 1.3, seed + 9, 2))[:, None]
        for z, (f, cc, amt) in enumerate(((1, dark, .8), (1, tip, .9), (1.25, tip, .6), (1.25, dark, .6))):
            D, i, gap = _near(Q, f / lock, seed + 11 * z); x, y, _ = _flat(D * F(f / lock), N, -fl); w = .15 * np.clip(.9 + y, 0, 1); col = mix(col, H(cc), step(w + .05, w - .03, np.abs(x + .15 * (i - .5) * y)) * step(.52, .40, np.abs(y)) * amt)      # each stroke is broad at the root and thin at the tip
        f = fbm(P, .72, seed + 15, 3) + .08 * c["edge"]; lo = .74 - .24 * bald; m = step(lo, lo + .012, f); u, w, _ = _cloth(P, N); a, b = (u / .19) % 1 - .5, (w / .19) % 1 - .5; net = H(backing) * (.50 + .62 * np.maximum(_bar(a, .28, .1) * .88, _bar(b, .28, .1)))[:, None]
        col = mix(col, H(dark) * .7, step(lo - .028, lo - .006, f) * .85); return _used(P, N, c, mix(col, net, m), seed, .3)
    return paint


def _clumps(P, f, seed, L):
    """Soft round lumps, f per stud, melting into each other: how much each spot faces the light L (-1..1), and how thick the wadding is there (0 in the hollows)."""
    q = P * F(f) + np.array([seed * 3.17 + .4, seed * 1.93 + .8, seed * 2.71 + .2], F); g = np.floor(q); t = (q - g).astype(F); i = g.astype(np.int32); T = sdf._T; H_ = np.zeros(len(P), F); G = H_.copy()
    for o in np.stack(np.meshgrid((-1, 0, 1), (-1, 0, 1), (-1, 0, 1), indexing="ij"), -1).reshape(-1, 3):
        k = (((i[:, 0] + o[0]) & 63) << 12) + (((i[:, 1] + o[1]) & 63) << 6) + ((i[:, 2] + o[2]) & 63); c = np.stack([T.take((k + s) & 262143) for s in (0, 7919, 104729)], 1); e = t - (o + .5 + (c - .5) * .8).astype(F); w = np.exp(-np.einsum("ij,ij->i", e, e) * 6); H_ += w; G += w * (e @ L)
    return np.clip(G / (H_ + .02) * 3.0, -1, 1), step(.12, .55, H_)


def _billow(P, clump, seed):
    """Height of soft clumps, 0 in the folds between them to 1."""
    f = 1 / clump; w = .28 * clump * (np.stack([noise(P, f * 1.4, seed + 40 + i) for i in range(3)], 1) - .5); return np.abs(2 * noise(P + w, f * .75, seed) - 1) ** .7 * .70 + np.abs(2 * noise(P + w, f * 1.7, seed + 1) - 1) ** .8 * .30


@recipe
def stuffing(base="#ccc6c0", shade="#8b8090", deep="#4a3c4c", leak=LEAK, clump=.80, glow=.40, seed=0):
    """Wadding pulled out of a toy: grey-white cotton in soft clumps, small ones on big ones, lit from above, and the night light deep down in the hollows.  glow: 0 to 1, how much of it comes through."""
    L = unit(v(.35, .25, .9))

    def paint(P, N, c):
        W = np.stack([noise(P, 1.5, seed + 40 + i) for i in range(3)], 1) - .5; a, ha = _clumps(P + .35 * clump * W, 1 / clump, seed, L); b, hb = _clumps(P + .20 * clump * W, 2.4 / clump, seed + 1, L); s = .50 + .36 * a + .24 * b + .20 * (hb - .7) + .34 * (ha - .8) + .08 * N[:, 2]
        col = mix(fillcol(P, deep), H(shade), step(-.05, .22, s)); col = mix(col, H(base), step(.20, .52, s)); col = mix(col, H("#fbf6ec"), step(.58, .92, s)); where = noise(P, .8, seed + 8)
        if leak: col = mix(col, H(leak), step(.64 - .30 * glow, .84 - .30 * glow, where) * step(.52, .20, ha + .25 * hb) * min(glow * 2, 1))
        col = mix(col, H(deep), np.clip(.22 * c["cav"] + .16 * (1 - c["ao"]), 0, .5)); col = np.minimum(col * (1 + .45 * c["cav"] + .45 * (1 - c["ao"]))[:, None], 1); return mix(col, H("#fffaf0"), .5 * c["edge"])      # soft wadding lets light into its own creases
    return paint


@recipe(studs=("about",))
def knit(base=SAGE, second=COTTON, dark="#39423a", stitch=.34, bands=(5, 2, 1, 2), grain=(0, 0, 1), about=None, n=14, seed=0):
    """Chunky knitting: columns of fat V stitches, with bands of a second wool.  bands: rows of the first colour, the second, and so on; () for one colour.  about=(x, y, z): n columns run round that line (legs, arms, necks, tongues)."""
    def paint(P, N, c):
        u, z, e = _cloth(P, N, grain, about); x = u / stitch if about is None else u / (2 * np.pi) * n; f = x % 1; m = np.abs(f - .5) * 2; y = z / stitch * 1.18 - .62 * m; row = np.floor(y); t = y - row; q = np.stack([m * 2 - 1, t * 2 - 1], 1); leaf = np.clip(1 - np.sqrt((q[:, 0] * .92) ** 2 + (q[:, 1] * .86) ** 2) ** 2.2, 0, 1)
        col = fillcol(P, base)
        if len(bands): E = np.cumsum(bands); k = row % E[-1]; col = np.where((np.searchsorted(E, k, side="right") % 2 == 1)[:, None], H(second), col)
        col = col * (.72 + .42 * leaf + .16 * (f < .5) * leaf)[:, None] * (.84 + .26 * noise(P, 1.8, seed))[:, None]; return _used(P, N, c, mix(col, H(dark), step(.34, .06, leaf) * .88), seed, .3)
    return paint


@recipe(studs=("about",))
def calico(base=COTTON, second=ROSE, kind="check", grain=(0, 0, 1), about=None, n=24, size=1.0, seed=0):
    """Printed cotton, faded.  kind: check (gingham), stripe (mattress ticking), dot, sprig (daisies), cord.  Linings, flaps, bows, aprons, empty skins.  size: of the print; about=(x, y, z): n checks, or one stripe for every three, run round that line."""
    def paint(P, N, c):
        u, w, e = _cloth(P, N, grain, about); u = u / (2 * np.pi) * round(n / 2) * 2 * .30 * size if about is not None else u; col = _print(kind, u, w, fillcol(P, base), fillcol(P, second), size); col = col * (.80 + .34 * fbm(P, 1.7, seed + 3, 2))[:, None]; return _used(P, N, c, col, seed, .5)
    return paint


@recipe(studs=("r",))                                       # c0 is always real studs
def button(base="#5d8a8c", second="#a9c4ba", dark="#1d1a22", thread=THREAD, c0=None, axis=(0, 1, 0), r=.4, holes=4, seed=0):
    """Glossy old button: marbled plastic with a raised rim, a hollow, and holes with thick thread through them.  c0, axis, r: the middle of the button, the way it faces and its radius; button_() passes them along by itself.  Without c0 it is only the marbled plastic."""
    M = frame(axis)

    def paint(P, N, c):
        w = fbm(P + .5 * noise(P, 1.3, seed + 3)[:, None], 1.5 if c0 is None else .9 / r, seed, 2); col = mix(fillcol(P, base), H(second), step(.50, .56, w) * step(.70, .64, w) * .75); col = col * (.85 + .3 * noise(P, 1.1, seed + 5))[:, None]
        if c0 is not None:
            q = (P - np.asarray(c0, F)) @ M; x, y = q[:, 0] / r, q[:, 1] / r; d = np.hypot(x, y); lit = x * .55 + y * .83; col = mix(col, H(dark), step(.09, .03, np.abs(d - .68)) * .55); col = mix(col, H("#ffffff"), step(.07, .02, np.abs(d - .86)) * step(.25, .65, lit) * .85); front = q[:, 2] > -.45 * r
            H_ = [(np.cos(a) * .27, np.sin(a) * .27) for a in np.pi * (2 * np.arange(holes) / holes + 1 / holes)]; h = np.min([np.hypot(x - a, y - b) for a, b in H_], 0); col = mix(col, H(dark), step(.155, .125, h) * front)
            if thread:
                for a, b in ([(H_[0], H_[2]), (H_[1], H_[3])] if holes == 4 else [(H_[0], H_[1])]): a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); e = (b - a) / L; t = (x - a[0]) * e[0] + (y - a[1]) * e[1]; o = np.abs((x - a[0]) * e[1] - (y - a[1]) * e[0]); m = front * (t > -.02) * (t < L + .02); col = mix(mix(col, H(dark), m * step(.14, .11, o) * .8), H(thread), m * step(.095, .070, o))
        else: g = np.clip(N @ unit(v(.45, .35, .82)), 0, 1); col = mix(col, H("#ffffff"), step(.93, .955, g) * .8)
        return lighten(mix(col, H(dark), .6 * c["cav"]), .6 * c["edge"], 1.4, .10)
    return paint


@recipe
def satin(base="#a96a7b", dark="#45263a", sheen="#fbe0d8", grain=(0, 0, 1), fold=.8, seed=0):
    """Prize ribbon and old velvet: long soft folds that run into each other, nearly black in the valleys, with a wide pale sheen on the side that looks up.  grain: the way the folds run; fold: studs from one to the next."""
    def paint(P, N, c):
        u, w, e = _cloth(P, N, grain); h = lambda d: noise(np.stack([(u + d) * 1.5 / fold + .35 * w, w * .42, u * 0], 1).astype(F), 1.0, seed) * .72 + noise(np.stack([(u + d) * 3.1 / fold - .5 * w, w * .8, u * 0 + 9], 1).astype(F), 1.0, seed + 1) * .28
        a = h(0); s = (h(.13 * fold) - a) * 5; col = mix(fillcol(P, dark), H(base), step(-.60, .22, s + 1.4 * (a - .5))); return _used(P, N, c, mix(col, H(sheen), step(.10, .62, s) * (.70 + .30 * step(.35, .6, a))), seed, .2)
    return paint


@recipe
def iron(base="#25222c", gold="#c9a453", bare="#77727c", rust="#6d4630", curl=.95, chips=.40, seed=0):
    """Sewing-machine iron: black japanned enamel with gold curls painted on it, half rubbed away, chipped to grey metal along the edges.  curl: studs from one to the next."""
    def paint(P, N, c):
        g = np.clip(N @ unit(v(.40, .30, .86)), 0, 1); col = fillcol(P, base) * (.85 + .35 * fbm(P, 1.2, seed, 2))[:, None]; col = mix(col, H("#7f86a3"), step(.80, .97, g) * .45)
        D, i, gap = _near(P, 1 / curl, seed + 3); x, y, off = _flat(D / F(curl), N, turn=0); s = np.where(i > .5, 1, -1); a = np.arctan2(y, x * s) + i * 20; r = np.hypot(x, y) + .12 * off; t = (a / (2 * np.pi) - r / .235) % 1; line = _bar(t - .5, .20 - .10 * step(.15, .42, r), .05) * step(.47, .43, r) * (r > .03); dot = step(.085, .060, np.abs(gap / curl)) * step(.70, .74, noise(P, 2.8 / curl, seed + 5))
        wear = step(.40, .47, fbm(P, 1.5, seed + 7, 3)); col = mix(col, H(gold) * (.75 + .5 * noise(P, 2, seed + 8))[:, None], np.maximum(line, dot) * wear * .95)
        f = fbm(P, 2.0, seed + 11, 3) + .32 * c["edge"]; lo = .82 - .22 * chips; m = step(lo, lo + .02, f); metal_ = mix(H(bare) * (.7 + .5 * noise(P, 5, seed + 13))[:, None], H(rust), step(.45, .62, fbm(P, 2.6, seed + 14, 2)) * .8); col = mix(mix(col, H("#0c0a10"), step(lo - .035, lo - .01, f) * .7), metal_, m); return mix(lighten(col, .4 * c["edge"], 1.5, .1), H("#0b090e"), .7 * c["cav"])
    return paint


@recipe(studs=("about",))
def thimble(base="#a8a29c", dark="#3a3440", light="#f2ece2", tarnish="#8a7350", dimple=.32, grain=(0, 0, 1), about=None, n=16, seed=0):
    """Thimble metal: silver gone yellow, pressed all over with rows of round dimples.  about=(x, y, z): n dimples in every row round that line."""
    def paint(P, N, c):
        u, z, e = _cloth(P, N, grain, about); s = dimple; x = u / s if about is None else u / (2 * np.pi) * n; y = z / (s * .90); r = np.floor(y); x = x + .5 * (r % 2); x, y = x - np.floor(x) - .5, y - r - .5; d = np.hypot(x, y); g = np.clip(N @ unit(v(.40, .35, .84)), 0, 1); col = fillcol(P, base) * (.58 + .62 * g)[:, None]; col = mix(col, H(tarnish), step(.48, .66, fbm(P, 1.3, seed, 3)) * .65); col = mix(col, H(light), step(.86, .95, g) * .6)
        fade = 1.0 if about is None else step(.09, .16, e * 2 * np.pi / n); pit = step(.38, .32, d) * fade; col = mix(col, H(light), step(.47, .43, d) * step(.30, .36, d) * step(.0, -.30, y) * .85 * fade); col = mix(col, H(dark), pit * (.55 + .40 * step(-.25, .30, y))); return mix(lighten(col, .7 * c["edge"], 1.4, .12), H(dark), .65 * c["cav"])
    return paint


@recipe
def nightlight(hot="#ffeae4", mid="#ff9fb8", cool="#c8637f", freq=.8, weave=.24, seed=0):
    """The night light inside, seen through thin cotton: pale rose, brightest where the lamp hangs, with the weave of the cloth dark against it.  weave: studs from thread to thread; 0 leaves it out (eyes, lamps)."""
    def paint(P, N, c):
        n = fbm(P, freq, seed, 2); col = mix(fillcol(P, mid), H(hot), step(.52, .78, n)); col = mix(col, H(cool), step(.44, .26, n) * .55)
        if weave: u, w, _ = _cloth(P + .10 * (noise(P, 1.2, seed + 3) - .5)[:, None], N); a, b = u / weave, w / weave; h = lambda t, s: .10 + .22 * _hash(np.floor(t), s + seed); t = np.maximum(step(1, .5, np.abs(a % 1 - .5) / h(a, 1)), step(1, .5, np.abs(b % 1 - .5) / h(b, 2))); col = mix(col, H(cool), t * step(.72, .40, n) * .62)
        return col
    paint.lit = 1.0; return paint


STYLE = Style("patchwork",
    dict(rose=ROSE, sky=SKY, butter=BUTTER, sage=SAGE, lilac=LILAC, cotton=COTTON, plum=PLUM, thread=THREAD, hot="#ffe9e2", mid=LEAK, cool="#b3566f"),
    dict(
        skin=("corduroy", dict(base="lilac")),
        skin2=("patchwork", {}),
        plate=("iron", {}),
        trim=("thimble", {}),
        cloth=("calico", dict(base="cotton", second="rose")),
        wood=("wood", dict(base="#875f68", dark="#382431", light="#d8b2ae")),
        bone=("felt", dict(base="cotton", holes=0, darns=0)),
        claw=("metal", dict(base="#a9a7b4", rust="#84614e", dark="#77737f", shine="#ffffff", rusty=.12, wear=.9)),
        dark=("plain", dict(base="#22161f")),
        rope=("rope", dict(base="#d8c6b0", dark="#5b3f4c", twist=2.2)),
        glow=("nightlight", dict(hot="hot", mid="mid", cool="cool")),
        eye=("nightlight", dict(hot="hot", mid="mid", cool="mid", freq=1.6, weave=0))),
    Look(ao=.60, cav=.45, edge=.25, top=.18, cool=(.98, .91, 1.04), relief=.6))


# ================================================================ shapes that several of the eight share
class Bits:
    """Ready pieces, each with its paint: [(shape, paint, settings for cr.add)].  Join them with +.  .put(cr, "Chest") adds them all; put(cr, "*UpperArm") writes the right side and copies it to the left."""
    def __init__(self, *items): self.items = [q if len(q) == 3 else (*q, {}) for q in items]

    def __add__(self, o): return Bits(*self.items, *o.items) if isinstance(o, Bits) else self
    __radd__ = __add__

    def put(self, cr, part, on=None, **kw):
        same = {}
        for s, p, k in self.items: same.setdefault((repr(p), repr(k)) if isinstance(s, mesh.Mesh) else id(s), []).append((s, p, k))
        for q in same.values(): s = q[0][0] if len(q) == 1 else sum((a[0] for a in q), None); (cr.pair if "*" in part else cr.add)(part, s, q[0][1], **{**(dict(on=on) if on else {}), **q[0][2], **kw})      # pieces with the same paint become one
        return self

    @property
    def tris(self): return sum(s.tris for s, _, _ in self.items if isinstance(s, mesh.Mesh))


def _even(path, gap=None, m=None, closed=False):
    """Points at even distances along a path."""
    P = np.asarray(path, float); P = np.concatenate([P, P[:1]]) if closed else P; S = np.r_[0, np.cumsum(np.linalg.norm(P[1:] - P[:-1], axis=1))]; m = m or max(int(round(S[-1] / gap)) + (not closed), 2); t = np.linspace(0, S[-1], m, endpoint=not closed); return np.stack([np.interp(t, S, P[:, i]) for i in range(3)], 1)


def loop(f, c, n, m=32, a=(0, 360), far=9.0):
    """The line where a flat cut through the point c, square to n, meets the surface of f: the course of a seam.  c lies inside f.  -> m points for stitches() and burst()
    a: from which angle to which.  0 is the front and 90 the top; on a level cut 90 is its right side; on a cut that faces forward 0 is the top and 90 its right side."""
    M = _round(n); w = np.radians(np.linspace(a[0], a[1], m, endpoint=abs(a[1] - a[0]) < 359.9)); D = (np.cos(w)[:, None] * M[:, 0] + np.sin(w)[:, None] * M[:, 1]).astype(F); r = np.arange(0, far, .04, dtype=F); Q = np.asarray(c, F) + D[:, None] * r[None, :, None]; d = chunked(f, Q.reshape(-1, 3).astype(F)).reshape(m, -1); out = d > 0; k = np.where(out.any(1), out.argmax(1), 1); k = np.maximum(k, 1); i = np.arange(m); t = d[i, k - 1] / (d[i, k - 1] - d[i, k] + 1e-9); return np.asarray(c, F) + D * (r[k - 1] + .04 * np.clip(t, 0, 1))[:, None]


def _round(n):
    """Axes of a cut square to n: where 0 and 90 degrees point, and n."""
    n = unit(np.asarray(n, F)); x = v(0, 1, 0) if abs(n[1]) < .8 else v(0, 0, 1); x = unit(x - n * (x @ n)); y = np.cross(n, x); y = y * np.sign(y[2] if abs(y[2]) > .5 else y[0]); return np.stack([x, y, n], 1).astype(F)


def seamed(f, *cuts, deep=.10, wide=.22):
    """f pulled in along its seams, so that it swells fat and soft between them.  cuts: flat cuts (point, direction), or functions that are 0 on the seam.  Paint it with sewn() and the same cuts.  deep, wide: studs."""
    G = [_cut(q) for q in cuts]

    def g(P):
        d = f(P); near = np.abs(d) < wide * 3
        if near.any(): Q = P[near]; d[near] = d[near] + deep * np.max([np.exp(-(h(Q)[0] / wide) ** 2) for h in G], 0)
        return d
    return g


def _cut(q):
    """-> function(P) giving the distance to the cut and studs along it."""
    if callable(q): return lambda P: (q(P), P[:, 0] * .5 + P[:, 1] * .7 + P[:, 2])
    c = np.asarray(q[0], F); M = frame(q[1]); return lambda P: (lambda e: (e[:, 2], np.arctan2(e[:, 1], e[:, 0]) * np.maximum(np.hypot(e[:, 0], e[:, 1]), .05)))((P - c) @ M)


def sewn(paint, *cuts, dark=PLUM, thread=THREAD, leak=None, gap=.40, long=.17, line=.05, where=None, k=1.0):
    """Paint for seamed(): a dark line along every cut with coarse stitches over it.  paint: a paint, such as st("skin", 3).  gap: from stitch to stitch; long: half a stitch; leak: a colour for light in the seam; where(P) -> 0..1 keeps it to one area.  k makes everything bigger (2 on a boss)."""
    G = [_cut(q) for q in cuts]

    def f(P, N, c):
        col = paint(P, N, c); on = np.clip(where(P), 0, 1) if where else 1.0
        for q, h in zip(cuts, G):
            d, s = h(P); d = d / np.sqrt(np.maximum(1 - (N @ unit(np.asarray(q[1], F))) ** 2, .05)) if not callable(q) else d; g = np.abs(d); col = col * (1 - .35 * on * step(6 * line * k, 0, g))[:, None]; col = mix(col, H(dark), step(line * 1.4 * k, line * .8 * k, g) * on)
            if leak: col = mix(col, H(leak), step(line * .8 * k, line * .3 * k, g) * on)
            z = ((s + .4 * d) / (gap * k)) % 1 - .5; col = mix(col, H(dark), _bar(z - .09, .17, .03) * step((long + .03) * k, long * k, g) * .8 * on); col = mix(col, H(thread), _bar(z, .14, .03) * step(long * k, (long - .03) * k, g) * on)
        return col
    f.lit = getattr(paint, "lit", 0); return f


def stitches(f, path, gap=.42, long=.36, r=.05, kind="whip", closed=False, wild=.25, seed=0):
    """Coarse thread standing up from the surface of f along a path, as a mesh of 20 triangles a stitch: for the places where the painted ones are not enough (faces, mouths, patches, big seams).  Paint it "rope" or a colour, with shadow=False on a face.
    kind: whip (slanting), ladder (straight across), cross (two each), run (along the path).  long: length of a stitch; r: half its thickness, not under .04 studs."""
    P = snap(f, _even(path, gap, closed=closed).astype(F)); m = len(P); out = None; rnd = np.random.default_rng(seed)
    for i, p in enumerate(P):
        n = normal(f, p); t = P[(i + 1) % m] - P[i - 1] if closed or 0 < i < m - 1 else P[1] - P[0] if i == 0 else P[-1] - P[-2]; t = unit(t - n * (t @ n)); s = np.cross(n, t); e = rnd.uniform(-wild, wild, 2)
        for d in dict(whip=[s + (.5 + e[0]) * t], ladder=[s + e[0] * .6 * t], cross=[s + .8 * t, s - .8 * t], run=[t + e[0] * .3 * s])[kind]: d = unit(d) * long * (.5 + .15 * e[1]); a, b = (snap(f, p + q * d, -.35 * r) for q in (-1, 1)); out = mesh.sweep([a, p + n * r * 1.7, b], [r * .75, r, r * .75], 4, ref=n) + out
    return out


BUTTONS = (("#4f8083", "#a9c4ba"), ("#c2a14f", "#ead79a"), ("#7d3f52", "#c98a90"), ("#d9cfb9", "#a3917c"), ("#4d5070", "#8f95b5"), ("#5c4636", "#a98660"))


def sew_on(f, p, r=.38, look=0, holes=4, n=12, lift=.0, tilt=(0, 0), thread=THREAD):
    """An odd old button sewn to the surface of f at p, with a raised rim, a hollow, and thick thread through its holes: Bits of about 10 * n triangles.  look: which of BUTTONS, or (colour, second colour); tilt: degrees it hangs loose.  Under .25 studs the holes are lost.  Put tufted() under it first."""
    q = snap(f, np.asarray(p, F)); d = normal(f, q); d = unit(frame(d) @ rot(tilt[0], tilt[1], 0) @ v(0, 0, 1)); h = .30 * r; a = q + d * (lift - .30 * h); b = q + d * (lift + h); m = mesh.lathe(a, b, [(0, .80 * r), (.45, r), (.86, .96 * r), (1, .82 * r), (.78, .66 * r)], n); base, two = BUTTONS[look % len(BUTTONS)] if isinstance(look, int) else look
    return Bits((m, ("button", dict(base=base, second=two, c0=tuple(float(x) for x in b), axis=tuple(float(x) for x in d), r=float(r), holes=holes, thread=thread)), dict(crease=50)))


def tufted(f, pts, r=.38, deep=.16, pleats=6):
    """f drawn in to a dimple at every point, with creases running out of it, as where a button is pulled tight through a cushion.  r: radius of the button that goes there (one number, or one for each point)."""
    C = np.asarray(pts, F).reshape(-1, 3); C = np.stack([snap(f, p) for p in C]); M = [frame(normal(f, p)) for p in C]; rs = np.ones(len(C)) * r

    def g(P):
        d = f(P)
        for c, m, r in zip(C, M, rs):
            i = np.nonzero(length(P - c) < r * 3.2 + deep)[0]
            if len(i): q = (P[i] - c) @ m; e = np.hypot(q[:, 0], q[:, 1]); w = .5 + .5 * np.cos(np.arctan2(q[:, 1], q[:, 0]) * pleats); d[i] = d[i] + deep * np.exp(-(np.maximum(e - r * 1.08, 0) / (.62 * r)) ** 2) + .40 * deep * w * w * np.exp(-((e - r * 1.55) / (r * .55)) ** 2)
        return d
    return g


def quilted(f, deep=.07, size=1.0, grain=(0, 0, 1), about=None, n=8):
    """f with the padded diamonds of the quilt recipe: give both the same size, grain, about and n.  With about it is about five times faster."""
    def g(P):
        d = f(P); i = np.nonzero(np.abs(d) < deep * 4)[0]
        if len(i): Q = P[i]; a, b, w, e = _diamonds(Q, unit(grad(f, Q, .03)).astype(F) if about is None else Q, size, grain, about, n); d[i] = d[i] + deep * (1 - 1.25 * (np.abs(np.sin(np.pi * a)) * np.abs(np.sin(np.pi * b))) ** .5)
        return d
    return g


class pad:
    """Two pieces of cloth sewn together round the edge and stuffed: a flat border, then a fat cushion.  Ears, tails, feet, felt teeth, flaps, whole flat animals, and empty skins.  It is a shape: cr.add("Ear", p, p.hem(st("skin"))).
    pts: outline [(x, z) ...] in its own upright plane, rounded off by itself (round_=False keeps the corners); c, R: where that plane stands (it faces +Y).  fat: half its thickness in the middle, studs; rim: width of the flat border; thin: half its thickness; soft: how far in from the border the cushion is full.
    slack: 0 stuffed tight to 1 empty, sunken and creased; bend: studs by which the far end (top or bottom) curls forward; lumpy: uneven stuffing."""
    def __init__(self, pts, fat=.30, rim=.09, thin=.055, soft=None, c=(0, 0, 0), R=None, slack=0.0, bend=0.0, lumpy=.04, round_=True, m=26, seed=0):
        p = np.asarray(pts, float); flat3 = lambda q: np.stack([q[:, 0], q[:, 1], q[:, 0] * 0], 1)
        if round_: p = _even(flat3(spline(np.concatenate([p[-2:], p, p[:3]]), 5)[10:10 + 5 * len(p)]), m=m, closed=True)[:, :2]
        self.pts = p.astype(F); self.c, self.R = np.asarray(c, F), None if R is None else np.asarray(R, F); self.fat, self.rim, self.thin, self.slack, self.bend, self.lumpy, self.seed = fat, rim, thin, slack, bend, lumpy, seed; self.mid = self.pts.mean(0)
        g = np.stack(np.meshgrid(*[np.linspace(self.pts[:, i].min(), self.pts[:, i].max(), 24) for i in (0, 1)]), -1).reshape(-1, 2).astype(F); self.deepest = float(-poly2(g, self.pts).min()); self.soft = 1; self.soft = soft or max(float(self._deep(g, poly2(g, self.pts)).max()) * .92 - rim, .05); self.tall = float(np.ptp(self.pts[:, 1]))

    def _in(self, P): q = local(P, self.c, self.R); q = q.copy(); q[:, 1] -= self.bend * ((q[:, 2] - self.mid[1]) / (self.tall / 2)) ** 2 * (q[:, 2] < self.mid[1] if self.bend > 0 else 1); return q

    def __call__(self, P):
        q = self._in(P); x = q[:, [0, 2]]; e = poly2(x, self.pts); t = np.clip((self._deep(x, e) - self.rim * .8) / self.soft, 0, 1); h = self.fat * np.sqrt(np.maximum(1 - (1 - t) ** 2, 0)); s = self.slack
        if s: h = h * (1 - .72 * s) + s * step(0, .25, t) * (.10 * np.sin(q[:, 2] * 5.2 + 2.6 * np.sin(q[:, 0] * 2.1 + self.seed)) * self.fat + .22 * self.fat * step(.75, .95, ridge(q * v(1, 0, 1), 1.3, self.seed + 3, 1)))
        h = h * (1 + self.lumpy * 4 * (noise(q, 1.6, self.seed) - .5)); return smax((np.abs(q[:, 1]) - self.thin - h) * .80, e, .05)

    def _deep(self, x, e):
        """Studs in from the edge, rounded off where two edges are equally near, so that no ridge runs down the middle."""
        i = np.nonzero(e < 0)[0]; out = np.zeros(len(x), F)
        if len(i):
            k = .16 * self.deepest; s = np.zeros(len(i), F); q = x[i]; ln = 0.0
            for a, b in zip(self.pts, np.roll(self.pts, -1, 0)): w = b - a; L = float(w @ w); t = np.clip((q - a) @ w / max(L, 1e-9), 0, 1); r = q - a - t[:, None] * w; s += np.exp(-np.sqrt((r * r).sum(1)) / k) * F(L ** .5); ln += L ** .5
            out[i] = np.minimum(-k * np.log(np.maximum(s / (2 * k), 1e-9)), -e[i] * 1.15)
        return out

    def path(self, y=0.0, inside=0.0):
        """The edge as points in space, for a cord: mesh.sweep(p.path(), .05, 5, True).  inside: studs in from the edge."""
        p = np.array(mesh._inset([tuple(a) for a in (self.pts if _area(self.pts) > 0 else self.pts[::-1])], inside)) if inside else self.pts; q = np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], 1); q[:, 1] += self.bend * ((q[:, 2] - self.mid[1]) / (self.tall / 2)) ** 2 * (q[:, 2] < self.mid[1] if self.bend > 0 else 1); return (q if self.R is None else q @ self.R.T) + self.c

    def piping(self, r=.06, n=5):
        """A round cord sewn into the edge, as a mesh.  10 triangles for each of the m points of the outline."""
        return mesh.sweep(self.path(), r, n, True)

    def hem(self, paint, dark=PLUM, thread=THREAD, gap=.36, w=.05, lining=None, k=1.0):
        """paint, with a row of blanket stitches along the border.  lining: another paint for the back."""
        def f(P, N, c):
            q = self._in(P); col = paint(P, N, c)
            if lining is not None: col = mix(col, lining(P, N, c), step(.02, -.02, q[:, 1]))
            e, s = _edge(q[:, [0, 2]], self.pts); e = -e; a = max(self.rim, .07 * k); col = mix(col, H(dark), step(a + .10 * k, a + .02 * k, e) * step(a - .06 * k, a, e) * .8); z = (s / (gap * k)) % 1 - .5; bar = np.maximum(_bar(z * gap, w, .012) * step(a + .09 * k, a + .06 * k, e), step(w * k, w * .5 * k, np.abs(e - a - .07 * k)) * 0); return mix(mix(col, H(dark), _bar(z * gap - w * .9, w, .02) * step(a + .11 * k, a + .07 * k, e) * .6), H(thread), bar)
        f.lit = 0; return f


def _area(p): return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def _edge(q, pts):
    """2D points -> distance to the outline (inside is negative) and studs along it."""
    best = np.full(len(q), 9e9, F); at = np.zeros(len(q), F); s0 = 0.0
    for a, b in zip(pts, np.roll(pts, -1, 0)): e = b - a; L = float(np.linalg.norm(e)); t = np.clip((q - a) @ e / max(L * L, 1e-9), 0, 1); d = np.hypot(*(q - a - t[:, None] * e).T); m = d < best; best = np.where(m, d, best); at = np.where(m, s0 + t * L, at); s0 += L
    return np.where(poly2(q, pts) < 0, -best, best), at


def strap(a, b, w0=.5, w1=None, face=(1, 0, 0), over=.10, **kw):
    """A pad() that reaches from one joint to the next, for long ears, empty skins and tongues made of several stiff pieces.  a, b: two neighbouring points, such as rig.size["ears"]["Right"][0:2] or rig.size["slack"][1:3].
    w0, w1: half its width at a and at b; face: the way its front looks; over: studs it goes on past both ends, so that the pieces overlap at the hinge.  The rest goes to pad: fat, rim, slack, seed ..."""
    a, b = np.asarray(a, float), np.asarray(b, float); w1 = w0 if w1 is None else w1; t = float(np.linalg.norm(b - a)) / 2 + over; return pad([(-.6 * w0, t), (.6 * w0, t), (w0, .6 * t), (w1, -.6 * t), (.6 * w1, -t), (-.6 * w1, -t), (-w1, -.6 * t), (-w0, .6 * t)], c=(a + b) / 2, R=frame(a - b, face), **kw)


def wad(pts, r=.32, out=(0, 0, 0), seed=0):
    """Wadding coming out of something at each of the points: a soft heap of clumps, as a shape to paint "stuffing".  out: which way it is pushed.  r: size of a heap; not under .22 studs."""
    rnd = np.random.default_rng(seed); B = [(np.asarray(p, float) + (np.asarray(out, float) * rnd.uniform(.1, .9) + np.clip(rnd.normal(size=3), -1.5, 1.5) * .40) * r * (i > 0), r * (rnd.uniform(.36, .56) if i else .66)) for p in np.asarray(pts, float).reshape(-1, 3) for i in range(9)]

    def g(P):
        d = None
        for c, q in B: e = sphere(P, c, q); d = e if d is None else smin(d, e, r * .24)
        return d + lumps(P, seed, .07 * r, 1.9 / r)
    return g


class burst:
    """A seam that has split.  It is f with a slit cut along the path, its lips rolled outwards and strained apart: cr.add("Chest", b, "skin"), then b.dress(cr, "Chest", "Glow_Belly") for the light deep inside, the last threads across it, and wadding pushed out of the ends.  For a second slit in the same part give burst() the first one as f.
    On anything that stands upright run it across the body or on a slant, as in loop(f, c, (.55, 0, .84), a=(-46, 34)), never straight up and down in the middle: a pink slit low on a belly looks like anatomy.
    path: 2 or more points on f, such as loop(f, c, n, a=(60, 120)); wide: half its width in the middle; deep: how far down the light lies; lip: height of the rolled edge."""
    def __init__(self, f, path, wide=.24, deep=.26, lip=.07):
        self.f = f; self.p = np.stack([snap(f, q) for q in _even(spline(path, 6) if len(path) > 2 else path, m=max(7, min(len(path) * 2, 17))).astype(F)]); self.wide, self.deep, self.lip = wide, deep, lip; self.S = np.r_[0, np.cumsum(np.linalg.norm(self.p[1:] - self.p[:-1], axis=1))]; self.L = float(self.S[-1])

    def width(self, t): return self.wide * np.maximum(np.sin(np.pi * np.clip(t, 0, 1)), 0) ** .55

    def _slit(self, P, d):
        """Distance to the edge of the slit, measured along the surface (inside is negative)."""
        best = np.full(len(P), 9e9, F); at = np.zeros(len(P), F)
        for a, b, s in zip(self.p, self.p[1:], self.S): e = b - a; L = float(np.linalg.norm(e)); t = np.clip((P - a) @ e / (L * L), 0, 1); r = length(P - a - t[:, None] * e); m = r < best; best = np.where(m, r, best); at = np.where(m, s + t * L, at)
        return np.sqrt(np.maximum(best * best - np.minimum(d * d, best * best), 0)) - self.width(at / self.L).astype(F)

    def _near(self, P): r = self.wide * 2 + self.deep + .3; return np.nonzero(((P > self.p.min(0) - r) & (P < self.p.max(0) + r)).all(1))[0]

    def __call__(self, P):
        d = self.f(P); i = self._near(P)
        if len(i): e = d[i]; s = self._slit(P[i], e); g = e - self.lip * np.exp(-((s - .05) / .09) ** 2); d[i] = sub(g, smax(s, -(e + self.deep), .03), .03)
        return d

    def light(self, P):
        """The shape of the glowing floor of the slit."""
        d = self.f(P); out = np.maximum(np.abs(d), .3) + .3; i = self._near(P)
        if len(i): e = d[i]; s = self._slit(P[i], e); out[i] = smax(smax(e + self.deep - .07, -(e + self.deep + .10), .02), s - .06, .02)
        return out

    def lace(self, gap=.40, r=.045, lost=.15, seed=0):
        """The threads that still hold, as a mesh of 20 triangles each."""
        rnd = np.random.default_rng(seed); m = max(int(self.L / gap), 2); out = None
        for i in range(m):
            t = (i + .5) / m; q = np.array([np.interp(t * self.L, self.S, self.p[:, k]) for k in range(3)], F); e = np.array([np.interp(min(t + .04, 1) * self.L, self.S, self.p[:, k]) - np.interp(max(t - .04, 0) * self.L, self.S, self.p[:, k]) for k in range(3)], F); n = normal(self.f, q); s = unit(np.cross(n, e) + unit(e) * rnd.uniform(.1, .6)); h = float(self.width(t)) + .16
            if rnd.random() < lost: continue
            a, b = (snap(self.f, q + k * s * h, -.02) for k in (-1, 1)); out = mesh.sweep([a, (a + b) / 2 + n * (self.lip + r * .6), b], [r, r * .85, r], 4, ref=n) + out
        return out

    def dress(self, cr, part, light="Glow_Seam", on=None, stuff=(0, 1), size=None, thread="rope", gap=.40, r=.045, seed=0):
        """Adds light, threads and wadding.  stuff: where wadding comes out, 0 to 1 along the slit; () for none."""
        kw = dict(on=on) if on else {}; add = cr.pair if "*" in part else cr.add; add(light, self.light, "glow", on=on or part, detail=.4); m = self.lace(gap, r, seed=seed)
        if m is not None: add(part, m, thread, shadow=False, **kw)
        if len(stuff): r_ = size or max(self.wide * 1.05, .24); P = [np.array([np.interp(np.clip(t, .12, .88) * self.L, self.S, self.p[:, k]) for k in range(3)]) for t in stuff]; add(part, wad([p - normal(self.f, p) * r_ * .25 for p in P], r_, seed=seed), "stuffing", detail=.5, **kw)
        return self


def link(a, b, r, neck=.30, pleats=9, fat=.42, sag=0.0, deep=.10, squash=1.0):
    """One stuffed length of cloth between two ties, a fat bolster gathered to a neck at both ends: sleeves, legs, tails, necks, arms of small prizes.  a, b: the ties, best put on the joints; r: radius of the belly; neck: of the gathered ends, as a share of r; fat: near 0 is a barrel, 1 a lemon; sag: studs its belly hangs down.  Put a tie() on each end."""
    a, b = np.asarray(a, F), np.asarray(b, F); L = float(np.linalg.norm(b - a)); M = frame(b - a)

    def g(P):
        q = (P - a) @ M; t = np.clip(q[:, 2] / L, 0, 1); bow = np.sin(np.pi * t); q = q - (np.array([0, 0, -sag], F) @ M) * (bow * bow)[:, None] if sag else q; x = np.hypot(q[:, 0], q[:, 1] / squash); e = np.minimum(q[:, 2], L - q[:, 2]); w = np.arctan2(q[:, 1], q[:, 0]); R_ = r * (neck + (1 - neck) * np.maximum(bow, 0) ** fat) - deep * r * np.exp(-(np.maximum(e, 0) / (.55 * r)) ** 2) * (.5 + .5 * np.cos(w * pleats + 2 * np.sin(w)))
        return smax((x - R_) * .72, -(e + neck * r * .7), .10 * r)
    return g


def tie(p, axis, r, cord=.07, turns=2, bow_=True, front=(0, 1, 0), n=10, seed=0):
    """Cord wound round a gathered neck and knotted in front, as a mesh (100 to 250 triangles).  r: radius of the neck (link: neck * its radius); bow_: loops and loose ends.  Paint "rope", "satin" or a colour."""
    M = frame(axis, front); p = np.asarray(p, float); u, y, z = M.T.astype(float); out = sum((mesh.ring(p + z * cord * 1.7 * (i - (turns - 1) / 2), r + cord * .55, cord, z, n, 4) for i in range(turns)), None); k = p + y * (r + cord * 1.6); out = out + mesh.ball(k, cord * 1.9, 6, 4); rnd = np.random.default_rng(seed)
    if bow_:
        for s in (-1, 1): e = rnd.uniform(.8, 1.25, 2) * cord * 9; out = out + mesh.sweep([k, k + u * s * .6 * e[0] + y * .35 * e[0] + z * .30 * e[0], k + u * s * e[0] + y * .25 * e[0] - z * .05 * e[0], k + u * s * .55 * e[0] + y * .30 * e[0] - z * .25 * e[0], k], cord * .75, 4) + mesh.sweep([k, k + u * s * .30 * e[1] + y * .3 * e[1] - z * .55 * e[1], k + u * s * .42 * e[1] + y * .15 * e[1] - z * 1.25 * e[1]], [cord * .8, cord * .75, cord * .95], 4)
    return out


def bow(c, R=None, s=1.0, droop=.35, seed=0):
    """A big, tired ribbon bow, as a mesh of about 270 triangles: two loops, a knot, and two forked ends hanging down.  It faces +Y and is about 2.4 * s studs wide.  Paint it "satin" or "cloth"."""
    rnd = np.random.default_rng(seed); out = mesh.ball((0, .10, 0), (.20, .20, .24), 7, 4)
    for q in (-1, 1):
        k = rnd.uniform(.88, 1.12); g = [(.05, .02, .13), (.45, .26, .27), (.92, .30, .38), (1.18, .12, .42), (1.05, -.10, .38), (.55, -.10, .26), (.05, .0, .13)]; out = out + mesh.sheet([[(q * x * k, y, -droop * (x / 1.2) ** 2 * .6 + z), (q * x * k, y + .03, -droop * (x / 1.2) ** 2 * .6), (q * x * k, y, -droop * (x / 1.2) ** 2 * .6 - z)] for x, y, z in g], .06)
        k = rnd.uniform(.85, 1.25); out = out + mesh.sheet([[(q * (.02 + .34 * t) - w * (1 + .5 * t), .10 + .10 * np.sin(3 * t + q), -1.25 * k * t - (.16 if abs(w) > .01 and t == 1 else 0)) for w in (-.13, 0, .13)] for t in (0, .5, 1)], .05)
    return out.at(c, R, s)


def rosette(c, axis=(0, 1, 0), r=.7, pleats=14, tails=True, look=("satin", dict(base="#8ca3c0", sheen="#eef3f6", dark="#4a5674"))):
    """A prize ribbon: a pleated ring round a big button, with two forked tails.  Bits of about 380 triangles."""
    M = frame(axis, (0, 0, 1)); R = np.stack([-M[:, 0], M[:, 2], M[:, 1]], 1); ring_ = lambda q, y, w: [(q * np.cos(np.pi * i / pleats), y + (w if i % 2 else -w), q * np.sin(np.pi * i / pleats)) for i in range(2 * pleats)]; m = mesh.loft([ring_(.40 * r, -.02, .01), ring_(r, .02 * r, .10 * r), ring_(r * 1.0, .10 * r, .10 * r), ring_(.42 * r, .16 * r, .02)])
    if tails:
        for q in (-1, 1): m = m + mesh.sheet([[(q * (.22 + .34 * t) * r + w * r * (1 + .3 * t), .02 * r + .05 * r * np.sin(4 * t), -(.45 + 1.55 * t) * r + (.22 * r if abs(w) < .01 and t == 1 else 0)) for w in (-.17, 0, .17)] for t in (0, .5, 1)], .05)
    b = np.asarray(c, F) + M[:, 2] * .30 * r; return Bits((m.at(c, R), look), (mesh.lathe(np.asarray(c, F) + M[:, 2] * .02, b, [(0, .40 * r), (.6, .46 * r), (1, .38 * r), (.8, .30 * r)], 12), ("button", dict(base=BUTTONS[1][0], second=BUTTONS[1][1], c0=tuple(float(x) for x in b), axis=tuple(float(x) for x in M[:, 2]), r=.46 * r)), dict(crease=50)))


HEADS = ("#d9cfc4", "#b8505f", "#c9ab52", "#4f8083", "#5a5f8a")


def pins(f, at, long=1.2, r=.045, head=.13, sink=.25, lean=.25, up=(0, 0, 0), bend=.0, seed=0):
    """Hat pins stuck into f, each with a glossy bead: Bits of about 70 triangles a pin.  at: a list of points, or (lo, hi, n) to scatter n of them inside a box.  long: studs that stick out (or a range (1, 2)); r: half the thickness, .04 or more so that it shows in black; lean: how crooked they stand; up: a direction they all tend to; bend: some of them are bent."""
    rnd = np.random.default_rng(seed); P = scatter(f, at[0], at[1], at[2], seed, gap=head * 2.4)[0] if len(at) == 3 and np.isscalar(at[2]) else np.stack([snap(f, np.asarray(p, F)) for p in at]); out = Bits()
    for i, p in enumerate(P):
        d = unit(normal(f, p) + rnd.normal(size=3) * lean + np.asarray(up, float)); L = long if np.isscalar(long) else rnd.uniform(*long); a, b = p - d * sink, p + d * L; m = (a + b) / 2 + rnd.normal(size=3) * bend * L; col = HEADS[rnd.integers(len(HEADS))]; out = out + Bits((mesh.sweep([a, m, b], [r * .7, r, r], 5), "claw"), (mesh.ball(b, head * rnd.uniform(.85, 1.2), 7, 4), ("button", dict(base=col, second=col, seed=3))))
    return out


def needle(a, b, r=.10, eye=True, thread=None):
    """A sewing needle from its blunt end a to its tip b, with a long eye: Bits.  thread: points of the wool pulled through the eye, starting anywhere.  Arms, teeth, claws, spears; paint "claw"."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); d = d / L; M = frame(d, (1, 0, .2)); x, y = M[:, 0].astype(float), M[:, 1].astype(float); h = min(.16 * L, 9 * r)
    if not eye: return Bits((mesh.lathe(a, b, [(0, r * .6), (.03, r), (.55, r * .85), (1, 0)], 7), "claw"))
    m = mesh.lathe(a + d * h * .92, b, [(0, r * .9), (.05, r * 1.05), (.55, r * .85), (1, 0)], 7) + mesh.sweep([a + d * h * .5 + (d * np.cos(t) * h * .5 + x * np.sin(t) * r * 1.05) for t in np.linspace(0, 2 * np.pi, 10, endpoint=False)], r * .42, 5, True, ref=y); out = Bits((m, "claw"))
    if thread is not None: out = out + Bits((mesh.sweep([a + d * h * .45 - y * r * 3, a + d * h * .45, a + d * h * .45 + y * r * 3] + [np.asarray(q, float) for q in thread], r * .38, 4), "rope"))
    return out


def patch(f, p, w=.9, h=.8, turn=0, paint=("cloth", {}), lift=.03, thick=.06, sewn_=True, r=.042, seed=0):
    """A scrap of other cloth sewn on over a hole: Bits of about 80 triangles, and 20 for each stitch round it.  It follows the surface of f."""
    q = snap(f, np.asarray(p, F)); n = normal(f, q); M = frame(n, (0, 0, 1)) @ rot(0, 0, turn); x, y = M[:, 0], M[:, 1]; rnd = np.random.default_rng(seed); j = rnd.uniform(-.07, .07, (4, 4, 2)); g = np.linspace(-.5, .5, 4); up = lambda a, b, i, k: snap(f, q + x * (a * w + j[i, k, 0]) + y * (b * h + j[i, k, 1]), lift + thick / 2)
    G = [[up(a, b, i, k) for k, a in enumerate(g)] for i, b in enumerate(g)]; out = Bits((mesh.sheet(G, thick), paint, dict(crease=60)))
    if sewn_: rim_ = [G[0][k] for k in range(4)] + [G[i][3] for i in (1, 2, 3)] + [G[3][k] for k in (2, 1, 0)] + [G[i][0] for i in (2, 1)]; out = out + Bits((stitches(lambda P: f(P) - lift - thick * .8, rim_, .34, .28, r, "ladder", True, seed=seed), "rope", dict(shadow=False)))
    return out


def cross_eye(p, n, r=.16, w=.045):
    """An eye that is only two crossed stitches, as a mesh of 40 triangles, for prizes that are not looking."""
    M = frame(n, (0, 0, 1)); p = np.asarray(p, float); return sum((mesh.sweep([p - M[:, 0] * r * s - M[:, 1] * r - M[:, 2] * w, p + M[:, 2] * w * 1.4, p + M[:, 0] * r * s + M[:, 1] * r - M[:, 2] * w], w, 4) for s in (-1, 1)), None)


def button_eyes(rig, pre="", width=1.0, size=1.25, r=None, n=10):
    """Eyes of a stuffed dog: lamps in the shape of buttons, with a dark cross of thread over each.  -> (the light for Glow_Eyes, the threads for the head).  Not for Aunt Treadle, and not on people at all."""
    P, q = shapes.eye_points(rig, pre, width); q = r or q * size * 1.25; L, T = None, None
    for s, p in zip((-1, 1), P):
        d = unit(v(s * .55, .80, .22)); a, b = p + d * q * .15, p + d * q * .75; L = mesh.lathe(a, b, [(0, q * .85), (.5, q), (1, q * .86), (.80, q * .62)], n) + L; M = frame(d, (0, 0, 1)); e = b - d * q * .10
        for x, y in ((1, 1), (1, -1)): T = mesh.sweep([e - (M[:, 0] * x + M[:, 1] * y) * q * .36 - d * q * .10, e + d * q * .16, e + (M[:, 0] * x + M[:, 1] * y) * q * .36 - d * q * .10], q * .12, 4) + T
    return L, T


PRIZES = ("bear", "rabbit", "duck", "fish", "star", "ball", "cat", "snail")


def prize(kind="bear", c=(0, 0, 0), R=None, s=1.0, cloth=None, second=None, seed=0, eyes=True):
    """One small prize nobody won, about 2 * s studs across, facing +Y: Bits with a sculpted body and crossed-stitch eyes.  kind: one of PRIZES; cloth, second: paints for the body and for ears, muzzle and tail.  Crowds of them make shoulders, bellies and heaps; let them sink into each other by a quarter."""
    c = np.asarray(c, F); s = F(s); cl = ("corduroy", "felt", "plush", "calico", "knit", "patchwork"); hue = (ROSE, SKY, BUTTER, SAGE, LILAC, COTTON); rnd = np.random.default_rng(seed + 31 * PRIZES.index(kind)); k = rnd.permutation(6); cloth = cloth or (cl[k[0]], {} if cl[k[0]] == "patchwork" else dict(base=hue[k[1]], seed=int(seed))); second = second or ("felt", dict(base=hue[k[2]], holes=0, darns=0)); L = lambda f: (lambda P: f(local(P, c, R) / s) * s * F(.95)); P3 = lambda q: c + (np.eye(3) if R is None else np.asarray(R, float)) @ (np.asarray(q, float) * s)
    if kind == "bear": body, more, E = lambda q: smin(ellipsoid(q, (0, 0, 0), (.86, .74, .78)), ellipsoid(sym(q), (.62, -.05, .62), (.30, .18, .30)), .07), lambda q: ellipsoid(q, (0, .62, -.20), (.38, .34, .28)), [(.32, .66, .16)]
    elif kind == "rabbit": body, more, E = lambda q: smin(ellipsoid(q, (0, 0, -.12), (.72, .66, .70)), pad([(.14, .40), (.10, 1.0), (.24, 1.62), (.46, 1.55), (.50, 1.0), (.38, .40)], .10, .04, .04, m=16)(q), .06), lambda q: smin(ellipsoid(q, (0, .56, -.30), (.28, .22, .20)), capsule(q, (-.28, -.02, .45), (-.62, .22, 1.05), .15, .20), .02), [(.28, .56, .04)]
    elif kind == "duck": body, more, E = lambda q: smin(smin(ellipsoid(q, (0, -.15, -.32), (.70, .86, .56)), sphere(q, (0, .30, .42), .48), .12), ellipsoid(q, (0, -.95, .02), (.22, .34, .14), rot(-28, 0, 0)), .12), lambda q: smin(ellipsoid(q, (0, .84, .34), (.30, .34, .08)), ellipsoid(sym(q), (.66, -.20, -.22), (.13, .46, .30)), .02), [(.24, .66, .60)]
    elif kind == "fish": body, more, E = lambda q: smin(ellipsoid(q, (0, .12, 0), (.42, .86, .64)), ellipsoid(q, (0, .92, -.02), (.20, .14, .20)), .06), lambda q: np.minimum(pad([(-.55, .50), (.12, .10), (.12, -.10), (-.55, -.50), (-.30, 0)], .08, .04, .05, m=14)(q[:, [1, 0, 2]] + v(.98, 0, 0)), pad([(-.35, 0), (0, .42), (.35, 0)], .06, .03, .05, m=10)(q[:, [1, 0, 2]] - v(0, 0, .56))), [(.36, .50, .20)]
    elif kind == "star": body, more, E = pad(mesh.star(5, 1.05, .52), .42, .06, .06, round_=True, m=30), None, [(.20, .42, .10)]
    elif kind == "ball": body, more, E, eyes = seamed(lambda q: sphere(q, (0, 0, 0), .84), ((0, 0, 0), (1, .2, 0)), ((0, 0, 0), (-.3, 1, .2)), ((0, 0, 0), (.1, -.2, 1)), deep=.07, wide=.10), None, [], False
    elif kind == "cat": body, more, E = lambda q: smin(ellipsoid(q, (0, 0, 0), (.88, .68, .70)), capsule(sym(q), (.50, 0, .45), (.66, 0, .95), .24, .05), .06), lambda q: ellipsoid(sym(q), (.16, .62, -.20), (.20, .16, .15)), [(.34, .60, .12)]
    else: body, more, E = lambda q: smin(smin(capsule(q, (0, -.75, -.62), (0, .62, -.58), .20, .26), capsule(q, (0, .60, -.55), (0, .74, .02), .24, .28), .1), capsule(sym(q), (.12, .72, .05), (.30, .84, .52), .07, .09), .05), lambda q: seamed(lambda w: ellipsoid(w, (0, -.18, .10), (.42, .74, .72)), ((0, -.18, .10), (1, 0, 0)), deep=.08, wide=.10)(q), [(.17, .93, .04)]
    out = Bits(([(L(body), cloth)] + ([(L(more), second)] if more else []), None, dict(detail=.7)))
    if eyes:
        for x, y, z in E:
            for q in (-1, 1): p = snap(lambda P: np.minimum(L(body)(P), L(more)(P)) if more else L(body)(P), P3((q * x, y, z))); out = out + Bits((cross_eye(p, normal(L(body), p), .13 * s, max(.032 * s, .03)), PLUM, dict(shadow=False)))
    return out


# ================================================================ starting rigs.  Lengths in studs, everything else in shares of the height
START = dict(sitter="sitter(shoulder=7.8)                       # it sits, and its root is Hips; brings its own walk, bite, howl and death",
             slack="slack(shoulder=5.2)                        # no hind legs: put a strap() on each of Slack1..3, along rig.size['slack']",
             treadle="treadle(height=12.5)                       # Body is the table on four iron legs; also sculpt Wheel (hub and radius in rig.size['wheel']) and Pedal, and feet down to the floor; brings its own death",
             flails="flails(height=11)                          # link() between the points of rig.size['links']; brings its own slam",
             crane="crane(height=10.5)                         # boom, chain, claw and prongs along rig.size['boom']; brings its own slam and sweep.  Add kind='boss' to Creature(...)")


def _layer(rig, fn): rig.layers = list(getattr(rig, "layers", ())) + [fn]; return rig


def _sm(t, a, b): return float(motion.ease(t, a, b))


def sitter(shoulder=7.8, width=1.0, neck=.7, head=1.0, bulk=1.0, tail=True, jaw=True):
    """A huge dog that sits: bottom on the floor, thighs spread, hind feet out in front of them, and two straight arms down to its fists.  Part names as in quadruped, but the root is Hips, and Chest rides on it (joint Spine).
    The ready-made clips would lift it on to four legs, so it brings SITTER_CLIPS along: shuffle, pounce, sit_howl and flop.  They keep the lowest point of Hips on the floor, whatever shape it has.
    width: how broad it sits (1.0 is about 1.1 times as wide as the shoulders are high)."""
    S = float(shoulder); X = S * width; g = Rig("quad", S); g.size = dict(shoulder=S, length=.8, width=width, leg=.68, hip=.32, belly=.34 * S, bulk=bulk, chest_y=.02 * S, hip_y=-.20 * S, head=.325 * S * head, paw=1.0, stance="sit")
    g.add("Root", None, (0, -.18 * S, .22 * S), "Hips", dict(x=(-70, 50), y=(-180, 180), z=(-60, 60)), r=.20 * S); g.add("Spine", "Root", (0, -.13 * S, .42 * S), "Chest", dict(x=(-95, 40), y=(-45, 45), z=(-35, 35)), r=.20 * S * min(bulk, 1.2))
    p = np.array([0, .08 * S, .86 * S]); q = p + [0, .17 * S * neck, .16 * S * neck]; hs = S * head; add_head(g, "Spine", p, q, q + np.array([0, .101, -.084]) * hs if jaw else None, r=(.14 * S * bulk, .115 * S * min(bulk, head ** .5), .046 * hs))
    g.limit("Neck", x=(-80, 70)).limit("Head", x=(-75, 75))
    if tail: g.add("Tail", "Root", (0, -.40 * S, .13 * S), limits=dict(x=(-70, 25), y=(-60, 60), z=(-30, 30)), r=.05 * S * bulk, dangle=dict(stiff=1.6, damp=.35, hang=0, max=25))
    for s, n in ((-1, "Left"), (1, "Right")):
        add_leg(g, n + "Front", "Spine", (s * .235 * X, .06 * S, .70 * S), (s * .25 * X, .02 * S, .435 * S), (s * .19 * X, .28 * S, .11 * S), (.11 * S * bulk, .085 * S * bulk, .072 * S * bulk), .13 * S, "Paw", phase=.30 if s < 0 else .52)
        add_leg(g, n + "Hind", "Root", (s * .26 * X, -.15 * S, .19 * S), (s * .435 * X, .05 * S, .23 * S), (s * .465 * X, .23 * S, .085 * S), (.12 * S * bulk, .09 * S * bulk, .065 * S * bulk), .16 * S, "Paw", phase=.94)
    g.clips = dict(SITTER_CLIPS); g.stands = ["Hips"]; return g


def _seat(rig, rot):
    """How far the whole sitting dog has to rise (or sink) so that its bottom rests on the floor."""
    return 0.0 if not getattr(rig, "hull", None) else -motion._low(rig, rig.solve({}, ((0, 0, 0), rot)), ["Hips"])


def _fold(rig, rot, most=-94.0, least=-20):
    """The angle of Spine at which the chest of a sitting dog touches the floor, or `most` if it never does."""
    return most if getattr(rig, "hull", None) is None else next((float(a) for a in range(least, int(most), -1) if motion._low(rig, rig.solve({"Spine": (a, 0, 0)}, ((0, _seat(rig, rot), 0), rot)), ["Chest"]) < .03), most)


def shuffle(rig, pace=1.0, stride=1.0, lift=1.0):
    """Walk for the rig sitter(): it plants one fist ahead, then the other, leans on them and hitches its whole bottom after them.  Nothing slides: the bottom and the hind feet rest on the floor until the hitch."""
    S = rig.H; T = 2.1 * pace * (S / 7.8) ** .5; dh, df = .70, .74

    def make(sink, reach):
        D = .40 * S * stride * reach

        def body(t):
            u = (t / T - .94) % 1; w = float(np.clip((u - dh) / (1 - dh), 0, 1)); k = w * w * (3 - 2 * w); z = -D * dh / 2 + D * u if u < dh else D * dh / 2 - D * dh * k; a = 2 * np.pi * t / T; up = np.sin(np.pi * w); jolt = np.exp(-9 * u) * np.sin(26 * u); r1, r2 = motion.bump(t / T, .02, .34), motion.bump(t / T, .24, .56)
            rot = np.array([-7 * up + 1.5 * jolt, 3.0 * (r1 - r2), 3.4 * (r1 - r2)]); return dict(pos=(.02 * S * (r1 - r2), _seat(rig, rot) + .055 * S * lift * up, z), rot=rot, Spine=(-7 - 13 * up + 5 * jolt - 5 * max(r1, r2), 8 * (r2 - r1), -3 * (r1 - r2)), Neck=(2 + 10 * up - 5 * jolt, 5 * (r1 - r2), 0), Head=(4 + 6 * up - 7 * jolt, 0, 4 * (r1 - r2)), Jaw=(-7 - 9 * up, 0, 0), Tail=(-10 * up, 9 * np.sin(a), 0))

        def feet(l, t): f = "Front" in l["name"]; return motion._step(rig, l, t, T, D * (df if f else dh), df if f else dh, (.17 if f else .055) * S * lift, 8 if f else 0, -.02 * S if f else 0)
        return motion.bake(rig, "walk", T, np.linspace(0, T, 45), body, feet, True, groundSpeed=round(D / T, 3), stridePerCycle=round(D, 3), dutyFactor=dh, events=motion._steps(rig, T, "PawDown")[::2] + [dict(t=round(.94 * T, 3), name="Thump", part="Hips")])
    return motion.fit(make, rig, "walk")


def pounce(rig, pace=1.0, reach=1.0):
    """Bite for the rig sitter(): it rears up on its bottom with both fists in the air, then drops on to them with its jaws in front."""
    S = rig.H; p = pace * (S / 7.8) ** .5; T = 3.5 * p; up, hit = 1.40 * p, 1.68 * p; fold = _fold(rig, (-9, 0, 0), -42); k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        f = .17 * S * reach * rc

        def feet(l, t):
            if "Front" not in l["name"]: return np.zeros(3), 0
            h, z = (float(motion.curve(t, k(q))[0]) for q in ([(.35, 0), (1.20, 1), (1.40, 1.04), (1.68, 0, "in"), (2.75, 0), (2.98, .22), (3.25, 0)], [(.35, 0), (1.40, .45), (1.68, -1, "in"), (2.75, -1), (3.25, 0)])); return np.array([.05 * S * l["side"] * h, .46 * S * h * rc, f * z]), -28 * min(h, 1)

        def body(t):
            s = 1.1 * np.sin(t * 40) * _sm(t, .7 * p, p) * (1 - _sm(t, 1.36 * p, 1.42 * p)); w = 7 * np.sin((t - hit) * 26) * _sm(t, 1.74 * p, 1.8 * p) * (1 - _sm(t, 2.1 * p, 2.5 * p))
            q = motion.tracks(t, rot=k([(0, 0), (1.2, 9), (1.4, 10), (1.68, -9, "in"), (2.4, -8), (3.5, 0)]), Spine=k([(0, -7), (.4, -12), (1.2, 13), (1.4, 15), (1.68, fold, "in"), (1.86, fold * .87), (2.4, fold * .89), (3.5, -7)]), Neck=k([(0, 2), (1.2, 12), (1.4, 12), (1.60, -4), (1.72, -26), (2.4, -24), (3.5, 2)]), Head=k([(0, 4), (1.2, -4), (1.4, -2), (1.60, 24), (1.72, 12), (2.4, 16), (3.5, 4)]), Jaw=k([(0, -7), (.5, -12), (1.3, -38), (1.62, -46), (1.70, 0), (2.3, 0), (3.5, -7)]), Tail=k([(0, 0), (1.3, -24), (1.7, 4), (3.5, 0)]))
            q["rot"] = q["rot"] + [0, s, 0]; q["Head"] = q["Head"] + [0, 0, w]; q["pos"] = np.array([0, _seat(rig, q["rot"]), 0]); return q
        return motion.bake(rig, "bite", T, motion.grid(T, (up, 1.86 * p), hit), body, feet, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.62 * p, 3), round(1.82 * p, 3)], events=[dict(t=round(.35 * p, 3), name="Growl"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = motion.fit(make, rig, "bite"); return motion.mark_hit(rig, A, hit, ["Head", "LeftFrontPaw", "RightFrontPaw"])


def sit_howl(rig, pace=1.0, up=30, up_head=34, gape=40):
    """Howl for the rig sitter(): it draws itself up on its fists and throws its head back."""
    p = pace * (rig.H / 7.8) ** .5; T = 3.8 * p

    def make(sink, rc):
        def body(t):
            u = t / p; k = float(motion.curve(u, [(0, 0), (1.1, 1), (2.8, 1), (3.8, 0)])[0]); s = np.sin(t * 31) * _sm(u, 1, 1.3) * (1 - _sm(u, 2.5, 2.8)); rot = np.array([5 * k, 0, 0]); return dict(pos=(0, _seat(rig, rot), 0), rot=rot, Spine=(-7 + 11 * k * rc + .3 * s, 0, 0), Neck=(2 + up * k + .5 * s, 0, 0), Head=(4 + up_head * k + .8 * s, 0, 0), Jaw=motion.curve(u, [(0, -7), (.8, -8), (1.25, -gape), (2.6, -gape * .9), (3.0, -8), (3.8, -7)]), Tail=(-14 * k, 0, 0))
        return motion.bake(rig, "howl", T, np.linspace(0, T, 28), body, lambda l, t: (np.zeros(3), 0), events=[dict(t=round(1.2 * p, 3), name="HowlStart"), dict(t=round(2.7 * p, 3), name="HowlEnd")])
    return motion.fit(make, rig, "howl")


def flop(rig, pace=1.0, lean=3):
    """Death for the rig sitter(): it sways, its arms fly out from under it, and it folds forward over its own belly on to its chin.  How far it folds is worked out from its shape."""
    S = rig.H; p = pace * (S / 7.8) ** .5; T = 4.0 * p; k = lambda q: [(a * p, *b) for a, *b in q]; f0, f1 = 1.25, 2.05; end = np.array([-4.0, 0, lean]); flat = _fold(rig, end)

    def feet(l, t):
        if "Front" not in l["name"]: return np.zeros(3), 0
        h = _sm(t / p, f0 + (.05 if l["side"] > 0 else 0), f1 - .1); return np.array([l["side"] * .16 * S * h, .10 * S * np.sin(np.pi * h), -.30 * S * h]), 0, -l["side"] * 14 * h

    def body(t):
        q = motion.tracks(t, rot=k([(0, 0), (.4, (5, 4, 3)), (1.0, (1, -4, -4)), (1.25, (0, 0, -2)), (2.05, end, "in"), (T / p, end)]), Spine=k([(0, -7), (.35, 12), (1.0, (-4, -6, -5)), (1.25, -10), (2.05, (flat, 0, 0), "in"), (2.25, (flat + 4, 0, 0)), (2.45, (flat, 0, 0), "in"), (T / p, (flat, 0, 0))]), Neck=k([(0, 2), (.35, 24), (1.0, (6, 8, 6)), (1.25, 10), (2.05, 26), (2.6, (4, 10, 6)), (T / p, (4, 10, 6))]), Head=k([(0, 4), (.35, 26), (1.25, 4), (2.05, 34), (2.6, (20, 6, 22)), (T / p, (20, 6, 24))]), Jaw=k([(0, -7), (.4, -36), (1.3, -14), (2.1, -26), (2.4, -10), (T / p, -14)]), Tail=k([(0, 0), (.4, -24), (T / p, 0)]))
        q["pos"] = np.array([0, _seat(rig, q["rot"]), 0]); return q
    return motion.bake(rig, "death", T, motion.grid(T, (f0 * p, f1 * p), (f1 * p, 2.6 * p), n=30), body, feet, down=lambda t: _sm(t, f0 * p, f1 * p), holds=True, legsGiveWay=round(f0 * p, 3), events=[dict(t=round(f1 * p, 3), name="ChestHitsGround"), dict(t=round(2.6 * p, 3), name="BodyDown"), dict(t=round(3.1 * p, 3), name="FadeGlow")])[0]


SITTER_CLIPS = dict(walk=shuffle, bite=pounce, howl=sit_howl, death=flop)


def slack(shoulder=5.2, pads=3, length=1.0, **kw):
    """The front half of a dog on two front legs, dragging an empty back half: `pads` flat pieces, hinged one behind the other, that slide over the floor after it.  Parts Slack1, Slack2 ...; Hips is only the short, round end of the stuffed half, and there are no hind legs and no Tail.
    rig.size["slack"]: the points along the empty half, one more than there are pads; strap() between two of them makes a pad.  The clips simulate it like a rope (rig.rope), so any flat shape will follow.  length: how long the empty half is.  Everything else as in quadruped."""
    g = quadruped(**{**dict(shoulder=shoulder, length=.92, width=.77, leg=.62, neck=.8, neck_up=8, stance="bear", bulk=1.15, head=1.05), **kw}); S = g.size["shoulder"]; Y = S * g.size["length"]; [g.drop(q) for q in ("Tail", "LeftHindUpper", "RightHindUpper")]; g.move("Spine", (0, -.10 * Y, .63 * S)); a = np.array([0, -.36 * Y, .44 * S]); P = [a, a + [0, -.24 * S * length, -.24 * S]] + [np.array([0, a[1] - (.24 + .92 * (i + 1) / (pads - 1)) * S * length, .055 * S]) for i in range(pads - 1)]
    g.size["hip_y"] = -.31 * Y; g.size["slack"] = [tuple(float(x) for x in q) for q in P]; return g.rope("Slack", "Spine", P, r=.09 * S)


def treadle(height=12.5, table=(.52, .27), top=.33, wheel=.115, side=1, **kw):
    """A figure that grows out of the table of a treadle sewing machine and walks on its four iron legs.  Body is the table with its frame.  Below it hang Wheel (the flywheel) and Pedal, which a layer turns and rocks in every clip: evenly in the walk, racing in an attack, running down in a death.  It brings its death tip_over along: with the ready-made one the table would come to rest on top of its own wheel.
    table: width and depth of the table as shares of the height; top: height of the table top; wheel: radius of the flywheel; side: 1 has it on the creature's right.  rig.size["wheel"] = (hub, radius).
    Legs are LeftFront, RightFront, LeftHind, RightHind + Upper, Lower, Foot, so cr.pair("*FrontUpper", ...) does two at once.  The rest goes to upper_body: arm, shoulders, hunch, head, bulk, neck_len ..."""
    H = float(height); W, D = table[0] * H / 2, table[1] * H / 2; bz = top * H; g = Rig("multi", H); g.size = dict(height=H, body=bz, reach=float(np.hypot(W, D)), hips=W * .8, knee=.18 * H, thin=1.0)
    g.add("Root", None, (0, 0, bz - .03 * H), "Body", dict(x=(-60, 60), y=(-180, 180), z=(-60, 60)), r=.07 * H)
    for s, n in ((-1, "Left"), (1, "Right")):
        for e, o in (("Front", 1), ("Hind", -1)):
            x, y = s * .84 * W, o * .74 * D; add_leg(g, n + e, "Root", (x, y, bz - .035 * H), (x + s * .035 * H, y + o * .030 * H, .185 * H), (x + s * .010 * H, y + o * .012 * H, .055 * H), (.034 * H, .028 * H, .026 * H), .015 * H, phase=(0.0 if s * o < 0 else .5) + (.06 if o < 0 else 0))
    hub = (side * .60 * W, -.10 * D, wheel * H + .045 * H); g.add("Wheel", "Root", hub, limits=dict(x=(-3600, 3600), y=(0, 0), z=(0, 0)), r=.02 * H, open=True); g.add("Pedal", "Root", (0, .10 * D, .075 * H), limits=dict(x=(-26, 26), y=(0, 0), z=(0, 0)), r=.02 * H, open=True); g.size["wheel"] = (hub, wheel * H)
    q = {**dict(shoulders=.150, arm=.40, head=.95, hunch=.35, bulk=.95, neck_len=.4), **kw}; upper_body(g, "Root", (0, -.02 * H, bz + .045 * H), _top(H, q["head"], q["hunch"], q["neck_len"]), q["shoulders"] * H, q["arm"] * H, **{k: x for k, x in q.items() if k not in ("shoulders", "arm")})

    def run(name, t, T, pose):
        u = t / T; w, d = (-720 * u, 4 * np.pi * u) if name == "walk" else (150 * np.sin(5 * np.pi * u) * (1 - u) ** 2, 10 * np.pi * u) if name == "stagger" else (-1080 * (1 - (1 - u) ** 3), 6 * np.pi * (1 - (1 - u) ** 3)) if name == "death" else (-1080 * _sm(u, 0, 1), 6 * np.pi * _sm(u, 0, 1)); pose["Wheel"] = np.array([w, 0, 0.0]); pose["Pedal"] = np.array([15 * np.sin(d) * (1 - .8 * u if name == "death" else 1), 0, 0])
    g.clips = dict(death=tip_over); return _layer(g, run)


def tip_over(rig, pace=1.0, lean=4):
    """Death for the rig treadle(): the front legs give way and the whole machine tips over forwards, so that the figure measures its length on the floor.  The front legs end up stretched out behind it, and the hind legs drop to the floor beside them."""
    H = rig.H; p = pace * (H / 11) ** .5 * 1.05; T = 4.4 * p; k = lambda q: [(a * p, *b) for a, *b in q]; f0, f1 = 1.2, 2.05; end = np.array([-84.0, 0, lean]); hull = getattr(rig, "hull", None); flat = 0.0; crook = {}
    if hull is not None: y = -motion._low(rig, rig.solve({}, ((0, 0, 0), end)), ["Body"]); flat = next((float(a) for a in range(40, -46, -1) if motion._low(rig, rig.solve({"Waist": (a, 0, 0)}, ((0, y, 0), end)), ["UpperTorso"]) < .02), -45.0)
    for i, l in enumerate(rig.legs):
        hind = "Hind" in l["name"]; pose = lambda a, l=l, s=l["side"]: {l["up"]: (a, 0, (14 if hind else 2) * s), l["low"]: (0 if hind else -1.25 * a, 0, 0), l["foot"]: (0, 0, 0)}; low = lambda a: motion._low(rig, rig.solve(pose(a), ((0, y, 0), end)), [rig.j[l[q]]["part"] for q in ("low", "foot")])
        crook.update(pose(0 if hull is None else next((a for a in range(0, 100, 2) if low(a) < .06), 60) if hind else next((a for a in range(20, -40, -2) if low(a) > -.02), -40)))
    j = rig.j[rig.order[0]]["pos"]; f = np.mean([rig.j[l["foot"]]["pos"] for l in rig.legs if "Front" in l["name"]], 0) - j; pin = lambda rot: np.array([0, 0, 1.0 * float(f[2] - (euler(rot) @ f)[2])])              # it turns over its front feet

    def body(t):
        q = fall(t); q["pos"] = q["pos"] + pin(q["rot"]); return q

    def fall(t): return motion.tracks(t, pos=k([(0, (0, -.03 * H, 0)), (.45, (0, -.02 * H, 0)), (1.0, (0, -.035 * H, 0)), (T / p, (0, -.035 * H, 0))]), rot=k([(0, 0), (.45, (5, 5, 2)), (1.0, (-3, -5, -3)), (1.2, (-5, -3, -2)), (2.05, end, "in"), (2.22, end + [5, 0, 0]), (2.42, end, "in"), (T / p, end)]), Waist=k([(0, -8), (.45, (15, 10, 0)), (1.0, (-4, -12, -4)), (1.3, (6, 0, 0)), (2.05, (flat, 0, 0), "in"), (T / p, (flat, 0, 0))]), Neck=k([(0, 5), (.45, -12), (1.0, (16, 12, 5)), (1.5, 24), (2.05, 40), (2.6, (26, 34, 0)), (T / p, (26, 36, 0))]), Head=k([(0, 0), (1.5, 14), (T / p, 0)]), Jaw=k([(0, -6), (.45, -34), (2.05, -24), (T / p, -14)]),
                                 ArmR=k([(0, (6, 0, 12)), (.45, (46, 0, 48)), (1.0, (30, 0, 36)), (1.5, (90, 0, 30)), (2.05, (150, 0, 34)), (T / p, (150, 0, 40))]), ArmL=k([(0, (6, 0, 12)), (.45, (34, 0, 56)), (1.0, (44, 0, 32)), (1.5, (80, 0, 36)), (2.05, (126, 0, 54)), (T / p, (126, 0, 60))]), ElbowR=k([(0, 24), (.45, 50), (1.5, 40), (2.05, 16), (T / p, 8)]), ElbowL=k([(0, 24), (.45, 60), (1.5, 46), (2.05, 20), (T / p, 10)]), WristR=k([(0, 6), (T / p, 0)]), WristL=k([(0, 6), (T / p, 0)]))
    return motion.bake(rig, "death", T, motion.grid(T, (f0 * p, f1 * p), (f1 * p, 2.5 * p), n=30), body, lambda l, t: (np.zeros(3), 0), settle=lambda t: 1.0, fold=lambda t: (_sm(t, f0 * p, (f0 + .35) * p), crook), holds=True, legsGiveWay=round(f0 * p, 3), events=[dict(t=0.0, name="Hit"), dict(t=round(f0 * p, 3), name="Topples"), dict(t=round(f1 * p, 3), name="BodyDown"), dict(t=round(2.7 * p, 3), name="FadeGlow"), dict(t=round(T, 3), name="End")])[0]


def flails(height=11.0, links=3, end=.10, **kw):
    """A round man on short legs whose sleeves go on past his hands: after each Hand come `links` swinging pieces, LeftLink1 ... and RightLink1 ..., that lag behind the arm like flails.
    rig.size["links"]["Right"]: the points along the sleeve from the hand to its loose end, one more than there are links.  end: how high the loose end hangs over the floor.  It brings FLAIL_CLIPS along: the slam brings both flails down at once, and the links crack forwards like whips.  Everything else as in humanoid."""
    H = float(height); g = humanoid(**{**dict(height=H, legs=.27, arms=.60, shoulders=1.24, hunch=.30, stance=1.30, bulk=1.15, head=1.0, foot=1.05), **kw}); g.size["links"] = {}
    for a in g.arms:
        s, n = a["side"], "Left" if a["side"] < 0 else "Right"; w = g.at(a["wr"]); b = w + [s * .02 * H, .02 * H, -.055 * H]; e = np.array([w[0] + s * .05 * H, w[1] + .03 * H, end * H]); P = [b + (e - b) * i / links for i in range(links + 1)]; g.size["links"][n] = [tuple(float(x) for x in q) for q in P]
        for i in range(links): g.add("%sLink%d" % (n, i + 1), a["wr"] if i == 0 else "%sLink%d" % (n, i), P[i], limits=dict(x=(-110, 110), y=(-60, 60), z=(-80, 80)), r=.040 * H, dangle=dict(stiff=1.9 + .1 * i, damp=.50, hang=.40, max=75, gain=.40))

    def whip(name, t, T, pose):
        k = motion.curve(t / T, [(0, (0, 0)), (.26, (0, 0)), (.40, (-24, -20)), (.468, (92, 20), "in"), (.50, (62, 14)), (.62, (48, 13)), (.72, (48, 13)), (.86, (0, 0))]) if name == "slam" else (0, 0)
        for a in ("Left", "Right"):
            for i in range(links): pose["%sLink%d" % (a, i + 1)] = np.array([k[1 if i else 0], 0, 0.0])
    g.clips = dict(FLAIL_CLIPS); return _layer(g, whip)


def flail_slam(rig, **kw):
    """The ready-made slam with both arms for the rig flails(), with the hit measured on the links alone, at the moment they are stretched out on the floor in front of him (a little after the fists have come down)."""
    A = motion.slam(rig, **{"arm": "Both", "bend": .38, **kw}); t0 = A["hitTime"]; L = [p for p in rig.parts if "Link" in p]; far = lambda t: -float(np.percentile(motion._strikes(rig, A, t, L)[:, 2], 10)); t = max(np.arange(t0, t0 + .36, .02), key=far); t = next(u for u in np.arange(t0, t + .01, .02) if far(u) > .93 * far(t))
    A["hitTime"] = round(float(t), 3); A["hitWindow"] = [round(t0 + .4 * float(t - t0), 3), round(float(t) + .12, 3)]
    for e in A["events"]:
        if e["name"] == "Slam": e["t"] = A["hitTime"]
    return motion.mark_hit(rig, A, A["hitTime"], L)


FLAIL_CLIPS = dict(slam=flail_slam)


def crane(height=10.5, reach=.90, chain=.17, claw=.13, prongs=3, **kw):
    """A stout four-legged boss with a crane for a trunk.  From its forehead rises Boom1, from the bend Boom2 runs forward, and from its tip hang Chain1, Chain2 and Claw, with Prong1 ... round the claw.  The prongs open and close by themselves in the attacks.
    height: the top of the boom; the back is about .60 of that.  reach: how far the tip is in front of the middle; chain, claw: their lengths; all in shares of the height.
    rig.size["boom"] = [foot, bend, tip, middle of the chain, top of the claw, tips of the prongs]; rig.size["prongs"] = [(hinge, tip), ...].  It brings CRANE_CLIPS along: claw_drop as the slam and claw_swing as the sweep, in place of the stomp and the bite.  Everything else as in quadruped."""
    H = float(height); g = quadruped(**{**dict(shoulder=.60 * H, length=.92, width=1.18, leg=.50, hip=.98, neck=.45, neck_up=12, head=1.12, stance="column", bulk=1.30, paw=1.05), **kw}); g.H = H; g.size["height"] = H; h = g.at("Head"); tip = np.array([0, reach * H, .90 * H]); P = [h + [0, .11 * H, .10 * H], np.array([0, h[1] + .24 * H, .95 * H]), tip, tip - [0, 0, chain * H / 2], tip - [0, 0, chain * H], tip - [0, 0, (chain + claw) * H]]; g.size["boom"] = [tuple(float(x) for x in q) for q in P]
    g.add("Boom1", "Head", P[0], limits=dict(x=(-95, 60), y=(-60, 60), z=(-25, 25)), r=.055 * H); g.add("Boom2", "Boom1", P[1], limits=dict(x=(-95, 100), y=(-50, 50), z=(-25, 25)), r=.042 * H); sw = dict(damp=.30, hang=1, max=85, plumb=True, gain=.15)
    for n, par, at, st in (("Chain1", "Boom2", P[2], .70), ("Chain2", "Chain1", P[3], .75), ("Claw", "Chain2", P[4], .80)): g.add(n, par, at, limits=dict(x=(-120, 120), y=(-60, 60), z=(-120, 120)), r=.022 * H, dangle=dict(stiff=st, **sw), open=True)
    g.size["prongs"] = []; ax = []
    for i in range(prongs):
        a = np.pi / 2 + 2 * np.pi * i / prongs; d = np.array([np.cos(a), np.sin(a), 0]); at = P[4] + d * .035 * H - [0, 0, .035 * H]; g.add("Prong%d" % (i + 1), "Claw", at, limits=dict(x=(-60, 60), y=(-60, 60), z=(-60, 60)), r=.018 * H, open=True); g.size["prongs"].append((tuple(float(x) for x in at), tuple(float(x) for x in P[5] + d * .02 * H))); ax.append(b2r(np.cross([0, 0, -1.0], d)))

    tilt = [float(np.degrees(np.arctan2((b - a)[2], (b - a)[1]))) for a, b in (P[:2], P[1:3])]

    def grab(name, t, T, pose):
        m = getattr(g, "claw_at", {}).get(name); o = 14 + 5 * np.sin(4 * np.pi * t / T) if m is None else float(motion.curve(t, [(0, 14), (.8 * m[0], 46), (m[0], 48), (m[1], 48 if name == "slam" else 30), (m[1] + .12, 2 if name == "slam" else 30), (min(m[1] + 1.0, .9 * T), 4 if name == "slam" else 24), (T, 14)])[0])
        for i, x in enumerate(ax): pose["Prong%d" % (i + 1)] = to_euler(axis_rot(x, o))
        if name == "death": k = _sm(t, .22 * T, .52 * T); x = sum(float(np.ravel(pose.get(j, 0))[0]) for j in ("Neck", "Head")); pose["Boom1"] = np.array([(-24 - tilt[0] - x) * k, 8 * k, 0]); pose["Boom2"] = np.array([min(24 + tilt[0] - tilt[1], 98) * k, 10 * k, 0])       # it comes to lie stretched out on the floor
        elif name in ("walk", "stagger"): w = 1 if name == "walk" else 1 - t / T; pose["Boom1"] = np.array([2.5 * np.sin(4 * np.pi * t / T + 1) * w, 0, 0]); pose["Boom2"] = np.array([2.5 * np.sin(4 * np.pi * t / T + .3) * w, 0, 0])
    g.clips = dict(CRANE_CLIPS); return _layer(g, grab)


def _claw_parts(rig): return ["Claw"] + [p for p in rig.parts if p.startswith("Prong")]


def claw_drop(rig, pace=1.0):
    """Slam for the rig crane(): the boom rears up with the claw wide open, then comes down until the claw smashes on to the floor, where it snaps shut.  How far the boom has to come down is worked out."""
    H = rig.H; p = pace * (H / 11) ** .5; up, hit = 1.7 * p, 2.02 * p; rel = hit + .75 * p; T = rel + 1.5 * p; L = motion.scale(rig); rig.claw_at = {**getattr(rig, "claw_at", {}), "slam": (up, hit)}

    def make(sink, rc, b=40.0):
        def body(t):
            y = -.10 * L - sink; return motion.tracks(t, pos=[(0, (0, y, 0)), (.5 * up, (0, y - .15 * L, .30 * L)), (up, (0, y - .05 * L, .55 * L)), (hit, (0, y - .30 * L, -.35 * L), "in"), (rel, (0, y - .26 * L, -.30 * L)), (T, (0, y, 0))], rot=[(0, 0), (up, 6), (hit, -5, "in"), (rel, -5), (T, 0)], Neck=[(0, -4), (up, 14), (hit, -10, "in"), (rel, -10), (T, -4)], Head=[(0, 3), (up, 8), (hit, -4, "in"), (rel, -4), (T, 3)], Jaw=[(0, -6), (up, -34), (hit, -4), (T, -6)], Tail=[(0, 0), (up, -20), (hit, 16), (T, 0)],
                                                      Boom1=[(0, 0), (.4 * up, -6), (up, 24), (hit, -b, "in"), (hit + .3 * p, 9 - b), (rel, 9 - b), (rel + .7 * p, -.35 * b), (T, 0)], Boom2=[(0, 0), (.4 * up, -4), (up, 34), (hit, .10 * b, "in"), (rel, .10 * b), (T, 0)])
        return motion.bake(rig, "slam", T, motion.grid(T, (up, hit + .1 * p), hit), body, lambda l, t: (np.zeros(3), 0), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(hit - .06 * p, 3), round(hit + .12 * p, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=round(up, 3), name="Swing"), dict(t=round(hit, 3), name="Slam"), dict(t=round(rel, 3), name="Release"), dict(t=round(T, 3), name="Recovered")])
    for b in range(10, 81, 5):
        A = motion.fit(lambda s, r: make(s, r, float(b)), rig, "slam"); low = motion._low(rig, rig.solve(*motion.sample(A, hit)), _claw_parts(rig))
        if low < .25 or not getattr(rig, "hull", None): break
    else: print("   note: slam: the claw stops %.1f studs above the floor; make the chain longer" % low)
    return motion.mark_hit(rig, A, hit, _claw_parts(rig))


def claw_swing(rig, pace=1.0, side=1, low=30, turn=1.0):
    """Sweep for the rig crane(): head and boom swing right across the front, and the claw flies out on its chain.  side: 1 starts on its right.  low: degrees the boom is lowered first, so that the claw passes at the height of a player."""
    H = rig.H; p = pace * (H / 11) ** .5; up = 1.5 * p; end = up + .80 * p; mid = (up + end) / 2; T = end + 1.7 * p; L = motion.scale(rig); m = -side * turn; rig.claw_at = {**getattr(rig, "claw_at", {}), "sweep": (up, end)}

    def make(sink, rc):
        def body(t):
            y = -.10 * L - sink; tw = lambda a, b: [(0, 0), (up, (0, m * a, 0)), (mid, (0, 0, 0)), (end, (0, -m * b, 0)), (end + .4 * p, (0, -m * b * .8, 0)), (T, 0)]; q = motion.tracks(t, pos=[(0, (0, y, 0)), (up, (0, y - .22 * L, .12 * L)), (end, (0, y - .20 * L, 0)), (T, (0, y, 0))], rot=tw(7, 8), Spine=tw(-6, -7), Neck=tw(26, 28), Head=tw(20, 22), Jaw=[(0, -6), (up, -26), (end, -8), (T, -6)], Boom1=[(0, 0), (up, (-low * .8, m * 20, 0)), (mid, (-low, 0, 0)), (end, (-low * .8, -m * 22, 0)), (T, 0)], Boom2=[(0, 0), (up, (-6, m * 18, 0)), (mid, (0, 0, 0)), (end, (0, -m * 22, 0)), (T, 0)])
            q["Neck"] = q["Neck"] + [-5, 0, 0]; q["Head"] = q["Head"] + [3, 0, 0]; return q
        return motion.bake(rig, "sweep", T, motion.grid(T, (up, end), mid), body, lambda l, t: (np.zeros(3), 0), windUpEnds=round(up, 3), hitTime=round(mid, 3), hitWindow=[round(up + .12 * p, 3), round(end + .08 * p, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=round(up, 3), name="Swing"), dict(t=round(end, 3), name="SwingEnd"), dict(t=round(T, 3), name="Recovered")])
    return motion.mark_hit(rig, motion.fit(make, rig, "sweep"), mid, _claw_parts(rig), path=True)


CRANE_CLIPS = dict(slam=claw_drop, sweep=claw_swing, stomp=None, bite=None)


# ---------------------------------------------------------------- additions to any four-legged rig
def long_ears(rig, pieces=3, end=.035, out=.30, back=.02, prefix="", **swing):
    """Adds ears that hang from the side of the head right down to the floor beside the front paws, each in `pieces` stiff parts: LeftEar1 ..., RightEar1 ...  They swing, and are bent up where they would go into the floor.
    end: how high the tip hangs over the floor; out: how far to the side it hangs; both in shares of the shoulder height.  rig.size["ears"]["Right"]: the points along the ear, one more than there are pieces.  Make each piece with strap() between two of them."""
    S = rig.size.get("shoulder", rig.H); h = rig.at(prefix + "Head"); rig.size[prefix + "ears"] = {}
    for s, n in ((-1, "Left"), (1, "Right")):
        a = h + np.array([s * .10 * S, .01 * S, .055 * S]); b = np.array([h[0] + s * out * S, h[1] - back * S, end * S]); P = [a] + [a + (b - a) * [min(1.5 * u, 1), u, u] for u in np.linspace(0, 1, pieces + 1)[1:]]; rig.size[prefix + "ears"][n] = [tuple(float(x) for x in q) for q in P]
        for i in range(pieces): rig.add("%s%sEar%d" % (prefix, n, i + 1), prefix + "Head" if i == 0 else "%s%sEar%d" % (prefix, n, i), P[i], limits=dict(x=(-110, 110), y=(-45, 45), z=(-95, 95)), r=.040 * S, dangle={**dict(stiff=1.3 + .2 * i, damp=.42, hang=.9, max=80, gain=.5), **swing})
    return rig


def gullet(rig, wide=.75, prefix=""):
    """Adds the part Throat: the underside of the neck as a flap, hinged at the chest, that drops open whenever the Jaw does, so that the mouth goes on right down the neck.  wide: how far it opens compared with the jaw.
    Sculpt it from its joint forwards to just behind the chin, and put the Glow_ inside on Neck."""
    S = rig.size.get("shoulder", rig.H); a = rig.at(prefix + "Neck"); rig.add(prefix + "Throat", prefix + "Neck", a + [0, .02 * S, -.115 * S], limits=dict(x=(-60, 8), y=(-8, 8), z=(-8, 8)), r=.045 * S); return _layer(rig, lambda name, t, T, pose: pose.__setitem__(prefix + "Throat", np.array([wide * min(float(np.ravel(pose.get(prefix + "Jaw", 0))[0]) + 8, 0), 0, 0])))
