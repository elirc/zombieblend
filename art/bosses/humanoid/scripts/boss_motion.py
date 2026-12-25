"""Keyframe data for the giant: heavy walk, wind-up slam, stagger, collapse.  Feet are placed by solving the legs, so planted boots stay planted.
Roblox axes, degrees.  +x: a hanging arm or leg swings forward, the trunk leans BACK; -x bends the trunk forward."""
from boss_sculpt import *
from crig import *

X0 = (0, 0, 0); FEET = ("Left", "Right"); TOE = 1.40                          # the boot rolls over a line this far ahead of the ankle
WR0 = -24                                                                  # carrying angle: keeps the hammer off the floor


_H = []


def hammer_points():
    """Surface points of the hammer in the rest pose (Roblox axes, homogeneous), sampled from the sculpt."""
    if not _H:
        p = boss()[0]["Weapon_CarouselHammer"].fit(); G, lo = sample_grid(p.groups[0].sdf, p.lo, p.hi, .10); Q = b2r(np.argwhere(np.abs(G) < .05) * .10 + lo); _H.append(np.c_[Q, np.ones(len(Q))])
    return _H[0]


def hammer_low(rig, body):
    """(height of the hammer's lowest point, that point)"""
    q = hammer_points() @ rig.solve(body[2], body[:2])["RightHand"].T; i = int(np.argmin(q[:, 1])); return float(q[i, 1]), q[i, :3]


def keep_up(rig, b, floor):
    """Raise the right shoulder just enough that the hammer does not go below `floor`."""
    if hammer_low(rig, b)[0] >= floor: return b
    x, y, z = b[2]["RightShoulder"]; lo, hi = 0.0, 70.0
    for _ in range(18):
        m = (lo + hi) / 2; b[2]["RightShoulder"] = (x + m, y, z)
        if hammer_low(rig, b)[0] < floor: lo = m
        else: hi = m
    b[2]["RightShoulder"] = (x + hi, y, z); return b


def pin(rig, b, floor):
    """Turn the right shoulder up or down until the hammer rests exactly at `floor`."""
    x, y, z = b[2]["RightShoulder"]; lo, hi = -30.0, 60.0
    for _ in range(20):
        m = (lo + hi) / 2; b[2]["RightShoulder"] = (x + m, y, z)
        if hammer_low(rig, b)[0] < floor: lo = m
        else: hi = m
    return b


def build(rig, name, length, times, body, feet, loop, floor=lambda t: .02, stuck=(9, 9), **meta):
    Jt, R, g, worst = {n: [] for n in rig.order}, [[], []], {f: (5, 0, -12) for f in FEET}, 0
    for t in times:
        rp, rr, pose = (pin if stuck[0] - 1e-6 <= t <= stuck[1] else keep_up)(rig, body(t), floor(t)); W = rig.solve(pose, (rp, rr))
        for f in FEET:
            off, pitch, yaw = feet(f, t); rest = np.array(rig.j[f + "Ankle"]["pos"], float)
            a, g[f], miss = solve_leg(rig, W["LowerTorso"], f + "Hip", f + "Knee", f + "Ankle", rest + np.array(off, float), euler((0, yaw, 0)) @ euler((pitch, 0, 0)), g[f]); pose.update(a); worst = max(worst, miss)
        for n in rig.order: Jt[n].append([round(float(x), 2) + 0.0 for x in pose.get(n, X0)])
        R[0].append([round(float(x), 4) + 0.0 for x in rp]); R[1].append([round(float(x), 2) + 0.0 for x in rr])
    Jt["Root"] = [[0, 0, 0]] * len(times)
    if worst > .02: print("   %s: a leg is %.3f studs short of its target" % (name, worst))
    return dict(length=length, loop=loop, times=[round(float(t), 4) for t in times], root=dict(position=R[0], rotation=R[1]), joints=Jt, **meta)


def roll(rig, f, off, heel):
    A = np.array(rig.j[f + "Ankle"]["pos"], float); toe = A + np.array([0, -A[1] + .03, -TOE]); q = euler((-heel, 0, 0)) @ (A - toe); return tuple(np.array(off, float) + toe + q - A), -heel


def keys(t, **k):
    return {n: tuple(np.broadcast_to(curve(t, [(a, (b, 0, 0) if np.isscalar(b) else b) for a, b in q]), 3)) for n, q in k.items()}


def walk(rig, T=1.7, sweep=2.75, duty=.62, lift=.55):
    ph = {"Left": 0.0, "Right": .5}; speed = sweep / (duty * T)

    def feet(f, t):
        u = (t / T - ph[f]) % 1; z0 = -sweep / 2 + .12; s = -1 if f == "Left" else 1
        if u < duty:
            w = u / duty; o, p = roll(rig, f, (s * .10, 0, z0 + sweep * w), 30 * ease(w, .66, 1)); return o, p, 0
        w = (u - duty) / (1 - duty); k = w * w * (3 - 2 * w); o, p = roll(rig, f, (s * .10, 0, z0 + sweep * (1 - k)), 30 * (1 - ease(w, 0, .4)))
        return (o[0], o[1] + lift * np.sin(np.pi * w) ** .9, o[2]), p - 10 * np.sin(np.pi * ease(w, 0, .8)) * (1 - w) + 9 * np.sin(np.pi * ease(w, .5, 1)), 0

    def body(t):
        a = 2 * np.pi * t / T; c2 = np.cos(2 * (a - 2 * np.pi * .10)); sw = np.sin(a - 2 * np.pi * .06)                 # sw > 0 while the left boot carries him
        return (-.30 * sw, -.36 - .11 * c2, 0), (-3 + 1.2 * c2, 7 * np.cos(a), 4.0 * sw), {
            "Waist": (-9 - 1.5 * np.cos(2 * a - 2.2), -12 * np.cos(a), -6.5 * sw), "Neck": (9 + 2 * np.cos(2 * a - 2.8), 5 * np.cos(a), 3 * sw), "LeftShoulder": (4 - 24 * np.cos(a - .25), 0, -13), "LeftElbow": (24 - 9 * np.cos(a - .6), 0, 0), "LeftWrist": (6, 0, 0),
            "RightShoulder": (6 + 9 * np.cos(a - .25), 0, 12), "RightElbow": (16 + 4 * np.cos(a - .8), 0, 0), "RightWrist": (WR0 - 3 * np.cos(a - .8), 0, 0)}
    return build(rig, "walk", T, np.linspace(0, T, 33), body, feet, True, groundSpeed=round(speed, 3), stridePerCycle=round(speed * T, 3), dutyFactor=duty, events=[dict(t=0.0, name="FootDown", part="LeftFoot"), dict(t=T / 2, name="FootDown", part="RightFoot")])


def slam(rig):
    """6.4 s.  0-3.0 wind-up (boot goes back, hammer climbs behind his head, left hand points at the target), strike 3.0-3.26, stuck until 4.4, recovery to 6.4."""
    HIT = 3.26; back = 1.35

    def feet(f, t):
        if f == "Left": h = float(curve(t, [(1.9, 0), (3.0, 0), (3.22, 0)])); return roll(rig, f, (-.25, 0, -.25), h) + (0,)
        k = float(curve(t, [(.35, 0), (1.05, 1), (4.75, 1), (5.55, 0)])); up = .5 * np.sin(np.pi * np.clip((t - .35) / .70, 0, 1)) + .5 * np.sin(np.pi * np.clip((t - 4.75) / .80, 0, 1)); heel = float(curve(t, [(3.0, 0), (3.24, 30), (4.4, 30), (4.75, 14), (5.0, 0)]))
        o, p = roll(rig, f, (.30, 0, back * k - .0), heel); return (o[0], o[1] + up, o[2]), p, 0

    def trunk(t):
        p = curve(t, [(0, (0, -.30, 0)), (1.1, (.15, -.50, .55)), (2.4, (.10, -.28, .72)), (3.0, (.10, -.24, .78)), (3.24, (0, -.98, -.62)), (3.36, (0, -1.10, -.70)), (4.4, (0, -1.08, -.69)), (5.6, (0, -.40, 0)), (6.4, (0, -.30, 0))])
        r = curve(t, [(0, X0), (1.1, (2, -14, 0)), (2.4, (7, -20, 0)), (3.0, (8, -22, 0)), (3.24, (-15, 10, 0)), (4.4, (-15, 10, 0)), (5.6, (0, 0, 0)), (6.4, X0)])
        q = keys(t, Waist=[(0, -8), (1.1, (3, -14, 0)), (2.4, (15, -22, 0)), (3.0, (18, -24, 0)), (3.24, (-33, 14, 0)), (3.36, (-36, 14, 0)), (4.4, (-35, 14, 0)), (5.6, (-12, 0, 0)), (6.4, -8)],
                 Neck=[(0, 9), (1.1, (6, 16, 0)), (2.4, (-4, 30, 0)), (3.0, (-6, 32, 0)), (3.24, (22, -8, 0)), (4.4, (24, -6, 0)), (5.6, 14), (6.4, 9)],
                 LeftShoulder=[(0, (4, 0, -13)), (1.1, (48, 0, -14)), (2.2, (84, 0, -10)), (3.0, (90, 0, -12)), (3.24, (-32, 0, -46)), (4.4, (-26, 0, -40)), (5.6, (2, 0, -16)), (6.4, (4, 0, -13))],
                 LeftElbow=[(0, 24), (1.1, 34), (2.2, 12), (3.0, 9), (3.24, 30), (4.4, 34), (6.4, 24)], LeftWrist=[(0, 6), (1.4, -14), (3.0, -20), (3.24, 14), (4.4, 10), (6.4, 6)])
        return p, r, q

    def pose(t, sh=None):
        p, r, q = trunk(t)
        q.update(keys(t, RightShoulder=[(0, (6, 0, 12)), (.7, (-14, 0, 30)), (1.3, (40, 0, 44)), (2.0, (138, 0, 24)), (2.5, (172, 0, 10)), (3.0, (184, 0, 6)), (HIT, (AIM[0], 0, -4)), (4.4, (AIM[0], 0, -4)), (5.0, (62, 0, 14)), (5.7, (16, 0, 22)), (6.4, (6, 0, 12))],
                      RightElbow=[(0, 16), (.7, 30), (1.3, 74), (2.0, 82), (2.5, 62), (3.0, 72), (3.12, 40), (HIT, 9), (4.4, 9), (4.9, 62), (5.3, 58), (5.8, 34), (6.4, 16)],
                      RightWrist=[(0, WR0), (.7, -44), (1.3, -55), (2.0, -30), (2.5, 6), (3.0, 14), (HIT, 60), (4.4, 60), (4.9, -30), (5.2, -56), (5.7, -48), (6.4, WR0)]))
        if sh is not None: q["RightShoulder"] = (sh, 0, -4)
        if t > 3.0 and t < HIT:                                                           # accelerate: no easing into the blow
            k = ((t - 3.0) / (HIT - 3.0)) ** 2; q["RightShoulder"] = (184 + (AIM[0] - 184) * k, 0, 6 - 10 * k); q["RightElbow"] = (72 + (9 - 72) * k, 0, 0); q["RightWrist"] = (14 + 46 * k, 0, 0)
        return tuple(p), tuple(r), q
    AIM = [120.0]; f = lambda s: hammer_low(rig, pose(HIT, s))[0] + .02
    a, b = 40.0, 175.0                                                                     # shoulder angle that puts the horse's nose on the floor
    for _ in range(40):
        m = (a + b) / 2
        if f(m) > 0: b = m
        else: a = m
    AIM[0] = (a + b) / 2; hit = hammer_low(rig, pose(HIT))[1]; print("   slam: shoulder %.1f, hammer lands at %s" % (AIM[0], hit.round(2)))

    def body(t):
        p, r, q = pose(t)
        if HIT < t < 4.4: q["RightShoulder"] = tuple(np.array(q["RightShoulder"])); sh = 1.0 * np.sin((t - 3.75) * 24) * ease(t, 3.7, 3.8) * (1 - ease(t, 4.15, 4.35)); q["Waist"] = tuple(np.array(q["Waist"]) + [0, sh, 0]); q["Neck"] = tuple(np.array(q["Neck"]) + [0, -2 * sh, 0])      # two tugs: it is stuck
        return p, r, q
    ts = np.unique(np.round(np.concatenate([np.linspace(0, 3.0, 25), np.linspace(3.0, 3.36, 10), [HIT], np.linspace(3.36, 4.4, 14), np.linspace(4.4, 5.4, 21), np.linspace(5.4, 6.4, 9)]), 4))
    return build(rig, "windUpSlam", 6.4, ts, body, feet, False, floor=lambda t: -.02 - .06 * ease(t, HIT, HIT + .1) if HIT - 1e-6 <= t <= 4.4 else (-.08 * (1 - ease(t, 4.4, 4.6)) if t > 4.4 else .0), stuck=(HIT, 4.4), windUpEnds=3.0, hitTime=HIT, stuckUntil=4.4, hitPoint=[round(float(x), 2) for x in hit], events=[dict(t=.35, name="WindUpStart"), dict(t=1.05, name="FootDown", part="RightFoot"), dict(t=2.5, name="GlowBright"), dict(t=3.0, name="Swing"), dict(t=HIT, name="Slam"), dict(t=3.75, name="TugStuck"), dict(t=4.4, name="WeaponFree"), dict(t=6.4, name="Recovered")])


def stagger(rig):
    """3.6 s: the blow throws him back, two stumbling steps, left hand goes to the open furnace, he sags with the chest exposed, then straightens."""
    def feet(f, t):
        s = -1 if f == "Left" else 1; a, b, L, c, d = (.12, .52, 1.25, 2.75, 3.15) if f == "Right" else (.55, .98, .85, 3.10, 3.50)
        k = float(curve(t, [(a, 0), (b, 1), (c, 1), (d, 0)])); up = .55 * np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)) + .40 * np.sin(np.pi * np.clip((t - c) / (d - c), 0, 1)); return (s * .28 * k, up, L * k), 8 * np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)), 0

    def body(t):
        p = curve(t, [(0, (0, -.30, 0)), (.18, (0, -.20, .30)), (.55, (.12, -.50, 1.0)), (1.0, (-.10, -.75, 1.25)), (1.6, (0, -.95, 1.05)), (2.6, (0, -.90, .95)), (3.6, (0, -.30, 0))])
        r = curve(t, [(0, X0), (.18, (9, 6, 0)), (.55, (12, 10, -4)), (1.0, (4, -6, 4)), (1.6, (-8, 0, 0)), (2.6, (-7, 0, 0)), (3.6, X0)]); br = 1.6 * np.sin(t * 7) * ease(t, 1.4, 1.7) * (1 - ease(t, 2.5, 2.8))
        q = keys(t, Waist=[(0, -8), (.18, (20, 12, 0)), (.55, (17, 14, 5)), (1.0, (2, -8, -4)), (1.6, (-20, 0, 0)), (2.6, (-18, 0, 0)), (3.6, -8)], Neck=[(0, 9), (.14, -12), (.45, (24, 10, 6)), (1.0, (8, -14, -6)), (1.6, -20), (2.5, -16), (3.0, 14), (3.6, 9)],
                 LeftShoulder=[(0, (4, 0, -13)), (.22, (60, 0, -62)), (.6, (38, 0, -70)), (1.05, (30, 0, -30)), (1.5, (24, 40, 4)), (2.6, (24, 40, 4)), (3.6, (4, 0, -13))], LeftElbow=[(0, 24), (.22, 40), (.6, 30), (1.05, 70), (1.5, 100), (2.6, 98), (3.6, 24)], LeftWrist=[(0, 6), (.3, -20), (1.5, 10), (2.6, 10), (3.6, 6)],
                 RightShoulder=[(0, (6, 0, 12)), (.22, (34, 0, 58)), (.6, (10, 0, 52)), (1.05, (30, 0, 34)), (1.6, (22, 0, 26)), (2.6, (20, 0, 26)), (3.6, (6, 0, 12))], RightElbow=[(0, 16), (.22, 44), (.6, 30), (1.05, 40), (1.6, 28), (2.6, 28), (3.6, 16)], RightWrist=[(0, WR0), (.22, -34), (.6, -24), (1.05, -38), (1.6, -34), (2.6, -34), (3.6, WR0)])
        q["Waist"] = tuple(np.array(q["Waist"]) + [br, 0, 0]); return tuple(p), tuple(r), q
    ts = np.unique(np.round(np.concatenate([np.linspace(0, .6, 11), np.linspace(.6, 1.6, 13), np.linspace(1.6, 3.6, 21)]), 4))
    return build(rig, "stagger", 3.6, ts, body, feet, False, events=[dict(t=0.0, name="Hit"), dict(t=.52, name="FootDown", part="RightFoot"), dict(t=.98, name="FootDown", part="LeftFoot"), dict(t=1.6, name="WeakSpotOpen"), dict(t=2.7, name="WeakSpotClosing"), dict(t=3.6, name="Recovered")])


def collapse(rig):
    """4.6 s: sways, drops on both knees, sits back and lets the head fall.  Ends kneeling so nothing sinks into the floor."""
    def feet(f, t):
        s = -1 if f == "Left" else 1; a = .9 if f == "Right" else 1.05; k = float(curve(t, [(a, 0), (a + .75, 1)])); return roll(rig, f, (s * .16 * k, 0, 1.55 * k), 55 * k) + (0,)

    REST = [-40.0]

    def body(t):
        p = curve(t, [(0, (0, -.30, 0)), (.5, (.2, -.24, .22)), (.95, (-.15, -.45, .1)), (1.75, (0, -1.60, -.95)), (1.9, (0, -1.53, -.95)), (2.15, (0, -1.60, -.95)), (4.6, (0, -1.60, -.95))]); r = curve(t, [(0, X0), (.5, (8, 8, 3)), (.95, (2, -8, -3)), (1.75, (-10, 0, 0)), (2.1, (-4, 0, 0)), (2.9, (4, 0, 0)), (4.6, (4, 0, 0))])
        q = keys(t, Waist=[(0, -8), (.5, (14, 10, 0)), (.95, (4, -10, 0)), (1.75, -22), (2.1, -16), (3.0, -26), (3.4, -23), (4.6, -24)], Neck=[(0, 9), (.5, 20), (1.75, (-12, 0, 0)), (2.1, 6), (3.0, (-26, 0, 8)), (3.4, (-24, 0, 10)), (4.6, (-25, 0, 10))],
                 LeftShoulder=[(0, (4, 0, -13)), (.5, (44, 0, -40)), (1.75, (30, 0, -34)), (3.0, (22, 0, -18)), (4.6, (22, 0, -18))], LeftElbow=[(0, 24), (.5, 60), (1.75, 40), (3.0, 34), (4.6, 34)], LeftWrist=[(0, 6), (3.0, 30), (4.6, 30)],
                 RightShoulder=[(0, (6, 0, 12)), (.5, (26, 0, 34)), (1.75, (44, 0, 40)), (3.0, (40, 0, 32)), (4.6, (40, 0, 32))], RightElbow=[(0, 16), (.5, 40), (1.75, 62), (3.0, 52), (4.6, 52)], RightWrist=[(0, WR0), (.5, -36), (1.75, -46), (2.0, -44), (2.75, REST[0]), (4.6, REST[0])])
        return tuple(p), tuple(r), q
    def low(w): REST[0] = w; return hammer_low(rig, body(4.6))[0]
    ws = np.linspace(-58, 62, 61); hs = np.array([low(w) for w in ws]); i = int(np.argmin(np.abs(hs - .03))); low(float(ws[i])); print("   collapse: wrist %.0f rests the hammer at %.2f" % (REST[0], hs[i]))
    return build(rig, "collapse", 4.6, np.linspace(0, 4.6, 42), body, feet, False, events=[dict(t=1.75, name="KneesDown"), dict(t=3.0, name="FadeGlow"), dict(t=4.6, name="End")])


def all_motion(rig, meta=None):
    return dict(walk=walk(rig), windUpSlam=slam(rig), stagger=stagger(rig), collapse=collapse(rig))
