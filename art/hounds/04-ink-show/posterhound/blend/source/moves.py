"""How Posterhound moves: a slow, stalking walk; it lifts its wings and leans back before it darts forward to bite; it dies by toppling over and lying flat on one wing."""
from kit import *
from motion import grid, slow, Z3, _low


def wings(name, t, T, pose):
    """The ears are the dart's wings: spread and lifted while it winds up, swept flat as it flies.  `up` lifts them, `back` below zero sweeps them back."""
    u = t / T; a = 2 * math.pi * u; k = lambda q: float(key(u, q)[0]); lag = 0
    if name == "walk": up, back, lag = 6 + 5 * math.sin(2 * a - 1.2), 2 * math.sin(2 * a - .6), 3 * math.sin(a)
    elif name == "bite":
        up = k([(0, 6), (.30, 46), (.40, 52), (.50, -8, "in"), (.58, 0), (.72, 16), (1, 6)]); back = k([(0, 0), (.40, 6), (.50, -12, "in"), (.66, -8), (1, 0)]); pose["Tail"] = np.asarray(pose.get("Tail", Z3), float) + [k([(0, 0), (.40, 0), (.50, 26), (.72, 20), (1, 0)]), 0, 0]
    elif name == "howl": up = k([(0, 6), (.16, 30), (.32, 52), (.72, 54), (.86, 30), (1, 6)]) + 3.0 * math.sin(t * 24) * float(ease(u, .28, .36) * (1 - ease(u, .66, .76))); back = k([(0, 0), (.32, 18), (.72, 18), (1, 0)])
    else: return
    pose["RightEar"] = np.array([0, back, up + lag], float); pose["LeftEar"] = np.array([0, -back, -(up - lag)], float)


# last pose of the legs: found by fit_legs(), which looks for the pose that leaves every paw on the floor and closest to where it stood
LEGS = dict(LeftFrontUpper=(-18, 0, 28), LeftFrontLower=(54, 0, 0), LeftFrontPaw=(-22, 0, 0), RightFrontUpper=(32, 0, 0), RightFrontLower=(-52, 0, 0), RightFrontPaw=(-30, 0, 4), LeftHindUpper=(26, 0, 20), LeftHindLower=(-34, 0, 0), LeftHindPaw=(-44, 0, 0), RightHindUpper=(-14, 0, -4), RightHindLower=(36, 0, 0), RightHindPaw=(-34, 0, 4))
SHIFT = (-2.133, 0.637)


def death(rig, legs=None, shift=None):
    """Rears its head once, then tips over on to its left wing and lies there flat, like a dart that has come down."""
    legs, shift = legs or LEGS, SHIFT if shift is None else shift; p = 1.15 * slow(rig); T = 3.7 * p; a, b = .75, 1.75; k_ = lambda q: [(x * p, *y) for x, *y in q]; ROLL = 64

    def body(t):
        g = float(key(t / p, [(a, 0), (b, 1, "in")])[0]); ear = lambda q: key(t, k_(q))
        q = tracks(t, pos=k_([(0, (0, -.05, 0)), (.45, (0, -.10, .16)), (a, (0, -.12, .10)), (T / p, (0, -.12, 0))]), rot=k_([(0, 0), (.45, (4, 0, -2)), (a, (1, 0, 4)), (b, (-3, 6, ROLL + 5), "in"), (2.0, (-1, 8, ROLL - 3)), (2.25, (-2, 8, ROLL)), (T / p, (-2, 8, ROLL))]), Spine=k_([(0, 0), (.45, -6), (b, (6, 0, 3)), (T / p, (4, 0, 2))]),
                   Neck=k_([(0, -3), (.45, 22), (a, 16), (b, (-8, 0, 0)), (2.1, (-14, 6, 0)), (T / p, (-14, 6, 0))]), Head=k_([(0, 1), (.45, 18), (a, 14), (b, (-6, 0, 4)), (2.1, (-6, 2, 14)), (T / p, (-6, 2, 14))]), Jaw=k_([(0, -3), (.45, -34), (1.2, -26), (b, -8), (2.3, -20), (T / p, -16)]), Tail=k_([(0, 0), (.5, 18), (b, (20, -10, 0)), (1.98, (8, -26, 0)), (2.3, (12, -20, 0)), (T / p, (12, -20, 0))]))
        q["pos"] = q["pos"] + np.array([shift[0] * g, 0, shift[1] * g]); q["RightEar"] = ear([(0, (0, 0, 6)), (.45, (0, 6, 44)), (a, (0, 0, 40)), (1.45, (0, -4, 58)), (1.9, (0, 0, -6), "in"), (2.2, (0, 0, 10)), (2.6, (0, 0, 2)), (T / p, (0, 0, 2))]); q["LeftEar"] = ear([(0, (0, 0, -6)), (.45, (0, -6, -44)), (a, (0, 0, -40)), (1.45, (0, 0, -80)), (b, (0, 4, -88)), (T / p, (0, 4, -88))]); return q

    def feet(l, t): u = t / p; return np.array([0, .34 * bump(u, a + .10, b + .05), 0]), 0                       # the paws let go of the floor a little as the body goes over, so they are not dragged
    ts = grid(T, (a * p, 2.3 * p), b * p, n=34); go = lambda t: float(key(t / p, [(a, 0), (b, 1, "in")])[0])
    return bake(rig, "death", T, ts, body, feet, settle=lambda t: float(ease(t / p, a, b)), fold=lambda t: (go(t), legs), guard=False, holds=True, legsGiveWay=round(a * p, 3), events=[dict(t=round(.35 * p, 3), name="LastSnarl"), dict(t=round(b * p, 3), name="BodyDown"), dict(t=round(2.3 * p, 3), name="FadeGlow")])


def fit_legs(rig, rounds=3):
    legs = dict(LEGS); foot = lambda l, W: (W[l["part"]] @ np.append(rig.j[l["foot"]]["pos"], 1))[:3] - rig.j[l["foot"]]["pos"]; x0 = {k: legs[k][0] for k in legs}
    for again in range(rounds):
        A, _ = death(rig, legs, (0, 0)); pose, root = motion.sample(A, A["length"]); pose = {k: np.array(q) for k, q in pose.items()}; own = [rig.j[l[k]]["part"] for l in rig.legs for k in ("up", "low", "foot")]; root = (np.array(root[0]) - [0, _low(rig, rig.solve(pose, root), [q for q in rig.parts if q not in own]), 0], root[1]); W = rig.solve(pose, root); d = np.mean([foot(l, W) for l in rig.legs], 0)
        for l in rig.legs:
            best = None; up, lo = l["up"], l["low"]; keep_ = np.array(pose[up]), np.array(pose[lo])
            for x in np.arange(-40, 41, 8.0) + x0[up]:
                for y in np.arange(-60, 61, 12.0) + x0[lo]:
                    pose[lo] = np.array([y, 0, 0])
                    for z in np.arange(44, -70, -4.0):
                        pose[up] = np.array([x, 0, z]); W = rig.solve(pose, root)
                        if _low(rig, W, [l["part"], rig.j[lo]["part"]]) < .08: break
                    e = foot(l, W) - d; c = float(np.hypot(e[0], e[2])) + .004 * abs(x - x0[up]) + .003 * abs(y - x0[lo])
                    if best is None or c < best[0]: best = (c, x, y, z)
            _, x, y, z = best; legs[up] = (float(x), 0, float(z)); legs[lo] = (float(y), 0, 0); pose[up], pose[lo] = np.array(legs[up]), np.array(legs[lo])
        W = rig.solve(pose, root); d = np.mean([foot(l, W) for l in rig.legs], 0); print([round(float(np.hypot(*(foot(l, W) - d)[[0, 2]])), 2) for l in rig.legs])
    print("LEGS =", legs); print("SHIFT =", (-round(float(d[0]), 3), -round(float(d[2]), 3)))
