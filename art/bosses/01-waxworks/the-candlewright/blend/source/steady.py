"""Touch-ups on the finished clips: the feet stay where they are while he sinks to his knees, and the apron swings out of the way of his shins."""
import numpy as np


def _frames(rig, A):
    for i in range(len(A["times"])): yield i, {j: A["joints"][j][i] for j in A["joints"]}, (np.array(A["root"]["position"][i], float), np.array(A["root"]["rotation"][i], float))


def _at(W, H): return H @ W[:3, :3].T + W[:3, 3]


def hold_feet(rig, A):
    feet = [rig.j[l["foot"]]["part"] for l in rig.legs]; prev = None
    for i, pose, (rp, rr) in _frames(rig, A):
        now = [_at(rig.solve(pose, (rp, rr))[f], rig.hull[f]) for f in feet]
        if prev is not None:
            d = []
            for a, b in zip(prev, now):
                m = (a[:, 1] < .07) & (b[:, 1] < .07)
                if m.any(): s = (b - a)[m][:, [0, 2]]; d.append(s[np.linalg.norm(s, axis=1).argmin()])
            if d: s = np.mean(d, 0); rp = rp - [s[0], 0, s[1]]; now = [n - [s[0], 0, s[1]] for n in now]
        A["root"]["position"][i] = [round(float(x), 4) for x in rp]; prev = now


def clear_apron(rig, A, joint="Apron", reach=2.7, wide=1.5, slack=2.0):
    J = np.array(rig.j[joint]["pos"], float); par = rig.j[rig.j[joint]["parent"]]["part"]; legs = [rig.j[l[k]]["part"] for l in rig.legs for k in ("low", "foot")]

    def need(pose, root):
        W = rig.solve(pose, root); I = np.linalg.inv(W[par]); P = np.concatenate([_at(I, _at(W[p], rig.hull[p])) for p in legs]); dy = J[1] - P[:, 1]; dz = J[2] - P[:, 2]; m = (np.abs(P[:, 0]) < wide) & (dy > .5) & (np.hypot(dy, dz) < reach); return float(np.degrees(np.arctan2(dz[m], dy[m])).max()) if m.any() else -90.0
    r0 = need({}, ((0, 0, 0), (0, 0, 0))); t = np.array(A["times"], float); n = np.array([need(p, r) for _, p, r in _frames(rig, A)]) - r0 + slack; x = np.array([k[0] for k in A["joints"][joint]], float); top = rig.j[joint]["limits"]["x"][1]
    for i in range(len(t)):
        dt = np.abs(t - t[i]); dt = np.minimum(dt, A["length"] - dt) if A["loop"] else dt; want = float((n - 60 * dt).max())                 # start to swing a little before the leg arrives
        A["joints"][joint][i][0] = round(float(np.clip(max(x[i], want), None, top)), 2)


def steady(rig, anims):
    hold_feet(rig, anims["death"])
    for A in anims.values(): clear_apron(rig, A)
    return anims
