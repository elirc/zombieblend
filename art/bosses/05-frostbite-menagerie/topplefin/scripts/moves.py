"""Clips of Topplefin.  The whole whale swings on its two shoulders; from there up the body is a chain of four joints that can bend forwards, sideways and round its own axis."""
from kit import *

AX = {}                                                                                  # joint -> (across, dorsal, along) in Roblox axes, filled in by sculpt.py
CHAIN = ("Waist", "TailLow", "TailHigh", "Fluke"); SHARE = (.27, .29, .26, .18); TAIL = ["UpperTorso", "TailLow", "TailHigh", "Fluke"]; TRUNK = ["LowerTorso", "Head", "Jaw"]
key1 = lambda t, k: float(motion.curve(t, k)[0])
STRIKE = ["TailLow", "TailHigh", "Fluke"]
STILL = lambda l, t: ((0, 0, 0), 0)


def bend(d, pitch=0.0, side=0.0, twist=0.0, share=SHARE):
    """Bends the chain.  pitch > 0: back, away from the player; < 0: forward over the head.  side > 0: the tail goes to its right.  twist > 0: turns to its left.  Totals in degrees, or one value per joint."""
    p, s, w = (np.asarray(x, float) if np.ndim(x) else float(x) * np.asarray(share) for x in (pitch, side, twist))
    for i, j in enumerate(CHAIN): X, U, T = AX[j]; d[j] = to_euler(axis_rot(T, w[i]) @ axis_rot(U, s[i]) @ axis_rot(X, p[i]))
    return d


def lowest(rig, parts, d):
    W = rig.solve({k: a for k, a in d.items() if k not in ("pos", "rot")}, (d["pos"], d["rot"])); return min(float((rig.hull[p] @ W[p][1, :3]).min() + W[p][1, 3]) for p in parts if p in rig.hull)


def droop(rig, d, side, aim_=.03, a=40.0, b=-150.0, twist=0.0, share=SHARE, n=16):
    """The forward bend at which the tail just comes down to aim_ studs above the floor"""
    f = lambda q: lowest(rig, TAIL, bend(dict(d), q, side, twist, share)) - aim_
    if f(b) > 0: return b
    for _ in range(n): m = (a + b) / 2; a, b = (m, b) if f(m) > 0 else (a, m)
    return a


def lift(rig, d, parts=TRUNK, least=.06):
    """Raises the body where its head would scrape the floor"""
    k = lowest(rig, parts, d); d["pos"] = np.asarray(d["pos"], float) + [0, max(least - k, 0), 0]; return d


def smooth_angles(A):
    """The same rotation can be written in several ways: keep the one nearest to the key before, so that nothing spins between two keys."""
    for j in CHAIN:
        K = [np.array(k, float) for k in A["joints"][j]] if j in A["joints"] else []
        for i in range(1, len(K)): e, p = K[i], K[i - 1]; K[i] = min((c - 360 * np.round((c - p) / 360) for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180]))), key=lambda c: float(np.abs(c - p).sum()))
        if K: A["joints"][j] = [[round(float(x), 2) + 0.0 for x in k] for k in K]
    return A


# ---------------------------------------------------------------- walk
def walk(rig):
    """Rocks from one flipper to the other like somebody walking on his hands; the thin end of the tail swings after every step."""
    T, duty = 3.4, .64

    def make(sink, reach):
        sw = 2.5 * reach

        def move(t):
            a = 2 * np.pi * t / T; s = np.sin(a - .40); c2 = np.cos(2 * (a - .66)); d = dict(pos=(-.52 * s, -.20 - sink - .10 * c2, .10), rot=(2 + 1.8 * c2, 9 * np.cos(a), 5.0 * s), Neck=(-1 + 2.2 * np.cos(2 * a - 2.0), -5 * np.cos(a - .5), -4.0 * s), Jaw=(-5 + 4 * np.cos(2 * a - 2.6), 0, 0))
            w = np.array([np.sin(a - .75 - .42 * i) for i in range(4)]); p = np.array([np.cos(2 * a - 1.5 - .5 * i) for i in range(4)]); return lift(rig, bend(d, np.array([1.5, 2.5, 3.5, 5]) * p, np.array([5, 6.5, 8, 10]) * w, np.array([-5, -3, -2, 0]) * np.cos(a - .4)))
        feet = lambda l, t: motion._step(rig, l, t, T, sw, duty, .85, 13, .0, .0)
        return bake(rig, "walk", T, np.linspace(0, T, 49), move, feet, True, guard="trunk", groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
    return smooth_angles(motion.fit(make, rig, "walk"))


# ---------------------------------------------------------------- topple
def topple(rig):
    """Sways back until it almost falls over, hangs there, then folds at the shoulders and brings its whole length down in front, and lies there for a moment with its split belly turned up."""
    T, up, hit, off, F_ = 6.2, 2.0, 2.52, 3.75, 97.0

    def make(sink, rc):
        body = lambda t: tracks(t, pos=[(0, (0, -.15 - sink, 0)), (1.0, (0, -.34 - sink, .30)), (up, (0, -.12 - sink, .50)), (hit, (0, -.02 - sink, -.55), "in"), (hit + .12, (0, .18 - sink, -.50)), (hit + .30, (0, -.02 - sink, -.55)), (off, (0, -.06 - sink, -.45)), (T - .9, (0, -.30 - sink, .30)), (T, (0, -.15 - sink, 0))],
                                rot=[(0, 0), (1.0, 10), (up - .35, 16), (up, 17), (hit, -F_, "in"), (hit + .12, -F_ + 5, "out"), (hit + .30, -F_), (off, -F_ + 2), (T - .9, 5), (T, 0)], Neck=[(0, -1), (1.0, -9), (up, -15), (hit - .12, -4), (hit, -18, "in"), (hit + .25, -8), (off, -10), (off + .6, -14), (T - .5, -5), (T, -1)], Jaw=[(0, -5), (1.0, -16), (up, -26), (hit - .05, -14), (hit + .05, 17), (hit + .4, 12), (off, 14), (T, -5)])
        end = lift(rig, body(hit)); P = droop(rig, end, 0, .03); G = droop(rig, lift(rig, body(off)), 0, .05)

        def move(t):
            d = body(t); sh = np.asarray(SHARE); shake = 1.6 * np.sin(t * 27) * float(ease(t, 1.2, 1.6) * (1 - ease(t, up, up + .06))); p = np.empty(4)
            for i in range(4): e = .06 * i; p[i] = sh[i] * key1(t, [(0, 0), (1.0 + e, 26), (up + e * .6, 44), (hit - .17 + e * .9, 30 - 60 * (i == 0)), (hit, P, "in"), (hit + .12, P * .80, "out"), (hit + .30, P, "in"), (off, G), (off + .55 + e, G * .75), (T - .95 + e, 12), (T - .4 + e, -4), (T, 0)])
            d = bend(d, p + shake * sh, key1(t, [(0, 0), (up, -8), (hit, 0, "in"), (T, 0)])); return lift(rig, d)
        return bake(rig, "topple", T, motion.grid(T, (up, hit + .04), (hit, hit + .4), hit, n=56), move, STILL, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .05, 3), round(hit + .15, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=off, name="Rises"), dict(t=T, name="Recovered")])
    A = smooth_angles(motion.fit(make, rig, "topple")); motion.mark_hit(rig, A, hit, STRIKE, path=False)
    Q = motion._strikes(rig, A, hit, STRIKE); c = (Q[:, [0, 2]].min(0) + Q[:, [0, 2]].max(0)) / 2; A["hitPoint"] = [round(float(c[0]), 2), A["hitPoint"][1], round(float(c[1]), 2)]      # the tail lands as a long strip: the circle belongs round its middle, not round the fluke
    A["hitRadius"] = round(float(np.percentile(np.hypot(Q[:, 0] - c[0], Q[:, 2] - c[1]), 97)) + 1.0, 2); return A


# ---------------------------------------------------------------- reap
def reap(rig):
    """Bows down, winds its tail round to its right just above the floor, and mows it across the front to its left."""
    T, up, mid, end = 6.0, 2.05, 2.62, 3.05

    def make(sink, rc):
        body = lambda t: tracks(t, pos=[(0, (0, -.15 - sink, 0)), (1.1, (.15, -.30 - sink, .10)), (up, (.26, -.30 - sink, .15)), (mid, (0, -.10 - sink, -.20), "in"), (end, (-.24, -.28 - sink, .0), "out"), (T, (0, -.15 - sink, 0))], rot=[(0, 0), (.35, 5), (1.1, (-46, -7, -2)), (up, (-74, -12, -2)), (mid, (-82, 1, 0), "in"), (end, (-74, 12, 2), "out"), (end + .5, (-68, 10, 2)), (T - .8, (4, 2, 0)), (T, 0)],
                                Neck=[(0, -1), (1.1, (-14, 8, 0)), (up, (-20, 14, 0)), (mid, (-12, 0, 0)), (end, (-20, -14, 0)), (end + .9, (-12, -6, 0)), (T - .6, (-4, 0, 0)), (T, -1)], Jaw=[(0, -5), (.5, -20), (up, -2), (mid, 8), (end, 0), (T, -5)])
        side = lambda t: key1(t, [(0, 0), (.45, 8), (1.1, 62), (up - .3, 112), (up, 118), (mid, 0, "in"), (end, -98, "out"), (end + .35, -88), (T - 1.1, -14), (T - .35, 5), (T, 0)]); hi = lambda t: key1(t, [(.35, 6.5), (1.1, 1.9), (up, .55), (mid, .40), (end, .55), (end + .35, .8), (T - 1.2, 5.5)])

        def move(t):
            d = lift(rig, body(t)); w = float(ease(t, .35, 1.15) * (1 - ease(t, end + .4, T - .9))); s = side(t); lagged = np.array([side(t + dt) for dt in (.05, .0, -.05, -.10)]) * SHARE if up < t < end + .3 else s * np.asarray(SHARE); q = droop(rig, d, lagged, hi(t)) if w > 0 else 0.0
            return bend(d, w * q + key1(t, [(0, 0), (.35, 10), (1.0, 0)]) + key1(t, [(T - 1.4, 0), (T - .7, 12), (T, 0)]), lagged)
        return bake(rig, "reap", T, motion.grid(T, (.4, up), (up, end + .1), (mid - .2, mid + .2), (end, T - .6), mid, n=60), move, STILL, guard="trunk", windUpEnds=up, hitTime=mid, hitWindow=[round(up + .20, 3), round(end, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=mid, name="Swipe"), dict(t=T, name="Recovered")])
    A = smooth_angles(motion.fit(make, rig, "reap")); return motion.mark_hit(rig, A, mid, ["TailLow", "TailHigh", "Fluke"], path=True)


# ---------------------------------------------------------------- stagger
def stagger(rig):
    """Knocked back on to its heels with the tail lashing; then the shoulders give and it hangs folded over its own head, the tail in a limp heap in front of it and the split belly wide open to everybody."""
    T, open_ = 6.0, [1.9, 3.9]

    def make(sink, rc):
        def feet(l, t):
            if l["side"] > 0: return np.zeros(3), 0
            g = key1(t, [(.10, 0), (.55, 1), (4.3, 1), (4.9, 0)]) * rc; return np.array([-.10 * g, .60 * (bump(t, .10, .55) + bump(t, 4.3, 4.9)), .95 * g]), -8 * bump(t, .10, .55)
        body = lambda t: tracks(t, pos=[(0, (0, -.15 - sink, 0)), (.18, (0, .05 - sink, .25)), (.6, (-.15, -.40 - sink, .65)), (1.1, (.15, -.35 - sink, .45)), (1.75, (0, -.35 - sink, .05), "in"), (1.9, (0, -.20 - sink, .05)), (2.1, (0, -.38 - sink, .05)), (3.9, (0, -.36 - sink, .05)), (T - .7, (0, -.32 - sink, .2)), (T, (0, -.15 - sink, 0))], rot=[(0, 0), (.18, (12, 7, 3)), (.6, (17, 9, 5)), (1.1, (3, -7, -4)), (1.75, (-92, 5, 3), "in"), (1.9, (-86, 5, 3)), (2.1, (-93, 5, 3)), (3.9, (-91, 5, 3)), (T - .8, (6, 0, 0)), (T, 0)],
                                Neck=[(0, -1), (.16, 16), (.5, (-14, 10, 6)), (1.1, (8, -12, -6)), (1.8, (-16, 6, 0)), (3.8, (-12, 6, 0)), (4.6, (-14, 0, 0)), (T, -1)], Jaw=[(0, -5), (.16, -34), (.6, -14), (1.2, -22), (1.8, 16), (2.1, 2), (2.6, 12), (3.1, 3), (3.8, 11), (T, -5)])
        limp = (.40, .34, .17, .09); P = droop(rig, lift(rig, body(2.1)), 34, .04, share=limp, twist=30)

        def move(t):
            d = body(t); br = 2.2 * np.sin(t * 4.2) * float(ease(t, 2.1, 2.4) * (1 - ease(t, 3.5, 3.9))); k = float(ease(t, 1.25, 1.75) * (1 - ease(t, 3.9, 4.9))); sh = np.asarray(SHARE) * (1 - k) + np.asarray(limp) * k; e = np.arange(4) * .07
            p = np.array([key1(t - e[i] * (t < 1.4), [(0, 0), (.20, -34), (.6, 40), (1.1, -10), (1.75 + e[i] * .8, P, "in"), (1.92 + e[i] * .8, P * .90), (2.12 + e[i] * .8, P), (3.9, P), (4.6 + e[i], P * .5), (T - .8 + e[i], 14), (T - .3 + e[i], -3), (T, 0)]) for i in range(4)]); s = np.array([key1(t - e[i] * (t < 1.4), [(0, 0), (.25, -40), (.7, 46), (1.2, -10), (1.8, 34), (3.9, 34), (T - .8, -8), (T, 0)]) for i in range(4)])
            d["rot"] = d["rot"] + [br * .5, 0, 0]; d = lift(rig, bend(d, p * sh, s * sh, 30 * k * np.asarray(limp)))
            if k > .9:                                                                   # breathing: the tail stays on the floor while the shoulders heave
                low = lowest(rig, TAIL, d)
                if low < .02 or low > .25: d = bend(d, droop(rig, d, s * sh, .04, share=limp, twist=30) * np.asarray(limp), s * sh, 30 * np.asarray(limp))
            return d
        return bake(rig, "stagger", T, motion.grid(T, (0, .6), (.1, .56), (1.1, 2.3), (4.3, 4.9), n=56), move, feet, guard="trunk", weakSpotOpen=open_, events=[dict(t=0.0, name="Hit"), dict(t=open_[0], name="WeakSpotOpen"), dict(t=open_[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])
    return smooth_angles(motion.fit(make, rig, "stagger"))


# ---------------------------------------------------------------- death
def death(rig):
    """Rocks forward, rocks back, and this time does not stop: it falls over backwards on to its belly, the tail slaps down last, and what is left is a small whale stranded on the ice."""
    T, g0, g1 = 5.8, 1.85, 2.85; flat = 90.0; rest = dict(pos=np.zeros(3), rot=np.array([flat, 0.0, 0.0]), Neck=(-3, 0, 0), Jaw=(17, 0, 0)); sh = np.asarray(SHARE)
    low = lowest(rig, ["LowerTorso", "Head"], bend(dict(rest), -40)); rest["pos"] = np.array([0, -low + .01, .16]); a, b = 20.0, -95.0
    for _ in range(18):                                                                  # how far the tail must be bent up to lie flat behind it
        m = (a + b) / 2; a, b = (m, b) if lowest(rig, TAIL, bend(dict(rest), m)) < .01 else (a, m)
    LAY = b

    def move(t):
        u = key1(t, [(g0, 0), (g0 + .40, .10), (g1, 1, "in")]); d = tracks(t, pos=[(0, (0, -.15, 0)), (.25, (0, 0, .30)), (.85, (.20, -.35, -.25)), (1.4, (-.20, -.30, .25)), (g0, (0, -.25, .35))], rot=[(0, 0), (.25, (11, 5, 3)), (.85, (-15, -5, -4)), (1.4, (8, 4, 4)), (g0, (12, 0, 0)), (g1, (flat, 0, 0), "in"), (g1 + .18, (flat - 5, 0, 2), "out"), (g1 + .36, (flat, 0, 0), "in"), (T, (flat, 0, 0))],
                       Neck=[(0, -1), (.2, 14), (.85, (-14, 8, 0)), (1.4, (8, -8, 0)), (g0, -8), (g1 - .1, 16), (g1 + .1, 24), (g1 + .55, -3, "in"), (g1 + .70, 2), (g1 + .85, -3), (T, -3)], Jaw=[(0, -5), (.2, -34), (.9, -12), (g0, -28), (g1 - .1, -6), (g1, 15), (g1 + .3, 12), (g1 + .6, 17), (T, 17)])
        if u > 0: d["pos"] = d["pos"] * (1 - u) + (rest["pos"] + [0, .28 * bump(t, g1, g1 + .36), 0]) * u
        p = np.array([key1(t, [(0, 0), (.22 + .05 * i, -30), (.85 + .06 * i, 42), (1.4 + .06 * i, -20), (g0 + .05 * i, 14), (g1 - .25, -30), (g1, LAY - 34, "in"), (g1 + .16, LAY - 52, "out"), (g1 + .44 + .05 * i, LAY, "in"), (g1 + .58 + .05 * i, LAY - 9, "out"), (g1 + .74 + .05 * i, LAY, "in"), (T, LAY)]) for i in range(4)]); s = key1(t, [(0, 0), (.3, -26), (.9, 30), (1.5, -18), (g0 + .2, 0), (T, 0)]); d = bend(d, p * sh, s)
        d = lift(rig, d, TRUNK + TAIL, .0 if t > g0 else .06)
        return d

    def feet(l, t):
        f = float(ease(t, g1 - .45, g1 + .15)); return np.array([.30 * l["side"] * f, 0, -.35 * f]), 0
    A, miss = bake(rig, "death", T, motion.grid(T, (0, .5), (g0, g1), (g1, g1 + .9), n=54), move, feet, guard="trunk", holds=True, legsGiveWay=round(g0 + .30, 3), events=[dict(t=0.0, name="Hit"), dict(t=g0, name="Topples"), dict(t=g1, name="BodyDown"), dict(t=round(g1 + .50, 3), name="TailDown"), dict(t=round(g1 + 1.1, 3), name="FadeGlow"), dict(t=T, name="End")])
    if miss > .05: print("   note: death: a leg is %.2f studs short" % miss)
    return smooth_angles(A)


CLIPS = dict(walk=walk, slam=None, sweep=None, topple=topple, reap=reap, stagger=stagger, death=death)
