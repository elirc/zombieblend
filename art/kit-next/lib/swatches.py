"""A board of balls and flat plates, one pair per recipe or per style role, to compare surfaces; and one sheet of all styles."""
import importlib
from view import *

YAW, PITCH = -30, 12
_R, _, _D = view_axes(YAW, 0); _BALL, _PLATE = _R * -1.30 + [0, 0, 1.3], _R * 1.32 + [0, 0, 1.3]            # side by side as the camera sees them
_ball = lambda P: sphere(P, _BALL.astype(F), 1.25)
_plate = lambda P: box((P - _PLATE.astype(F)) @ np.stack([_R, _D, [0, 0, 1]], 1).astype(F), (0, 0, 0), (1.15, .16, 1.15), .05)
SHAPES = {}


def tiles_of(name):
    """What one name on the command line shows: [(style or None, recipe or role, label)].  A style gives its twelve roles, then the recipes of its own file that no role uses."""
    if name not in STYLES and name not in RECIPES and "." not in name: raise AssertionError(styles.BROKEN.get(name) and styles.why(name) or "there is no style or recipe called %s.  Styles: %s.  Recipes: %s" % (name, ", ".join(STYLES), ", ".join(RECIPES)))
    if name not in STYLES: return [(None, name, name)]
    s = STYLES[name]; used = {r for r, _ in s.roles.values()}; return [(s, r, "%s: %s" % (name, r)) for r in s.roles] + [(s, "%s.%s" % (name, r), "%s, recipe %s" % (name, r)) for r in s.own if r not in used]


def _paint(s, r, c, flat):
    """The paint of role or recipe r for a piece with its middle at c.  What is wound or drawn round a point (swirls, rings, buttons, lenses) gets that point, or it would come out off centre."""
    st = s or Style("plain", {}, {}); n = st.roles[r][0] if r in st.roles else r; has = inspect.signature(st.find(n)).parameters; kw = dict(z0=.2, z1=2.6) if n == "flamepaint" else {}; front = tuple(float(x) for x in (c if flat else c + _D * 1.0))
    if "c0" in has: kw["c0"] = tuple(float(x) for x in c) if "path" in has else front
    if "axis" in has and has["axis"].default == (0, 1, 0): kw["axis"] = tuple(float(x) for x in _D)
    if "at" in has and "path" not in has and flat: kw["at"] = front
    if "r" in has: kw["r"] = 1.0
    return st(r, 3, **kw)


def _shapes():
    if not SHAPES:
        for n, f, c, flat in (("ball", _ball, _BALL, False), ("plate", _plate, _PLATE, True)):
            V, T = surface_nets(*sample_grid(f, tuple(c - 1.4), tuple(c + 1.4), .036), .036); SHAPES[n] = (f, c, flat, V, T, unit(grad(f, V, .02)).astype(F))
    return SHAPES


def _posed(s, r, only=("ball", "plate"), move=(0, 0, 0)):
    out = []; k = 0
    for n in only:
        f, c, flat, V, T, N = _shapes()[n]; p = _paint(s, r, c, flat); g = Group(None, [(f, p)]); g.lo, g.hi = (c - 2).astype(F), (c + 2).astype(F); pc = Piece("x", "x", 1.7); pc.groups = [g]; C = pc.shade(V, N, 0, s.look if s else Look()); out.append((V + np.asarray(move, F), T + k, N, C, np.full(len(V), 1.0 if getattr(p, "lit", 0) else 0, F))); k += len(V)
    return tuple(np.concatenate(q) for q in zip(*out))


def tile(s, r, text, size=(280, 166)):
    return label(shoot(_posed(s, r), YAW, PITCH, size, 3.12, (_BALL + _PLATE) / 2 + [0, 0, .17], floor=False), text)


def board(path, names=()):
    """names: styles and recipes.  Nothing = every recipe; "all" = the sheet of all styles.  Each style starts a new row."""
    if list(names) == ["all"]: return overview(path)
    cols = 6; tiles = []; L = []
    for n in names:
        if n in STYLES or L and L[-1][0]: L += [None] * (-len(L) % cols)
        L += tiles_of(n)
    L = L or [(None, r, r) for r in RECIPES]                                              # ink is a style and a recipe
    return sheet([np.zeros((166, 280, 3)) if q is None else tile(*q) for q in L], cols, path)


def _night(s, size):
    """The style as players meet it: four surfaces and the glow in the dark, 26 pixels to the stud, about 30 studs away."""
    P = [_posed(s, r, ("ball",), _R * (2.7 * (i - 2)) - _BALL + [0, 0, 1.3]) for i, r in enumerate(("skin", "skin2", "plate", "cloth", "glow"))]; o = np.cumsum([0] + [len(p[0]) for p in P]); P = [(p[0], p[1] + k, *p[2:]) for p, k in zip(P, o)]; w, h = size
    return label(shoot(tuple(np.concatenate(q) for q in zip(*P)), YAW, PITCH, size, h * 13.4 / w, np.array([0, 0, 1.3]), floor=False, light=.17), "at night: skin, skin2, plate, cloth, glow")


def overview(path, cols=7, size=(250, 148)):
    """One band per style, earliest wave first: its name, its glow from hot to cool and its look at night, then its twelve roles, then its other recipes."""
    from PIL import ImageFont
    big, small = (ImageFont.load_default(z) for z in (26, 13)); w, h = size; rows = []
    for key, s in STYLES.items():
        m = importlib.import_module("styles." + key); name = (m.__doc__ or key).split("(")[0].split(":")[0].strip().rstrip("."); own = sorted({r for r, _ in s.roles.values()}, key=lambda r: list(s.own).index(r) if r in s.own else 99)
        T = [tile(s, r, "%s (%s)" % (r, s.roles[r][0]) if r in s.roles else r.split(".")[1], size) for _, r, _ in tiles_of(key)]; n = -(-len(T) // cols); T += [np.zeros((h, w, 3))] * (n * cols - len(T)); im = Image.new("RGB", (330, h * n), (14, 15, 18)); d = ImageDraw.Draw(im); d.text((12, 8), name, fill=(240, 240, 240), font=big); d.text((13, 40), 'wave %d, style("%s")' % (m.WAVE, key), fill=(170, 174, 182), font=small)
        for i, q in enumerate(("hot", "mid", "cool")): d.rectangle((12 + 100 * i, 62, 106 + 100 * i, 92), fill=s.pal[q]); d.text((14 + 100 * i, 95), "%s %s" % (q, s.pal[q]), fill=(170, 174, 182), font=small)
        a = np.asarray(im) / 255.0; g = _night(s, (330, min(h * n - 118, 110))); a[118:118 + g.shape[0]] = g; rows.append(np.concatenate([a, np.concatenate([np.concatenate(T[i:i + cols], 1) for i in range(0, len(T), cols)])], 1)); rows.append(np.full((4, rows[-1].shape[1], 3), .35))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True); Image.fromarray((np.clip(np.concatenate(rows[:-1]), 0, 1) * 255).astype(np.uint8)).save(path); return path
