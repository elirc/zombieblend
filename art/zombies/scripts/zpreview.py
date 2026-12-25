"""DEV ONLY: quick look at the sculpt by sphere tracing (system Python + PIL, no Blender).
usage: python zpreview.py <variant> <out.png> <view,view..> [Part,Part..] [px-per-stud]"""
import sys, time, importlib
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from zsdf import *
import zcore

VIEWS = {"front": (0, 4), "side": (90, 3), "back": (180, 4), "tq": (-32, 8), "tq2": (35, 8), "low": (-20, -14), "top": (0, 70)}


def prep(p, vox):
    G, lo = sample_grid(p.sdf, p.lo, p.hi, vox)
    p.field = lambda P: tri(G, lo, vox, P)
    return p


def trace(parts, yaw, pitch, ppu, ctr, W, H):
    """yaw 0 looks at the face (+Y side)."""
    R = rot(0, 0, 180 + yaw) @ rot(-pitch, 0, 0)
    right, fwd, up = R[:, 0], R[:, 1], R[:, 2]
    xs = (np.arange(W) - W / 2 + .5) / ppu
    ys = (H / 2 - np.arange(H) - .5) / ppu
    X, Y = np.meshgrid(xs, ys)
    O = (np.asarray(ctr, F) + X.reshape(-1, 1) * right + Y.reshape(-1, 1) * up - fwd * 5).astype(F)
    key, rim = unit(np.array([(right * -.55 + up * .75 - fwd * .75)]))[0], unit(np.array([(right * .8 + up * .4 + fwd * .75)]))[0]

    def one(p):
        c, h = (p.lo + p.hi) / 2, (p.hi - p.lo) / 2
        # ray/box
        inv = 1 / np.where(np.abs(fwd) < 1e-6, 1e-6, fwd)
        t1, t2 = (p.lo - O) * inv, (p.hi - O) * inv
        tn, tf = np.minimum(t1, t2).max(1), np.maximum(t1, t2).min(1)
        idx = np.nonzero(tf > tn)[0]
        t, tmax = tn[idx].copy(), tf[idx]
        live = np.arange(len(idx)); hit = np.zeros(len(idx), bool)
        for _ in range(70):
            if not len(live): break
            d = p.field(O[idx[live]] + fwd * t[live, None])
            hit[live[d < .0025]] = True
            t[live] += np.maximum(d, .002) * .8
            live = live[(d >= .0025) & (t[live] < tmax[live])]
        idx, t = idx[hit], t[hit]
        if not len(idx): return idx, t, np.zeros((0, 3), F)
        P = O[idx] + fwd * t[:, None]
        N = unit(grad(p.field, P, .008))
        col = p.shade(P, N, field=p.field) ** 2.2
        L = 1.5 * np.clip(N @ key, 0, 1)[:, None] * np.array([1.05, .95, .8]) + .9 * np.clip(N @ rim, 0, 1)[:, None] * np.array([.55, .75, 1.1]) + np.array([.24, .26, .30])
        return idx, t, (col * L).astype(F)
    Z = np.full(W * H, 1e9, F); C = np.tile(np.array([.012, .016, .022], F), (W * H, 1))
    with ThreadPoolExecutor(3) as ex:
        for idx, t, col in ex.map(one, parts):
            m = t < Z[idx]; Z[idx[m]] = t[m]; C[idx[m]] = col[m]
    return (np.clip(C, 0, 1) ** (1 / 2.2)).reshape(H, W, 3)


if __name__ == "__main__":
    from PIL import Image
    variant, out, views = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
    only = sys.argv[4].split(",") if len(sys.argv) > 4 and sys.argv[4] != "all" else None
    ppu = float(sys.argv[5]) if len(sys.argv) > 5 else 110
    t0 = time.time()
    parts = importlib.import_module("zvariants").build(variant)
    parts = [parts[n] for n in (only or zcore.PARTS)]
    vox = max(.014, 1.6 / ppu)
    with ThreadPoolExecutor(3) as ex: list(ex.map(lambda p: prep(p, vox), parts))
    print("grids", round(time.time() - t0, 1))
    lo, hi = np.min([p.lo for p in parts], 0), np.max([p.hi for p in parts], 0)
    if not only: lo, hi = np.array([-2.15, -.9, -.1]), np.array([2.15, .9, 5.6])
    W, H = int(max(hi[0] - lo[0], hi[1] - lo[1]) * ppu), int((hi[2] - lo[2]) * ppu)
    ims = [trace(parts, *VIEWS[n], ppu, (lo + hi) / 2, W, H) for n in views]
    im = (np.concatenate(ims, 1) * 255).astype(np.uint8)
    Image.fromarray(im).save(out); print(out, im.shape, round(time.time() - t0, 1), "s")
