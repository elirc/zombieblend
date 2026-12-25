"""Helpers for Miss Coldcatch: arms that are steered by where the blade points, sabres of ice, and spires.
The arm solver and the rotation helpers are those of The Bearkeeper (keeperlib.py), first made for Captain Undertow."""
from kit import *
import mesh as M
import motion

A = lambda *a: np.array(a, float)
sn, cs, pi = np.sin, np.cos, np.pi
Rx = lambda d: np.array(axis_rot((1, 0, 0), d), float)
Ry = lambda d: np.array(axis_rot((0, 1, 0), d), float)
Rz = lambda d: np.array(axis_rot((0, 0, 1), d), float)
H = lambda h: hexrgb(h)[None]
FX = A(-1, 1, 1)


def ray(f, o, d, far=6.0, n=90):
    """Where the ray from o (inside f) along d leaves the shape."""
    o, d = np.asarray(o, float), unit(np.asarray(d, float)); t = np.linspace(0, far, n); D = f((o + d * t[:, None]).astype(F)); i = np.nonzero(D > 0)[0]
    if not len(i): return o + d * far
    i = max(i[0], 1); lo, hi = t[i - 1], t[i]
    for _ in range(12):
        m = (lo + hi) / 2
        if f((o + d * m)[None].astype(F))[0] > 0: hi = m
        else: lo = m
    return o + d * hi


def near(a, last):
    """The spelling of three angles that lies closest to the last one, so nothing spins between two keys."""
    c = [np.asarray(a, float), np.array([a[0] + 180, 180 - a[1], a[2] + 180], float)]; c = [q + 360 * np.round((last - q) / 360) for q in c]; return min(c, key=lambda q: np.abs(q - last).sum())


def unwind(A_):
    """Same for every joint of a finished clip."""
    for j, K in A_["joints"].items():
        last = np.zeros(3); out = []
        for a in K: last = near(np.array(a, float), last); out.append([round(float(x), 2) + 0.0 for x in last])
        A_["joints"][j] = out
    return A_


def turn_to(a, b):
    """Smallest rotation that takes direction a to direction b."""
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float)); c = np.cross(a, b); s = np.linalg.norm(c)
    if s < 1e-9: return np.eye(3) if a @ b > 0 else np.array(axis_rot(unit(np.cross(a, [.3, .5, .8])), 180), float)
    return np.array(axis_rot(c / s, np.degrees(np.arctan2(s, a @ b))), float)


def dirs(keys):
    """keys [(t, direction[, ease]) ...] -> d(t), turning the short way from one to the next."""
    ts = [k[0] for k in keys]; D = [unit(A(*k[1])) for k in keys]

    def f(t):
        i = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2)); u = float(np.clip((t - ts[i]) / (ts[i + 1] - ts[i]), 0, 1)); m = keys[i + 1][2] if len(keys[i + 1]) > 2 else ""; u = u ** 2 if m == "in" else 1 - (1 - u) ** 2 if m == "out" else u if m == "lin" else u * u * (3 - 2 * u); w = float(np.arccos(np.clip(D[i] @ D[i + 1], -1, 1)))
        return D[i] if w < 1e-6 else unit(D[i] * sn((1 - u) * w) + D[i + 1] * sn(u * w))
    return f


class Reach:
    """Two-bone arm solver in Roblox axes.  (W, wrist, pole, point, palm) -> angles for shoulder, elbow, wrist.  W: world matrix of the part that carries the shoulder; wrist: where the wrist should be; pole: which way the elbow points; point: direction of the fingers, or of the handle in the fist; palm: which way the palm faces."""
    def __init__(self, rig, side, tip, palm):
        n = "Right" if side > 0 else "Left"; self.j = (n + "UpperArm", n + "LowerArm", n + "Hand"); self.S, self.E, self.W0 = (np.array(rig.j[q]["pos"], float) for q in self.j); self.u0, self.l0 = self.E - self.S, self.W0 - self.E; self.n0 = unit(np.cross(self.u0, self.l0)); self.h0 = self._frame(np.asarray(b2r(tip), float) - self.W0, np.asarray(b2r(palm), float))

    @staticmethod
    def _frame(d, up): d = unit(d); p = np.asarray(up, float); p = p - d * (p @ d); p = unit(p); return np.stack([d, p, np.cross(d, p)], 1)

    def __call__(self, W, wrist, pole, point, palm):
        R, T = W[:3, :3], W[:3, 3]; loc = lambda q: R.T @ (np.asarray(q, float) - T); dr = lambda q: R.T @ np.asarray(q, float); g = loc(wrist) - self.S; a, b = np.linalg.norm(self.u0), np.linalg.norm(self.l0); L = float(np.clip(np.linalg.norm(g), abs(a - b) + .05, (a + b) * .998)); g = unit(g); p = dr(pole); p = unit(p - g * (p @ g))
        ca = np.clip((a * a + L * L - b * b) / (2 * a * L), -1, 1); u = g * ca + p * np.sqrt(1 - ca * ca); E = self.S + u * a; l = unit(self.S + g * L - E); n = np.cross(u, l); n = unit(n) if np.linalg.norm(n) > 1e-5 else unit(np.cross(p, g))
        B = np.stack([u, n, np.cross(u, n)], 1); u0 = unit(self.u0); B0 = np.stack([u0, self.n0, np.cross(u0, self.n0)], 1); R1 = B @ B0.T; an = lambda x, y, m: np.degrees(np.arctan2(np.cross(x, y) @ m, x @ y)); R2 = axis_rot(self.n0, an(u, l, n) - an(u0, unit(self.l0), self.n0)); RW = R @ R1 @ R2; R3 = RW.T @ self._frame(point, palm) @ self.h0.T
        return {self.j[0]: to_euler(R1), self.j[1]: to_euler(R2), self.j[2]: to_euler(R3)}


# ---------------------------------------------------------------- ice
class Sabre:
    """A blade of ice that ran down an arm.  w, tip: from the wrist to the point.  e: the side with the edge.  bow: how far it bulges towards the edge.
    notch: (from, to, share of the edge that is left) where a piece broke out."""
    def __init__(self, w, tip, e, width=1.3, bow=.55, thick=.26, seed=0, notch=None, n=12):
        self.w, self.tip = A(*w), A(*tip); d = self.tip - self.w; self.L = float(np.linalg.norm(d)); self.d = d / self.L; e = A(*e); self.e = unit(e - self.d * (e @ self.d)); self.n = np.cross(self.d, self.e); self.width, self.bow, self.th, self.notch = width, bow, thick, notch; self.seed = seed; self.m = n

    def mid(self, t): return self.w + self.d * self.L * t + self.e * self.bow * float(np.sin(pi * np.clip(t, 0, 1)) ** .8)
    def wide(self, t): return self.width * float(np.interp(t, [0, .08, .20, .36, .55, .75, .90, 1], [.50, .74, .96, 1.0, .88, .62, .34, .02]))

    def mesh(self):
        g = np.random.default_rng(self.seed); R = []; T = np.unique(np.r_[np.linspace(0, .97, self.m), [q for q in (self.notch or ())[:2]]])
        for i, t in enumerate(T):
            c, w = self.mid(t), self.wide(t); h = self.th * float(np.interp(t, [0, .3, .8, 1], [1.25, 1.0, .62, .25])); k = .62 * g.uniform(.90, 1.10)
            if self.notch and self.notch[0] <= t <= self.notch[1]: k *= self.notch[2]
            r = .12 + g.uniform(-.05, .05); R.append([c + self.e * w * k, c + self.e * w * r + self.n * h, c - self.e * w * .40 * g.uniform(.9, 1.15) + self.n * h * .35, c - self.e * w * .40 * g.uniform(.9, 1.15) - self.n * h * .35, c + self.e * w * r - self.n * h])
        return M.loft(R + [[self.tip]])

    def vein(self, t0=.12, t1=.80, k=9, r=.10, seed=1):
        """The crack of light along its ridge: shows on both faces."""
        g = np.random.default_rng(seed); R = []
        for i, t in enumerate(np.linspace(t0, t1, k)):
            c, w = self.mid(t), self.wide(t); h = self.th * float(np.interp(t, [0, .3, .8, 1], [1.25, 1.0, .62, .25])) + .035; c = c + self.e * (w * .12 + (.10 if i % 2 else -.10) * w * g.uniform(.6, 1.2)); q = r * float(np.sin(pi * (i + .6) / (k + .2)) ** .6)
            R.append([c + self.e * q, c + self.n * h, c - self.e * q, c - self.n * h])
        return M.loft([[self.mid(t0 - .05) + self.e * self.wide(t0) * .12]] + R + [[self.mid(t1 + .06) + self.e * self.wide(t1) * .12]])

    def drips(self, ts, L=1.1, r=.16, out=.42, seed=3):
        """Run-off that froze along the back of the blade, all of it pointing the way it ran."""
        g = np.random.default_rng(seed); m = None
        for i, t in enumerate(ts): c = self.mid(t) - self.e * self.wide(t) * .30; l = L * g.uniform(.65, 1.3); m = M.shard(c - self.d * .15, c + self.d * l - self.e * out * g.uniform(.7, 1.3), r * g.uniform(.8, 1.25), 4, seed + i) + m
        return m

    def local(self, P):
        """-> 0..1 along it, studs from its middle towards the edge, studs off its flat side"""
        q = P - self.w.astype(F); t = q @ self.d.astype(F) / self.L; return t, q @ self.e.astype(F) - self.bow * np.maximum(np.sin(pi * np.clip(t, 0, 1)), 0) ** .8, q @ self.n.astype(F)


def spires(rows, n=5, seed=0):
    """rows: (foot, height or tip, radius).  Icicles that grew while she hung head down, so they all stand upright."""
    m = None
    for i, (p, h, r) in enumerate(rows): p = A(*p); m = M.shard(p, p + (A(0, 0, h) if np.isscalar(h) else A(*h)), r, n, seed + i) + m
    return m
