"""Clips of The Bearkeeper.  The ball weighs as much as he does, so he moves around it, not the other way round; and whatever he does, his left hand goes back to the coat.
Places are written in Blender axes (x to his right, y forward, z up); angles as everywhere in the kit."""
from kit import *
from keeperlib import *
from motion import bump, tracks


class Keeper:
    def __init__(self, rig, g):
        self.rig, self.g = rig, g; S, E, W, Fi, G = (g[k] for k in ("SH", "EL", "WR", "FIST", "GRIP")); self.reach, self.rest = {}, {}
        for s in (1, -1):
            ln = unit(W[s] - S[s]); pole = (E[s] - S[s]) - ln * ((E[s] - S[s]) @ ln); d = G if s > 0 else unit(Fi[s] - W[s]); n = A(0, -.6, .8) if s > 0 else A(0, .2, 1); n = unit(n - d * (n @ d))
            self.reach[s] = Reach(rig, s, W[s] + d, n); self.rest[s] = dict(w=W[s], e=unit(pole), p=d, n=n)

    def arms(self, q, t, right=None, left=None, ride=0.0):
        """right, left: dicts of keyframe lists for w (wrist), e (elbow side), p (right: where the handle points, left: the knuckles), n (back of the hand); what is missing stays as sculpted.  ride: 0 places in the world, 1 places that go with the chest."""
        W = self.rig.solve({"Waist": q["Waist"]} if "Waist" in q else {}, (np.asarray(q.get("pos", np.zeros(3)), float), np.asarray(q.get("rot", np.zeros(3)) if np.ndim(q.get("rot", 0)) else A(q["rot"], 0, 0), float)))["UpperTorso"]
        for s, k in ((1, right or {}), (-1, left or {})):
            v_ = []
            for c in "wepn":
                x = k.get(c, self.rest[s][c]); x = key(t, x) if isinstance(x, list) else x(t) if callable(x) else np.asarray(x, float); x = b2r(x); m = k.get("ride", ride); m = float(key(t, m)[0]) if isinstance(m, list) else m
                if m: y = (W @ np.append(x, 1))[:3] if c == "w" else W[:3, :3] @ x; x = x * (1 - m) + y * m
                v_.append(x)
            q.update(self.reach[s](W, *v_))
        return q


def ticks(must, *runs):
    """Key times: the evenly spaced runs, and the moments that have to be hit exactly."""
    must = sorted(round(float(m), 4) for m in must); out = list(must)
    for t in np.concatenate(runs):
        if min(abs(t - o) for o in out) > .021: out.append(round(float(t), 4))
    return np.array(sorted(out))


def make_clips(rig, g):
    C = Keeper(rig, g); fl = rig.flail; RW, LW = C.rest[1]["w"], C.rest[-1]["w"]; RP, RN, RE = (C.rest[1][k] for k in "pne"); LP, LN, LE = (C.rest[-1][k] for k in "pne"); full = 5 * float(np.linalg.norm(fl.pts[1] - fl.pts[0])) + float(np.linalg.norm(fl.c0 - fl.pts[-1])); full *= .998
    P0, R0, W0, N0 = (0, -.18, 0), (.6, -2, 1), (1.6, 1, 0), (-3.5, 0, 0)

    def step(side, dz, t0, t1, t2, t3, up=.45, dx=0.0):
        """One foot steps out by dz (negative = forward) and later comes back; the other one stands."""
        def feet(l, t):
            if l["side"] != side: return np.zeros(3), 0
            k = float(key(t, [(t0, 0), (t1, 1), (t2, 1), (t3, 0)])[0]); return A(dx * k, up * (bump(t, t0, t1) + bump(t, t2, t3)), dz * k), -6 * bump(t, t0, t1) + 6 * bump(t, t2, t3)
        return feet

    def high(p, z=1.95): return A(p[0], p[1], z + np.logaddexp(0, (p[2] - z) * 5) / 5)          # the ball passes the floor, spikes and all, without touching it

    def plan(*phases, home=True): fl.phases = list(phases); fl.back = 1.5 if home else -1.0          # home: the ball swings back to where it hangs in the walk

    def walk(rig):
        T, sw, duty = 3.5, 2.3, .64; plan()

        def make(sink, rc):
            s = sw * rc

            def body(t):
                a = 2 * pi * t / T; two = lambda lag: cs(2 * (a - lag)); side = lambda lag, k: k * sn(a + .55 - lag)
                q = dict(pos=A(side(0, -.34), -.16 - sink - .11 * two(.35), .10 * two(1.0)), rot=A(1.5 - 1.2 * two(.9), side(.1, -6), side(0, 3.2)), Waist=A(3.0 - 2.0 * two(1.25), side(.35, 8), side(.4, -4.5)), Neck=A(-5 + 2.6 * two(1.7), side(.8, -6), side(.8, 3)))
                return C.arms(q, t, dict(w=RW + A(-.05 * sn(a), .16 * two(1.2), .14 * two(1.0))), dict(w=LW), ride=.9)

            def feet(l, t):
                u = (t / T - l["phase"]) % 1
                if u < duty: w = u / duty; return motion.roll(rig, l, (0, 0, -s / 2 + s * w), 22 * ease(w, .70, 1))
                w = (u - duty) / (1 - duty); k = ease(w, .10, .92); o1, p1 = motion.roll(rig, l, (0, 0, -s / 2 + s * (1 - k)), 22 * (1 - ease(w, 0, .35))); return o1 + [l["side"] * .12 * sn(pi * w), .55 * sn(pi * w) ** .8, 0], p1 - 8 * sn(pi * ease(w, .05, .8)) + 10 * sn(pi * ease(w, .6, 1.0))
            return bake(rig, "walk", T, np.linspace(0, T, 61), body, feet, True, guard="trunk", groundSpeed=round(s / (duty * T), 3), stridePerCycle=round(s / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
        return unwind(motion.fit(make, rig, "walk"))

    def balldrop(rig):
        """He lets the ball swing past his hip, hoists it up behind his shoulder, holds it there while everybody can see it, and heaves it over his head."""
        lift, hit, stay, T = 2.45, 3.11, 4.30, 6.8; d = dirs([(.20, (0, 0, -1)), (.60, (0, .42, -.9)), (1.40, (.08, -.80, -.60)), (1.87, (.10, -.97, -.05)), (lift - .12, (.16, -.72, -.68)), (lift, (.16, -.70, -.70))]); E1 = A(1.25, 10.7, fl.r)

        def hoist(t, h, start): w = float(ease(t, .20, .60)); g0 = start - h; return high(h + unit(unit(g0) * (1 - w) + d(t) * w) * (np.linalg.norm(g0) * (1 - w) + full * w))

        def over(t, h, start):
            u = (t - lift) / (hit - lift); a = np.radians(45 + 250 * u ** 1.75); e = h + A(-.10 * u, -sn(a), -cs(a)) * full * .995; w = float(ease(u, 0, .22)); e = start * (1 - w) + e * w if u < .22 else e; z = float(ease(u, .72, 1.0)); return e * (1 - z) + E1 * z

        def lie(t, h, start): u = t - hit; return E1 + A(0, .55 * (1 - np.exp(-3 * u)), .75 * abs(sn(7.5 * u)) * np.exp(-5.0 * u))
        plan((.20, lift, hoist), (lift, hit, over), (hit, stay, lie))

        def body(t):
            q = tracks(t, pos=[(0, P0), (.55, (.05, -.35, -.15)), (1.40, (.22, -.80, .30)), (2.00, (.15, -.24, .25)), (lift, (.12, -.55, .42)), (2.77, (.05, .05, -.15)), (hit, (-.10, -1.30, -1.10), "in"), (3.35, (-.10, -1.34, -1.08)), (stay, (-.05, -1.10, -.95)), (5.15, (.10, -.60, -.25)), (5.85, (.05, -.30, 0)), (T, P0)],
                       rot=[(0, R0), (.55, (-3, 5, 0)), (1.40, (0, -16, -3)), (2.00, (6, -14, -2)), (lift, (9, -14, -3)), (2.77, (3, -4, 0)), (hit, (-15, 8, 0), "in"), (3.35, (-16, 8, 0)), (stay, (-11, 5, 0)), (5.15, (4, -5, 1)), (5.85, (2, -4, 1)), (T, R0)],
                       Waist=[(0, W0), (.55, (-5, 8, 0)), (1.40, (-7, -30, -6)), (2.00, (10, -28, -5)), (lift, (17, -24, -4)), (2.77, (10, -4, 0)), (hit, (-33, 12, 3), "in"), (3.35, (-35, 12, 3)), (stay, (-22, 7, 0)), (5.15, (9, -8, 0)), (5.85, (4, -3, 0)), (T, W0)],
                       Neck=[(0, N0), (.55, (-2, -8, 0)), (1.40, (4, 34, 4)), (2.00, (-8, 34, 4)), (lift, (-14, 32, 4)), (2.77, (-6, 6, 0)), (hit, (24, -10, 0)), (3.35, (20, -8, 0)), (stay, (14, -4, 0)), (5.15, (-8, 8, 0)), (T, N0)])
            R = dict(w=[(0, RW), (.55, (3.10, 2.75, 7.10)), (1.40, (4.05, -1.75, 6.70)), (1.95, (4.30, -1.80, 9.90)), (lift, (3.65, -1.05, 11.60)), (2.70, (3.30, .90, 13.15)), (2.90, (2.45, 3.70, 12.00)), (hit, (1.95, 5.75, 6.10), "in"), (3.35, (1.95, 5.70, 5.70)), (stay, (2.05, 5.30, 5.90)), (5.15, (3.05, 2.60, 7.20)), (5.85, RW), (T, RW)], e=[(0, RE), (1.40, (.7, -.5, .5)), (lift, (1, .3, -.1)), (2.85, (1, .1, 0)), (hit, (.9, -.1, .4)), (stay, (.9, -.2, .3)), (5.85, RE), (T, RE)],
                     p=[(0, RP), (.55, (.02, .92, .40)), (1.40, (.30, -.75, -.40)), (1.95, (.20, -.88, .40)), (lift, (.05, -.80, .60)), (2.70, (.02, -.30, .95)), (2.90, (0, .60, .80)), (hit, (-.04, .95, -.30)), (3.35, (-.04, .92, -.38)), (stay, (-.02, .95, -.25)), (5.15, (.02, .85, .50)), (5.85, RP), (T, RP)], n=[(0, RN), (.55, (0, -.40, .92)), (1.40, (.55, .30, .80)), (1.95, (.25, -.40, -.88)), (lift, (0, -.60, -.80)), (2.70, (0, -.95, -.30)), (2.90, (0, -.80, .60)), (hit, (0, .30, .95)), (stay, (0, .25, .95)), (5.15, (0, -.50, .85)), (5.85, RN), (T, RN)])
            return C.arms(q, t, R, dict(ride=1.0))
        A_, miss = bake(rig, "balldrop", T, ticks((0, lift, hit, stay, T), np.arange(0, .55, .08), np.arange(.55, 1.45, .033), np.arange(1.45, 1.56, .045), np.arange(1.56, 1.92, .022), np.arange(1.92, lift, .045), np.arange(lift, 3.55, .033), np.arange(3.55, T, .06)), body, step(-1, -1.15, 2.55, 2.99, 4.70, 5.30), guard="trunk", windUpEnds=lift, hitTime=hit, hitWindow=[hit - .06, hit + .16], events=[dict(t=0.0, name="WindUp"), dict(t=lift, name="Swing"), dict(t=2.99, name="FootDown", part="LeftFoot"), dict(t=hit, name="Slam"), dict(t=stay, name="Release"), dict(t=T, name="Recovered")])
        if miss > .02: print("   note: balldrop: a leg is %.2f short" % miss)
        return motion.mark_hit(rig, unwind(A_), hit, ["Ball"])

    def whirl(rig):
        """Once round over his head for the public; the second time round it comes down."""
        go, down_, hit, end, T = 1.35, 2.57, 3.13, 3.37, 7.1; d0 = dirs([(.15, (0, 0, -1)), (.55, (.05, .50, -.86)), (go, (.10, -.80, -.60))]); fi = flight([(go - .3, (225, 0, 0)), (go, (270, 0, 0)), (1.77, (350, 0, 0)), (2.17, (465, 0, 0)), (down_, (608, 0, 0)), (2.87, (710, 0, 0)), (hit, (810, 0, 0)), (end, (893, 0, 0)), (3.65, (960, 0, 0))]); be = lambda t: float(key(t, [(go, -37), (1.77, -24), (2.20, -3), (down_, -4), (2.87, -24), (hit, -47), (end, -45)])[0])

        def d(t):
            if t <= go: return d0(t)
            a, b = np.radians(fi(t)[0]), np.radians(be(t)); e = A(cs(a) * cs(b), sn(a) * cs(b), sn(b)); w = float(ease(t, go, go + .25)); return unit(d0(go) * (1 - w) + e * w)

        def fly(t, h, start): w = float(ease(t, .15, .55)); g0 = start - h; return high(h + unit(unit(g0) * (1 - w) + d(t) * w) * (np.linalg.norm(g0) * (1 - w) + full * w))
        plan((.15, end, fly)); lean = lambda t: float(ease(t, 1.4, 1.95) * (1 - ease(t, 2.85, 3.15)))

        def body(t):
            a = np.radians(fi(t)[0]) if t > go else 0; k = lean(t); q = tracks(t, pos=[(0, P0), (.55, (.05, -.35, -.15)), (go, (.20, -.75, .25)), (1.85, (0, -.25, .05)), (down_, (0, -.30, .10)), (2.87, (.15, -.65, .25)), (hit, (.05, -1.00, -.10)), (end, (-.10, -1.05, -.10)), (4.15, (-.10, -.90, -.05)), (5.25, (.10, -.50, .10)), (T, P0)],
                       rot=[(0, R0), (.55, (-3, 5, 0)), (go, (0, -14, -2)), (1.85, (2, -4, 0)), (down_, (3, -6, 0)), (2.87, (4, -18, 3)), (hit, (-5, 6, 2)), (end, (-8, 20, 0)), (3.75, (-8, 23, -1)), (4.15, (-6, 20, 0)), (5.25, (3, -4, 2)), (T, R0)],
                       Waist=[(0, W0), (.55, (-5, 8, 0)), (go, (-5, -30, -5)), (1.85, (6, -10, 0)), (down_, (8, -14, 0)), (2.87, (4, -36, 5)), (hit, (-10, 12, 3)), (end, (-15, 42, 0)), (3.75, (-14, 47, -2)), (4.15, (-12, 40, 0)), (5.25, (7, -6, 3)), (T, W0)],
                       Neck=[(0, N0), (.55, (-2, -8, 0)), (go, (4, 34, 3)), (1.85, (-4, 12, 0)), (down_, (-4, 16, 0)), (2.87, (0, 40, 0)), (hit, (8, -4, 0)), (end, (8, -26, 0)), (4.15, (6, -20, 0)), (5.25, (-4, 8, 0)), (T, N0)])
            q["rot"] = q["rot"] + A(5.0 * sn(a), 0, 4.0 * cs(a)) * k; q["Waist"] = q["Waist"] + A(5.0 * sn(a - .4), 0, 5.0 * cs(a - .4)) * k; q["pos"] = q["pos"] + A(-.20 * cs(a), 0, .20 * sn(a)) * k          # he leans against it, all the way round
            sw = A(cs(a), sn(a), 0) * k; w0 = [(0, RW), (.55, (3.15, 2.80, 7.20)), (go, (4.10, -1.50, 7.10)), (1.75, (3.60, .10, 11.60)), (2.15, (3.75, .95, 12.80)), (down_, (3.75, .60, 12.75)), (2.87, (4.75, .30, 9.10)), (hit, (2.90, 4.30, 6.75)), (end, (.30, 5.05, 6.05)), (3.75, (-.70, 4.70, 5.90)), (4.15, (-.55, 4.70, 5.90)), (4.95, (2.30, 4.10, 6.60)), (5.85, RW), (T, RW)]; p0 = [(0, RP), (.55, (.02, .92, .40)), (go, (.35, -.78, -.40)), (1.75, (.45, -.15, .88)), (2.15, (.05, 0, 1)), (down_, (.05, 0, 1)), (2.87, (.95, -.20, .15)), (hit, (.25, .95, -.15)), (end, (-.85, .50, -.18)), (3.75, (-.95, .20, -.25)), (4.15, (-.90, .35, -.35)), (4.95, (.05, .95, .10)), (5.85, RP), (T, RP)]
            R = dict(w=lambda t: key(t, w0) + sw * .22, p=lambda t: unit(key(t, p0) + sw * .38), e=[(0, RE), (go, (.7, -.5, .4)), (2.15, (1, -.1, 0)), (down_, (1, -.1, 0)), (2.87, (.2, -.8, .3)), (hit, (.8, -.3, .4)), (end, (.8, .3, .5)), (4.15, (.8, .3, .4)), (5.85, RE), (T, RE)], n=[(0, RN), (.55, (0, -.40, .92)), (go, (.60, .10, .80)), (1.75, (-.30, -.95, .10)), (2.15, (0, -1, 0)), (down_, (0, -1, 0)), (2.87, (0, -.60, .80)), (hit, (0, 0, 1)), (4.15, (0, 0, 1)), (5.85, RN), (T, RN)])
            return C.arms(q, t, R, dict(ride=1.0))
        A_, miss = bake(rig, "whirl", T, ticks((0, go, down_, hit, end, T), np.arange(0, .55, .08), np.arange(.55, 3.85, .033), np.arange(3.85, 6.6, .042), np.arange(6.6, T, .08)), body, None or (lambda l, t: (np.zeros(3), 0)), guard="trunk", windUpEnds=down_, hitTime=hit, hitWindow=[2.87, end], events=[dict(t=0.0, name="WindUp"), dict(t=1.75, name="Whoosh"), dict(t=down_, name="Swing"), dict(t=end, name="SwingEnd"), dict(t=3.7, name="Clang"), dict(t=T, name="Recovered")])
        if miss > .02: print("   note: whirl: a leg is %.2f short" % miss)
        return motion.mark_hit(rig, unwind(A_), hit, ["Ball"], path=True)

    def stagger(rig):
        """The blow tears his hand from the coat.  It falls open on the cage and the light, and for two seconds he only stands there and looks down at it; then he pulls it shut."""
        T, a, b = 5.2, 1.25, 3.20; plan()

        def body(t):
            br = ease(t, a, a + .3) * (1 - ease(t, b - .2, b + .1)); q = tracks(t, pos=[(0, P0), (.20, (0, -.10, .35)), (.60, (.05, -.45, .85)), (1.05, (-.05, -.55, .70)), (a, (0, -.55, .66)), (b, (0, -.55, .66)), (4.0, (0, -.40, .30)), (T, P0)], rot=[(0, R0), (.20, (8, -6, 0)), (.60, (10, -8, -3)), (1.05, (4, 3, 3)), (a, (4, 0, 2)), (b, (4, 0, 2)), (T, R0)], Waist=[(0, W0), (.24, (22, -10, 0)), (.65, (24, -8, -6)), (1.10, (8, 6, 6)), (a, (9, 2, 3)), (b, (9, 2, 3)), (3.9, (-10, -8, 0)), (T, W0)], Neck=[(0, N0), (.16, -14), (.50, (24, -10, -10)), (1.0, (-14, 6, 8)), (1.7, (-24, 0, 6)), (b, (-22, -4, 5)), (3.9, (4, 0, 0)), (T, N0)])
            q["Waist"] = q["Waist"] + A(1.6 * sn(t * 4.2), 0, 1.6 * sn(t * 2.7)) * br; q["Neck"] = q["Neck"] + A(2.0 * sn(t * 4.2 - .8), 0, 3 * sn(t * 2.7 - .7)) * br; o = [(.06, 0), (.45, 1, "out"), (.75, .90), (1.05, 1), (3.35, 1), (3.95, -.02, "in"), (4.1, 0)]; k = float(key(t, o)[0]); k2 = float(key(t - .05, o)[0]); q["LeftLapel"] = A(0, 104 * k, 0); q["RightLapel"] = A(0, -100 * k2, 0)
            R = dict(w=[(0, RW), (.24, (3.60, 1.20, 7.40)), (.60, (4.35, .80, 7.90)), (1.1, (4.35, .35, 5.95)), (a, (4.30, .35, 5.80)), (b, (4.30, .35, 5.75)), (4.0, (3.70, 1.10, 6.40)), (4.8, RW), (T, RW)], e=[(0, RE), (.6, (.8, -.6, .1)), (b, (.8, -.6, .1)), (T, RE)], p=[(0, RP), (.60, (.30, .75, .55)), (1.1, (.18, .90, -.30)), (b, (.18, .90, -.32)), (4.0, (.10, .90, .20)), (4.8, RP), (T, RP)], n=[(0, RN), (1.1, (0, .3, .95)), (b, (0, .3, .95)), (4.8, RN), (T, RN)], ride=[(0, .9), (.2, 0), (4.0, 0), (4.8, .9)])
            L = dict(w=[(0, LW), (.14, (-2.2, 3.6, 8.3)), (.34, (-4.2, 3.2, 9.4)), (.62, (-5.3, 1.2, 10.4)), (1.1, (-4.9, .9, 7.6)), (a, (-4.85, .8, 7.2)), (b, (-4.85, .8, 7.0)), (3.45, (-4.9, 2.6, 7.4)), (3.72, (-3.6, 4.3, 7.9)), (4.0, LW), (T, LW)], e=[(0, LE), (.5, (-.4, -.9, -.2)), (a, (-.6, -.7, .1)), (b, (-.6, -.7, .1)), (3.6, (-.9, -.2, .1)), (4.0, LE), (T, LE)], p=[(0, LP), (.34, (-.5, .7, .5)), (.62, (-.7, .2, .7)), (a, (-.35, .35, -.87)), (b, (-.35, .35, -.87)), (3.45, (-.1, .95, .1)), (4.0, LP), (T, LP)], n=[(0, LN), (.62, (.3, -.8, .5)), (a, (-.5, .7, .5)), (b, (-.5, .7, .5)), (3.45, (-.2, 0, 1)), (4.0, LN), (T, LN)], ride=[(0, 1), (.14, 0), (3.72, 0), (4.0, 1)])
            return C.arms(q, t, R, L)
        A_, miss = bake(rig, "stagger", T, ticks((0, a, b, T), np.arange(0, 1.0, .05), np.arange(1.0, 2.2, .034), np.arange(2.2, 3.2, .08), np.arange(3.2, T, .05)), body, step(1, 1.15, .22, .60, 3.55, 4.10), guard="trunk", weakSpotOpen=[a, b], events=[dict(t=0.0, name="Hit"), dict(t=.12, name="CoatOpens"), dict(t=.60, name="FootDown", part="RightFoot"), dict(t=a, name="WeakSpotOpen"), dict(t=b, name="WeakSpotClosing"), dict(t=3.95, name="CoatShut"), dict(t=T, name="Recovered")])
        if miss > .02: print("   note: stagger: a leg is %.2f short" % miss)
        return unwind(A_)

    def death(rig):
        """The ball goes down first.  Then his knees, then all of him, backwards on to his own coat, spread out like the rug he always threatened to make of somebody else."""
        T, f0, f1 = 6.2, 1.55, 3.05; plan(home=False)

        def body(t):
            q = tracks(t, pos=[(0, P0), (.5, (0, -.10, .30)), (1.0, (.05, -.35, .20)), (f0, (.05, -.60, .10)), (2.20, (.05, -2.10, 1.10)), (f1, (0, -2.95, 3.25), "in"), (3.3, (0, -2.95, 3.25)), (T, (0, -2.95, 3.25))], rot=[(0, R0), (.5, (7, -3, 0)), (1.0, (0, 4, 2)), (f0, (-4, 3, 2)), (2.20, (10, 2, 0)), (f1, (77, 0, 0), "in"), (T, (77, 0, 0))], Waist=[(0, W0), (.5, (18, -6, 0)), (1.0, (-4, 6, 4)), (f0, (-14, 4, 4)), (2.20, (-20, 0, 2)), (2.6, (-8, 0, 0)), (f1, (3, 0, 0), "in"), (T, (3, 0, 0))], Neck=[(0, N0), (.5, (18, 0, -6)), (1.0, (-10, 0, 6)), (f0, (-26, 0, 6)), (2.20, (-24, 0, 4)), (2.75, (-30, 0, 0)), (f1, (8, 0, 0), "in"), (3.25, (12, 10, 4)), (3.6, (26, 22, 8)), (T, (26, 23, 8))])
            k = float(key(t, [(.10, 0), (.55, .75, "out"), (1.0, .55), (2.4, .70), (f1 + .15, 1), (T, 1)])[0]); q["LeftLapel"] = A(0, 118 * k, 0); q["RightLapel"] = A(0, -114 * k, 0)
            R = dict(w=[(0, RW), (.5, (3.9, 1.6, 7.3)), (1.0, (4.1, 1.4, 5.8)), (f0, (4.0, 1.6, 5.0)), (2.20, (3.9, .6, 3.2)), (f1, (3.55, -3.55, 1.0), "in"), (T, (3.55, -3.55, .95))], e=[(0, RE), (1.0, (.8, -.6, .1)), (f1, (.9, -.1, .5)), (T, (.9, -.1, .5))], p=[(0, RP), (1.0, (.10, .92, -.35)), (2.2, (.05, .95, -.25)), (f1, (.10, .99, -.10)), (T, (.10, .99, -.10))], n=[(0, RN), (1.0, (0, .35, .95)), (T, (0, .10, .99))], ride=[(0, .9), (.2, 0), (T, 0)])
            L = dict(w=[(0, LW), (.14, (-2.2, 3.6, 8.3)), (.40, (-4.3, 3.0, 8.8)), (1.0, (-4.4, 2.2, 6.4)), (f0, (-3.6, 2.9, 6.2)), (2.20, (-3.5, 2.6, 5.4)), (2.65, (-4.6, .2, 5.6)), (f1, (-5.4, -5.6, 1.1), "in"), (T, (-5.4, -5.6, .95))], e=[(0, LE), (.5, (-.4, -.9, -.2)), (1.0, (-.6, -.7, .1)), (f1, (-.4, .5, .7)), (T, (-.4, .5, .7))], p=[(0, LP), (.40, (-.5, .7, .5)), (1.0, (-.3, .5, -.8)), (f0, (.4, .7, .2)), (2.65, (-.6, .5, .6)), (f1, (-.85, .50, .05)), (T, (-.85, .50, 0))], n=[(0, LN), (1.0, (-.5, .7, .5)), (f0, (0, -.2, 1)), (2.65, (-.3, -.8, .5)), (f1, (0, 0, 1)), (T, (0, 0, 1))], ride=[(0, 1), (.14, 0), (T, 0)])
            return C.arms(q, t, R, L)

        def feet(l, t): u = float(key(t, [(2.2, 0), (f1, 1, "in"), (3.25, .8), (3.5, 1), (T, 1)])[0]); s = l["side"]; o, p_ = motion.roll(rig, l, A(s * .25, 0, -.35) * u, -16 * u); return o, p_, -s * 16 * u, s * 14 * u
        A_, _ = bake(rig, "death", T, ticks((0, f0, f1, T), np.arange(0, .6, .06), np.arange(.6, 2.8, .034), np.arange(2.8, 3.3, .023), np.arange(3.3, 4.4, .05), np.arange(4.4, T, .15)), body, feet, guard="trunk", down=lambda t: float(ease(t, 2.45, f1)), holds=True, legsGiveWay=f0, events=[dict(t=.12, name="CoatOpens"), dict(t=f0, name="KneesDown"), dict(t=f1, name="BodyDown"), dict(t=3.9, name="FadeGlow"), dict(t=T, name="End")]); return unwind(A_)
    return dict(walk=walk, slam=None, sweep=None, balldrop=balldrop, whirl=whirl, stagger=stagger, death=death)
