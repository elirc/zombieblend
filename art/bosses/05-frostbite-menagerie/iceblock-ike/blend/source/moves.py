"""Clips of Iceblock Ike.  His arms are two rigid bars, so they are posed by where they point in the world and which way the rings face, not by shoulder angles."""
from kit import *

LOW = None
key1 = lambda t, k: float(motion.curve(t, k)[0])
key3 = lambda t, k: motion.curve(t, k)
STILL = lambda l, t: ((0, 0, 0), 0)


def basis(d, n):
    d = np.asarray(d, float) / np.linalg.norm(d); n = np.asarray(n, float); n = n - d * (n @ d); n = n / np.linalg.norm(n); return np.stack([d, n, np.cross(d, n)], 1)


def aim(az, el, s):
    """Direction in Roblox axes: az 0 = forwards, 90 = out to his own side, 180 = back; el = degrees above the horizontal."""
    a, e = np.radians(az), np.radians(el); return np.array([s * np.cos(e) * np.sin(a), np.sin(e), -np.cos(e) * np.cos(a)])


class Arm:
    """Rest directions of one arm: shoulder to ring, and which way the ring faces."""
    def __init__(self, rig, s):
        n = "Right" if s > 0 else "Left"; self.s, self.names = s, (n + "UpperArm", n + "LowerArm", n + "Hand"); self.sh = np.array(rig.j[n + "UpperArm"]["pos"], float); self.ring = b2r(np.array([3.11 * s, 0, 11.76])); d = self.ring - self.sh; self.len = np.linalg.norm(d); self.d = d / self.len
        a = np.radians(24); self.n = np.array([np.sin(a) * s, 0, -np.cos(a)]); self.B = basis(self.d, self.n); self.az = 90.0; self.el = float(np.degrees(np.arcsin(self.d[1])))

    def pose(self, out, parent, az, el, face, flex=0.0, whip=0.0, nod=0.0):
        """parent: world rotation of the upper torso.  face: which way the ring looks (world, for the right side; mirrored for the left).  flex: the elbow closes inwards.  whip: the outer half trails behind.  nod: the ring tips on its eye."""
        f = np.array([face[0] * self.s, face[1], face[2]], float); R = basis(aim(az, el, self.s), f) @ self.B.T; out[self.names[0]] = to_euler(parent.T @ R)
        out[self.names[1]] = to_euler(axis_rot(self.n, flex * self.s) @ axis_rot(self.B[:, 2], whip)); out[self.names[2]] = to_euler(axis_rot(self.n, nod * self.s))


REST_FACE = (np.sin(np.radians(24)), 0, -np.cos(np.radians(24)))
FACE_IN = (-1, 0, 0)


def turned(ch): return euler(np.asarray(ch.get("rot", (0, 0, 0)), float)) @ euler(np.asarray(ch.get("Waist", (0, 0, 0)), float))


def smooth_angles(A, joints):
    """The same rotation can be written in several ways: keep the one nearest to the key before, so that nothing spins between two keys."""
    for j in joints:
        K = [np.array(k, float) for k in A["joints"][j]]
        for i in range(1, len(K)):
            e, p = K[i], K[i - 1]; K[i] = min((c - 360 * np.round((c - p) / 360) for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180]))), key=lambda c: float(np.abs(c - p).sum()))
        A["joints"][j] = [[round(float(x), 2) + 0.0 for x in k] for k in K]
    return A


ARMS = ("RightUpperArm", "LeftUpperArm", "RightLowerArm", "LeftLowerArm", "RightHand", "LeftHand")


def lowest(rig, parts, pose, root):
    W = rig.solve(pose, root); return min(float((rig.hull[p] @ W[p][1, :3]).min() + W[p][1, 3]) for p in parts if p in rig.hull)


def until(f, a, b, n=22):
    """Where f, positive at a, reaches zero on the way to b."""
    if f(b) > 0: return b
    for _ in range(n): m = (a + b) / 2; a, b = (m, b) if f(m) > 0 else (a, m)
    return a


# ---------------------------------------------------------------- walk
def walk(rig):
    """Bow-legged and top-heavy: he throws his weight over one point, drags the other leg round it and sets it down.  The rings swing late, high above him."""
    T, duty = 3.0, .64; R, L = Arm(rig, 1), Arm(rig, -1)

    def make(sink, reach):
        sw = 2.9 * reach
        def move(t):
            a = 2 * np.pi * t / T; s = np.sin(a - .40); c2 = np.cos(2 * (a - .66)); d = dict(pos=(-.62 * s, -.34 - sink - .10 * c2, 0), rot=(-4 + 1.4 * c2, 8 * np.cos(a), 5.5 * s), Waist=(-5 - 1.6 * np.cos(2 * a - 2.0), -9 * np.cos(a), -7.0 * s), Neck=(8 + 3 * np.cos(2 * a - 2.6), 3 * np.cos(a), 5 * s))
            M = turned(d)
            for m, ph in ((R, 0), (L, np.pi)):
                w = np.sin(a - 1.05); m.pose(d, M, 90 - 13 * np.cos(a - .55 + ph), m.el - 5 - 5.5 * w * m.s + 2.0 * np.cos(2 * a - 1.4), REST_FACE, 2.5 * np.cos(2 * a - 2.2), 5 * np.cos(a - 1.3 + ph), 5 * np.cos(2 * a - 2.8))
            return d
        feet = lambda l, t: motion._step(rig, l, t, T, sw, duty, .95 if l["side"] > 0 else 1.05, 16 if l["side"] > 0 else 22, .05, .0)
        return bake(rig, "walk", T, np.linspace(0, T, 49), move, feet, True, guard="trunk", groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
    return smooth_angles(motion.fit(make, rig, "walk"), ARMS)


# ---------------------------------------------------------------- clap
def clap(rig):
    """Sinks back and opens both arms as wide as they go, holds them there, then throws them shut: the rings meet flat against each other in front of him and spring apart."""
    T, up, hit = 5.2, 1.75, 2.08; R, L = Arm(rig, 1), Arm(rig, -1); y0 = -.34

    def make(sink, rc):
        def body(t):
            return tracks(t, pos=[(0, (0, y0 - sink, 0)), (.8, (0, y0 - .35 - sink, .55)), (up, (0, y0 - .20 - sink, .75)), (hit, (0, y0 - .80 - sink, -.75), "in"), (hit + .9, (0, y0 - .74 - sink, -.65)), (T, (0, y0 - sink, 0))], rot=[(0, -4), (.8, 4), (up, 9), (hit, -15, "in"), (hit + .12, -12), (hit + .9, -13), (T, -4)],
                          Waist=[(0, -5), (.8, 8), (up, 17), (hit, -27, "in"), (hit + .12, -23), (hit + .9, -24), (T, -5)], Neck=[(0, 8), (.8, -6), (up, -14), (hit - .06, 4), (hit + .10, 24), (hit + .5, 12), (hit + .9, 16), (T, 8)])
        def close(t, gap=.29):
            """az at which the ring of this moment stands `gap` studs beside the middle"""
            return lambda M, m, el: -float(np.degrees(np.arcsin(np.clip((abs((M @ (m.sh - RIV))[0]) - gap) / (m.len * np.cos(np.radians(el))), -1, 1))))
        def move(t):
            d = body(t); M = turned(d); shake = 1.3 * np.sin(t * 34) * float(ease(t, 1.0, 1.3) * (1 - ease(t, up, up + .05)))
            el = key1(t, [(0, R.el - 5), (.55, 52), (1.05, 24), (up, 14), (hit, -25, "in"), (hit + .10, -20), (hit + .9, -27), (hit + 1.7, 6), (T - .5, R.el - 9), (T, R.el - 5)]); k = key1(t, [(0, 0), (1.0, .85), (up, 1), (hit, 1), (T, 1)])
            face = key3(t, [(0, REST_FACE), (.9, (.05, .1, -1)), (up, (-.30, .30, -1)), (hit - .06, FACE_IN), (hit + 1.0, FACE_IN), (hit + 1.9, (-.3, 0, -1)), (T, REST_FACE)])
            for m in (R, L):
                z = close(t)(M, m, el); az = key1(t, [(0, 90), (.55, 94), (1.05, 112), (up, 122), (hit, z, "in"), (hit + .09, z + 7, "out"), (hit + .22, z + 1.2, "in"), (hit + .32, z + 3), (hit + .9, z + 5), (hit + 1.7, 48), (T - .4, 88), (T, 90)])
                ring = 5 * np.sin((t - hit) * 40) * np.exp(-(t - hit) * 5) if t > hit else 0; m.pose(d, M, az + shake, el, face, key1(t, [(0, 0), (up, -8), (hit - .08, -10), (hit, 0), (hit + .3, 3), (T, 0)]), key1(t, [(0, 0), (.8, 8), (up, 12), (hit - .07, 16), (hit, 0, "in"), (hit + .12, -4), (hit + .4, 0), (T, 0)]) * 0, ring)
            return d
        ts = np.unique(np.r_[motion.grid(T, (up, hit + .02), (hit, hit + .4), hit, n=52), np.linspace(up, hit, 14)])
        return bake(rig, "clap", T, ts, move, STILL, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .05, 3), round(hit + .14, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=hit, name="Clang"), dict(t=round(hit + 1.0, 3), name="Release"), dict(t=T, name="Recovered")])
    A = smooth_angles(motion.fit(make, rig, "clap"), ARMS); return motion.mark_hit(rig, A, hit, ["RightHand", "LeftHand"], path=False)


RIV = np.array([0, 5.6, 0])


# ---------------------------------------------------------------- stamp
def stamp(rig):
    """Leans right over his bare point, heaves the ice block up beside his chest, trembles there, and stamps it down a long step ahead."""
    T, up, hit = 5.4, 1.85, 2.16; R, L = Arm(rig, 1), Arm(rig, -1); y0 = -.34; back0, back1 = 3.25, 4.15

    def make(sink, rc):
        def feet(l, t):
            if l["side"] < 0: return np.zeros(3), 0
            w = np.sin(t * 31) * .035 * float(ease(t, 1.1, 1.4) * (1 - ease(t, up, up + .04)))
            y = key1(t, [(.35, 0), (1.15, 3.15), (up, 3.55), (hit, 0, "in")]) if t < hit else .62 * bump(t, back0, back1); f = key1(t, [(.35, 0), (1.15, 1.35), (up, 1.55), (hit, 2.0, "in"), (back0, 2.0), (back1, 0)]) * rc; x = key1(t, [(.35, 0), (1.15, -.30), (up, -.35), (hit, .10, "in"), (back0, .10), (back1, 0)]); p = key1(t, [(.35, 0), (.60, -12), (1.15, 20), (up, 30), (hit - .05, 9, "in"), (hit, 0), (back0, 0), (back0 + .2, -10), (back1 - .1, 4), (back1, 0)])
            return np.array([x, y + w, -f]), p
        def move(t):
            d = tracks(t, pos=[(0, (0, y0 - sink, 0)), (.45, (-.95, y0 - .40 - sink, .15)), (1.15, (-1.95, y0 - .12 - sink, .25)), (up, (-2.10, y0 - .05 - sink, .35)), (hit, (-.30, y0 - .95 - sink, -.95), "in"), (hit + .10, (-.25, y0 - .72 - sink, -.95)), (hit + .28, (-.25, y0 - .88 - sink, -.95)), (back0, (-.75, y0 - .55 - sink, -.75)), (back1, (-.45, y0 - .25 - sink, -.15)), (T, (0, y0 - sink, 0))],
                       rot=[(0, -4), (.45, (-6, 0, 2)), (1.15, (3, 6, 9)), (up, (8, 8, 12)), (hit, (-13, -4, -3), "in"), (hit + .3, (-10, -4, -2)), (back0, (-6, 0, 4)), (back1, (-4, 0, 2)), (T, -4)], Waist=[(0, -5), (.45, (-9, 0, 2)), (1.15, (3, -8, -6)), (up, (9, -10, -8)), (hit, (-21, 4, 3), "in"), (hit + .3, (-15, 4, 2)), (back0, -8), (T, -5)], Neck=[(0, 8), (1.15, (-8, -14, 0)), (up, (-14, -16, 0)), (hit, (20, -6, 0)), (hit + .4, (8, -8, 0)), (T, 8)])
            M = turned(d); shake = 1.4 * np.sin(t * 31) * float(ease(t, 1.1, 1.4) * (1 - ease(t, up, up + .04))); jolt = np.exp(-(t - hit) * 4.2) * np.sin((t - hit) * 24) if t > hit else 0
            for m in (R, L):
                r = m.s > 0; el = key1(t, [(0, m.el - 5), (.45, m.el - 8), (1.15, 58 if r else 26), (up, 66 if r else 18), (hit, 30 if r else 34, "in"), (hit + .5, 42), (back0, 50), (T, m.el - 5)]); az = key1(t, [(0, 90), (1.15, 78 if r else 104), (up, 72 if r else 112), (hit, 100, "in"), (hit + .5, 94), (T, 90)])
                m.pose(d, M, az, el + shake + 7 * jolt, REST_FACE, 5 * jolt, key1(t, [(0, 0), (up, 0), (hit - .04, 12 if r else 8), (hit + .10, -10), (hit + .4, 0), (T, 0)]), 9 * jolt)
            return d
        return bake(rig, "stamp", T, motion.grid(T, (.35, .8), (up, hit + .12), (hit, hit + .5), (back0, back1), hit, n=46), move, feet, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .05, 3), round(hit + .14, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=back0, name="Release"), dict(t=T, name="Recovered")])
    A = smooth_angles(motion.fit(make, rig, "stamp"), ARMS); return motion.mark_hit(rig, A, hit, ["RightFoot"], path=False)


# ---------------------------------------------------------------- stagger
def stagger(rig):
    """Knocked on to his back foot with the rings flying; then the bars go slack: he sags with the arms hanging and the rivet bare, and hauls himself together again."""
    T = 5.6; open_ = [1.7, 3.5]; R, L = Arm(rig, 1), Arm(rig, -1); y0 = -.34

    def make(sink, rc):
        def feet(l, t):
            if l["side"] > 0: return np.zeros(3), 0
            g = key1(t, [(.10, 0), (.55, 1), (3.95, 1), (4.55, 0)]) * rc; return np.array([-.25 * g, .75 * (bump(t, .10, .55) + bump(t, 3.95, 4.55)), 1.35 * g]), -10 * bump(t, .10, .55)
        def move(t):
            br = 1.5 * np.sin(t * 6) * float(ease(t, 1.6, 1.9) * (1 - ease(t, 3.2, 3.5)))
            d = tracks(t, pos=[(0, (0, y0 - sink, 0)), (.18, (0, y0 + .02 - sink, .35)), (.6, (-.25, y0 - .45 - sink, .95)), (1.1, (.15, y0 - .55 - sink, .95)), (1.7, (0, y0 - 1.05 - sink, .75)), (3.5, (0, y0 - 1.0 - sink, .75)), (4.6, (0, y0 - .30 - sink, .15)), (T, (0, y0 - sink, 0))], rot=[(0, -4), (.18, (10, 6, 0)), (.6, (13, 10, 5)), (1.1, (8, -8, -5)), (1.7, (10, -4, 0)), (3.5, (9, -4, 0)), (4.5, -6), (T, -4)],
                       Waist=[(0, -5), (.18, (15, 8, 0)), (.6, (18, 12, 5)), (1.1, (4, -10, -5)), (1.7, (-14, 4, -5)), (3.4, (-12, 4, -5)), (4.4, (-14, 0, 0)), (T, -5)], Neck=[(0, 8), (.16, -20), (.5, (26, 10, 8)), (1.1, (4, -18, -10)), (1.7, (-20, 8, -12)), (3.3, (-16, 6, -10)), (4.2, (14, 0, 0)), (T, 8)]); d["Waist"] = d["Waist"] + [br, 0, 0]
            M = turned(d)
            for m in (R, L):
                r = m.s > 0; el = key1(t, [(0, m.el - 5), (.20, 48), (.55, 62 if r else 38), (.95, 30 if r else 52), (1.7, -47 if r else -40, "in"), (1.85, -40 if r else -34), (2.05, -46 if r else -39), (3.4, -45 if r else -38), (4.3, 20), (T, m.el - 5)]); az = key1(t, [(0, 90), (.20, 122), (.55, 104 if r else 128), (1.7, 96 if r else 106), (3.4, 92 if r else 104), (4.3, 74), (T, 90)]); sw = 2.5 * np.sin(t * 3.1 + m.s) * float(ease(t, 1.9, 2.2) * (1 - ease(t, 3.2, 3.5)))
                m.pose(d, M, az + sw, el, REST_FACE if t < .6 else key3(t, [(.6, REST_FACE), (1.7, (.7, .2, -.8)), (3.5, (.7, .2, -.8)), (T, REST_FACE)]), key1(t, [(0, 0), (.25, -10), (1.0, 6), (1.75, -10), (2.0, 4), (3.5, 2), (T, 0)]), key1(t, [(0, 0), (.2, 14), (.6, -8), (1.2, 4), (T, 0)]), key1(t, [(0, 0), (.3, 16), (.8, -14), (1.3, 8), (1.75, -16), (2.1, 10), (2.5, -4), (T, 0)]))
            return d
        return bake(rig, "stagger", T, motion.grid(T, (0, .6), (.1, .56), (1.1, 2.1), (3.95, 4.55), n=46), move, feet, guard="trunk", weakSpotOpen=open_, events=[dict(t=0.0, name="Hit"), dict(t=open_[0], name="WeakSpotOpen"), dict(t=open_[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])
    return smooth_angles(motion.fit(make, rig, "stagger"), ARMS)


# ---------------------------------------------------------------- death
def death(rig):
    """The rivet gives.  He sways on his points, tips back over the heel of the ice block like a felled mast, lands flat on his back, and the arms and then the legs clang down on both sides, spread like tongs that somebody dropped."""
    T, g0, g1 = 5.6, 1.75, 2.75; R, L = Arm(rig, 1), Arm(rig, -1); y0 = -.34; J = RIV; heel = np.array([0, 0.0, 1.30]); body = ["LowerTorso", "UpperTorso", "Head"]
    fall = lambda t: key1(t, [(g0, 0), (g0 + .35, .06), (g1, 1, "in")])
    lie = dict(Waist=(-4, 0, 0), Neck=(-14, 22, 0)); flat = 87.0; low = lambda th, p: lowest(rig, body, {**lie, **p}, ((0, 0, 0), (th, 0, 0)))
    rest = -lowest(rig, ["LowerTorso", "UpperTorso"], lie, ((0, 0, 0), (flat, 0, 0)))                    # how high the rivet lies above the floor, minus its height at rest

    def move(t):
        u = fall(t); th = flat * u; hop = .30 * bump(t, g1, g1 + .38) + .07 * bump(t, g1 + .38, g1 + .62)
        d = tracks(t, pos=[(0, (0, y0, 0)), (.25, (0, y0 + .05, .35)), (.75, (.35, y0 - .30, -.25)), (1.25, (-.35, y0 - .25, .15)), (g0, (0, y0 - .12, .2)), (g0 + .4, (0, -.04, 0))], rot=[(0, -4), (.25, (9, 5, 0)), (.75, (-7, -8, -5)), (1.25, (2, 7, 5)), (g0, (5, 0, 0)), (g0 + .4, 0)], Waist=[(0, -5), (.25, (12, 6, 0)), (.75, (-16, -8, -4)), (1.25, (4, 8, 5)), (g0, (12, 0, 0)), (g1 - .1, (8, 0, 0)), (g1 + .12, lie["Waist"], "in"), (T, lie["Waist"])], Neck=[(0, 8), (.25, -18), (.75, (18, 12, 8)), (1.25, (-6, -14, -8)), (g0, (-16, 0, 0)), (g1 - .1, (-28, 0, 0)), (g1 + .15, (-4, 8, 0), "in"), (g1 + .6, lie["Neck"]), (T, lie["Neck"])])
        if u > 0:
            q = euler((th, 0, 0)); p = heel + q @ (J + d["pos"] * (1 - u) - heel) - J; w = ease(th, 45, flat); p[1] = p[1] * (1 - w) + rest * w; d["pos"] = p + [0, hop, 0]; d["rot"] = d["rot"] * (1 - u) + np.array([th - 5 * hop, 0, 0])
        if u > .5: k = lowest(rig, body, {j: d[j] for j in ("Waist", "Neck")}, (d["pos"], d["rot"])); d["pos"] = d["pos"] - [0, min(k, 0), 0]
        M = turned(d)
        for m in (R, L):
            r = m.s > 0; late = 0 if r else .16; el = key1(t, [(0, m.el - 5), (.22, 46), (.75, 72 if r else 58), (1.25, 56 if r else 74), (g0, 60), (g1 - .15, 62)]); az = key1(t, [(0, 90), (.22, 122), (.75, 70), (1.25, 108), (g0, 96), (g1 - .15, 40 if r else 55)]); face = np.array(REST_FACE)
            if t > g1 - .15:                                                              # over the top and down on to the floor beside his head
                k = key1(t, [(g1 - .15, 0), (g1 + .42 + late, 1, "in"), (g1 + .56 + late, .955, "out"), (g1 + .70 + late, 1, "in"), (T, 1)]); a = np.array(aim(40 if r else 55, 62, m.s)); b = aim(FL[m.s][0], FL[m.s][1], m.s); ang = np.arccos(np.clip(a @ b, -1, 1)); v_ = (np.sin((1 - k) * ang) * a + np.sin(k * ang) * b) / np.sin(ang); f = np.array([REST_FACE[0] * m.s, 0, REST_FACE[2]]) * (1 - ease(t, g1 - .15, g1 + .30)) + np.array([0, 1.0, 0]) * ease(t, g1 - .15, g1 + .30); d[m.names[0]] = to_euler(M.T @ basis(v_, f) @ m.B.T); d[m.names[1]] = (0, 0, 0); d[m.names[2]] = (0, 0, 0)
            else: m.pose(d, M, az, el, face)
        return d

    def feet(l, t):
        th = flat * fall(t); r = l["side"] > 0; Ak = np.array(rig.j[l["foot"]]["pos"], float); piv = np.array([Ak[0], 0, 1.30 if r else 1.30]); p = piv + euler((th, 0, 0)) @ (Ak - piv); f = ease(t, g1 - .10, g1 + (.34 if r else .55)); h = lambda pitch: -min(0, 0) - float(((rig.hull[l["part"]] - Ak) @ euler((pitch, 0, 0)).T)[:, 1].min())
        end = p.copy(); end[1] = h(90) + .01; end[0] += l["side"] * .45; end[2] += .30; q = p * (1 - f) + end * f; q[1] = max(q[1], h(th + 3 * f)); return q - Ak, th + 3 * f

    FL = {1: (150, 0), -1: (128, 0)}
    for s, m in ((1, R), (-1, L)):                                                       # the angle at which each arm meets the floor
        def gap(el):
            M = euler((flat, 0, 0)) @ euler(lie["Waist"]); return lowest(rig, [m.names[1], m.names[2]], {**lie, m.names[0]: to_euler(M.T @ basis(aim(FL[s][0], el, s), (0, 1, 0)) @ m.B.T)}, ((0, rest, 0), (flat, 0, 0)))
        FL[s] = (FL[s][0], until(gap, 25, -30))
    A, miss = bake(rig, "death", T, motion.grid(T, (0, .5), (g0, g1), (g1 - .15, g1 + .9), n=48), move, feet, guard="trunk", holds=True, legsGiveWay=round(g0 + .10, 3), events=[dict(t=0.0, name="Hit"), dict(t=g0, name="Topples"), dict(t=g1, name="BodyDown"), dict(t=round(g1 + .42, 3), name="Clang"), dict(t=round(g1 + .58, 3), name="Clang"), dict(t=round(g1 + 1.0, 3), name="FadeGlow"), dict(t=T, name="End")])
    if miss > .05: print("   note: death: a leg is %.2f studs short" % miss)
    return smooth_angles(A, ARMS)
