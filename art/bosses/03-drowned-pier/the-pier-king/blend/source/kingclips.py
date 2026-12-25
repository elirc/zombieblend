"""Movements of The Pier King.  Six piles, three stiff lengths of deck: a wave runs through the pier with every step, and it never hurries.
Clip axes: x > 0 its right, y up, -z forward.  x-rotation > 0 lifts the front of a part; Jaw x < 0 opens; Stern x > 0 lets the stern hang."""
from kit import *
from motion import bake, bump, curve, ease, fit, grid, mark_hit, roll, second_hit, tracks, scale, _step, _steps, _low, trunk

REST = -.16                                                                                # how far the hips hang below the sculpted pose (studs)


def walk(rig, T=2.9, sweep=3.1, duty=.72):
    def make(sink, reach):
        sw = sweep * reach

        def body(t):
            a = 2 * np.pi * t / T; w = lambda k, ph: np.sin(k * a - ph)
            return dict(pos=(.10 * w(1, 0), REST - sink + .07 * w(2, .6) + .03 * w(6, 0), 0), rot=(1.5 * w(2, .2), 1.6 * w(1, .8), 2.6 * w(1, .1)), Stern=(3 + 2.6 * w(2, 1.7), 3.4 * w(1, 1.9), -3.0 * w(1, .9)), Head=(4 + 2.6 * w(2, 2.5), 5.0 * w(1, 1.6), -3.6 * w(1, .7)), Jaw=(-4 - 3.0 * (1 + w(2, .4)) - 1.4 * w(6, .5), 0, 2.5 * w(1, 1.2)))
        def feet(l, t):
            off, pitch = _step(rig, l, t, T, sw, duty, .95, 0); u = ((t / T - l["phase"]) % 1 - duty) / (1 - duty); return off, pitch + (13 * np.sin(2 * np.pi * u) if u > 0 else 0)      # the pile tips up as it is pulled loose and again as it comes down
        return bake(rig, "walk", T, np.linspace(0, T, 43), body, feet, True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T))
    return fit(make, rig, "walk")


def _pair(l, q): return q in l["name"]


def snap(rig, T=4.7, up=1.95, hit=2.32):
    """The bite: sinks back on its hind piles with the planks dropping open, then the whole pier shunts forward and the jaw claps shut."""
    def make(sink, rc):
        r = 1.9 * rc; y = REST - sink

        def feet(l, t):
            d = .0 if l["side"] > 0 else .08; g = lambda a, b, c, e: float(curve(t, [(a + d, 0), (b + d, 1), (c + d, 1), (e + d, 0)])[0])
            if _pair(l, "Front"): k = g(up, hit - .06, 3.35, 3.95); return np.array([0, .75 * bump(t, up + d, hit - .06 + d) + .5 * bump(t, 3.35 + d, 3.95 + d), -r * 1.05 * k]), 16 * bump(t, up + d, hit - .06 + d)
            if _pair(l, "Rear"): return np.zeros(3), 0
            return np.zeros(3), 0

        def body(t):
            s = 1.0 * np.sin(t * 34) * ease(t, 1.1, 1.5) * (1 - ease(t, up - .06, up)); w = 5.5 * np.sin((t - hit) * 21) * ease(t, hit + .04, hit + .12) * (1 - ease(t, hit + .5, hit + .95))
            q = tracks(t, pos=[(0, (0, y, 0)), (1.25, (0, y - .55, .75 * r)), (up, (0, y - .62, .85 * r)), (hit, (0, y - .30, -r), "in"), (hit + .45, (0, y - .42, -.95 * r)), (3.35, (0, y - .30, -.75 * r)), (T, (0, y, 0))], rot=[(0, 0), (1.25, 5), (up, 6), (hit, -4, "in"), (hit + .4, -2), (T, 0)], Stern=[(0, 3), (1.25, 9), (up, 10), (hit, -6, "in"), (hit + .4, 5), (3.4, 2), (T, 3)],
                       Head=[(0, 4), (1.15, 20), (up, 23), (hit - .02, -2, "in"), (hit + .12, -7), (hit + .5, 1), (3.4, 6), (T, 4)], Jaw=[(0, -5), (.55, -12), (1.35, -33), (up, -38), (hit - .15, -41), (hit, 16, "in"), (hit + .20, 10), (hit + .55, 13), (3.4, 2), (T, -5)])
            q["Jaw"] = q["Jaw"] + [s, 0, 0]; q["Head"] = q["Head"] + [0, w, .6 * w]; return q
        return bake(rig, "bite", T, grid(T, (up, hit + .5), hit), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .06, 3), round(hit + .12, 3)], events=[dict(t=.45, name="Growl"), dict(t=up, name="LungeStart"), dict(t=hit, name="Bite"), dict(t=T, name="Recovered")])
    return mark_hit(rig, fit(make, rig, "bite"), hit, ["Jaw"])


def crash(rig, T=5.4, up=2.15, hit=2.62):
    """Rears up on four piles with the crown against the sky, hangs there, and drops the front of the pier with both fore piles on whoever is still standing in front."""
    def make(sink, rc):
        y = REST - sink; a = 21 * rc

        def feet(l, t):
            if not _pair(l, "Front"): return np.zeros(3), 0
            d = .0 if l["side"] > 0 else .07; k = float(curve(t, [(.80 + d, 0), (up, 1), (hit, 0, "in")])[0]); out = float(curve(t, [(.80, 0), (up, 1), (hit, 1), (3.9 + 3 * d, 1), (4.5 + 3 * d, 0)])[0]); return np.array([0, 3.5 * rc * k + .45 * bump(t, 3.9 + 3 * d, 4.5 + 3 * d), -1.15 * rc * out]), 24 * k

        def body(t):
            s = .5 * np.sin(t * 30) * ease(t, up - .5, up - .3) * (1 - ease(t, up, up + .06))
            q = tracks(t, pos=[(0, (0, y, 0)), (.75, (0, y - .65, .45)), (up, (0, y + 1.05 * rc, .95 * rc)), (hit, (0, y - .95, -.45), "in"), (hit + .22, (0, y - .72, -.40)), (3.6, (0, y - .62, -.30)), (T, (0, y, 0))], rot=[(0, 0), (.75, -5), (up, a), (hit, -5, "in"), (hit + .3, -3), (3.6, -2.5), (T, 0)], Stern=[(0, 3), (.75, -4), (up, -9), (hit, 8, "in"), (hit + .35, -2), (3.6, 4), (T, 3)],
                       Head=[(0, 4), (.75, -12), (up, 15), (hit, -6, "in"), (hit + .16, 9), (hit + .5, -1), (3.6, -3), (T, 4)], Jaw=[(0, -5), (.75, 6), (up, -30), (hit, 3, "in"), (hit + .16, -14), (hit + .5, -4), (3.6, -10), (T, -5)])
            q["rot"] = q["rot"] + [0, 0, s]; return q
        return bake(rig, "slam", T, grid(T, (.75, 1.1), (up, hit + .35), hit), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .05, 3), round(hit + .12, 3)], events=[dict(t=.80, name="Creak"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=T, name="Recovered")])
    return mark_hit(rig, fit(make, rig, "slam"), hit, ["LeftFrontFoot", "RightFrontFoot", "Jaw"], path=False)


def bow(rig, T=5.2, up=2.05, hit=2.50):
    """The bow: lowers its crown like a row of lances and swings it from its right to its left."""
    def make(sink, rc):
        y = REST - sink

        def body(t):
            return tracks(t, pos=[(0, (0, y, 0)), (1.2, (.45 * rc, y - .75, .75 * rc)), (up, (.55 * rc, y - .85, .85 * rc)), (hit, (-.10, y - .95, -.55 * rc), "in"), (hit + .35, (-.60 * rc, y - .80, -.45 * rc)), (3.6, (-.45 * rc, y - .6, 0)), (T, (0, y, 0))], rot=[(0, (0, 0, 0)), (1.2, (-6, -9 * rc, -5)), (up, (-7, -11 * rc, -6)), (hit, (-9, 2, 1), "in"), (hit + .35, (-7, 11 * rc, 6)), (3.6, (-3, 7 * rc, 3)), (T, (0, 0, 0))],
                          Stern=[(0, (3, 0, 0)), (up, (-4, 12, 4)), (hit, (-2, 2, 0), "in"), (hit + .4, (0, -14, -4)), (T, (3, 0, 0))], Head=[(0, (4, 0, 0)), (.9, (10, -8, 0)), (up, (-19, -25, -8)), (hit, (-24, 0, 0), "in"), (hit + .35, (-19, 26, 8)), (3.6, (-8, 15, 4)), (T, (4, 0, 0))], Jaw=[(0, -5), (1.2, 8), (up, 16), (hit, 18), (3.6, 8), (T, -5)])
        return bake(rig, "sweep", T, grid(T, (up, hit + .5), hit), body, lambda l, t: (np.zeros(3), 0), windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .16, 3), round(hit + .22, 3)], events=[dict(t=.60, name="Creak"), dict(t=up, name="Swing"), dict(t=hit, name="Sweep"), dict(t=T, name="Recovered")])
    return mark_hit(rig, fit(make, rig, "sweep"), hit, ["Head"])


def stagger(rig, T=4.3, op=(1.55, 2.95)):
    """Knocked over to its right: the left side of the pier comes up, the head is thrown back and the lamp under the boards lies open."""
    def make(sink, rc):
        y = REST - sink

        def body(t):
            br = 1.0 * np.sin(t * 7) * ease(t, 1.4, 1.7) * (1 - ease(t, 2.7, 3.0))
            q = tracks(t, pos=[(0, (0, y, 0)), (.22, (.15, y + .10, .55 * rc)), (.60, (.55 * rc, y - .25, .95 * rc)), (1.05, (.35 * rc, y + .20, .80 * rc)), (1.55, (.45 * rc, y + .10, .85 * rc)), (2.95, (.42 * rc, y + .05, .80 * rc)), (T, (0, y, 0))], rot=[(0, (0, 0, 0)), (.22, (6, 5, -5)), (.60, (9, 9, -13 * rc)), (1.05, (7, 3, -10 * rc)), (1.55, (10, 4, -14 * rc)), (2.95, (9.5, 4, -13 * rc)), (T, (0, 0, 0))],
                       Stern=[(0, (3, 0, 0)), (.25, (-9, 8, 0)), (.75, (9, 14, 6)), (1.55, (6, 10, 5)), (2.95, (6, 10, 5)), (T, (3, 0, 0))], Head=[(0, (4, 0, 0)), (.20, (24, 8, 4)), (.62, (8, 18, -10)), (1.05, (26, 14, -6)), (1.55, (31, 12, -8)), (2.95, (29, 12, -8)), (3.6, (8, 2, 0)), (T, (4, 0, 0))], Jaw=[(0, -5), (.20, -30), (.62, -6), (1.05, -34), (1.55, -28), (2.95, -26), (3.5, -2), (T, -5)])
            q["rot"] = q["rot"] + [0, 0, br]; q["Jaw"] = q["Jaw"] + [2.5 * br, 0, 0]; return q
        return bake(rig, "stagger", T, grid(T, (0, .7), (.7, 1.1)), body, lambda l, t: (np.zeros(3), 0), weakSpotOpen=list(op), events=[dict(t=0.0, name="Hit"), dict(t=op[0], name="WeakSpotOpen"), dict(t=op[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])
    return fit(make, rig, "stagger")


def death(rig, T=6.0, give=1.30):
    """The piles give way one after another, stern first and the right side before the left.  Three lengths of deck come down one by one; the crown is last."""
    START = dict(RightRear=give, LeftRear=give + .22, RightMid=give + .62, LeftMid=give + .92, RightFront=give + 1.30, LeftFront=give + 1.62); FALL = .62
    def go(l, t): return float(curve(t, [(START[l["name"]], 0), (START[l["name"]] + FALL, 1, "in")])[0])
    OUT = dict(RightRear=(2.6, .9), LeftRear=(2.3, 1.3), RightMid=(2.9, -.5), LeftMid=(2.2, .7), RightFront=(2.5, -1.3), LeftFront=(2.3, -.8))

    def feet(l, t):
        k = go(l, t); x, z = OUT[l["name"]]; return np.array([l["side"] * x * k, 1.0 * np.sin(np.pi * min(k, 1)), z * k]), 0
    down = lambda t: float(curve(t, [(give + 1.0, 0), (give + 2.35, 1, "in")])[0])

    def body(t):
        q = tracks(t, pos=[(0, (0, REST, 0)), (.45, (.20, REST + .10, .25)), (give, (-.10, REST - .35, .10)), (give + .55, (.10, REST - 1.1, .25), "in"), (give + 1.2, (.25, REST - 1.5, .10)), (give + 2.35, (.40, REST - 2.6, -.10), "in"), (T, (.40, REST - 2.6, -.10))], rot=[(0, (0, 0, 0)), (.45, (6, 4, 4)), (give, (-3, -4, -3)), (give + .55, (15, 0, -5), "in"), (give + 1.2, (13, 1, -11)), (give + 2.35, (1, 3, -13), "in"), (T, (1, 3, -13))],
                   Stern=[(0, (3, 0, 0)), (.45, (-6, 6, 0)), (give, (5, -5, 2)), (give + .55, (13, 2, -3), "in"), (give + .8, (4, 2, -3)), (give + 1.25, (2, 4, -3)), (give + 2.35, (4, 8, 4), "in"), (T, (4, 8, 4))], Head=[(0, (4, 0, 0)), (.40, (24, 8, 4)), (give, (6, -10, -4)), (give + .7, (18, -4, -6)), (give + 1.4, (28, 4, -8)), (give + 2.35, (6, 5, -10), "in"), (give + 2.62, (12, 5, -13)), (give + 3.15, (-9, 7, -24), "in"), (T, (-9, 7, -24))],
                   Jaw=[(0, -5), (.40, -32), (give, -8), (give + 1.4, -34), (give + 2.35, 2, "in"), (give + 2.62, -8), (give + 3.15, 14, "in"), (T, 14)])
        return q
    A, miss = bake(rig, "death", T, grid(T, (0, .5), (give, give + 2.4), (give + 2.4, give + 3.3), n=52), body, feet, down=down, holds=True, legsGiveWay=round(give, 3), events=[dict(t=round(give + .60, 3), name="SternDown"), dict(t=round(give + 2.35, 3), name="BodyDown"), dict(t=round(give + 3.15, 3), name="CrownDown"), dict(t=round(give + 3.4, 3), name="FadeGlow"), dict(t=T, name="End")])
    if miss > .02: print("   note: death: a leg is %.2f studs short of its target" % miss)
    return A


CLIPS = dict(walk=walk, bite=snap, slam=crash, sweep=bow, stagger=stagger, death=death)
