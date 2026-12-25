"""The art styles, one file each: styles/<key>.py.  They are found by themselves, so adding a style never touches a shared file.  See "Adding a style" in README.md.
In a creature's script:  st = style("pier")  for the materials, and  styles.<key>.<name>(...)  for the rigs and shape helpers of one style."""
import importlib, os, re, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = ("skin", "skin2", "plate", "trim", "cloth", "wood", "bone", "claw", "dark", "rope", "glow", "eye")
BROKEN = {}                            # key -> what is wrong with that file


def keys():
    """Every style file, whether it loads or not."""
    return sorted(f[:-3] for f in os.listdir(HERE) if f.endswith(".py") and f[:-3].isidentifier() and not f.startswith("_"))


def why(key):
    if key in BROKEN: return "lib/styles/%s.py cannot be used: %s" % (key, BROKEN[key])
    import paint; return "there is no style called %s.  Styles: %s" % (key, ", ".join(paint.STYLES))


def _reason(e, key):
    at = [q.lineno for q in traceback.extract_tb(e.__traceback__) if os.path.basename(q.filename) == key + ".py"]; line = e.lineno if isinstance(e, SyntaxError) else at[-1] if at else None
    return str(e) if isinstance(e, AssertionError) and str(e) else "%s: %s%s" % (type(e).__name__, getattr(e, "msg", None) or e, " (line %d)" % line if line else "")


def _import(key):
    """kit and creature are built on the styles.  A style file that imports one of them would leave it half loaded for everybody, so it is not even started."""
    bad = re.search(r"^[ \t]*(?:from|import)[ \t]+(kit|creature|view|check|swatches|cli)\b", open(os.path.join(HERE, key + ".py"), encoding="utf-8").read(), re.M); assert not bad, "a style file must not import %s; it can use paint, rig, mesh, shapes, motion and sdf" % bad.group(1)
    return importlib.import_module("styles." + key)


def _check(key, m):
    """What every style file needs."""
    import paint
    s = getattr(m, "STYLE", None); assert isinstance(s, paint.Style), "it has no STYLE = Style(...)"; assert s.name == key, "its Style is called %s, but the name must be the file's: %s" % (s.name, key); assert isinstance(getattr(m, "WAVE", None), int), "it has no WAVE = <number>"
    miss = [r for r in ROLES if r not in s.roles]; assert not miss, "these roles are missing: %s" % ", ".join(miss)
    for n, call in getattr(m, "START", {}).items(): assert callable(getattr(m, call.split("(")[0], None)), "START names the rig %s, but there is no function %s" % (n, call.split("(")[0])


def _try(s):
    """Makes the paint of every role once, without painting."""
    for r, (n, _) in s.roles.items(): assert s.find(n), "the role %s wants a recipe called %s, which does not exist" % (r, n); s(r)


def load():
    """Fills paint.STYLES and paint.RECIPES, earliest wave first.  paint.py calls it once.  A file with a mistake is left out with a note, so that a style someone is still writing does not stop everybody else."""
    import paint
    shared, good = dict(paint.RECIPES), {}

    def fail(k, e): BROKEN[k] = _reason(e, k); good.pop(k, None); print("NOTE", why(k))

    def fill():
        paint.RECIPES.clear(); paint.RECIPES.update(shared); paint.STYLES.clear()
        for k in sorted(good, key=lambda k: (good[k].WAVE, k)):
            s = paint.STYLES[k] = good[k].STYLE; s.own = paint._OWN.get(good[k].__name__, {})
            for n, r in s.own.items(): paint.RECIPES.setdefault(n, r)                    # a name that is taken stays with the shared recipe or the earlier wave
    for k in keys():
        try: m = _import(k); _check(k, m); good[k] = m
        except Exception as e: fail(k, e)
    fill()
    for k in list(good):
        try: _try(good[k].STYLE)
        except Exception as e: fail(k, e); fill()


import paint                           # for scripts that import styles first; last, because paint.py calls load()
