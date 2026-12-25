"""How Rimeback moves: it leans into a wind that has long since stopped.  The ice on its back lifts and spreads like hackles before it bites, and slams flat as it lunges."""
from kit import *
from motion import scale, slow, fit, grid, roll, mark_hit, second_hit, Z3, _step, _steps

RS, LS, RH, LH = "Glow_RightShoulderRoot", "Glow_LeftShoulderRoot", "Glow_RightHaunchRoot", "Glow_LeftHaunchRoot"


def hackles(up, out, lag=.8):
    """The four bundles of blades: up lifts the tips, out spreads them sideways (degrees)."""
    return {RS: np.array([-up, out, 0.0]), LS: np.array([-up, -out, 0.0]), RH: np.array([-up * lag, out * lag, 0.0]), LH: np.array([-up * lag, -out * lag, 0.0])}


def trudge(rig):
    """Head down, one slow shove after another, as if every step were uphill.  The ice hums a little with each shove."""
    L = scale(rig); T = 2.35 * slow(rig); duty = .70

    def make(sink, reach):
        sw = 1.75 * L * reach; c = {True: -.10 * L * reach, False: -.16 * L * reach}

        def body(t):
            a = 2 * np.pi * t / T; push = np.sin(2 * a - .6); w = np.sin(2 * np.pi * 9 * t / T)
            q = dict(pos=(.09 * L * np.sin(a + .3), -(.13 * L + sink) - .055 * L * np.cos(2 * a - 1.0), -.09 * L * push), rot=(-3.0 + 1.6 * push, 2.4 * np.cos(a - .3), -3.2 * np.sin(a + .3)), Spine=(1.5 * np.sin(2 * a + 1.2), -4.5 * np.cos(a - .3), 3.4 * np.sin(a + .3)),
                     Neck=(-1 - 5.0 * np.sin(2 * a - 1.1), -3.0 * np.cos(a - .3), 1.8 * np.sin(a)), Head=(5 + 4.5 * np.sin(2 * a - 1.6), -2.0 * np.cos(a - .8), 2.6 * np.sin(a - .5)), Jaw=(-9 - 3 * np.sin(2 * a - 1.4), 0, 0), Tail=(3 * w, 5 * np.sin(a - 1), 0), Lead=(-3 + 2.5 * w, 3 * np.sin(4 * a), 0))
            for k, e in hackles(2.0 + 2.0 * push + .5 * w, 1.0 + 1.0 * push).items(): q[k] = e
            return q
        return bake(rig, "walk", T, np.linspace(0, T, 41), body, lambda l, t: _step(rig, l, t, T, sw, duty, .46 * L, 26, c["Front" in l["name"]]), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T, "PawDown"))
    return fit(make, rig, "walk")


def lunge(rig):
    """Sinks back on its haunches with its chin on the snow while all the ice rises and spreads; then throws itself forward, the blades clap flat, and the jaws close."""
    L = scale(rig); p = 1.30 * slow(rig); T = 3.1 * p; up, hit = 1.38 * p, 1.68 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        r = L * rc

        def feet(l, t):
            t = t / p
            if "Front" not in l["name"]: return roll(rig, l, Z3, float(key(t, [(1.38, 0), (1.66, 24), (2.05, 18), (2.8, 0)])[0]))
            d = 0.0 if l["side"] > 0 else .06; go = float(key(t, [(1.40 + d, 0), (1.66 + d, 1.05), (2.25 + d, 1.05), (2.75 + d, 0)])[0]); y = .46 * bump(t, 1.40 + d, 1.68 + d) + .34 * bump(t, 2.25 + d, 2.75 + d); return np.array([0, y * L, -go * r]), 12 * bump(t, 1.40 + d, 1.68 + d)

        def body(t):
            y = -.13 * L - sink; s = np.sin(t * 38) * ease(t, .8 * p, 1.05 * p) * (1 - ease(t, 1.36 * p, 1.42 * p)); w = 8 * np.sin((t - 1.74 * p) * 25) * ease(t, 1.72 * p, 1.78 * p) * (1 - ease(t, 2.05 * p, 2.35 * p))
            q = tracks(t, pos=k([(0, (0, y, 0)), (.95, (0, y - .56 * L, .62 * r)), (1.38, (0, y - .66 * L, .72 * r)), (1.68, (0, y - .10 * L, -1.12 * r), "in"), (1.95, (0, y - .16 * L, -1.08 * r)), (2.35, (0, y - .14 * L, -.80 * r)), (3.1, (0, y, 0))]),
                       rot=k([(0, -2), (.95, -4), (1.38, -5.5), (1.60, -5), (1.76, -3), (2.35, -3), (3.1, -2)]), Spine=k([(0, 0), (1.0, 9), (1.38, 10), (1.66, -7), (2.2, -3), (3.1, 0)]),
                       Neck=k([(0, -1), (.95, -8), (1.38, -10), (1.62, 10), (1.80, 6), (2.3, 0), (3.1, -1)]), Head=k([(0, 5), (.95, 20), (1.38, 23), (1.62, 12), (1.76, -6), (2.3, 2), (3.1, 5)]), Jaw=k([(0, -9), (.6, -12), (1.25, -30), (1.60, -44), (1.69, 1), (2.3, -1), (3.1, -9)]), Tail=k([(0, 0), (1.1, -20), (1.6, 12), (3.1, 0)]), Lead=k([(0, -3), (1.1, 6), (1.68, -16), (2.0, 6), (3.1, -3)]),
                       ice=k([(0, (2, 1, 0)), (.55, (6, 4, 0)), (1.10, (13, 18, 0), "out"), (1.38, (14, 19, 0)), (1.62, (-3, -1, 0), "in"), (1.72, (4, 2, 0)), (1.86, (0, 0, 0)), (3.1, (2, 1, 0))]))
            i = q.pop("ice"); q.update(hackles(i[0] + 1.3 * s, i[1])); q["rot"] = q["rot"] + [0, .5 * s, 0]; q["Head"] = q["Head"] + [0, 0, w]; return q
        return bake(rig, "bite", T, grid(T, (up, 1.90 * p), hit, (.7 * p, 1.3 * p)), body, feet, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.61 * p, 3), round(1.82 * p, 3)], events=[dict(t=round(.45 * p, 3), name="IceRises"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "bite"); return mark_hit(rig, A, hit, ["Head", "Jaw"])


def gale(rig):
    """Lifts its head out of the wind for once and howls straight up; every blade stands out from its back and rings."""
    L = scale(rig); p = 1.15 * slow(rig) ** .5; T = 4.0 * p

    def make(sink, rc):
        def body(t):
            u = t / p; h = float(key(u, [(0, 0), (1.3, 1), (3.0, 1), (4.0, 0)])[0]); s = np.sin(t * 29) * ease(u, 1.2, 1.5) * (1 - ease(u, 2.7, 3.0)); c = h * rc; i = float(key(u, [(.5, 0), (1.5, 1), (2.9, 1), (3.9, 0)])[0])
            q = dict(pos=(0, -.13 * L - sink - .20 * L * c, .30 * L * c), rot=(-2 + 13 * c, 0, 0), Spine=(-11 * c, 0, 0), Neck=(-1 + 40 * h + .6 * s, 0, 0), Head=(5 + 34 * h + .8 * s, 0, 0), Jaw=key(u, [(0, -9), (.9, -10), (1.45, -42), (2.7, -38), (3.2, -9), (4.0, -9)]), Tail=(14 * h, 0, 0), Lead=(-3 + 14 * h + 2 * s, 0, 0)); q.update(hackles(2 + 13 * i + 1.6 * s, 1 + 17 * i)); return q
        return bake(rig, "howl", T, np.linspace(0, T, 37), body, lambda l, t: (np.zeros(3), 0), events=[dict(t=round(1.4 * p, 3), name="HowlStart"), dict(t=round(2.8 * p, 3), name="HowlEnd")])
    return fit(make, rig, "howl")


def stillness(name, t, length, pose):
    """In the death the wind finally drops: the frozen lead falls, and once the body is down the blades sag to the floor."""
    if name != "death": return
    u = t / length; a = float(key(u, [(0, 2), (.10, 9), (.30, 4), (.52, 0), (.80, -7), (1, -7)])[0]); b = float(key(u, [(0, 1), (.12, 6), (.5, 5), (.85, 15), (1, 15)])[0])
    q = hackles(a, b, 1.0); k = ease(u, .55, .85); q[RS] = q[RS] + [6 * k, 5 * k, 0]; q[LS] = q[LS] + [6 * k, -5 * k, 0]; pose.update(q); pose["Lead"] = key(u, [(0, -3), (.12, 52, "in"), (.18, 34), (.24, 44), (.40, -4), (.55, -15), (1, -15)])


CLIPS = dict(walk=trudge, bite=lunge, howl=gale, death=dict(pace=1.15))
