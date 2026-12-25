"""Motion checks on an exported creature: plays the JSON keyframes on the GLB's own vertices (no Blender, no sculpt code).
Reports foot sliding, ground penetration, joint-limit use, overlap left at every joint, and how deep unrelated parts cut into each other."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crig, cglb


class Solid:
    """Inside test and depth for one closed mesh, by a voxel grid of the generalised winding number."""
    def __init__(self, V, T, vox):
        self.lo = V.min(0) - vox * 2; self.vox = vox; n = np.ceil((V.max(0) + vox * 2 - self.lo) / vox).astype(int) + 1
        ax = [self.lo[i] + vox * np.arange(n[i]) for i in range(3)]; ins = np.zeros(n, bool); A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
        Y, Z = np.meshgrid(ax[1] + 1.7e-4, ax[2] + 2.3e-4, indexing="ij"); cnt = np.zeros(n, int)                     # +x ray parity, signed
        for a, b, c in zip(A, B, C):
            j0, j1 = np.searchsorted(ax[1], [min(a[1], b[1], c[1]) - vox, max(a[1], b[1], c[1]) + vox]); k0, k1 = np.searchsorted(ax[2], [min(a[2], b[2], c[2]) - vox, max(a[2], b[2], c[2]) + vox])
            y, z = Y[j0:j1, k0:k1], Z[j0:j1, k0:k1]; d = (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])
            if abs(d) < 1e-12 or not y.size: continue
            u = ((y - a[1]) * (c[2] - a[2]) - (z - a[2]) * (c[1] - a[1])) / d; w = ((b[1] - a[1]) * (z - a[2]) - (b[2] - a[2]) * (y - a[1])) / d; m = (u >= 0) & (w >= 0) & (u + w <= 1)
            if not m.any(): continue
            x = a[0] + u * (b[0] - a[0]) + w * (c[0] - a[0]); jj, kk = np.nonzero(m); ii = np.clip(np.ceil((x[m] - self.lo[0]) / vox).astype(int), 0, n[0] - 1); np.add.at(cnt, (ii, jj + j0, kk + k0), 1 if d > 0 else -1)
        ins = np.cumsum(cnt, 0) != 0; d = np.where(ins, 9.0, 0.0)                                                     # chamfer distance inside
        for _ in range(2):
            for ax_ in range(3):
                for rev in (False, True):
                    q = np.flip(d, ax_) if rev else d; q = np.moveaxis(q, ax_, 0)
                    for i in range(1, len(q)): np.minimum(q[i], q[i - 1] + vox, out=q[i])
        self.d = d; self.n = n

    def depth(self, P):
        i = np.round((P - self.lo) / self.vox).astype(int); ok = ((i >= 0) & (i < self.n)).all(1); out = np.zeros(len(P)); q = i[ok]; out[ok] = self.d[q[:, 0], q[:, 1], q[:, 2]]; return out


def check(path, feet, sole=.10, vox=.06, near=(), verbose=True, rest_ok=.10):
    """feet: parts that touch the ground.  near: extra pairs of parts allowed to touch (they are neighbours by design)."""
    ms, _, _ = cglb.load(path); js = json.load(open(os.path.splitext(path)[0] + ".json")); on = {n: m["ridesOn"] for n, m in js["meshes"].items()}; bad = []
    rig = crig.Rig([dict(name=q["name"], parent=q["parent"], part=q["part"], pos=q["position"], limits=q["limitsDegrees"]) for q in js["joints"]])
    solid = {n: Solid(ms[n][0], ms[n][1], vox) for n in ms}; par = {q["part"]: (rig.j[q["parent"]]["part"] if q["parent"] else None) for q in rig.j.values()}
    print(js["asset"], "motion")
    # a ball round every joint must sit inside both neighbours, then no rotation can open a gap
    ov = []
    for q in rig.j.values():
        if not q["parent"]: continue
        hinge = max(abs(x) for ax in "yz" for x in q["limits"][ax]) <= 8                     # nearly pure x hinges may share their volume anywhere along the axis
        p = np.array(q["pos"], float) + np.outer(np.linspace(-.8, .8, 33) if hinge else [0], [1, 0, 0]); a, b = solid[q["part"]].depth(p), solid[par[q["part"]]].depth(p); i = np.argmax(np.minimum(a, b)); a, b = a[i], b[i]; ov.append((round(float(min(a, b)), 2), q["name"]))
        if min(a, b) <= 0: bad.append("joint %s is not inside both parts (%.2f %.2f)" % (q["name"], a, b))
    print("  smallest shared radius at a joint: " + ", ".join("%s %.2f" % (n, r) for r, n in sorted(ov)[:4]))
    bad += rig.check_limits(js["animations"]); rel = lambda a, b: a == b or par.get(a) == b or par.get(b) == a or (par.get(a) and par.get(a) == par.get(b)) or par.get(par.get(a)) == b or par.get(par.get(b)) == a
    sub = {n: np.unique(np.round(ms[n][0], 3), axis=0) for n in ms}; bones = sorted(set(on.values())); hold = lambda b: [n for n in ms if on[n] == b]
    for an, A in js["animations"].items():
        sp = A.get("groundSpeed", 0); ts = np.linspace(0, A["length"], int(A["length"] * 40) + 1); low = 9; lowp = None; slide = {}; prev = {}; deep = {}; stance = {f: 0 for f in feet}; tall = 0; front = 0
        for t in ts:
            pose, root = crig.sample(A, t if not A["loop"] else min(t, A["length"] - 1e-6)); W = rig.solve(pose, root)
            for n in ms:
                y = (sub[n] @ W[on[n]][1, :3] + W[on[n]][1, 3]); m = y.min(); tall = max(tall, y.max())
                if m < low: low, lowp = m, (n, round(float(t), 2))
            front = min(front, min((sub[n] @ W[on[n]][2, :3] + W[on[n]][2, 3]).min() for n in ms if on[n].startswith(("Head", "Jaw"))))
            for f in feet:                                                      # vertices of the sole that are down in two consecutive samples must not move over the ground
                p = sub[f] @ W[f][:3, :3].T + W[f][:3, 3]; p[:, 2] -= sp * t; down = p[:, 1] < .06
                if f in prev:
                    both = down & prev[f][1]; both &= (np.abs(p[:, 1] - prev[f][0][:, 1]) < .004)
                    if both.any():
                        slide.setdefault(f, []).append(np.linalg.norm((p - prev[f][0])[both][:, [0, 2]], axis=1).min()); stance[f] += 1
                prev[f] = (p, down)
            if int(round(t * 40)) % 4 == 0:
                for a in bones:
                    for b in bones:
                        if rel(a, b) or (a, b) in near or (b, a) in near: continue
                        M = np.linalg.inv(W[b]) @ W[a]
                        for n in hold(a):
                            q = sub[n] @ M[:3, :3].T + M[:3, 3]
                            for m2 in hold(b):
                                e = solid[m2].depth(q); r0 = solid[m2].depth(sub[n]); x = float((e - r0).max())
                                if x > deep.get((n, m2), (0,))[0]: deep[(n, m2)] = (x, round(float(t), 2))
        tot = {f: sum(s) for f, s in slide.items()}; step = {f: max(s) for f, s in slide.items()}
        print("  %-10s %.2f s  lowest point %.3f (%s at %.2f s)  tallest %.2f  reach forward %.2f" % (an, A["length"], low, *lowp, tall, -front))
        print("     planted feet: worst drift per foot over the whole clip " + ", ".join("%s %.3f" % (f, tot.get(f, 0)) for f in feet) + "  (studs; worst single 1/40 s step %.4f)" % max(step.values(), default=0))
        d = sorted(((x, k, t) for k, (x, t) in deep.items() if x > .05), reverse=True)[:7]; print("     parts cutting into each other deeper than at rest: " + (", ".join("%s in %s %.2f @%.2f" % (*k, x, t) for x, k, t in d) or "none over 0.05"))
        if low < -.12 and an != "death" or low < -.35: bad.append("%s: %s goes %.2f below the ground" % (an, lowp[0], -low))
        if sp and max(tot.values(), default=0) > .10: bad.append("%s: feet slide %.3f" % (an, max(tot.values())))
    for b in bad: print("  PROBLEM", b)
    print("  MOTION", "FAIL" if bad else "PASS"); return bad


if __name__ == "__main__":
    f = ["LeftFrontPaw", "RightFrontPaw", "LeftHindPaw", "RightHindPaw"] if "hound" in sys.argv[1] else ["LeftFoot", "RightFoot"]
    sys.exit(1 if check(sys.argv[1], f) else 0)
