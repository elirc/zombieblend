"""How Cagebreaker moves: the front half pulls, the back half has to carry the cage.  Everything iron answers a moment later: the cage rocks, the torn door swings."""
from kit import *
from motion import scale, slow, fit, grid, roll, mark_hit, Z3, _step, _steps

CAGE, DOOR = "CageIce", "Armor_CageDoor"


def haul(rig):
    """Throws its neck into every step, like a horse in front of a cart that is stuck; the cage lurches after it."""
    L = scale(rig); T = 2.30 * slow(rig); duty = .70

    def make(sink, reach):
        sw = 1.55 * L * reach; c = {True: .02 * L * reach, False: -.02 * L * reach}

        def body(t):
            a = 2 * np.pi * t / T; push = np.sin(2 * a - .6); late = np.sin(2 * a - 1.7)
            return dict(pos=(.10 * L * np.sin(a + .3), -(.10 * L + sink) - .055 * L * np.cos(2 * a - 1.0), -.10 * L * push), rot=(1.6 * push, 2.2 * np.cos(a - .3), -3.0 * np.sin(a + .3)), Spine=(1.6 * np.sin(2 * a + 1.2), -4.0 * np.cos(a - .3), 3.0 * np.sin(a + .3)),
                        Neck=(-15 - 8.0 * np.sin(2 * a - .9), -3.0 * np.cos(a - .3), 2.0 * np.sin(a)), Head=(13 + 7.0 * np.sin(2 * a - 1.4), -2.5 * np.cos(a - .8), 2.6 * np.sin(a - .5)), Jaw=(-7 - 3 * np.sin(2 * a - 1.4), 0, 0), Tail=(3 * np.sin(2 * a), 5 * np.sin(a - 1), 0),
                        **{CAGE: (1.8 * late, 1.6 * np.cos(a - 1.2), 2.6 * np.sin(a - .7)), DOOR: (0, 16 * np.sin(a - 1.4) + 5 * np.sin(2 * a - .4), 1.5 * np.sin(2 * a))})
        return bake(rig, "walk", T, np.linspace(0, T, 41), body, lambda l, t: _step(rig, l, t, T, sw, duty, .44 * L, 24, c["Front" in l["name"]]), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T, "PawDown"))
    return fit(make, rig, "walk")


def burst(rig):
    """Backs up into its cage with the head drawn in between the bent bars, the iron starts to rattle, then it breaks out all over again."""
    L = scale(rig); p = 1.30 * slow(rig); T = 3.1 * p; up, hit = 1.40 * p, 1.70 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        r = L * rc

        def feet(l, t):
            t = t / p
            if "Front" not in l["name"]: return roll(rig, l, Z3, float(key(t, [(1.40, 0), (1.68, 26), (2.05, 20), (2.8, 0)])[0]))
            d = 0.0 if l["side"] > 0 else .06; go = float(key(t, [(1.42 + d, 0), (1.68 + d, 1.10), (2.25 + d, 1.10), (2.75 + d, 0)])[0]); y = .52 * bump(t, 1.42 + d, 1.70 + d) + .36 * bump(t, 2.25 + d, 2.75 + d); return np.array([0, y * L, -go * r]), 13 * bump(t, 1.42 + d, 1.70 + d)

        def body(t):
            y = -.10 * L - sink; s = np.sin(t * 40) * ease(t, .75 * p, 1.05 * p) * (1 - ease(t, 1.40 * p, 1.46 * p)); w = 9 * np.sin((t - 1.76 * p) * 25) * ease(t, 1.74 * p, 1.80 * p) * (1 - ease(t, 2.05 * p, 2.35 * p)); f = key(t, k([(1.70, 0), (1.76, 1), (2.6, 0)]))[0] * np.sin((t - 1.72 * p) * 15)
            q = tracks(t, pos=k([(0, (0, y, 0)), (.95, (0, y - .20 * L, .52 * r)), (1.40, (0, y - .25 * L, .62 * r)), (1.70, (0, y - .02 * L, -1.18 * r), "in"), (1.95, (0, y - .14 * L, -1.12 * r)), (2.35, (0, y - .12 * L, -.82 * r)), (3.1, (0, y, 0))]),
                       rot=k([(0, 0), (.95, 5), (1.40, 7), (1.62, 2), (1.78, -7), (2.35, -4), (3.1, 0)]), Spine=k([(0, 0), (1.0, 5), (1.40, 6), (1.68, -7), (2.2, -2), (3.1, 0)]),
                       Neck=k([(0, -12), (.95, 26), (1.40, 30), (1.64, -26), (1.82, -46), (2.3, -34), (3.1, -12)]), Head=k([(0, 10), (.95, -28), (1.40, -32), (1.60, 34), (1.78, 30), (2.3, 24), (3.1, 10)]), Jaw=k([(0, -7), (.6, -12), (1.25, -26), (1.60, -44), (1.71, 1), (2.3, -1), (3.1, -7)]), Tail=k([(0, 0), (1.1, -8), (1.45, -9), (1.70, 4), (1.85, -5), (2.2, 1), (3.1, 0)]),
                       iron=k([(0, 0), (1.0, -5), (1.40, -6), (1.66, 6), (1.80, -9), (2.05, 3), (2.4, -1), (3.1, 0)]), gate=k([(0, 0), (1.0, -34), (1.40, -40), (1.72, 14), (1.95, -24), (2.4, 8), (3.1, 0)]))
            i, g = q.pop("iron"), q.pop("gate"); q[CAGE] = np.array([i[0] + 1.2 * s, 0, 2.0 * s + 2.5 * f]); q[DOOR] = np.array([0, g[0] + 5 * s, 0]); q["rot"] = q["rot"] + [0, .6 * s, .4 * s]; q["Head"] = q["Head"] + [0, 0, w]; return q
        return bake(rig, "bite", T, grid(T, (up, 1.92 * p), hit, (.75 * p, 1.35 * p)), body, feet, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.63 * p, 3), round(1.84 * p, 3)], events=[dict(t=round(.75 * p, 3), name="CageRattle"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(1.80 * p, 3), name="CageSlam"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "bite"); return mark_hit(rig, A, hit, ["Head", "Jaw"])


def rattle(rig):
    """Howls with its throat up and shakes itself like a wet dog, so that every bar rings."""
    L = scale(rig); p = 1.15 * slow(rig) ** .5; T = 4.0 * p

    def make(sink, rc):
        def body(t):
            u = t / p; h = float(key(u, [(0, 0), (1.2, 1), (3.0, 1), (4.0, 0)])[0]); s = np.sin(t * 17) * ease(u, 1.5, 1.9) * (1 - ease(u, 2.6, 3.1)); s2 = np.sin(t * 17 - 1.3) * ease(u, 1.6, 2.0) * (1 - ease(u, 2.8, 3.3))
            return dict(pos=(0, -.10 * L - sink - .20 * L * h * rc, .22 * L * h * rc), rot=(9 * h * rc, 0, 2.6 * s), Spine=(-7 * h, 0, -3.6 * s), Neck=(-12 + 22 * h, 0, 0), Head=(10 + 36 * h, 0, 2.0 * s), Jaw=key(u, [(0, -7), (.9, -9), (1.4, -40), (2.7, -36), (3.2, -9), (4.0, -7)]), Tail=(-7 * h, 0, 0), **{CAGE: (-3 * h, 0, 5.0 * s2), DOOR: (0, -14 * h + 20 * s2, 0)})
        return bake(rig, "howl", T, np.linspace(0, T, 45), body, lambda l, t: (np.zeros(3), 0), events=[dict(t=round(1.35 * p, 3), name="HowlStart"), dict(t=round(1.6 * p, 3), name="CageRattle"), dict(t=round(2.8 * p, 3), name="HowlEnd")])
    return fit(make, rig, "howl")


def last_bars(name, t, length, pose):
    """In the death the cage drops with the rump, settles crooked, and the door falls open."""
    if name != "death": return
    u = t / length; k = ease(u, .34, .62); pose["Neck"] = np.asarray(pose["Neck"], float) * (1 - k) + np.array([-76.0, 9, 0]) * k; pose["Head"] = np.asarray(pose["Head"], float) * (1 - k) + np.array([50.0, 6, 12]) * k      # stretched out in front, chin on the snow
    pose["Tail"] = key(u, [(0, 0), (.14, -7), (.36, -13), (.60, -10), (1, -9)]); pose[CAGE] = key(u, [(0, 0), (.12, (-4, 0, 3)), (.34, (-9, 0, -4), "in"), (.44, (-5, 0, 4)), (.60, (-9, 0, 2), "in"), (1, (-9, 0, 2))]); pose[DOOR] = key(u, [(0, 0), (.15, (0, -34, 0)), (.40, (0, 26, 0)), (.58, (0, -20, 0)), (.75, (0, 10, 0)), (1, (0, 6, 0))])


CLIPS = dict(walk=haul, bite=burst, howl=rattle, death=dict(pace=1.15))
