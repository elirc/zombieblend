"""Surface recipes, paint tools and the Style class (plain numpy).  Each art style, with its palette and the recipes only it uses, is a file in styles/.

A paint is a function paint(P, N, c) -> (N, 3) sRGB colours, for points P with normals N.
c holds three 0..1 arrays measured from the sculpt: c["ao"] (1 = open, 0 = buried), c["cav"] (creases), c["edge"] (sharp ridges).
A recipe such as wax(base="#d8c08a", seed=3, k=2) returns a paint.  k enlarges the pattern (use about 2 on bosses).
Colours are plain hex strings, so any recipe can be recoloured; Style picks recipes by role so a whole creature can be restyled in one line.
"""
import functools, inspect
from sdf import *

RECIPES, _OWN = {}, {}                 # name -> recipe; _OWN: the recipes of each style file, until styles.load() hands them out


def recipe(fn=None, studs=()):
    """Registers a recipe and adds k (pattern size).  Settings that are real positions or widths stay in studs whatever k is: the ones listed below, and those you name in @recipe(studs=("seam",)).
    In a style file the recipe belongs to that style, so two styles may use the same name (see Style.find)."""
    if fn is None: return lambda f: recipe(f, studs)

    @functools.wraps(fn)
    def make(*a, k=1.0, **kw):
        if k == 1: return fn(*a, **kw)
        for q in dict.fromkeys(("z0", "z1", "hem", "hem_h", "planks", "twine", "c0", *studs)):      # each name once, also if a style lists c0 again
            if kw.get(q) is not None: kw[q] = tuple(np.asarray(kw[q], float) / k) if np.ndim(kw[q]) else kw[q] / k
        if kw.get("pattern"): pat = kw["pattern"]; kw["pattern"] = lambda P, N, col: pat(P * F(k), N, col)
        p = fn(*a, **kw); f = lambda P, N, c: p(P / F(k), N, c); f.lit = getattr(p, "lit", 0); return f
    (_OWN.setdefault(fn.__module__, {}) if fn.__module__.startswith("styles.") else RECIPES)[fn.__name__] = make; return make


H = lambda h: hexrgb(h)[None]


def stains(P, col, hexcol, freq, seed, lo=.55, hi=.7, amt=.8):
    return mix(col, H(hexcol), step(lo, hi, fbm(P, freq, seed, 3)) * amt)


def lighten(col, t, gain=1.45, lift=.05):
    return mix(col, np.minimum(col * gain + lift, 1), t)


def stretched(P, axis, across, along, seed=0, oct=2):
    """Noise drawn out along an axis: grain, strands, runs."""
    a = unit(np.asarray(axis, F)); t = P @ a; return fbm((P - t[:, None] * a) * across + (t * along)[:, None] * a, 1.0, seed, oct)


# ---------------------------------------------------------------- recipes several styles use (the others are in styles/)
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


# ---------------------------------------------------------------- general recipes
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
    def __init__(self, name, pal, roles, look=None, k=1.0, own=None):
        self.name, self.pal, self.roles, self.look, self.k, self.own = name, dict(pal), dict(roles), look or Look(), k, own or {}

    def find(self, name):
        """The recipe called name, or None: one from this style's own file first, then the shared ones, then the other styles' (the earliest wave wins).  "ink.paper" always means the one in styles/ink.py."""
        if "." in name: k, r = name.split(".", 1); return STYLES[k].own.get(r)
        return self.own.get(name) or RECIPES.get(name)

    def __call__(self, role, seed=0, **over):
        assert role in self.roles or self.find(role), "there is no role or recipe called %s.  Roles: %s.  Recipes: %s" % (role, ", ".join(self.roles), ", ".join({**self.own, **RECIPES})); r, kw = self.roles[role] if role in self.roles else (role, {}); takes = lambda n: inspect.signature(self.find(n)).parameters; odd = [a for a in over if a not in takes(r) and a not in ("k", "seed") and not any(q.kind == q.VAR_KEYWORD for q in takes(r).values())]
        if odd and self.find(role) and all(a in takes(role) or a in ("k", "seed") for a in over): r, kw = role, {}                # "bone" is a role and a recipe: settings that only the recipe knows mean the recipe
        elif odd: raise AssertionError("%s in the %s style is painted with the recipe %s, which has no setting %s; it knows %s" % (role, self.name, r, ", ".join(odd), ", ".join(a for a in takes(r) if a not in ("k", "seed"))))
        kw = {**{a: self.pal.get(b, b) if isinstance(b, str) else b for a, b in kw.items()}, "k": self.k, **over}; return self.find(r)(seed=seed, **{a: self.pal.get(b, b) if isinstance(b, str) else b for a, b in kw.items()})

    def swap(self, look=None, pal=None, **roles):
        """A changed copy: swap(skin=("tin", dict(base="#335577")), pal=dict(red="#aa2200"))."""
        return Style(self.name, {**self.pal, **(pal or {})}, {**self.roles, **roles}, look or self.look, self.k, self.own)


def glows(hot, mid, cool):
    """The roles glow and eye, from three colours or palette names."""
    return dict(glow=("glow", dict(hot=hot, mid=mid, cool=cool)), eye=("glow", dict(hot=mid, mid=mid, cool=cool, freq=1.2)))


_G = glows


class _Styles(dict):
    """STYLES["pier"].  Filled from the files in styles/."""
    def __missing__(self, key): raise AssertionError(styles.why(key))


STYLES = _Styles()


def style(name, k=1.0, look=None, pal=None, **roles):
    """A fresh copy of a wave style, ready to change."""
    s = STYLES[name].swap(look, pal, **roles); s.k = k; return s


import styles                          # down here because the style files build on everything above
styles.load()
globals().update({n: RECIPES[n] for n in ("wax", "tin", "barnacle", "paper", "ink", "ice", "snow", "fur", "bark", "straw", "burlap", "gourd", "mushroom", "kelp") if n in RECIPES})      # recipes that used to be written here: old scripts call them as functions.  Later styles don't add to this list
