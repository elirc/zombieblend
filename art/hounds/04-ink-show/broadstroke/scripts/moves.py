"""How Broadstroke moves: a slow, heavy trudge; its ruff opens like a splayed brush while it winds up, and flies forwards with the bite."""
from kit import *
from motion import grid, slow, Z3, _low


def strokes(name, t, T, pose):
    """The ruff and the tail.  `up` lifts the top of the ruff, `out` spreads its sides, `ear` lays the ears back."""
    u = t / T; a = 2 * math.pi * u; k = lambda q: float(key(u, q)[0]); lag = 0; tail = 0
    if name == "walk": up, out, ear, lag = 2.5 * math.sin(2 * a - 1.0), 1.5 * math.sin(2 * a - 1.4), 4 * math.sin(2 * a - 1.2), 1.5 * math.sin(a - .6)
    elif name == "bite": up = k([(0, 0), (.30, 9), (.40, 11), (.50, -15, "in"), (.60, -8), (.74, 3), (1, 0)]); out = k([(0, 0), (.30, 8), (.40, 9), (.50, -7, "in"), (.60, -3), (.74, 3), (1, 0)]); ear = k([(0, 0), (.36, -34), (.52, -40), (.74, 6), (1, 0)])
    elif name == "howl": up = k([(0, 0), (.16, -4), (.34, 3), (.70, 3), (.86, 0), (1, 0)]); out = k([(0, 0), (.30, 8), (.72, 8), (1, 0)]) + 1.6 * math.sin(t * 22) * float(ease(u, .28, .36) * (1 - ease(u, .66, .76))); ear = k([(0, 0), (.30, -30), (.72, -30), (1, 0)])
    else: return
    pose["TopRuff"] = np.array([up, 0, lag], float); pose["RightRuff"] = np.array([0, -(out + lag), 0], float); pose["LeftRuff"] = np.array([0, out - lag, 0], float); pose["RightEar"] = pose["LeftEar"] = np.array([ear, 0, 0], float)


# last pose of the legs: found by fit_legs(), which looks for the pose that leaves every paw on the floor and closest to where it stood
LEGS = dict(RightFrontUpper=(-18, 0, -12), RightFrontLower=(78, 0, 0), RightFrontPaw=(-22, 0, 0), LeftFrontUpper=(32, 0, 32), LeftFrontLower=(-52, 0, 0), LeftFrontPaw=(16, 0, -34), RightHindUpper=(32, 0, -4), RightHindLower=(-64, 0, 0), RightHindPaw=(-24, 0, 0), LeftHindUpper=(-14, 0, 32), LeftHindLower=(36, 0, 0), LeftHindPaw=(-14, 0, -20))
SHIFT = (2.057, 0.571)


def death(rig, legs=None, shift=None):
    """One last snarl; its front sinks, then the whole weight rolls over on to its right side.  The ruff falls open and the tail drops last."""
    legs, shift = legs or LEGS, SHIFT if shift is None else shift; p = 1.3 * slow(rig); T = 3.9 * p; a, b = 1.05, 2.05; k_ = lambda q: [(x * p, *y) for x, *y in q]; ROLL = -78

    def body(t):
        g = float(key(t / p, [(a, 0), (b, 1, "in")])[0]); tr = lambda q: key(t, k_(q)); e = T / p
        q = tracks(t, pos=k_([(0, (0, -.05, 0)), (.45, (0, -.04, .22)), (a, (0, -.62, -.10)), (e, (0, -.62, 0))]), rot=k_([(0, 0), (.45, (6, 0, 2)), (a, (-9, 0, -5)), (b, (-2, -5, ROLL - 3), "in"), (2.30, (-1, -7, ROLL + 3)), (2.55, (-1, -7, ROLL)), (e, (-1, -7, ROLL))]), Spine=k_([(0, 0), (.45, -5), (a, 5), (b, (4, 0, -4)), (e, (2, 0, -3))]),
                   Neck=k_([(0, -3), (.45, 14), (a, -6), (b, (-6, 0, 0)), (2.4, (-12, -6, 0)), (e, (-12, -6, 0))]), Head=k_([(0, 1), (.45, 14), (a, 2), (b, (4, 0, -4)), (2.4, (-6, -2, -10)), (e, (-6, -2, -10))]), Jaw=k_([(0, -3), (.45, -34), (a, -22), (b, -6), (2.55, -20), (e, -16)]),
                   Tail=k_([(0, 0), (.5, 16), (a, 4), (b, (14, 12, 0)), (2.35, (0, 24, 0)), (2.7, (4, 20, 0)), (e, (4, 20, 0))]), TailTip=k_([(0, 0), (.5, 10), (b, (10, 16, 0)), (2.5, (-6, 20, 0)), (e, (-4, 18, 0))]))
        q["pos"] = q["pos"] + np.array([shift[0] * g, 0, shift[1] * g]); q["RightEar"] = q["LeftEar"] = tr([(0, 0), (.45, -34), (a, -10), (e, -10)]); q["TopRuff"] = tr([(0, 0), (.45, 9), (a, -4), (b, (4, 0, 8)), (2.3, (-6, 0, -12)), (2.7, (-4, 0, -9)), (e, (-4, 0, -9))]); q["RightRuff"] = tr([(0, 0), (.45, (0, -8, 0)), (a, 0), (b, (0, 14, 0)), (e, (0, 14, 0))]); q["LeftRuff"] = tr([(0, 0), (.45, (0, 8, 0)), (a, 0), (b, (0, 16, 0)), (2.35, (0, -10, 0)), (2.75, (0, -5, 0)), (e, (0, -6, 0))]); return q

    def feet(l, t): u = t / p; return np.array([0, .34 * bump(u, a + .10, b + .05), 0]), 0                       # the paws let go of the floor a little as the body goes over, so they are not dragged
    ts = grid(T, (a * p, 2.6 * p), b * p, n=34); go = lambda t: float(key(t / p, [(a, 0), (b, 1, "in")])[0])
    return bake(rig, "death", T, ts, body, feet, settle=lambda t: float(ease(t / p, a, b)), fold=lambda t: (go(t), legs), guard=False, holds=True, legsGiveWay=round(a * p, 3), events=[dict(t=round(.35 * p, 3), name="LastSnarl"), dict(t=round(b * p, 3), name="BodyDown"), dict(t=round(2.6 * p, 3), name="FadeGlow")])


def fit_legs(rig, rounds=3):
    legs = dict(LEGS); foot = lambda l, W: (W[l["part"]] @ np.append(rig.j[l["foot"]]["pos"], 1))[:3] - rig.j[l["foot"]]["pos"]; x0 = {k: legs[k][0] for k in legs}
    for again in range(rounds):
        A, _ = death(rig, legs, (0, 0)); pose, root = motion.sample(A, A["length"]); pose = {k: np.array(q) for k, q in pose.items()}; own = [rig.j[l[k]]["part"] for l in rig.legs for k in ("up", "low", "foot")]; root = (np.array(root[0]) - [0, _low(rig, rig.solve(pose, root), [q for q in rig.parts if q not in own]), 0], root[1]); W = rig.solve(pose, root); d = np.mean([foot(l, W) for l in rig.legs], 0)
        for l in rig.legs:
            best = None; up, lo = l["up"], l["low"]
            for x in np.arange(-40, 41, 8.0) + x0[up]:
                for y in np.arange(-60, 61, 12.0) + x0[lo]:
                    pose[lo] = np.array([y, 0, 0])
                    for z in np.arange(-44, 70, 4.0):
                        pose[up] = np.array([x, 0, z]); W = rig.solve(pose, root)
                        if _low(rig, W, [l["part"], rig.j[lo]["part"]]) < .08: break
                    e = foot(l, W) - d; c = float(np.hypot(e[0], e[2])) + .014 * abs(x - x0[up]) + .012 * abs(y - x0[lo])
                    if best is None or c < best[0]: best = (c, x, y, z)
            _, x, y, z = best; legs[up] = (float(x), 0, float(z)); legs[lo] = (float(y), 0, 0); pose[up], pose[lo] = np.array(legs[up]), np.array(legs[lo])
        W = rig.solve(pose, root); d = np.mean([foot(l, W) for l in rig.legs], 0); print([round(float(np.hypot(*(foot(l, W) - d)[[0, 2]])), 2) for l in rig.legs])
    print("LEGS =", legs); print("SHIFT =", (-round(float(d[0]), 3), -round(float(d[2]), 3)))
