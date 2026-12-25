"""Clips of The Mooring Party.  Three men on one waist: each has a torso, a head and two arms of his own (see gang.py), and the six legs belong to all of them.
bend(k, fwd, side, twist) turns a man's waist or neck in his own terms; tool() and place() move what he holds and bring his hands along."""
from kit import *
from motion import bake, curve as key, ease, bump, grid, scale, mark_hit, second_hit, fit, _step, _steps, _low
from gang import *

STILL = lambda l, t: ((0, 0, 0), 0)


def val(t, keys): return float(key(t, keys)[0])
def vec(t, keys): return key(t, keys)


def man(ch, k, fwd=0.0, side_=0.0, twist=0.0, head=(0, 0, 0)): ch[k + "Torso"] = bend(k, fwd, side_, twist); ch[k + "Head"] = bend(k, *head)


def free_arm(ch, up=(0, 0, 0), low=(0, 0, 0), hand=(0, 0, 0)):
    """The boathook man's empty left arm.  Degrees: raised forwards, out to his left, twisted; the same for the elbow and the wrist."""
    for n, (u, o, w) in (("UpperArmL", up), ("LowerArmL", low), ("HandL", hand)): ch["Hook" + n] = bend("Hook", -u, o, w)


def walk(rig):
    """Six feet that never agree: a slow drag forward with the three men swaying apart and together."""
    L = scale(rig); T = 2.7; duty = .66

    def make(sink, reach_):
        sw = 2.15 * L * reach_

        def body(t):
            a = 2 * np.pi * t / T; ch = dict(pos=(.13 * L * np.sin(a + .3), -(.10 * L + sink) + .07 * L * np.cos(2 * a - .4), .05 * L * np.sin(2 * a)), rot=(1.4 * np.sin(2 * a + .6), 3.2 * np.sin(a), 2.6 * np.sin(a + .3)))
            for i, k in enumerate(MEN): q = a - 2.1 * i; man(ch, k, (-2, 1, 1)[i] + (3.0, 3.6, 4.2)[i] * np.sin(2 * a - 1.3 * i - .8), (2.4, 2.2, 3.4)[i] * np.sin(q), 3.0 * np.cos(q), (2.2 * np.sin(2 * a - 1.3 * i - 1.6), -(2.6, 3, 4.5)[i] * np.sin(q - .6), 5 * np.cos(q - .5)))
            tool(rig, ch, "Post", (0, .02 * np.sin(2 * a), .07 * np.sin(2 * a - 1.1)), (1.5 * np.sin(2 * a), 2.6 * np.sin(a), 0)); tool(rig, ch, "Ring", (0, .03 * np.sin(2 * a), .08 * np.sin(2 * a - 2.2)), (5 * np.sin(2 * a - 2.6), 0, 3 * np.sin(a - 2)))
            tool(rig, ch, "Hook", (.03 * np.sin(a), .05 * np.sin(a - 1), .10 * np.sin(2 * a - 2.9)), (3.0 * np.sin(a - 1), 2.2 * np.sin(a - 1.6), 0)); free_arm(ch, (9 * np.sin(a + 1), 5 + 3 * np.sin(2 * a), 0), (8 + 8 * np.sin(a + .4), 0, 0), (6 * np.sin(a), 0, 0)); return ch
        return bake(rig, "walk", T, np.linspace(0, T, 41), body, lambda l, t: _step(rig, l, t, T, sw, duty, .55 * L, 14), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T))
    return fit(make, rig, "walk")


# ---------------------------------------------------------------- the front man drives his post
def drive(rig):
    """The front man rises to his full height with the post over his head, hangs there, and bows from the waist to drop it like a pile.  The other two are dragged up behind him."""
    T, up, go, hit, off = 5.0, 1.25, 1.95, 2.30, 3.15

    def body(t):
        r = vec(t, [(0, 0), (up, (9, 0, 0)), (go, (11, 0, 0)), (hit, (-11, 0, 0), "in"), (hit + .16, (-13, 0, 0)), (off, (-12, 0, 0)), (4.2, (2, 0, 0)), (T, 0)]); p = vec(t, [(0, 0), (.45, (0, -.28, -.05)), (up, (0, .10, .18)), (go, (0, .14, .22)), (hit, (0, -.88, -.46), "in"), (hit + .16, (0, -1.00, -.48)), (off, (0, -.95, -.46)), (4.2, (0, -.10, 0)), (T, 0)]); ch = dict(pos=p, rot=r); shake = 1.4 * np.sin(t * 40) * np.exp(-7 * max(t - hit, 0)) * (t > hit)
        man(ch, "Post", val(t, [(0, 0), (.45, 10), (up, -20), (go, -23), (hit, 48, "in"), (hit + .16, 53), (off, 52), (off + .45, 34), (4.25, -4), (T, 0)]), val(t, [(0, 0), (go, 0), (hit, 7), (off, 7), (4.2, 0)]), 0, (val(t, [(0, 0), (.45, 4), (up, -16), (go, -18), (hit, -14), (off, -20), (4.2, 5), (T, 0)]) + shake, val(t, [(0, 0), (up, 6), (go, 7), (hit, 22), (off, 24), (4.2, 0)]), val(t, [(0, 0), (up, 12), (go, 14), (hit, 14), (off, 20), (4.2, 0)])))
        c = vec(t, [(0, GC["Post"]), (.45, (.10, 3.55, 7.05)), (up, (-1.00, 2.35, 10.20)), (go, (-1.10, 2.15, 10.50)), (go + .18, (-.95, 3.70, 9.0), "in"), (hit, (-.66, 5.30, 3.38), "in"), (hit + .14, (-.66, 5.30, 3.44)), (off, (-.66, 5.30, 3.38)), (off + .45, (-.50, 5.25, 5.2)), (3.95, (-.25, 4.6, 6.9)), (4.3, (.05, 3.75, 7.7)), (T, GC["Post"])]); a = vec(t, [(0, GA["Post"]), (.45, (-.36, -.12, .92)), (up, (-.05, .02, 1)), (go, (-.09, .06, 1)), (hit, (.0, -.03, 1)), (off, (0, -.03, 1)), (off + .5, (-.05, -.35, 1)), (4.3, (-.30, .10, .95)), (T, GA["Post"])]); place(rig, ch, "Post", c, a, swivel=[val(t, [(0, 0), (up, 24), (go, 24), (hit, 30), (off, 30), (4.4, 0)])] * 2, root=(p, r))
        w = ease(t, .3, up) * (1 - ease(t, go, hit)); f = ease(t, go + .05, hit + .1) * (1 - ease(t, off, 4.4)); s = shake * .8
        man(ch, "Ring", -7 * w + 13 * f + s, 5 * w - 6 * f, -6 * w, (-6 * w + 14 * f + s, 0, -16 * w + 10 * f)); tool(rig, ch, "Ring", (0, .25 * f, -.10 * w + .42 * f), (26 * f, 0, 0))
        man(ch, "Hook", -5 * w + 12 * f - s, -5 * w + 6 * f, 7 * w, (-8 * w + 12 * f - s, 6 * w, 24 * w - 12 * f)); tool(rig, ch, "Hook", (.15 * f, .15 * w, .2 * w + .15 * f), (6 * w - 10 * f, 9 * f, 0)); free_arm(ch, (24 * w + 12 * f, 14 * w + 34 * f, 0), (24 * w + 20 * f, 0, 0)); return ch
    A_, miss = bake(rig, "drive", T, grid(T, (go - .1, go + .1), (go + .1, hit + .3), (off, off + .6), n=44), body, STILL, windUpEnds=go, hitTime=hit, hitWindow=[round(hit - .08, 3), round(hit + .12, 3)], events=[dict(t=.45, name="Heave"), dict(t=hit, name="PostLands"), dict(t=off, name="PostLifts")])
    return mark_hit(rig, A_, hit, ["Weapon_Post"])


# ---------------------------------------------------------------- the whole bundle turns once
SPIN = dict(T=6.6, go=1.75, end=5.25, back=-24.0)


def turned(t):
    """Heading of the bundle in degrees: it winds up to the right and then goes once round to the left."""
    S = SPIN; g, e = S["go"], S["end"]
    if t <= g: return val(t, [(0, 0), (1.35, S["back"]), (g, S["back"] - 2)])
    if t >= e: return 360.0
    u = np.linspace(0, 1, 101); w = np.minimum(u / .22, 1) ** 1.2 * np.minimum((1 - u) / .30, 1) ** .9; q = np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2)]; return S["back"] - 2 + (362 - S["back"]) * float(np.interp((t - g) / (e - g), u, q / q[-1]))


def shuffle(rig, n=10):
    """feet(): two sets of three feet step round in turn, each foot planted while the bundle turns over it."""
    order = {l["name"]: i % 2 for i, l in enumerate(sorted(rig.legs, key=lambda l: math.atan2(rig.j[l["foot"]]["pos"][0], -rig.j[l["foot"]]["pos"][2])))}; D = 360 / n

    def feet(l, t):
        y = turned(t) if t > SPIN["go"] else 0.0; y = max(y, 0.0); g = order[l["name"]]; done = 0.0; lift = 0.0
        for i in range(g, n, 2):
            goal = min(D * (i + 1) + D / 2, 360.0) if i < n - 2 else 360.0; u = np.clip((y - D * i) / D, 0, 1); u = float(ease(u, .08, .92))
            if u <= 0: break
            if u < 1: lift = .50 * np.sin(np.pi * u); done = done + (goal - done) * u; break
            done = goal
        P = np.array(rig.j[l["foot"]]["pos"], float); return euler((0, done, 0)) @ P - P + [0, lift, 0], 0, done
    return feet


def spin(rig):
    """They wind up to one side, and then the whole bundle goes round once, slowly gathering way, with post, ring and boathook held out.  Half way round the knot looks at you."""
    S = SPIN; T, g, e = S["T"], S["go"], S["end"]; hit = 3.1

    def body(t):
        w = ease(t, .2, 1.3) * (1 - ease(t, g, g + .5)); f = ease(t, g - .05, g + .85) * (1 - ease(t, e - .45, e + .75)); y = turned(t); b = np.sin(np.radians(max(y, 0)) * 5); r = (0 - 2 * w, y, 0); p = (0, -.16 * w - .42 * f + .07 * b * f - .12 * bump(t, e - .1, e + .7), 0); ch = dict(pos=p, rot=r); lag = f * (1 - ease(t, e - .9, e)); over = bump(t, e - .35, e + .6)
        man(ch, "Post", -6 * w + 9 * f, 0, 10 * w - 12 * lag + 12 * over, (4 * w - 6 * f, 0, -20 * w + 16 * lag)); place(rig, ch, "Post", mixv(GC["Post"], (.35, 2.95, 7.3), (-.25, 4.10, 7.45), w, f), mixv(GA["Post"], (-.62, -.05, .78), (-.78, .60, .20), w, f), swivel=(10 * f, 18 * f))
        man(ch, "Ring", -8 * w + 8 * f, 0, 10 * w - 12 * lag + 12 * over, (-4 * w - 12 * f, 0, -14 * w + 16 * lag)); tool(rig, ch, "Ring", (0, -.12 * w + .62 * f, .1 * w + .95 * f), (12 * w + 58 * f, 0, 0), swivel=(8 * f, 8 * f))
        man(ch, "Hook", -8 * w + 6 * f, 0, 10 * w - 12 * lag + 12 * over, (0 - 8 * f, 0, -16 * w + 16 * lag)); place(rig, ch, "Hook", mixv(GC["Hook"], (1.70, 2.9, 7.6), (1.75, 4.15, 7.25), w, f), mixv(GA["Hook"], (.05, -.10, 1), (-.52, .74, .42), w, f), swivel=(0, 0)); free_arm(ch, (18 * w + 40 * f, 8 * w + 26 * f, 0), (24 * w - 14 * f, 0, 0)); return ch
    A_, miss = bake(rig, "spin", T, grid(T, (g, e), n=None) if False else sorted({round(float(q), 4) for q in list(np.linspace(0, g, 19)) + list(np.linspace(g, e, 85)) + list(np.linspace(e, T, 14))}), body, shuffle(rig), windUpEnds=g, hitTime=hit, hitWindow=[round(g + .45, 3), round(e - .4, 3)], events=[dict(t=.2, name="WindUp"), dict(t=g, name="SpinStarts"), dict(t=round(g + (e - g) * .49, 3), name="KnotInFront"), dict(t=e, name="SpinEnds")])
    return mark_hit(rig, A_, hit, ["Weapon_Post", "Weapon_Ring", "Weapon_Boathook"], path=True)


def mixv(a, b, c, w, f): a, b, c = (A(*q) for q in (a, b, c)); return a + (b - a) * w * (1 - f) + (c - a) * f


GC = {k: TURN[k].T @ wb(k, *REST[k][0]) for k in MEN}; GA = {k: TURN[k].T @ db(k, *REST[k][1]) for k in MEN}


# ---------------------------------------------------------------- hit
def stagger(rig):
    """The knot slips: its two halves spring open, the rope goes slack, and for two seconds three men fall three ways and nobody holds anybody."""
    T = 3.8; ex = [.50, 2.70]

    def body(t):
        h = ease(t, 0, .16) * (1 - ease(t, .16, .6)); f = ease(t, .12, .62) * (1 - ease(t, 2.6, 3.4)); r = lambda q, ph=0.0: np.exp(-1.3 * t) * np.sin(q * t + ph); sway = np.sin(2 * np.pi * (t - .6) / 1.35) * f
        ro = vec(t, [(0, 0), (.16, (10, 0, 0)), (.62, (-13, 14, 4)), (1.5, (-14, 17, -3)), (2.6, (-13, 15, 2)), (3.35, (2, 2, 0)), (T, 0)]); p = vec(t, [(0, 0), (.16, (0, -.05, .22)), (.62, (0, -.55, -.22)), (1.5, (.10, -.62, -.25)), (2.6, (-.05, -.58, -.22)), (3.35, (0, -.08, 0)), (T, 0)]); ch = dict(pos=p, rot=ro)
        man(ch, "Post", -20 * h + 17 * f + 3 * sway, 5 * sway, 0, (-26 * h + 16 * f, 8 * sway, 8 * f)); tool(rig, ch, "Post", (0, .1 * h + .35 * f, .35 * h - .25 * f), (-14 * f, 14 * f + 4 * sway, 0))
        man(ch, "Ring", -14 * h + 20 * f + 3 * sway, -4 * sway, 0, (-22 * h + 10 * f, -8 * sway, -10 * f)); tool(rig, ch, "Ring", (0, .05 * h - .1 * f, .5 * h - .32 * f), (30 * h - 8 * f + 6 * sway, 0, 0))
        man(ch, "Hook", -12 * h + 17 * f - 3 * sway, 7 * f + 4 * sway, 0, (-20 * h + 12 * f, 14 * sway, 12 * f)); tool(rig, ch, "Hook", (.2 * f, .2 * f, .5 * h), (-8 * f, -14 * f + 4 * sway, 0)); free_arm(ch, (46 * h + 10 * f, 20 * h + 30 * f + 8 * sway, 0), (20 * h + 24 * f, 0, 0), (14 * f, 0, 0))
        o = val(t, [(0, 0), (.10, 0), (.46, 118, "in"), (.64, 92), (.82, 108), (1.0, 101), (2.62, 102), (2.98, -3, "in"), (3.10, 4), (3.25, 0)]); ch["BightR"] = (0, o, 0); ch["BightL"] = (0, -o * .93, 0); return ch
    return bake(rig, "stagger", T, grid(T, (0, .7), (.7, 1.2), (2.5, 3.3), n=36), body, STILL, weakSpotOpen=ex, events=[dict(t=0.0, name="Hit"), dict(t=ex[0], name="WeakSpotOpen"), dict(t=ex[1], name="WeakSpotClosing"), dict(t=2.98, name="KnotShuts"), dict(t=T, name="Recovered")])


# ---------------------------------------------------------------- the end
def death(rig):
    """The rope slips down, the six legs go one after another, and the three of them open outwards like a sheaf when the twine is cut."""
    T, g0, g1 = 5.6, 1.55, 2.25; hull = getattr(rig, "hull", None); DROP = -(min(float(P[:, 1].min()) for n, P in hull.items() if n == "Bundle") - .02) if hull else -3.6
    flop = dict(Hook=(1.95, 2.75), Ring=(2.05, 2.90), Post=(2.20, 3.20)); low = dict(Post=74.0, Ring=52.0, Hook=62.0); nod = dict(Post=-34.0, Ring=-30.0, Hook=-30.0); hand = [-10.0]

    def body(t, low=low):
        p = vec(t, [(0, 0), (.18, (0, -.05, .2)), (.8, (.22, -.25, .05)), (1.25, (-.18, -.32, -.05)), (g0, (0, -.30, 0)), (g1, (0, DROP, 0), "in"), (g1 + .16, (0, DROP + .22, 0), "out"), (g1 + .34, (0, DROP, 0), "in")]); ro = vec(t, [(0, 0), (.18, (8, 4, 2)), (.8, (-3, -6, -5)), (1.25, (2, 5, 5)), (g0, (2, 2, 1)), (g1, 0, "in")]); ch = dict(pos=p, rot=ro); h = bump(t, 0, .5); s = np.sin(5 * t) * (1 - ease(t, 1.2, g0)) * ease(t, 0, .4)
        for k in MEN:
            a, b = flop[k]; u = val(t, [(a, 0), (a + .22, .04), (b, 1, "in")]); j = .05 * bump(t, b, b + .36); sg = dict(Post=1, Ring=-1, Hook=.8)[k]; man(ch, k, -14 * h + 9 * ease(t, .9, g0) * (1 - u) + low[k] * (u - j), 6 * s * sg, 0, (-22 * h + 12 * ease(t, .5, 1.5) * (1 - u) + nod[k] * u, 10 * s * sg + dict(Post=12, Ring=-10, Hook=14)[k] * u, dict(Post=34, Ring=-22, Hook=-30)[k] * u)); lay(rig, ch, k, u, t, h, (p, ro))
        e1, e2 = ease(t, .4, 1.4), ease(t, 2.0, 2.7); free_arm(ch, (40 * h + 24 * e1 * (1 - e2) + hand[0] * e2, 14 * h + 10 * e1 + 52 * e2, 0), (10 * e1 - 44 * e2, 0, 0), (-16 * e2, 0, 0)); o = 34 * ease(t, .5, 1.3) + 40 * ease(t, g0, g1); ch["BightR"] = (0, o, 0); ch["BightL"] = (0, -o * .8, 0); return ch

    def feet(l, t):
        i = rig.legs.index(l); u = val(t, [(g0 + .02 * i, 0), (g1 + .02 * i, 1, "in")]); P = np.array(rig.j[l["foot"]]["pos"], float); d = P * [1, 0, 1]; d = d / np.linalg.norm(d); return d * .90 * u, 0, 0, -44 * l["s"] * u
    if hull:                                                                             # how far every man can fall before he lies on the floor
        for k in MEN:
            lo, hi = 20.0, 105.0; ps = [k + "Torso"]
            for _ in range(14):
                m = (lo + hi) / 2; q = {k + "Torso": bend(k, m, 0, 0)}
                if _low(rig, rig.solve(q, ((0, DROP, 0), (0, 0, 0))), ps) > .02: lo = m
                else: hi = m
            low[k] = lo
        end = ((0, DROP, 0), (0, 0, 0))

        def rest(f, lo, hi):                                                         # the largest angle at which something still lies on the floor and not under it
            for _ in range(14):
                m = (lo + hi) / 2
                if f(m) > .02: lo = m
                else: hi = m
            return lo
        for k in MEN: nod[k] = rest(lambda m: _low(rig, rig.solve({k + "Torso": bend(k, low[k], 0, 0), k + "Head": bend(k, m, dict(Post=12, Ring=-10, Hook=14)[k], dict(Post=34, Ring=-22, Hook=-30)[k])}, end), [k + "Head"]), -58.0, 10.0)

        def arm(m): q = {"HookTorso": bend("Hook", low["Hook"], 0, 0)}; free_arm(q, (m, 62, 0), (-34, 0, 0), (-16, 0, 0)); return _low(rig, rig.solve(q, end), ["HookHandL", "HookLowerArmL"])
        hand[0] = rest(arm, -50.0, 60.0)
    return bake(rig, "death", T, grid(T, (0, .5), (.5, g0), (g0, g1 + .4), (2.4, 3.35), n=44), body, feet, guard="trunk", holds=True, legsGiveWay=round(g0 + .02, 3), events=[dict(t=0.0, name="Hit"), dict(t=g0, name="LegsGiveWay"), dict(t=g1, name="BodyDown"), dict(t=3.2, name="PostFalls"), dict(t=3.6, name="FadeGlow"), dict(t=T, name="End")])


def lay(rig, ch, k, u, t, h, root):
    """What becomes of the tools: all three end flat on the floor in front of the men who carried them."""
    drop = root[0][1]; c = dict(Post=(-.35, 5.10, .52), Ring=(0, 5.2, .30), Hook=(1.7, 4.9, .35))[k]; a = dict(Post=(-.92, .38, .02), Ring=(0, .10, -1), Hook=(.20, 1, .05))[k]; c0 = GC[k] + A(0, 0, .5 * h); w = ease(u, .15, 1.0); tilt = GA[k] + (nrm(a) - GA[k]) * w; cc = c0 + (A(*c) - A(0, 0, drop) - c0) * w + A(0, .3, 1) * dict(Post=0, Ring=1.5, Hook=.5)[k] * bump(w, 0, 1); place(rig, ch, k, cc, tilt, swivel=(14 * w, 14 * w))
    if u > 0 and getattr(rig, "mesh_hull", None):
        on, P = rig.mesh_hull[dict(Post="Weapon_Post", Ring="Weapon_Ring", Hook="Weapon_Boathook")[k]]
        for _ in range(3):                                                           # nothing they drop goes through the boards
            M = rig.solve(ch, root)[on]; low = float((P @ M[1, :3]).min() + M[1, 3])
            if low > .03: break
            cc = cc + A(0, 0, .05 - low); place(rig, ch, k, cc, tilt, swivel=(14 * w, 14 * w))


def make_clips(): return dict(slam=None, sweep=None, walk=walk, drive=drive, spin=spin, stagger=stagger, death=death)
