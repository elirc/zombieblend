"""How the pile moves: it waddles, and every storey follows the one below it a little late, so that it seems about to fall at each step.  It strikes with its whole height."""
from kit import *
from motion import _step, fit, grid, mark_hit, roll

Z = np.zeros(3); STACK = ("Low", "Mid", "High", "Bend", "Reach"); Y0 = -.16


def chain_(t, keys, lag=.05):
    """One course for the whole stack: keys = [(time, bend, turn, tilt)] with the bend as one number or one per storey; every storey runs `lag` seconds behind the one below."""
    of = lambda q, i: q[i] if np.ndim(q) else q; return {j: key(max(t - lag * i, 0), [(k[0], tuple(of(x, i) for x in k[1:4]), *k[4:]) for k in keys]) for i, j in enumerate(STACK)}


def shiver(t, a, b, size=1.0, hz=5.5): return size * np.sin(2 * np.pi * hz * t) * ease(t, a, a + .15) * (1 - ease(t, b - .1, b))


def walk(rig):
    T, duty, sw = 2.6, .64, 1.75

    def make(sink, reach):
        w = sw * reach
        def body(t):
            a = 2 * np.pi * t / T; s = lambda d: np.sin(a - .38 - d); c2 = lambda d: np.cos(2 * (a - .63 - d))
            q = dict(pos=(-.62 * s(0), Y0 - sink - .13 * c2(0), -.05), rot=(-2 + 1.5 * c2(.2), 8 * np.cos(a), 6.5 * s(.1)), Head=(3 + 3.5 * c2(1.5), -7 * np.cos(a - 1.4), -5 * s(1.6)), Jaw=(-10 - 7 * c2(1.9), 0, 0))
            for i, j in enumerate(STACK): q[j] = (1.3 * c2(.35 + .28 * i), -3.2 * np.cos(a - .35 * (i + 1)), (-2.6 + .9 * i) * s(.30 * (i + 1)))
            return q
        return bake(rig, "walk", T, np.linspace(0, T, 53), body, lambda l, t: _step(rig, l, t, T, w, duty, .62, 20, .02, .10), True, groundSpeed=round(w / (duty * T), 3), stridePerCycle=round(w / duty, 3), dutyFactor=duty, events=[dict(t=round((l["phase"] % 1) * T, 3), name="FootDown", part=l["part"]) for l in rig.legs])
    return fit(make, rig, "walk")


def stride(side, a, b, c, d, step, lift=.55):
    """The foot on `side` steps by `step` (x, z) between a and b, and back between c and d."""
    def feet(l, t):
        if l["side"] != side: return Z, 0
        g = float(key(t, [(a, 0), (b, 1), (c, 1), (d, 0)])[0]); return np.array([step[0] * g, lift * (bump(t, a, b) + bump(t, c, d)), step[1] * g]), 0
    return feet


def bite(rig):
    """The pile draws itself up to its full height and throws the top mask at the player."""
    up, hit, T = 1.75, 2.08, 4.4

    def make(sink, rc):
        def body(t):
            y = Y0 - sink; tr = shiver(t, 1.1, up, .8)
            q = tracks(t, pos=[(0, (0, y, 0)), (.6, (0, y - .30, .15)), (up, (.1, y + .05, .55)), (hit, (0, y - .42, -.85), "in"), (hit + .5, (0, y - .38, -.75)), (3.3, (0, y - .25, -.2)), (T, (0, y, 0))], rot=[(0, -2), (.6, -4), (up, (9, 4, 0)), (hit, (-28, 0, 0), "in"), (hit + .5, -25), (T, -2)],
                       Head=[(0, 3), (.7, -6), (up, 16), (hit - .06, 32), (hit + .05, 22), (hit + .55, 18), (3.4, 8), (T, 3)], Jaw=[(0, -10), (.8, -16), (up, -52), (hit - .04, -52), (hit + .07, -1), (hit + .30, -1), (hit + .42, -22), (hit + .52, -3), (3.2, -14), (T, -10)])
            q.update(chain_(t, [(0, 0, 0, 0), (.6, -3, 0, 0), (up - .1, (6, 7, 8, 10, 14), 0, 0), (hit - .05, (-6, -4, -1, 3, 9), 0, 0, "in"), (hit + .5, (-6, -4, -1, 2, 7), 0, 0), (T - .3, 0, 0, 0)], .02)); q["Head"] = q["Head"] + [tr, 0, tr]; return q
        return bake(rig, "bite", T, grid(T, (up, hit + .5), hit), body, stride(-1, 1.45, hit - .06, 3.0, 3.6, (0, -1.15)), windUpEnds=up, hitTime=hit, hitWindow=[hit - .05, hit + .12], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Lunge"), dict(t=hit, name="Bite"), dict(t=T, name="Recovered")])
    return mark_hit(rig, fit(make, rig, "bite"), hit, ["Head", "Jaw"])


def slam(rig):
    """It lets itself fall: all ten masks come down on the floor in front, then it heaves the pile up again storey by storey."""
    up, hit, rel, T = 2.15, 2.62, 3.55, 6.0

    def make(sink, rc):
        def body(t):
            y = Y0 - sink; sw_ = 2.2 * np.sin(5.2 * t) * ease(t, .5, 1.0) * (1 - ease(t, up - .3, up)); jolt = bump(t, hit, hit + .30)
            q = tracks(t, pos=[(0, (0, y, 0)), (.7, (0, y - .3, .1)), (up - .3, (0, y + .10, .55)), (up, (0, y + .12, .45)), (hit, (0, y - .35, -.95), "in"), (rel, (0, y - .42, -.9)), (4.6, (0, y - .45, -.1)), (T, (0, y, 0))], rot=[(0, -2), (.7, -6), (up - .3, (14, 0, 0)), (up, (12, 0, 0)), (hit, (-45, 0, 0), "in"), (rel, (-45, 0, 0)), (4.7, (-14, 0, 0)), (T, -2)],
                       Head=[(0, 3), (.7, -8), (up, 22), (hit - .1, 30), (hit + .06, 28), (rel, 27), (4.8, 8), (T, 3)], Jaw=[(0, -10), (up, -40), (hit, -30), (hit + .08, -2), (rel, -4), (4.4, -22), (T, -10)])
            q.update(chain_(t, [(0, 0, 0, 0), (.7, -4, 0, 0), (up - .25, (8, 9, 10, 14, 18), 0, 0), (up, (8, 9, 10, 14, 18), 0, 0), (hit, (-8, -6, -1, 6, 13), 0, 0, "in"), (rel, (-8, -6, -1, 6, 13), 0, 0), (4.8, (-6, -5, -4, 0, 4), 0, 0), (T - .1, 0, 0, 0)], .0))
            for i, j in enumerate(STACK): q[j] = q[j] + [jolt * 1.6 * (-1) ** i, 0, sw_ * (1 if i % 2 else -.6)]
            return q
        return bake(rig, "slam", T, grid(T, (up, hit + .1), (hit, hit + .4), hit), body, stride(1, 1.95, hit - .08, 4.0, 4.7, (.15, -1.05)), windUpEnds=up, hitTime=hit, hitWindow=[hit - .05, hit + .15], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Topples"), dict(t=hit, name="Slam"), dict(t=rel, name="Release"), dict(t=T, name="Recovered")])
    return mark_hit(rig, fit(make, rig, "slam"), hit, ["Head", "Jaw", "Reach"])


def sweep(rig):
    """It winds itself up to its right like a spring and whips the top half round to the left."""
    up, mid, end, T = 1.7, 2.12, 2.5, 4.6

    def make(sink, rc):
        def body(t):
            y = Y0 - sink
            q = tracks(t, pos=[(0, (0, y, 0)), (up, (.35, y - .15, .25)), (mid, (0, y - .35, -.35)), (end, (-.35, y - .3, -.2)), (3.2, (-.3, y - .3, -.1)), (T, (0, y, 0))], rot=[(0, -2), (up, (-2, -15, -7)), (mid, (-25, 0, 0)), (end, (-17, 15, 7)), (3.2, (-14, 12, 6)), (T, -2)],
                       Head=[(0, 3), (up, (12, -14, 0)), (mid, (18, 4, 0)), (end, (14, 14, 0)), (3.2, (12, 10, 0)), (T, 3)], Jaw=[(0, -10), (up, -44), (end, -36), (end + .2, -6), (T, -10)])
            q.update(chain_(t, [(0, 0, 0, 0), (up - .1, (2, 2, 3, 4, 5), -11, -3), (up, (2, 2, 3, 4, 5), -11, -3), (mid - .05, (-6, -4, -1, 3, 8), 0, 0), (end - .05, (-5, -3, 0, 3, 6), 11.5, 3), (3.1, (-4, -2, 0, 2, 4), 9, 2), (T - .3, 0, 0, 0)], .02)); return q
        return bake(rig, "sweep", T, grid(T, (up, end + .1), mid), body, stride(1, .5, 1.1, 3.4, 4.0, (.35, .55), .45), windUpEnds=up, hitTime=mid, hitWindow=[up + .12, end], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=end, name="SwingEnd"), dict(t=T, name="Recovered")])
    return mark_hit(rig, fit(make, rig, "sweep"), mid, ["Head", "Jaw"], path=True)


def stagger(rig):
    """Pushed back, the pile whips upright and hangs over to one side; the Weeper gapes at the sky and nothing covers the lamp."""
    T = 4.8; ex = [1.7, 3.4]

    def make(sink, rc):
        def body(t):
            y = Y0 - sink; br = 1.5 * np.sin(t * 5) * ease(t, 1.5, 1.8) * (1 - ease(t, 3.1, 3.4))
            q = tracks(t, pos=[(0, (0, y, 0)), (.25, (0, y + .08, .55)), (.8, (.2, y - .2, .75)), (1.5, (.25, y - .45, .55)), (3.4, (.25, y - .42, .5)), (T, (0, y, 0))], rot=[(0, -2), (.22, (13, 6, 3)), (.8, (4, -4, -6)), (1.5, (12, -3, -5)), (3.4, (11, -3, -5)), (T, -2)],
                       Head=[(0, 3), (.18, -16), (.5, (28, 8, 6)), (1.5, (-18, -10, -12)), (3.3, (-14, -8, -10)), (4.0, 12), (T, 3)], Jaw=[(0, -10), (.3, -48), (1.4, -22), (3.3, -18), (T, -10)])
            q.update(chain_(t, [(0, 0, 0, 0), (.25, 10, 0, 2), (.8, -3, 3, 4), (1.5, 3, -7, -9), (3.2, 3, -6.5, -8.5), (T - .45, 0, 0, 0)], .07)); q["Head"] = q["Head"] + [br, 0, 0]; return q
        feet = lambda l, t: stride(-1, .18, .62, 3.6, 4.1, (-.25, .85))(l, t) if l["side"] < 0 else stride(1, .60, 1.05, 4.0, 4.5, (.25, .60))(l, t)
        return bake(rig, "stagger", T, grid(T, (0, 1.2)), body, feet, weakSpotOpen=ex, events=[dict(t=0.0, name="Hit"), dict(t=ex[0], name="WeakSpotOpen"), dict(t=ex[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])
    return fit(make, rig, "stagger")


FLAT = dict(rot=-88.0, Low=-26.0, Mid=10.0, High=44.0, Bend=30.0, Reach=45.0, Head=25.0)


def death(rig, flat=FLAT):
    """The lean wins: it goes over its own toes like a felled post, and the pile lies stretched out on its faces."""
    f0, f1, T = 1.15, 2.45, 5.2; J = np.array(rig.j["Root"]["pos"], float); toe = np.array([0, .02, np.mean([rig.j[l["foot"]]["pos"][2] - l["toe"] for l in rig.legs])]); fall = lambda t: float(key(t, [(f0, 0), (f0 + .35, .06), (f1, 1, "in")])[0])

    def body(t):
        u = fall(t); q = tracks(t, pos=[(0, (0, Y0, 0)), (.25, (0, Y0 + .05, .4)), (.75, (.2, Y0 - .15, .1)), (f0, (-.1, Y0 - .1, .05)), (f0 + .4, (0, Y0, 0))], rot=[(0, -2), (.25, (10, 5, 2)), (.75, (-3, -5, -6)), (f0, (2, 3, 4)), (f0 + .4, 0)],
                                Head=[(0, 3), (.25, 30), (.75, -6), (f0, 12), (f1 - .1, 40), (f1 + .15, flat["Head"], "in"), (T, flat["Head"])], Jaw=[(0, -10), (.3, -48), (1.0, -20), (f1, -40), (f1 + .25, -6), (T, -16)])
        for i, j in enumerate(STACK): q[j] = key(max(t - .05 * i, 0), [(0, 0), (.25, (8, 0, 3)), (.75, (-3, 0, -5)), (f0, (2, 0, 4)), (f1 - .45, (flat[j] * .6, 0, 0)), (f1 - .05, (flat[j] - 5, 0, 0), "in"), (f1 + .12, (flat[j], (3, -4, 3, -4, 3)[i], 0)), (T, (flat[j], (4, -6, 5, -6, 4)[i], 0))])
        if u > 0: th = flat["rot"] * u; q["pos"] = toe + euler_((th, 0, 0)) @ (J + q["pos"] * [1, 1, 1 - u] - toe) - J; q["rot"] = q["rot"] * (1 - u) + np.array([th + 2.5 * bump(t, f1, f1 + .4), 0, 0]) + np.array([0, 3, 0]) * ease(t, f1 - .3, f1 + .2)
        return q
    A, m = bake(rig, "death", T, grid(T, (0, .8), (f0, f1), (f1, f1 + .6), n=32), body, lambda l, t: roll(rig, l, Z, min(-flat["rot"], 78) * fall(t)), down=lambda t: float(ease(t, f1 - .25, f1)), holds=True, legsGiveWay=round(f0 + .1, 3), events=[dict(t=0.0, name="Hit"), dict(t=f0, name="Topples"), dict(t=f1, name="BodyDown"), dict(t=f1 + .6, name="FadeGlow"), dict(t=T, name="End")])
    return A


from rig import euler as euler_
CLIPS = dict(walk=walk, slam=slam, sweep=sweep, bite=bite, stagger=stagger, death=death)
