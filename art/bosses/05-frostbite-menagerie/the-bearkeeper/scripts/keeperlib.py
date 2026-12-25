"""Helpers for The Bearkeeper: clumps of frozen fur, arms that reach for a point, and the flail: a chain that carries a heavy ball through the air.
The arm solver and the small rotation helpers come from art/bosses/03-drowned-pier/captain-undertow/scripts/towlib.py."""
from kit import *
import mesh as M
import motion
from rig import C_BR

A = lambda *a: np.array(a, float)
sn, cs, pi = np.sin, np.cos, np.pi
Rx = lambda d: np.array(axis_rot((1, 0, 0), d), float)
Ry = lambda d: np.array(axis_rot((0, 1, 0), d), float)
Rz = lambda d: np.array(axis_rot((0, 0, 1), d), float)
H = lambda h: hexrgb(h)[None]


# ---------------------------------------------------------------- frozen fur
def clump(base, tip, nrm, w, th, bow=.0, n=2):
    """One frozen lock: a faceted wedge from base to tip.  nrm: which way its broad side faces.  14 triangles (n=2) or 6 (n=1: a plain four-sided shard)."""
    a, b = np.asarray(base, float), np.asarray(tip, float); d = unit(b - a); u = np.asarray(nrm, float); u = unit(u - d * (u @ d)); s = np.cross(d, u); L = np.linalg.norm(b - a); q = lambda c, x, y: [c - s * w * x, c + u * th * y, c + s * w * x, c - u * th * y]
    if n == 1: return M.loft([q(a, 1, 1), [b]])
    return M.loft([q(a, .80, .9), q(a + d * L * .42 + u * bow, 1.08, 1.0), [b]])


class Locks:
    """A coat of clumps, and the paint that follows each of them from its dark root to its frosted tip."""
    def __init__(self): self.m, self.a, self.b, self.k = None, [], [], []

    def add(self, base, tip, nrm, w, th, bow=0.0, n=2, k=1.0): self.m = clump(base, tip, nrm, w, th, bow, n) + self.m; self.a.append(base); self.b.append(tip); self.k.append(k); return self

    def mesh(self): return self.m

    def paint(self, root="#1a1416", mid="#4b3a36", tip="#b7c9d6", frost=.5, edge=.40, calm=0.0, seed=0):
        """calm: how much less frost there is half way down the coat, between the snowed-on shoulders and the iced hem."""
        a, b, k = np.array(self.a, F), np.array(self.b, F), np.array(self.k, F); k = k - calm * np.exp(-((a[:, 2] - 6.0) / 2.3) ** 2); ab = b - a; L2 = (ab * ab).sum(1)

        def f(P, N, c):
            t = np.empty(len(P), F); j = np.empty(len(P), int)
            for i in range(0, len(P), 6000): q = P[i:i + 6000, None] - a[None]; u = np.clip((q * ab[None]).sum(2) / L2, 0, 1); d = ((q - u[..., None] * ab[None]) ** 2).sum(2); x = d.argmin(1); j[i:i + 6000] = x; t[i:i + 6000] = u[np.arange(len(x)), x]
            v_ = noise(np.stack([j * .73, j * 0 + 1.7, j * 0], 1).astype(F), 1.0, seed + 3); dr = ab[j] / np.sqrt(L2[j])[:, None]; s = np.cross(dr, N); x = ((P - a[j]) * unit(s)).sum(1); g = noise(np.stack([x * 6.5 + j * 3.1, t * 1.3, j * .9], 1).astype(F), 1.0, seed + 5)
            col = mix(fillcol(P, root), H(mid), step(.0, .45, t + .25 * (g - .5))); col = col * (.72 + .5 * v_ + .35 * (g - .5))[:, None]; fr = step(1.02 - .62 * frost, 1.12 - .25 * frost, t + .55 * (g - .5) + .28 * (v_ - .5) + .16 * np.clip(N[:, 2], -1, 1) + (k[j] - 1)); col = mix(col, H(tip), fr * .92)
            return mix(mix(col, H(root), .5 * c["cav"]), H(tip), edge * c["edge"])
        return f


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


def fur_row(K, f, z, angs, L, w, th, axis=(0, 0), lift=.16, jit=.18, seed=0, sink=.10, fall=(0, 0, -1), bow=.05, k=1.0):
    """A row of clumps round a body: rays from the vertical axis at height z in the directions angs (degrees, 0 = in front, 90 = his right).  They hang down the surface and stand off at the tips."""
    rnd = np.random.default_rng(seed)
    for a in angs:
        a = np.radians(a + rnd.uniform(-1, 1) * 4); zz = z + rnd.uniform(-1, 1) * jit; o = A(axis[0], axis[1], zz); d = A(sn(a), cs(a), 0); p = ray(f, o, d); g = np.asarray(normal(f, p.astype(F)), float); l = L * rnd.uniform(.62, 1.32); down = np.asarray(fall, float); down = unit(down - g * (down @ g)); down = unit(down + np.cross(g, down) * rnd.uniform(-.42, .42))
        q = p - g * sink; mid = ray(f, A(axis[0], axis[1], max(p[2] - l, .3)), d) if down[2] < -.6 else p + down * l; e = p + down * l; out = max((mid - e) @ g, 0) if down[2] < -.6 else 0; e = e + g * (min(out, .5) + lift * l * rnd.uniform(.6, 1.5)); K.add(q, e, g + .55 * rnd.uniform(-1, 1) * np.cross(g, down), w * rnd.uniform(.72, 1.28), th, bow, k=k)
    return K


# ---------------------------------------------------------------- rotations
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


def flight(keys):
    """keys [(t, (x, y, z)) ...] -> p(t) on a smooth path (cubic, with the speed taken from the neighbours)."""
    ts = np.array([k[0] for k in keys], float); P = np.array([k[1] for k in keys], float); V = np.zeros_like(P); n = len(ts)
    for i in range(1, n - 1): V[i] = (P[i + 1] - P[i - 1]) / (ts[i + 1] - ts[i - 1])

    def p(t):
        i = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, n - 2)); h = ts[i + 1] - ts[i]; u = np.clip((t - ts[i]) / h, 0, 1); a, b = u * u, u * u * u
        return P[i] * (2 * b - 3 * a + 1) + V[i] * h * (b - 2 * a + u) + P[i + 1] * (3 * a - 2 * b) + V[i + 1] * h * (b - a)
    return p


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


# ---------------------------------------------------------------- the flail
B3 = C_BR[:3, :3]                                                                        # Blender -> Roblox


class Flail:
    """Links from the tip of the handle to a heavy ball, all in Blender axes.  Replaces motion.drag, which only knows ropes with a free end.
    Left alone the ball hangs and swings like the weight it is, rests on the floor and is dragged when the chain is taut.  A phase (t0, t1, fn) carries it by hand: fn(t, tip, start) -> place of its middle; it can never get further from the tip than the chain is long.
    home: where the ball is in the first frame of the walk.  The walk is baked first; the other clips start there and are brought back there at the end, so that the game can blend."""
    def __init__(self, pts, centre, axis, rball, thick=.13, block=()):
        self.pts, self.c0, self.axis, self.r, self.thick, self.block = np.array(pts, float), np.asarray(centre, float), unit(np.asarray(axis, float)), rball, thick, list(block); self.phases, self.home, self.back = [], None, 1.5; self.spikes = []

    @staticmethod
    def _turn(was, d, G):
        """Carries a link on from its last key by the shortest turn.  Whatever twist adds up is taken out slowly, so it neither spins nor snaps round."""
        if was is None: return G
        d0, G0 = was; T = turn_to(d0, d) @ G0; R = G @ T.T; w = A(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]) / 2; f = np.degrees(np.arctan2(w @ d, (np.trace(R) - 1) / 2)); return np.array(axis_rot(d, float(np.clip(f, -7, 7))), float) @ T

    @staticmethod
    def _links(h, p, LL):
        """Links of fixed length from the handle h to the ball p[-1], close to where they were; folds them if there is too much chain."""
        n = len(p) - 2; c = p[-1].copy(); q = p.copy(); side = unit(np.cross(c - h, A(0, 0, 1)) + A(1e-6, 0, 0))
        for go in range(6):
            for x in range(120):
                q[-1] = c
                for k in range(n, 0, -1): d = q[k] - q[k + 1]; q[k] = q[k + 1] + d * LL[k] / max(np.linalg.norm(d), 1e-9); q[k][2] = max(q[k][2], .12)
                q[0] = h
                for k in range(n + 1): d = q[k + 1] - q[k]; q[k + 1] = q[k] + d * LL[k] / max(np.linalg.norm(d), 1e-9)
                if np.linalg.norm(q[-1] - c) < 4e-3: return q
            for k in range(1, n + 1): q[k] = q[k] + side * (.05 + .10 * go) * sn(pi * k / (n + 1))                    # a straight row of links cannot fold: bend it into an arc
        return q

    def __call__(self, rig, fr, times, T, loop, rope, speed=0.0, hz=150, it=16, grav=30.0):
        N = rope["links"]; n = len(N); P0 = self.pts; L = np.linalg.norm(np.diff(P0, axis=0), axis=1); Le = float(np.linalg.norm(self.c0 - P0[-1])); full = (L.sum() + Le) * .9985; hand = rig.j[rig.j[N[0]]["parent"]]["part"]; times = np.asarray(times, float); m = max(int(round(T * hz)), 2); dt = T / m; at = []; drop = set(rope["joints"])
        for t in np.linspace(0, T, m + 1): i = int(np.clip(np.searchsorted(times, t, "right") - 1, 0, len(times) - 2)); u = (t - times[i]) / (times[i + 1] - times[i]); a, b = fr[i], fr[i + 1]; at.append(rig.solve({j: a[2].get(j, np.zeros(3)) * (1 - u) + b[2].get(j, np.zeros(3)) * u for j in (set(a[2]) | set(b[2])) - drop}, (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)))
        s0 = np.append(b2r(P0[0]), 1); tip = np.array([r2b((W[hand] @ s0)[:3]) for W in at]); LL = np.r_[L, Le]
        if loop or self.home is None: p = np.r_[P0, self.c0[None]] + (tip[0] - P0[0])
        else: p = self.home + (tip[0] - self.home[0])
        q = p.copy(); rec = np.zeros((m + 1, n + 2, 3)); rounds = 5 if loop else 1; was = None; begin = None
        for r_ in range(rounds):
            for i in range(m + 1):
                if r_ and i == 0: continue
                t = i * dt; h = tip[i]; ph = next((x for x in self.phases if x[0] <= t < x[1]), None); c = p[-1].copy(); v_ = c - q[-1]
                if i == 0 and not r_: rec[0] = p; continue
                if ph is not None:
                    if was is not ph: begin = c.copy(); was = ph
                    new = np.asarray(ph[2](t, h, begin), float)
                else:
                    was = None; ground = c[2] < self.r + .03; v_ = np.clip(v_, -.35, .35) * ((.90, .90, .4) if ground else (.9975, .9975, .9975)); new = c + v_ + A(0, 0, -grav * dt * dt) + A(0, -speed * dt if ground else 0, 0)
                    if not loop and self.home is not None and t > T - self.back: w = float(ease(t, T - self.back, T - .12)); new = new + (self.home[-1] + (h - self.home[0]) - new) * w * .16
                    for part, ctr, rad in self.block:
                        o = r2b((at[i][part] @ np.append(b2r(ctr), 1))[:3]); d = new - o; l = np.linalg.norm(d)
                        if l < rad + self.r: new = o + d / max(l, 1e-6) * (rad + self.r)
                new[2] = max(new[2], self.r); g = new - h; d = np.linalg.norm(g)
                if d > full:
                    new = h + g / d * full
                    if new[2] < self.r: new[2] = self.r; g = new - h; hor = np.sqrt(max(full ** 2 - g[2] ** 2, .01)); w = np.linalg.norm(g[:2]); new[:2] -= g[:2] / max(w, 1e-6) * max(w - hor, 0)
                old = p.copy(); vel = np.clip(p - q, -.4, .4) * .985; vel[p[:, 2] < self.thick + .03] *= .5; q = old; p = p + vel + A(0, 0, -grav * dt * dt); p[-1] = new; p[0] = h
                for x in range(it):
                    for k in range(n + 1): d = p[k + 1] - p[k]; l = max(np.linalg.norm(d), 1e-9); w0, w1 = float(k > 0), float(k < n); f = d * (l - LL[k]) / l / max(w0 + w1, 1); p[k] += f * w0; p[k + 1] -= f * w1
                    for part, ctr, rad in self.block:
                        o = r2b((at[i][part] @ np.append(b2r(ctr), 1))[:3])
                        for k in range(1, n + 1):
                            d = p[k] - o; l = np.linalg.norm(d)
                            if l < rad: p[k] = o + d / max(l, 1e-6) * rad
                    p[1:-1, 2] = np.maximum(p[1:-1, 2], self.thick)
                if r_ == rounds - 1: rec[i] = p
        if loop: rec[0] = rec[m]; self.home = rec[0].copy()
        w_ = max(int(round(.035 / dt)), 1); kern = np.exp(-.5 * (np.arange(-3 * w_, 3 * w_ + 1) / w_) ** 2); kern /= kern.sum()                  # iron does not flutter
        for k in range(1, n + 1):
            for a in range(3): x = rec[:, k, a]; pad = np.r_[x[-3 * w_ - 1:-1], x, x[1:3 * w_ + 1]] if loop else np.pad(x, 3 * w_, mode="edge"); rec[:, k, a] = np.convolve(pad, kern, "valid")
        ro = lambda v_: B3 @ np.asarray(v_, float); D0 = [unit(ro(P0[k + 1] - P0[k])) for k in range(n)] + [unit(ro(self.c0 - P0[-1]))]; ref = [ro(self.axis)] + D0[:-1]; back = [turn_to(ref[k], D0[k]).T for k in range(n + 1)]; ups = [rig.solve({j: x for j, x in f[2].items() if j not in drop}, (f[0], f[1]))[hand][:3, :3] for f in fr]; sp = np.array([ro(q) for q in self.spikes]) if len(self.spikes) else np.zeros((1, 3))
        for again in range(5):
            for i in range(m + 1):
                x = self._links(tip[i], rec[i], LL)
                if i and np.linalg.norm(x - rec[i - 1], axis=1).max() > .30: s_ = rec[i - 1].copy(); g = np.linspace(0, 1, n + 2)[:, None]; s_ += (tip[i] - s_[0]) * (1 - g) + (rec[i][-1] - s_[-1]) * g; y = self._links(tip[i], s_, LL); x = min((x, y), key=lambda q: np.linalg.norm(q - rec[i - 1], axis=1).max())          # a slack chain keeps the way it folds
                rec[i] = x
            last = {j: np.zeros(3) for j in N + ["Ball"]}; was = {}; low = np.zeros(len(times))
            for z, (t, f) in enumerate(zip(times, fr)):
                up = ups[z]; x = rec[int(round(min(t / dt, m)))]
                for k, j in enumerate(N + ["Ball"]): d = up.T @ unit(ro(x[k + 1] - x[k])); G = self._turn(was.get(j), d, turn_to(ref[k], d) @ back[k]); was[j] = (d, G); e = near(to_euler(G), last[j]); last[j] = f[2][j] = e; up = up @ G
                low[z] = max(0.0, -.03 - (x[-1][2] + (sp @ up.T)[:, 1].min()))                       # how far its lowest spike is in the floor
            if low.max() < .04: break
            g = np.interp(np.arange(m + 1) * dt, times, low); w_ = max(int(round(.05 / dt)), 1); pad = np.pad(g, w_, mode="edge"); rec[:, -1, 2] += np.max([pad[q:q + m + 1] for q in range(2 * w_ + 1)], 0) * 1.05
        self.path = rec
        if loop: fr[-1][2].update({j: near(fr[0][2][j], fr[-1][2][j]) for j in rope["joints"]})
