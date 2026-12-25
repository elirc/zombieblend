"""Clips of Jack Colossus: it waddles in its box while the spring sways after it, throws itself over the rim like a catapult, unwinds like a top, and in the end the box tips over and it spills out."""
from kit import *
from rig import euler

CHAIN = ("Waist", "Spring2", "Spring3", "Chest")
SHARE = np.array([.24, .28, .28, .20])


def spring(lean, t, lag=.06, T=None):
    """lean(t) -> (x, y, z) degrees of the whole spring; each stretch follows the one below a little later."""
    q = {}
    for i, j in enumerate(CHAIN):
        s = t - lag * i; s = s % T if T else max(s, 0); q[j] = np.asarray(lean(s), float) * SHARE[i]
    return q


def add(q, more):
    for k, a in more.items(): q[k] = np.asarray(q.get(k, (0, 0, 0)), float) + np.asarray(a, float)
    return q


def walk(rig):
    """Rocks from foot to foot; the box leads, the spring lags, the head nods last.  The crank turns once in two steps."""
    T = 2.5; duty = .64

    def make(sink, reach):
        sw = 2.05 * reach
        def body(t):
            a = 2 * np.pi * t / T; s = np.sin(a - .35); c2 = np.cos(2 * (a - .60)); q = dict(pos=(-.34 * s, -(.16 + sink) - .10 * c2, 0), rot=(-3 + 1.5 * c2, 8 * np.cos(a), 6.5 * s), Neck=(6 + 5 * np.cos(2 * a - 3.4), 6 * np.cos(a - .8), 7 * np.sin(a - 1.9)), Jaw=(-9 - 7 * np.sin(2 * a - 1.2), 0, 0), Crank=(-360 * t / T, 0, 0))
            q.update(spring(lambda u: (lambda b: (-2 - 11 * np.cos(2 * b - 1.5), -20 * np.cos(b - .2), -21 * np.sin(b - .75)))(2 * np.pi * u / T), t, .07, T))
            for sd, ph in (("R", 0), ("L", np.pi)): b = a + ph; q["Arm" + sd] = (-14 + 17 * np.cos(b - .5), 0, 10 + 4 * np.sin(2 * a) + 11 * (.5 - .5 * np.cos(b)) ** 4); q["Elbow" + sd] = (56 + 13 * np.cos(b - 1.1), 0, 0); q["Wrist" + sd] = (-14 + 12 * np.cos(b - 1.7), 0, 0)
            return q
        return bake(rig, "walk", T, np.linspace(0, T, 41), body, lambda l, t: motion._step(rig, l, t, T, sw, duty, .62, 24, .12, .05), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
    return motion.fit(make, rig, "walk")


def spring_slam(rig):
    """The crank whirrs, the spring bends right back with both claws overhead, holds, then whips over the front of the box."""
    up, hit, rel, T = 2.15, 2.47, 3.35, 5.2

    def body(t):
        lean = lambda u: key(u, [(0, (-2, 0, 0)), (.5, (-24, 0, 0)), (1.55, (46, 0, 5)), (up, (56, 0, 2)), (hit, (-106, 0, 0), "in"), (hit + .16, (-96, 0, 0)), (rel, (-101, 0, 0)), (4.25, (18, 0, 0)), (4.7, (-9, 0, 0)), (T, (-2, 0, 0))])
        q = tracks(t, pos=[(0, (0, -.16, 0)), (.5, (0, -.42, .10)), (up, (0, -.50, .45)), (hit, (0, -.62, -.45), "in"), (rel, (0, -.60, -.40)), (4.3, (0, -.20, .10)), (T, (0, -.16, 0))], rot=[(0, -2), (.5, -4), (up, 8), (hit, -13, "in"), (rel, -12), (4.3, 3), (T, -2)],
                   Neck=[(0, 6), (.5, 14), (1.5, (-46, 8, 6)), (up, (-58, 12, 9)), (hit - .08, -10), (hit + .05, 50), (rel, 46), (4.3, -6), (T, 6)], Jaw=[(0, -8), (1.2, -14), (up, -42), (hit, -4, "in"), (rel, -6), (T, -8)],
                   Arm=[(0, (-14, 0, 10)), (.5, (-26, 0, 22)), (1.1, (70, 0, 46)), (1.7, (118, 0, 34)), (up, (128, 0, 28)), (hit, (112, 0, -7), "in"), (rel, (112, 0, -7)), (4.0, (40, 0, 24)), (T, (-14, 0, 10))], Elbow=[(0, 56), (.5, 70), (1.5, 40), (up, 34), (hit, 10, "in"), (rel, 12), (4.0, 70), (T, 56)], Wrist=[(0, -14), (1.5, -44), (up, -56), (hit, 16, "in"), (rel, 16), (4.1, -10), (T, -14)])
        for k in ("Arm", "Elbow", "Wrist"): a = q.pop(k); q[k + "R"] = a; q[k + "L"] = a * [1 + .03 * bump(t, .3, up), 1, 1.0]
        q["Crank"] = np.array([-float(key(t, [(0, 0), (.4, 0), (up, 1080), (hit, 700, "in"), (T, 720)])[0]), 0, 0]); q["Lid"] = key(t, [(0, 0), (.6, 0), (1.4, 34), (up, 40), (hit + .15, -22), (3.0, 6), (T, 0)])
        s = 1.6 * np.sin(t * 38) * ease(t, 1.3, 1.6) * (1 - ease(t, up - .05, up)); add(q, spring(lean, t, .012)); q["rot"] = q["rot"] + [0, s * .5, 0]; q["Neck"] = q["Neck"] + [0, 0, s * 2]; return q
    A, miss = bake(rig, "slam", T, motion.grid(T, (1.2, up), (up, hit + .16), hit, (hit + .16, rel)), body, lambda l, t: ((0, 0, 0), 0), windUpEnds=up, hitTime=hit, hitWindow=[hit - .05, hit + .14], events=[dict(t=0.0, name="WindUp"), dict(t=.4, name="Crank"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=rel, name="Release"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["RightHand", "LeftHand"]), miss


def spin(rig):
    """Winds itself up against the box, arms out, then unwinds in one long turn that hits everything round it."""
    up, end, T = 1.95, 2.95, 4.9

    def body(t):
        tw = lambda u: key(u, [(0, (-2, 0, 0)), (.5, (-10, -30, 0)), (1.5, (-20, 176, 0)), (up, (-22, 192, 0)), (end, (-26, -196, 0)), (3.35, (-14, -160, 0)), (4.3, (0, 14, 0)), (T, (-2, 0, 0))])
        q = tracks(t, pos=[(0, (0, -.16, 0)), (up, (0, -.62, .10)), (2.45, (0, -.70, 0)), (end, (0, -.55, 0)), (T, (0, -.16, 0))], rot=[(0, -2), (up, (-2, 9, 3)), (end, (-3, -9, -3)), (3.5, (0, 4, 2)), (T, -2)], Neck=[(0, 6), (1.3, (4, -40, 0)), (up, (2, -58, 0)), (2.45, (6, 0, 0)), (end, (4, 40, 0)), (3.5, (14, 10, 12)), (4.2, (4, -8, -8)), (T, 6)], Jaw=[(0, -8), (up, -40), (end, -26), (T, -8)],
                   Arm=[(0, (-14, 0, 10)), (.9, (10, 0, 30)), (up, (0, 0, 40)), (2.25, (0, 0, 52)), (end, (0, 0, 50)), (3.5, (6, 0, 26)), (T, (-14, 0, 10))], Elbow=[(0, 56), (up, 46), (2.25, 6), (end, 8), (3.6, 50), (T, 56)], Wrist=[(0, -14), (up, -24), (2.25, 4), (end, 6), (T, -14)])
        for k in ("Arm", "Elbow", "Wrist"): a = q.pop(k); q[k + "R"] = a; q[k + "L"] = a
        q["Crank"] = np.array([-float(key(t, [(0, 0), (.3, 0), (up, 900), (end, 180), (T, 0)])[0]), 0, 0]); return add(q, spring(tw, t, .02))
    A, miss = bake(rig, "sweep", T, motion.grid(T, (up, end), 2.45), body, lambda l, t: ((0, 0, 0), 0), windUpEnds=up, hitTime=2.35, hitWindow=[2.08, 2.95], events=[dict(t=0.0, name="WindUp"), dict(t=.3, name="Crank"), dict(t=up, name="Swing"), dict(t=end, name="SwingEnd"), dict(t=T, name="Recovered")])
    motion.mark_hit(rig, A, 2.35, ["RightHand", "LeftHand"], path=True); A["hitPoint"] = [0.0, 2.0, 0.0]; A["hitRadius"] = round(A["hitReach"] + motion.HALF_PLAYER, 2); return A, miss      # a full turn hurts all round, not only in front


def stagger(rig):
    """The spring is knocked flat over the back of the box and wobbles there, coils wide open."""
    T = 4.3; ex = [1.35, 3.0]

    def feet(l, t):
        a, b, D, c, d = (.12, .50, .85, 3.25, 3.60) if l["side"] > 0 else (.55, .95, .60, 3.65, 4.0); g = float(key(t, [(a, 0), (b, 1), (c, 1), (d, 0)])[0]); return np.array([0, .5 * (bump(t, a, b) + .8 * bump(t, c, d)), D * g]), 6 * bump(t, a, b)

    def body(t):
        def lean(u):
            k = key(u, [(0, (-2, 0, 0)), (.22, (60, 12, 6)), (.62, (100, 16, 10)), (1.0, (62, -8, -14)), (1.4, (92, 6, 8)), (3.0, (84, 4, 4)), (3.7, (-26, 0, 0)), (4.0, (8, 0, 0)), (T, (-2, 0, 0))]); w = np.exp(-max(u - 1.0, 0) * 1.1) * ease(u, .9, 1.2) * (1 - ease(u, 2.9, 3.2)); return k + np.array([9 * np.sin(u * 7.5), 0, 13 * np.sin(u * 5.2)]) * w
        q = tracks(t, pos=[(0, (0, -.16, 0)), (.20, (0, -.10, .25)), (.6, (.10, -.34, .62)), (1.0, (-.06, -.50, .74)), (1.6, (0, -.62, .66)), (3.0, (0, -.58, .62)), (T, (0, -.16, 0))], rot=[(0, -2), (.2, (8, 5, 0)), (.6, (8, 7, -5)), (1.0, (5, -4, 4)), (1.6, 5), (3.0, 4), (3.7, -5), (T, -2)], Neck=[(0, 6), (.15, -16), (.5, (30, 12, 10)), (1.0, (4, -20, -14)), (1.6, (12, 14, 16)), (2.3, (8, -12, -14)), (3.0, (10, 6, 6)), (3.6, -14), (T, 6)], Jaw=[(0, -8), (.25, -40), (1.4, -20), (2.2, -34), (3.0, -16), (T, -8)],
                   ArmR=[(0, (-14, 0, 10)), (.22, (50, 0, 60)), (.7, (30, 0, 82)), (1.2, (10, 0, 46)), (1.8, (24, 0, 60)), (3.0, (18, 0, 52)), (T, (-14, 0, 10))], ArmL=[(0, (-14, 0, 10)), (.25, (60, 0, 50)), (.8, (24, 0, 90)), (1.3, (20, 0, 40)), (2.0, (8, 0, 64)), (3.0, (16, 0, 50)), (T, (-14, 0, 10))], ElbowR=[(0, 56), (.3, 20), (1.0, 50), (1.8, 30), (3.0, 34), (T, 56)], ElbowL=[(0, 56), (.3, 26), (1.1, 60), (1.9, 26), (3.0, 40), (T, 56)], WristR=[(0, -14), (.3, 26), (1.2, -20), (2.0, 12), (T, -14)], WristL=[(0, -14), (.3, 24), (1.3, -24), (2.1, 14), (T, -14)])
        q["Crank"] = np.array([float(key(t, [(0, 0), (1.2, 540), (T, 720)])[0]), 0, 0]); q["Lid"] = key(t, [(0, 0), (.3, 50), (3.0, 56), (3.8, -8), (T, 0)]); return add(q, spring(lean, t, .05))
    return bake(rig, "stagger", T, motion.grid(T, (0, .7), (.7, 2.2), n=34), body, feet, weakSpotOpen=ex, events=[dict(t=0.0, name="Hit"), dict(t=ex[0], name="WeakSpotOpen"), dict(t=ex[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])


def death(rig):
    """The spring lashes about, the legs buckle, and the box topples over its own toes and throws Jack out on to the floor.  The crank runs down last."""
    T = 5.2; g0, g1 = 1.15, 2.55; J = np.array(rig.j["Root"]["pos"], float); leg = rig.legs[0]; toe = np.array([0, 0, rig.j[leg["foot"]]["pos"][2] - leg["toe"]]); fall = lambda t: float(key(t, [(g0 + .25, 0), (g1, 1, "in")])[0]); hull = rig.hull
    low = lambda pose, parts: min(float((hull[p] @ W[p][1, :3]).min() + W[p][1, 3]) for W in [rig.solve(pose, ((0, 0, 0), (-90, 0, 0)))] for p in parts if p in hull); bend = lambda x: {j: (x * SHARE[i], 0, 0) for i, j in enumerate(CHAIN)}; a, b = -70.0, 40.0
    for _ in range(18):                                                                  # the bend of the spring at which the chest rests on the floor together with the box
        m = (a + b) / 2
        if low(bend(m), ["UpperTorso"]) < low({}, ["Box"]): a = m
        else: b = m
    lie = (a + b) / 2

    def body(t):
        u = fall(t); th = -90 * u
        lean = lambda s: key(s, [(0, (-2, 0, 0)), (.25, (44, 10, 8)), (.75, (-24, -14, -26)), (1.25, (18, 8, 20)), (1.9, (34, 0, -6)), (g1 - .10, (-6, 0, 0)), (g1 + .12, (lie - 24, 0, 0), "in"), (g1 + .40, (lie + 16, 0, 3)), (g1 + .75, (lie, 0, 5), "in"), (T, (lie, 0, 5))])
        q = tracks(t, pos=[(0, (0, -.16, 0)), (.25, (0, -.12, .22)), (.75, (.20, -.40, .06)), (g0, (-.12, -.50, .10)), (g0 + .45, (0, -.85, -.05))], rot=[(0, -2), (.25, (6, 4, 3)), (.75, (-3, -5, -7)), (g0, (2, 3, 6)), (g0 + .45, 0)], Neck=[(0, 6), (.25, -20), (.75, (20, 14, 12)), (1.3, (-10, -16, -10)), (2.2, (-20, 0, 0)), (g1 + .1, (30, 20, 0), "in"), (g1 + .8, (20, 50, 0)), (T, (20, 54, 0))], Jaw=[(0, -8), (.3, -42), (1.4, -24), (g1, -40), (g1 + .3, -10), (T, -16)],
                   ArmR=[(0, (-14, 0, 10)), (.3, (60, 0, 60)), (.9, (20, 0, 76)), (1.6, (70, 0, 50)), (g1, (120, 0, 40)), (T, (130, 0, 50))], ArmL=[(0, (-14, 0, 10)), (.3, (46, 0, 70)), (1.0, (34, 0, 60)), (1.7, (90, 0, 56)), (g1, (140, 0, 24)), (T, (150, 0, 22))], ElbowR=[(0, 56), (.4, 26), (1.4, 40), (g1, 26), (T, 10)], ElbowL=[(0, 56), (.4, 30), (1.4, 30), (g1, 20), (T, 6)], WristR=[(0, -14), (.5, 20), (1.5, -20), (T, 0)], WristL=[(0, -14), (.5, 16), (1.5, -20), (T, 0)])
        if u > 0: pivot = toe + euler((th, 0, 0)) @ (J + q["pos"] - toe) - J; q["pos"] = pivot; q["rot"] = q["rot"] * (1 - u) + np.array([th, 0, 0]) + np.array([4 * bump(t, g1, g1 + .45), 0, 0])
        q["Crank"] = np.array([float(key(t, [(0, 0), (.4, 200), (T, 1000, "out")])[0]), 0, 0]); q["Lid"] = key(t, [(0, 0), (.3, 40), (1.2, 0), (g1, 30), (g1 + .3, -44, "in"), (g1 + .7, -30), (T, -36)]); return add(q, spring(lean, t, .03))

    def feet(l, t):
        o, x = motion.roll(rig, l, (0, 0, 0), 66 * fall(t)); return o, x
    out = bake(rig, "death", T, motion.grid(T, (0, .8), (g0, g1), (g1, g1 + .8), n=36), body, feet, down=lambda t: float(ease(t, g1 - .25, g1)), prone=True, holds=True, legsGiveWay=round(g0 + .2, 3), events=[dict(t=.0, name="Hit"), dict(t=g0, name="LegsBuckle"), dict(t=g1, name="BodyDown"), dict(t=g1 + .6, name="FadeGlow"), dict(t=T, name="End")]); return out
