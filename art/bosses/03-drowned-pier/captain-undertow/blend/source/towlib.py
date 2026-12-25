"""Helpers for Captain Undertow: rope, barnacle and kelp pieces, arms that reach for a point, and the tow: a chain with a bell buoy on its end that is dragged, swung and dropped."""
from kit import *
import mesh as M
import motion
from rig import C_BR

A = lambda *a: np.array(a, float)
sn, cs, pi = np.sin, np.cos, np.pi


def twisted(st, pts, base="#93815a", dark="#2b241a", twist=2.6, seed=0):
    """Rope paint that turns round a bent rope: the lay follows the nearest point of the path."""
    S = np.asarray(pts, F); D = np.r_[S[1:] - S[:-1], S[-1:] - S[-2:-1]]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))].astype(F); H = lambda h: hexrgb(h)[None]

    def paint(P, N, c):
        i = np.concatenate([((P[a:a + 4000, None] - S[None]) ** 2).sum(2).argmin(1) for a in range(0, len(P), 4000)]); d = unit(D[i]); t = L[i] + ((P - S[i]) * d).sum(1); u = unit(np.cross(d, v(.31, .2, .93))); w = np.cross(d, u); q = P - S[i]; an = np.arctan2((q * w).sum(1), (q * u).sum(1)) / (2 * np.pi)
        z = np.abs(((t * twist + an * 3) % 1) - .5) * 2; col = mix(fillcol(P, base), H(dark), step(.45, .12, z) * .85) * (.75 + .5 * noise(P, 5, seed))[:, None]; col = mix(col, H("#3d4a28"), step(.55, .72, fbm(P, 1.3, seed + 2, 2)) * .55); return mix(col, H("#171411"), .5 * c["cav"])
    return paint


def coil(c, axis, r1, r2, r, turns, n=14, m=5, tilt=0.0, seed=0, wob=.05):
    """Rope wound `turns` times round an axis, from radius r1 to r2; the ends are tucked in.  -> path"""
    c, axis = np.asarray(c, float), unit(np.asarray(axis, float)); B = np.asarray(frame(axis), float); k = int(turns * n); rnd = np.random.default_rng(seed); out = []
    for i in range(k + 1):
        t = i / k; a = 2 * pi * turns * t; q = r1 + (r2 - r1) * t; e = 1 - .16 * (i in (0, k)); h = (t - .5) * turns * r * 2.05 + wob * sn(a * 1.7 + seed) + tilt * cs(a); out.append(c + B @ A(q * e * cs(a), q * e * sn(a), h))
    return np.array(out)


def ropemesh(path, r, m=5): return M.sweep(path, [r] * len(path), m)


def blade(p, d, side, L, w, bend=(0, 0, 0), n=4, thick=.05, curl=.0, seed=0):
    """Kelp frond: a sheet that widens and tapers, wavy at the rims."""
    p, d, s = np.asarray(p, float), unit(np.asarray(d, float)), unit(np.asarray(side, float)); b = np.asarray(bend, float); rnd = np.random.default_rng(seed); ph = rnd.uniform(0, 6); f = np.cross(d, s); rows = []
    for i in range(n + 1):
        t = i / n; c = p + d * L * t + b * t * t; q = w * (.42 + 1.15 * t - 1.35 * t * t) if i < n else .06 * w; k = f * w * .32 * sn(ph + t * 5.2) + s * curl * t * t; rows.append([c + k - s * q, c - k * .4 + f * .12 * w, c + k + s * q])
    return M.sheet(rows, [thick] * n + [thick * .7])


def warts(P, freq=1.9, h=.07, seed=0, cover=.5):
    """Encrustation for a shape function: rounded nodules in patches.  Subtract it from the distance."""
    d1, gap, cid = cells(P, (freq, freq, freq), seed); return (h * step(.42, .10, d1) * (.35 + .65 * cid) * step(cover, cover + .12, fbm(P, .55, seed + 7, 2) + .02)).astype(F)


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


def mussel(p, d, n, L=.45, w=.17):
    """One mussel shell standing out of a surface: p foot, d long axis, n flat side."""
    d, n = unit(np.asarray(d, float)), unit(np.asarray(n, float)); s = np.cross(d, n); p = np.asarray(p, float); g = [(0, .25, .5), (.35, .85, .95), (.75, 1, .8)]; R = [[p + d * L * t + s * w * a * x + n * w * .55 * b * y for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))] for t, a, b in g]; return M.loft(R + [[p + d * L * 1.04]])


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


# ---------------------------------------------------------------- the tow
B3 = C_BR[:3, :3]                                                                        # Blender -> Roblox
Rx = lambda d: np.array(axis_rot((1, 0, 0), d), float)
Ry = lambda d: np.array(axis_rot((0, 1, 0), d), float)
Rz = lambda d: np.array(axis_rot((0, 0, 1), d), float)


def turn_to(a, b):
    """Smallest rotation that takes direction a to direction b."""
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float)); c = np.cross(a, b); s = np.linalg.norm(c)
    if s < 1e-9: return np.eye(3) if a @ b > 0 else np.array(axis_rot(unit(np.cross(a, [.3, .5, .8])), 180), float)
    return np.array(axis_rot(c / s, np.degrees(np.arctan2(s, a @ b))), float)


def axis_angle(R):
    w = float(np.clip((np.trace(R) - 1) / 2, -1, 1)); a = np.arccos(w)
    if a < 1e-7: return A(0, 0, 1), 0.0
    if a > pi - 1e-4: M_ = (R + np.eye(3)) / 2; i = int(np.argmax(np.diag(M_))); return unit(M_[i]), a
    return A(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]) / (2 * np.sin(a)), a


def slerp(R0, R1, u): x, a = axis_angle(R1 @ R0.T); return np.array(axis_rot(x, np.degrees(a) * u), float) @ R0


def orbit(keys):
    """keys [(t, rotation) ...] -> R(t), turning the short way between two keys, slow at the keys."""
    ts = [k[0] for k in keys]

    def R(t):
        i = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2)); u = np.clip((t - ts[i]) / (ts[i + 1] - ts[i]), 0, 1); return slerp(keys[i][1], keys[i + 1][1], u)
    return R


def flight(keys):
    """keys [(t, (x, y, z)) ...] -> p(t) on a smooth path (cubic, with the speed taken from the neighbours)."""
    ts = np.array([k[0] for k in keys], float); P = np.array([k[1] for k in keys], float); V = np.zeros_like(P); n = len(ts)
    for i in range(1, n - 1): V[i] = (P[i + 1] - P[i - 1]) / (ts[i + 1] - ts[i - 1])

    def p(t):
        i = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, n - 2)); h = ts[i + 1] - ts[i]; u = np.clip((t - ts[i]) / h, 0, 1); a, b = u * u, u * u * u
        return P[i] * (2 * b - 3 * a + 1) + V[i] * h * (b - 2 * a + u) + P[i + 1] * (3 * a - 2 * b) + V[i + 1] * h * (b - a)
    return p


class Tow:
    """A chain from the hand to a heavy buoy with a swinging bell, all in Blender axes.
    Between the phases of a plan the buoy stands on the floor: it is pulled along when the chain is taut, rocks, and turns its eye to the pull.  A phase (t0, t1, fn) moves it by hand: fn(t, hand, start) -> (base or None for "on the floor at xy", rotation, xy).
    The chain is simulated between hand and eye, the bell is a pendulum that strikes the frame.
    `home` is where the buoy and the chain are in the first frame of the walk.  The walk is baked first; every other clip starts there and has to bring the buoy back there, so that the game can blend from one to the other."""
    def __init__(self, start, base, R0, eye, skin, bell, clearance=.10, hip=()):
        self.start, self.base, self.R0, self.eye, self.skin, self.bell = (np.asarray(q, float) for q in (start, base, R0, eye, skin, bell)); self.phases, self.floor, self.block, self.clear = [], 0.0, list(hip), clearance; self.fall = None; self.home = (self.base.copy(), self.R0.copy(), None)

    def down(self, b, R): return A(b[0], b[1], -(self.skin @ R.T)[:, 2].min())            # standing on whatever is lowest

    def __call__(self, rig, fr, times, T, loop, rope, speed=0.0, hz=160, it=14):
        N = rope["links"]; n = len(N); P0 = np.array([r2b(rig.j[j]["pos"]) for j in N] + [r2b(rig.j["Buoy"]["pos"])], float); L = np.linalg.norm(np.diff(P0, axis=0), axis=1); D0 = np.diff(P0, axis=0) / L[:, None]; full = L.sum() * .9985; hand = rig.j[rig.j[N[0]]["parent"]]["part"]; times = np.asarray(times, float); m = max(int(round(T * hz)), 2); dt = T / m
        at = []
        for t in np.linspace(0, T, m + 1): i = int(np.clip(np.searchsorted(times, t, "right") - 1, 0, len(times) - 2)); u = (t - times[i]) / (times[i + 1] - times[i]); a, b = fr[i], fr[i + 1]; at.append(rig.solve({j: a[2].get(j, np.zeros(3)) * (1 - u) + b[2].get(j, np.zeros(3)) * u for j in set(a[2]) | set(b[2]) if j not in rope["joints"]}, (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)))
        s0 = np.append(b2r(self.start), 1); H = np.array([r2b((W[hand] @ s0)[:3]) for W in at]); b, R = (self.base, self.R0) if loop else self.home[:2]; b, R = b.copy(), R.copy(); p = P0.copy() if loop or self.home[2] is None else self.home[2] + (H[0] - self.home[2][0]) * np.linspace(1, 0, n + 1)[:, None]; q = p.copy(); tilt, dtilt = float(np.degrees(np.arccos(np.clip(R[2, 2], -1, 1)))), 0.0; yaw = float(np.degrees(np.arctan2(-R[0, 1], R[1, 1]))); rest = tilt
        rec_p, rec_b, rec_R, rec_d = np.zeros((m + 1, n + 1, 3)), np.zeros((m + 1, 3)), np.zeros((m + 1, 3, 3)), np.zeros((m + 1, 3)); piv = b + R @ self.bell; dvec = A(0, 0, -1.0); dv = np.zeros(3); pv = np.zeros(3); was = None; begin = None; rounds = 3 if loop else 1
        for c in range(rounds):
            for i in range(m + 1):
                if c and i == 0: continue
                t = i * dt; h = H[i]; ph = next((x for x in self.phases if x[0] <= t < x[1]), None); b_old, R_old = b.copy(), R.copy()
                if ph is not None:
                    if was is not ph: begin = (b.copy(), R.copy()); was = ph
                    xyz, R = ph[2](t, h, begin); xyz = np.asarray(xyz, float); lo = self.down(xyz, R); b = lo if not np.isfinite(xyz[2]) else np.maximum(xyz, [-99, -99, lo[2]]); tilt = float(np.degrees(np.arccos(np.clip(R[2, 2], -1, 1)))); yaw = float(np.degrees(np.arctan2(-R[0, 1], R[1, 1]))); dtilt = 0.0
                    e = b + R @ self.eye; g = e - h; d = np.linalg.norm(g)
                    if d > full:
                        b = b - g * (d - full) / d; lo = self.down(b, R)
                        if b[2] < lo[2]: b = lo; e = b + R @ self.eye; g = e - h; hor = np.sqrt(max(full ** 2 - g[2] ** 2, .01)); w = np.linalg.norm(g[:2]); b[:2] -= g[:2] / max(w, 1e-6) * max(w - hor, 0)
                else:
                    was = None; b = b + A(0, -speed * dt, 0); e = b + R @ self.eye; g = e - h; hor = np.sqrt(max(full ** 2 - g[2] ** 2, .01)); w = np.linalg.norm(g[:2]); pull = max(w - hor, 0)
                    if pull > 0: b[:2] -= g[:2] / w * pull; want = np.degrees(np.arctan2(-(h - b)[0], (h - b)[1])); yaw += ((want - yaw + 180) % 360 - 180) * min(pull * 1.2, .2)
                    if self.fall is not None and t >= self.fall[0]: R = self.fall[1](t, R)
                    else:
                        goal = rest + (3.0 * min(pull / dt, 3.0) if speed else 0) - (rest - 1.5) * (0 if pull > 0 or not speed else .6); acc = (goal - tilt) * 95 - dtilt * 5.0; dtilt += acc * dt; tilt += dtilt * dt; tilt = float(np.clip(tilt, 0, 30)); R = Rz(yaw) @ Rx(tilt)
                    b = self.down(b, R)
                    g = b + R @ self.eye - h; hor = np.sqrt(max(full ** 2 - g[2] ** 2, .01)); w = np.linalg.norm(g[:2]); b[:2] -= g[:2] / max(w, 1e-6) * max(w - hor, 0); g = b + R @ self.eye - h; d = np.linalg.norm(g); b = b - g / d * max(d - full, 0)          # a pull from above lifts it
                e = b + R @ self.eye                                                     # chain
                vel = np.clip(p - q, -.25, .25) * .975; low = p[:, 2] < self.clear + .02; vel[low] *= .5; q = p.copy(); p = p + vel + A(0, 0, -34 * dt * dt)
                for r in range(it):
                    p[0] = h; p[n] = e
                    for k in range(n): d = p[k + 1] - p[k]; l = max(np.linalg.norm(d), 1e-9); w0, w1 = (0 if k == 0 else 1), (0 if k == n - 1 else 1); f = d * (l - L[k]) / l / max(w0 + w1, 1); p[k] += f * w0; p[k + 1] -= f * w1
                    for part, ctr, rad in self.block:
                        o = r2b((at[i][part] @ np.append(b2r(ctr), 1))[:3])
                        for k in range(1, n):
                            d = p[k] - o; l = np.linalg.norm(d)
                            if l < rad: p[k] = o + d / max(l, 1e-6) * rad
                    for k in range(1, n):                                                # heavy links do not fold flat on each other
                        d = p[k + 1] - p[k - 1]; l = max(np.linalg.norm(d), 1e-6); lo_ = 1.30 * (L[k - 1] + L[k]) / 2
                        if l < lo_: f = d / l * (lo_ - l) * .25; p[k] += 0; p[k + 1] += f * (k + 1 < n); p[k - 1] -= f * (k > 1)
                    p[1:n, 2] = np.maximum(p[1:n, 2], self.clear)
                for r in range(60):                                                      # exact lengths, so that the buoy sits where it should
                    p[0] = h; p[n] = e; worst = 0
                    for k in list(range(n)) + list(range(n - 1, -1, -1)): d = p[k + 1] - p[k]; l = max(np.linalg.norm(d), 1e-9); worst = max(worst, abs(l - L[k])); w0, w1 = (0 if k == 0 else 1), (0 if k == n - 1 else 1); f = d * (l - L[k]) / l / max(w0 + w1, 1); p[k] += f * w0; p[k + 1] -= f * w1
                    if worst < 1e-3: break
                x = b + R @ self.bell; v_ = (x - piv) / dt if i or c else np.zeros(3); ac = np.clip((v_ - pv) / dt, -160, 160) if i > 1 or c else np.zeros(3); piv, pv = x, v_        # bell
                f = (A(0, 0, -32) - ac * .5) / 1.15; dv += (f - dvec * (f @ dvec)) * dt - dv * 1.1 * dt; dv = np.clip(dv, -9, 9); dvec = unit(dvec + dv * dt); dv -= dvec * (dv @ dvec); ax = -R[:, 2]; an = np.degrees(np.arccos(np.clip(dvec @ ax, -1, 1)))
                if an > 26: z = unit(np.cross(ax, dvec)); dvec = np.array(axis_rot(z, 26), float) @ ax; out = np.cross(z, dvec); dv = dv - out * (dv @ out) * 1.55
                if c == rounds - 1 or i == 0: rec_p[i], rec_b[i], rec_R[i], rec_d[i] = p, b, R, dvec
        if loop: rec_p[0], rec_b[0], rec_R[0], rec_d[0] = rec_p[m], rec_b[m], rec_R[m], rec_d[m]
        if loop: self.home = (rec_b[0].copy(), rec_R[0].copy(), rec_p[0].copy())
        w_ = max(int(round(.05 / dt)), 1); kern = np.exp(-.5 * (np.arange(-3 * w_, 3 * w_ + 1) / w_) ** 2); kern /= kern.sum()          # iron does not flutter: smooth the links over time, then make the lengths exact again
        for k in range(1, n):
            for ax_ in range(3): x = rec_p[:, k, ax_]; pad = np.r_[x[-3 * w_ - 1:-1], x, x[1:3 * w_ + 1]] if loop else np.pad(x, 3 * w_, mode="edge"); rec_p[:, k, ax_] = np.convolve(pad, kern, "valid")
        for i in range(m + 1):
            p = rec_p[i]; p[1:n, 2] = np.maximum(p[1:n, 2], self.clear)
            for r in range(200):
                h, e, worst = p[0].copy(), p[n].copy(), 0
                for k in list(range(n)) + list(range(n - 1, -1, -1)): d = p[k + 1] - p[k]; l = max(np.linalg.norm(d), 1e-9); worst = max(worst, abs(l - L[k])); w0, w1 = (0 if k == 0 else 1), (0 if k == n - 1 else 1); f = d * (l - L[k]) / l / max(w0 + w1, 1); p[k] += f * w0; p[k + 1] -= f * w1
                if worst < 1e-3: break
        G = np.zeros((m + 1, n, 3, 3)); last = [np.eye(3)] * n                            # turn the links with as little twist as possible, and take back what is left over at the end
        for i in range(m + 1):
            for k in range(n):
                d = unit(rec_p[i, k + 1] - rec_p[i, k]); g = turn_to(last[k] @ D0[k], d) @ last[k]
                if k: tw = _twist(G[i, k - 1], g, d); g = np.array(axis_rot(d, float(np.clip(tw, -70, 70)) - tw), float) @ g if abs(tw) > 70 else g
                last[k] = g; G[i, k] = g
        a_, b_ = (.45 * m, m) if not loop else (0, m)
        for k in range(n):
            d = unit(rec_p[m, k + 1] - rec_p[m, k]); goal = G[0, k] if loop else turn_to(D0[k], d); tw = _twist(goal, G[m, k], d)
            for i in range(m + 1): w = float(ease(i, a_, b_)); G[i, k] = np.array(axis_rot(unit(rec_p[i, k + 1] - rec_p[i, k]), -tw * w), float) @ G[i, k]
        old = {j: np.zeros(3) for j in N + ["Buoy", "Bell"]}; ro = lambda R: B3 @ R @ B3.T
        for t, f in zip(times, fr):
            i = int(round(min(t / dt, m))); up = rig.solve({j: x for j, x in f[2].items() if j not in rope["joints"]}, (f[0], f[1]))[hand][:3, :3]
            for k, j in enumerate(N): g = ro(G[i, k]); e = near(to_euler(up.T @ g), old[j]); old[j] = f[2][j] = e; up = g
            g = ro(rec_R[i] @ self.R0.T); e = near(to_euler(up.T @ g), old["Buoy"]); old["Buoy"] = f[2]["Buoy"] = e; ax = -rec_R[i][:, 2]; z = ro(turn_to(ax, rec_d[i]) @ rec_R[i] @ self.R0.T); e = near(to_euler(g.T @ z), old["Bell"]); old["Bell"] = f[2]["Bell"] = e
        if loop: fr[-1][2].update({j: near(fr[0][2][j], fr[-1][2][j]) for j in rope["joints"]})


def _twist(a, b, d):
    """Degrees by which b is turned round the direction d compared with a."""
    x = np.cross(d, a[:, 0] if abs(d @ a[:, 0]) < .9 else a[:, 1]); i = 0 if abs(d @ a[:, 0]) < .9 else 1; p, q = a[:, i] - d * (a[:, i] @ d), b[:, i] - d * (b[:, i] @ d); return float(np.degrees(np.arctan2(np.cross(p, q) @ d, p @ q)))
