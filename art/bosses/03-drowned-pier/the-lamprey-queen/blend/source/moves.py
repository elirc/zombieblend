"""Clips of The Lamprey Queen.  Her weight is at the top: every movement starts in the feet and arrives in the bell half a second later, like a flag on a pole.
Targets for the hands are written in Blender axes for the RIGHT hand (x out, y forward, z up) and mirrored for the left."""
from kit import *
from queenlib import *
import motion

HIPZ = 2.20
planted = lambda l, t: ((0, 0, 0), 0)


class Queen:
    def __init__(self, rig, tip, palm, axis):
        self.rig = rig; self.ax = b2r(axis); self.tilt = 56 - np.degrees(np.arcsin(axis[2]))      # the clips were written for a bell that looks 56 degrees up
        m = A(-1, 1, 1); self.R = Reach(rig, 1, tip, palm); self.L = Reach(rig, -1, tip * m, palm * m)

    def ring(self, deg): return to_euler(axis_rot(self.ax, deg))

    def arms(self, q, right, left):
        """right, left: (wrist, elbow points to, fingers point to, palm faces), each in Blender axes written for the right side, in the world."""
        if "Head" in q: q["Head"] = np.asarray(q["Head"], float) + [self.tilt, 0, 0]
        W = self.rig.solve({k: q[k] for k in ("Waist",) if k in q}, (q.get("pos", np.zeros(3)), q.get("rot", np.zeros(3))))["UpperTorso"]
        for f, h, m in ((self.R, right, 1), (self.L, left, -1)): q.update(f(W, *[b2r(np.asarray(x, float) * A(m, 1, 1)) for x in h]))
        return q


def hand(t, **k):
    """Tracks for one hand: w wrist, e elbow side, p fingers, n palm.  -> four vectors"""
    return [key(t, k[c]) if isinstance(k[c], list) else np.array(k[c], float) for c in "wepn"]


REST = dict(w=(3.66, .12, 3.05), e=(.55, -.55, .9), p=(.06, .36, -.92), n=(-1, .2, .05))


def make_clips(rig, tip, palm, axis):
    Q = Queen(rig, tip, palm, axis); train = lambda *dock: rig.ropes[-1].update(dock=dock or None)          # when the net is flicked back to where the walk starts

    def walk(rig):
        """She sways: hips over the standing foot, the stem follows, the bell last of all.  The feet hardly leave the floor."""
        T, sw, duty = 3.0, 1.75, .64

        def make(sink, rc):
            s = sw * rc

            def body(t):
                a = 2 * pi * t / T; d = lambda lag, amp: amp * sn(a - .35 - lag); two = cs(2 * (a - .55)); q = dict(pos=A(d(0, -.30), -.16 - sink - .07 * two, .02 * two), rot=A(-3 + 1.2 * two, 5 * cs(a), d(0, 3.6)), Waist=A(-6 + 1.6 * cs(2 * a - 2.0), -4 * cs(a - .3), d(.55, -8.5)), Neck=A(-8 + 2.0 * cs(2 * a - 2.7), 6 * cs(a - .7), d(1.05, 9.0)), Head=A(-20 + 3.0 * cs(2 * a - 3.5), 9 * cs(a - 1.25), d(1.6, -6)), RingA=Q.ring(26 * sn(a)), RingB=Q.ring(-34 * sn(a + .4)))
                h = lambda m: [REST["w"] + A(.0 + .16 * sn(a + m), .75 * m * cs(a - .5) + .15, .16 * sn(2 * a + m)) + A(m * q["pos"][0], 0, 0), REST["e"], A(.05, .45 + .30 * m * cs(a - 1.1), -.9), REST["n"]]; return Q.arms(q, h(1), h(-1))

            def feet(l, t):
                u = (t / T - l["phase"]) % 1; z0 = -s / 2 + .10; o = lambda y, z: (0, y, z)
                if u < duty: w = u / duty; return motion.roll(rig, l, o(0, z0 + s * w), 20 * ease(w, .72, 1))
                w = (u - duty) / (1 - duty); g = ease(w, .10, .92); o1, p1 = motion.roll(rig, l, o(0, z0 + s * (1 - g)), 20 * (1 - ease(w, 0, .35))); return o1 + [l["side"] * .10 * sn(pi * w), .60 * sn(pi * w) ** .8, 0], p1 - 9 * sn(pi * ease(w, .05, .8)) + 8 * sn(pi * ease(w, .6, 1.0))
            train(); return bake(rig, "walk", T, np.linspace(0, T, 41), body, feet, True, groundSpeed=round(s / (duty * T), 3), stridePerCycle=round(s / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
        return unwind(motion.fit(make, rig, "walk"))

    def engulf(rig):
        """She leans back until the mouth looks at the sky, the tooth rings start to grind against each other, and then the whole bell comes down over whoever stands in front, like a glass over a wasp."""
        up, hold, hit, rel, T = 1.55, 2.10, 2.42, 3.30, 5.2

        def body(t):
            q = tracks(t, pos=[(0, (0, -.16, 0)), (.55, (0, -.42, -.12)), (up, (0, -.18, .34)), (hold, (0, -.22, .40)), (hit, (0, -.34, -.90), "in"), (rel, (0, -.33, -.88)), (3.7, (0, -.30, -.52)), (4.3, (0, -.24, -.10)), (T, (0, -.16, 0))], rot=[(0, -3), (.55, -9), (up, 9), (hold, 11), (hit, -30, "in"), (rel, -30), (T, -3)], Waist=[(0, -6), (.55, -10), (up, 17), (hold, 21), (hit, -36, "in"), (rel, -36), (4.2, -18), (T, -6)], Neck=[(0, -8), (.55, -12), (up, 18), (hold, 24), (hit, -36, "in"), (rel, -36), (4.2, -14), (T, -8)], Head=[(0, -20), (.55, -14), (up, 22), (hold, 28), (hit - .09, -8), (hit, -44, "in"), (rel, -44), (3.62, -40), (4.3, 6), (T, -20)])
            shake = ease(t, up - .3, up) * (1 - ease(t, hold, hold + .1)); gulp = ease(t, hit + .05, hit + .2) * (1 - ease(t, rel - .15, rel)); q["Head"] = q["Head"] + [1.6 * sn(t * 31) * shake, 0, 1.4 * sn(t * 27) * shake]; q["Neck"] = q["Neck"] + [1.8 * sn((t - hit) * 13) * gulp, 0, 0]; q["Waist"] = q["Waist"] + [-1.3 * sn((t - hit) * 13) * gulp, 0, 0]
            q["RingA"] = Q.ring(float(key(t, [(0, 0), (.8, 0), (hold, 200, "in"), (rel, 640), (4.4, 720, "out"), (T, 720)])[0]) % 360); q["RingB"] = Q.ring(-float(key(t, [(0, 0), (.8, 0), (hold, 240, "in"), (rel, 940), (4.4, 1080, "out"), (T, 1080)])[0]) % 360)
            h = lambda m: hand(t, w=[(0, REST["w"]), (.55, (3.5, .2, 2.0)), (up, (4.15, -.4, 8.8)), (hold, (4.25, -.8, 9.3)), (hit, (4.1, 3.0, 2.02), "in"), (rel, (4.1, 3.0, 2.00)), (4.2, (4.0, 2.4, 3.2)), (T, REST["w"])], e=[(0, REST["e"]), (up, (1, -.7, -.5)), (hit, (.9, -.5, .6)), (T, REST["e"])], p=[(0, REST["p"]), (up, (.35, .25, .9)), (hold, (.4, -.1, .9)), (hit, (-.05, .75, -.62), "in"), (rel, (-.05, .75, -.62)), (T, REST["p"])], n=[(0, REST["n"]), (up, (-.5, .9, .1)), (hit, (-.1, -.6, -.8)), (rel, (-.1, -.6, -.8)), (T, REST["n"])])
            return Q.arms(q, h(1), h(-1))
        train(3.70, T - .06); A_, miss = bake(rig, "engulf", T, motion.grid(T, (.6, up), (hold, hit + .12), (hit, rel), (3.7, T), hit, n=48), body, planted, guard="trunk", windUpEnds=hold, hitTime=hit, hitWindow=[hit - .05, hit + .30], events=[dict(t=0.0, name="WindUp"), dict(t=.8, name="RingsGrind"), dict(t=hold, name="Swing"), dict(t=hit, name="Slam"), dict(t=rel, name="Release"), dict(t=T, name="Recovered")])
        if miss > .02: print("   note: engulf: a leg is %.2f short" % miss)
        return motion.mark_hit(rig, unwind(A_), hit, ["Head"])

    def trawl(rig):
        """Both arms go out as wide as a net, low over the boards, and close in front of her."""
        up, a, b, T = 1.70, 1.85, 2.55, 4.7; hit = 2.25

        def body(t):
            q = tracks(t, pos=[(0, (0, -.16, 0)), (up, (0, -.35, .30)), (hit, (0, -.62, -.55)), (b, (0, -.64, -.62)), (3.2, (0, -.55, -.5)), (T, (0, -.16, 0))], rot=[(0, -3), (up, 5), (hit, -17), (b, -20), (3.2, -17), (T, -3)], Waist=[(0, -6), (up, 9), (hit, -26), (b, -32), (3.2, -26), (T, -6)], Neck=[(0, -8), (up, 12), (hit, 4), (b, 10), (3.2, 14), (T, -8)], Head=[(0, -20), (up, 10), (hit, -2), (b, 6), (3.2, 16), (3.8, -12), (T, -20)])
            q["RingA"] = Q.ring(float(key(t, [(0, 0), (1, 0), (3.2, 300), (4.2, 360, "out"), (T, 360)])[0])); q["RingB"] = Q.ring(-float(key(t, [(0, 0), (1, 0), (3.2, 300), (4.2, 360, "out"), (T, 360)])[0]))
            h = lambda m: hand(t, w=[(0, REST["w"]), (.7, (4.0, -.4, 3.2)), (up, (5.3, -1.6, 3.6)), (a, (5.5, -1.2, 2.6)), (2.08, (5.6, 1.6, 1.35)), (hit, (4.7, 3.6, 1.05)), (2.40, (3.0, 5.0, 1.05)), (b, (1.25, 5.3, 1.25)), (3.2, (1.0, 4.9, 1.7)), (3.9, (2.6, 2.6, 2.6)), (T, REST["w"])], e=[(0, REST["e"]), (up, (.4, -.6, .8)), (hit, (.7, -.3, .8)), (b, (.9, -.2, .5)), (T, REST["e"])], p=[(0, REST["p"]), (up, (.9, .1, -.35)), (2.08, (.75, .55, -.38)), (hit, (.1, .92, -.40)), (b, (-.75, .5, -.40)), (3.2, (-.8, .4, -.3)), (T, REST["p"])], n=[(0, REST["n"]), (up, (.1, .9, -.3)), (2.08, (-.5, .8, -.2)), (hit, (-1, .1, -.2)), (b, (-.4, -.9, 0)), (3.2, (-.4, -.9, .1)), (T, REST["n"])])
            return Q.arms(q, h(1), h(-1))
        train(3.25, T - .06); A_, miss = bake(rig, "trawl", T, motion.grid(T, (up, b + .1), (3.25, T), hit, n=46), body, planted, windUpEnds=a, hitTime=hit, hitWindow=[2.02, b], events=[dict(t=0.0, name="WindUp"), dict(t=a, name="Swing"), dict(t=b, name="SwingEnd"), dict(t=T, name="Recovered")])
        if miss > .02: print("   note: trawl: a leg is %.2f short" % miss)
        return motion.mark_hit(rig, unwind(A_), hit, ["RightHand", "LeftHand"], path=True)

    def stagger(rig):
        """Knocked back, the bell rolls round, and then it hangs forward, open, with the light in the throat facing the players."""
        T, a, b = 4.8, 1.45, 3.15

        def body(t):
            br = ease(t, a, a + .3) * (1 - ease(t, b - .2, b + .1)); q = tracks(t, pos=[(0, (0, -.16, 0)), (.20, (0, -.10, .22)), (.60, (.18, -.45, .30)), (1.05, (-.20, -.62, .16)), (a, (0, -.66, .05)), (b, (0, -.64, .05)), (T, (0, -.16, 0))], rot=[(0, -3), (.20, (10, 6, 0)), (.60, (8, 10, -6)), (1.05, (0, -8, 6)), (a, (-8, 0, 1)), (b, (-8, 0, 1)), (T, -3)], Waist=[(0, -6), (.22, (20, 8, 0)), (.65, (12, 10, -10)), (1.10, (-10, -8, 12)), (a, (-20, -4, 3)), (b, (-19, -4, 3)), (3.9, (4, 0, 0)), (T, -6)], Neck=[(0, -8), (.16, -14), (.45, (28, 10, -10)), (.95, (-2, 6, 24)), (1.35, (-24, -10, 8)), (b, (-22, -8, 6)), (3.9, (10, 2, 0)), (T, -8)], Head=[(0, -20), (.14, -26), (.50, (26, -10, -16)), (1.0, (-10, 16, 24)), (1.5, (-4, 10, -6)), (b, (-2, 8, -5)), (3.7, (8, 0, 0)), (T, -20)])
            q["Waist"] = q["Waist"] + [1.4 * sn(t * 4.6) * br, 0, 1.6 * sn(t * 3.0) * br]; q["Head"] = q["Head"] + [2.2 * sn(t * 4.6 - .9) * br, 0, 3 * sn(t * 3.0 - .8) * br]; q["RingA"] = Q.ring(float(key(t, [(0, 0), (.3, 50, "out"), (a, 30), (b, 44), (T, 0)])[0])); q["RingB"] = Q.ring(-float(key(t, [(0, 0), (.3, 70, "out"), (a, 40), (b, 60), (T, 0)])[0]))
            h = lambda m: hand(t, w=[(0, REST["w"]), (.25, (4.4, 1.6, 5.6)), (.65, (4.6, -.6, 5.0)), (1.10, (4.3, 1.2, 3.0)), (a, (3.7, 1.7 + .5 * m, 1.95)), (b, (3.7, 1.7 + .5 * m, 1.95)), (4.0, (4.0, .4, 3.4)), (T, REST["w"])], e=[(0, REST["e"]), (.4, (.8, -.6, .4)), (a, (.9, -.6, .5)), (T, REST["e"])], p=[(0, REST["p"]), (.25, (.6, .5, .6)), (.65, (.8, -.2, .3)), (a, (.1, .5, -.85)), (b, (.1, .5, -.85)), (T, REST["p"])], n=REST["n"]); return Q.arms(q, h(1), h(-1))

        def feet(l, t):
            d = 0 if l["side"] > 0 else .28; g = float(key(t, [(.28 + d, 0), (.62 + d, 1), (3.5 + d, 1), (3.95 + d, 0)])[0]); return np.array([l["side"] * .30 * g, .34 * (bump(t, .28 + d, .62 + d) + bump(t, 3.5 + d, 3.95 + d)), (.35 if l["side"] > 0 else -.05) * g]), 0, -12 * l["side"] * g
        train(3.40, T - .06); A_, _ = bake(rig, "stagger", T, motion.grid(T, (0, 1.5), (3.4, T), n=46), body, feet, weakSpotOpen=[a, b], events=[dict(t=0.0, name="Hit"), dict(t=a, name="WeakSpotOpen"), dict(t=b, name="WeakSpotClosing"), dict(t=T, name="Recovered")]); return unwind(A_)

    def death(rig):
        """A court swoon: up on her toes with one hand at her brow, a long sway, and down on her face at the players' feet with the mouth still open."""
        T, f0, f1 = 5.6, 1.55, 2.75; g = lambda t: float(key(t, [(f0, 0), (f1, 1, "in")])[0])

        def body(t):
            q = tracks(t, pos=[(0, (0, -.16, 0)), (.45, (0, -.02, .10)), (1.0, (-.16, -.12, .06)), (f0, (.10, -.20, .02)), (2.15, (.05, -.40, -.52)), (f1, (0, -.80, -1.78), "in"), (T, (0, -.80, -1.78))], rot=[(0, -3), (.45, (7, 0, 2)), (1.0, (5, -8, -5)), (f0, (0, 6, 4)), (2.15, (-22, 4, 2)), (f1, (-92, 0, 0), "in"), (T, (-92, 0, 0))], Waist=[(0, -6), (.45, 15), (1.0, (14, -8, -9)), (f0, (6, 8, 9)), (2.15, (-10, 4, 4)), (f1 - .1, (4, 0, 0)), (f1 + .12, (-6, 3, 5), "in"), (T, (-6, 3, 5))], Neck=[(0, -8), (.45, 22), (1.0, (20, -10, -14)), (f0, (4, 10, 16)), (2.15, (16, 4, 6)), (f1, (32, 0, 0)), (f1 + .22, (15, 6, 9), "in"), (T, (15, 6, 9))], Head=[(0, -20), (.45, 24), (1.0, (18, -10, -14)), (f0, (-8, 10, 18)), (2.15, (34, 0, 4)), (f1, (46, 0, 0)), (f1 + .30, (40, 8, 6), "in"), (T, (40, 8, 6))])
            q["RingA"] = Q.ring(float(key(t, [(0, 0), (f1, 120), (4.6, 170, "out"), (T, 170)])[0])); q["RingB"] = Q.ring(-float(key(t, [(0, 0), (f1, 150), (4.8, 220, "out"), (T, 220)])[0]))
            r = hand(t, w=[(0, REST["w"]), (.45, (3.6, 1.6, 7.8)), (1.0, (3.2, 1.8, 9.0)), (f0, (3.8, 1.6, 7.0)), (2.2, (4.0, 3.4, 4.4)), (f1, (4.2, 6.4, 1.0), "in"), (T, (4.2, 6.4, .97))], e=[(0, REST["e"]), (1.0, (1, -.2, -.3)), (f1, (1, -.2, .6)), (T, (1, -.2, .5))], p=[(0, REST["p"]), (.5, (-.5, .2, .8)), (1.0, (-.8, .1, .6)), (f0, (.2, .5, .4)), (f1, (.35, .92, -.12)), (T, (.35, .93, -.10))], n=[(0, REST["n"]), (1.0, (-.3, .9, .2)), (f1, (0, -.1, -1)), (T, (0, -.1, -1))])
            l = hand(t, w=[(0, REST["w"]), (.45, (4.3, .6, 3.4)), (1.0, (4.5, -.4, 4.0)), (f0, (4.4, .4, 3.4)), (2.2, (4.3, 2.4, 3.2)), (f1, (4.4, 4.6, 1.05), "in"), (T, (4.4, 4.6, 1.02))], e=[(0, REST["e"]), (f1, (1, -.4, .6)), (T, (1, -.4, .5))], p=[(0, REST["p"]), (1.0, (.7, .2, -.4)), (f1, (.8, .55, -.14)), (T, (.8, .56, -.12))], n=[(0, REST["n"]), (f1, (0, -.1, -1)), (T, (0, -.1, -1))]); return Q.arms(q, r, l)

        def feet(l, t): h = float(key(t, [(.1, 0), (.45, 14), (1.2, 0), (f0, 0), (f1, 26, "in")])[0]); return motion.roll(rig, l, np.zeros(3), h if l["side"] > 0 or t > f0 else h)
        train(); A_, _ = bake(rig, "death", T, motion.grid(T, (0, 1.2), (f0, 3.2), n=44), body, feet, guard="trunk", down=lambda t: float(ease(t, 2.45, f1)), holds=True, legsGiveWay=f0, events=[dict(t=f0, name="KneesDown"), dict(t=f1, name="BodyDown"), dict(t=3.3, name="FadeGlow"), dict(t=T, name="End")]); return unwind(A_)
    return dict(walk=walk, slam=None, sweep=None, engulf=engulf, trawl=trawl, stagger=stagger, death=death)
