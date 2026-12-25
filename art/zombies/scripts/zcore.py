"""Shared description of a zombie: rig contract, Layer/Group/Part containers, paint helpers,
teeth/shell primitives and the shading that gets baked into the atlas.  Pure numpy."""
import numpy as np
from zsdf import *

# ---------------------------------------------------------------- rig contract (ARCHITECTURE.md 10.1)
RIG = {
    "Head": ((0, 0, 4.59), (1.16, 1.16, 1.18)),
    "UpperTorso": ((0, 0, 3.21), (1.94, 1.00, 1.70)),
    "LowerTorso": ((0, 0, 2.21), (1.99, 1.00, 0.40)),
}
for _s, _x in (("Left", -1), ("Right", 1)):
    RIG[_s + "UpperArm"] = ((1.5 * _x, 0, 3.37), (1.00, 1.00, 1.24))
    RIG[_s + "LowerArm"] = ((1.5 * _x, 0, 2.78), (1.00, 1.00, 1.12))
    RIG[_s + "Hand"] = ((1.5 * _x, 0, 2.16), (0.98, 1.03, 0.32))
    RIG[_s + "UpperLeg"] = ((0.5 * _x, 0, 1.58), (0.99, 0.97, 1.36))
    RIG[_s + "LowerLeg"] = ((0.5 * _x, 0, 0.80), (0.99, 0.97, 1.30))
    RIG[_s + "Foot"] = ((0.5 * _x, 0, 0.16), (1.01, 1.00, 0.31))
PARTS = ["Head", "UpperTorso", "LowerTorso", "LeftUpperArm", "LeftLowerArm", "LeftHand",
         "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
         "RightUpperLeg", "RightLowerLeg", "RightFoot"]
# joint centres; z from the contract, x/y where the sculpt puts the limb axis
JOINTS = {"Neck": (0, 0.0, 4.0), "Waist": (0, 0, 2.4), "Shoulder": (1.15, 0, 3.8), "Elbow": (1.49, 0, 3.1),
          "Wrist": (1.49, -0.06, 2.3), "Hip": (0.48, 0, 2.0), "Knee": (0.5, 0, 1.2), "Ankle": (0.5, 0, 0.3)}
MAX_TRIS = {p: 1500 if p == "Head" else 500 for p in PARTS}
TOTAL_TRIS = 6000


class Layer:
    """One material: f(P) distance, paint(P, N, c) -> sRGB albedo (N,3).  c holds 'ao','cav','edge'."""
    def __init__(self, name, f, paint):
        self.name, self.f, self.paint = name, f, paint


class Group:
    """Layers meshed together as ONE closed surface with its own triangle budget."""
    def __init__(self, name, layers, tris, voxel=0.02, crease=55, focus=None):
        self.name, self.layers, self.tris, self.voxel, self.crease = name, layers, tris, voxel, crease
        self.focus = focus          # optional f(P)->0..1, 1 = keep more triangles here
        self.mesh = None

    def sdf(self, P):
        return np.min([l.f(P) for l in self.layers], 0).astype(F)


class Shells(Group):
    """Explicit low-poly closed shells (teeth, buttons).  mesh = (verts, faces)."""
    def __init__(self, name, layer, verts, faces, smooth=False):
        super().__init__(name, [layer], len(faces))
        self.mesh = (np.asarray(verts, F), faces)
        self.smooth = smooth


class Part:
    def __init__(self, name, groups, uv=1.0):
        self.name, self.groups, self.uv = name, groups, uv
        c, s = (np.array(a, F) for a in RIG[name])
        self.lo, self.hi = c - s * 0.5 * 1.25 - 0.17, c + s * 0.5 * 1.25 + 0.17

    @property
    def layers(self):
        return [l for g in self.groups for l in g.layers]

    def sdf(self, P):
        return np.min([l.f(P) for l in self.layers], 0).astype(F)

    def shade(self, P, N, layers=None, field=None):
        """Final baked sRGB colour at surface points P with normals N.
        field: optional fast stand-in for self.sdf used for occlusion and curvature."""
        sdf = field or self.sdf
        layers = layers or self.layers
        D = np.stack([l.f(P) for l in layers], 1)
        idx = D.argmin(1)
        occ, wsum = 0, 0
        k_ = getattr(self, "scale", 1.0)                  # bigger creatures use wider occlusion
        for t, w in ((0.03 * k_, 1.0), (0.07 * k_, 0.9), (0.14 * k_, 0.7), (0.26 * k_, 0.5)):
            occ = occ + w * np.clip((t - sdf(P + N * t)) / t, 0, 1)
            wsum += w
        ao = 1 - np.clip(occ / wsum * 1.35, 0, 1)
        h = 0.022 * k_
        lap = -6 * sdf(P)
        for a in range(3):
            e = np.zeros(3, F); e[a] = h
            lap = lap + sdf(P + e) + sdf(P - e)
        cur = lap / h                                    # >0 convex, <0 crease
        c = {"ao": ao, "edge": np.clip(cur * 1.1 - 0.12, 0, 1), "cav": np.clip(-cur * 1.6, 0, 1)}
        out = np.zeros((len(P), 3), F)
        lit = np.array([getattr(l, "lit", 0) for l in layers], F)[idx]      # eyes and teeth stay bright
        c["ao"] = c["ao"] + (1 - c["ao"]) * lit
        c["cav"] = c["cav"] * (1 - lit)
        for i, l in enumerate(layers):
            m = idx == i
            if m.any():
                out[m] = l.paint(P[m], N[m], {k: a[m] for k, a in c.items()})
        return finish(out, N, c)


def finish(rgb, N, c):
    """Hand-painted look: contact shadow, dark creases, worn light edges, light from above."""
    shade = (0.34 + 0.66 * c["ao"]) * (1 - 0.45 * c["cav"]) * (1 + 0.38 * c["edge"])
    shade = shade * (0.93 + 0.12 * N[:, 2])
    cool = np.array([0.90, 0.97, 1.06], F)               # shadows drift cold
    k = (1 - c["ao"])[:, None] * 0.5
    return np.clip(rgb * shade[:, None] * (1 - k + k * cool), 0.012, 1)


# ---------------------------------------------------------------- shells
def wedge(a, b, half_a, half_b, side, out):
    """Closed 4-sided wedge from centre a (half sizes half_a) to b.  side/out are unit axes."""
    a, b, side, out = (np.asarray(q, F) for q in (a, b, side, out))
    V = []
    for c, h in ((a, half_a), (b, half_b)):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            V.append(c + side * h[0] * sx + out * h[1] * sy)
    Q = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    T = [t for q in Q for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
    V = np.array(V)
    # orient outward
    ctr = V.mean(0)
    f0 = T[0]
    n = np.cross(V[f0[1]] - V[f0[0]], V[f0[2]] - V[f0[0]])
    if n @ (V[f0[0]] - ctr) < 0:
        T = [(t[0], t[2], t[1]) for t in T]
    return V, T


def shells(name, pieces, layer, smooth=False):
    V, T, n = [], [], 0
    for a, t in pieces:
        V.append(a); T += [tuple(i + n for i in f) for f in t]; n += len(a)
    return Shells(name, layer, np.concatenate(V), T, smooth)


# ---------------------------------------------------------------- paint
def stains(P, col, hexcol, freq, seed, lo=0.55, hi=0.7, amt=0.8):
    return mix(col, hexrgb(hexcol)[None], step(lo, hi, fbm(P, freq, seed, 3)) * amt)


def cloth(base, seed=0, dirt="#2b241c", hem=None, hem_h=0.5, fade=0.35, stain="#3a2b1e", weave=0.05, pattern=None,
          stain_amt=0.6, mould=0.25):
    """Worn fabric.  hem: z of the hem that dirt climbs from.  pattern(P, N, col) -> col."""
    b = hexrgb(base)

    def paint(P, N, c):
        col = np.repeat(b[None], len(P), 0)
        if pattern:
            col = pattern(P, N, col)
        big = fbm(P, 2.1, seed + 3, 3)
        col = col * (0.80 + 0.42 * big)[:, None]
        grey = col.mean(1, keepdims=True)
        col = mix(col, grey * np.array([1.12, 1.08, 0.98], F), fade * step(0.45, 0.75, fbm(P, 3.3, seed + 9, 2)))
        col = stains(P, col, stain, 2.6, seed + 21, 0.54, 0.66, stain_amt)
        col = stains(P, col, "#39402f", 4.2, seed + 33, 0.60, 0.72, mould)
        col = col * (1 + weave * (noise(P, 46, seed + 5) - 0.5) * 2)[:, None]
        if hem is not None:
            k = np.clip(1 - (P[:, 2] - hem) / hem_h, 0, 1) * (0.55 + 0.9 * fbm(P, 5, seed + 40, 2))
            col = mix(col, hexrgb(dirt)[None], np.clip(k, 0, 0.9))
        col = mix(col, np.minimum(col * 1.5 + 0.05, 1), 0.55 * c["edge"])
        return col
    return paint


def skin(base="#7f8a6a", seed=0, dark="#3f4636", bruise="#54404a", blotch="#a3a37e", extra=None, vein=0.5):
    b = hexrgb(base)

    def paint(P, N, c):
        col = np.repeat(b[None], len(P), 0)
        col = col * (0.82 + 0.36 * fbm(P, 3.0, seed, 3))[:, None]
        col = stains(P, col, blotch, 3.4, seed + 4, 0.55, 0.72, 0.55)
        col = stains(P, col, bruise, 2.6, seed + 11, 0.56, 0.72, 0.60)
        col = stains(P, col, dark, 6.5, seed + 17, 0.60, 0.72, 0.55)
        vn = step(0.955, 0.995, ridge(P, 4.2, seed + 27, 2)) * step(0.4, 0.6, noise(P, 2.2, seed + 31))
        col = mix(col, hexrgb("#38404a")[None], vn * vein)
        col = mix(col, np.minimum(col * 1.35 + 0.04, 1), 0.6 * c["edge"])
        if extra:
            col = extra(P, N, c, col)
        return col
    return paint


def flat(base, seed=0, var=0.25, freq=5, edge=0.5, grime="#231d17", grime_amt=0.5):
    b = hexrgb(base)

    def paint(P, N, c):
        col = np.repeat(b[None], len(P), 0) * (1 - var / 2 + var * fbm(P, freq, seed, 2))[:, None]
        col = stains(P, col, grime, freq * 0.8, seed + 7, 0.5, 0.7, grime_amt)
        return mix(col, np.minimum(col * 1.5 + 0.06, 1), edge * c["edge"])
    return paint


# ---------------------------------------------------------------- cloth shape helpers
def folds(P, seed, amp=0.02, freq=(3.0, 3.0, 6.5)):
    return amp * (fbm(P, freq, seed, 2) - 0.5) * 2


def creases(P, z0, half, amp, seed, freq=34, tilt=0.35):
    """Bunched horizontal wrinkles around height z0."""
    w = np.exp(-((P[:, 2] - z0) / half) ** 2)
    ph = P[:, 2] * freq + tilt * freq * P[:, 0] * 0.5 + 5 * noise(P, 2.7, seed)
    return amp * w * np.sin(ph)


def ragged(P, c, z, depth=0.12, teeth=9, seed=0, jag=0.6):
    """Height of a torn hem at each point, varying round axis c=(x,y)."""
    a = np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]) / (2 * np.pi)
    saw = np.abs(((a * teeth + 0.37 * seed) % 1.0) * 2 - 1)
    q = np.stack([np.cos(a * 2 * np.pi), np.sin(a * 2 * np.pi), np.full_like(a, seed * 1.7)], 1).astype(F)
    big = noise(q, 1.6, seed + 60)
    return z + depth * (jag * saw * (0.35 + 1.1 * noise(q, 2.9, seed + 61)) + (1 - jag) * big * 1.4 - 0.4)


def side_of(name):
    return -1 if name.startswith("Left") else 1
