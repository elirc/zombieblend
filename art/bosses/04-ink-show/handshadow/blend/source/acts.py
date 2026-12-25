"""How Handshadow moves.  It wades: the lamp stays level while the thin legs reach out, and the hands stay up over it, busy with their cut-outs.  Attacks: swat (the right hand comes down flat),
jaws (both hands close into the head of a wolf, the oldest hand shadow there is, and bite) and parade (the left hand sweeps the cut-outs low across the front).
Places are in Blender axes (x to its right, y forward, z up), angles as in the kit."""
from kit import *
from paperlib import *
import motion

G_ = {}
SIDES = ((1, "Right"), (-1, "Left"))
FAN = dict(Index=-1.0, Middle=-.25, Ring=.5, Pinky=1.15, Thumb=-.9)
MUST = 0


def setup(rig, g):
    G_.update(g); b = g["boards"]; G_["norm"] = {n: b[n].N for n in g["HOLD"]}; G_["rest"] = {n: unit(q[3] - q[2]) for n, q in g["HOLD"].items()}; rig.chain = {"cut-outs": dict(joints=[n for n in rig.order if any(k in n for k in ("Horse", "Raven", "Wolf", "Moth"))])}


def turn(axis, deg): return np.array(axis_rot(b2r(unit(np.asarray(axis, float))), deg), float)


def slerp(A0, A1, k):
    if k <= 0: return A0
    D = A0.T @ A1; an = np.arccos(np.clip((np.trace(D) - 1) / 2, -1, 1))
    if an < 1e-5: return A1
    ax = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]); return A0 @ np.array(axis_rot(unit(ax) if np.linalg.norm(ax) > 1e-6 else np.array([0, 1.0, 0]), np.degrees(an) * k), float)


one = lambda t, x: float(key(t, x)[0]) if isinstance(x, list) else float(x(t)) if callable(x) else float(x)
vec = lambda t, x: np.asarray(key(t, x) if isinstance(x, list) else x(t) if callable(x) else x, float)


class Play:
    def __init__(self, rig): self.rig = rig; self.R = {s: Reach(rig, s, G_["UP"] * [s, 1, 1], G_["NR"] * [s, 1, 1]) for s, _ in SIDES}; self.far = 0.0; self.par = "UpperTorso"

    def pose(self, t, body, R, L, lids=(0, 0), beat=lambda t: (0, 0, 0, 0), sink=None):
        """body: channels.  R, L: dict(w wrist, e elbow side, p where the fingers point, n where the palm looks, ride 1 = moves with the chest,
        curl (all fingers, or four numbers), fan, thumb, ripple (size, speed, phase), hold = {puppet: (weight 0..1, direction of the stick, where the cut-out looks)} in the world).
        beat(t) -> raven's wing, wolf's jaw, moth's wings, sway of all sticks."""
        q = tracks(t, **body); v3 = lambda k: np.asarray(q.get(k, np.zeros(3)), float)
        if sink and sink(t) > 0: q["pos"] = v3("pos") - [0, motion._low(self.rig, self.rig.solve({"Waist": v3("Waist")}, (v3("pos"), v3("rot"))), motion.trunk(self.rig)) * float(sink(t)), 0]      # the trunk comes down here, so that the hands know where their shoulders are
        W = self.rig.solve({"Waist": v3("Waist")}, (v3("pos"), v3("rot")))[self.par]; bw, bj, bm, sw = beat(t)
        for (s, n), k in zip(SIDES, (R, L)):
            m = one(t, k.get("ride", 1.0)); a = []
            for c in "wepn": x = b2r(vec(t, k[c])); y = (W @ np.append(x, 1))[:3] if c == "w" else W[:3, :3] @ x; a.append(x * (1 - m) + y * m)
            r = self.R[s](W, *a); q.update(r); S = (W @ np.append(b2r(self.rig.at(n + "UpperArm")), 1))[:3]; self.far = max(self.far, float(np.linalg.norm(a[0] - S) - np.linalg.norm(self.R[s].u0) - np.linalg.norm(self.R[s].l0)))
            H = W[:3, :3] @ euler(r[n + "UpperArm"]) @ euler(r[n + "LowerArm"]) @ euler(r[n + "Hand"]); cu = k.get("curl", 0); cu = [one(t, c) for c in cu] if isinstance(cu, tuple) else [one(t, cu)] * 4; fan = one(t, k.get("fan", 0)); rp = k.get("ripple", (0, 0, 0)); mir = lambda ax: np.asarray(ax) * [1, s, s]; FR = {}
            for i, d in enumerate(("Index", "Middle", "Ring", "Pinky", "Thumb")):
                ax = G_["finger"](d)[6]; c = cu[i] if i < 4 else one(t, k.get("thumb", 0)); c += rp[0] * sn(rp[1] * t + rp[2] - i * .75) * (1 if i < 4 else .5); up = np.cross(G_["UP"], G_["SD"]); A1 = turn(mir(up), FAN[d] * fan) @ turn(mir(ax), c * .75); A2 = turn(mir(ax), c * .9 + max(c, 0) * .15); q[n + d + "1"], q[n + d + "2"] = to_euler(A1), to_euler(A2); FR[d] = H @ A1 @ A2
            for j, (pn, (d, sd, *_)) in enumerate(G_["HOLD"].items()):
                if sd != s: continue
                r0, n0 = b2r(G_["rest"][pn]), b2r(G_["norm"][pn]); G = H @ turn(A(1, 0, 0), sw * sn(1.0 + 1.9 * j)) @ turn(A(0, 1, 0), sw * cs(2.3 * j))
                if pn in k.get("hold", {}):
                    kw, dr, fc = k["hold"][pn]; kw = one(t, kw)
                    if kw > 0: G = slerp(G, Reach._frame(b2r(vec(t, dr)), b2r(vec(t, fc))) @ Reach._frame(r0, n0).T, kw)
                q[pn] = to_euler(FR[d].T @ G)
        b = G_["boards"]; q["RightRavenWing"] = to_euler(turn(b["RightRaven"].N, bw)); q["LeftWolfJaw"] = to_euler(turn(b["LeftWolf"].N, bj)); q["LeftMothWingOut"] = to_euler(turn(b["LeftMoth"].V, bm)); q["LeftMothWingIn"] = to_euler(turn(b["LeftMoth"].V, -bm)); q["TopLid"] = (one(t, lids[0]), 0, 0); q["LowLid"] = (one(t, lids[1]), 0, 0); return q

    def done(self, name, miss):
        if miss > .02: print("   note: %s: a leg is %.2f short" % (name, miss))
        if self.far > .02: print("   note: %s: an arm is %.2f short" % (name, self.far))


# hands up over the lamp
HR = dict(w=A(2.40, -.20, 9.20), e=A(.7, -.6, -.6), p=A(.05, .04, 1), n=A(-.10, 1, -.04))
HL = {k: x * [-1, 1, 1] for k, x in HR.items()}
flutter = lambda k=1.0: (lambda t: (16 * k * sn(4.2 * t), -9 * k * (1 + sn(3.1 * t)), 22 * k * sn(5.0 * t), 3.0 * k * sn(2.1 * t)))
BLINK = lambda *ts: (lambda t: sum(-24 * bump(t, a - .11, a + .13) for a in ts), lambda t: sum(26 * bump(t, a - .11, a + .13) for a in ts))


def finish(rig, A_, *keep, tol=.05): return thin(rig, centre(unwind(A_), rig.order), tol=tol, keep=keep, chain=.09)


def make_clips(rig): f = lambda fn: lambda r: fn(Play(r), r); return dict(walk=f(walk), swat=f(swat), jaws=f(jaws), parade=f(parade), stagger=f(stagger), death=f(death), slam=None, sweep=None)


def step_(side, off, t0, t1, t2, t3, lift=.7):
    def feet(l, t):
        if l["side"] != side: return (0, 0, 0), 0
        k = float(ease(t, t0, t1) - ease(t, t2, t3)); w = lambda a, b: bump(t, a + .04 * (b - a), b - .04 * (b - a)); return b2r(np.asarray(off, float) * k) + [0, lift * (bump(t, t0, t1) + bump(t, t2, t3)), 0], -16 * w(t0, t1) - 16 * w(t2, t3)
    return feet


def walk(S, rig):
    """Wading: the foot is drawn up out of the water, held for a moment, and put down far ahead with the toes first."""
    T, sw0, duty = 3.8, 3.0, .62; w1 = 2 * pi / T

    def make(sink, rc):
        sw = sw0 * rc

        def body(t):
            a = w1 * t; side = sn(a - .30); two = cs(2 * (a - .5)); bob = -.10 - sink - .14 * two
            q = dict(pos=[(0, (-.30 * side, bob, -.08 * sn(2 * a)))], rot=[(0, (-2 - 2.0 * cs(2 * a - .8), 6 * cs(a), 3.0 * side))], Waist=[(0, (1 + 2.5 * cs(2 * a - 1.4), -11 * cs(a - .2), -4.5 * side))], Neck=[(0, (2 + 4.5 * sn(2 * a - .5), 9 * cs(a - .5), 3.5 * sn(a - .6)))])
            up = lambda ph: A(.12 * cs(a - ph), .30 * sn(a - ph), .34 * sn(a - ph) + .10 * sn(2 * a - ph))
            R = dict(HR, w=HR["w"] + up(.4), p=HR["p"] + A(.10 * sn(a - .9), .16 * sn(a - .2), 0), n=HR["n"] + A(.18 * cs(a), 0, 0), curl=lambda t: 2 + 3 * sn(a), fan=lambda t: 3 * cs(a), ripple=(8, 2 * w1, 0)); L = dict(HL, w=HL["w"] + up(.4 + pi) * [-1, 1, 1], p=HL["p"] + A(-.10 * sn(a - .9 + pi), .16 * sn(a - .2 + pi), 0), n=HL["n"] + A(-.18 * cs(a + pi), 0, 0), curl=lambda t: 2 - 3 * sn(a), fan=lambda t: -3 * cs(a), ripple=(8, 2 * w1, 1.6))
            return S.pose(t, q, R, L, BLINK(1.3), lambda t: (20 * sn(3 * a), -10 * (1 + sn(2 * a)), 26 * sn(3 * a + 1), 4 * sn(a)))

        def feet(l, t):
            u = (t / T - l["phase"]) % 1; z0 = -sw / 2 - .20; x = l["side"] * -.10
            if u < duty: w = u / duty; return motion.roll(rig, l, (x, 0, z0 + sw * w), 32 * ease(w, .74, 1.0))
            w = (u - duty) / (1 - duty); k = float(key(w, [(0, 0), (.40, .48), (.60, .66), (1, 1)])[0]); o, p = motion.roll(rig, l, (x + l["side"] * .12 * sn(pi * w), 0, z0 + sw * (1 - k)), 32 * (1 - ease(w, 0, .30)))
            return o + [0, 1.70 * float(key(w, [(0, 0), (.42, 1), (.62, .90), (1, 0)])[0]), 0], p - 30 * float(key(w, [(0, 0), (.40, 1), (.66, .7), (.96, 0), (1, 0)])[0])
        return bake(rig, "walk", T, dense(T, step=.04), body, feet, True, guard="trunk", groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
    return finish(rig, motion.fit(make, rig, "walk"))


def swat(S, rig):
    """The right hand climbs, opens, hangs there with the lamp squinting past it, and comes down flat like somebody killing a fly."""
    up, hit, stay, T = 1.95, 2.32, 3.30, 5.6
    R = dict(w=[(0, HR["w"]), (.8, (3.3, -.5, 10.2)), (up, (2.7, -1.5, 11.6)), (2.12, (2.4, 1.5, 11.2)), (hit, (1.2, 4.35, .86), "in"), (stay, (1.2, 4.35, .86)), (4.1, (2.8, 2.4, 5.6)), (T, HR["w"])], e=[(0, HR["e"]), (up, (.9, -.5, .1)), (hit, (.9, -.2, .5)), (stay, (.9, -.2, .5)), (T, HR["e"])],
             p=[(0, HR["p"]), (.8, (.15, -.1, 1)), (up, (.05, -.75, .75)), (2.12, (0, .2, 1)), (hit, (-.10, 1, 0), "in"), (stay, (-.10, 1, 0)), (4.1, (.2, .7, .7)), (T, HR["p"])], n=[(0, HR["n"]), (up, (-.1, .75, .75)), (2.12, (0, 1, -.1)), (hit, (0, 0, -1), "in"), (stay, (0, 0, -1)), (4.1, (-.2, .7, -.6)), (T, HR["n"])], ride=[(0, 1), (up, 1), (hit, 0, "in"), (stay, 0), (4.3, .6), (T, 1)],
             curl=[(0, 0), (.8, 10), (up, -22), (2.12, -14), (hit, -24, "in"), (hit + .12, -30), (stay, -28), (4.1, 14), (T, 0)], fan=[(0, 0), (up, 13), (hit, 12), (stay, 8), (T, 0)], thumb=[(0, 0), (up, -20), (hit, -30), (stay, -28), (T, 0)],
             hold=dict(RightHorse=([(0, 0), (.25, 0), (1.35, 1), (3.5, 1), (4.7, 0)], [(0, (.5, .7, -.4)), (up, (.55, -.45, .70)), (hit, (-.15, .25, 1)), (stay, (-.2, .3, 1)), (4.2, (.3, .9, .3)), (T, (.2, .6, -.7))], [(0, (-.3, .8, .3)), (up, (.2, 1, .2)), (T, (-.3, .9, .3))]), RightRaven=([(0, 0), (.25, 0), (1.35, 1), (3.5, 1), (4.7, 0)], [(0, (.6, .8, -.2)), (up, (.85, -.10, .60)), (hit, (.72, .1, .72)), (stay, (.72, .15, .70)), (T, (.2, .9, -.3))], [(0, (.4, .9, 0)), (up, (.5, .85, 0)), (T, (.2, 1, 0))])))
    L = dict(HL, w=[(0, HL["w"]), (.9, (-2.9, .8, 8.6)), (up, (-3.0, 1.0, 8.4)), (hit, (-3.3, -1.0, 9.3)), (stay, (-3.3, -.9, 9.2)), (T, HL["w"])], p=[(0, HL["p"]), (up, (-.25, .25, 1)), (hit, (-.5, -.1, 1)), (stay, (-.5, -.1, 1)), (T, HL["p"])], curl=[(0, 0), (up, 16), (hit, -8), (stay, 0), (T, 0)], fan=[(0, 0), (hit, 9), (T, 0)], ripple=(5, 2.6, 0))
    B = dict(pos=[(0, (0, -.10, 0)), (.8, (-.10, -.05, .20)), (up, (-.15, .02, .50)), (hit, (.10, -1.75, -.75), "in"), (stay, (.10, -1.70, -.75)), (4.3, (0, -.45, -.1)), (T, (0, -.10, 0))], rot=[(0, -2), (.8, (3, -6, 0)), (up, (9, -13, -3)), (hit, (-30, 10, 3), "in"), (stay, (-29, 10, 3)), (4.3, (-6, 2, 0)), (T, -2)], Waist=[(0, 1), (up, (13, -17, -4)), (hit, (-34, 14, 6), "in"), (stay, (-32, 13, 6)), (4.3, (-4, 2, 0)), (T, 1)], Neck=[(0, 2), (.8, (18, -20, 0)), (1.5, (6, 6, 0)), (up, (-12, 26, 0)), (hit, (42, -14, 0)), (stay, (38, -14, 0)), (T, 2)])
    top = [(0, 0), (.9, 14), (1.5, -13), (up, -16), (hit, 10), (stay, 6), (T, 0)]; low = [(0, 0), (.9, -8), (1.5, 16), (up, 18), (hit, -10), (T, 0)]
    A_, miss = bake(rig, "swat", T, dense(T, (up, hit, stay)), lambda t: S.pose(t, B, R, L, (top, low), flutter()), step_(1, (.25, 1.55, 0), up - .55, up + .22, 3.7, 4.5), guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[hit - .06, hit + .16], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=stay, name="Release"), dict(t=T, name="Recovered")])
    S.done("swat", miss); return motion.mark_hit(rig, finish(rig, A_, up, hit), hit, ["RightHand"] + ["Right%s%d" % (d, i) for d in ("Index", "Middle", "Ring", "Pinky") for i in (1, 2)])


def jaws(S, rig):
    """Both hands come down in front of the lamp and lay themselves together: a muzzle, an ear, teeth.  The shadow wolf opens its mouth, and snaps."""
    up, hit, stay, T = 2.35, 2.66, 3.45, 5.9
    R = dict(w=[(0, HR["w"]), (.7, (4.0, .2, 9.4)), (1.45, (.75, 2.0, 7.9)), (up, (.55, 1.55, 8.35)), (hit, (.35, 4.15, 4.10), "in"), (stay, (.35, 4.1, 4.05)), (4.3, (2.6, 2.4, 6.8)), (T, HR["w"])], e=[(0, HR["e"]), (1.45, (1, -.3, .25)), (up, (1, -.3, .35)), (hit, (1, -.1, .6)), (stay, (1, -.1, .6)), (T, HR["e"])],
             p=[(0, HR["p"]), (.7, (.5, .3, .9)), (1.45, (-.10, 1, .25)), (up, (-.10, .86, .62)), (hit, (-.08, 1, -.30), "in"), (stay, (-.08, 1, -.30)), (4.3, (.2, .7, .7)), (T, HR["p"])], n=[(0, HR["n"]), (.7, (-.25, .97, -.05)), (1.45, (0, .1, -1)), (up, (0, .5, -1)), (hit, (0, -.25, -1)), (stay, (0, -.25, -1)), (4.3, (-.3, .8, -.5)), (T, HR["n"])], ride=[(0, 1), (up, 1), (hit, 0, "in"), (stay, 0), (4.4, .7), (T, 1)],
             curl=[(0, 0), (.7, -12), (1.45, 12), (up, 24), (hit, 44, "in"), (stay, 46), (4.3, 6), (T, 0)], fan=[(0, 0), (.7, 12), (1.45, -2), (stay, -2), (T, 0)], thumb=[(0, 0), (1.45, -28), (stay, -28), (T, 0)],
             hold=dict(RightHorse=([(0, 0), (.42, 1), (3.7, 1), (4.9, 0)], [(0, (.12, .45, -.88)), (.5, (.0, .52, -.85)), (.9, (.85, .55, -.1)), (1.3, (.62, -.30, .72)), (up, (.55, -.55, .75)), (hit, (.40, -.25, .9)), (stay, (.45, -.25, .9)), (T, (.2, .6, -.7))], [(0, (-.2, .9, .2)), (up, (.1, 1, .5)), (T, (-.3, .9, .3))]), RightRaven=([(0, 0), (.2, 0), (1.25, 1), (3.7, 1), (4.9, 0)], [(0, (.6, .8, -.2)), (1.3, (.95, -.1, .45)), (up, (.95, -.25, .45)), (hit, (.92, -.1, .5)), (stay, (.92, -.1, .5)), (T, (.2, .9, -.3))], [(0, (.4, .9, 0)), (up, (.3, 1, 0)), (T, (.2, 1, 0))])))
    L = dict(w=[(0, HL["w"]), (.7, (-4.0, .2, 9.2)), (1.45, (-.75, 2.0, 6.5)), (up, (-.55, 1.6, 6.0)), (hit, (-.35, 3.95, 2.70), "in"), (stay, (-.35, 3.9, 2.70)), (4.3, (-2.6, 2.4, 6.4)), (T, HL["w"])], e=[(0, HL["e"]), (1.45, (-1, -.3, -.45)), (up, (-1, -.2, -.45)), (hit, (-1, -.2, .2)), (stay, (-1, -.2, .2)), (T, HL["e"])],
             p=[(0, HL["p"]), (.7, (-.5, .3, .9)), (1.45, (.10, 1, -.10)), (up, (.10, .90, -.50)), (hit, (.08, 1, .06), "in"), (stay, (.08, 1, .06)), (4.3, (-.2, .7, .7)), (T, HL["p"])], n=[(0, HL["n"]), (.7, (.25, .97, -.05)), (1.45, (0, -.1, 1)), (up, (0, .5, 1)), (hit, (0, -.1, 1)), (stay, (0, -.1, 1)), (4.3, (.3, .8, .4)), (T, HL["n"])], ride=[(0, 1), (up, 1), (hit, 0, "in"), (stay, 0), (4.4, .7), (T, 1)],
             curl=[(0, 0), (.7, -12), (1.45, 10), (up, 20), (hit, 42, "in"), (stay, 44), (4.3, 6), (T, 0)], fan=[(0, 0), (.7, 12), (1.45, -2), (stay, -2), (T, 0)], thumb=[(0, 0), (1.45, 24), (stay, 20), (T, 0)],
             hold=dict(LeftWolf=([(0, 0), (.2, 0), (1.25, 1), (3.7, 1), (4.9, 0)], [(0, (-.6, .7, -.3)), (1.3, (-1, .0, .05)), (up, (-.98, -.1, .12)), (hit, (-.95, .1, .28)), (stay, (-.95, .1, .28)), (T, (-.2, .6, -.7))], [(0, (.2, .9, .2)), (up, (0, 1, .1)), (T, (.3, .9, .3))]), LeftMoth=([(0, 0), (.2, 0), (1.25, 1), (3.7, 1), (4.9, 0)], [(0, (-.6, .8, -.2)), (1.3, (-.9, -.35, .2)), (up, (-.9, -.35, .25)), (hit, (-.85, -.3, .40)), (stay, (-.85, -.3, .40)), (T, (-.2, .9, -.3))], [(0, (-.3, .9, 0)), (up, (-.2, 1, 0)), (T, (-.2, 1, 0))])))
    B = dict(pos=[(0, (0, -.10, 0)), (.7, (0, .02, .10)), (1.45, (0, -.25, .30)), (up, (0, -.35, .70)), (hit, (0, -1.25, -1.05), "in"), (stay, (0, -1.2, -1.0)), (4.4, (0, -.4, -.2)), (T, (0, -.10, 0))], rot=[(0, -2), (.7, 4), (1.45, 4), (up, 11), (hit, -26, "in"), (stay, -25), (4.4, -6), (T, -2)], Waist=[(0, 1), (.7, 9), (1.45, -2), (up, 13), (hit, -22, "in"), (stay, -20), (T, 1)], Neck=[(0, 2), (.7, (12, 0, 0)), (1.45, (-20, 0, 0)), (up, (-10, 0, 0)), (hit, (24, 0, 0)), (stay, (22, 0, 0)), (T, 2)])

    def feet(l, t):
        r = l["side"] > 0; t0, t1, D, t2, t3 = (1.7, 2.30, -.95, 3.9, 4.6) if r else (up - .05, hit + .02, 1.75, 4.3, 5.1); k = float(ease(t, t0, t1) - ease(t, t2, t3)); w = lambda a, b: bump(t, a + .04 * (b - a), b - .04 * (b - a)); return np.array([0, .5 * (bump(t, t0, t1) + bump(t, t2, t3)), -D * k]), -13 * w(t0, t1) - 13 * w(t2, t3)
    shake = lambda t: 5 * sn(t * 21) * float(ease(t, hit + .06, hit + .16) * (1 - ease(t, stay - .15, stay + .1)))
    A_, miss = bake(rig, "jaws", T, dense(T, (up, hit, stay)), lambda t: S.pose(t, B, R, L, ([(0, 0), (.7, 20), (1.6, -8), (up, 18), (hit, -20), (stay, -16), (T, 0)], [(0, 0), (.7, -14), (up, -10), (hit, 20), (stay, 16), (T, 0)]), flutter()) | {"Neck": np.asarray(tracks(t, Neck=B["Neck"])["Neck"], float) + [0, shake(t), 0]}, feet, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[hit - .06, hit + .14], events=[dict(t=0.0, name="WindUp"), dict(t=1.45, name="ShadowWolf"), dict(t=up, name="Swing"), dict(t=hit, name="Bite"), dict(t=stay, name="Release"), dict(t=T, name="Recovered")])
    S.done("jaws", miss); return motion.mark_hit(rig, finish(rig, A_, up, hit), hit, [s + d + "%d" % i for s in ("Right", "Left") for d in ("Index", "Middle", "Ring", "Pinky") for i in (1, 2)])


def parade(S, rig):
    """The left hand leans far out to its side and then drives the wolf and the moth through the front row, low and all the way across."""
    up, hit, end, T = 2.10, 2.62, 3.10, 6.0
    L = dict(w=[(0, HL["w"]), (.9, (-4.2, -.3, 8.2)), (up, (-4.9, -1.5, 5.6)), (2.34, (-4.9, 1.1, 4.3)), (hit, (-2.0, 4.5, 4.0)), (2.84, (.7, 4.6, 4.2)), (end, (2.6, 3.5, 4.7)), (3.7, (2.7, 3.3, 5.2)), (4.8, (-1.4, 2.6, 8.2)), (T, HL["w"])], e=[(0, HL["e"]), (up, (-.6, -.7, .3)), (hit, (-.8, .1, .6)), (end, (-.4, .5, .7)), (3.7, (-.4, .5, .6)), (T, HL["e"])],
             p=[(0, HL["p"]), (.9, (-.7, 0, .75)), (up, (-.85, -.55, -.05)), (2.34, (-.96, .30, -.16)), (hit, (-.35, .94, -.20)), (2.84, (.40, .92, -.18)), (end, (.85, .52, -.05)), (3.7, (.85, .50, .10)), (4.8, (-.1, .6, .8)), (T, HL["p"])], n=[(0, HL["n"]), (.9, (.4, .9, .2)), (up, (-.45, .88, .1)), (2.34, (.25, .95, .05)), (hit, (.94, .35, 0)), (end, (.5, -.85, 0)), (3.7, (.5, -.85, 0)), (4.8, (.6, .7, -.3)), (T, HL["n"])], ride=[(0, 1), (up, .5), (2.34, 0), (end, 0), (3.7, 0), (4.8, .8), (T, 1)],
             curl=[(0, 0), (up, -10), (hit, 4), (end, 16), (T, 0)], fan=[(0, 0), (up, 8), (hit, 9), (end, 4), (T, 0)], thumb=[(0, 0), (up, -10), (T, 0)],
             hold=dict(LeftWolf=([(0, 0), (.3, 0), (1.5, 1), (3.7, 1), (5.0, 0)], heading([(0, (-.3, .6, -.7)), (1.2, (-.9, .3, .15)), (up, (-.80, -.55, .10)), (2.34, (-.97, .20, -.10)), (hit, (-.45, .88, -.14)), (2.84, (.30, .94, -.14)), (end, (.82, .55, .0)), (3.7, (.80, .55, .15)), (4.6, (.0, .9, .1)), (T, (-.2, .6, -.7))]), [(0, (.3, .9, .3)), (1.3, (.2, .3, 1)), (3.7, (.2, .3, 1)), (T, (.3, .9, .3))]),
                       LeftMoth=([(0, 0), (.3, 0), (1.5, 1), (3.7, 1), (5.0, 0)], heading([(0, (-.3, .8, -.4)), (1.2, (-.8, .1, .55)), (up, (-.60, -.65, .45)), (2.34, (-.90, .05, .42)), (hit, (-.60, .72, .34)), (2.84, (.10, .94, .34)), (end, (.72, .62, .35)), (3.7, (.7, .62, .45)), (4.6, (.0, .95, .2)), (T, (-.2, .9, -.3))]), [(0, (-.3, .9, 0)), (1.3, (-.4, .9, .2)), (hit, (.2, 1, .3)), (end, (.9, .4, .3)), (3.7, (.9, .4, .2)), (T, (-.3, .9, 0))])))
    R = dict(HR, w=[(0, HR["w"]), (up, (2.0, 1.0, 9.4)), (hit, (3.4, -1.0, 9.2)), (end, (3.5, -1.3, 8.9)), (3.7, (3.5, -1.2, 8.9)), (T, HR["w"])], p=[(0, HR["p"]), (up, (-.2, .3, 1)), (end, (.5, -.3, .9)), (3.7, (.5, -.3, .9)), (T, HR["p"])], curl=[(0, 0), (up, 18), (end, -8), (T, 0)], fan=[(0, 0), (end, 10), (T, 0)], ripple=(5, 2.4, 0))
    B = dict(pos=[(0, (0, -.10, 0)), (.9, (-.25, -.20, .10)), (up, (-.50, -.75, .25)), (hit, (0, -1.35, -.35)), (end, (.40, -1.05, -.35)), (3.7, (.38, -1.0, -.3)), (4.9, (0, -.35, 0)), (T, (0, -.10, 0))], rot=[(0, -2), (.9, (0, 12, 4)), (up, (-6, 26, 9)), (hit, (-14, 0, 2)), (end, (-9, -20, -4)), (3.7, (-8, -19, -4)), (T, -2)], Waist=[(0, 1), (up, (-4, 34, 10)), (hit, (-20, -4, 2)), (end, (-13, -34, -5)), (3.7, (-11, -32, -5)), (4.9, (0, -4, 0)), (T, 1)], Neck=[(0, 2), (.9, (4, -18, 0)), (up, (8, -46, -6)), (hit, (18, 4, 0)), (end, (12, 36, 0)), (3.7, (12, 32, 0)), (T, 2)])
    A_, miss = bake(rig, "parade", T, dense(T, (up, hit, end)), lambda t: S.pose(t, B, R, L, ([(0, 0), (up, -12), (hit, 8), (T, 0)], [(0, 0), (up, 12), (hit, -8), (T, 0)]), lambda t: (18 * sn(4 * t), [(-10 * (1 + sn(3 * t)))][0] - 18 * float(bump(t, up, end)), 24 * sn(6 * t), 3 * sn(2 * t))), step_(1, (.55, .85, 0), 1.0, 1.7, 4.2, 5.0), guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[2.34, end], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=end, name="SwingEnd"), dict(t=T, name="Recovered")])
    S.done("parade", miss); return motion.mark_hit(rig, finish(rig, A_, up, hit), hit, ["LeftHand", "LeftWolf", "LeftMoth"], path=True)


def stagger(S, rig):
    """The shutters fly open and the bare lamp stares out.  The hands forget to stay up and hang from the arms like wet washing until it can pull itself together."""
    a, b, T = .85, 3.30, 5.2; q_ = lambda s: (lambda x, y, z: A(s * x, y, z))
    def arm(s):
        m = q_(s); H = HR if s > 0 else HL; d = .10 if s > 0 else 0
        return dict(w=[(0, H["w"]), (.22, m(3.2, .6, 10.2)), (.75 + d, m(3.9, -.4, 8.6)), (1.35 + d, m(3.75, .8, 5.6)), (1.6 + d, m(3.7, .7, 5.95)), (2.7, m(3.7, .8, 5.75)), (3.35, m(2.0, 2.4, 7.6)), (3.8, m(1.55, 2.1, 8.0)), (T, H["w"])], e=[(0, H["e"]), (.75, m(.9, -.4, .2)), (1.35, m(.8, -.5, .35)), (2.7, m(.8, -.5, .35)), (3.6, m(1, -.2, -.3)), (T, H["e"])],
                    p=[(0, H["p"]), (.22, m(.3, .2, 1)), (.75 + d, m(.8, .3, .6)), (1.35 + d, m(.45, .35, -.85)), (1.65 + d, m(.55, .40, -.72)), (2.7, m(.50, .35, -.78)), (3.35, m(-.3, .5, .8)), (3.8, m(-.35, .2, .95)), (T, H["p"])], n=[(0, H["n"]), (.75, m(-.4, .8, -.5)), (1.35, m(-.6, .7, 0)), (2.7, m(-.6, .7, 0)), (3.35, m(-.5, -.8, .2)), (3.8, m(-.5, -.9, .1)), (T, H["n"])],
                    curl=[(0, 0), (.22, -24), (.8, 14), (1.5, 26), (2.7, 22), (3.4, -8), (3.8, 16), (T, 0)], fan=[(0, 0), (.22, 14), (1.5, -4), (2.7, -2), (3.4, 8), (T, 0)], thumb=[(0, 0), (.22, -16), (1.5, 14), (T, 0)], ripple=(4, 3.0, s))
    dirs = lambda s, z0, y: [(0, (s * .3, .6, -.6)), (.8, (s * .65, .7, .3)), (1.5, (s * .60, y + .30, z0 - .10)), (2.7, (s * .60, y + .30, z0 - .07)), (3.6, (s * .75, .5, .3)), (T, (s * .2, .7, -.6))]; k_ = [(0, 0), (.1, 0), (.8, 1), (3.3, 1), (4.6, 0)]
    R, L = arm(1), arm(-1); R["hold"] = dict(RightHorse=(k_, dirs(1, .05, .45), (.0, .5, 1)), RightRaven=(k_, dirs(1, .30, -.15), (.3, 1, .2))); L["hold"] = dict(LeftWolf=(k_, dirs(-1, .05, .45), (.0, .5, 1)), LeftMoth=(k_, dirs(-1, .30, -.15), (-.3, 1, .2)))
    B = dict(pos=[(0, (0, -.10, 0)), (.20, (0, -.05, .45)), (.65, (.12, -.45, 1.05)), (1.2, (-.05, -.80, 1.10)), (1.9, (.12, -1.0, 1.0)), (2.8, (-.08, -.95, 1.0)), (3.9, (0, -.40, .35)), (T, (0, -.10, 0))], rot=[(0, -2), (.20, (14, 5, 0)), (.65, (12, 9, -5)), (1.2, (-4, -6, 5)), (1.9, (-8, 3, -3)), (2.8, (-6, -2, 3)), (3.9, (-3, 0, 0)), (T, -2)],
             Waist=[(0, 1), (.20, (22, 8, 0)), (.65, (14, 12, 6)), (1.2, (-8, -8, -6)), (1.9, (-10, 4, 5)), (2.8, (-8, -3, -4)), (3.9, (-4, 0, 0)), (T, 1)], Neck=[(0, 2), (.14, -14), (.5, (36, 14, 10)), (1.1, (4, -20, -12)), (1.9, (10, 16, 10)), (2.8, (10, -10, -8)), (3.5, (0, 0, 0)), (T, 2)])

    def feet(l, t):
        r = l["side"] > 0; t0, t1, D, t2, t3 = (.12, .55, 1.55, 3.5, 4.1) if r else (.55, 1.05, 1.05, 4.05, 4.7); k = float(ease(t, t0, t1) - ease(t, t2, t3)); w = lambda a, b: bump(t, a + .04 * (b - a), b - .04 * (b - a)); return np.array([l["side"] * .22 * k, .6 * bump(t, t0, t1) + .5 * bump(t, t2, t3), D * k]), 9 * w(t0, t1) - 12 * w(t2, t3)
    A_, miss = bake(rig, "stagger", T, dense(T, (a, b)), lambda t: S.pose(t, B, R, L, ([(0, 0), (.10, 0), (.34, 128, "out"), (.52, 108), (.70, 118), (b, 114), (3.72, -18, "in"), (3.85, -6), (4.3, 0), (T, 0)], [(0, 0), (.12, 0), (.36, -122, "out"), (.54, -100), (.72, -110), (b, -106), (3.76, 18, "in"), (3.9, 6), (T, 0)]), flutter(.6)), feet, guard="trunk", weakSpotOpen=[a, b], events=[dict(t=0.0, name="Hit"), dict(t=a, name="WeakSpotOpen"), dict(t=b, name="WeakSpotClosing"), dict(t=3.74, name="ShuttersShut"), dict(t=T, name="Recovered")])
    S.done("stagger", miss); return finish(rig, A_, a, b)


def death(S, rig):
    """It cups both hands round the lamp to save the light.  Then the thin legs fold up under it like a ruler, it tips forward, and the hands lie down flat with everything they held."""
    give, down_, T = 2.05, 3.05, 5.6
    def arm(s):
        m = lambda x, y, z: A(s * x, y, z); H = HR if s > 0 else HL; j = 0 if s > 0 else .10
        return dict(w=[(0, H["w"]), (.25, m(3.3, .7, 10.0)), (1.0, m(1.35, 2.3, 7.6)), (1.8, m(1.25, 2.1, 7.7)), (give + .2, m(2.2, 3.0, 7.2)), (down_ + j, m(2.55, 4.3, .94), "in"), (T, m(2.60, 4.3, .92))], e=[(0, H["e"]), (1.0, m(1, -.2, -.4)), (give + .2, m(1, 0, .4)), (down_, m(.8, -.3, .8)), (T, m(.8, -.3, .75))],
                    p=[(0, H["p"]), (.25, m(.3, .2, 1)), (1.0, m(-.30, .15, 1)), (1.8, m(-.32, .10, 1)), (give + .3, m(.1, .8, .6)), (down_ + j, m(.30, 1, .0), "in"), (T, m(.32, 1, 0))], n=[(0, H["n"]), (1.0, m(-.6, -.85, .1)), (1.8, m(-.6, -.85, .1)), (give + .3, m(-.3, .3, -.9)), (down_ + j, m(0, 0, -1)), (T, m(0, 0, -1))], ride=[(0, 1), (1.8, 1), (down_, 0), (T, 0)],
                    curl=[(0, 0), (.25, -22), (1.0, 22), (1.8, 26), (down_, -6), (down_ + .4, -5), (T, -4)], fan=[(0, 0), (.25, 13), (1.0, -3), (down_, 9), (T, 7)], thumb=[(0, 0), (.25, -14), (1.0, 14), (down_, -8), (T, -6)])
    k_ = [(0, 0), (.1, 0), (.9, 1), (T, 1)]; dirs = lambda s, x, y, z, zz: [(0, (s * .3, .6, -.6)), (1.0, (s * .7, .5, .45)), (1.8, (s * .7, .5, .45)), (down_ - .1, (s * x, y, zz)), (down_ + .25, (s * x, y, z), "in"), (T, (s * x, y, z))]
    R, L = arm(1), arm(-1); R["hold"] = dict(RightHorse=(k_, dirs(1, -.10, 1, .015, .5), [(0, (-.3, .8, .3)), (1.8, (-.3, .8, .3)), (down_, (0, 0, 1)), (T, (0, 0, 1))]), RightRaven=(k_, dirs(1, .8, .62, .16, .5), [(0, (.4, .9, 0)), (1.8, (.4, .9, 0)), (down_, (.05, .20, -.96)), (T, (.05, .20, -.96))])); L["hold"] = dict(LeftWolf=(k_, dirs(-1, -.10, 1, .015, .5), [(0, (.3, .8, .3)), (1.8, (.3, .8, .3)), (down_, (0, 0, 1)), (T, (0, 0, 1))]), LeftMoth=(k_, dirs(-1, .8, .62, .14, .5), [(0, (-.4, .9, 0)), (1.8, (-.4, .9, 0)), (down_, (.11, -.08, .99)), (T, (.11, -.08, .99))]))
    B = dict(pos=[(0, (0, -.10, 0)), (.2, (0, -.05, .30)), (.8, (.08, -.30, .20)), (1.8, (0, -.55, .10)), (give, (0, -.60, .10)), (down_, (0, -.80, -.20)), (T, (0, -.80, -.20))], rot=[(0, -2), (.2, (10, 4, 0)), (.8, (-2, -4, 3)), (1.8, (-7, 0, 0)), (give, (-8, 0, 0)), (down_, (-62, 0, 0), "in"), (down_ + .2, (-58, 0, 0)), (T, (-60, 0, 0))], Waist=[(0, 1), (.2, (18, 6, 0)), (.8, (-6, -6, -3)), (1.8, (-16, 0, 0)), (give, (-14, 0, 0)), (down_, (-14, 0, 0)), (T, (-16, 0, 0))],
             Neck=[(0, 2), (.14, -12), (.4, (28, 10, 8)), (1.0, (-6, -8, -4)), (1.8, (-16, 0, 0)), (give, (-10, 0, 0)), (down_, (24, 10, 10)), (down_ + .3, (6, 20, 14)), (T, (2, 22, 16))])
    lids = ([(0, 0), (.1, 0), (.3, 110, "out"), (.9, 60), (1.5, 20), (give, -10), (down_, 70, "in"), (down_ + .3, 20), (T, -14)], [(0, 0), (.1, 0), (.3, -100, "out"), (.9, -50), (1.5, -20), (give, 8), (down_, -40, "in"), (down_ + .3, -6), (T, 10)])
    A_, miss = bake(rig, "death", T, dense(T, (give, down_)), lambda t: S.pose(t, B, R, L, lids, lambda t: tuple(x * float(1 - ease(t, 2.0, 3.3)) for x in flutter()(t)), sink=lambda t: ease(t, give, down_)), lambda l, t: ((0, 0, 0), 0), down=lambda t: float(ease(t, give, down_)), guard="trunk", holds=True, legsGiveWay=round(give, 3), events=[dict(t=0.0, name="Hit"), dict(t=1.0, name="CupsTheLight"), dict(t=give, name="FoldsUp"), dict(t=down_, name="BodyDown"), dict(t=down_ + .5, name="FadeGlow"), dict(t=T, name="End")])
    S.done("death", miss); return finish(rig, A_, give, down_)
