"""Clips of Old Crossbar.  It works itself: the bar moves first, then the limb that hangs from that end jumps.  Nothing in the body pushes, everything is lifted and dropped.
In the rest pose the bar is already overhead.  AIM says where the hand and the bar should be (Blender axes, world); the arm angles for that were solved once and are kept in armkeys.py."""
from kit import *
import motion
from armkeys import KEYS

sn, cs, pi = np.sin, np.cos, np.pi
READY = {k: q[0][1] for k, q in KEYS.get("ready", {}).items()}                          # how the bar is carried between blows
STR = ("StringA", "StringB", "StringC", "StringD")

# clip: [(time, grip, direction of the handle, up side of the bar[, how it gets there])]
AIM = dict(
    ready=[(0, (1.12, .10, 12.62), (-.17, .93, .33), (0, -.3, 1))],
    slam=[(.60, (.7, 1.5, 10.7), (-.2, .95, -.12), (0, .1, 1)), (1.30, (1.6, -1.9, 13.4), (-.22, .25, .94), (.05, -.96, .25)), (1.85, (1.5, -2.7, 13.3), (-.30, -.42, .86), (.1, -.88, -.45)), (2.20, (1.5, -2.8, 13.2), (-.30, -.48, .82), (.1, -.85, -.5)),
          (2.36, (2.1, 1.9, 12.2), (-.15, .55, .82), (0, -.82, .55)), (2.48, (1.05, 5.45, 2.42), (-.10, .88, -.47), (0, .47, .88), "in"), (3.25, (1.05, 5.35, 2.45), (-.10, .88, -.47), (0, .47, .88)), (3.60, (2.7, 4.3, 6.6), (-.12, .98, -.05), (0, .05, 1)), (4.05, (1.7, 2.3, 10.2), (-.15, .97, .16), (0, -.15, 1))],
    unwind=[(.55, (2.9, .8, 11.3), (.42, .85, .20), (0, -.2, 1)), (1.10, (4.9, .9, 8.2), (.88, .45, -.05), (.05, 0, 1)), (1.70, (5.3, .7, 6.3), (.96, .12, -.20), (.2, 0, 1)), (3.35, (5.3, .7, 6.3), (.96, .12, -.20), (.2, 0, 1)), (3.95, (4.4, .9, 8.8), (.75, .62, 0), (0, 0, 1)), (4.40, (2.6, .4, 11.6), (.25, .95, .18), (0, -.2, 1))],
    stagger=[(.25, (2.6, -2.2, 12.9), (.30, -.10, .94), (.2, -.95, 0)), (.75, (4.1, -1.2, 10.4), (.75, -.25, .55), (-.4, -.6, .7)), (1.40, (4.3, -1.6, 4.15), (.38, .20, -.90), (.85, .40, .45)), (3.55, (4.3, -1.6, 4.15), (.38, .20, -.90), (.85, .40, .45)), (4.15, (4.0, 1.0, 9.0), (.60, .75, .10), (0, 0, 1))],
    death=[(.35, (.9, -1.0, 13.6), (-.2, .9, .4), (0, -.4, .9)), (1.20, (.9, -1.0, 13.6), (-.2, .88, .44), (0, -.44, .88)), (1.72, (2.9, .2, 9.2), (.25, .90, .35), (.1, -.3, .9)), (2.15, (4.4, -2.0, 5.0), (.60, .72, .10), (0, -.1, 1)), (2.62, (4.9, -4.7, 1.42), (.80, .60, .03), (0, 0, 1), "in"), (2.85, (4.9, -4.7, 1.75), (.80, .59, .12), (0, -.1, 1)), (3.05, (4.9, -4.7, 1.42), (.80, .60, .03), (0, 0, 1), "in")])

# left arm in the death: [(time, elbow, wrist, direction of the hand[, ease])]
AIM_L = dict(death=[(2.36, (-3.6, -4.2, 3.4), (-4.9, -5.0, 5.3), (-.4, -.6, .7)), (2.56, (-3.95, -5.7, .70), (-4.75, -7.9, .62), (-.35, -.93, .02), "in"), (2.72, (-3.95, -5.7, .90), (-4.7, -7.8, 1.15), (-.35, -.93, .2)), (2.90, (-3.95, -5.7, .70), (-4.75, -7.9, .62), (-.35, -.93, .02), "in")])


def arm(name, start, end=None):
    """Tracks of the right arm: rest, the solved poses, rest again."""
    K = KEYS.get(name, {}); T = end; out = {}
    for ch in ("ArmR", "ElbowR", "WristR"): out[ch] = [(0, start.get(ch, 0))] + K.get(ch, []) + ([(T, start.get(ch, 0))] if T else [])
    return out


# ---------------------------------------------------------------- strings
def _near(a, b):
    """The spelling of the angles a that is closest to b, so that nothing spins between two keys."""
    c = [np.array(a, float), np.array([a[0] + 180, 180 - a[1], a[2] + 180], float)]; c = [q + 360 * np.round((b - q) / 360) for q in c]; return min(c, key=lambda q: np.abs(q - b).sum())


def strings(rig, A):
    """The cut strings swing from the bar as free pendulums: they trail behind a swing, lie on the floor and slide off the body."""
    T, loop = A["length"], A["loop"]; dt = 1 / 90; n = int(round(T / dt)); ts = np.arange(n + 1) * T / n; Ws = [rig.solve(*motion.sample(A, min(t, T - 1e-6) if loop else t)) for t in ts]; keys = np.array(A["times"])
    if loop: Ws[-1] = Ws[0]
    fat = [("Head", (0, 1.25, 11.3), 1.42), ("UpperTorso", (0, 0, 8.0), 1.72), ("LowerTorso", (0, 0, 6.2), 1.25)] + [(s + "UpperArm", (m * 2.4, -.1, 9.8), .85) for s, m in (("Left", -1), ("Right", 1))]; C = [[(W[p] @ np.append(b2r(c), 1))[:3] for p, c, _ in fat] for W in Ws]
    for j in STR:
        q = rig.j[j]; p, ln = np.array(q["pos"], float), q["len"] + .42; P = np.array([(W["RightHand"] @ np.append(p, 1))[:3] for W in Ws]); R = [W["RightHand"][:3, :3] for W in Ws]; acc = np.gradient(np.gradient(P, dt, axis=0), dt, axis=0); acc = np.clip(acc, -90, 90); x = np.array([0, -1.0, 0]); vel = np.zeros(3); g = (2 * pi * .52) ** 2; X = np.zeros((n + 1, 3))
        for rnd in range(3 if loop else 1):
            for i in range(n + 1):
                f = g * (np.array([0, -1.0, 0]) - x) - 1.1 * vel - acc[i] / (ln * .75); vel = vel + f * dt; vel = vel - x * (vel @ x); x0 = x; x = unit(x + vel * dt).astype(float)
                for c, (_, _, r) in zip(C[i], fat):
                    for u in (.35, .7, 1.0):
                        d = P[i] + x * ln * u - c; e = np.linalg.norm(d)
                        if e < r: x = unit(c + d / max(e, 1e-6) * r - P[i]).astype(float)
                lo = (.13 - P[i][1]) / ln
                if x[1] < lo:
                    lo = min(lo, .999); h = np.array([x[0], 0, x[2]]); h = h if np.linalg.norm(h) > .05 else np.array([p[0] * .3, 0, -.4]); x = np.array([0, lo, 0]) + h / np.linalg.norm(h) * np.sqrt(1 - lo * lo); vel = vel * .8
                X[i] = x
                if x is not x0: vel = vel - x * (vel @ x)
        if loop: k = np.linspace(0, 1, n + 1)[:, None] ** 3; X = X * (1 - k) + X[0] * k
        last = np.zeros(3); out = []
        for t in keys:
            i = int(round(t / T * n)); y = R[i].T @ unit(X[i]); d0 = np.array([0, -1.0, 0]); ax = np.cross(d0, y); s = np.linalg.norm(ax); a = to_euler(axis_rot(ax / s, np.degrees(np.arctan2(s, d0 @ y)))) if s > 1e-6 else np.zeros(3); last = _near(a, last); out.append(last)
        if loop: out[-1] = out[0]
        A["joints"][j] = [[round(float(v_), 2) + 0.0 for v_ in a] for a in out]
    return A


def act(rig, name, T, times, body, feet, loop=False, limp=True, **k):
    """bake() with the strings out of the way (they would hold the arm off the floor), then the strings on their own.  limp=False: the left forearm and the coat tails follow their keys instead of swinging."""
    keep = {j: rig.j[j]["dangle"] for j in STR + (() if limp else ("LeftLowerArm", "LeftHand", "LeftTail", "RightTail"))}; hull = rig.hull; rig.hull = {p: h for p, h in hull.items() if p not in STR}
    for j in keep: rig.j[j]["dangle"] = None
    try: A, miss = motion.bake(rig, name, T, times, body, feet, loop, **k)
    finally:
        rig.hull = hull
        for j, d in keep.items(): rig.j[j]["dangle"] = d
    if miss > .02: print("   note: %s: a leg falls %.2f studs short" % (name, miss))
    return strings(rig, A), miss


planted = lambda l, t: ((0, 0, 0), 0)
G = dict(ArmR=0, ElbowR=0, WristR=0)


def walk(rig):
    """The bar tips, the knee on that side is yanked up with the toes hanging, then the string is let go and the clog drops."""
    T, sw, duty = 2.8, 2.9, .62
    def make(sink, rc):
        s = sw * rc
        def body(t):
            a = 2 * pi * t / T; w = sn(a - .30); two = sn(2 * a - 1.0)
            return dict(pos=(-.42 * w, -.36 - sink + .20 * two, .06 * two), rot=(-3 + 1.5 * two, 6 * cs(a), 3.5 * w), Waist=(-7 - 3.0 * sn(2 * a - 1.9), -11 * cs(a - .3), -7 * sn(a - .55)), Neck=(5 + 5.5 * sn(2 * a - 2.4), 9 * cs(a - .9), 9 * sn(a - 1.15)), Jaw=(-7 - 7 * max(sn(2 * a - 2.0), 0), 0, 0),
                        ArmR=np.add(READY.get("ArmR", 0), (3 * two, 0, 5 * w)), ElbowR=np.add(READY.get("ElbowR", 0), (0, 0, -5 * w)), WristR=np.add(READY.get("WristR", 0), (3 * two, 0, 15 * sn(a - .05))), ArmL=(6 * two, 0, -13 * sn(a - .15)))
        def feet(l, t):
            u = (t / T - l["phase"]) % 1; z0 = -s / 2 - .10; o = lambda y, z: (l["side"] * -.10, y, z)
            if u < duty: q = u / duty; return motion.roll(rig, l, o(0, z0 + s * q), 16 * ease(q, .80, 1))
            q = (u - duty) / (1 - duty); go = ease(q, .22, .92); o1, p1 = motion.roll(rig, l, o(0, z0 + s * (1 - go)), 16 * (1 - ease(q, 0, .3))); return o1 + [0, 2.15 * sn(pi * min(q, 1) ** .78) ** .85, 0], p1 - 46 * sn(pi * ease(q, .02, .86)) + 12 * sn(pi * ease(q, .70, 1.0))
        A, miss = act(rig, "walk", T, np.linspace(0, T, 45), body, feet, True, groundSpeed=round(s / (duty * T), 3), stridePerCycle=round(s / duty, 3), dutyFactor=duty, events=motion._steps(rig, T, "ClogDown")); return A, miss
    return motion.fit(make, rig, "walk")


def step_(rig, side, fwd, t0, t1, t2, t3, t4, high, droop):
    """One leg is drawn up at t0..t1, hangs, stamps down `fwd` studs ahead at t2, stays there and is drawn back between t3 and t4."""
    def feet(l, t):
        if l["side"] != side: return np.zeros(3), 0
        k = float(key(t, [(t0, 0), (t1, 1), (t2 - .16, 1), (t2, 0, "in")])[0]); g = float(key(t, [(t1, 0), (t2, 1), (t3, 1), (t4 - .06, 0)])[0]); q = bump(t, t3, t4); return np.array([side * .12 * g, high * k + 1.0 * q, -fwd * g - .45 * k]), -droop * k - 26 * q * (1 - g)
    return feet


def slam(rig):
    """Hoists itself: the bar goes up and back, the left arm and the left knee fly up after it, it hangs there trembling, then the whole puppet is dropped behind the bar."""
    up, hold, hit, rel, T = 1.85, 2.20, 2.48, 3.25, 5.0
    def body(t):
        q = tracks(t, pos=[(0, (0, -.50, 0)), (.60, (.10, -1.20, .25)), (1.35, (.48, -.12, .30)), (up, (.52, -.06, .42)), (hold, (.52, -.10, .46)), (hit, (.05, -1.70, -1.05), "in"), (rel, (.05, -1.62, -1.0)), (T, (0, -.50, 0))], rot=[(0, -3), (.60, (-5, 4, 0)), (1.35, (5, -8, 4)), (hold, (8, -10, 6)), (hit, (-16, 5, 0), "in"), (rel, (-15, 5, 0)), (T, -3)],
                   Waist=[(0, -7), (.60, (-20, 8, 0)), (1.35, (8, -12, 4)), (up, (13, -17, 6)), (hold, (15, -19, 6)), (hit, (-38, 6, 0), "in"), (rel, (-37, 6, 0)), (rel + .6, (-20, 2, 0)), (T, -7)], Neck=[(0, 5), (.60, (-16, 0, -6)), (1.35, (-9, 6, 13)), (up, (-20, 20, 10)), (hold, (-24, 24, 8)), (hit, (26, -4, -8), "in"), (rel, (18, -2, 0)), (T, 5)], Jaw=[(0, -7), (.6, -3), (1.35, -20), (up, -34), (hold, -40), (hit, -5, "in"), (hit + .2, -16), (rel, -6), (T, -7)],
                   ArmL=[(0, 0), (.60, (-8, 0, -22)), (1.25, (-4, 0, 34)), (up, (8, 0, 40)), (hold, (10, 0, 42)), (hit, (-34, 0, 26), "in"), (hit + .25, (-42, 0, 30)), (rel, (-36, 0, 30)), (T, 0)], ElbowL=[(0, 0), (hit, 0), (hit + .3, (0, 0, 20)), (rel + .3, (0, 0, 34)), (rel + .7, (0, 0, 20)), (4.7, (0, 0, 16)), (T, 0)], **arm("slam", READY, T))
        tr = ease(t, 1.4, up) * (1 - ease(t, hold, hold + .08)); q["rot"] = q["rot"] + [0, 0, 1.0 * sn(t * 34) * tr]; q["ArmL"] = q["ArmL"] + [0, 0, 4 * sn(t * 27) * tr]; q["Jaw"] = q["Jaw"] + [4 * sn(t * 38) * tr, 0, 0]; return q
    A, _ = act(rig, "slam", T, motion.grid(T, (1.2, up), (up, hold), (hold, hit + .1), (rel, rel + .7), hit, n=42), body, step_(rig, -1, 1.55, .75, 1.35, hit, rel + .35, rel + 1.05, 2.35, 52), guard=False, windUpEnds=hold, hitTime=hit, hitWindow=[hit - .06, hit + .14], events=[dict(t=.6, name="Hoist"), dict(t=hold, name="Swing"), dict(t=hit, name="Slam"), dict(t=rel, name="Release"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["RightHand"])


def yaw_(t):
    """Wound up in five ratchet steps, let go, one whole turn, and swinging to rest like any twisted string."""
    w = sum(ease(t, .75 + .28 * i, .75 + .28 * i + .15) for i in range(5)) / 5; return -200 * w if t < 2.5 else float(key(t, [(2.5, -200), (2.95, 40, "in"), (3.30, 158), (3.95, -26), (4.45, 9), (4.95, 0)])[0]) if t > 2.95 else -200 + 240 * ((t - 2.5) / .45) ** 1.9


def unwind(rig):
    """The chest is a bobbin on a peg: it winds itself up click by click until the hollow back stares at you, then spins a whole turn with the bar held out."""
    a, b, T = 2.50, 3.35, 5.3; hit = next(t for t in np.arange(a, b, .005) if yaw_(t) >= 78)
    def body(t):
        y = yaw_(t); q = tracks(t, pos=[(0, (0, -.50, 0)), (.75, (0, -.75, 0)), (2.2, (0, -1.45, 0)), (a, (0, -1.60, 0)), (3.0, (0, -1.05, 0)), (b, (0, -1.0, 0)), (T, (0, -.50, 0))], rot=[(0, -3), (2.2, (-2, 0, 0)), (3.0, (-4, 0, 0)), (T, -3)], Neck=[(0, 5), (.9, (2, 40, 0)), (2.2, (-6, 74, -8)), (a, (-8, 76, -8)), (2.9, (4, -30, 14)), (b, (8, -40, 16)), (3.95, (0, 24, -14)), (T, 5)], Jaw=[(0, -7), (a - .3, -6), (a, -30), (b, -36), (3.95, -10), (T, -7)],
                                ArmL=[(0, 0), (1.7, (0, 0, -8)), (a, (0, 0, -10)), (2.9, (0, 0, 30)), (b, (0, 0, 36)), (T, 0)], ElbowL=[(0, 0), (a, 0), (2.9, (0, 0, 70)), (b, (0, 0, 76)), (3.95, 0), (T, 0)], **arm("unwind", READY, T))
        lean = float(key(t, [(0, -7), (1.0, -5), (a, -6), (2.9, -12), (b, -12), (T, -7)])[0]); q["Waist"] = np.array([lean, y, 0]); jolt = sum(bump(t, .75 + .28 * i, .75 + .28 * i + .24) for i in range(5)); q["pos"] = q["pos"] + [0, .10 * jolt, 0]; q["rot"] = q["rot"] + [0, -.035 * y * (t < a) - 3 * jolt, 0]; return q
    def feet(l, t):
        k = float(key(t, [(.35, 0), (.62, 1), (4.5, 1), (4.85, 0)])[0]); d = .0 if l["side"] > 0 else .18; g = float(key(t, [(.30 + d, 0), (.58 + d, 1), (4.35 + d, 1), (4.75 + d, 0)])[0]); return np.array([l["side"] * .42 * g, .55 * (bump(t, .30 + d, .58 + d) + bump(t, 4.35 + d, 4.75 + d)), -l["side"] * .30 * g]), 0
    A, _ = act(rig, "unwind", T, motion.grid(T, (a, 3.95), (.7, 2.2), n=50), body, feet, guard=False, windUpEnds=a, hitTime=round(float(hit), 3), hitWindow=[2.90, 3.30], events=[dict(t=round(.75 + .28 * i, 2), name="Click") for i in range(5)] + [dict(t=a, name="Swing"), dict(t=3.36, name="Release"), dict(t=T, name="Recovered")])
    A = motion.mark_hit(rig, A, float(hit), ["RightHand"], path=True)
    A["hitPoint"] = [0.0, A["hitPoint"][1], -2.6]; A["hitRadius"] = 7.75; return A        # in front and at both sides; behind it the bar passes over a player's head, so close to its back is safe


def stagger(rig):
    """The strings go slack: thrown back with the arms flying, then it drops on buckled knees and props itself on the bar with the hollow chest open."""
    T, a, b = 5.2, 1.50, 3.55
    def body(t):
        br = ease(t, a, a + .3) * (1 - ease(t, b - .3, b)); q = tracks(t, pos=[(0, (0, -.50, 0)), (.22, (0, -.20, .55)), (.60, (-.10, -.75, .62)), (1.35, (-.32, -1.95, .55)), (1.55, (-.30, -1.70, .55)), (b, (-.30, -1.78, .55)), (T, (0, -.50, 0))], rot=[(0, -3), (.22, (12, 6, 0)), (.60, (2, -5, 3)), (1.35, (10, 0, 7)), (b, (9, 0, 6)), (4.2, (-8, 0, 0)), (T, -3)],
                   Waist=[(0, -7), (.22, (20, 12, 4)), (.60, (2, -14, 0)), (1.35, (28, -10, 10)), (1.6, (22, -10, 9)), (b, (24, -9, 9)), (4.2, (-22, 4, 0)), (T, -7)], Neck=[(0, 5), (.16, -26), (.45, (34, 10, 10)), (.85, (-10, -20, -14)), (1.45, (38, -26, -18)), (1.7, (28, -26, -20)), (b, (30, -24, -18)), (4.1, (-24, 0, 6)), (4.6, (14, 0, 0)), (T, 5)], Jaw=[(0, -7), (.2, -42), (.8, -12), (1.45, -40), (1.7, -28), (b, -30), (4.1, -4), (T, -7)],
                   ArmL=[(0, 0), (.24, (18, 0, 46)), (.7, (4, 0, 10)), (1.35, (30, 0, -58)), (b, (28, 0, -56)), (4.2, (-18, 0, 2)), (T, 0)], **arm("stagger", READY, T))
        q["Waist"] = q["Waist"] + [1.4 * sn(t * 4.5) * br, 0, 2.2 * sn(t * 3.1) * br]; q["Neck"] = q["Neck"] + [2 * sn(t * 4.5 - .8) * br, 0, 5 * sn(t * 3.1 - .7) * br]; return q
    def feet(l, t):
        d = 0 if l["side"] > 0 else .24; g = float(key(t, [(.50 + d, 0), (.84 + d, 1), (3.75 + d, 1), (4.2 + d, 0)])[0]); return np.array([l["side"] * .45 * g, .55 * (bump(t, .50 + d, .84 + d) + bump(t, 3.75 + d, 4.2 + d)), (.35 if l["side"] > 0 else -.55) * g]), 0, 0, -14 * l["side"] * g
    A, _ = act(rig, "stagger", T, motion.grid(T, (0, 1.5), n=46), body, feet, guard=False, weakSpotOpen=[a, b], events=[dict(t=0.0, name="Hit"), dict(t=a, name="WeakSpotOpen"), dict(t=b, name="WeakSpotClosing"), dict(t=T, name="Recovered")]); return A


def death(rig):
    """Drawn up to its full height once more, a long tremble, and then every string is gone at once: straight down on to the seat, over backwards, and the bar clatters down beside it."""
    T, f0, f1 = 5.4, 1.20, 1.72; g = lambda t: float(key(t, [(f0, 0), (f1, 1, "in")])[0]); L = KEYS.get("death", {})
    def body(t):
        q = tracks(t, pos=[(0, (0, -.50, 0)), (.35, (0, -.04, .10)), (f0, (0, -.03, .10)), (f1, (0, -4.6, 2.05), "in"), (1.90, (0, -4.3, 2.15)), (2.60, (0, -4.9, 2.40)), (T, (0, -4.9, 2.40))], rot=[(0, -3), (.35, 4), (f0, 3), (f1, (-8, 0, 3), "in"), (1.92, (4, 0, 3)), (2.55, (82, 3, -2), "in"), (2.70, (77, 3, -3)), (2.86, (82, 3, -3), "in"), (T, (82, 3, -3))],
                   Waist=[(0, -7), (.35, 12), (f0, 9), (f1, (-26, 0, 4), "in"), (1.95, (-4, 0, 0)), (2.55, (10, -4, 0)), (2.72, (-4, -5, 0)), (2.9, (4, -5, 0)), (T, (4, -5, 0))], Neck=[(0, 5), (.35, 34), (.75, (30, -10, 0)), (f0, (32, -6, 0)), (f1, (-40, 10, 14), "in"), (2.0, (10, 6, 0)), (2.45, (-26, 0, 0)), (2.72, (24, 14, 0), "in"), (2.90, (12, 20, 0)), (3.10, (32, 26, 4), "in"), (T, (32, 28, 5))], Jaw=[(0, -7), (.35, -30), (f0, -14), (f1, -44), (2.0, -8), (2.72, -48), (3.1, -26), (T, -32)],
                   ArmL=[(0, 0), (.35, (0, 0, 36)), (f0, (0, 0, 34)), (f1, (0, 0, 44), "in"), (2.0, (6, 0, 40))] + L.get("ArmL", []), ElbowL=[(0, 0), (f0, 0), (f1, (0, 0, -30)), (2.0, (0, 0, 24))] + L.get("ElbowL", []), WristL=[(0, 0), (f1, (0, 0, 20)), (2.0, 0)] + L.get("WristL", []), **{n: [(0, 0), (.35, -8), (f0, -4), (f1, (84, 0, z_), "in"), (1.95, (80, 0, z_)), (2.55, (20, 0, z_), "in"), (T, (14, 0, z_))] for n, z_ in (("LeftTail", 7), ("RightTail", -7))}, **arm("death", READY))
        k = ease(t, .4, .7) * (1 - ease(t, f0 - .06, f0)); q["rot"] = q["rot"] + [0, 0, .9 * sn(t * 36) * k]; q["ArmL"] = q["ArmL"] + [0, 0, 4 * sn(t * 30) * k]; q["Jaw"] = q["Jaw"] + [5 * sn(t * 40) * k, 0, 0]; return q
    def feet(l, t):
        s = l["side"]; o = ease(t, f0 + .1, f1 + .25); k = ease(t, 2.45, 3.0); hop = .40 * bump(t, f1, f1 + .22); return np.array([s * .30 * o, hop, -.62 * o]), 0, -s * (16 * o + 14 * k), -s * (10 * o + (30 if s > 0 else 14) * k)
    A, _ = act(rig, "death", T, motion.grid(T, (f0, 2.0), (2.0, 3.2), n=40), body, feet, limp=False, guard="trunk", down=g, holds=True, legsGiveWay=f0, events=[dict(t=f0, name="StringsCut"), dict(t=f1, name="SeatDown"), dict(t=2.58, name="BodyDown"), dict(t=2.62, name="BarDown"), dict(t=3.3, name="FadeGlow"), dict(t=T, name="End")]); return A


def make_clips(rig):
    return {"walk": walk, "sweep": None, "slam": slam, "unwind": unwind, "stagger": stagger, "death": death}
