"""How Kelpback moves: a slow, heavy walk under fronds that still answer to a current.  The fronds are not posed by hand: they trail behind every movement of the body, tips last, and a slow swell runs through them from head to tail."""
from kit import *
from motion import scale, slow, fit, grid, roll, mark_hit, sample, Z3
import fronds as fr_

FRONDS = []                                                                              # filled by sculpt.py
SWELL = 2.9                                                                              # seconds from one swell to the next
br = lambda p: b2r(np.asarray(p, float))


def slerp(A, B, g):
    """Rotation g (0..1) of the way from A to B."""
    R = A.T @ B; c = np.clip((np.trace(R) - 1) / 2, -1, 1); a = np.degrees(np.arccos(c))
    if a < .05: return A
    u = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a > 179: k = np.argmax(np.diag(R)); u = R[:, k] + np.eye(3)[k]
    return A @ axis_rot(u / np.linalg.norm(u), a * g)


def near(e, last):
    """The same rotation, written with the angles closest to the ones before."""
    return min((c - 360 * np.round((c - last) / 360) for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180]))), key=lambda c: float(np.abs(c - last).sum()))


def current(rig, A, name, lag=1.0, sway=1.0, push=None):
    """Writes the fronds into a finished clip.  push(f, k, t) -> extra degrees for the hinge k (0 at the foot), or for the foot a rotation matrix."""
    T, loop, ts = A["length"], A["loop"], np.array(A["times"]); m = max(int(round(T / SWELL)), 1); n = max(int(T * 60), 30); dt = T / n; tt = np.arange(n + 1) * dt; g = np.array([0, 0, -A.get("groundSpeed", 0.0)])
    W = [rig.solve(*sample(dict(A, loop=False), t)) for t in tt]
    for f in FRONDS:
        J = [br(p) for p in f.joints()] + [br(f.at(1.0))]; par = f.on; N = len(f.names); out = np.zeros((N, len(tt))); side = np.zeros(len(tt)); X = [br(f.across(s)) for s in (0, *f.cuts)]; D = [unit(J[k + 1] - J[k]) for k in range(N)]; ph = -.55 * f.base[1] + .9 * (f.base[0] < 0); sm = f.H / 5.5
        P = np.array([[(w[par] @ np.append((J[k] + J[k + 1]) / 2, 1))[:3] for w in W] for k in range(N)]); R = np.array([w[par][:3, :3] for w in W])
        for k in range(N):
            V = np.gradient(P[k], dt, axis=0)
            if loop: V[0] = V[-1] = (P[k][1] - P[k][-2]) / (2 * dt)
            v_ = np.einsum("nji,nj->ni", R, V + g); go = np.cross(X[k], D[k]); c = (2.6, 3.2, 4.2)[k] * lag; want = np.clip(-c * v_ @ go, -(26, 26, 32)[k], (26, 26, 32)[k]); tau = (.16, .30, .46)[k]; x = want[0] * (1 if loop else 0)
            for turn in range(4 if loop else 1):
                for i in range(n + 1): x += (want[i] - x) * dt / tau; out[k, i] = x
            a = 2 * np.pi * m * tt / T - ph - 1.0 * k; out[k] += sway * sm * (5.0, 8.0, 12.0)[k] * np.sin(a)
            if k == 0:
                w2 = np.clip(-1.8 * lag * (v_ @ np.cross(np.cross(X[0], D[0]), D[0])), -18, 18); x = w2[0] * (1 if loop else 0)
                for turn in range(4 if loop else 1):
                    for i in range(n + 1): x += (w2[i] - x) * dt / .2; side[i] = x
                side = side + sway * 5.0 * np.sin(a + 1.3)
        last = [np.zeros(3)] * N; keys = [[] for _ in range(N)]
        verts = [br(m.V) for _, m in f.mesh]
        for t in ts:
            Wk = rig.solve(*sample(dict(A, loop=False), t))[par]
            for k in range(N):
                M = axis_rot(X[k], float(np.interp(t, tt, out[k])))
                if k == 0: M = axis_rot(np.cross(X[0], D[0]), float(np.interp(t, tt, side))) @ M
                if push is not None:
                    q = push(f, k, t)
                    if q is not None: M = q(M) if callable(q) else axis_rot(X[k], float(q)) @ M
                low = lambda R: float((verts[k] @ (G := Wk @ about(R, J[k]))[1, :3]).min() + G[1, 3])
                if low(M) < 0: M = next((R for q in range(3, 100, 3) for R in (axis_rot(X[k], q) @ M, axis_rot(X[k], -q) @ M) if low(R) >= 0), M)      # never through the floor
                Wk = Wk @ about(M, J[k]); e = near(to_euler(M), last[k]); last[k] = e; keys[k].append([round(float(x), 2) + 0.0 for x in e])
        if loop:
            for q in keys: q[-1] = list(q[0])
        for k, j in enumerate(f.names): A["joints"][j] = keys[k]
    return A


# ---------------------------------------------------------------- clips
def walk(rig): return current(rig, motion.walk(rig, pace=1.42, stride=1.0, lift=.95, bob=.9, sway=.9, neck=-5, head=1, jaw=-3), "walk")
def _hop(L, p, go, start, land, back, home, r):
    """Front paws come forward with the lunge and go home again; hind paws push off."""
    def feet(l, t):
        t = t / p
        if "Front" not in l["name"]: return roll(RIG[0], l, Z3, float(key(t, [(0, 0), (start, 0), (land, 26), (back - .1, 18), (home, 0)])[0]))
        d = 0.0 if l["side"] > 0 else .07; k = float(key(t, [(start + d, 0), (land + d, go), (back + d, go), (home - .08 + d, 0)])[0]); y = .60 * bump(t, start + d, land + d) + .40 * bump(t, back + d, home - .08 + d); return np.array([0, y * L, -k * r]), 14 * bump(t, start + d, land + d)
    return feet


RIG = [None]
AIM = dict(Frond1=.36, Frond2=-.20, Frond3=.70, Frond4=-.34, Frond5=-.40)                  # how far to the side of straight ahead each frond is thrown


def bite(rig):
    """Lifts its long neck and gapes while it rocks back, then drops on the player from above and shakes."""
    RIG[0] = rig; L = scale(rig); p = 1.32 * slow(rig); T = 3.5 * p; up, hit = 1.42 * p, 1.74 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        r = L * rc

        def body(t):
            y = -.10 * L - sink; w = 9 * np.sin((t - 1.9 * p) * 15) * ease(t, 1.86 * p, 1.98 * p) * (1 - ease(t, 2.3 * p, 2.7 * p)); trem = 1.3 * np.sin(t * 30) * ease(t, .9 * p, 1.2 * p) * (1 - ease(t, 1.40 * p, 1.46 * p))
            q = tracks(t, pos=k([(0, (0, y, 0)), (1.0, (0, y - .22 * L, .50 * r)), (1.42, (0, y - .26 * L, .60 * r)), (1.74, (0, y - .34 * L, -1.10 * r), "in"), (2.05, (0, y - .44 * L, -1.05 * r)), (2.6, (0, y - .22 * L, -.80 * r)), (3.5, (0, y, 0))]),
                       rot=k([(0, 0), (1.0, 6), (1.42, 8), (1.70, -5), (1.82, -8), (2.4, -5), (3.5, 0)]), Spine=k([(0, 0), (1.0, -5), (1.42, -7), (1.74, 4), (2.4, 3), (3.5, 0)]),
                       Neck=k([(0, -5), (1.0, 22), (1.42, 27), (1.72, -14, "in"), (1.86, -24), (2.5, -20), (3.5, -5)]), Head=k([(0, 1), (1.0, -12), (1.42, -14), (1.66, 10), (1.80, -2), (2.5, 2), (3.5, 1)]), Jaw=k([(0, -3), (.6, -8), (1.30, -36), (1.62, -44), (1.76, 6), (2.5, 4), (3.0, -4), (3.5, -3)]), Tail=k([(0, 0), (1.2, 24), (1.8, -14), (3.5, 0)]))
            q["Head"] = q["Head"] + [trem, .7 * w, w]; q["Neck"] = q["Neck"] + [0, .6 * w, 0]; return q
        return bake(rig, "bite", T, grid(T, (up, 1.95 * p), hit), body, _hop(L, p, 1.05, 1.44, 1.72, 2.55, 3.2, r), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.66 * p, 3), round(1.86 * p, 3)], events=[dict(t=round(.5 * p, 3), name="Growl"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = mark_hit(rig, fit(make, rig, "bite"), hit, ["Head", "Jaw"]); return current(rig, A, "bite", lag=.8)


def frame_to(f, k, H, down):
    """Rotation, in the body's own space, that lays the foot of frond f over in the direction H (level) and `down` degrees below level."""
    J = [br(p) for p in f.joints()] + [br(f.at(1.0))]; d0, x0 = unit(J[1] - J[0]), br(f.across(0)); H = np.asarray(H, float) / np.linalg.norm(H); ax = np.cross([0, 1.0, 0], H); sg = 1 if x0 @ ax > 0 else -1; d1 = euler_axis(ax, 90 + down) @ np.array([0, 1.0, 0]); y0 = d0 - x0 * (d0 @ x0); y0 /= np.linalg.norm(y0); x1 = ax * sg
    return np.stack([x1, d1, np.cross(x1, d1)], 1) @ np.stack([x0, y0, np.cross(x0, y0)], 1).T, sg


def undertow(rig):
    """Bends its kelp far back, then bows and throws the whole stand forwards on both sides of its head, so that the fronds slap down in front of it and are dragged slowly back."""
    L = scale(rig); p = 1.30 * slow(rig); T = 4.3 * p; up, hit = 1.70 * p, 2.10 * p; k_ = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        r = L * rc

        def body(t):
            y = -.10 * L - sink; tr = 1.0 * np.sin(t * 26) * ease(t, 1.0 * p, 1.4 * p) * (1 - ease(t, 1.66 * p, 1.74 * p))
            return tracks(t, pos=k_([(0, (0, y, 0)), (1.2, (0, y - .10 * L, .48 * r)), (1.70, (0, y - .12 * L, .55 * r)), (2.10, (0, y - .70 * L, -.42 * r), "in"), (2.6, (0, y - .72 * L, -.38 * r)), (3.3, (0, y - .30 * L, -.10 * r)), (4.3, (0, y, 0))]),
                          rot=k_([(0, 0), (1.2, 9), (1.70, 11), (2.08, -15, "in"), (2.6, -14), (3.3, -5), (4.3, 0)]), Spine=k_([(0, 0), (1.2, -7), (1.70, -8), (2.10, 13), (2.6, 12), (4.3, 0)]), Neck=k_([(0, -5), (1.2, 8), (1.70, 10 + 0 * tr), (2.10, -12, "in"), (2.6, -11), (4.3, -5)]),
                          Head=k_([(0, 1), (1.2, 8), (1.70, 10), (2.10, 14), (2.6, 13), (4.3, 1)]), Jaw=k_([(0, -3), (1.0, -10), (1.6, -26), (2.10, -34), (2.7, -20), (3.6, -3), (4.3, -3)]), Tail=k_([(0, 0), (1.5, -14), (2.2, 34), (3.2, 12), (4.3, 0)]))
        return bake(rig, "undertow", T, grid(T, (up, 2.4 * p), hit, n=int(T * 10)), body, lambda l, t: (Z3, 0), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.98 * p, 3), round(2.35 * p, 3)], events=[dict(t=round(.3 * p, 3), name="KelpRustle"), dict(t=round(up, 3), name="ThrowStart"), dict(t=round(hit, 3), name="KelpSlap"), dict(t=round(3.0 * p, 3), name="DragBack"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "undertow"); base = {}

    def throw(f, k, t):
        if f.bent: return None                                                           # the broken one only dangles
        u = t / p; i = max(0.0, (3.1 - f.base[1]) / 6.2); w = float(key(u, [(0, 0), (1.2, 1), (1.72, 1.1), (1.95, 0), (4.3, 0)])[0]); g = float(key(u, [(1.70 + .05 * i, 0), (2.10 + .07 * i, 1, "in"), (2.60, 1), (3.95 + .2 * i, 0)])[0]); s = 1 if f.path[-1][0] > 0 else -1
        if f.name not in base: base[f.name] = frame_to(f, k, (AIM[f.name], 0, -1), 9 + 2 * i)
        R, sg = base[f.name]
        if k == 0: return lambda M: slerp(euler((13 * w, 0, 0)) @ M, R, g)
        o = float(key(u, [(1.72, 0), (1.98, -26, "in"), (2.12 + .04 * k, 36), (2.6, 30), (3.5, -10), (4.3, 0)])[0]); back = -1 if br(f.across(0)) @ np.array([1.0, 0, 0]) > 0 else 1; return sg * o * (.75 if len(f.names) == 2 else 1) - back * 7 * w
    A = current(rig, A, "undertow", lag=.35, push=throw); return mark_hit(rig, A, hit + .03 * p, ["Frond1Mid", "Frond1Tip", "Frond2Mid", "Frond2Tip", "Frond3Tip", "Frond4Tip"])


def howl(rig):
    A = motion.howl(rig, pace=1.15, neck=-5, up=30, up_head=30, gape=38); T = A["length"]; up = lambda t: ease(t, .10 * T, .34 * T) * (1 - ease(t, .76 * T, T))

    def fan(f, k, t):                                                                    # the stand opens like a hand and shivers
        s = np.sign(f.base[0]); q = up(t)
        if k == 0: return lambda M: euler((-4.0 * f.base[1] * q if f.base[1] > 0 else -7 * f.base[1] * q, 0, -19 * s * q)) @ M
        return 2.0 * k * np.sin(t * 27 + f.base[1]) * ease(t, .30 * T, .38 * T) * (1 - ease(t, .66 * T, .76 * T))
    return current(rig, A, "howl", push=fan)


def limp(rig, A):
    """Where the fronds come to lie when nothing holds them up: tipped off the back to their own side, down over the flank and out over the floor.  -> {joint: rotation}"""
    W = rig.solve(*sample(dict(A, loop=False), A["length"])); solid = {b: q for b, q in rig.solid.items() if b not in [n for f in FRONDS for n in f.names]}; out = {}

    def hits(Q):
        low = -min(float(Q[:, 1].min()) - .03, 0); c = 0
        for b, (lo, vox, g) in solid.items(): q = np.round(((Q - W[b][:3, 3]) @ W[b][:3, :3] - lo) / vox).astype(int); ok = ((q >= 0) & (q < g.shape)).all(1); c += int(g[tuple(q[ok].T)].sum())
        return low, c / len(Q)
    for i, f in enumerate(FRONDS):
        J = [br(p) for p in f.joints()] + [br(f.at(1.0))]; X = [br(f.across(s)) for s in (0, *f.cuts)]; Wp = W[f.on]; s = 1 if f.path[-1][0] > 0 else -1; V = {n: br(m.V) for n, m in f.mesh}; best = None
        for az in (0, 22, -22, 44, -44):                                                 # degrees from straight sideways towards the tail
            a = np.radians(az); H = np.array([s * np.cos(a), 0, np.sin(a)]); ax = np.cross([0, 1.0, 0], H); total = 0; M = Wp; mats = []
            for k, n in enumerate(f.names):
                d0, x0 = unit(J[k + 1] - J[k]), X[k]; pick = None
                for q in range(-85, 175, 6):
                    if k == 0: d1 = euler_axis(ax, q) @ np.array([0, 1.0, 0]) if q > 0 else None
                    if k == 0 and d1 is None: continue
                    if k == 0:
                        sg = 1 if (Wp[:3, :3] @ x0) @ ax > 0 else -1; F0 = np.stack([x0, d0 - x0 * (d0 @ x0), np.cross(x0, d0)], 1); F0[:, 1] /= np.linalg.norm(F0[:, 1]); F0[:, 2] = np.cross(F0[:, 0], F0[:, 1]); x1 = ax * sg; F1 = np.stack([x1, d1, np.cross(x1, d1)], 1); R = Wp[:3, :3].T @ F1 @ F0.T
                    else: R = axis_rot(x0, q)
                    M1 = M @ about(R, J[k]); Q = V[n] @ M1[:3, :3].T + M1[:3, 3]; low, c = hits(Q); e = M1 @ np.append(J[k + 1], 1); cost = float(Q[:, 1].mean()) + 30 * low + 6 * c + .004 * abs(q) * (k > 0) - .10 * abs(e[0])
                    if pick is None or cost < pick[0]: pick = (cost, R, M1)
                total += pick[0]; mats.append(pick[1]); M = pick[2]
            if best is None or total + .004 * abs(az) < best[0]: best = (total + .004 * abs(az), mats)
        out.update(dict(zip(f.names, best[1])))
    return out


def euler_axis(u, deg): return axis_rot(np.asarray(u, float) / np.linalg.norm(u), deg)


def soles_up(rig, A, most=.05):
    """While the legs fold, a paw that would dip into the floor is turned back towards flat, only as far as needed."""
    for i, t in enumerate(A["times"]):
        W = rig.solve(*sample(dict(A, loop=False), t))
        for l in rig.legs:
            n, sh = l["foot"], rig.j[l["low"]]["part"]; H = rig.hull[l["part"]]; J = np.array(rig.j[n]["pos"], float); now = euler(A["joints"][n][i]); low = lambda R: float(((H - J) @ (W[sh][:3, :3] @ R).T)[:, 1].min() + (W[sh] @ np.append(J, 1))[1])
            if low(now) >= -most: continue
            G = W[sh][:3, :3] @ now; f = G @ [0, 0, -1.0]; y = np.degrees(np.arctan2(-f[0], -f[2])); flat = W[sh][:3, :3].T @ euler((0, y, 0)); best = max(np.linspace(0, 1, 11), key=lambda g: min(low(slerp(now, flat, g)), -most) - .001 * g); A["joints"][n][i] = [round(float(x), 2) for x in near(to_euler(slerp(now, flat, best)), np.array(A["joints"][n][max(i - 1, 0)]))]
    return A


def no_flip(rig, A, jump=28):
    """A folding leg passes a point where its knee could go either way, and the solver changes its mind.  The keys on both sides of that moment are joined directly instead."""
    ts = np.array(A["times"])
    for l in rig.legs:
        js = [l["up"], l["low"], l["foot"]]; K = {j: np.array(A["joints"][j], float) for j in js}; bad = [i for i in range(1, len(ts)) if max(abs(K[j][i] - K[j][i - 1]).max() for j in js) > jump]
        if not bad: continue
        a, b = max(min(bad) - 1, 0), min(max(bad), len(ts) - 1)
        for j in js:
            for i in range(a + 1, b): u = ease(ts[i], ts[a], ts[b]); A["joints"][j][i] = [round(float(x), 2) for x in K[j][a] * (1 - u) + K[j][b] * u]
    return A


def death(rig):
    A = soles_up(rig, no_flip(rig, motion.death(rig, pace=1.15))); T = A["length"]; L = limp(rig, A); t0 = A["legsGiveWay"]

    def fall(f, k, t):
        i = [q.name for q in FRONDS].index(f.name); a = t0 + .10 + .10 * i + .16 * k; g = ease(t, a, a + 1.5) ** 1.6; still = 1 - ease(t, t0, a + 1.2)
        return lambda M: slerp(slerp(np.eye(3), M, still), L[f.names[k]], g)
    return current(rig, A, "death", lag=.8, push=fall)


CLIPS = dict(walk=walk, bite=bite, howl=howl, death=death, undertow=undertow)
