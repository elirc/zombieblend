"""Surface recipes, palettes and wave styles (plain numpy).

A paint is a function paint(P, N, c) -> (N, 3) sRGB colours, for points P with normals N.
c holds three 0..1 arrays measured from the sculpt: c["ao"] (1 = open, 0 = buried), c["cav"] (creases), c["edge"] (sharp ridges).
A recipe such as wax(base="#d8c08a", seed=3, k=2) returns a paint.  k enlarges the pattern (use about 2 on bosses).
Colours are plain hex strings, so any recipe can be recoloured; Style picks recipes by role so a whole creature can be restyled in one line.
"""
import functools, inspect
from sdf import *

RECIPES = {}


def recipe(fn):
    """Registers a recipe and adds k (pattern size).  Settings that are real positions or widths stay in studs whatever k is."""
    @functools.wraps(fn)
    def make(*a, k=1.0, **kw):
        if k == 1: return fn(*a, **kw)
        for q in ("z0", "z1", "hem", "hem_h", "planks", "twine", "c0"):
            if kw.get(q) is not None: kw[q] = tuple(np.asarray(kw[q], float) / k) if np.ndim(kw[q]) else kw[q] / k
        if kw.get("pattern"): pat = kw["pattern"]; kw["pattern"] = lambda P, N, col: pat(P * F(k), N, col)
        p = fn(*a, **kw); f = lambda P, N, c: p(P / F(k), N, c); f.lit = getattr(p, "lit", 0); return f
    RECIPES[fn.__name__] = make; return make


H = lambda h: hexrgb(h)[None]


def stains(P, col, hexcol, freq, seed, lo=.55, hi=.7, amt=.8):
    return mix(col, H(hexcol), step(lo, hi, fbm(P, freq, seed, 3)) * amt)


def lighten(col, t, gain=1.45, lift=.05):
    return mix(col, np.minimum(col * gain + lift, 1), t)


def stretched(P, axis, across, along, seed=0, oct=2):
    """Noise drawn out along an axis: grain, strands, runs."""
    a = unit(np.asarray(axis, F)); t = P @ a; return fbm((P - t[:, None] * a) * across + (t * along)[:, None] * a, 1.0, seed, oct)


# ---------------------------------------------------------------- wave recipes
@recipe
def wax(base="#d6bd84", deep="#80501f", light="#f2e5bd", soot=.35, runs=.6, seed=0):
    """Candle wax: pale runs, amber in the hollows, thin edges that glow through, soot stains."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.86 + .28 * fbm(P, .9, seed, 3))[:, None]; r = stretched(P, (0, 0, 1), 4.2, .55, seed + 3)
        col = mix(col, H(light), step(.52, .66, r) * runs); col = mix(col, H(deep), step(.47, .30, r) * runs * .55)
        col = mix(col, H(deep), np.clip(.80 * c["cav"] + .55 * (1 - c["ao"]) + .22 * np.clip(-N[:, 2], 0, 1), 0, .85)); col = mix(col, H(light), .75 * c["edge"])
        return mix(col, H("#33261c"), step(.60, .76, fbm(P, (1.7, 1.7, .8), seed + 9, 3)) * soot)
    return paint


@recipe
def tin(base="#a33a2e", metal="#a3a5a0", primer="#33241d", rust="#7d4526", chip=.5, fade=.35, seed=0):
    """Enamelled tin: faded paint chipped down to primer and bare metal, worst on the edges, with rust runs and scratches."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.84 + .30 * fbm(P, 1.1, seed, 3))[:, None]; col = mix(col, col.mean(1, keepdims=True) * np.array([1.12, 1.06, .96], F) + .06, fade * step(.42, .72, fbm(P, 1.4, seed + 2, 2)))
        s = stretched(P, (.2, 1, .3), 16, 1.1, seed + 6, 1); col = mix(col, np.minimum(col * 1.5 + .08, 1), step(.80, .88, s) * .5)
        w = fbm(P, 2.3, seed + 4, 4) + .30 * c["edge"] + .10 * noise(P, 9, seed + 5); t = .84 - .22 * chip
        bare = fillcol(P, metal) * (.62 + .55 * noise(P, 6, seed + 7))[:, None]; bare = mix(bare, H(rust), step(.45, .65, fbm(P, 3.1, seed + 8, 3)) * .8)
        col = mix(col, H(rust), step(.58, .74, fbm(P, (5, 5, .7), seed + 11, 2)) * .45); col = mix(col, H(primer), step(t - .045, t - .015, w) * .9); col = mix(col, bare, step(t + .005, t + .03, w)); return mix(col, H("#241a15"), .55 * c["cav"])
    return paint


@recipe
def metal(base="#514740", rust="#7d4526", dark="#201b1a", shine="#a89d92", rusty=.7, wear=.6, seed=0):
    """Cast iron or any plain metal: mottled, rusty, bright on worn edges."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.75 + .5 * fbm(P, 3.4, seed, 3))[:, None]; col = stains(P, col, rust, 3.1, seed + 4, .50, .66, rusty); col = stains(P, col, dark, 5.2, seed + 9, .52, .68, .7); return mix(col, H(shine), wear * c["edge"])
    return paint


@recipe
def verdigris(base="#8c6a2c", green="#4f8a76", dark="#2c2210", shine="#e2c57e", amount=.55, seed=0):
    """Old brass eaten green, still bright where it rubs."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.72 + .55 * fbm(P, 2.0, seed, 3))[:, None]; g = fbm(P, (2.2, 2.2, 1.1), seed + 3, 4) + .25 * c["cav"] + .12 * (1 - c["ao"]); t = .72 - .3 * amount
        col = mix(col, H(dark), step(t - .10, t, g) * .7); col = mix(col, H(green) * (.8 + .4 * noise(P, 7, seed + 5))[:, None], step(t, t + .07, g) * .92); return mix(col, H(shine), .75 * c["edge"])
    return paint


@recipe
def barnacle(base="#46554f", shell="#bdb59b", mouth="#1b1a18", weed="#3d4a28", amount=.5, freq=2.6, seed=0):
    """Sea crust: wet dark growth with clusters of painted barnacles.  Add a few mesh.barnacle() shells on top for the outline."""
    def paint(P, N, c):
        n = fbm(P, 1.6, seed, 4); col = fillcol(P, base) * (.62 + .75 * n)[:, None]; col = mix(col, H(weed), step(.50, .64, stretched(P, (0, 0, 1), 5, .8, seed + 2)) * .75); col = stains(P, col, "#7b5a3c", 3.0, seed + 5, .60, .72, .5)
        where = step(.60 - .28 * amount, .70 - .28 * amount, fbm(P, .9, seed + 7, 2) + .10 * c["edge"])
        for f, s in ((freq, 11), (freq * 1.9, 23)):                                       # big shells, then small ones between them
            d, gap, cid = cells(P, f, seed + s); r = d / (.30 + .20 * cid); on = where * step(1.0, .88, r); rib = .80 + .28 * noise(P, f * 7, seed + s)
            sh = fillcol(P, shell) * (rib * (.55 + .55 * step(1.0, .35, r)))[:, None]; sh = mix(sh, H(mouth), step(.36, .26, r)); col = mix(col, H("#14181a"), where * step(1.25, 1.0, r) * .5); col = mix(col, sh, on)
        return lighten(mix(col, H("#11181a"), .5 * c["cav"]), .45 * c["edge"])
    return paint


@recipe
def wetwood(base="#5a4633", dark="#1f1711", slime="#4b5a30", axis=(0, 0, 1), planks=0.0, wet=.5, seed=0):
    """Waterlogged timber: long grain, splits, green slime in the low places.  planks = board width in studs draws joints."""
    ax = unit(np.asarray(axis, F)); sd = unit(np.cross(ax, v(.31, .87, .2) if abs(ax[1]) < .9 else v(1, .1, .2)))

    def paint(P, N, c):
        g = stretched(P, ax, 7.5, .45, seed, 3); col = mix(fillcol(P, dark), H(base), step(.28, .66, g)); col = lighten(col, step(.64, .78, g) * .5, 1.35, .04)
        if planks:
            t = P @ sd / planks; i = np.floor(t); col = col * (.78 + .4 * noise(np.stack([i, i * 0 + 3, i * 0], 1), 1.7, seed + 1))[:, None]; col = mix(col, H("#0f0b08"), step(.055, .02, np.abs(t - np.round(t))) * .92)
        col = mix(col, H("#0f0b08"), step(.955, .985, 1 - np.abs(2 * stretched(P, ax, 2.4, .3, seed + 8) - 1)) * .75); col = mix(col, H(slime), step(.50, .68, fbm(P, 1.5, seed + 4, 3) + .20 * c["cav"] + .12 * np.clip(-N[:, 2], 0, 1)) * wet)
        return lighten(col * (1 - .22 * wet), .5 * c["edge"], 1.6, .07)
    return paint


@recipe
def wood(base="#8a623a", dark="#3b2413", light="#c79a63", axis=(0, 0, 1), planks=0.0, seed=0):
    """Dry painted-fairground timber with visible grain."""
    p = wetwood.__wrapped__(base, dark, "#4a3a26", axis, planks, .15, seed); return lambda P, N, c: mix(p(P, N, c), H(light), .45 * c["edge"])


@recipe
def paper(base="#d6c79e", ink="#1a1512", red="#97261f", printed=.55, patch=1.0, seed=0):
    """Layers of torn show bills: flat patches, pale torn edges, bars of illegible print, a few blocks of red and black."""
    def paint(P, N, c):
        wob = np.stack([noise(P, 3.1, seed + 40 + i) for i in range(3)], 1) - .5; d, gap, cid = cells(P + wob * .32, 1.05 / patch, seed); col = fillcol(P, base) * (.86 + .22 * noise(P, 1.3, seed + 2))[:, None]; t = (cid * 7.13) % 1
        col = np.where((t > .74)[:, None], H(red) * (.85 + .3 * noise(P, 2.5, seed + 3))[:, None], col); col = np.where((t < .14)[:, None], H(ink) * 1.25, col); dark = t < .14
        a = cid * 6.28; u = P[:, 0] * np.cos(a) + P[:, 1] * np.sin(a) + P[:, 2] * .22; w = P[:, 2] * np.cos(a * .15) - P[:, 0] * .16; row = np.floor(w * 4.6); word = noise(np.stack([np.floor(u * 6.5) * .77, row * 1.31, cid * 40], 1), 1.0, seed + 9)
        line = (np.abs(w * 4.6 - row - .5) < .26) & (word > .42) & (((cid * 3.7) % 1) < printed); bars = (np.abs((u * 2.1) % 1 - .5) < .20) & (((cid * 5.3) % 1) < .22 * printed / .55)
        col = np.where((line | bars)[:, None], np.where(dark[:, None], H(base) * .9, mix(col, H(ink), .82)), col)
        col = mix(col, H("#efe5c8"), step(.075, .045, gap)); col = mix(col, H("#3a3026"), step(.045, .0, gap) * .7); col = stains(P, col, "#8a6a3a", 1.4, seed + 12, .58, .74, .4)
        return mix(mix(col, H(ink), .8 * c["cav"]), H("#f2ead0"), .7 * c["edge"])
    return paint


@recipe
def ink(base="#16120f", wash="#4a4136", paper="#d6c79e", dry=.4, flow=(0, .25, -1), seed=0):
    """Wet black ink and dry brush: solid black with streaks of bare paper where the brush ran out."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.85 + .5 * noise(P, 1.2, seed))[:, None]; s = stretched(P, flow, 9, .45, seed + 2, 2); area = fbm(P, .8, seed + 5, 2)
        col = mix(col, H(wash), step(.50, .62, s) * step(.40, .60, area) * .8); col = mix(col, H(paper), step(.58, .64, s) * step(.66 - .22 * dry, .74 - .22 * dry, area) * .95)
        return mix(col, H(paper), step(.45, .9, c["edge"]) * .55)
    return paint


@recipe
def ice(base="#8fbdd6", deep="#28557c", frost="#e8f3f8", crack="#f7fdff", tint="#8f86c8", snow=.6, seed=0):
    """Cracked ice: each cut face its own blue, white cracks inside, frost on top.  Looks best on gem() shapes with flat=True."""
    def paint(P, N, c):
        f = noise(N * 2.7 + 5, 1.0, seed + 1); t = .55 * fbm(P, .7, seed, 3) + .45 * f; col = mix(fillcol(P, deep), H(base), step(.30, .62, t)); col = mix(col, H(tint), step(.62, .8, fbm(P, .9, seed + 4, 2)) * .45)
        col = mix(col, H(crack), step(.955, .985, ridge(P, .85, seed + 7, 2)) * .85); col = mix(col, H(frost), step(.965, .99, ridge(P, 2.1, seed + 8, 1)) * .45)
        col = mix(col, H(frost), np.clip(step(.35, .85, N[:, 2]) * step(.35, .6, fbm(P, 2.4, seed + 10, 3)) * snow * 1.3, 0, 1)); col = mix(col, H(deep) * .7, .55 * c["cav"]); return mix(col, H("#ffffff"), .8 * c["edge"])
    return paint


@recipe
def snow(base="#d4e2ec", shade="#7f9fbd", seed=0):
    """Packed snow with blue hollows and grit."""
    def paint(P, N, c):
        col = mix(fillcol(P, shade), H(base), step(.25, .62, fbm(P, 1.8, seed, 4) + .25 * np.clip(N[:, 2], -.4, 1))); col = mix(col, H("#5a6470"), step(.74, .82, fbm(P, 6, seed + 4, 2)) * .5); return mix(mix(col, H(shade), .6 * c["cav"]), H("#ffffff"), .6 * c["edge"])
    return paint


@recipe
def fur(base="#5d5f6c", tip="#b9c6d4", dark="#23242c", flow=(0, -.7, -.7), frost=.5, seed=0):
    """Clumped fur combed along `flow`, frosted at the tips."""
    def paint(P, N, c):
        s = stretched(P, flow, 7.5, .9, seed, 2); b = stretched(P, flow, 2.4, .5, seed + 3, 2); col = mix(fillcol(P, dark), H(base), step(.26, .62, .55 * s + .45 * b)); col = mix(col, H(tip), step(.60, .78, s) * (.35 + .5 * frost * np.clip(N[:, 2] + .5, 0, 1)))
        return mix(mix(col, H(dark), .7 * c["cav"]), H(tip), .55 * c["edge"])
    return paint


@recipe
def bark(base="#64503a", dark="#1f1610", moss="#64763a", lichen="#a9b083", axis=(0, 0, 1), mossy=.45, seed=0):
    """Ridged bark plates split by dark fissures, moss on top."""
    def paint(P, N, c):
        q = 1 - np.abs(2 * stretched(P, axis, 2.5, .62, seed, 3) - 1); g = stretched(P, axis, 9, 1.6, seed + 4, 2); col = fillcol(P, base) * (.62 + .72 * g)[:, None]; col = mix(col, H(dark), step(.76, .93, q) * .95); col = lighten(col, step(.55, .30, q) * .35)
        m = fbm(P, 1.3, seed + 7, 4) + .30 * np.clip(N[:, 2], 0, 1); col = mix(col, H(moss) * (.7 + .6 * noise(P, 8, seed + 9))[:, None], step(.78 - .3 * mossy, .90 - .3 * mossy, m) * .9)
        d, _, cid = cells(P, 2.2, seed + 13); col = mix(col, H(lichen), step(.30, .20, d) * (cid > .82) * .75); return lighten(mix(col, H(dark), .7 * c["cav"]), .5 * c["edge"])
    return paint


@recipe
def straw(base="#b8974c", dark="#4f3a18", light="#e8d391", axis=(1, 0, .15), twine=0.0, seed=0):
    """Packed straw: crossing stalks with dark gaps.  twine = spacing in studs of binding cords across `axis`."""
    A = [unit(np.asarray(axis, F)), unit(np.asarray(axis, F) + v(.1, .55, .5)), unit(np.asarray(axis, F) + v(-.1, .3, -.75))]

    def paint(P, N, c):
        s = np.max([stretched(P, a, 11, .55, seed + 5 * i, 1) - .05 * i for i, a in enumerate(A)], 0); col = mix(fillcol(P, dark), H(base), step(.46, .66, s)); col = mix(col, H(light), step(.70, .84, s) * .8); col = col * (.78 + .42 * fbm(P, 1.0, seed + 20, 2))[:, None]
        if twine: t = (P @ A[0]) / twine; col = mix(col, H("#3a2a17"), step(.085, .055, np.abs(t - np.round(t))) * .9)
        return mix(mix(col, H("#2a1d0c"), .75 * c["cav"]), H(light), .45 * c["edge"])
    return paint


# ---------------------------------------------------------------- general recipes
@recipe
def burlap(base="#94794f", dark="#3f301d", stitch="#2a1e14", freq=7.0, patches=.35, seed=0):
    """Coarse sacking with darker patches and stitched seams."""
    def paint(P, N, c):
        w = np.sin(P[:, 0] * freq * 2.2 + P[:, 1] * freq * 1.3) * np.sin(P[:, 2] * freq * 2.4 - P[:, 1] * freq * .8); col = fillcol(P, base) * (.86 + .13 * w + .22 * (fbm(P, 1.5, seed, 3) - .5))[:, None]
        d, gap, cid = cells(P, .75, seed + 4); col = np.where((cid < patches)[:, None], col * np.array([.72, .74, .70], F), col); seam = (cid < patches) & (gap < .10); col = np.where((seam & (np.sin((P[:, 0] + P[:, 1] + P[:, 2]) * freq * 2.6) > .1))[:, None], H(stitch), col)
        col = stains(P, col, dark, 2.2, seed + 9, .55, .72, .7); return lighten(mix(col, H(dark), .6 * c["cav"]), .4 * c["edge"])
    return paint


@recipe
def cloth(base="#823530", dirt="#2b241c", stain="#3a2b1e", hem=None, hem_h=.5, fade=.35, pattern=None, seed=0):
    """Worn fabric.  pattern(P, N, col) -> col paints stripes or motifs under the dirt; hem = height that dirt climbs from."""
    def paint(P, N, c):
        col = fillcol(P, base); col = pattern(P, N, col) if pattern else col; col = col * (.80 + .42 * fbm(P, 2.1, seed + 3, 3))[:, None]; col = mix(col, col.mean(1, keepdims=True) * np.array([1.12, 1.08, .98], F), fade * step(.45, .75, fbm(P, 3.3, seed + 9, 2)))
        col = stains(P, col, stain, 2.6, seed + 21, .54, .66, .6); col = col * (1 + .05 * (noise(P, 40, seed + 5) - .5) * 2)[:, None]
        if hem is not None: col = mix(col, H(dirt), np.clip(np.clip(1 - (P[:, 2] - hem) / hem_h, 0, 1) * (.55 + .9 * fbm(P, 5, seed + 40, 2)), 0, .9))
        return lighten(mix(col, H(dirt), .5 * c["cav"]), .5 * c["edge"])
    return paint


@recipe
def skin(base="#7f8a6a", dark="#3f4636", bruise="#54404a", blotch="#a3a37e", seed=0):
    """Dead flesh, blotched and bruised (no wounds)."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.82 + .36 * fbm(P, 3, seed, 3))[:, None]; col = stains(P, col, blotch, 3.4, seed + 4, .55, .72, .55); col = stains(P, col, bruise, 2.6, seed + 11, .56, .72, .6); col = stains(P, col, dark, 6.5, seed + 17, .60, .72, .55); return lighten(col, .6 * c["edge"], 1.35, .04)
    return paint


@recipe
def hide(base="#6d5d55", dark="#241c1a", ash="#9a9085", crack=.8, seed=0):
    """Tough animal hide with a net of dark cracks."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.74 + .5 * fbm(P, 1.8, seed, 4))[:, None]; col = mix(col, H(dark), step(.90, .97, ridge(P, 1.5, seed + 3, 2)) * crack); col = mix(col, col * .5, step(.88, .97, ridge(P, 3.7, seed + 5, 2)) * .6); return mix(mix(col, H(dark), .6 * c["cav"]), H(ash), .5 * c["edge"] + .15 * np.clip(N[:, 2], 0, 1))
    return paint


@recipe
def leather(base="#3d2a20", worn="#7a5c44", seed=0):
    def paint(P, N, c):
        col = fillcol(P, base) * (.76 + .5 * fbm(P, 3, seed, 3))[:, None]; col = mix(col, H("#15100d"), step(.90, .97, ridge(P, 4.5, seed + 3, 2)) * .6); return mix(mix(col, H("#120d0a"), .6 * c["cav"]), H(worn), .65 * c["edge"])
    return paint


@recipe
def bone(base="#cdbd92", root="#5d4426", seed=0):
    """Teeth, claws, horn, ivory: stained in the hollows."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.84 + .28 * fbm(P, 3.5, seed, 3))[:, None]; col = mix(col, H(root), np.clip(.8 * c["cav"] + .6 * (1 - c["ao"]) + step(.62, .78, fbm(P, 2.2, seed + 5, 2)) * .4, 0, .85)); return lighten(col, .5 * c["edge"], 1.25, .06)
    return paint


@recipe
def rope(base="#8f7a53", dark="#33271a", axis=(0, 0, 1), twist=3.2, seed=0):
    """Twisted rope running along `axis`."""
    ax = unit(np.asarray(axis, F))

    def paint(P, N, c):
        t = P @ ax * twist + (P @ unit(np.cross(ax, v(.3, .8, .5)))) * twist * .9; col = fillcol(P, base) * (.70 + .5 * noise(P, 6, seed))[:, None]; col = mix(col, H(dark), step(.62, .30, np.abs((t % 1) - .5) * 2) * .75); return stains(P, col, "#2a2018", 2.5, seed + 3, .52, .70, .7)
    return paint


@recipe
def gourd(base="#b4672c", dark="#4d2912", light="#e0a052", c0=(0, 0, 0), axis=(0, 0, 1), ribs=9, seed=0):
    """Ribbed pumpkin or squash skin round a centre."""
    M = frame(axis, (.1, 1, .1))

    def paint(P, N, c):
        q = (P - np.asarray(c0, F)) @ M; w = .5 + .5 * np.cos(np.arctan2(q[:, 1], q[:, 0]) * ribs); col = mix(fillcol(P, dark), H(base), step(.02, .55, w)); col = mix(col, H(light), step(.6, 1, w) * step(.40, .65, fbm(P, 2, seed, 3)) * .6); d, _, cid = cells(P, 4, seed + 3); col = mix(col, H("#d8c07c"), step(.26, .16, d) * (cid > .7) * .5); return lighten(mix(col, H(dark), .7 * c["cav"]), .45 * c["edge"])
    return paint


@recipe
def mushroom(base="#8f3f2c", spot="#d9c9a0", gill="#b9a27c", freq=1.5, seed=0):
    """Toadstool cap on top, pale gills underneath."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.75 + .5 * fbm(P, 1.6, seed, 3))[:, None]; d, _, cid = cells(P, freq, seed + 2); col = mix(col, H(spot), step(.36, .30, d) * (cid > .35)); g = H(gill) * (.62 + .5 * np.abs(np.sin(np.arctan2(P[:, 1], P[:, 0]) * 22)))[:, None]; return lighten(mix(col, g, step(-.15, -.45, N[:, 2])), .4 * c["edge"])
    return paint


@recipe
def kelp(base="#3f4d22", light="#7c8a3c", dark="#151a0e", flow=(0, 0, 1), seed=0):
    def paint(P, N, c):
        s = stretched(P, flow, 6, .5, seed, 2); col = mix(fillcol(P, dark), H(base), step(.25, .6, s)); col = mix(col, H(light), step(.62, .74, s) * .7); return mix(mix(col, H(dark), .5 * c["cav"]), H(light), .6 * c["edge"])
    return paint


@recipe
def plain(base="#2a211b", var=.25, seed=0):
    """Flat colour with a little unevenness: mouths, soles, hidden parts."""
    def paint(P, N, c): return lighten(fillcol(P, base) * (1 - var / 2 + var * fbm(P, 4, seed, 2))[:, None], .4 * c["edge"])
    return paint


# ---------------------------------------------------------------- light
@recipe
def glow(hot="#fff0b0", mid="#ff9a2e", cool="#c23a12", freq=2.2, seed=0):
    """Burning, molten or glowing matter.  Give it to a Glow_ part."""
    def paint(P, N, c):
        n = fbm(P, freq, seed, 3); return mix(mix(fillcol(P, cool), H(mid), step(.30, .50, n)), H(hot), step(.50, .70, n))
    paint.lit = 1.0; return paint


@recipe
def flamepaint(z0=0.0, z1=1.0, hot="#fff6cf", mid="#ffb648", cool="#d9601c", seed=0):
    """Candle flame coloured by height between z0 and z1."""
    def paint(P, N, c):
        t = np.clip((P[:, 2] - z0) / max(z1 - z0, 1e-6), 0, 1); return mix(mix(fillcol(P, hot), H(mid), step(.25, .65, t)), H(cool), step(.7, 1, t) * .7)
    paint.lit = 1.0; return paint


# ---------------------------------------------------------------- combining paints
def blend(a, b, mask):
    """Paint b over paint a where mask(P, N, c) is 1."""
    def paint(P, N, c): return mix(a(P, N, c), b(P, N, c), np.clip(mask(P, N, c), 0, 1))
    return paint


def over(base, fn):
    """fn(P, N, c, col) -> col adds details on top of a paint: eye sockets, stripes, numbers."""
    return lambda P, N, c: fn(P, N, c, base(P, N, c))


def rim(base, f, hot="#ff9a2e", dark="#17100e", reach=.22, amt=.95):
    """Scorched edge with a bright line along a glowing shape f: put it on the part around a Glow_ piece."""
    def paint(P, N, c): col = base(P, N, c); d = f(P); col = mix(col, H(dark), step(reach * 1.5, reach * .3, d) * .85); return mix(col, H(hot), step(reach * .55, 0, d) * amt)
    return paint


def stripes(a, b, width=.5, axis=(1, 0, 0), wobble=.0, seed=0):
    """Two paints in alternating bands along an axis."""
    ax = unit(np.asarray(axis, F)); return blend(a, b, lambda P, N, c: step(-.12, .12, np.sin(np.pi * (P @ ax + wobble * (noise(P, 1.5, seed) - .5)) / width)))


# ---------------------------------------------------------------- how the paint is lit when it is baked
class Look:
    """ao, cav, edge: strength of contact shadow, dark creases and worn light edges.  top: light from above.  cool: tint of the shadows.
    steps: 0 = smooth, 2-4 = flat cartoon tones.  line: ink colour drawn into creases (graphic styles).  relief: how much fine sculpted detail is baked in."""
    def __init__(self, ao=.66, cav=.45, edge=.38, top=.12, cool=(.90, .97, 1.06), steps=0, line=None, relief=.55, sat=1.0):
        self.ao, self.cav, self.edge, self.top, self.cool, self.steps, self.line, self.relief, self.sat = ao, cav, edge, top, cool, steps, line, relief, sat

    def __call__(self, rgb, N, c):
        s = (1 - self.ao + self.ao * c["ao"]) * (1 - self.cav * c["cav"]) * (1 + self.edge * c["edge"]) * (1 - .58 * self.top + self.top * N[:, 2])
        if self.steps: q = s * self.steps; f = np.floor(q); s = (f + step(.42, .58, q - f)) / self.steps; s = np.clip(s, .30, 1.15)
        k = (1 - c["ao"])[:, None] * .5; out = rgb * s[:, None] * (1 - k + k * np.array(self.cool, F))
        if self.sat != 1: g = out.mean(1, keepdims=True); out = g + (out - g) * self.sat
        if self.line: out = mix(out, H(self.line), step(.25, .55, c["cav"]) * .9)
        return np.clip(out, .012, 1)


# ---------------------------------------------------------------- styles
class Style:
    """Recipes by role.  st("skin", seed) gives a paint; st("skin", 3, base="#884422") recolours it once; st.swap(skin=("bark", {})) changes the material everywhere.
    Roles every style has: skin, skin2, plate, trim, cloth, wood, bone, claw, dark, rope, glow, eye."""
    def __init__(self, name, pal, roles, look=None, k=1.0):
        self.name, self.pal, self.roles, self.look, self.k = name, dict(pal), dict(roles), look or Look(), k

    def __call__(self, role, seed=0, **over):
        assert role in self.roles or role in RECIPES, "there is no role or recipe called %s.  Roles: %s.  Recipes: %s" % (role, ", ".join(self.roles), ", ".join(RECIPES)); r, kw = self.roles[role] if role in self.roles else (role, {}); takes = lambda n: inspect.signature(RECIPES[n]).parameters; odd = [a for a in over if a not in takes(r) and a not in ("k", "seed") and not any(q.kind == q.VAR_KEYWORD for q in takes(r).values())]
        if odd and role in RECIPES and all(a in takes(role) or a in ("k", "seed") for a in over): r, kw = role, {}                # "bone" is a role and a recipe: settings that only the recipe knows mean the recipe
        elif odd: raise AssertionError("%s in the %s style is painted with the recipe %s, which has no setting %s; it knows %s" % (role, self.name, r, ", ".join(odd), ", ".join(a for a in takes(r) if a not in ("k", "seed"))))
        kw = {**{a: self.pal.get(b, b) if isinstance(b, str) else b for a, b in kw.items()}, "k": self.k, **over}; return RECIPES[r](seed=seed, **{a: self.pal.get(b, b) if isinstance(b, str) else b for a, b in kw.items()})

    def swap(self, look=None, pal=None, **roles):
        """A changed copy: swap(skin=("tin", dict(base="#335577")), pal=dict(red="#aa2200"))."""
        return Style(self.name, {**self.pal, **(pal or {})}, {**self.roles, **roles}, look or self.look, self.k)


def _G(h, m, c): return dict(glow=("glow", dict(hot=h, mid=m, cool=c)), eye=("glow", dict(hot=m, mid=m, cool=c, freq=1.2)))


STYLES = {
    "waxworks": Style("waxworks", dict(ivory="#d9c594", tallow="#c39a4c", amber="#80501f", cream="#f2e5bd", wire="#4b4139", soot="#2b221b", red="#8f3a2c", hot="#fff3c4", mid="#ffb648", cool="#d9641c"),
                      dict(skin=("wax", dict(base="ivory", deep="amber", light="cream")), skin2=("wax", dict(base="tallow", deep="#6a3d14", light="#ecd08a", soot=.5)), plate=("metal", dict(base="wire")), trim=("verdigris", dict(green="#5b7a62", amount=.25)), cloth=("cloth", dict(base="red")), wood=("wood", {}),
                           bone=("bone", dict(base="#e3d5a8")), claw=("wax", dict(base="#8d6a35", deep="#3f2814", light="#d7b56e")), dark=("plain", dict(base="soot")), rope=("rope", {}), **_G("hot", "mid", "cool")), Look(ao=.52, cav=.30, edge=.22, top=.16, cool=(1.04, .94, .82), relief=.65)),
    "toybox": Style("toybox", dict(red="#a33a2e", blue="#33586f", cream="#cdbf98", metal="#a3a5a0", rust="#7d4526", brass="#8c6a2c", hot="#dffff8", mid="#35d6c4", cool="#0b6f78"),
                    dict(skin=("tin", dict(base="red", metal="metal", rust="rust")), skin2=("tin", dict(base="blue", metal="metal")), plate=("tin", dict(base="cream", metal="metal")), trim=("verdigris", dict(base="brass", amount=.15)), cloth=("cloth", dict(base="blue")), wood=("wood", {}),
                         bone=("tin", dict(base="#d8d2bd", chip=.3)), claw=("metal", dict(base="#77736c", rusty=.4)), dark=("plain", dict(base="#17191c")), rope=("rope", {}), **_G("hot", "mid", "cool")), Look(ao=.60, cav=.50, edge=.50, top=.14, relief=.35)),
    "pier": Style("pier", dict(crust="#46554f", shell="#bdb59b", timber="#5a4633", brass="#8c6a2c", green="#4f8a76", weed="#3f4d22", rope="#8a7a58", hot="#dcebff", mid="#3f9bff", cool="#123c9e"),
                  dict(skin=("barnacle", dict(base="crust", shell="shell")), skin2=("wetwood", dict(base="timber")), plate=("verdigris", dict(base="brass", green="green")), trim=("metal", dict(base="#4c463f")), cloth=("kelp", dict(base="weed")), wood=("wetwood", dict(base="timber")),
                       bone=("bone", dict(base="shell", root="#4a4a38")), claw=("bone", dict(base="#8f8a74", root="#2c2c24")), dark=("plain", dict(base="#0f1618")), rope=("rope", dict(base="rope")), **_G("hot", "mid", "cool")), Look(ao=.70, cav=.50, edge=.35, top=.14, cool=(.80, .98, 1.10), relief=.65)),
    "ink": Style("ink", dict(cream="#d6c79e", black="#16120f", red="#97261f", hot="#fff1cf", mid="#ff4a32", cool="#9c1410"),
                 dict(skin=("paper", dict(base="cream", ink="black", red="red")), skin2=("ink", dict(base="black", paper="cream")), plate=("plain", dict(base="red", var=.2)), trim=("plain", dict(base="cream", var=.15)), cloth=("cloth", dict(base="red", fade=.1)), wood=("plain", dict(base="#5c4c36")),
                      bone=("plain", dict(base="#e6dab6", var=.1)), claw=("ink", dict(base="black", dry=.15)), dark=("plain", dict(base="black", var=.1)), rope=("plain", dict(base="#2a221b")), **_G("hot", "mid", "cool")), Look(ao=.42, cav=.20, edge=.10, top=.20, cool=(1, .97, .93), steps=3, line="#0f0c0a", relief=.25)),
    "frost": Style("frost", dict(ice="#8fbdd6", deep="#28557c", frost="#e8f3f8", snow="#d4e2ec", iron="#4a4445", fur="#5d5f6c", hot="#f6eaff", mid="#b076ff", cool="#4a1f9c"),
                   dict(skin=("fur", dict(base="fur", tip="#c9d8e4")), skin2=("ice", dict(base="ice", deep="deep", frost="frost")), plate=("ice", dict(base="ice", deep="deep", frost="frost")), trim=("metal", dict(base="iron", shine="#c6d2da")), cloth=("cloth", dict(base="#3d4a6b", dirt="#c9d6e0")), wood=("wood", dict(base="#6a5646", light="#c9d6e0")),
                        bone=("ice", dict(base="#cfe6ef", deep="#6b9ab8", snow=.2)), claw=("ice", dict(base="#7fb0cc", deep="#1f4666", snow=.2)), dark=("plain", dict(base="#141a26")), rope=("rope", dict(base="#8d8a86")), **_G("hot", "mid", "cool")), Look(ao=.58, cav=.40, edge=.45, top=.20, cool=(.84, .95, 1.14), relief=.5)),
    "thornwood": Style("thornwood", dict(bark="#64503a", moss="#64763a", straw="#b8974c", burlap="#94794f", gourd="#b4672c", hot="#f8ffd0", mid="#b8e03a", cool="#4c7a14"),
                       dict(skin=("bark", dict(base="bark", moss="moss")), skin2=("straw", dict(base="straw")), plate=("wood", dict(base="#77593a", dark="#2a1c10")), trim=("metal", dict(base="#4d443a")), cloth=("burlap", dict(base="burlap")), wood=("bark", dict(base="#7b6547", mossy=.2)),
                            bone=("bone", dict(base="#c7b98a", root="#4a4020")), claw=("wood", dict(base="#3f2d1d", dark="#140d08", light="#a88a5a")), dark=("plain", dict(base="#17120c")), rope=("rope", dict(base="#9b8250")), **_G("hot", "mid", "cool")), Look(ao=.70, cav=.50, edge=.32, top=.18, cool=(.94, 1.0, .92), relief=.7)),
}


def style(name, k=1.0, look=None, pal=None, **roles):
    """A fresh copy of a wave style, ready to change."""
    s = STYLES[name].swap(look, pal, **roles); s.k = k; return s
