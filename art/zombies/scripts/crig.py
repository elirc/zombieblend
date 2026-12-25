"""Rigs and keyframe data for creatures.  Pure numpy.

All rig maths is in ROBLOX axes (x right, y up, z back; the creature faces -z), which are also the GLB's axes.
Sculpting uses Blender axes; b2r / r2b convert.  Angles are degrees, CFrame.Angles order: R = Rx * Ry * Rz.
World matrix of a part = world(parent part) * T(joint) * R(angles) * T(-joint), every part at identity in the rest pose.
"""
import numpy as np


def b2r(p):
    p = np.asarray(p, float); return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)


def r2b(p):
    p = np.asarray(p, float); return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


C_BR = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])          # blender -> roblox, 4x4


def euler(a):
    x, y, z = np.radians(a); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return X @ Y @ Z


def to_euler(R):
    y = np.arcsin(np.clip(R[0, 2], -1, 1))
    return np.degrees([np.arctan2(-R[1, 2], R[2, 2]), y, np.arctan2(-R[0, 1], R[0, 0])])


def mat(R, t=(0, 0, 0)):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M


class Rig:
    """joints: list of dict(name, parent joint or None, part, pos (Roblox), limits {axis: (lo, hi)})"""
    def __init__(self, joints):
        self.j = {q["name"]: q for q in joints}; self.order = [q["name"] for q in joints]
        self.by_part = {q["part"]: q["name"] for q in joints}

    def solve(self, pose, root=((0, 0, 0), (0, 0, 0)), upto=None):
        """pose {joint: (rx, ry, rz)} -> {part: 4x4 world matrix}.  Root rotates about the first joint's position."""
        W = {}
        for n in self.order:
            q = self.j[n]; p = np.asarray(q["pos"], float); a = pose.get(n, (0, 0, 0))
            if q["parent"] is None:
                a = np.asarray(root[1], float) + np.asarray(a, float); M = mat(np.eye(3), p + np.asarray(root[0], float)) @ mat(euler(a)) @ mat(np.eye(3), -p)
            else:
                M = W[self.j[q["parent"]]["part"]] @ mat(np.eye(3), p) @ mat(euler(a)) @ mat(np.eye(3), -p)
            W[q["part"]] = M
            if n == upto: break
        return W

    def check_limits(self, anims):
        bad = []
        for an, A in anims.items():
            for n, ks in A["joints"].items():
                k = np.array(ks); L = self.j[n]["limits"]
                for i, ax in enumerate("xyz"):
                    lo, hi = L[ax]
                    if k[:, i].min() < lo - .01 or k[:, i].max() > hi + .01: bad.append("%s %s.%s %.1f..%.1f outside %g..%g" % (an, n, ax, k[:, i].min(), k[:, i].max(), lo, hi))
        return bad


def solve_leg(rig, parent_world, up, low, foot, target, foot_rot, guess):
    """Angles for a three-piece leg so the ankle joint lands on `target` (world) and the foot has world rotation foot_rot."""
    H, K, A = (np.asarray(rig.j[n]["pos"], float) for n in (up, low, foot)); T = (np.linalg.inv(parent_world) @ np.append(target, 1))[:3]

    def ankle(q):
        R1 = euler((q[0], 0, q[1])); k = H + R1 @ (K - H); return k + R1 @ euler((q[2], 0, 0)) @ (A - K)
    q = np.array(guess, float); L = np.linalg.norm(K - H) + np.linalg.norm(A - K); d = T - H; n = np.linalg.norm(d); short = 0
    if n > L * .997: short = n - L * .997; T = H + d / n * L * .997
    for _ in range(40):
        r = ankle(q) - T
        if np.abs(r).max() < 1e-5: break
        J = np.stack([(ankle(q + e) - ankle(q - e)) / .02 for e in np.eye(3) * .01], 1)
        q = q - np.clip(np.linalg.solve(J.T @ J + 1e-7 * np.eye(3), J.T @ r), -12, 12)
    R = parent_world[:3, :3] @ euler((q[0], 0, q[1])) @ euler((q[2], 0, 0))
    return {up: (q[0], 0, q[1]), low: (q[2], 0, 0), foot: tuple(to_euler(R.T @ foot_rot))}, q, short + float(np.abs(ankle(q) - T).max())


def ease(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def curve(t, keys):
    """Smooth keyed value: keys = [(time, value or tuple)], eased between keys."""
    ts = [k[0] for k in keys]; vs = [np.asarray(k[1], float) for k in keys]
    if t <= ts[0]: return vs[0]
    for i in range(len(ts) - 1):
        if t <= ts[i + 1]: return vs[i] + (vs[i + 1] - vs[i]) * ease(t, ts[i], ts[i + 1])
    return vs[-1]


def sample(anim, t):
    """Linear playback of the JSON data, exactly as game code would do it. -> pose, root"""
    ts = np.array(anim["times"]); t = t % anim["length"] if anim["loop"] else min(max(t, 0), anim["length"])
    i = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2)); u = (t - ts[i]) / (ts[i + 1] - ts[i])
    lerp = lambda k: tuple(np.array(k[i]) * (1 - u) + np.array(k[i + 1]) * u)
    return {n: lerp(k) for n, k in anim["joints"].items()}, (lerp(anim["root"]["position"]), lerp(anim["root"]["rotation"]))
