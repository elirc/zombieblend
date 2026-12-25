"""Keywound's clips: everything is driven by the key.  It ticks round with the steps, is wound back before a bite and runs down in the death."""
import math
from kit import *

L_ = motion


def tick(u, n, go=.5):
    """0..1 in n jerks, like an escapement."""
    k = np.floor(u * n + 1e-6); f = np.clip((u * n - k) / go, 0, 1); return float((k + f * f * (3 - 2 * f)) / n)


def clockwork(name, t, T, pose):
    """Runs on every clip: key, tail and the small jerks of the head."""
    p = T / dict(walk=1, bite=2.6, howl=3.6, death=4.0)[name]; u = t / T
    if name == "walk": a, w, tail = 360 * tick(u, 8), 2.2 * math.sin(4 * math.pi * u), (0, 0, 15 * math.sin(2 * math.pi * tick((u + .1) % 1, 4, .6)))
    elif name == "bite":
        wound = tick(ease(t, .08 * p, 1.0 * p), 7, .6); a = -315 * wound + 675 * float(key(t / p, [(1.14, 0), (2.35, 1, "out")])[0]); w = 3 * math.sin(t * 40) * ease(t, .5 * p, .9 * p) * (1 - ease(t, 1.0 * p, 1.1 * p)); tail = (float(key(t / p, [(0, 0), (1.0, 16), (1.32, -12, "in"), (1.7, 4), (2.6, 0)])[0]), 0, 0)
    elif name == "howl": a = 720 * tick(ease(t, .5 * p, 3.4 * p), 16, .8); w = 3 * math.sin(t * 31) * bump(t, 1.0 * p, 2.8 * p); tail = (9 * bump(t, .3 * p, 3.4 * p), 0, 9 * math.sin(t * 9) * bump(t, 1.0 * p, 2.8 * p))
    else:
        a = float(key(t / p, [(0, 0), (.35, 150, "in"), (.5, 150), (.75, 230), (.95, 230), (1.25, 285), (1.6, 285), (2.1, 318), (2.6, 318), (3.2, 330), (3.5, 324), (4.0, 324)])[0]); w = float(key(t / p, [(0, 0), (1.3, 0), (1.5, 6, "in"), (1.75, -3), (2.0, 2), (4.0, 3)])[0]); tail = (float(key(t / p, [(0, 0), (.4, 10), (1.4, -4, "in"), (1.7, 16), (2.0, 10), (2.9, 60, "in"), (3.1, 55), (4.0, 57)])[0]), 0, 0)
    pose["Key"] = np.array([w, a, 0.0]); pose["Gear"] = np.array([a * (1 if name != "walk" else 1), 0, 0]); pose["Tail"] = np.array(tail, float)


def walk(rig, pace=1.42):
    """Stiff-legged toy march: the body is thrown from side to side and drops on to each pair of feet."""
    L = motion.scale(rig); T = 1.3 * motion.slow(rig) * pace; duty = .64

    def make(sink, reach):
        sw = 1.95 * L * reach; c = {True: -.20 * L * reach, False: .22 * L * reach}

        def body(t):
            a = 2 * np.pi * (t / T - .10); drop = abs(np.sin(a - .35)) ** 1.6; j = tick((t / T) % 1, 8)
            return dict(pos=(.12 * L * np.sin(a + .2), -(.10 * L + sink) - .10 * L * (1 - drop), 0), rot=(1.4 * np.sin(2 * a), 2.6 * np.cos(a - .4), -5.0 * np.sin(a + .2)), Spine=(1.0 * np.sin(2 * a + 1.2), -3.6 * np.cos(a - .4), 2.4 * np.sin(a + .2)),
                        Neck=(-5 + 4.5 * np.sin(4 * np.pi * j - .8), -2.0 * np.cos(a - .4), 0), Head=(3 + 3.5 * np.sin(4 * np.pi * j - 1.6), 5.0 * np.sin(2 * np.pi * j - .6), 4.5 * np.sin(2 * np.pi * j)), Jaw=(-6 - 6 * (1 + np.sin(4 * np.pi * j - 1.9)), 0, 0))
        return bake(rig, "walk", T, np.linspace(0, T, 33), body, lambda l, t: motion._step(rig, l, t, T, sw, duty, .50 * L, 10, c["Front" in l["name"]]), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T, "PawDown"))
    return motion.fit(make, rig, "walk")


def death(rig, pace=1.0):
    """The spring runs out: three jerks, each lower than the last, then the head drops and the key turns a last time."""
    p = pace * motion.slow(rig) * 1.05; T = 4.0 * p; L = motion.scale(rig); f0 = .55; g = lambda t: float(key(t / p, [(f0, 0), (.75, .34, "in"), (.98, .34), (1.22, .68, "in"), (1.45, .68), (1.68, 1, "in")])[0]); k = lambda q: [(a * p, *b) for a, *b in q]
    ch = lambda t: tracks(t, pos=k([(0, (0, -.08 * L, 0)), (.35, (0, -.02 * L, .05 * L)), (4, (0, -.08 * L, 0))]), rot=k([(0, 0), (.35, 4), (.75, (-6, 0, 2), "in"), (.98, (-6, 0, 2)), (1.22, (2, 0, -3), "in"), (1.45, (2, 0, -3)), (1.70, (0, 0, 5), "in"), (4, (0, 0, 5))]), Spine=k([(0, 0), (.75, 5, "in"), (1.22, (-3, 2, 0), "in"), (1.7, (0, 4, 3), "in"), (4, (0, 4, 3))]),
                          Neck=k([(0, -5), (.35, 14), (.75, 2, "in"), (.98, 6), (1.22, -8, "in"), (1.45, -2), (1.75, -12, "in"), (2.2, -8), (2.7, (-22, 10, 0), "in"), (4, (-22, 10, 0))]), Head=k([(0, 3), (.35, 16), (.75, (0, 0, 8), "in"), (1.22, (6, 0, -8), "in"), (1.75, (0, 0, 10), "in"), (2.7, (-2, 10, 24), "in"), (4, (-2, 10, 25))]), Jaw=k([(0, -6), (.35, -36), (.75, -10, "in"), (.95, -24), (1.22, -8, "in"), (1.75, -20), (2.7, -6, "in"), (2.9, -13), (4, -13)]))
    ev = [dict(t=round(.75 * p, 3), name="Jerk"), dict(t=round(1.22 * p, 3), name="ChestHitsGround"), dict(t=round(1.68 * p, 3), name="BodyDown"), dict(t=round(3.2 * p, 3), name="KeyStops"), dict(t=round(3.3 * p, 3), name="FadeGlow")]

    def feet(l, t):                                                                      # elbows down, forearms ahead, hind paws slide back: only so can the box lie flat between its own legs
        u, fr, s = g(t), "Front" in l["name"], l["side"]; o, q = motion.roll(rig, l, np.array([.20 * s, 0, -.62 if fr else .82]) * u, (20 if fr else 33) * u); return o, q, -8 * s * u, (-20 if fr else 22) * s * u
    return bake(rig, "death", T, motion.grid(T, (f0 * p, 1.7 * p), n=36), ch, feet, down=g, holds=True, legsGiveWay=round(f0 * p, 3), events=ev)[0]
