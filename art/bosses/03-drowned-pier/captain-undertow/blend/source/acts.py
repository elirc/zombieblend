"""Clips of Captain Undertow.  He never lets go of the chain: every movement of the right hand is paid for by the buoy, and the bell tells the players where it is.
Places are written in Blender axes (x to his right, y forward, z up); angles as everywhere in the kit."""
from kit import *
from towlib import *

DEATH = dict(x=.40, y=-2.35, f=-.70, rot=(-48, -4, -5), waist=(-11, -4, -3), oxR=0, ozR=0, heelR=46, yawR=0, swR=0, oxL=-.62, ozL=.72, heelL=0, yawL=25, swL=38)          # how he lies
ROOT_IN = dict(toll="the buoy goes over his head and comes down in front", riptide="the buoy is dragged round him along the floor")


class Captain:
    def __init__(self, rig, g):
        self.rig, self.g = rig, g; self.reach, self.rest = {}, {}
        for s in (1, -1):
            sh, el, wr, fi = (g[k][s] for k in ("SH", "EL", "WR", "FIST")); X = unit(wr - el); S = unit(np.cross(X, A(0, 0, 1))); U = np.cross(S, X); U = U * (1 if U[2] > 0 else -1); ln = unit(wr - sh); pole = (el - sh) - ln * ((el - sh) @ ln)
            self.reach[s] = Reach(rig, s, fi, -U); self.rest[s] = dict(w=wr, e=unit(pole), p=X, n=-U)

    def arms(self, q, t, right=None, left=None, ride=0.0):
        """right, left: dicts of keyframe lists for w (wrist), e (elbow side), p (knuckles), n (palm); what is missing stays as sculpted.  ride: 0 places in the world, 1 places that go with the chest."""
        W = self.rig.solve({"Waist": q["Waist"]} if "Waist" in q else {}, (np.asarray(q.get("pos", np.zeros(3)), float), np.asarray(q.get("rot", np.zeros(3)) if np.ndim(q.get("rot", 0)) else A(q["rot"], 0, 0), float)))["UpperTorso"]
        for s, k in ((1, right or {}), (-1, left or {})):
            v_ = []
            for c in "wepn":
                x = k.get(c, self.rest[s][c]); x = key(t, x) if isinstance(x, list) else np.asarray(x, float); x = b2r(x)
                m = k.get("ride", ride); m = float(key(t, m)[0]) if isinstance(m, list) else m
                if m: y = (W @ np.append(x, 1))[:3] if c == "w" else W[:3, :3] @ x; x = x * (1 - m) + y * m
                v_.append(x)
            q.update(self.reach[s](W, *v_))
        return q


def ticks(must, *runs, fine=()):
    """Key times: the evenly spaced runs, and the moments that have to be hit exactly.  fine: (from, to) where a chain link turns past 90 degrees sideways; angles run fast there, and with keys .04 s apart the buoy would dip into the floor between two of them."""
    must = sorted(round(float(m), 4) for m in must); out = list(must)
    for t in np.concatenate(runs):
        if min(abs(t - o) for o in out) > .021: out.append(round(float(t), 4))
    for a, b in fine: out = [t for t in out if not a <= t <= b or t in must] + [round(float(t), 4) for t in np.arange(a, b, .0125) if min(abs(t - m) for m in must) > .006]
    return np.array(sorted(out))


def vec(a): return A(a, 0, 0) if np.ndim(a) == 0 else np.asarray(a, float)


def make_clips(rig, g):
    C = Captain(rig, g); tow = rig.tow; RW, LW = C.rest[1]["w"], C.rest[-1]["w"]; FEET = {1: -2.30, -1: 1.20}; still = lambda l, t: ((0, 0, 0), 0); B0, R0, EYE = tow.base, tow.R0, tow.eye; YC = -.55           # the walk has to be baked first: it sets tow.home

    def plan(*phases, fall=None): tow.phases, tow.fall = list(phases), fall

    def facing(xy, h, tilt): d = h[:2] - np.asarray(xy, float)[:2]; return Rz(np.degrees(np.arctan2(-d[0], d[1]))) @ Rx(tilt)

    def walk(rig):
        """A hauler's step: he falls into the chain, the buoy comes after him with a jerk, and only then the other foot follows."""
        T, sw, duty = 3.6, 2.7, .64; plan()

        def make(sink, rc):
            s = sw * rc

            def body(t):
                a = 2 * pi * t / T; two = lambda lag: cs(2 * (a - lag)); side = lambda lag, k: k * sn(a + .55 - lag); q = dict(pos=A(side(0, -.30), -.20 - sink - .12 * two(.35), .16 * two(1.0)), rot=A(-2.5 - 2.2 * two(.9), side(.1, -6), side(0, 2.6)), Waist=A(-1.5 - 3.2 * two(1.25), side(.35, 9), side(.4, -4.5)), Neck=A(4 + 4.0 * two(1.7), side(.8, -8), side(.8, 3)))
                hr = [(0, 0)]; w = RW + A(-.06 * sn(a), -.10 + .20 * two(1.35), .10 * two(1.2)); l = LW + A(.10 * sn(a), .85 * sn(a + 2.2) + .05, .18 * two(.8) + .15)
                return C.arms(q, t, dict(w=w), dict(w=l, p=unit(C.rest[-1]["p"] + A(0, .35 * sn(a + 2.0), 0))), ride=.55)

            def feet(l, t):
                u = (t / T - l["phase"]) % 1; y0 = FEET[l["side"]] - YC; o = lambda z: (0, 0, z + y0)
                if u < duty: w = u / duty; return motion.roll(rig, l, o(-s / 2 + s * w), 24 * ease(w, .70, 1))
                w = (u - duty) / (1 - duty); k = ease(w, .10, .92); o1, p1 = motion.roll(rig, l, o(-s / 2 + s * (1 - k)), 24 * (1 - ease(w, 0, .35))); return o1 + [l["side"] * .12 * sn(pi * w), .62 * sn(pi * w) ** .8, 0], p1 - 8 * sn(pi * ease(w, .05, .8)) + 10 * sn(pi * ease(w, .6, 1.0))
            return bake(rig, "walk", T, np.linspace(0, T, 61), body, feet, True, guard="trunk", groundSpeed=round(s / (duty * T), 3), stridePerCycle=round(s / duty, 3), dutyFactor=duty, events=motion._steps(rig, T) + [dict(t=round(T * k, 2), name="Clang") for k in (.22, .72)])
        return unwind(motion.fit(make, rig, "walk"))

    def lead(keys):
        """Direction from the hand to the eye of the buoy while it flies: keys [(t, direction) ...]"""
        ts = [k[0] for k in keys]; D = [unit(A(*k[1])) for k in keys]

        def d(t): i = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2)); u = float(np.clip((t - ts[i]) / (ts[i + 1] - ts[i]), 0, 1)); x = turn_to(D[i], D[i + 1]); z, an = axis_angle(x); return np.array(axis_rot(z, np.degrees(an) * u), float) @ D[i]
        return d

    def drag_path(t0, t1, pts, tilt=13, hop=None, smooth=True, dock=False):
        """The buoy slides (or skips) over the floor along pts.  The first point is where it stands.  dock: it ends the way it stands in the first frame of the walk."""
        memo = {}

        def fn(t, h, start):
            if "f" not in memo or memo["s"] is not start:
                P = [A(start[0][0], start[0][1], 0)] + [A(x, y, 0) for x, y in pts + ([tuple(tow.home[0][:2])] if dock else [])]; L = np.r_[0, np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])]; memo["f"] = flight([(l / L[-1], q) for l, q in zip(L, P)]); memo["s"] = start; memo["R"] = start[1]
            u = float(ease(t, t0, t1)) if smooth else float(key(t, [(t0, 0), (t1, 1, "in")])[0]); xy = memo["f"](u); k = sn(pi * u); al = tilt * min(k * 2.2, 1) + (R_tilt(memo["R"]) * (1 - u) + R_tilt(tow.home[1]) * u) * (1 - min(k * 2.2, 1)); R = facing(xy, h, al); R = slerp(memo["R"], R, min((t - t0) / .35, 1)); R = slerp(R, tow.home[1], float(ease(u, .80, 1))) if dock else R; z = hop(t) if hop else 0; b = tow.down(xy, R); return A(b[0], b[1], b[2] + z), R
        return fn

    def R_tilt(R): return float(np.degrees(np.arccos(np.clip(R[2, 2], -1, 1))))

    def settle(b, R, t0, amp=11, wob=9.0):
        """Standing where it fell, rocking itself still."""
        th = R_tilt(R); yaw = np.degrees(np.arctan2(-R[0, 1], R[1, 1]))

        def fn(t, h, start): u = t - t0; a = abs(th + amp * np.exp(-2.4 * u) * cs(wob * u) - amp * np.exp(-3 * u) * (1 - min(u * 6, 1)) * 0); q = Rz(yaw) @ Rx(a); x = tow.down(b, q); return A(x[0], x[1], x[2] + .55 * abs(sn(11 * u)) * np.exp(-5.5 * u)), q
        return fn

    def home(t0, t1, pts): return drag_path(t0, t1, pts, 15, dock=True)

    def toll(rig):
        """He looks back, sinks into his knees, takes up the slack, and pulls the buoy over his head like a man ringing a church down.  Then he has to drag it all the way back."""
        lift, off, hit, stay, T = 2.05, 2.30, 3.18, 4.55, 7.6; E1 = A(.95, 6.75, 0); B1 = A(.80, 9.05, 0); Rl = Rz(180 - 4) @ Rx(7.0); Bl = tow.down(B1, Rl); El = Bl + Rl @ EYE; d = lead([(lift, (0, -.6, -.8)), (2.52, (.06, -.97, -.02)), (2.76, (.10, -.72, .70)), (2.92, (.06, -.02, 1.0)), (3.05, (-.05, .80, .60)), (3.18, (-.1, .97, -.25))]); full = float(np.linalg.norm(np.diff(np.array([r2b(rig.j[j]["pos"]) for j in rig.ropes[-1]["links"]] + [r2b(rig.j["Buoy"]["pos"])]), axis=0), axis=1).sum()) * .985; u0 = unit(A(0, 0, 1.9) - EYE); m = {}

        def fly(t, h, start):
            b0, r0 = start; e0 = b0 + r0 @ EYE
            if m.get("s") is not start:
                R = r0; ks = [(lift, r0)]
                for q in (2.52, 2.76): R = turn_to(R @ u0, d(q)) @ R; ks.append((q, R))
                m["R"] = orbit(ks + [(hit, Rl)]); m["s"] = start
            w = float(ease(t, lift, 2.50)); r = np.linalg.norm(e0 - h) * (1 - w) + full * w; e = h + turn_to(d(t), unit(unit(e0 - h) * (1 - w) + d(t) * w)) @ d(t) * r; z = float(key(t, [(3.0, 0), (hit, 1, "in")])[0]); e = e * (1 - z) + El * z; R = m["R"](t); return e - R @ EYE, R
        plan((lift, hit, fly), (hit, stay, settle(B1, Rl, hit)), (stay, 7.0, home(stay, 7.0, [(4.6, 8.4), (7.7, 4.4), (8.0, -1.2), (5.6, -6.2)])))

        def body(t):
            q = tracks(t, pos=[(0, (0, -.20, 0)), (.8, (.15, -.55, .25)), (1.6, (.25, -1.05, .45)), (lift, (.25, -1.10, .40)), (2.75, (.05, .05, .05)), (2.95, (0, .10, -.25)), (hit, (-.05, -1.00, -.95), "in"), (3.6, (0, -1.02, -.92)), (stay, (.05, -.85, -.6)), (5.6, (.30, -.55, .1)), (6.6, (.12, -.40, .15)), (T, (0, -.20, 0))],
                       rot=[(0, -2.5), (.8, (2, -10, 0)), (1.6, (-3, -20, -3)), (lift, (-4, -21, -3)), (2.75, (13, -4, 0)), (2.95, (8, 0, 0)), (hit, (-20, 5, 0), "in"), (3.6, (-20, 5, 0)), (stay, (-12, 0, 0)), (5.6, (3, -16, 5)), (6.6, (0, -9, 2)), (T, -2.5)],
                       Waist=[(0, -1.5), (.8, (5, -22, -3)), (1.6, (-10, -38, -6)), (lift, (-13, -40, -6)), (2.75, (34, -10, 0)), (2.95, (26, 4, 0)), (hit, (-26, 12, 3), "in"), (3.6, (-24, 12, 3)), (stay, (-12, 0, 0)), (5.6, (10, -36, 8)), (6.6, (4, -20, 3)), (T, -1.5)],
                       Neck=[(0, 4), (.6, (4, -44, 0)), (1.6, (6, -46, -4)), (lift, (8, -40, 0)), (2.75, (6, 0, 0)), (hit, (22, 2, 0)), (3.6, (18, 0, 0)), (stay, (10, 0, 0)), (5.0, (20, 24, 0)), (5.7, (22, 30, -2)), (6.6, (6, -10, 0)), (T, 4)])
            R = dict(w=[(0, RW), (.8, (2.75, -2.9, 5.6)), (1.6, (2.55, -3.6, 4.9)), (lift, (2.45, -3.7, 4.8)), (2.52, (3.1, -2.7, 8.2)), (2.76, (3.0, -.3, 12.2)), (2.92, (2.7, 1.9, 12.4)), (3.05, (2.2, 4.4, 10.0)), (hit, (1.7, 5.2, 6.4), "in"), (3.45, (2.3, 4.75, 5.75)), (stay, (2.5, 4.6, 5.95)), (5.2, (4.6, 3.3, 6.1)), (5.9, (4.9, .1, 6.1)), (6.5, (3.5, -2.3, 5.75)), (7.25, RW), (T, RW)],
                     e=[(0, C.rest[1]["e"]), (1.6, (.7, .1, .6)), (2.6, (1, .1, .1)), (hit, (.9, -.1, .4)), (stay, (.8, -.2, .5)), (5.9, (.3, -.5, .8)), (T, C.rest[1]["e"])], p=[(0, C.rest[1]["p"]), (lift, (-.1, -.9, -.4)), (2.52, (.1, -.8, .3)), (2.76, (.05, -.3, .95)), (2.95, (0, .5, .85)), (hit, (-.05, .8, -.6)), (stay, (0, .85, -.5)), (5.2, (.6, .6, -.4)), (5.9, (.85, -.1, -.45)), (6.6, (.3, -.8, -.45)), (T, C.rest[1]["p"])], n=[(0, C.rest[1]["n"]), (lift, C.rest[1]["n"]), (2.76, (0, .95, .3)), (2.95, (0, .85, -.5)), (hit, (0, -.6, -.8)), (stay, (0, -.5, -.85)), (5.9, (.2, .2, -.95)), (T, C.rest[1]["n"])])
            L = dict(w=[(0, LW), (.8, (-3.3, 3.6, 4.6)), (1.6, (-3.0, 4.6, 5.6)), (lift, (-3.0, 4.6, 5.7)), (2.75, (-4.0, 1.0, 9.0)), (hit, (-4.2, 2.2, 4.8), "in"), (3.6, (-4.2, 3.2, 3.6)), (stay, (-3.5, 3.5, 3.6)), (5.6, (-4.0, 2.0, 4.6)), (T, LW)], e=[(0, C.rest[-1]["e"]), (1.6, (-1, -.2, -.3)), (2.75, (-1, -.4, -.3)), (stay, (-1, -.3, .3)), (T, C.rest[-1]["e"])], p=[(0, C.rest[-1]["p"]), (1.6, (.1, .9, .3)), (2.75, (-.5, .2, .85)), (hit, (-.2, .5, -.8)), (stay, C.rest[-1]["p"]), (T, C.rest[-1]["p"])])
            return C.arms(q, t, R, L)
        A_, miss = bake(rig, "toll", T, ticks((0, lift, hit, stay, T), np.arange(0, lift, .12), np.arange(lift, 6.7, .04), np.arange(6.7, T, .08), fine=((5.16, 5.36), (6.02, 6.40))), body, still, guard="trunk", windUpEnds=lift, hitTime=hit, hitWindow=[hit - .06, hit + .16], events=[dict(t=0.0, name="WindUp"), dict(t=lift, name="Swing"), dict(t=hit, name="Slam"), dict(t=hit, name="Clang"), dict(t=stay, name="Release"), dict(t=T, name="Recovered")])
        if miss > .02: print("   note: toll: a leg is %.2f short" % miss)
        return motion.mark_hit(rig, unwind(A_), hit, ["Buoy"])

    def riptide(rig):
        """He turns his back into the chain and lets the buoy run: out to his right, round in front of him and past, skipping over the boards."""
        go, hit, end, stay, T = 1.95, 2.72, 3.10, 4.10, 7.0; hop = lambda t: 1.15 * abs(sn(pi * (t - go) / (end - go) * 2.0)) * ease(t, go + .1, go + .4); back = [(-1.4, 9.0), (3.4, 8.4), (7.0, 4.6), (7.6, 0.0), (5.2, -4.8)]; out = [(4.6, -6.6), (7.9, -2.0), (7.6, 3.6), (3.7, 8.6), (-1.6, 9.4), (-4.9, 7.6)]

        def sweep_(t, h, start): b, R = run(t, h, start); d = unit(np.append((b - A(0, .5, 0))[:2], 0)); k = sn(pi * np.clip((t - go) / (end - go), 0, 1)) * 24; z = np.cross(A(0, 0, 1), d); R = np.array(axis_rot(z, k), float) @ R; x = tow.down(b, R); return A(b[0], b[1], x[2] + hop(t)), R
        run = drag_path(go, end, out, 8, None, False); m = {}

        def rest(t, h, start):
            if m.get("s") is not start: m["s"] = start; m["f"] = settle(start[0], start[1], end, 9)
            return m["f"](t, h, start)
        plan((go, end, sweep_), (end, stay, rest), (stay, 6.45, home(stay, 6.45, back)))

        def body(t):
            q = tracks(t, pos=[(0, (0, -.20, 0)), (.9, (-.15, -.55, .2)), (1.6, (-.30, -.90, .35)), (go, (-.30, -.92, .35)), (2.35, (-.35, -.55, .1)), (hit, (-.10, -.60, -.10)), (end, (.30, -.75, -.25)), (3.5, (.32, -.80, -.25)), (stay, (.25, -.7, -.2)), (5.2, (-.10, -.5, .1)), (T, (0, -.20, 0))],
                       rot=[(0, -2.5), (.9, (3, -8, 2)), (1.6, (4, -16, 4)), (go, (4, -17, 4)), (2.35, (2, -6, 8)), (hit, (-6, 10, 6)), (end, (-8, 20, 0)), (3.5, (-8, 21, 0)), (stay, (-6, 16, 0)), (5.2, (0, -6, 5)), (T, -2.5)],
                       Waist=[(0, -1.5), (.9, (8, -24, 4)), (1.6, (4, -46, 8)), (go, (3, -48, 8)), (2.35, (12, -22, 14)), (hit, (2, 18, 10)), (end, (-8, 44, 0)), (3.5, (-9, 46, -2)), (stay, (-6, 38, 0)), (5.2, (8, -18, 10)), (6.2, (4, -18, 4)), (T, -1.5)],
                       Neck=[(0, 4), (.7, (4, -40, 0)), (1.5, (6, 30, 0)), (go, (6, 34, 0)), (hit, (6, -8, 0)), (end, (4, 0, 0)), (stay, (6, 4, 0)), (5.2, (12, -10, -4)), (T, 4)])
            R = dict(w=[(0, RW), (.9, (2.6, -2.9, 5.6)), (1.6, (1.9, -3.4, 5.4)), (go, (1.9, -3.5, 5.4)), (2.25, (4.6, -2.0, 6.0)), (2.50, (5.7, 1.0, 6.0)), (hit, (4.4, 4.0, 5.9)), (2.92, (1.8, 5.0, 6.0)), (end, (.1, 5.0, 5.9)), (3.5, (-.3, 4.8, 5.8)), (stay, (.0, 4.8, 5.9)), (4.8, (2.8, 4.3, 6.1)), (5.35, (4.9, 1.7, 6.2)), (5.9, (4.8, -1.0, 6.0)), (6.4, (3.1, -2.7, 5.9)), (T, RW)],
                     e=[(0, C.rest[1]["e"]), (go, (.8, 0, .5)), (2.5, (.1, -.6, .8)), (hit, (.7, -.4, .6)), (end, (.8, .3, .5)), (stay, (.8, .3, .5)), (5.35, (.2, -.5, .8)), (T, C.rest[1]["e"])], p=[(0, C.rest[1]["p"]), (go, (-.1, -.9, -.35)), (2.25, (.5, -.7, -.45)), (2.5, (.9, 0, -.4)), (hit, (.5, .75, -.4)), (end, (-.55, .7, -.45)), (stay, (-.5, .7, -.45)), (4.8, (.4, .8, -.4)), (5.35, (.9, .1, -.4)), (5.9, (.6, -.65, -.45)), (T, C.rest[1]["p"])], n=[(0, C.rest[1]["n"]), (go, C.rest[1]["n"]), (hit, (0, -.3, -.95)), (stay, (0, -.3, -.95)), (T, C.rest[1]["n"])])
            L = dict(w=[(0, LW), (.9, (-3.6, 3.4, 5.2)), (1.6, (-3.4, 3.9, 6.6)), (go, (-3.4, 3.9, 6.7)), (2.4, (-4.0, 1.0, 5.6)), (end, (-4.1, -1.2, 5.4)), (stay, (-4.0, -.8, 5.0)), (5.2, (-4.0, 1.9, 4.8)), (T, LW)], e=[(0, C.rest[-1]["e"]), (1.6, (-1, -.2, -.2)), (end, (-.9, .2, .6)), (stay, (-.9, .2, .6)), (T, C.rest[-1]["e"])], p=[(0, C.rest[-1]["p"]), (go, (.1, .8, .5)), (end, (-.4, -.5, -.7)), (stay, (-.4, -.5, -.7)), (T, C.rest[-1]["p"])])
            return C.arms(q, t, R, L)
        A_, miss = bake(rig, "riptide", T, ticks((0, go, hit, end, stay, T), np.arange(0, go, .12), np.arange(go, 6.6, .04), np.arange(6.6, T, .08)), body, still, guard="trunk", windUpEnds=go, hitTime=hit, hitWindow=[2.36, end], events=[dict(t=0.0, name="WindUp"), dict(t=go, name="Swing"), dict(t=2.33, name="Clang"), dict(t=hit, name="Clang"), dict(t=end, name="SwingEnd"), dict(t=T, name="Recovered")])
        if miss > .02: print("   note: riptide: a leg is %.2f short" % miss)
        return motion.mark_hit(rig, unwind(A_), hit, ["Buoy"], path=True)

    def stagger(rig):
        """The blow stands him upright.  His right hand stays low behind him, so the chain goes slack and the buoy only rocks and clangs where it stands; the lantern swings out from under the beard, and for two seconds nothing guards it."""
        T, a, b = 5.0, 1.45, 3.25; jolt = .16

        def rock(t, h, start):
            """Two tons do not jump: the jerk runs down the chain, the buoy tips on its keel, falls back and rings itself still."""
            u = t - jolt; k = ease(u, 0, .12); th, yaw = R_tilt(start[1]), np.degrees(np.arctan2(-start[1][0, 1], start[1][1, 1])); tip_ = 10 * np.exp(-1.15 * u) * sn(5.6 * u) * k; side = 6 * np.exp(-1.0 * u) * sn(4.1 * u) * k; q = Rz(yaw + 5 * np.exp(-1.3 * u) * sn(3.0 * u)) @ Ry(side) @ Rx(th - tip_); x = tow.down(start[0], q); return x, q
        plan((jolt, 4.7, rock))

        def body(t):
            br = ease(t, a, a + .3) * (1 - ease(t, b - .2, b + .1)); q = tracks(t, pos=[(0, (0, -.20, 0)), (.22, (0, -.05, .30)), (.60, (-.12, -.22, .75)), (1.05, (.12, -.32, .62)), (a, (0, -.36, .55)), (b, (0, -.36, .55)), (T, (0, -.20, 0))], rot=[(0, -2.5), (.22, (9, 5, 0)), (.60, (13, 8, 4)), (1.05, (8, -5, -4)), (a, (9, 0, 0)), (b, (9, 0, 0)), (T, -2.5)], Waist=[(0, -1.5), (.25, (24, 8, 0)), (.65, (36, 10, 7)), (1.10, (24, -9, -9)), (a, (28, -3, 2)), (b, (28, -3, 2)), (4.0, (6, 0, 0)), (T, -1.5)], Neck=[(0, 4), (.16, -10), (.50, (30, 14, 12)), (1.0, (-4, -14, -16)), (a, (-20, 6, 8)), (b, (-20, 6, 8)), (3.9, (8, 0, 0)), (T, 4)])
            q["Waist"] = q["Waist"] + [1.6 * sn(t * 4.4) * br, 0, 2.0 * sn(t * 2.9) * br]; q["Neck"] = q["Neck"] + [2.5 * sn(t * 4.4 - .8) * br, 0, 4 * sn(t * 2.9 - .7) * br]
            R = dict(w=[(0, RW), (.24, (2.85, -3.05, 6.0)), (.65, (3.30, -3.30, 6.0)), (1.1, (3.15, -3.15, 5.4)), (a, (3.10, -3.10, 5.15)), (b, (3.10, -3.10, 5.10)), (4.2, (2.80, -2.90, 5.55)), (T, RW)], e=[(0, C.rest[1]["e"]), (.65, (.95, .1, .3)), (b, (.95, .1, .3)), (T, C.rest[1]["e"])], p=[(0, C.rest[1]["p"]), (.65, (.10, -.80, -.45)), (a, (.10, -.72, -.65)), (b, (.10, -.72, -.65)), (T, C.rest[1]["p"])]); L = dict(w=[(0, LW), (.3, (-4.1, 2.6, 6.6)), (.65, (-4.6, .8, 8.2)), (1.1, (-4.4, 1.0, 5.6)), (a, (-4.0, .4, 4.3)), (b, (-4.0, .4, 4.3)), (4.1, (-3.6, 2.2, 4.4)), (T, LW)], e=[(0, C.rest[-1]["e"]), (.65, (-1, -.5, -.3)), (a, (-1, -.4, .2)), (T, C.rest[-1]["e"])], p=[(0, C.rest[-1]["p"]), (.65, (-.6, .2, .75)), (a, (-.15, .1, -1)), (b, (-.15, .1, -1)), (T, C.rest[-1]["p"])]); return C.arms(q, t, R, L)

        def feet(l, t):
            if l["side"] > 0: return np.zeros(3), 0, 0
            k = float(key(t, [(.25, 0), (.68, 1), (3.55, 1), (4.05, 0)])[0]); return A(-.15 * k, .42 * (bump(t, .25, .68) + bump(t, 3.55, 4.05)), 1.35 * k), 0, 8 * k
        A_, _ = bake(rig, "stagger", T, ticks((0, a, b, T), np.arange(0, 1.6, .06), np.arange(1.6, T, .10)), body, feet, guard="trunk", weakSpotOpen=[a, b], events=[dict(t=0.0, name="Hit"), dict(t=.35, name="Clang"), dict(t=a, name="WeakSpotOpen"), dict(t=b, name="WeakSpotClosing"), dict(t=T, name="Recovered")]); return unwind(A_)

    def death(rig):
        """He straightens up, turns to look at the thing he has pulled all this way, goes down on his knees and then on his face.  The buoy stands a moment longer, and falls."""
        T, f0, f1 = 6.4, 1.75, 3.05; D = DEATH; tip = lambda t: float(key(t, [(3.15, 0), (4.05, 1, "in"), (4.22, .94), (4.40, 1), (T, 1)])[0]); away = unit(A(.90, -.42, 0)); Rh = tow.home[1]; lie = turn_to(Rh[:, 2], away * sn(np.radians(106)) + A(0, 0, cs(np.radians(106)))) @ Rh; plan(fall=(3.15, lambda t, R: slerp(Rh, lie, tip(t))))

        def body(t):
            q = tracks(t, pos=[(0, (0, -.20, 0)), (.5, (.05, -.15, .35)), (1.2, (.10, -.30, .30)), (f0, (.05, -.40, .10)), (2.35, (.15, -1.60, .10)), (2.6, (.35, -1.75, -.10)), (f1, (D["x"], D["y"], D["f"]), "in"), (T, (D["x"], D["y"], D["f"]))], rot=[(0, -2.5), (.5, (10, -4, 0)), (1.2, (6, -14, -2)), (f0, (2, -6, 3)), (2.35, (-4, 0, 2)), (2.6, (-8, 0, 0)), (f1, D["rot"], "in"), (T, D["rot"])], Waist=[(0, -1.5), (.5, (28, -6, 2)), (1.2, (20, -34, -4)), (f0, (14, -10, 6)), (2.35, (4, 0, -4)), (2.6, (0, 0, -3)), (f1, D["waist"], "in"), (T, D["waist"])], Neck=[(0, 4), (.5, (22, -8, 0)), (1.2, (8, -48, -6)), (f0, (2, -20, 6)), (2.35, (-22, 0, 8)), (2.6, (-24, 0, 6)), (f1, (18, 8, 6), "in"), (T, (18, 10, 8))])
            R = dict(w=[(0, RW), (.5, (3.3, -2.0, 6.0)), (1.2, (3.4, -2.2, 5.4)), (f0, (3.3, -2.0, 4.9)), (2.35, (3.4, -2.1, 3.6)), (2.7, (3.6, -2.1, 2.6)), (f1, (4.0, -1.6, .85), "in"), (T, (4.0, -1.6, .82))], e=[(0, C.rest[1]["e"]), (f1, (.6, -.2, .9)), (T, (.6, -.2, .9))], p=[(0, C.rest[1]["p"]), (f0, (.2, -.4, -.9)), (2.7, (.1, -.8, -.55)), (f1, (.12, -1, -.06)), (T, (.12, -1, -.06))], n=[(0, C.rest[1]["n"]), (2.4, (0, -.2, -1)), (T, (0, 0, -1))]); L = dict(w=[(0, LW), (.5, (-4.0, 2.2, 5.6)), (1.2, (-3.7, 2.6, 5.2)), (f0, (-3.7, 2.6, 5.0)), (2.35, (-4.0, 2.6, 3.0)), (2.7, (-4.2, 4.4, 3.4)), (f1, (-4.2, 6.2, 1.35), "in"), (T, (-4.2, 6.2, 1.30))], e=[(0, C.rest[-1]["e"]), (f1, (-.7, -.2, .8)), (T, (-.7, -.2, .8))], p=[(0, C.rest[-1]["p"]), (2.7, (-.2, .8, -.4)), (f1, (-.1, 1, -.1)), (T, (-.1, 1, -.1))], n=[(0, C.rest[-1]["n"]), (2.4, (0, -.2, -1)), (T, (0, 0, -1))]); return C.arms(q, t, R, L)

        def feet(l, t): c = "R" if l["side"] > 0 else "L"; u = float(ease(t, f0 + .1, f1)); w = float(key(t, [(f0, 0), (f1, 1, "in")])[0]); o, p_ = motion.roll(rig, l, A(D["ox" + c], 0, D["oz" + c]) * u, D["heel" + c] * w); return o, p_, D["yaw" + c] * u, D["sw" + c] * u
        A_, _ = bake(rig, "death", T, ticks((0, f0, f1, T), np.arange(0, 1.6, .10), np.arange(1.6, 4.6, .06), np.arange(4.6, T, .15)), body, feet, guard="trunk", down=lambda t: float(ease(t, 2.6, f1)), holds=True, legsGiveWay=f0, events=[dict(t=f0, name="KneesDown"), dict(t=f1, name="BodyDown"), dict(t=4.05, name="Clang"), dict(t=4.3, name="FadeGlow"), dict(t=T, name="End")]); return unwind(A_)
    return dict(walk=walk, slam=None, sweep=None, toll=toll, riptide=riptide, stagger=stagger, death=death)
