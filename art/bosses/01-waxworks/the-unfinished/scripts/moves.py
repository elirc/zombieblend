"""Clips of the Unfinished: the calipers open and shut by themselves, the bare leg limps, and it lunges to snip."""
from kit import *


def snip(rig):
    """Draws the calipers back, opens them wide, clacks them twice as a warning, then lunges and snaps them shut at the height of a player."""
    y = -.38; up, hit, T = 2.05, 2.40, 4.6; feet = motion._foot_step(rig, -1, -1.05, up - .02, hit, 3.15, 3.95)

    def body(t):
        q = tracks(t, pos=[(0, (0, y, 0)), (1.1, (.18, y - .35, .55)), (up, (.20, y - .45, .80)), (hit, (-.10, y - .95, -1.20), "in"), (3.0, (-.10, y - .90, -1.10)), (T, (0, y, 0))], rot=[(0, 0), (1.1, (4, 13, 0)), (up, (6, 17, 0)), (hit, (-9, -11, 0), "in"), (3.0, (-8, -10, 0)), (T, 0)],
                   Waist=[(0, -8), (1.1, (3, 18, 2)), (up, (7, 26, 3)), (hit, (-22, -18, 0), "in"), (3.0, (-21, -16, 0)), (T, -8)], Neck=[(0, 7), (1.1, (2, -24, 0)), (up, (0, -34, 0)), (hit, (20, 16, 0), "in"), (3.0, (19, 14, 0)), (T, 7)],
                   ArmL=[(0, (6, 0, 12)), (.6, (14, 0, 34)), (1.1, (16, -8, 30)), (up, (4, -10, 26)), (hit, (86, 0, 2), "in"), (3.0, (82, 0, 3)), (3.6, (50, 0, 14)), (T, (6, 0, 12))], ElbowL=[(0, 24), (1.1, 96), (up, 108), (hit, 7, "in"), (3.0, 10), (3.6, 50), (T, 24)], WristL=[(0, 6), (1.1, -6), (up, -12), (hit, -4), (T, 6)],
                   ArmR=[(0, (6, 0, 12)), (1.1, (30, 0, 26)), (up, (38, 0, 30)), (hit, (-34, 0, 34), "in"), (3.0, (-28, 0, 32)), (T, (6, 0, 12))], ElbowR=[(0, 24), (up, 40), (hit, 34), (T, 24)], WristR=[(0, 6), (T, 6)])
        w = float(motion.curve(t, [(0, 6), (.7, 30), (.95, 34), (1.05, 6, "in"), (1.22, 34), (1.32, 6, "in"), (1.55, 38), (up, 43), (hit - .05, 43), (hit + .05, -1, "in"), (3.1, -1), (3.7, 12), (T, 6)])[0]); q["CaliperIn"] = np.array([0, 0, w]); q["CaliperOut"] = np.array([0, 0, -w]); return q
    A, miss = bake(rig, "snip", T, motion.grid(T, (.9, 1.4), (up, hit + .12), hit), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[2.32, 2.55], events=[dict(t=0.0, name="WindUp"), dict(t=1.05, name="Clack"), dict(t=1.32, name="Clack"), dict(t=up, name="Lunge"), dict(t=hit, name="Snap"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["LeftHand", "CaliperIn", "CaliperOut"]), miss


def feel(name, t, T, pose):
    """On top of the ready clips: breathing calipers, a stiff bare arm, and a turn that shows the candle while it staggers."""
    a = 2 * np.pi * t / T; add = lambda j, *q: pose.__setitem__(j, np.asarray(pose.get(j, (0, 0, 0)), float) + np.array(q, float))
    if name == "walk":
        w = 9 + 7 * np.sin(a - 1.0); add("LeftUpperArm", 6, 0, -5); add("LeftLowerArm", 14 + 5 * np.sin(a - .8), 0, 0); add("LeftHand", -10 * np.sin(a - 1.2), 0, 4 * np.sin(a)); add("Neck", 0, 0, 3 * np.sin(a + .4)); add("RightUpperArm", 0, 0, 4)
    elif name == "slam": w = float(motion.curve(t, [(0, 6), (T * .30, 26), (T * .42, 30), (T * .48, 2, "in"), (T, 6)])[0])
    elif name == "sweep": k = t / T; w = float(motion.curve(k, [(0, 6), (.30, 40), (.52, 42), (.60, 0, "in"), (.8, 0), (1, 6)])[0])
    elif name == "stagger":
        k = float(ease(t, .28 * T, .45 * T) * (1 - ease(t, .76 * T, .96 * T))); w = 6 + 26 * k; add("Waist", 5 * k, -26 * k, 0); add("Neck", 0, 20 * k, 6 * k); add("LeftUpperArm", -30 * k, 0, -30 * k); add("RightUpperArm", -6 * k, 0, 0)
    elif name == "death": w = float(motion.curve(t / T, [(0, 6), (.15, 38), (.45, 24), (.7, 34, "in"), (.76, 22), (1, 24)])[0])
    else: return
    pose["CaliperIn"] = np.array([0, 0, w]); pose["CaliperOut"] = np.array([0, 0, -w])


def _at(W, H): return H @ W[:3, :3].T + W[:3, 3]


def hold_feet(rig, A):
    """The feet stay where they are while the body sinks to its knees (from the Candlewright's steady.py)."""
    feet = [rig.j[l["foot"]]["part"] for l in rig.legs]; prev = None
    for i in range(len(A["times"])):
        pose = {j: A["joints"][j][i] for j in A["joints"]}; rp, rr = np.array(A["root"]["position"][i], float), np.array(A["root"]["rotation"][i], float); W = rig.solve(pose, (rp, rr)); now = [_at(W[f], rig.hull[f]) for f in feet]
        if prev is not None:
            d = []
            for a, b in zip(prev, now):
                m = (a[:, 1] < .07) & (b[:, 1] < .07)
                if m.any(): s = (b - a)[m][:, [0, 2]]; d.append(s[np.linalg.norm(s, axis=1).argmin()])
            if d: s = np.mean(d, 0); rp = rp - [s[0], 0, s[1]]; now = [n - [s[0], 0, s[1]] for n in now]
        A["root"]["position"][i] = [round(float(x), 4) for x in rp]; prev = now
    return A
