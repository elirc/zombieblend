"""Helpers for The Lamprey Queen: wet skin and rope paints, nets, coils, arms that reach for a point, and a net train that lies flat on the floor."""
from kit import *
import mesh as M
import motion

A = lambda *a: np.array(a, float)
sn, cs, pi = np.sin, np.cos, np.pi


# ---------------------------------------------------------------- paint
def eel(back="#27323a", flank="#625d3e", belly="#cbbb95", spot="#141b20", vein="#a3955f", k=1.0, seed=0, middle=None, front=(0, 1, 0), shell="#c9c0a4", crust=.0, reach=.52, tide=0.0):
    """Wet, marbled lamprey skin: dark along the back, pale down the front, with leopard blotches that run together.  middle(P) -> centre line points."""
    H = lambda h: hexrgb(h)[None]; fr = unit(np.asarray(front, F))

    def paint(P, N, c):
        Q = P / F(k); d = unit(P - middle(P)) if middle else N; f = d @ fr + .16 * (fbm(Q, 1.1, seed + 1, 3) - .5) * 2
        col = mix(fillcol(P, back), H(flank), step(-.45, .25, f)); col = mix(col, H(belly), step(.25, .80, f) * .92)
        w = np.stack([noise(Q, 1.4, seed + 20 + i) for i in range(3)], 1) - .5; d1, gap, cid = cells(Q + w * .7, (1.15, 1.15, .75), seed + 5)
        blot = step(.50, .36, d1 - .20 * cid) * step(.95, .35, f); col = mix(col, H(spot), blot * .80); net = step(.12, .05, gap) * step(.8, .1, f) * .45; col = mix(col, H(vein), net)
        col = col * (.80 + .42 * fbm(Q, (3.2, 3.2, 1.4), seed + 9, 3))[:, None]
        s = step(.62, .74, fbm(Q, (5.5, 5.5, 1.1), seed + 13, 2)); col = mix(col, np.minimum(col * 1.7 + .06, 1), s * .45)                                  # wet streaks
        if crust: b = RECIPES["barnacle"](base="#465049", shell=shell, amount=crust, seed=seed + 3)(Q * .8, N, c); m = step(.52, .60, fbm(Q, .62, seed + 31, 3) + .10 * np.clip(-f, 0, 1)); col = mix(col, b, m)
        col = mix(col, H("#101617"), .62 * c["cav"]); return mix(col, H("#c9cbb8"), .45 * c["edge"])
    return paint


def twisted(st, pts, base="#93815a", dark="#2b241a", twist=2.6, seed=0):
    """Rope paint that turns round a bent rope: the lay follows the nearest point of the path."""
    S = np.asarray(pts, F); D = np.r_[S[1:] - S[:-1], S[-1:] - S[-2:-1]]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))].astype(F); H = lambda h: hexrgb(h)[None]

    def paint(P, N, c):
        i = np.concatenate([((P[a:a + 4000, None] - S[None]) ** 2).sum(2).argmin(1) for a in range(0, len(P), 4000)]); d = unit(D[i]); t = L[i] + ((P - S[i]) * d).sum(1); u = unit(np.cross(d, v(.31, .2, .93))); w = np.cross(d, u); q = P - S[i]; an = np.arctan2((q * w).sum(1), (q * u).sum(1)) / (2 * np.pi)
        z = np.abs(((t * twist + an * 3) % 1) - .5) * 2; col = mix(fillcol(P, base), H(dark), step(.45, .12, z) * .85) * (.75 + .5 * noise(P, 5, seed))[:, None]; col = mix(col, H("#3d4a28"), step(.55, .72, fbm(P, 1.3, seed + 2, 2)) * .55); return mix(col, H("#171411"), .5 * c["cav"])
    return paint


# ---------------------------------------------------------------- shapes
def coil(c, axis, r1, r2, r, turns, n=14, m=5, tilt=0.0, seed=0, wob=.05):
    """Rope wound `turns` times round an axis, from radius r1 to r2; the ends are tucked in.  -> path"""
    c, axis = np.asarray(c, float), unit(np.asarray(axis, float)); B = np.asarray(frame(axis), float); k = int(turns * n); rnd = np.random.default_rng(seed); out = []
    for i in range(k + 1):
        t = i / k; a = 2 * pi * turns * t; q = r1 + (r2 - r1) * t; e = 1 - .16 * (i in (0, k)); h = (t - .5) * turns * r * 2.05 + wob * sn(a * 1.7 + seed) + tilt * cs(a); out.append(c + B @ A(q * e * cs(a), q * e * sn(a), h))
    return np.array(out)


def ropemesh(path, r, m=5): return M.sweep(path, [r] * len(path), m)


def netlines(a, b, wa, wb, cells_=4, rows=2, holes=(), seed=0, up=(0, 0, 1)):
    """Diamond net between the cross lines at a and b (points on the middle line), half widths wa and wb.  holes: (row, column) of diamonds that are torn open.
    -> zigzag cords as paths, left edge, right edge"""
    a, b, up = (np.asarray(q, float) for q in (a, b, up)); rnd = np.random.default_rng(seed); G = {}
    for i in range(2 * rows + 1):
        t = i / (2 * rows); w = wa + (wb - wa) * t; us = np.linspace(-1, 1, cells_ + 1) if i % 2 == 0 else (np.arange(cells_) + .5) * 2 / cells_ - 1
        for k, u in enumerate(us): G[i, k] = a + (b - a) * t + A(w * u, 0, 0) + up * (rnd.uniform(-.02, .04) if i % 2 else 0)
    out = []
    for k in range(cells_):
        for s in (0, 1):                                                                 # from the corner left or right of a diamond, zigzag down to the end
            q = [G[i, k + s] if i % 2 == 0 else G[i, k] for i in range(2 * rows + 1)]; run = [q[0]]
            for i in range(2 * rows):
                if (i // 2, k) in holes and rnd.random() < .7:
                    if len(run) > 1: out.append(run)
                    run = [q[i + 1]]
                else: run.append(q[i + 1])
            if len(run) > 1: out.append(run)
    edge = lambda k: [G[i, k] for i in range(0, 2 * rows + 1, 2)]; return out, edge(0), edge(cells_)


def blade(p, d, side, L, w, bend=(0, 0, 0), n=4, thick=.05, curl=.0, seed=0):
    """Kelp frond: a sheet that widens and tapers, wavy at the rims."""
    p, d, s = np.asarray(p, float), unit(np.asarray(d, float)), unit(np.asarray(side, float)); b = np.asarray(bend, float); rnd = np.random.default_rng(seed); ph = rnd.uniform(0, 6); f = np.cross(d, s); rows = []
    for i in range(n + 1):
        t = i / n; c = p + d * L * t + b * t * t; q = w * (.42 + 1.15 * t - 1.35 * t * t) if i < n else .06 * w; k = f * w * .32 * sn(ph + t * 5.2) + s * curl * t * t; rows.append([c + k - s * q, c - k * .4 + f * .12 * w, c + k + s * q])
    return M.sheet(rows, [thick] * n + [thick * .7])


def barnacles(f, lo, hi, n, r=(.16, .34), seed=0, where=None, gap=.30, k=6):
    """Barnacles scattered over a surface.  -> mesh, paint (ribbed walls, pale worn rims, black mouths)"""
    P, N = scatter(f, lo, hi, n, seed, where, gap); rnd = np.random.default_rng(seed + 1); out = None; I = []
    for i, (p, q) in enumerate(zip(P, N)):
        R = rnd.uniform(*r) * (1 if i % 4 else 1.25); h = R * rnd.uniform(.80, 1.15); u = unit(q + rnd.normal(size=3) * .16); c = p - u * .05; out = M.lathe(c, p + u * h, [(0, R), (.55, R * .80), (1, R * .50), (.60, R * .26)], k, phase=rnd.uniform()) + out; I.append((c, u, R, h))
    C, U = np.array([q[0] for q in I], F), np.array([q[1] for q in I], F); RR, HH = np.array([q[2] for q in I], F), np.array([q[3] for q in I], F); H = lambda h: hexrgb(h)[None]

    def paint(P, N, c):
        d = P[:, None] - C[None]; i = np.linalg.norm(d, axis=2).argmin(1) if len(P) < 60000 else np.concatenate([np.linalg.norm(P[a:a + 40000, None] - C[None], axis=2).argmin(1) for a in range(0, len(P), 40000)]); d = P - C[i]; h = (d * U[i]).sum(1); q = d - U[i] * h[:, None]; r_ = np.linalg.norm(q, axis=1) / RR[i]; an = np.arctan2((q * np.cross(U[i], v(.3, .5, .8))).sum(1), q @ v(.7, .6, -.2)); t = np.clip(h / (HH[i] + .05), 0, 1)
        col = mix(fillcol(P, "#4c4a3c"), H("#a99f82"), step(.0, .95, t)) * (.52 + .60 * np.abs(np.sin(an * 5 + i)))[:, None] * (.8 + .4 * fbm(P, 5, 3, 2))[:, None]; col = mix(col, H("#4a5530"), step(.52, .66, fbm(P, 3.1, 8, 2)) * .6); col = mix(col, H("#c4ba9b"), step(.88, .98, t) * step(.38, .46, r_) * .7); return mix(col, H("#1b1d1c"), step(.44, .30, r_) * step(.4, .7, t))
    return out, paint


def warts(P, freq=1.9, h=.07, seed=0, cover=.5):
    """Encrustation for a shape function: rounded nodules in patches.  Subtract it from the distance."""
    d1, gap, cid = cells(P, (freq, freq, freq), seed); return (h * step(.42, .10, d1) * (.35 + .65 * cid) * step(cover, cover + .12, fbm(P, .55, seed + 7, 2) + .02)).astype(F)


def mussel(p, d, n, L=.45, w=.17):
    """One mussel shell standing out of a surface: p foot, d long axis, n flat side."""
    d, n = unit(np.asarray(d, float)), unit(np.asarray(n, float)); s = np.cross(d, n); p = np.asarray(p, float); g = [(0, .25, .5), (.35, .85, .95), (.75, 1, .8)]; R = [[p + d * L * t + s * w * a * x + n * w * .55 * b * y for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))] for t, a, b in g]; return M.loft(R + [[p + d * L * 1.04]])


# ---------------------------------------------------------------- arms that reach for a point
class Reach:
    """Two-bone arm solver in Roblox axes.  arm(W, wrist, pole, point, palm) -> angles for shoulder, elbow, wrist.  W: world matrix of the part that carries the shoulder; wrist: where the wrist should be; pole: which way the elbow points; point: direction of the fingers; palm: which way the palm faces."""
    def __init__(self, rig, side, tip, palm):
        n = "Right" if side > 0 else "Left"; self.j = (n + "UpperArm", n + "LowerArm", n + "Hand"); self.S, self.E, self.W0 = (np.array(rig.j[q]["pos"], float) for q in self.j); self.u0, self.l0 = self.E - self.S, self.W0 - self.E; self.n0 = unit(np.cross(self.u0, self.l0)); self.h0 = self._frame(np.asarray(b2r(tip), float) - self.W0, np.asarray(b2r(palm), float))

    @staticmethod
    def _frame(d, up): d = unit(d); p = np.asarray(up, float); p = p - d * (p @ d); p = unit(p); return np.stack([d, p, np.cross(d, p)], 1)

    def __call__(self, W, wrist, pole, point, palm):
        R, T = W[:3, :3], W[:3, 3]; loc = lambda q: R.T @ (np.asarray(q, float) - T); dr = lambda q: R.T @ np.asarray(q, float); g = loc(wrist) - self.S; a, b = np.linalg.norm(self.u0), np.linalg.norm(self.l0); L = float(np.clip(np.linalg.norm(g), abs(a - b) + .05, (a + b) * .998)); g = unit(g); p = dr(pole); p = unit(p - g * (p @ g))
        ca = np.clip((a * a + L * L - b * b) / (2 * a * L), -1, 1); u = g * ca + p * np.sqrt(1 - ca * ca); E = self.S + u * a; l = unit(self.S + g * L - E); n = np.cross(u, l); n = unit(n) if np.linalg.norm(n) > 1e-5 else unit(np.cross(p, g))
        B = np.stack([u, n, np.cross(u, n)], 1); u0 = unit(self.u0); B0 = np.stack([u0, self.n0, np.cross(u0, self.n0)], 1); R1 = B @ B0.T; an = lambda x, y, m: np.degrees(np.arctan2(np.cross(x, y) @ m, x @ y)); R2 = axis_rot(self.n0, an(u, l, n) - an(u0, unit(self.l0), self.n0)); RW = R @ R1 @ R2; R3 = RW.T @ self._frame(point, palm) @ self.h0.T
        return {self.j[0]: to_euler(R1), self.j[1]: to_euler(R2), self.j[2]: to_euler(R3)}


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


# ---------------------------------------------------------------- the train
def lay_net(rig, fr, times, T, loop, rope, speed=0.0, hz=90, tight=12):
    """Replaces the kit's rope simulation for this creature only: the kit takes half the width of a net for its thickness, so a wide train hovered over the floor, and it could lie on edge.
    Here a net is `thick` thick, bends little sideways, and every piece turns its flat side up as soon as it lies down."""
    N = rope["joints"]; n = len(N); P0 = np.array([rig.j[j]["pos"] for j in N] + [rope["end"]], float); R0 = np.diff(P0, axis=0); L = np.linalg.norm(R0, axis=1); R0 = R0 / L[:, None]; par = rig.j[rig.j[N[0]]["parent"]]["part"]; times = np.asarray(times, float); low = np.full(n + 1, rope.get("thick", .12)) + np.linspace(0, .02, n + 1); low[0] = 0
    m = max(int(round(T * hz)), 2); dt = T / m; at = []
    for t in np.linspace(0, T, m + 1): i = int(np.clip(np.searchsorted(times, t, "right") - 1, 0, len(times) - 2)); u = (t - times[i]) / (times[i + 1] - times[i]); a, b = fr[i], fr[i + 1]; at.append(rig.solve({j: a[2].get(j, np.zeros(3)) * (1 - u) + b[2].get(j, np.zeros(3)) * u for j in set(a[2]) | set(b[2])}, (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)))
    hook = np.array([(W[par] @ np.append(P0[0], 1))[:3] for W in at]); away = np.array([W[par][:3, :3] @ unit(np.array([0, -.25, 1.0])) for W in at]); p = P0 + (hook[0] - P0[0]); q = p.copy(); rec = np.zeros((m + 1, n + 1, 3)); block = rope.get("block", ())
    for c, i in [(-1, 0)] * hz + [(c, i) for c in range(3 if loop else 1) for i in range(m + 1)]:
        if c > 0 and i == 0: continue
        vel = np.clip(p - q, -.10, .10) * [.90, .96, .95]; g = p[:, 1] <= low + .02; vel[g] = vel[g] * [.10, 1, .10] + np.array([0, 0, speed * dt]) * .9; q = p.copy(); p = p + vel + [0, -30 * dt * dt, 0]; W = at[i]
        for r in range(tight):
            p[0] = hook[i]
            for k in range(n): d = p[k + 1] - p[k]; e = max(np.linalg.norm(d), 1e-9); w = 0 if k == 0 else .5; d = d * (e - L[k]) / e; p[k] += d * w; p[k + 1] -= d * (1 - w)
            for k in range(1, n):                                                        # a net does not fold up sideways
                s = (p[k - 1, 0] + p[k + 1, 0]) / 2 - p[k, 0]; p[k, 0] += s * .25
            for b, ctr, rad in block:                                                    # round bodies the train must not run through
                o = (W[b] @ np.append(ctr, 1))[:3]
                for k in range(1, n + 1):
                    d = p[k] - o; e = np.linalg.norm(d)
                    if e < rad: p[k] = o + (d / max(e, 1e-6)) * rad
            p[1:, 1] = np.maximum(p[1:, 1], low[1:])
        if c >= 0: rec[i] = p
    if loop: rec[0] = rec[m]
    last = [np.zeros(3)] * n; up = np.array([0, 1.0, 0])
    for t, f in zip(times, fr):
        x = min(t / dt, m); i = min(int(x), m - 1); q = rec[i] * (1 - x + i) + rec[i + 1] * (x - i); R = rig.solve(f[2], (f[0], f[1]))[par][:3, :3]; side = R @ np.array([1.0, 0, 0])
        for k, j in enumerate(N):
            d = unit(q[k + 1] - q[k]); h = np.cross(up, d); flat = np.linalg.norm(h); s = side - d * (side @ d); w = ease(flat, .15, .75); h = h / max(flat, 1e-6); s = unit(s / max(np.linalg.norm(s), 1e-6) * (1 - w) + h * w * (1 if h @ s >= 0 else -1)); s = unit(s - d * (s @ d))
            x0 = np.array([1.0, 0, 0]); B0 = np.stack([x0, R0[k], np.cross(x0, R0[k])], 1); G = np.stack([s, d, np.cross(s, d)], 1) @ B0.T; e = near(to_euler(R.T @ G), last[k]); last[k] = e; f[2][j] = e; R = G; side = s
    if loop: fr[-1][2].update({j: fr[0][2][j].copy() for j in N})


motion.drag = lay_net
