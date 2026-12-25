"""Springjaw's clips.  The neck is four springs in a row (Neck, Neck2, Neck3, Neck4): the poses below give the direction of each spring in the side view, 0 = straight ahead, 90 = straight up."""
import math
from kit import *

PN = [v(0, 1.50, 4.02), v(0, 1.96, 4.86), v(0, 2.58, 5.38), v(0, 3.24, 5.16), v(0, 3.54, 4.48)]                          # chest -> head, as sculpted
NECK = ("Neck", "Neck2", "Neck3", "Neck4", "Head")
REST = [math.degrees(math.atan2(b[2] - a[2], b[1] - a[1])) for a, b in zip(PN, PN[1:])] + [0.0]


def bend(*dirs):
    """Directions of the four springs and tilt of the head -> joint angles"""
    q = [d - r for d, r in zip(dirs, REST)]; return np.array([q[0]] + [b - a for a, b in zip(q, q[1:])])


CARRY = bend(*REST[:4], 0)
BACK = bend(98, 112, 24, -30, 4)                                                         # folded back over the barrel
SHOT = bend(-10, -13, -16, -18, -2)                                                      # one straight line forwards
HIGH = bend(66, 58, 38, 24, 34)
LIMP = bend(14, -28, -44, -16, 11)


def spring(name, t, T, pose):
    p = T / dict(walk=1, bite=2.6, howl=3.6, death=3.8)[name]; q = CARRY.copy(); side = np.zeros(5); u = t / T; s = t / p
    if name == "walk":
        a = 2 * math.pi * u; q = q + np.array([4.5, 4, -4, -4, 4]) * np.array([math.sin(2 * a - .5 - .35 * i) for i in range(5)]); side = np.array([5.0 * math.sin(a - .4 - .5 * i) for i in range(5)])
    elif name == "bite":
        w = float(key(s, [(0, 0), (.85, 1), (1.14, 1.06)])[0]); go = float(key(s, [(1.14, 0), (1.32, 1, "in")])[0]); r = 1 - ease(s, 1.60, 2.15); q = BACK * w * (1 - go) + SHOT * go * r
        q = q + np.array([5, 4, -4, -5, 4]) * math.sin(2 * math.pi * 1.7 * (s - 1.6)) * math.exp(-1.6 * max(s - 1.6, 0)) * ease(s, 1.6, 1.8) * (1 - ease(s, 2.3, 2.6))      # it swings out like a spring
        q = q + np.array([1.2, -1, 1, -1, 1]) * math.sin(t * 44) * ease(s, .5, .9) * (1 - ease(s, 1.08, 1.14))
    elif name == "howl":
        k = ease(s, .2, 1.1) * (1 - ease(s, 2.7, 3.5)); q = HIGH * k + np.array([3, -2, 3, -2, 2]) * math.sin(2 * math.pi * 2.3 * (s - 1.1)) * math.exp(-1.2 * max(s - 1.1, 0)) * k; side = np.array([4 * math.sin(5 * t - .6 * i) for i in range(5)]) * k
    else:
        q = LIMP * np.array([ease(s, .60 + .13 * i, 1.45 + .13 * i) for i in range(5)]) + np.array([14, 12, -8, -8, 8]) * bump(s, .05, .75)
        q = q + np.array([5, -4, 5, -4, 4]) * math.sin(2 * math.pi * 1.9 * (s - 1.9)) * math.exp(-2.2 * max(s - 1.9, 0)) * ease(s, 1.8, 2.0) * (1 - ease(s, 3.2, 3.7)); side = np.array([0, 5, 8, 6, 8]) * ease(s, 1.0, 1.9)
    for i, n in enumerate(NECK): old = np.asarray(pose.get(n, (0, 0, 0)), float); pose[n] = np.array([q[i], side[i] + (old[1] * .3 if n in ("Neck", "Head") else 0), old[2] * (.5 if n == "Head" else 0)])


DIE = dict(lat=.34, sf=.66, sh=.76, pf=14, ph=0, tf=20, th=54, roll=6, rock=4)              # how the legs slide apart (studs, degrees)


def death(rig, pace=1.05):
    """The legs slide apart, the barrel drops between them and rocks on its belly; the neck goes slack last and lays the head on the floor."""
    p = pace * motion.slow(rig) * 1.05; T = 3.8 * p; L = motion.scale(rig); f0, f1 = .50, 1.40; g = lambda t: float(key(t / p, [(f0, 0), (f1, 1, "in")])[0]); k = lambda q: [(a * p, *b) for a, *b in q]
    rock = lambda t: DIE["roll"] * ease(t / p, 1.35, 1.6) + DIE["rock"] * math.sin(2 * math.pi * 1.15 * (t / p - 1.4)) * math.exp(-1.5 * max(t / p - 1.4, 0)) * ease(t / p, 1.35, 1.5) * (1 - ease(t / p, 3.0, 3.5))

    def body(t):
        q = tracks(t, pos=k([(0, (0, -.10 * L, 0)), (.3, (0, -.04 * L, .06 * L)), (3.8, (0, -.10 * L, 0))]), rot=k([(0, 0), (.3, 3), (1.0, (-7, 0, 2), "in"), (1.45, 0), (3.8, 0)]), Spine=k([(0, 0), (1.0, 6), (1.5, -3, "in"), (1.9, 0), (3.8, 0)]), Jaw=k([(0, -6), (.4, -38), (1.3, -14), (2.0, -4, "in"), (2.15, -12), (2.4, -5), (3.8, -5)]))
        q["rot"] = q["rot"] + [0, 0, rock(t)]; return q

    def feet(l, t):
        u, fr, s = g(t), "Front" in l["name"], l["side"]; c = DIE; o, q = motion.roll(rig, l, np.array([c["lat"] * s, 0, -c["sf"] if fr else c["sh"]]) * u, (c["pf"] if fr else c["ph"]) * u); tw = c["tf"] if fr else c["th"]; return o, q, -.4 * tw * s * u, (-tw if fr else tw) * s * u
    ev = [dict(t=round(1.2 * p, 3), name="ChestHitsGround"), dict(t=round(1.45 * p, 3), name="BodyDown"), dict(t=round(2.0 * p, 3), name="HeadDown"), dict(t=round(2.6 * p, 3), name="FadeGlow")]
    return bake(rig, "death", T, motion.grid(T, (f0 * p, f1 * p), (f1 * p, 2.4 * p), n=34), body, feet, down=g, holds=True, legsGiveWay=round(f0 * p, 3), events=ev)[0]


CLIPS = dict(walk=dict(pace=1.5), bite=dict(pace=1.25, gape=50), howl=dict(pace=1.2), death=death)
