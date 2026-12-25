"""Tiny numpy software rasteriser: instant look at a Geo without starting Blender (iteration aid only)."""
import math
import numpy as np

from mm_geo import corner_normals

def look(eye, target, up=(0, 0, 1)):
    eye, target = np.array(eye, float), np.array(target, float); f = target - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); return eye, np.stack([r, np.cross(r, f), f])

def render(geos, eye, target, w=960, h=540, fov=None, ortho=None, bg=(26, 28, 34), key=(-0.35, -0.5, 0.8), ss=2, flat=False):
    """geos: list of (Geo, offset). Returns uint8 image."""
    W, H = w * ss, h * ss; img = np.tile(np.array(bg, float), (H, W, 1)); zb = np.full((H, W), 1e9)
    eye, R = look(eye, target); key = np.array(key, float); key /= np.linalg.norm(key); rim = np.array([0.5, 0.75, 0.45]); rim /= np.linalg.norm(rim)
    for g, off in geos:
        v, t, N = corner_normals(g); v = v + np.array(off); tex = (g.atlas.img.astype(float) / 255) ** 2.2; th, tw = tex.shape[:2]
        c = (v - eye) @ R.T
        if ortho: s = W / ortho; X = c[:, 0] * s + W / 2; Y = H / 2 - c[:, 1] * s; iz = np.ones(len(c))
        else:
            s = W / 2 / math.tan(math.radians(fov / 2)); z = np.maximum(c[:, 2], 0.02); X = c[:, 0] / z * s + W / 2; Y = H / 2 - c[:, 1] / z * s; iz = 1 / z
        uv = np.array(g.uv)
        for i in range(len(t)):
            a, b, d = t[i]
            if not ortho and min(c[a, 2], c[b, 2], c[d, 2]) < 0.03: continue
            x0, x1, x2 = X[a], X[b], X[d]; y0, y1, y2 = Y[a], Y[b], Y[d]
            ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if ar >= -1e-9: continue
            xa, xb = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 2, W); ya, yb = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 2, H)
            if xa >= xb or ya >= yb: continue
            px = np.arange(xa, xb) + 0.5; py = (np.arange(ya, yb) + 0.5)[:, None]
            w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / ar; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / ar; w0 = 1 - w1 - w2
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any(): continue
            wz = w0 * iz[a] + w1 * iz[b] + w2 * iz[d]
            dep = (w0 * c[a, 2] + w1 * c[b, 2] + w2 * c[d, 2]) if ortho else 1 / np.maximum(wz, 1e-9)
            m &= dep < zb[ya:yb, xa:xb]
            if not m.any(): continue
            q0, q1, q2 = (w0 * iz[a] / wz)[m], (w1 * iz[b] / wz)[m], (w2 * iz[d] / wz)[m]
            n = N[i, 0] * q0[:, None] + N[i, 1] * q1[:, None] + N[i, 2] * q2[:, None]; n /= np.linalg.norm(n, axis=1, keepdims=True)
            tu = uv[i, 0, 0] * q0 + uv[i, 1, 0] * q1 + uv[i, 2, 0] * q2; tv = uv[i, 0, 1] * q0 + uv[i, 1, 1] * q1 + uv[i, 2, 1] * q2
            col = tex[np.clip(((1 - tv) * th).astype(int), 0, th - 1), np.clip((tu * tw).astype(int), 0, tw - 1)]
            vd = -R[2]; hv = key + vd; hv = hv / np.linalg.norm(hv)
            li = 0.22 + 0.10 * n[:, 2] + 1.15 * np.maximum(n @ key, 0) + 0.45 * np.maximum(n @ rim, 0); sp = 0.18 * np.maximum(n @ hv, 0) ** 24
            o = np.ones_like(col) * li[:, None] * 0.35 if flat else col * li[:, None] + sp[:, None]
            zb[ya:yb, xa:xb][m] = dep[m]; img[ya:yb, xa:xb][m] = 255 * np.clip(o, 0, 1) ** (1 / 2.2)
    return img.reshape(h, ss, w, ss, 3).mean((1, 3)).astype(np.uint8)
