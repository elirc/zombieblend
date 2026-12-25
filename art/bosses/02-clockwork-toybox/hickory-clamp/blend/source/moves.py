"""Clips of Hickory Clamp.  Tail and jaw are the two ends of one lever, so in every clip the jaw follows the tail: tail over the back, mouth wide open; tail down behind, mouth shut.  Eyes hang level (the kit does that), the rod finds its guide (rig.layers)."""
from kit import *

SHUT = -68.0                                                    # the jaw's angle when the two ridged plates lie in each other
curve_ = lambda t, k: motion.curve(t, k)[0]
STILL = lambda l, t: ((0, 0, 0), 0)


def link(q, down=118.0):
    """Jaw angle that belongs to a tail angle; `down` is the angle at which the tail lies on the floor."""
    return float(np.interp(q, [-46, -16, 0, 30, down], [22, 8, 0, -9, SHUT]))


def lowest(rig, parts, pose, root):
    W = rig.solve(pose, root); return min(float((rig.hull[p] @ W[p][1, :3]).min() + W[p][1, 3]) for p in parts)


def until(f, a, b, n=24):
    """Where f, positive at a, reaches zero on the way to b."""
    if f(b) > 0: return b
    for _ in range(n): m = (a + b) / 2; a, b = (m, b) if f(m) > 0 else (a, m)
    return a


def floor_angle(rig, root, yaw=0.0, start=60.0): return until(lambda q: lowest(rig, ["Tail"], dict(Tail=(q, 0, 0), Drum=(0, yaw, 0)), root) - .01, start, 136)


def notches(t0, gap, values, v0, over=2.5):
    """A dry hinge that gives in jerks: keys for one notch after the other."""
    out, v = [], v0
    for i, w in enumerate(values): t = t0 + gap * i; out += [(t, v), (t + .07, w + over * np.sign(w - v)), (t + .13, w)]; v = w
    return out


def keep_up(rig, A):
    """The tail never goes under the floor."""
    for i, t in enumerate(A["times"]):
        pose, root = motion.sample(dict(A, loop=False), t); q = pose["Tail"]; f = lambda x: lowest(rig, ["Tail"], {**pose, "Tail": (x, *q[1:])}, root) - .0
        if f(q[0]) < 0: A["joints"]["Tail"][i] = [round(until(f, 20, q[0]) - .05, 2), *A["joints"]["Tail"][i][1:]]
    return A


def clamp(rig):
    """Leans its tail over its back, creaks it backwards notch by notch, then beats it down behind: the whole body tips like a see-saw, the chin comes down in front and the jaw crashes shut."""
    T, up, hit = 5.0, 1.78, 2.06; P1, R1 = np.array([0, -.52, -1.05]), -8.2; q1 = floor_angle(rig, (P1, (R1, 0, 0)))
    tail_ = lambda t: float(curve_(t, [(0, 0), (.42, -17, "out"), (.74, -17)] + notches(.78, .22, (-6, 6, 18, 30), -17) + [(up, 31), (hit, q1, "in"), (hit + .12, q1 - 15, "out"), (hit + .27, q1, "in"), (2.95, q1)] + notches(3.0, .24, (92, 66, 40, 18), q1, 3) + [(4.35, 0), (4.5, -4), (T, 0)]))
    def move(t):
        q = tail_(t); d = tracks(t, pos=[(0, 0), (.45, (0, -.10, -.45)), (1.6, (0, -.24, .80)), (up, (0, -.26, .92)), (hit, P1, "in"), (hit + .10, P1 + [0, -.04, -.10]), (2.9, P1 * [1, .9, .9]), (4.2, (0, -.05, .1)), (T, 0)], rot=[(0, 0), (.45, -2.5), (1.6, 5), (up, 5.8), (hit, R1, "in"), (hit + .13, R1 + 2.2), (hit + .28, R1, "in"), (2.9, R1 + .8), (4.2, 1), (T, 0)],
                               Jaw=[(0, 0), (1.6, -5), (up, -6), (hit, 0, "in"), (2.9, 0), (T, 0)])
        d.update(Tail=(q, 0, 0), Head=(link(q, q1), 0, 0), Drum=(0, float(curve_(t, [(0, 0), (.4, 2), (1.6, -2), (hit, 0), (T, 0)])), 0)); return d
    A, miss = bake(rig, "clamp", T, motion.grid(T, (0, .4), (.74, 1.66), (up, hit), (hit, hit + .3), (2.95, 3.9), hit, n=44), move, STILL, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .06, 3), round(hit + .10, 3)], events=[dict(t=0.0, name="WindUp")] + [dict(t=round(.80 + .22 * i, 3), name="Creak") for i in range(4)] + [dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=T, name="Recovered")])
    keep_up(rig, A); motion.mark_hit(rig, A, hit, ["Head", "Jaw"], path=False); A["hitPoint"], A["hitRadius"] = [0.0, A["hitPoint"][1], -7.9], 4.6         # the length of the mouth, not a circle round its tip
    motion.second_hit(rig, A, hit, ["Tail"], path=False); A["secondHit"]["hitPoint"], A["secondHit"]["hitRadius"] = [0.0, A["secondHit"]["hitPoint"][1], 11.6], 3.3        # the outer half of the tail, not only its knob
    return A


def tail_swing(rig):
    """Lays the tail down flat behind, draws it to its left, and sweeps it round its right side as far as the shoulder."""
    T, up, hit, end = 5.3, 1.80, 2.16, 2.42
    yaw_ = lambda t: float(curve_(t, [(0, 0), (.75, 0), (1.55, -46), (up, -50), (hit, 58, "in"), (end, 100, "out"), (2.75, 95), (3.2, 95), (4.25, 6), (4.5, -3), (T, 0)]))
    tail_ = lambda t: float(curve_(t, [(0, 0), (.18, -8)] + notches(.24, .20, (18, 42, 66, 88), -8, 3) + [(1.55, 88), (up, 90), (hit, 89, "in"), (end, 83), (2.75, 85), (3.15, 84), (3.7, 60), (4.4, 6), (4.65, -4), (T, 0)]))
    def move(t):
        q = tail_(t); d = tracks(t, pos=[(0, 0), (1.55, (.35, -.30, -.25)), (up, (.40, -.34, -.30)), (hit, (-.20, -.40, .15), "in"), (end, (-.55, -.36, .30), "out"), (3.2, (-.45, -.28, .2)), (4.3, 0), (T, 0)], rot=[(0, 0), (1.55, (1.5, 9, -3)), (up, (1.5, 10, -3.5)), (hit, (0, -6, 3), "in"), (end, (0, -13, 5.5), "out"), (3.2, (0, -10, 4)), (4.3, 0), (T, 0)], Jaw=[(0, 0), (up, -4), (hit, -8), (3.2, -3), (T, 0)])
        d.update(Tail=(q, 0, 0), Head=(link(q) + float(curve_(t, [(up, 0), (hit, 16), (2.8, 10), (3.4, 0)])), 0, 0), Drum=(0, yaw_(t), 0)); return d
    A, miss = bake(rig, "tail_swing", T, motion.grid(T, (.18, 1.0), (up, end), (end, 2.8), hit, n=44), move, STILL, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .12, 3), round(end, 3)], events=[dict(t=0.0, name="WindUp")] + [dict(t=round(.26 + .20 * i, 3), name="Creak") for i in range(4)] + [dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["Tail"], path=True)


def walk(rig):
    """Low four-beat crawl: the trunk snakes and rolls over its bowed legs, the tail sways above like a mast and the jaw nods with it."""
    T, duty = 2.7, .70
    def make(sink, reach):
        sw = 3.1 * reach
        def move(t):
            a = 2 * np.pi * t / T; q = 5.0 * np.sin(2 * a - .8) - 1; return dict(pos=(.24 * np.sin(a + .3), -.10 - sink + .07 * np.cos(2 * a - .6), 0), rot=(1.2 * np.sin(2 * a + .5), 5.5 * np.cos(a - .1), -3.2 * np.sin(a + .3)), Tail=(q, 0, 0), Head=(link(q) * 1.3 + 1.5 * np.sin(2 * a + .8), 0, 0), Drum=(0, -8 * np.cos(a - .7), 0), Jaw=(-1.5 + 1.5 * np.sin(2 * a + .8), -2.0 * np.cos(a - .5), 0))
        return bake(rig, "walk", T, np.linspace(0, T, 49), move, lambda l, t: motion._step(rig, l, t, T, sw, duty, .85, 18), True, guard="trunk", groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
    return motion.fit(make, rig, "walk")


def stagger(rig):
    """The blow throws the tail forward over the back and tears the jaw open past its stop.  It rears, drops on to its chin and stays stuck like that, the mouth gaping at the height of a player and the pin bare in the middle of it."""
    T = 5.6; open_ = [1.7, 3.8]
    tail_ = lambda t: float(curve_(t, [(0, 0), (.24, -34, "out"), (.62, 30), (1.0, -30), (1.32, -8), (1.70, -44, "in"), (1.82, -39), (1.95, -44), (3.7, -43), (4.05, 44, "in"), (4.35, -8), (4.7, 7), (T, 0)])) + 1.5 * np.sin(t * 9) * float(ease(t, 1.9, 2.3) * (1 - ease(t, 3.3, 3.7)))
    def feet(l, t):
        if "Front" not in l["name"]: return np.zeros(3), 0
        s = .10 if l["side"] > 0 else 0; g = float(curve_(t, [(.06 + s, 0), (.50 + s, 1), (4.05 + s, 1), (4.50 + s, 0)])); b = bump(t, .06 + s, .50 + s) + .7 * bump(t, 4.05 + s, 4.50 + s); return np.array([l["side"] * .25 * g, .95 * b, .65 * g]), 20 * b
    def move(t):
        q = tail_(t); d = tracks(t, pos=[(0, 0), (.28, (0, .12, .75), "out"), (.70, (0, -.38, .45)), (1.1, (.15, -.16, .55)), (1.72, (0, -.52, .30), "in"), (1.90, (0, -.47, .32)), (2.05, (0, -.52, .30)), (3.7, (0, -.52, .30)), (4.15, (0, -.26, .2)), (T, 0)], rot=[(0, 0), (.28, (13, 0, 3), "out"), (.70, (-4, 0, -4)), (1.1, (5, 3, 4)), (1.72, (-8.0, 0, -1.5), "in"), (1.90, (-6.9, 0, -1)), (2.05, (-8.0, 0, -1)), (2.8, (-7.8, 0, 1)), (3.7, (-8.0, 0, -1)), (4.15, (3, 0, 2)), (4.6, (-1, 0, 0)), (T, 0)], Jaw=[(0, 0), (.24, -8), (.6, 0), (1.72, 0), (3.7, 0), (4.1, -3), (T, 0)],
                               Eyes=[(0, 0), (.3, (25, 0, 0)), (.8, (-20, 0, 0)), (1.8, (22, 0, 0)), (2.5, (8, 0, 0)), (3.1, (26, 0, 0)), (3.7, (4, 0, 0)), (T, 0)])
        d.update(Tail=(q, 0, 0), Head=(link(q), 0, 0), Drum=(0, float(curve_(t, [(0, 0), (.3, 10), (.8, -13), (1.3, 15), (1.9, 20), (2.7, 9), (3.4, 19), (3.9, 6), (4.6, 0), (T, 0)])), 0)); return d
    A, miss = bake(rig, "stagger", T, motion.grid(T, (0, .7), (1.3, 2.0), (3.7, 4.6), n=48), move, feet, guard="trunk", weakSpotOpen=open_, events=[dict(t=0.0, name="Hit"), dict(t=1.72, name="Slam"), dict(t=open_[0], name="WeakSpotOpen"), dict(t=open_[1], name="WeakSpotClosing"), dict(t=4.05, name="Clang"), dict(t=T, name="Recovered")])
    return A


def death(rig):
    """The lever beats three times by itself, each time weaker.  Then the bowed legs slide apart and the belly slams down.  For a moment the tail still stands; it creaks over backwards, and as it lands the jaw cracks shut for the last time and the eyes roll closed like a doll's."""
    T, f0, f1, g0, g1 = 6.6, 2.45, 2.95, 4.0, 4.95; rest = np.array([-1.0, 0, -5.0]); nil = np.zeros(3); hz = -lowest(rig, ["Body", "Jaw"], {}, (nil, rest)); end = np.array([.25, hz, -.25]); q1 = floor_angle(rig, (end, rest), 34)
    tail_ = lambda t: float(curve_(t, [(0, 0), (.25, -28, "out"), (.62, 72, "in"), (.95, -6), (1.24, 50, "in"), (1.55, -2), (1.80, 30, "in"), (2.1, 2), (f0, -5), (f1, -16, "in"), (f1 + .22, 9), (f1 + .48, -5), (f1 + .75, 2), (g0, 3), (g0 + .25, 12), (g0 + .45, 14), (g1, q1, "in"), (g1 + .12, q1 - 10, "out"), (g1 + .26, q1, "in"), (g1 + .34, q1 - 3, "out"), (g1 + .42, q1, "in"), (T, q1)]))
    def feet(l, t): k = float(curve_(t, [(f0, 0), (f1, 1, "in")])); return np.array([l["side"] * .82 * k, 0, (-.35 if "Front" in l["name"] else .35) * k]), 0, -l["side"] * 30 * k, l["side"] * (38 if "Front" in l["name"] else -44) * k
    def move(t):
        q = tail_(t); u = float(curve_(t, [(f0, 0), (f1, 1, "in")])); bnc = .20 * bump(t, f1, f1 + .26); r = np.array(curve_(t, [(0, 0), (.25, 7, "out"), (.62, -4, "in"), (.95, 3), (1.24, -3, "in"), (1.55, 2), (1.8, -1.5, "in"), (f0, 0), (T, 0)])) ; rr = np.array([float(r), 0, 0]) * (1 - u) + rest * u + [2.2 * bump(t, f1, f1 + .3), 0, 0]
        d = tracks(t, pos=[(0, 0), (.25, (0, -.05, .5), "out"), (.62, (0, -.35, -.3), "in"), (.95, (0, -.15, .2)), (1.24, (0, -.32, -.2), "in"), (1.55, (0, -.2, .1)), (1.8, (0, -.32, -.1), "in"), (2.1, (0, -.25, 0)), (f0, (0, -.25, 0)), (T, (0, -.25, 0))], Jaw=[(0, 0), (.25, -7), (.62, 0, "in"), (.95, -5), (1.24, 0, "in"), (f0, -3), (f1, 0), (T, 0)], Eyes=[(0, 0), (.3, (20, 0, 0)), (.8, 0), (g1, (4, 0, 0)), (g1 + .30, (-20, 0, 0)), (g1 + .55, (-14, 0, 0)), (g1 + 1.0, (-96, 0, 0), "in"), (g1 + 1.15, (-86, 0, 0)), (g1 + 1.3, (-96, 0, 0)), (T, (-96, 0, 0))])
        p = np.array(d["pos"]) * (1 - u) + end * u; p[1] = max(p[1], -lowest(rig, ["Body"], {}, (np.array([p[0], 0, p[2]]), rr))) + bnc if u > .5 else p[1]
        d.update(pos=p, rot=rr, Tail=(q, 0, 0), Head=(link(q, q1 if t > f0 else 118), 0, 0), Drum=(0, float(curve_(t, [(0, 0), (f1, 0), (f1 + .3, 5), (g0, 3), (g0 + .4, 8), (g1, 34), (T, 34)])), 0)); return d
    A, miss = bake(rig, "death", T, motion.grid(T, (0, .7), (f0, f1), (f1, f1 + .5), (g0, g1), (g1, g1 + .5), n=56), move, feet, guard="trunk", holds=True, legsGiveWay=f0, events=[dict(t=.62, name="Creak"), dict(t=1.24, name="Creak"), dict(t=f0, name="LegsGiveWay"), dict(t=f1, name="BodyDown"), dict(t=g1, name="Clang"), dict(t=round(g1 + .6, 3), name="FadeGlow"), dict(t=T, name="End")])
    return keep_up(rig, A)


def make_clips(rig): return dict(walk=walk, slam=None, sweep=None, stomp=None, bite=None, stagger=stagger, death=death, clamp=clamp, tail_swing=tail_swing)
