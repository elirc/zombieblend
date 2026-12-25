"""Clips for The Lying Likeness.  Offsets are in Roblox axes: x right, y up, z back (forward is negative).
The head is the root and leads.  Six footmen hang on it by the chest.  As long as a footman can reach the ground he stands on it and stays upright; when the head is lifted out of his reach he dangles from it and kicks.
Where the head tips over it rolls on its own outline, so nothing sinks into the floor and nothing slides."""
from kit import *
import people
from face import ROWS, CHEST

NAMES = [(s, i, ("Right" if s > 0 else "Left") + ("Front", "Mid", "Back")[i]) for i in range(3) for s in (1, -1)]
LEG = (people.HIP - people.KNEE) + (people.KNEE - people.ANKLE); TRUNK = CHEST - people.HIP; Z = np.zeros(3)
CORE = ("Body", "Jaw")                                                                       # what the head rolls on


def log3(R):
    a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)); w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]); n = np.linalg.norm(w); return Z if n < 1e-9 else w / n * np.degrees(a)


def blend3(A, B, s):
    """Rotation part of the way from A to B."""
    w = log3(A.T @ B); n = np.linalg.norm(w); return A if n < 1e-6 or s <= 0 else B if s >= 1 else A @ axis_rot(w / n, n * s)


def nearest(e, last):
    """The way of writing the same rotation that is closest to the key before."""
    c = [b + 360 * np.array([i, j, k]) for b in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180])) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]; return min(c, key=lambda b: float(np.abs(b - last).sum()))


def root_at(rig, rot, local, world):
    """Root offset that puts the point `local` of the head at `world`."""
    p = np.asarray(rig.j["Root"]["pos"], float); R = euler(rot); return np.asarray(world, float) - (p + R @ (np.asarray(local, float) - p))


def low(rig, pos, rot):
    """Lowest point of the head: height, position."""
    p = np.asarray(rig.j["Root"]["pos"], float); R = euler(rot); best = (9e9, None)
    for n in CORE:
        Q = (rig.hull[n] - p) @ R.T + p + pos; i = int(Q[:, 1].argmin()); best = min(best, (float(Q[i, 1]), tuple(Q[i])), key=lambda q: q[0])
    return best


def roll_table(rig, turn_, hinge, drop, most, step_=1.0):
    """The head tips round `hinge` (a point of the head) that sinks by drop(angle); from the moment it touches the floor it rolls on its outline.  turn_(angle) -> rot.  -> angles, root offsets, angle of the first contact"""
    A = np.arange(0, most + step_, step_); out = []; first = None; pos = None
    for a in A:
        rot = turn_(a)
        if first is None:
            pos = root_at(rig, rot, hinge, np.asarray(hinge, float) - [0, drop(a), 0])
            if getattr(rig, "hull", None) and a > 5:
                y, _ = low(rig, pos, rot)
                if y <= 0: first = a; pos = pos + [0, -y, 0]
        else:                                                                            # turn a little further round the point that touches
            y, c = low(rig, pos, turn_(a - step_)); p = np.asarray(rig.j["Root"]["pos"], float); c = np.asarray(c, float); D = euler(rot) @ euler(turn_(a - step_)).T; q = c + D @ (p + pos - c); pos = q - p; y, _ = low(rig, pos, rot); pos = pos + [0, -y, 0]
        out.append(pos)
    P = np.array(out)
    if first is not None:                                                                # iron out the corners of the outline
        k = np.array([.25, .5, .25]); i0 = int(first / step_) + 2
        for _ in range(4): P[i0:-1] = np.stack([np.convolve(P[:, x], k, "same") for x in range(3)], 1)[i0:-1]
    return A, P, first


def seat(P, A, a): return np.array([np.interp(a, A, P[:, i]) for i in range(3)])


# ------------------------------------------------------------------ the footmen
def footmen(rig, A, manner):
    """Writes the joints of all six into the clip.  manner(name, side, row, t) -> dict:  lean: world rotation while he stands (degrees), hips: horizontal direction (x, z) his hips give way to when the head comes down on him,
    feet: {"Outer"/"Inner": (offset, pitch)}, hang: angles of the trunk against the head while he dangles, legs: {"Outer"/"Inner": (thigh, shin, shoe)} meanwhile, loose: 0..1 dangles even within reach."""
    legs = {l["name"]: l for l in rig.legs}; last = {}; worst = 0.0
    for k, t in enumerate(A["times"]):
        rp, rr = A["root"]["position"][k], A["root"]["rotation"][k]; M = rig.solve({}, (rp, rr))["Body"]; Rh = M[:3, :3]
        for s, i, n in NAMES:
            m = manner(n, s, i, t); J = np.asarray(rig.j[n + "Torso"]["pos"], float); c = Rh @ J + M[:3, 3]; least = m.get("sit", 1.0); th = max(math.degrees(math.acos(np.clip((c[1] - least) / TRUNK, -.2, 1))) if c[1] < least + TRUNK else 0.0, m.get("tip", 0.0)); h = np.asarray(m.get("hips", (0, 1)), float); h = h / max(np.linalg.norm(h), 1e-6)
            axis = np.cross([0, -1.0, 0], [h[0], 0, h[1]]); hull = getattr(rig, "hull", {}).get(n + "Torso")

            def body_at(R):
                W = np.eye(4); W[:3, :3] = Rh @ R; W[:3, 3] = c - W[:3, :3] @ J; return W

            def upright(th): return Rh.T @ axis_rot(axis, th) @ euler(m.get("lean", Z))
            own = upright(th)
            if hull is not None and (c[1] < 3.3 or th > 0):                                  # coat tails stay off the floor: lean further until they clear it
                for more in range(0, 60, 2):
                    own = upright(th + more); B = body_at(own)
                    if (hull @ B[1, :3]).min() + B[1, 3] > .02: break
            got = {}; miss = 0.0; W = body_at(own)
            for q in ("Outer", "Inner"):
                l = legs[n + q]; off, pitch = m["feet"][q]; F0 = euler(pitch if np.ndim(pitch) else (pitch, 0, 0)); an = np.asarray(rig.j[l["foot"]]["pos"], float); goal = an + off; hs = getattr(rig, "hull", {}).get(l["foot"])
                for again in range(4):                                                   # the ankle bends only so far; a foot that has to tilt with the leg rises until it lies on the floor
                    goal[1] += max(0.0, -((hs - an) @ F0.T)[:, 1].min() - goal[1]) if hs is not None else 0; hip = W[:3, :3] @ np.asarray(rig.j[l["up"]]["pos"], float) + W[:3, 3]; d_ = goal - hip; far = float(np.linalg.norm(d_)); goal = hip + d_ / far * .56 if 1e-6 < far < .56 else goal; x_, x = motion.solve_leg(rig, l, W, goal, F0); R1 = euler(x_[l["foot"]]); ang_ = np.linalg.norm(log3(R1))
                    if ang_ > 58: F1 = F0 @ R1.T @ blend3(np.eye(3), R1, 54 / ang_); tip_ = np.array([0, .02 - an[1], -l["toe"]]); goal = goal + (F0 - F1) @ tip_; F0 = F1; continue      # the toes stay where they are
                    Wf = rig.solve({n + "Torso": to_euler(own), **x_}, (rp, rr))[l["foot"]]; under = float((hs @ Wf[1, :3]).min() + Wf[1, 3]) if hs is not None else 0
                    if under > -.015: break
                    goal[1] -= under
                got.update(x_); miss = max(miss, x)
            w = 0.0 if m.get("grip") else float(max(ease(miss, .45, 1.15), m.get("loose", 0))); free = euler(m.get("hang", Z)); R = blend3(own, free, w); e = nearest(to_euler(R), last.get(n, Z)); last[n] = e; put = {n + "Torso": e}
            if w == 0 and not m.get("grip"): worst = max(worst, miss)
            if w > 0:
                b = m.get("legs", {})
                for q in ("Outer", "Inner"):
                    l = legs[n + q]; f = b.get(q, (Z, Z, Z))
                    for j, z in zip((l["up"], l["low"], l["foot"]), f): got[j] = np.asarray(got[j], float) * (1 - w) + (np.asarray(z, float) if np.ndim(z) else np.array([z, 0, 0], float)) * w
            put.update(got)
            for j, a in put.items(): A["joints"][j][k] = [round(float(x), 2) + 0.0 for x in a]
    if worst > .05: print("   note: a foot hangs %.2f studs short" % worst)
    return A


def upright_flame(A):
    R0 = np.eye(3); p = Z
    for i, r in enumerate(A["root"]["rotation"]): M = R0.T @ euler(r).T; y = np.degrees(np.arctan2(M[2, 0] - M[0, 2], M[0, 0] + M[2, 2])); R0 = euler(r).T @ euler((0, y, 0)); p = nearest(to_euler(R0), p); A["joints"]["Flame"][i] = [round(float(x), 2) + 0.0 for x in p]
    return A


def clip(rig, name, T, times, move, manner, **meta):
    A, _ = bake(rig, name, T, np.unique(np.round(times, 4)), move, None, guard=False, **meta); return upright_flame(footmen(rig, A, manner))


FLAT = {"Outer": (Z, 0), "Inner": (Z, 0)}
def eyes(x, side, lids): return dict(RightEye=(x, 0, side), LeftEye=(x, 0, side), RightLid=(lids[0], 0, 0), LeftLid=(lids[1], 0, 0))


def kick(t, seed, speed=1.0, much=1.0, up=0.0):
    """Legs that tread the air.  up: thighs drawn up."""
    out = {}
    for q, o in (("Outer", 0.0), ("Inner", 2.6)): a = 2 * np.pi * speed * t + seed * 1.9 + o; out[q] = ((up + 8 + 30 * much * np.sin(a), 0, 0), (-28 - .35 * up - 26 * much * (1 + np.sin(a - 1.1)) * .5 * 2, 0, 0), (-14 + 12 * much * np.sin(a - 1.8), 0, 0))
    return out


# ------------------------------------------------------------------ walk: twelve short, heavy steps; the head rocks along, eyes roving
GAIT = dict(RightFront=.00, LeftFront=.46, RightMid=.36, LeftMid=.86, RightBack=.70, LeftBack=.20)


def walk(rig, T=3.0, sweep=.92, duty=.64):
    S = T / 2                                                                            # two strides in one loop
    for l in rig.legs: l["phase"] = (GAIT[next(n for _, _, n in NAMES if l["name"].startswith(n))] + (.5 if l["name"].endswith("Inner") else 0)) % 1
    legs = {l["name"]: l for l in rig.legs}
    def manner(n, s, i, t):
        a = 2 * np.pi * (t / S - GAIT[n]); return dict(lean=(-4 + 2.5 * np.sin(2 * a), 4 * np.sin(a), 5.0 * s * np.sin(a + .5)), feet={q: motion._step(rig, legs[n + q], t % S, S, sweep, duty, .30, 26) for q in ("Outer", "Inner")})
    def move(t):
        a = 2 * np.pi * t / T; b = 2 * a; q = dict(pos=(.10 * np.sin(b), -.20 + .045 * np.sin(2 * b + .4), .05 * np.sin(2 * b)), rot=(1.0 * np.sin(b + .7) + .4 * np.sin(2 * b), .9 * np.sin(b), 1.7 * np.sin(b - .5)), Jaw=(-2.2 - 1.8 * np.sin(2 * b - .6), 0, 0))
        side = float(np.interp((t / T) % 1, (0, .12, .30, .42, .62, .74, .92, 1), (0, 24, 24, -6, -6, -30, -30, 0))); lid = 14 * bump((t / T) % 1, .30, .46) + 16 * bump((t / T) % 1, .62, .78); q.update(eyes(-10, side, (6 - lid * 3, -10 - lid * 2.2))); return q
    A = clip(rig, "walk", T, np.linspace(0, T, 49), move, manner, loop=True, groundSpeed=round(sweep / (duty * S), 3), stridePerCycle=round(2 * sweep / duty, 3), dutyFactor=duty)
    A["events"] = sorted([dict(t=round(((l["phase"] % 1) + k) * S, 3), name="FootDown", part=l["part"]) for l in rig.legs for k in (0, 1)], key=lambda e: e["t"]); return A


# ------------------------------------------------------------------ faceplant: heave-ho, the head stands up on its chin, looks down at you, and falls flat on its face
def stepping(keys, high=.28):
    """A foot that lifts, moves and sets down.  keys: [(start, end, offset (x, z), heel)] -> f(t) -> offset, pitch.  The toes stay put while the heel comes up."""
    def f(rig, l, t):
        o0, h0 = np.zeros(2), 0.0
        for a, b, o, h in keys:
            if t <= a: break
            u = float(np.clip((t - a) / (b - a), 0, 1)); o1 = np.asarray(o, float); mv = ease(u, .22, .80) if np.abs(o1 - o0).max() > .01 else 0; up = high * np.sin(np.pi * u) ** .8 if np.abs(o1 - o0).max() > .01 else 0; o, h = o0 + (o1 - o0) * mv, h0 + (h - h0) * ease(u, 0, 1)
            if u < 1: q, p = motion.roll(rig, l, (o[0], 0, o[1]), h); return q + [0, up, 0], p
            o0, h0 = o1, h
        q, p = motion.roll(rig, l, (o0[0], 0, o0[1]), h0); return q, p
    return f


def faceplant(rig, stop=205.0):
    T, ho, push, up, tip, hit, back, home = 10.4, 1.45, 1.95, 3.05, 4.05, 4.78, 6.7, 8.75; hinge = np.asarray(rig.j["RightFrontTorso"]["pos"], float) * [0, 1, 1]; legs = {l["name"]: l for l in rig.legs}
    A_, P_, first = roll_table(rig, lambda a: (-a, 0, 0), hinge, lambda a: .85 * ease(a, 8, 70), 215)
    if getattr(rig, "hull", None):
        ys = [low(rig, P_[i], (-a, 0, 0))[1] for i, a in enumerate(A_)]; p0 = np.asarray(rig.j["Root"]["pos"], float); own = [euler((-a, 0, 0)).T @ (np.asarray(c) - p0 - P_[i]) + p0 for i, (a, c) in enumerate(zip(A_, ys))]; tops = [i for i in range(120, len(A_)) if -own[i][2] < -.5]; stop = float(A_[tops[0]]) if tops else stop; print("   the head touches the floor at %.0f degrees and lies flat at %.0f" % (first or 0, stop))
    turn_ = [(0, 0), (.45, -1.5), (.80, 7, "out"), (1.05, 1), (ho, -2.5), (push, 26, "in"), (up - .35, 82, "out"), (up, 86), (tip - .45, 83), (tip - .1, 87), (hit, stop, "in"), (hit + .13, stop - 5, "out"), (hit + .27, stop, "in"), (5.7, stop), (5.95, stop - 9), (6.2, stop), (6.45, stop - 2), (7.35, 100, ""), (7.9, 76), (home, 0, "in"), (home + .2, -1.5), (home + .55, 0), (T, 0)]
    ang = lambda t: float(key(t, turn_)[0]); sink = lambda t: float(key(t, [(0, 0), (.45, -.42), (.80, -.05, "out"), (1.05, -.25), (ho, -.62), (push, 0, "out"), (home - .15, 0), (home + .10, -.72, "out"), (home + .5, -.20), (home + .8, -.30), (T, 0)])[0])
    def move(t):
        a = ang(t); lids = (float(key(t, [(0, 6), (push - .15, 6), (push + .10, 54, "out"), (hit - .1, 62), (hit, -60, "in"), (6.2, -50), (6.5, 30), (home, 30), (T, 6)])[0]), float(key(t, [(0, -10), (push - .02, -10), (push + .22, 40, "out"), (hit - .1, 46), (hit, -66, "in"), (6.3, -60), (6.7, 10), (home, 10), (T, -10)])[0]))
        q = dict(pos=seat(P_, A_, a) + [0, sink(t) * (1 - ease(a, 30, 60)), 0], rot=(-a, 0, 1.2 * np.sin(2.2 * t) * ease(t, .2, 1) * (1 - ease(t, 1.5, 2.2))), Jaw=(float(key(t, [(0, -2), (1.0, -9), (ho, -4), (push, -17, "out"), (up - .55, -9), (up - .2, -1.5), (hit + .1, -1), (6.5, -1), (7.7, -10), (home, -16), (home + .12, -2, "in"), (home + .5, -7), (T, -2)])[0]), 0, 0))
        q.update(eyes(float(key(t, [(0, -10), (ho, 12), (push + .1, 6), (up - .3, 2), (up, 8), (tip, 12), (hit, 0), (T, -10)])[0]), float(key(t, [(0, 0), (ho, 0), (up + .1, 0), (up + .35, 20), (up + .6, -20), (tip - .1, 0), (T, 0)])[0]), lids)); return q
    kneel = dict(Outer=stepping([(1.70, 2.15, (0, -.30), 0), (hit + .2, hit + .3, (0, -.30), 0), (7.6, 8.05, (0, 0), 0)]), Inner=stepping([(1.95, 2.45, (0, 1.75), 54), (8.28, 8.66, (0, 0), 0)], .62))
    def manner(n, s, i, t):
        a = ang(t); d = .05 * i + (.03 if s < 0 else 0); fr = lambda x: float(np.clip(x, 0, 60))
        lay = [(0, 0), (tip, 0), (hit - .05, -4), (hit + .22 + d, -58 if i else -30, "out"), (hit + .62 + d, 24), (hit + 1.0 + d, -8), (6.2, 4), (6.9, 10), (T, 0)]; hang = fr(a) * (1 - ease(a, 110, 175)) + 10 * np.sin(5.2 * t + i + s) * (1 - ease(t, up, tip)) + float(key(t, lay)[0]); drawn = 62 * ease(a, 120, 180)
        speed, much = 1.15 + .13 * i, float(key(t, [(0, .8), (up, .9), (tip, .5), (hit, .3), (hit + .3, 1.0), (5.6, 1.0), (6.4, .8), (T, .8)])[0]); lean = (-9 * ease(a, 20, 80) + 7 * bump(t, .2, 1.0) - 10 * bump(t, ho - .3, push), 0, 0)
        hop = lambda q: (Z + [0, 0, 0], 28 * -bump(t, .55, .98) - 34 * bump(t, push - .30, push + .5)) if i else kneel[q](rig, legs[n + q], t)
        feet = {q: motion.roll(rig, legs[n + q], Z, 26 * bump(t, .55, .98) + 38 * bump(t, push - .32, push + .6)) if i else kneel[q](rig, legs[n + q], t) for q in ("Outer", "Inner")}
        if not i: lift = .45 * ease(t, tip + .02, tip + .20) * (1 - ease(t, 7.50, 7.72)); feet = {q: (np.asarray(o, float) + [0, lift, 0], p) for q, (o, p) in feet.items()}      # both feet leave the ground before the head pulls them along
        return dict(lean=lean, hips=(0, 1), feet=feet, hang=(hang, 6 * np.sin(3.1 * t + 2 * i) * ease(a, 20, 60), s * 9 * np.sin(2.3 * t + i) * ease(a, 20, 60)), legs=kick(t, i * 2 + s, speed, much, drawn))
    A = clip(rig, "faceplant", T, motion.grid(T, (.3, 1.2), (push - .3, up), (tip, hit), (hit, hit + .8), (hit + .8, home + .6), hit, *np.linspace(home - .25, home + .3, 14), *np.linspace(1.95, 2.5, 10), n=70), move, manner, windUpEnds=tip, hitTime=hit, hitWindow=[hit - .05, hit + .15], weakSpotOpen=[hit + .1, 6.9], events=[dict(t=.45, name="Heave"), dict(t=push, name="HeadGoesUp"), dict(t=up, name="OnItsChin"), dict(t=tip, name="Topple"), dict(t=hit, name="Slam"), dict(t=6.45, name="RocksBack"), dict(t=home, name="BackOnShoulders"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["Wax_Face"], path=False)


# ------------------------------------------------------------------ cheekdrop: the head leans away, rolls over the shoulders of one row and drops its cheek beside them
def cheekdrop(rig, s=1, name="cheekright", stop=103.0):
    T, away, push, up, tip, hit, back, home = 8.6, 1.15, 1.75, 2.45, 2.95, 3.38, 5.1, 6.9; hinge = np.array([s * 2.52, CHEST, .2]); other = hinge * [-1, 1, 1]; legs = {l["name"]: l for l in rig.legs}; near = lambda side: side == s
    A_, P_, first = roll_table(rig, lambda a: (0, 0, -s * a), hinge, lambda a: 1.55 * ease(a, 6, 70), 125)
    if getattr(rig, "hull", None): print("   %s: the head touches the floor at %.0f degrees" % (name, first or 0))
    turn_ = [(0, 0), (.35, 2), (away, -8), (push, 24, "in"), (up, 50, "out"), (tip, 54), (hit, stop, "in"), (hit + .14, stop - 5, "out"), (hit + .28, stop, "in"), (4.5, stop), (4.72, stop - 7), (5.0, stop), (5.95, 48), (6.2, 40), (home, 0, "in"), (home + .16, -2.5), (home + .55, 0), (T, 0)]
    ang = lambda t: float(key(t, turn_)[0]); sink = lambda t: float(key(t, [(0, 0), (.35, -.12), (away, -.42), (push, -.02, "out"), (home - .15, 0), (home + .1, -.70, "out"), (home + .5, -.20), (home + .8, -.28), (T, 0)])[0])
    def move(t):
        a = ang(t); pos = seat(P_, A_, a) if a >= 0 else root_at(rig, (0, 0, -s * a), other, other); on = key(t, [(0, 0), (hit - .06, 0), (hit, 1), (6.0, 1), (6.4, 0), (T, 0)])[0]
        q = dict(pos=pos + [0, sink(t) * (1 - ease(abs(a), 20, 48)), 0], rot=(2.0 * np.sin(1.9 * t) * (1 - ease(abs(a), 20, 50)), 0, -s * a), Jaw=(float(key(t, [(0, -2), (away, -8), (up, -14), (tip, -10), (hit, -1.5, "in"), (4.6, -1.5), (6.2, -9), (home, -14), (home + .12, -2, "in"), (T, -2)])[0]), 0, 0))
        q.update(eyes(-10 * (1 - ease(t, .1, .5) * (1 - ease(t, 7.2, 8.2))), -s * float(key(t, [(0, 0), (.45, 0), (.70, 34, "out"), (away, 34), (up, 24), (tip, 30), (hit, 6), (5.0, 0), (T, 0)])[0]), tuple(float(key(t, [(0, r), (.45, r), (.70, w, "out"), (hit - .1, w), (hit, -58, "in"), (4.9, -50), (5.3, 24), (home, 20), (T, r)])[0]) for r, w in ((6, 50), (-10, 34))))); return q
    def step_in(q): d = 0 if q == "Inner" else .17; return stepping([(1.00 + d, 1.33 + d, (-s * .85, 0), 0), (1.50 + d, 1.86 + d, (-s * 2.20, .05), 0), (5.92 + d, 6.24 + d, (-s * .95, 0), 0), (6.32 + d, 6.62 + d, (0, 0), 0)], .36)
    go = dict(Outer=step_in("Outer"), Inner=step_in("Inner"))
    def manner(n, side, i, t):
        a = ang(t); d = .05 * i
        if near(side): feet = {q: go[q](rig, legs[n + q], t) for q in ("Outer", "Inner")}; hang = (0, 0, s * 20)
        else: feet = {q: motion.roll(rig, legs[n + q], Z, 34 * bump(t, push - .45, push + .5)) for q in ("Outer", "Inner")}; hang = (12 * np.sin(2.6 * t + i), 0, s * (float(np.clip(a, 0, 36 if i else 26)) + float(key(t, [(0, 0), (tip, 0), (hit, 3), (hit + .2 + d, -38, "out"), (hit + .55 + d, 6), (hit + .9 + d, -6), (hit + 1.3, 0), (T, 0)])[0]) + 4 * np.sin(4.4 * t + 1.3 * i) * ease(t, hit + .8, hit + 1.4) * (1 - ease(t, 5.6, 6.4))))
        tread = {q: ((f[0][0], 0, 0 if near(side) else s * (34, 14, 14)[i] * ease(a, 20, 70)), f[1], f[2]) for q, f in kick(t, i * 2 + side, 1.2 + .12 * i, float(key(t, [(0, .8), (tip, .7), (hit, .3), (hit + .3, 1.0), (T, .8)])[0]), 14).items()}
        return dict(lean=((6 if near(side) else 0) * bump(t, .2, 1.4), 0, 0), hips=(-s, .12), sit=.92, tip=40 * ease(t, 1.35, 2.15) * (1 - ease(t, 5.75, 6.55)) if near(side) else 0, feet=feet, hang=hang, legs=tread, grip=near(side))
    A = clip(rig, name, T, motion.grid(T, (.3, 1.2), (push - .3, up), (tip, hit), (hit, hit + .8), (hit + .8, home + .6), hit, *np.linspace(home - .25, home + .3, 14), *np.linspace(tip, hit + .3, 22), *np.linspace(5.6, 6.85, 28), n=60), move, manner, windUpEnds=tip, hitTime=hit, hitWindow=[hit - .05, hit + .15], weakSpotOpen=[hit + .1, 5.4], events=[dict(t=.5, name="Glance"), dict(t=away, name="Heave"), dict(t=tip, name="Topple"), dict(t=hit, name="Slam"), dict(t=5.0, name="RollsBack"), dict(t=home, name="BackOnShoulders"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["Wax_Face"], path=False)


# ------------------------------------------------------------------ stagger: the back pair goes down on its haunches and the hollow crown sinks to where everybody can reach it
def stagger(rig):
    T, dn, cl = 6.0, 1.35, 3.75; hinge = np.asarray(rig.j["RightFrontTorso"]["pos"], float) * [0, 1, 1]; legs = {l["name"]: l for l in rig.legs}
    tilt = [(0, 0), (.18, -3.5, "out"), (.62, 3), (.9, 1.5), (dn, 10, "in"), (dn + .16, 8.4, "out"), (dn + .34, 10, "in"), (cl, 10), (cl + .45, 5.5), (cl + .72, 9.0), (cl + 1.35, -1.5), (cl + 1.75, 0), (T, 0)]
    def move(t):
        a = float(key(t, tilt)[0]); on = ease(t, dn, dn + .2) * (1 - ease(t, cl, cl + .4)); rot = (a, 1.2 * np.sin(2.1 * t) * on, float(key(t, [(0, 0), (.18, 4, "out"), (.62, -4.5), (dn, 2.5), (dn + .8, -2.2), (dn + 1.7, 2.0), (cl, -1), (cl + 1.2, 0), (T, 0)])[0])); dip = float(key(t, [(0, 0), (.18, -.05), (.62, -.30), (.9, -.15), (dn, -.12), (dn + .2, -.25), (cl, -.20), (cl + .3, -.45), (cl + 1.1, -.05), (cl + 1.5, -.25), (T, 0)])[0])
        q = dict(pos=root_at(rig, rot, hinge, hinge + [0, dip, 0]), rot=rot, Jaw=(float(key(t, [(0, -2), (.18, -16, "out"), (.6, -5), (dn, -8), (dn + .15, -19, "out"), (dn + .6, -13), (cl, -15), (cl + .8, -3), (T, -2)])[0]) - 1.5 * np.sin(6 * t) * on, 0, 0))
        q.update(eyes(-10 + 26 * on * np.cos(3.4 * t), 24 * on * np.sin(3.4 * t), tuple(float(key(t, [(0, r), (.15, w, "out"), (.6, r - 20), (dn, r - 10), (dn + .2, w - 10), (cl, w - 25), (cl + .6, r - 30), (T, r)])[0]) for r, w in ((6, 56), (-10, 30))))); return q
    squat = {q: stepping([]) for q in ("Outer", "Inner")}; brace = {q: stepping([(.12 + d, .48 + d, (0, o), 0), (4.7 + d, 5.1 + d, (0, 0), 0)]) for q, d, o in (("Outer", 0, -.34), ("Inner", .1, .10))}
    def manner(n, s, i, t):
        on = ease(t, dn - .1, dn + .2) * (1 - ease(t, cl, cl + .6)); return dict(lean=((8 if i == 0 else 2) * on + 5 * bump(t, 0, .7), 0, s * 4 * np.sin(5 * t + i) * (on + bump(t, 0, 1.2)) * .7), hips=(s * .25, 1), sit=(1.0, 1.2, 1.05)[i], feet={q: (squat if i == 2 else brace)[q](rig, legs[n + q], t) for q in ("Outer", "Inner")}, hang=(-8, 0, 0), legs=kick(t, i + s, 1.4, .5), grip=i == 2 and dn - .1 < t < cl + .9)
    return clip(rig, "stagger", T, np.concatenate([motion.grid(T, (0, .7), (cl, cl + 1.8), n=62), np.linspace(dn - .45, dn + .45, 25)]), move, manner, weakSpotOpen=[dn, cl + .3], events=[dict(t=0.0, name="Hit"), dict(t=dn, name="WeakSpotOpen"), dict(t=cl, name="WeakSpotClosing"), dict(t=T, name="Recovered")])


# ------------------------------------------------------------------ death: one after another the footmen give way sideways; the head comes down flat between them, sighs, and shuts its eyes
def death(rig):
    T, g0, g1 = 7.6, 1.55, 2.25; legs = {l["name"]: l for l in rig.legs}; hinge = np.asarray(rig.j["RightMidTorso"]["pos"], float) * [0, 1, 1]
    def rot_(t): return np.array([key(t, [(0, 0), (.2, -4, "out"), (.7, 3.5), (1.2, -1.5), (g0, -4), (g1 - .12, -7, "in"), (g1, -1.5, "in"), (g1 + .16, -3), (g1 + .34, -1.5), (T, -1.5)])[0], 0, key(t, [(0, 0), (.2, 4, "out"), (.7, -5), (1.2, 4.5), (g0, 2), (g1, -2, "in"), (g1 + .7, 2.5), (g1 + 1.5, -4.0), (g1 + 2.0, -3.4), (T, -3.6)])[0]])
    def down(rot):
        if not getattr(rig, "hull", None): return np.array([0, -2.0, 0])
        y, _ = low(rig, Z, rot); return np.array([0, -y, 0])
    def move(t):
        rot = rot_(t); f = fall(t); up = root_at(rig, rot, hinge, hinge + [0, float(key(t, [(0, 0), (.2, 0), (.7, -.35), (1.2, -.18), (g0, -.40), (T, -.40)])[0]), 0]); bed = down(rot)
        q = dict(pos=up + (bed - up) * f, rot=rot, Jaw=(float(key(t, [(0, -2), (.2, -15, "out"), (.7, -6), (g0, -9), (g1, -2, "in"), (g1 + .3, -9), (3.6, -7), (4.6, -13), (6.0, -9), (T, -9)])[0]), 0, 0))
        q.update(eyes(float(key(t, [(0, -10), (.8, 18), (g0, -8), (g1 + .4, 0), (3.6, 16), (5.4, 44), (T, 44)])[0]), float(key(t, [(0, 0), (.4, -26), (1.0, 26), (g1, 0), (3.2, -14), (4.4, 6), (T, 6)])[0]), tuple(float(key(t, [(0, r), (.2, w, "out"), (1.2, r), (g1, w - 16), (g1 + .8, r - 12), (3.6, r + 6), (5.6, e), (T, e)])[0]) for r, w, e in ((6, 56, -74), (-10, 34, -48))))); return q
    fall = lambda t: float(key(t, [(g0, 0), (g1, 1, "in"), (g1 + .14, .955, "out"), (g1 + .30, 1, "in"), (T, 1)])[0]); first = dict(Front=0.0, Mid=.06, Back=.11)
    def manner(n, s, i, t):
        d = first[("Front", "Mid", "Back")[i]] + (.05 if s < 0 else 0); feet = {}; yaw = (.30, -.06, -.34)[i]
        for q, o, dy in (("Outer", 2.42, -.36), ("Inner", 3.22, .36)):
            u = float(np.clip((t - g0 - .02 - d) / .50, 0, 1)); m = ease(u, 0, 1); off, p = motion.roll(rig, legs[n + q], Z, 22 * bump(t, .1, .7)); feet[q] = (np.asarray(off) + np.array([s * o * m, .62 * np.sin(np.pi * u) ** .6, (dy * .55 - yaw * 1.5) * m]), (p * (1 - m), 0, s * 66 * m))
        return dict(lean=(6 * bump(t, .1, 1.2), 0, s * 4 * np.sin(5 * t + i) * (1 - ease(t, g0, g1))), hips=(s, -yaw), sit=.86, tip=48 * ease(t, g0 + d * .6, g0 + .42 + d * .6), feet=feet, hang=(0, 0, s * 10), legs=kick(t, i, 1, .4), grip=t >= g0)
    return clip(rig, "death", T, np.concatenate([motion.grid(T, (0, .8), (g0, g1 + .4), n=60), np.linspace(g0, g1 + .6, 34)]), move, manner, holds=True, legsGiveWay=g0, events=[dict(t=0.0, name="Hit"), dict(t=g0, name="LegsGiveWay"), dict(t=g1, name="BodyDown"), dict(t=4.6, name="FadeGlow"), dict(t=T, name="End")])


CLIPS = dict(stagger=stagger, death=death, walk=walk, slam=None, sweep=None, faceplant=faceplant, cheekright=lambda rig: cheekdrop(rig, 1, "cheekright"), cheekleft=lambda rig: cheekdrop(rig, -1, "cheekleft"))
