"""Clips for Snuffwing.  Offsets are in Roblox axes: x right, y up, z back (forward is negative).
A wing has two hinges.  "Hinge" turns it about the upright axis, "Wing" first opens it sideways (z) and then tips it forward (x).  wings(turn, tip, open) writes both sides for the RIGHT wing's sense:
    (0, 0, 0)       shut above the back
    (0, -60, 60)    spread like a pinned moth, the two sleeping faces look forward
    (90, -90, 90)   shut again, but in front of the body.  This is the same attitude as (0, -90, 0), so from there the shut sail can swing straight up again."""
from kit import *


def wings(turn=0.0, tip=0.0, open_=0.0, left=None):
    l = left or (turn, tip, open_); return dict(RightHinge=(0, turn, 0), RightWing=(tip, 0, -open_), LeftHinge=(0, -l[0], 0), LeftWing=(l[1], 0, l[2]))


def wtracks(t, R, L=None):
    """Keys of (turn, tip, open) for the right wing, and for the left one if it differs."""
    r = np.asarray(key(t, R), float); l = r if L is None else np.asarray(key(t, L), float); return wings(*r, left=tuple(l))


def feel(t, R, L=None):
    """Keys of (shaft up x, shaft out y, tip x) for both feelers."""
    r = np.asarray(key(t, R), float); l = r if L is None else np.asarray(key(t, L), float); return dict(RightFeeler=(r[0], -r[1], 0), RightFeelerTip=(r[2], 0, 0), LeftFeeler=(l[0], l[1], 0), LeftFeelerTip=(l[2], 0, 0))


still = lambda l, t: ((0, 0, 0), 0)


def least(f, a, b, n=7):
    """Smallest value between a (not enough) and b (enough) for which f is true."""
    if f(a): return a
    for _ in range(n): m = (a + b) / 2; a, b = (a, m) if f(m) else (m, b)
    return b


def dry(rig, move, combs=.05, tail=True, drop=lambda t: 0.0):
    """The same movement with the hanging abdomen and the two combs lifted just clear of the floor."""
    if not getattr(rig, "hull", None): return move
    def f(t):
        q = move(t); q = {k: np.asarray(a, float) + (0 if np.ndim(a) else np.zeros(3)) if np.ndim(a) else np.array([a, 0, 0], float) for k, a in q.items()}
        low = lambda ps: motion._low(rig, rig.solve({j: q[j] for j in rig.order if j in q}, (q["pos"] - [0, drop(t), 0], q["rot"])), ps)
        def lifted(j, sign, most, ps, gap):
            a0 = q.get(j, np.zeros(3)).copy()
            def ok(x): q[j] = a0 + [sign * x, 0, 0]; return low(ps) >= gap
            ok(least(ok, 0.0, most))
        if tail: lifted("Abdomen", -1, 24, ["Abdomen"], .02); lifted("Tail", -1, 30, ["Tail"], .02)
        lifted("Head", 1, 45, ["Head"], .03)
        for s in ("Left", "Right"): lifted(s + "Feeler", 1, 80, [s + "Feeler", s + "FeelerTip"], combs)
        return q
    return f


def clip(rig, name, T, times, move, feet, **meta):
    A, miss = bake(rig, name, T, np.unique(np.round(times, 4)), dry(rig, move), feet, guard="trunk", **meta)
    if miss > .02: print("   note: %s: a leg falls %.2f studs short" % (name, miss))
    return A


# ------------------------------------------------------------------ walk: a low crawl on three feet at a time, the sail sways after the body
def walk(rig, T=3.2, duty=.64, sweep=2.0):
    def feet(l, t): return motion._step(rig, l, t, T, sweep, duty, .75, 0)
    def move(t):
        a = 2 * np.pi * t / T; s, c = np.sin(a), np.cos(a); q = dict(pos=(.16 * np.sin(a - .4), -.13 + .07 * np.cos(2 * a), 0), rot=(1.0 * np.sin(2 * a), 3.0 * c, 2.2 * s), Abdomen=(1.5 * np.sin(2 * a - .6), -7 * np.cos(a - .7), 0), Tail=(1.5 * np.sin(2 * a - 1.2), -10 * np.cos(a - 1.4), 0), Head=(-3 + 3 * np.sin(2 * a - .9), -5 * c, 3 * s))
        lag = 5.5 * np.sin(a - 1.1); q.update(wings(0, 3.0 * np.sin(2 * a - 1.2) - 2, 1.5 + lag, left=(0, 3.0 * np.sin(2 * a - 1.2) - 2, 1.5 - lag))); q.update(feel(0, [(0, (3 * np.sin(a - .5) + 2, 4 * np.sin(a), 5 * np.sin(a - 1.3)))], [(0, (-3 * np.sin(a - .5) + 2, -4 * np.sin(a), -5 * np.sin(a - 1.3)))])); return q
    return clip(rig, "walk", T, np.linspace(0, T, 41), move, feet, loop=True, groundSpeed=round(sweep / (duty * T), 3), stridePerCycle=round(sweep / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))


# ------------------------------------------------------------------ clap: spreads the wings, two sleeping faces look at the players, then the wings slam shut in front of it
def clap(rig):
    T, show, up, hit = 7.0, 1.9, 2.75, 3.12
    def move(t):
        q = tracks(t, pos=[(0, 0), (.7, (0, -.45, .10)), (show, (0, .30, .55)), (up, (0, .38, .70)), (hit, (0, -.10, -.75), "in"), (hit + .3, (0, -.18, -.80)), (4.6, (0, -.10, -.35)), (T, 0)], rot=[(0, 0), (.7, -3), (show, (9, 0, 0)), (up, (11, 0, 0)), (hit, (-3, 0, 0), "in"), (4.4, (-1, 0, 0)), (T, 0)],
                   Abdomen=[(0, 0), (show, -8), (up, -9), (hit, 8, "in"), (4.4, 3), (T, 0)], Tail=[(0, 0), (show, -8), (up, -10), (hit, 14, "in"), (4.4, 4), (T, 0)], Head=[(0, 0), (.7, -8), (show, 6), (up, 8), (hit, -22, "in"), (3.9, -22), (5.4, -6), (T, 0)])
        q.update(wtracks(t, [(0, (0, 0, 0)), (.6, (0, 3, 6)), (show, (6, -70, 64)), (up, (-4, -72, 68)), (hit, (90, -90, 90), "in"), (hit + .12, (86, -90, 88)), (hit + .28, (90, -90, 90)), (4.3, (0, -90, 0)), (6.2, (0, 4, 0)), (T, (0, 0, 0))]))
        q.update(feel(t, [(0, (0, 0, 0)), (.8, (-6, 0, -4)), (show, (-30, 44, -42)), (up, (-32, 48, -44)), (hit, (-22, 56, -30)), (4.6, (-22, 50, -36)), (6.0, (0, 0, 0)), (T, (0, 0, 0))])); return q
    A = clip(rig, "clap", T, motion.grid(T, (up, hit + .35), (hit + .35, 4.6), hit, n=54), move, still, windUpEnds=up, hitTime=hit, hitWindow=[hit - .10, hit + .15], weakSpotOpen=[1.3, hit - .08], events=[dict(t=.6, name="WingsOpen"), dict(t=up, name="Swing"), dict(t=hit, name="Clap"), dict(t=T, name="Recovered")])
    motion.mark_hit(rig, A, hit, ["RightWing", "LeftWing"], radius=5.4, path=False); A["hitPoint"] = [0.0, A["hitPoint"][1], -6.2]; return A      # the ground between the two wings; the kit would measure from their lowest corner, far out in front


# ------------------------------------------------------------------ rake: lifts both combs high, drives them into the floor in front and drags them home
def rake(rig):
    T, up, hit, end = 6.0, 2.0, 2.45, 3.35
    def move(t):
        q = tracks(t, pos=[(0, 0), (.7, (0, -.35, .15)), (up, (0, .35, .55)), (hit, (0, -.30, -.90), "in"), (end, (0, -.25, .45)), (4.4, (0, -.1, .2)), (T, 0)], rot=[(0, 0), (up, (12, 0, 0)), (hit, (-6, 0, 0), "in"), (end, (-3, 0, 0)), (T, 0)],
                   Abdomen=[(0, 0), (up, -10), (hit, 9, "in"), (end, 3), (T, 0)], Tail=[(0, 0), (up, -10), (hit, 14, "in"), (end, 2), (T, 0)], Head=[(0, 0), (up, 24), (hit, -10, "in"), (end, -4), (T, 0)])
        q.update(wtracks(t, [(0, (0, 0, 0)), (up, (0, 14, 5)), (hit, (0, -12, 2)), (end, (0, 5, 3)), (T, (0, 0, 0))]))
        q.update(feel(t, [(0, (0, 0, 0)), (.7, (-4, 0, 0)), (up, (58, 8, 40)), (hit - .10, (6, 5, 62)), (hit, (-45, 4, 62), "in"), (end, (-45, -4, 26)), (end + .35, (-8, -3, 16)), (4.4, (8, 0, 14)), (T, (0, 0, 0))])); return q
    A = clip(rig, "rake", T, motion.grid(T, (up, end), hit, n=46), move, still, windUpEnds=up, hitTime=hit, hitWindow=[hit - .06, end], events=[dict(t=up, name="Swing"), dict(t=hit, name="Rake"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["RightFeelerTip", "LeftFeelerTip"], path=True)


# ------------------------------------------------------------------ stagger: the wings flop open and leave the candles on its back bare
def stagger(rig):
    T, op = 5.0, [1.25, 3.35]
    def move(t):
        q = tracks(t, pos=[(0, 0), (.25, (0, -.15, .45)), (.8, (.25, -.35, .30)), (1.4, (0, -.62, .10)), (3.3, (0, -.60, .10)), (T, 0)], rot=[(0, 0), (.25, (7, 4, 4)), (.8, (-3, -4, -5)), (1.4, (-12, 0, 2)), (3.3, (-11, 0, 2)), (T, 0)],
                   Abdomen=[(0, 0), (.25, -7), (1.3, 5), (3.3, 5), (T, 0)], Tail=[(0, 0), (.35, -10), (1.4, 6), (3.3, 5), (T, 0)], Head=[(0, 0), (.25, (24, 8, 6)), (.8, (8, -12, -8)), (1.4, (-18, 0, 5)), (3.3, (-16, 0, 5)), (4.2, 5), (T, 0)])
        w = 1.8 * np.sin(5 * t) * ease(t, 1.3, 1.6) * (1 - ease(t, 3.0, 3.3)); q.update(wtracks(t, [(0, (0, 0, 0)), (.25, (0, 8, 12)), (1.15, (0, 6, 84), "in"), (1.35, (0, 6, 78)), (1.6, (0, 6, 86 + w)), (3.25, (0, 6, 85 + w)), (4.7, (0, 0, 2)), (T, (0, 0, 0))], [(0, (0, 0, 0)), (.35, (0, 6, 5)), (1.45, (0, 4, 90), "in"), (1.65, (0, 4, 84)), (1.9, (0, 4, 90 - w)), (3.35, (0, 4, 89 - w)), (4.75, (0, 0, 2)), (T, (0, 0, 0))]))
        q.update(feel(t, [(0, (0, 0, 0)), (.25, (22, 10, 25)), (1.0, (-10, 20, -8)), (3.3, (-6, 20, -6)), (T, (0, 0, 0))], [(0, (0, 0, 0)), (.25, (14, 18, 34)), (1.0, (-8, 8, -10)), (3.3, (-6, 10, -8)), (T, (0, 0, 0))])); return q
    return clip(rig, "stagger", T, motion.grid(T, (0, .5), (.8, 1.8), n=46), move, still, weakSpotOpen=op, events=[dict(t=0.0, name="Hit"), dict(t=op[0], name="WeakSpotOpen"), dict(t=op[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])


# ------------------------------------------------------------------ death: the legs give way, then one wing after the other sinks open until it lies on the floor like a moth on a card
def death(rig):
    T, g0, g1 = 7.0, 1.2, 2.1; k = lambda t: float(key(t, [(g0, 0), (g1, 1, "in")])[0]); flat = dict(Right=(0.0, 98.0), Left=(0.0, 98.0)); combs = dict(Right=-20.0, Left=-20.0); sink = 0.0
    def move(t):
        q = tracks(t, pos=[(0, 0), (.3, (0, .10, .35)), (.8, (.15, -.20, .20)), (g0, (0, -.15, 0)), (T, (0, -.15, 0))], rot=[(0, 0), (.3, (6, 4, 3)), (.8, (-2, -4, -3)), (g0, 0), (g1, (-11, 0, 0)), (T, (-11, 0, 0))],
                   Abdomen=[(0, 0), (.3, -6), (g0, -2), (g1, (-10, 3, 0)), (T, (-10, 3, 0))], Tail=[(0, 0), (.3, -8), (g0, 0), (g1, (-8, 9, 0)), (2.6, (-4, 9, 0)), (T, (-4, 9, 0))], Head=[(0, 0), (.3, (24, 8, 5)), (.8, (4, -10, -6)), (g1, (8, 0, 5), "in"), (2.4, (14, 0, 6)), (2.8, (9, 0, 7)), (T, (9, 0, 7))])
        a, b = np.array([0, *flat["Right"]]), np.array([0, *flat["Left"]]); up = np.array([0, 0, -6.0])
        q.update(wtracks(t, [(0, (0, 0, 0)), (.35, (0, 6, 6)), (1.4, (0, 0, 4)), (2.3, (0, 0, 22)), (3.6, a, "in"), (3.85, a + up), (4.15, a, "in"), (T, a)], [(0, (0, 0, 0)), (.35, (0, 6, 3)), (1.6, (0, 0, 2)), (3.0, (0, 0, 16)), (4.6, b, "in"), (4.85, b + up), (5.15, b, "in"), (T, b)]))
        q.update(feel(t, [(0, (0, 0, 0)), (.3, (20, 8, 20)), (g0, (2, 0, 0)), (g1 + .15, (combs["Right"], 30, 10), "in"), (g1 + .4, (combs["Right"] + 6, 32, 10)), (g1 + .7, (combs["Right"], 32, 8), "in"), (T, (combs["Right"], 32, 8))], [(0, (0, 0, 0)), (.3, (20, 8, 20)), (g0, (2, 0, 0)), (g1 + .3, (combs["Left"], 22, 24), "in"), (g1 + .55, (combs["Left"] + 5, 24, 22)), (g1 + .85, (combs["Left"], 24, 22), "in"), (T, (combs["Left"], 24, 22))])); return q
    if getattr(rig, "hull", None):                                                           # how far everything sinks until it lies on the floor
        (a, b, p), _ = bake(rig, "death", T, [T], move, still, guard="trunk", down=lambda t: 1.0, probe=T); low = lambda ps: motion._low(rig, rig.solve(p, (a, b)), ps)
        for s, m in (("Right", 1), ("Left", -1)):
            best = None
            for tip in range(-16, 17, 2):                                                    # tipped so that the whole edge comes to lie, not one corner
                def ok(x): p[s + "Wing"] = np.array([tip, 0, -m * (125 - x)], float); return low([s + "Wing"]) >= -.02
                x = least(ok, 0.0, 60.0, 10); ok(x); M = rig.solve(p, (a, b))[s + "Wing"]; y = float((rig.hull[s + "Wing"] @ M[1, :3] + M[1, 3]).mean())
                if best is None or y < best[0]: best = (y, tip, 125 - x)
            flat[s] = (float(best[1]), float(best[2]))
        sink = float(move(T)["pos"][1] - a[1]) - .02
        print("   wings at rest:", flat, "the body sinks %.2f" % sink)
    splay = lambda l, t: ((l["side"] * .62 * ease(t, g0 + .1, g1), 0, 0), 0)
    A, miss = bake(rig, "death", T, np.unique(np.round(motion.grid(T, (0, .5), (g0, g1), (3.3, 5.2), n=50), 4)), dry(rig, move, .0, False, lambda t: sink * k(t)), splay, guard="trunk", down=k, holds=True, legsGiveWay=g0, events=[dict(t=0.0, name="Hit"), dict(t=g0, name="LegsGiveWay"), dict(t=g1, name="BodyDown"), dict(t=3.6, name="WingDown"), dict(t=4.6, name="WingDown"), dict(t=4.8, name="FadeGlow"), dict(t=T, name="End")])
    if miss > .02: print("   note: death: %.2f studs short" % miss)
    return A


CLIPS = dict(walk=walk, slam=None, sweep=None, clap=clap, rake=rake, stagger=stagger, death=death)
