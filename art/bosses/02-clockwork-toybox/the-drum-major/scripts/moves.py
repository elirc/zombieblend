"""Clips of The Drum Major: a stiff goose-step with a limp, a one-two with the mauls after a stamp of the boot, a wide swing, and a roll on his own chest that ends in a blow you feel all round him.  He dies like a toy soldier: a last salute, then straight over backwards.
The arms are solved: each key pose says where the head of the maul is and where the fist is, both measured on the standing body, and hold() finds the joint angles."""
from kit import *
from rig import euler, about, b2r
from motion import ease, bump

REACH = 3.55                                                                             # from the fist to the middle of a maul head, in studs

STICK = unit(v(-.10, .80, -.60)); GRIP = v(0, .14, -.56)
_seen = {}


def hold(rig, head, fist, body=None, start=(10, 0, 10, 40, 0, 0, 0)):
    """Shoulder, elbow and wrist of the RIGHT arm that put the maul head at `head` and the fist at `fist` (Blender axes, standing body).  body: 4x4 of the upper body, if the points are meant in the world instead."""
    if body is not None: M = np.linalg.inv(body); head, fist = (motion.r2b((M @ np.append(b2r(p), 1))[:3]) for p in (head, fist))
    code = tuple(np.round(np.r_[head, fist], 3)) + tuple(start)
    if code in _seen: return _seen[code]
    J = [np.array(rig.j[n]["pos"], float) for n in ("RightUpperArm", "RightLowerArm", "RightHand")]; L = [rig.j[n]["limits"] for n in ("RightUpperArm", "RightLowerArm", "RightHand")]; lim = np.array([L[0]["x"], L[0]["y"], L[0]["z"], L[1]["x"], L[2]["x"], L[2]["y"], L[2]["z"]], float) + [2, -2]
    g = b2r(rig.at("RightHand") + GRIP).astype(float); k = b2r(rig.at("RightHand") + GRIP + STICK * F(REACH)).astype(float); goal = np.r_[b2r(np.array(head, float)), .6 * b2r(np.array(fist, float))]

    def f(q):
        W = about(euler(q[:3]), J[0]) @ about(euler((q[3], 0, 0)), J[1]) @ about(euler(q[4:]), J[2]); return np.r_[(W @ np.append(k, 1))[:3], .6 * (W @ np.append(g, 1))[:3]] - goal
    best = None
    for s in (start, (60, 0, 30, 60, 0, 0, 0), (100, 0, 40, 60, -30, 0, 0), (0, 0, 40, 60, 0, 30, 30)):
        q = np.clip(np.array(s, float), lim[:, 0], lim[:, 1]); lam = 1.0; r = f(q); e = r @ r
        for _ in range(80):
            D = np.stack([(f(q + d) - r) / 1.0 for d in np.eye(7)], 1); step_ = np.linalg.solve(D.T @ D + (lam * 1e-4 + 2e-6) * np.eye(7), -D.T @ r); n = np.clip(q + np.clip(step_, -25, 25), lim[:, 0], lim[:, 1]); rn = f(n); en = rn @ rn
            if en < e: done = e - en < 1e-7; q, r, e, lam = n, rn, en, lam * .4
            else: done = lam > 1e6; lam *= 4
            if done: break
        cost = e + 1e-5 * float(((q - np.array(start)) ** 2).sum())
        if best is None or cost < best[0]: best = (cost, q, e)
    q = best[1]; out = dict(Arm=q[:3], Elbow=np.array([q[3], 0, 0]), Wrist=q[4:], off=float(np.sqrt(best[2]))); _seen[code] = out; return out


def play(t, keys, side):
    """keys: [(time, pose from hold[, "in"/"out"]) ...] -> channels of one arm."""
    return {c + side: key(t, [(k[0], tuple(k[1][c]), *k[2:]) for k in keys]) for c in ("Arm", "Elbow", "Wrist")}


def poses(rig):
    """Key poses, written for the right arm on the standing body: head of the maul, fist."""
    h = lambda head, fist, **k: hold(rig, head, fist, **k); over = (150, 0, 20, 40, 0, 0, 0)
    return dict(carry=h((3.5, 2.9, 9.4), (3.3, 1.7, 6.1)), low=h((3.4, 4.8, 7.4), (3.2, 1.9, 5.6)), high=h((3.6, 2.4, 10.7), (3.3, 2.5, 7.2)), up=h((3.9, -1.3, 14.4), (3.5, .3, 11.3), start=over), out=h((5.3, 3.1, 9.0), (3.9, 1.9, 6.0)), cock=h((4.9, 5.6, 10.1), (3.4, 2.7, 9.5), start=(90, 0, 20, 60, -40, 0, 0)), beat=h((1.25, 2.95, 7.1), (3.4, 2.7, 9.9), start=(100, 0, 30, 60, -40, 0, 30)),
                both=h((1.52, 3.0, 7.2), (3.5, 2.7, 10.0), start=(100, 0, 30, 60, -40, 0, 30)), wide=h((6.7, 1.0, 9.2), (4.4, 1.6, 6.7)), fling=h((6.2, 1.0, 10.7), (4.3, 1.5, 7.8)), spread=h((6.3, -.8, 10.4), (4.5, .5, 7.7)), hang=h((3.7, 1.9, 3.0), (3.5, .4, 6.1)), salute=h((3.9, 1.8, 13.1), (2.5, 1.5, 9.9), start=over))


def world(rig, pos, rot, waist):
    """Where the upper body is, for hold(body=...)."""
    return rig.solve({"Waist": waist}, (pos, rot))["UpperTorso"]


# mark_hit knows a maul only as part of the hand that holds it (RightHand, LeftHand); with the name of the weapon it would silently write a blow at (0, 0, 0)
def walk(rig):
    """The boot kicks out straight and comes down flat; the cotton reel only just makes it, and he drops on to it.  The mauls beat time on the air."""
    T = 2.6; duty = .62; P = poses(rig)

    def make(sink, reach):
        sw = 2.30 * reach
        def feet(l, t):
            boot = l["side"] > 0; u = (t / T - l["phase"]) % 1; z0 = -sw / 2 - .10; heel = 20 if boot else 9
            if u < duty: w = u / duty; return motion.roll(rig, l, (0, 0, z0 + sw * w), heel * ease(w, .72, 1.0))
            w = (u - duty) / (1 - duty); o, x = motion.roll(rig, l, (0, 0, z0 + sw), heel * (1 - ease(w, 0, .30)))
            if boot: k = key(w, [(0, (0, 0, 0)), (.34, (.55, -sw * .50, 0)), (.66, (1.28 * reach, -sw - 1.05 * reach, 26)), (.80, (1.05 * reach, -sw - .92 * reach, 24)), (1, (0, -sw, 0), "in")])
            else: k = key(w, [(0, (0, 0, 0)), (.45, (.42, -sw * .55, -4)), (.80, (.34, -sw * .98, 8)), (1, (0, -sw, 0), "in")])
            return o + np.array([(.10 if boot else -.30) * np.sin(np.pi * w), k[0], k[1]]), x + k[2]

        def body(t):
            a = 2 * np.pi * t / T; s = np.sin(a - .35); drop = np.exp(-((t / T) % 1) * 9) + .75 * np.exp(-((t / T - .5) % 1) * 9)             # the reel lands at 0, the boot at half time; each landing shakes him
            q = dict(pos=(-.30 * s, -(.20 + sink) - .10 * drop + .05 * np.cos(2 * a), 0), rot=(2.5 + 1.2 * np.cos(2 * a - .6), 5 * np.cos(a), 5.5 * s + 1.5), Waist=(-3 - 2.4 * drop, -11 * np.cos(a - .15), -7.5 * s - 1), Neck=(3 + 5 * drop, 9 * np.cos(a - .3), 4 * s), Jaw=(-4 - 9 * drop, 0, 0), Hat=(-3 * drop, 0, 3 * np.sin(a - 1.0)))
            beat = lambda c: [(0, P["low"]), (.16, P["carry"]), (.42, P["high"]), (.52, P["high"]), (.92, P["low"], "in"), (1, P["low"])]
            q.update(play((t / T + .5) % 1, beat(0), "R")); q.update(play((t / T) % 1, beat(0), "L")); return q
        return bake(rig, "walk", T, np.linspace(0, T, 73), body, feet, True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
    return motion.fit(make, rig, "walk")


def slam(rig):
    """One, two: he lifts the boot and the right maul, stamps and brings the maul down, and the left one follows from the other side."""
    up, hit, up2, hit2, rel, T = 1.75, 2.05, 2.85, 3.15, 3.75, 5.3; P = poses(rig)
    A1 = dict(pos=(-.05, -.95, -.10), rot=(-15, 9, 0), waist=(-27, 13, 0)); A2 = dict(pos=(.05, -.95, -.10), rot=(-15, -9, 0), waist=(-27, -13, 0)); d1 = hold(rig, (1.05, 6.0, 1.30), (2.35, 3.35, 3.30), body=world(rig, *A1.values())); d2 = hold(rig, (.95, 6.1, 1.30), (2.35, 3.45, 3.30), body=world(rig, *(np.array(a) * (1, 1, 1) * m for a, m in zip(A1.values(), ((-1, 1, 1), 1, 1)))))
    hold_ = hold(rig, (4.6, 3.6, 5.2), (4.1, 1.6, 7.9), start=(40, 0, 40, 60, -40, 0, 0))

    def feet(l, t):
        if l["side"] < 0: return (0, 0, 0), 0, 0, -16 * ease(t, up2, hit2) * (1 - ease(t, rel, 4.6)) - 16 * ease(t, up, hit)* (1 - ease(t, rel, 4.6))
        k = key(t, [(.55, (0, 0, 0)), (1.35, (1.35, -1.15, 16)), (up, (1.45, -1.25, 18)), (hit - .07, (0, -.35, 0), "in"), (rel + .15, (0, -.35, 0)), (rel + .55, (.45, -.18, -8)), (rel + .95, (0, 0, 0))]); return np.array([0, k[0], k[1]]), k[2], 0, 30 * ease(t, up, hit) * (1 - ease(t, rel, 4.6))

    def body(t):
        q = tracks(t, pos=[(0, (0, -.18, 0)), (.55, (-.10, -.32, .05)), (1.35, (-.62, -.24, .15)), (up, (-.66, -.20, .20)), (hit, A1["pos"], "in"), (hit + .22, (-.05, -.88, -.05)), (up2, (.12, -.52, .10)), (hit2, A2["pos"], "in"), (rel, (.05, -.92, -.08)), (4.6, (0, -.30, .05)), (T, (0, -.18, 0))],
                   rot=[(0, 2), (.55, (-2, -5, 0)), (1.35, (8, -14, 7)), (up, (9, -17, 8)), (hit, A1["rot"], "in"), (up2, (-2, 10, -3)), (hit2, A2["rot"], "in"), (rel, A2["rot"]), (4.6, (4, 0, 0)), (T, 2)],
                   Waist=[(0, -3), (.55, (-9, -8, 0)), (1.35, (13, -22, 6)), (up, (17, -26, 7)), (hit, A1["waist"], "in"), (up2, (5, 26, -5)), (hit2, A2["waist"], "in"), (hit2 + .2, (-24, -12, 0)), (rel, A2["waist"]), (4.6, (4, 0, 0)), (T, -3)],
                   Neck=[(0, 3), (.55, 14), (1.35, (-14, 30, -6)), (up, (-16, 36, -7)), (hit, (26, -8, 0), "in"), (up2, (-6, -26, 5)), (hit2, (26, 8, 0), "in"), (rel, (18, 8, 0)), (4.6, -8), (T, 3)], Jaw=[(0, -4), (1.2, -10), (up, -36), (hit, -2, "in"), (up2, -32), (hit2, 0, "in"), (rel, -12), (T, -4)], Hat=[(0, 0), (up, -5), (hit, 4), (hit + .10, -12), (hit + .3, 3), (up2, -4), (hit2, 4), (hit2 + .10, -14), (hit2 + .34, 4), (4.2, 0), (T, 0)])
        q.update(play(t, [(0, P["carry"]), (.5, P["low"]), (1.35, P["up"]), (up, P["up"]), (hit, d1, "in"), (hit + .22, d1), (up2, hold_), (hit2 + .3, hold_), (4.5, P["high"]), (T, P["carry"])], "R")); q.update(play(t, [(0, P["carry"]), (.6, P["low"]), (1.3, P["out"]), (up, P["out"]), (hit, hold_), (up2 - .12, P["up"]), (up2, P["up"]), (hit2, d2, "in"), (rel, d2), (4.6, P["high"]), (T, P["carry"])], "L")); return q
    A, miss = bake(rig, "slam", T, motion.grid(T, (1.35, up), (up, hit + .14), hit, (hit + .22, up2), (up2, hit2 + .14), hit2, (rel, 4.7), n=48), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[hit - .05, hit + .13], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=round(hit - .07, 3), name="FootDown", part="RightFoot"), dict(t=hit, name="Slam"), dict(t=up2, name="SecondSwing"), dict(t=hit2, name="SecondSlam"), dict(t=rel, name="Release"), dict(t=T, name="Recovered")])
    motion.mark_hit(rig, A, hit, ["RightHand"], radius=2.0); return motion.second_hit(rig, A, hit2, ["LeftHand"], radius=2.0), miss      # the head of a maul with its studs is 1.35 wide from its middle; the rest is the shock in the boards


BEATS = [(.80, "R"), (1.22, "L"), (1.56, "R"), (1.84, "L"), (2.08, "R"), (2.30, "L")]


def drumroll(rig):
    """He beats a roll on his own chest, faster and faster, throws both mauls wide and strikes with both: the blow runs over the floor as a ring all round him."""
    up, hit, T = 3.20, 3.50, 5.5; P = poses(rig); both = P["both"]

    def arm(side):
        k = [(0, P["carry"]), (.45, P["cock"])]
        for t, s in BEATS:
            if s == side: g = min(.16, .4 * (t - k[-1][0])); k += ([(t - g, P["cock"])] if t - g > k[-1][0] + .02 else []) + [(t, P["beat"], "in"), (t + min(.24, g * 1.6), P["cock"], "out")]
        return k + [(2.85, P["spread"]), (up, P["spread"]), (hit - .13, P["cock"], "in"), (hit, both), (hit + .14, both), (hit + .36, P["cock"], "out"), (hit + .72, P["wide"]), (4.6, P["low"]), (T, P["carry"])]
    KR, KL = arm("R"), arm("L")

    def body(t):
        thump = sum(np.exp(-(t - b) * 11) * (1 if s == "R" else -1) for b, s in BEATS if t >= b); jolt = sum(np.exp(-(t - b) * 11) for b, s in BEATS if t >= b)
        q = tracks(t, pos=[(0, (0, -.18, 0)), (.5, (0, -.40, 0)), (2.4, (0, -.50, 0)), (up, (0, -.20, .12)), (hit, (0, -.72, -.12), "in"), (hit + .3, (0, -.30, .22)), (4.6, (0, -.40, 0)), (T, (0, -.18, 0))], rot=[(0, 2), (.5, 4), (2.4, 5), (up, 11), (hit, -6, "in"), (hit + .28, 9), (4.5, 1), (T, 2)], Waist=[(0, -3), (.5, 5), (2.4, 8), (up, 17), (hit, -10, "in"), (hit + .28, 12), (4.5, -4), (T, -3)],
                   Neck=[(0, 3), (.6, -6), (2.4, -10), (up, -30), (hit, 24, "in"), (hit + .3, -14), (4.5, 8), (T, 3)], Jaw=[(0, -4), (2.4, -10), (up, -40), (hit, -4, "in"), (hit + .25, -34), (4.5, -6), (T, -4)], Hat=[(0, 0), (up, -6), (hit, 5), (hit + .12, -18), (hit + .4, 6), (4.4, 0), (T, 0)])
        q["pos"] = q["pos"] + [-.10 * thump, -.05 * jolt, .05 * jolt]; q["Waist"] = q["Waist"] + [3.0 * jolt, 5 * thump, 0]; q["Neck"] = q["Neck"] + [4 * jolt, 8 * thump, 5 * thump]; q["Jaw"] = q["Jaw"] - [9 * jolt, 0, 0]; q["Hat"] = q["Hat"] + [-4 * jolt, 0, 3 * thump]; q["rot"] = q["rot"] + [0, 0, -2 * thump]
        q.update(play(t, KR, "R")); q.update(play(t, KL, "L")); return q
    A, miss = bake(rig, "drumroll", T, np.unique(np.round(np.r_[motion.grid(T, (2.85, up), (up, hit + .16), hit, (hit + .16, hit + .72)), [b + d for b, _ in BEATS for d in (-.12, -.06, 0, .05, .12)]], 4)), body, lambda l, t: ((0, 0, 0), 0), windUpEnds=up, hitTime=hit, hitWindow=[hit - .02, hit + .22], events=[dict(t=0.0, name="WindUp")] + [dict(t=b, name="Beat") for b, _ in BEATS] + [dict(t=up, name="Swing"), dict(t=hit, name="ShockRing"), dict(t=round(hit + .5, 3), name="Release"), dict(t=T, name="Recovered")])
    A.update(hitPoint=[0.0, 0.2, 0.0], hitRadius=9.0, hitReach=9.0, ring=True); return A, miss      # not the mauls hurt here but the ring that runs out over the floor: game code should draw it from hitTime to the end of hitWindow


def sweep(rig):
    """Both mauls go round to its right, and he turns the whole drum with them into one flat swing from right to left."""
    up, hit, end, T = 1.70, 2.12, 2.50, 4.8; P = poses(rig)
    side = lambda x, y, z, a, b, c, **k: hold(rig, (x, y, z), (a, b, c), start=(60, 0, 30, 50, 0, 0, 0), **k); R0, L0 = side(7.2, .2, 7.3, 4.3, 1.5, 6.4), side(2.0, 5.9, 5.4, 2.7, 2.7, 6.3); R1, L1 = side(3.6, 6.0, 4.9, 3.4, 2.7, 5.9), side(5.9, 4.3, 4.6, 3.9, 1.8, 6.3); R2, L2 = side(1.6, 5.8, 5.2, 2.7, 2.7, 6.2), side(7.2, .3, 6.9, 4.4, 1.6, 6.5)

    def feet(l, t):
        if l["side"] > 0: return (0, 0, 0), 0, 0, 12 * ease(t, .6, up) * (1 - ease(t, 3.2, 4.2))
        k = key(t, [(.5, (0, 0, 0)), (.85, (.40, .30, 0)), (1.2, (0, .60, 0)), (3.2, (0, .60, 0)), (3.55, (.40, .30, 0)), (3.9, (0, 0, 0))]); return np.array([-.35 * k[1], k[0], .9 * k[1]]), 0

    def body(t):
        q = tracks(t, pos=[(0, (0, -.18, 0)), (.85, (.22, -.34, .10)), (up, (.25, -.62, .30)), (hit, (-.05, -.80, -.05)), (end, (-.22, -.62, .05)), (3.2, (-.15, -.50, .10)), (T, (0, -.18, 0))], rot=[(0, 2), (.8, (0, -16, 0)), (up, (0, -34, 3)), (hit, (-5, -2, 0)), (end, (-2, 28, -3)), (3.1, (0, 24, -2)), (4.0, (3, 0, 0)), (T, 2)], Waist=[(0, -3), (.8, (-4, -24, 0)), (up, (-6, -46, 4)), (hit, (-14, -4, 0)), (end, (-10, 44, -4)), (3.1, (-6, 36, -3)), (4.0, (2, 0, 0)), (T, -3)],
                   Neck=[(0, 3), (.8, (2, 28, 0)), (up, (4, 62, 0)), (hit, (8, 8, 0)), (end, (8, -34, 0)), (3.1, (10, -30, 8)), (4.0, -4), (T, 3)], Jaw=[(0, -4), (up, -34), (hit, -14), (end, -30), (T, -4)], Hat=[(0, 0), (up, (0, 0, 5)), (hit, (0, 0, -9)), (end, (0, 0, -14)), (2.9, (0, 0, 8)), (3.5, 0), (T, 0)])
        q.update(play(t, [(0, P["carry"]), (.8, P["out"]), (up, R0), (hit, R1), (end, R2), (3.1, R2), (4.1, P["low"]), (T, P["carry"])], "R")); q.update(play(t, [(0, P["carry"]), (.8, P["low"]), (up, L0), (hit, L1), (end, L2), (3.1, L2), (4.1, P["low"]), (T, P["carry"])], "L")); return q
    A, miss = bake(rig, "sweep", T, motion.grid(T, (up, end), hit, (.5, 1.2), (3.2, 3.9), n=46), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[2.00, 2.30], events=[dict(t=0.0, name="WindUp"), dict(t=1.2, name="FootDown", part="LeftFoot"), dict(t=up, name="Swing"), dict(t=hit, name="Sweep"), dict(t=end, name="SwingEnd"), dict(t=T, name="Recovered")])
    motion.mark_hit(rig, A, hit, ["RightHand", "LeftHand"], path=True); A["hitPoint"] = [0.0, 1.4, -2.0]; A["hitRadius"] = round(A["hitReach"] - 2.0 + motion.HALF_PLAYER, 2); return A, miss      # one circle that ends where the mauls do in front of him; the kit's own would reach nine studs behind his back


def stagger(rig):
    """Struck, he reels back on his heels with both arms thrown wide, and the burst drum with the heart in it is turned up to the light."""
    T = 4.4; ex = [1.10, 3.0]; P = poses(rig); hg = P["hang"]

    def feet(l, t):
        a, b, D, c, d = (.10, .48, 1.05, 3.45, 3.85) if l["side"] < 0 else (.55, .95, .80, 3.05, 3.45); g = float(key(t, [(a, 0), (b, 1), (c, 1), (d, 0)])[0]); return np.array([l["side"] * .25 * g, .55 * (bump(t, a, b) + .8 * bump(t, c, d)), D * g]), 8 * bump(t, a, b)

    def body(t):
        w = np.exp(-max(t - 1.0, 0) * .7) * ease(t, .8, 1.2) * (1 - ease(t, 2.9, 3.3))
        q = tracks(t, pos=[(0, (0, -.18, 0)), (.20, (0, -.16, .20)), (.55, (-.10, -.45, .95)), (1.0, (0, -.70, 1.20)), (1.8, (0, -.66, 1.10)), (3.0, (0, -.62, 1.05)), (3.6, (0, -.52, .40)), (T, (0, -.18, 0))], rot=[(0, 2), (.18, (10, 6, 0)), (.55, (17, 9, -4)), (1.0, (12, -5, 4)), (1.8, 13), (3.0, 11), (3.6, -7), (T, 2)], Waist=[(0, -3), (.2, (10, 8, 3)), (.6, (27, 10, 5)), (1.1, (19, -8, -5)), (1.8, 24), (3.0, 21), (3.6, -13), (4.0, 3), (T, -3)],
                   Neck=[(0, 3), (.15, 22), (.5, (-34, 14, 8)), (1.1, (-12, -22, -10)), (1.8, (4, 18, 14)), (2.4, (0, -16, -12)), (3.0, (-4, 8, 6)), (3.6, 20), (4.0, -5), (T, 3)], Jaw=[(0, -4), (.25, -42), (1.1, -24), (1.8, -36), (2.6, -22), (3.4, -8), (T, -4)], Hat=[(0, 0), (.12, 14), (.4, -20), (.8, 8), (1.2, (-6, 0, 8)), (1.9, (4, 0, -8)), (2.6, 0), (T, 0)])
        q["Waist"] = q["Waist"] + np.array([5 * np.sin(t * 6), 0, 9 * np.sin(t * 4.4)]) * w; q["rot"] = q["rot"] + np.array([0, 0, 4 * np.sin(t * 4.4 - .5)]) * w
        q.update(play(t, [(0, P["carry"]), (.45, P["fling"], "out"), (1.0, P["wide"]), (1.7, P["fling"]), (2.4, P["wide"]), (3.0, P["fling"]), (3.7, P["low"]), (T, P["carry"])], "R")); q.update(play(t, [(0, P["carry"]), (.55, P["fling"], "out"), (1.2, P["wide"]), (1.9, P["fling"]), (2.6, P["wide"]), (3.1, P["out"]), (3.8, P["low"]), (T, P["carry"])], "L")); return q
    return bake(rig, "stagger", T, motion.grid(T, (0, .7), (.7, 2.0), (3.0, 3.9), n=36), body, feet, weakSpotOpen=ex, events=[dict(t=0.0, name="Hit"), dict(t=ex[0], name="WeakSpotOpen"), dict(t=ex[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])


def death(rig):
    """He pulls himself up to attention, salutes with the maul, and goes over backwards as stiff as a toy.  He lands on the back of the drum, rocks once, and the hat slides over his eyes."""
    T = 6.0; g0, g1 = 2.15, 3.35; END = 83.0; P = poses(rig); J = np.array(rig.j["Root"]["pos"], float); heel = {1: np.array([0, 0, .78]), -1: np.array([0, 0, .80])}; fall = lambda t: float(key(t, [(g0, 0), (g0 + .45, .045), (g1, 1, "in")])[0])
    lie = lambda head, fist: hold(rig, head, fist, start=(40, 0, 60, 30, 0, 0, 0)); RD, LD = lie((6.3, -.20, 8.9), (4.2, -.85, 6.2)), lie((5.7, -.55, 12.6), (4.5, -1.05, 9.4))
    rock = lambda t: 7 * bump(t, g1, g1 + .42) + 2.5 * bump(t, g1 + .42, g1 + .70)

    def body(t):
        u = fall(t); th = END * u - rock(t)
        q = tracks(t, pos=[(0, (0, -.18, 0)), (.2, (0, -.14, .16)), (.6, (.14, -.40, .10)), (1.05, (-.10, -.46, 0)), (1.6, (0, -.05, 0))], rot=[(0, 2), (.2, (7, 5, 3)), (.6, (-5, -6, -6)), (1.05, (-3, 4, 5)), (1.6, 0)], Waist=[(0, -3), (.22, (14, 8, 4)), (.65, (-20, -10, -8)), (1.05, (-10, 8, 8)), (1.6, 4), (g0, 5), (g1, 2), (g1 + .1, -5), (g1 + .5, 0)],
                   Neck=[(0, 3), (.2, -18), (.65, (24, 12, 10)), (1.05, (10, -14, -10)), (1.6, -8), (g0, -8), (g1 - .2, (16, 0, 0)), (g1 + .08, (-14, 6, 0), "in"), (g1 + .5, (4, 16, 8)), (T, (2, 20, 10))], Jaw=[(0, -4), (.25, -40), (1.1, -18), (1.6, -4), (g0, -4), (g1, -8), (g1 + .1, -42, "in"), (g1 + .6, -26), (T, -30)], Hat=[(0, 0), (.15, 10), (.4, -12), (1.0, 4), (1.6, 0), (g1, 4), (g1 + .12, 16), (g1 + .4, (-22, 0, 6)), (g1 + .8, (-20, 0, 9)), (T, (-20, 0, 9))])
        q.update(play(t, [(0, P["carry"]), (.3, P["fling"]), (.8, P["low"]), (1.55, P["salute"]), (g0 + .35, P["salute"]), (g1 - .10, P["high"]), (g1 + .30, RD, "in"), (T, RD)], "R")); q.update(play(t, [(0, P["carry"]), (.3, P["wide"]), (.9, P["low"]), (1.55, P["hang"]), (g0 + .4, P["hang"]), (g1 - .05, P["wide"]), (g1 + .36, LD, "in"), (T, LD)], "L"))
        if u > 0 or t > g0: pv = np.array([0, 0, .80]); pivot = pv + euler((th, 0, 0)) @ (J + q["pos"] - pv) - J; q["pos"] = pivot; q["rot"] = q["rot"] * (1 - u) + np.array([th, 0, 0])
        return q

    def feet(l, t):
        th = (END - 6) * fall(t) - .8 * rock(t); A = np.array(rig.j[l["foot"]]["pos"], float); h = np.array([A[0], .02, heel[int(np.sign(l["side"]))][2]]); return h + euler((th, 0, 0)) @ (A - h) - A, th
    return bake(rig, "death", T, motion.grid(T, (0, .7), (g0, g1), (g1, g1 + .9), n=44), body, feet, down=lambda t: float(ease(t, g1 - .20, g1)), guard="trunk", holds=True, legsGiveWay=g0, events=[dict(t=.0, name="Hit"), dict(t=1.55, name="Salute"), dict(t=g0, name="LegsBuckle"), dict(t=g1, name="BodyDown"), dict(t=round(g1 + .8, 3), name="FadeGlow"), dict(t=T, name="End")])


CLIPS = dict(walk=walk, slam=slam, drumroll=drumroll, sweep=sweep, stagger=stagger, death=death)
