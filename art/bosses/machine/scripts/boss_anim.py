"""Rig maths and motion clips for The Grand Cacophony (pure Python + numpy).

Everything here is in ROBLOX axes and studs: +Y up, -Z forward, +X its right. Angles are degrees.
Each joint's rotation is R = Rx(x) * Ry(y) * Rz(z), the same matrix as CFrame.Angles(rad x, rad y, rad z).
world(joint) = world(parent) * translate(offset [+ position track]) * R
Signs: +x swings a hanging limb forward / tips a body back, +y turns to its left, +z lifts the right arm out."""
import math
import numpy as np
from boss_paint import RIG as RIG_B, GLOW

def rb(p): return np.array((p[0], p[2], -p[1]), float)          # Blender point -> Roblox point
POS = {k: rb(v[1]) for k, v in RIG_B.items()}; PARENT = {k: v[0] for k, v in RIG_B.items()}
OFF = {k: POS[k] - (POS[PARENT[k]] if PARENT[k] else 0) for k in POS}
ORDER = []
def _add(k):
    if k in ORDER: return
    if PARENT[k]: _add(PARENT[k])
    ORDER.append(k)
for _k in POS: _add(_k)

LIMITS = {   # safe range per axis in degrees (x, y, z); the clips below stay inside them
    'Pelvis': ((-20, 25), (-30, 30), (-10, 10)), 'Torso': ((-45, 22), (-60, 60), (-12, 12)), 'Crown': ((-10, 10), (-6, 6), (-8, 8)), 'Jaw': ((-30, 0), (0, 0), (0, 0)),
    'Armour_DoorR': ((0, 0), (-125, 0), (0, 0)), 'Armour_DoorL': ((0, 0), (0, 125), (0, 0)), 'Armour_Back': ((-100, 0), (0, 0), (0, 0)),
    'Armour_ShoulderR': ((-25, 95), (0, 0), (0, 32)), 'Armour_ShoulderL': ((-25, 95), (0, 0), (-32, 0)),
    'UpperArmR': ((-45, 175), (-60, 90), (-4, 100)), 'UpperArmL': ((-45, 175), (-90, 60), (-100, 4)), 'ForearmR': ((-5, 105), (0, 0), (-12, 12)), 'ForearmL': ((-5, 105), (0, 0), (-12, 12)),
    'Hammer': ((-50, 60), (0, 0), (0, 0)), 'Claw': ((-50, 60), (-90, 90), (0, 0)), 'ClawFingerA': ((-20, 40), (0, 0), (0, 0)), 'ClawFingerB': ((-20, 40), (0, 0), (0, 0)), 'ClawThumb': ((-40, 20), (0, 0), (0, 0)),
}
for _s in 'RL': LIMITS.update({'Thigh' + _s: ((-60, 118), (-20, 20), (-32, 32)), 'Shin' + _s: ((-105, 12), (0, 0), (0, 0)), 'Foot' + _s: ((-45, 75), (-30, 30), (-30, 30))})

def Rm(a):
    x, y, z = (math.radians(v) for v in a); cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return np.array(((cy * cz, -cy * sz, sy), (cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy), (sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy)))
def euler(R): return np.degrees((math.atan2(-R[1, 2], R[2, 2]), math.asin(max(-1, min(1, R[0, 2]))), math.atan2(-R[0, 1], R[0, 0])))

def fk(pose, pos=None):
    """pose: joint -> (x, y, z) degrees; pos: joint -> extra translation. Returns joint -> (R, origin)"""
    W = {}
    for k in ORDER:
        R = Rm(pose.get(k, (0, 0, 0))); o = OFF[k] + (np.array(pos[k]) if pos and k in pos else 0)
        if PARENT[k]: Rp, tp = W[PARENT[k]]; W[k] = (Rp @ R, tp + Rp @ o)
        else: W[k] = (R, o)
    return W
def carry(W, part, P):
    """rest-pose points of a part (Roblox axes, model space) -> posed"""
    j = GLOW.get(part, part); R, t = W[j]; return (P - POS[j]) @ R.T + t

# ------------------------------------------------------------------ easing and tracks
EASE = dict(l=lambda u: u, s=lambda u: .5 - .5 * math.cos(math.pi * u), i=lambda u: u ** 2.4, o=lambda u: 1 - (1 - u) ** 2.4, b=lambda u: 1 - (1 - u) ** 2 * math.cos(u * 9) if u < 1 else 1)
def track(keys, t):
    """keys: [(time, value, ease INTO this key)]"""
    if t <= keys[0][0]: return np.array(keys[0][1], float)
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]: u = (t - a[0]) / (b[0] - a[0]); w = EASE[b[2] if len(b) > 2 else 's'](u); return np.array(a[1], float) * (1 - w) + np.array(b[1], float) * w
    return np.array(keys[-1][1], float)

# ------------------------------------------------------------------ leg solver: put an ankle on a target, keep the foot at a chosen angle
class Leg:
    def __init__(s, side): s.k = side; s.q = np.array((10.0, 0.0, -10.0)); s.a, s.b, s.h = OFF['Shin' + side], OFF['Foot' + side], OFF['Thigh' + side]
    def ankle(s, q): Rt = Rm((q[0], 0, q[1])); return Rt @ (s.a + Rm((q[2], 0, 0)) @ s.b)
    def solve(s, Wp, target, footR):
        Rp, tp = Wp; d = Rp.T @ (np.array(target) - tp) - s.h; Lm = np.linalg.norm(s.a) + np.linalg.norm(s.b) - .004; n = np.linalg.norm(d); short = max(n - Lm, 0)
        if short: d = d * Lm / n
        q = s.q.copy()
        if q[2] > -6: q[2] = -6.0
        for _ in range(60):
            e = d - s.ankle(q)
            if np.linalg.norm(e) < 1e-5: break
            J = np.stack([(s.ankle(q + dq) - s.ankle(q)) / .01 for dq in np.eye(3) * .01], 1); st = J.T @ np.linalg.solve(J @ J.T + 1e-7 * np.eye(3), e); m = np.abs(st).max(); q = q + st * min(1, 12 / max(m, 1e-9))
        s.q = q; R = Rp @ Rm((q[0], 0, q[1])) @ Rm((q[2], 0, 0)); return {'Thigh' + s.k: (q[0], 0, q[1]), 'Shin' + s.k: (q[2], 0, 0), 'Foot' + s.k: tuple(euler(R.T @ footR))}, short

AR, AL = POS['FootR'], POS['FootL']                             # rest ankles
STANCE = dict(pel=(0, -.30, 0), Pelvis=(0, 0, 0), Torso=(-4, 0, 0), UpperArmR=(4, 0, 7), ForearmR=(16, 0, 0), Hammer=(-6, 0, 0), UpperArmL=(4, 0, -7), ForearmL=(18, 0, 0), Claw=(0, 0, 0), ClawFingerA=(10, 0, 0), ClawFingerB=(10, 0, 0), ClawThumb=(-10, 0, 0),
              Crown=(0, 0, 0), Jaw=(0, 0, 0), Armour_DoorR=(0, 0, 0), Armour_DoorL=(0, 0, 0), Armour_Back=(0, 0, 0), Armour_ShoulderR=(0, 0, 0), Armour_ShoulderL=(0, 0, 0), footR=(0, 0, 0), footL=(0, 0, 0), pitchR=(0, 0, 0), pitchL=(0, 0, 0), heelR=(0, 0, 0), heelL=(0, 0, 0))

FPS = 30
def sole_lift(p):
    """how far the ankle must rise so a foot tilted by p degrees just touches the ground"""
    a = math.radians(abs(p)); return max([d * math.cos(a) + r * math.sin(a) - 1.0 for d, r in (((1.0, .998), (.93, 1.071)) if p > 0 else ((1.0, 2.09), (.93, 2.244)))] + [0.0])      # sole edge and its chamfer
_ring = [(math.cos(2 * math.pi * (i + .5) / 14), math.sin(2 * math.pi * (i + .5) / 14)) for i in range(14)]
HAND = {'Hammer': np.array([rb((4.02 + r_ * c, .15 + y, 2.86 + r_ * q)) for y, r_ in ((-1.80, .94), (-1.72, 1.045), (-1.34, 1.12), (-1.06, 1.12), (1.06, 1.12), (1.34, 1.12), (1.72, 1.045), (1.80, .94)) for c, q in _ring]),
        'ClawFingerA': np.array([rb((-4.45 + d, .62 + y * 1.08, 3.12 + z * 1.08)) for d in (-.12, .12) for y, z in ((.68, -.80), (.54, -1.22), (.22, -1.62), (.60, -.34))]), 'ClawFingerB': np.array([rb((-3.59 + d, .62 + y * 1.08, 3.12 + z * 1.08)) for d in (-.12, .12) for y, z in ((.68, -.80), (.54, -1.22), (.22, -1.62), (.60, -.34))]),
        'ClawThumb': np.array([rb((-4.02 + d, -.42 - y * 1.08, 3.12 + z * 1.08)) for d in (-.12, .12) for y, z in ((.68, -.80), (.54, -1.22), (.22, -1.62), (.60, -.34))])}
def hand_low(W, side): return min(float(carry(W, k, HAND[k])[:, 1].min()) for k in (('Hammer',) if side == 'R' else ('ClawFingerA', 'ClawFingerB', 'ClawThumb')))
def bake(dur, ch, loop=False, extra=None, fps=FPS, guard=()):
    """ch: channel -> keys. Channels: joints, 'pel' (pelvis shift), 'footR/L' (ankle offset from rest, model space), 'pitchR/L' (foot angle). -> frames"""
    legs = {'R': Leg('R'), 'L': Leg('L')}; n = int(round(dur * fps)); F = []; miss = 0
    for i in range(-1, n + 1):                                   # one warm-up frame settles the solver
        t = max(i, 0) / n * dur; v = {k: track(ch[k], t) if k in ch else np.array(STANCE[k], float) for k in STANCE}
        if extra: extra(t, v)
        pose = {k: tuple(v[k]) for k in ORDER if k in v}; pos = {'Pelvis': tuple(v['pel'])}; Wp = fk({'Pelvis': pose['Pelvis']}, pos)['Pelvis']
        for s, A in (('R', AR), ('L', AL)):
            h = float(v['heel' + s][0]); p = v['pitch' + s] - (h, 0, 0); hr = math.radians(h)      # heel raise: roll over a toe that stays where it is
            q, short = legs[s].solve(Wp, A + v['foot' + s] + (0, sole_lift(p[0]), -(2.09 - 2.09 * math.cos(hr) + math.sin(hr))), Rm(p)); pose.update(q); miss = max(miss, short)
        for s, m_ in (('R', 1), ('L', -1)):                      # the canopies ride up with a raised arm
            a, q = pose['UpperArm' + s], pose['Armour_Shoulder' + s]; pose['Armour_Shoulder' + s] = (float(np.clip(q[0] + .58 * max(a[0] - 28, 0) + .5 * min(a[0] + 14, 0), -25, 92)), 0.0, m_ * float(np.clip(m_ * q[2] + .42 * max(m_ * a[2] - 18, 0), 0, 30)))
        for side, ax, sg in guard:                               # a hand never goes through the floor: open the shoulder until it just rests there
            k = 'UpperArm' + side
            if hand_low(fk(pose, pos), side) < 0:
                a0 = np.array(pose[k], float); lo, hi = 0.0, 45.0
                for _ in range(14):
                    m = (lo + hi) / 2; a = a0.copy(); a[ax] += sg * m
                    if hand_low(fk(dict(pose, **{k: tuple(a)}), pos), side) < 0: lo = m
                    else: hi = m
                a = a0.copy(); a[ax] += sg * hi; pose[k] = tuple(a)
        if i >= 0: F.append((t, pose, pos))
    return F, miss
def rot(k, *keys): return {k: [(q[0], q[1], *(q[2:]))for q in keys]}

# ------------------------------------------------------------------ clips
WALK_T, STRIDE, STAND = 2.4, 6.0, .64
def walk():
    v = STRIDE / WALK_T; half = STRIDE * STAND / 2
    def heel(ph):
        ph %= 1.0; return 26 * (EASE['s']((ph - .48) / (STAND - .48)) if .48 < ph < STAND else EASE['s'](1 - (ph - STAND) / .16) if STAND <= ph < STAND + .16 else 0)
    def foot(ph):
        ph %= 1.0
        if ph < STAND: return np.array((0, 0, -half + STRIDE * ph - .15)), 0.0, 1
        u = (ph - STAND) / (1 - STAND); z = half - 2 * half * EASE['s'](min(u / .86, 1)); y = 1.15 * math.sin(math.pi * min(u / .80, 1) ** .85) if u < .80 else 0
        y = 1.15 * (EASE['s'](u / .42) if u < .42 else 1 - EASE['i']((u - .42) / .58)); return np.array((0, y, z - .15)), -10 * math.sin(math.pi * min(u / .7, 1)) + 9 * math.sin(math.pi * max(u - .55, 0) / .45), 0
    def ex(t, c):
        p = t / WALK_T; w = 2 * math.pi
        for s, o in (('R', 0.0), ('L', .5)): f, pit, _ = foot(p + o); c['foot' + s] = f; c['pitch' + s] = np.array((pit, 0, 0)); c['heel' + s] = np.array((heel(p + o), 0, 0))
        # each foot lands at p = 0 (right) and .5 (left): drop on impact, then rise over the planted leg
        imp = lambda q: math.exp(-(q % .5) * 13) * math.sin((q % .5) * 34)
        sway = math.sin(w * (p + .06)); c['pel'] = np.array((.34 * sway, -.50 + .10 * math.cos(2 * w * (p - .32)) - .14 * imp(p), .05 * math.cos(2 * w * p))); c['Pelvis'] = np.array((-2, 9 * math.cos(w * (p + .02)), -3.2 * math.sin(w * (p + .02))))
        c['Torso'] = np.array((-8 - 2.2 * imp(p), -13 * math.cos(w * (p - .03)), 3.0 * math.sin(w * (p - .02)))); c['Crown'] = np.array((3.0 * imp(p - .03), 0, 2.0 * math.sin(w * (p - .10)))); c['Jaw'] = np.array((-5 - 5 * max(imp(p - .02), 0), 0, 0))
        sR, sL = -math.cos(w * (p - .05)), math.cos(w * (p - .05))       # arms swing against the legs
        c['UpperArmR'] = np.array((6 + 17 * sR, 0, 1.0)); c['ForearmR'] = np.array((20 + 9 * sR, 0, 0)); c['Hammer'] = np.array((-6 + 6 * math.cos(w * (p - .16)), 0, 0))
        c['UpperArmL'] = np.array((6 + 20 * sL, 0, -2.0)); c['ForearmL'] = np.array((24 + 11 * sL, 0, 0)); c['Claw'] = np.array((6 * sL, 0, 0)); g = 10 + 5 * math.sin(2 * w * p); c['ClawFingerA'] = np.array((g, 0, 0)); c['ClawFingerB'] = np.array((g, 0, 0)); c['ClawThumb'] = np.array((-g, 0, 0))
        c['Armour_ShoulderR'] = np.array((0, 0, 2.5 * max(imp(p - .02), 0))); c['Armour_ShoulderL'] = -c['Armour_ShoulderR']
    F, m = bake(WALK_T, {}, True, ex); return dict(frames=F, miss=m, duration=WALK_T, loop=True, stride=STRIDE, speed=round(v, 3), events=[(0.0, 'footstep', 'FootR'), (WALK_T / 2, 'footstep', 'FootL')], planted={'R': [(0, STAND * WALK_T)], 'L': [(.5 * WALK_T, WALK_T), (0, (STAND - .5) * WALK_T)]}, speed_z=v)

def idle():
    T_ = 3.6; w = 2 * math.pi / T_
    def ex(t, c):
        b = math.sin(w * t); c['pel'] = np.array((0, -.30 - .05 * b, 0)); c['Torso'] = np.array((-4 + 1.6 * b, 0, .8 * (math.sin(w * t + 1) - math.sin(1)))); c['Crown'] = np.array((-1.2 * b, 0, 0)); c['Jaw'] = np.array((-3.5 * (1 - math.cos(2 * w * t)), 0, 0))      # starts and ends exactly on STANCE
        for s, k in (('R', 1), ('L', -1)): c['UpperArm' + s] = np.array((4 + 1.5 * b, 0, k * (7 + 1.5 * b))); c['Armour_Shoulder' + s] = np.array((0, 0, k * 1.2 * (1 - math.cos(w * t))))
        g = 10 + 5 * (math.sin(w * t + 2) - math.sin(2)); c['ClawFingerA'] = np.array((g, 0, 0)); c['ClawFingerB'] = np.array((g + 2 * b, 0, 0)); c['ClawThumb'] = np.array((-g, 0, 0))
    F, m = bake(T_, {}, True, ex); return dict(frames=F, miss=m, duration=T_, loop=True, events=[], planted={'R': [(0, T_)], 'L': [(0, T_)]})

def shake(t, t0, t1, amp, f=11):
    return amp * math.sin(2 * math.pi * f * t) * math.sin(math.pi * (t - t0) / (t1 - t0)) if t0 < t < t1 else 0.0

def slam():
    S = STANCE; D = 3.8; up, hit = 1.35, 59 / 30       # the blow lands exactly on a baked frame
    ch = dict(pel=[(0, S['pel']), (up, (.25, -.42, .55)), (1.70, (.25, -.46, .62)), (hit, (.05, -1.02, -1.30), 'i'), (2.55, (.05, -1.02, -1.30)), (D, S['pel'])],
              Pelvis=[(0, (0, 0, 0)), (up, (2, -9, 0)), (1.70, (3, -10, 0)), (hit, (-9, 10, 0), 'i'), (2.55, (-9, 10, 0)), (D, (0, 0, 0))],
              Torso=[(0, S['Torso']), (up, (6, -12, -3)), (1.70, (8, -13, -3)), (hit, (-27, 14, -7), 'i'), (2.08, (-25, 14, -7), 'o'), (2.22, (-27, 14, -7)), (2.55, (-26.5, 14, -7)), (3.25, (-6, 3, 0)), (D, S['Torso'])],
              UpperArmR=[(0, S['UpperArmR']), (.45, (-12, 0, 12)), (up, (142, 0, 24)), (1.70, (150, 0, 24)), (hit, (35, 0, 4), 'i'), (2.55, (35, 0, 4)), (3.25, (16, 0, 12)), (D, S['UpperArmR'])],
              ForearmR=[(0, S['ForearmR']), (.45, (40, 0, 0)), (up, (22, 0, 0)), (1.70, (30, 0, 0)), (hit, (5, 0, 0), 'i'), (2.55, (5, 0, 0)), (3.25, (34, 0, 0)), (D, S['ForearmR'])],
              Hammer=[(0, S['Hammer']), (up, (14, 0, 0)), (1.70, (-22, 0, 0)), (hit, (40, 0, 0), 'i'), (2.55, (40, 0, 0)), (3.25, (0, 0, 0)), (D, S['Hammer'])],
              UpperArmL=[(0, S['UpperArmL']), (up, (-12, 0, -40)), (1.70, (-14, 0, -44)), (hit, (-26, 0, -34), 'i'), (2.55, (-22, 0, -32)), (D, S['UpperArmL'])], ForearmL=[(0, S['ForearmL']), (up, (30, 0, 0)), (hit, (26, 0, 0), 'i'), (D, S['ForearmL'])],
              ClawFingerA=[(0, (10, 0, 0)), (up, (30, 0, 0)), (hit, (-6, 0, 0), 'i'), (D, (10, 0, 0))], ClawFingerB=[(0, (10, 0, 0)), (up, (30, 0, 0)), (hit, (-6, 0, 0), 'i'), (D, (10, 0, 0))], ClawThumb=[(0, (-10, 0, 0)), (up, (-30, 0, 0)), (hit, (6, 0, 0), 'i'), (D, (-10, 0, 0))],
              Jaw=[(0, (0, 0, 0)), (.9, (-4, 0, 0)), (1.70, (-12, 0, 0)), (hit, (-4, 0, 0), 'i'), (2.3, (-11, 0, 0)), (3.1, (0, 0, 0))], Crown=[(0, (0, 0, 0)), (up, (5, 0, 0)), (hit, (-7, 0, 0), 'i'), (2.6, (0, 0, 0), 'b'), (D, (0, 0, 0))],
              Armour_ShoulderR=[(0, (0, 0, 0)), (D, (0, 0, 0))],
              footL=[(0, (0, 0, 0)), (1.62, (0, 0, 0)), (1.78, (-.2, .75, -1.2), 'o'), (hit, (-.45, 0, -2.5), 'i'), (2.75, (-.45, 0, -2.5)), (3.02, (-.2, .60, -1.2), 'o'), (3.30, (0, 0, 0), 'i')], pitchL=[(1.62, (0, 0, 0)), (1.78, (10, 0, 0)), (hit, (0, 0, 0)), (2.75, (0, 0, 0)), (3.02, (-8, 0, 0)), (3.30, (0, 0, 0))],
              heelR=[(1.72, (0, 0, 0)), (hit, (24, 0, 0), 'i'), (2.6, (24, 0, 0)), (3.1, (0, 0, 0))])
    def ex(t, c): d = shake(t, 1.30, 1.74, 1.1); c['UpperArmR'] = c['UpperArmR'] + (d, 0, 0); c['Crown'] = c['Crown'] + (0, 0, d)
    F, m = bake(D, ch, extra=ex, guard=(('R', 0, 1),)); return dict(frames=F, miss=m, duration=D, loop=False, events=[(0.0, 'windup', ''), (1.70, 'strike', 'Hammer'), (hit, 'impact', 'Hammer'), (hit, 'footstep', 'FootL'), (3.30, 'footstep', 'FootL')], planted={'R': [(0, D)], 'L': [(0, 1.62), (hit, 2.75), (3.30, D)]}, hit=(1.75, 2.05))

def sweep():
    S = STANCE; D = 3.9; up, go, end = 1.25, 1.60, 2.30
    ch = dict(pel=[(0, S['pel']), (up, (-.45, -.80, .25)), (go, (-.50, -.95, .30)), (1.95, (0, -1.12, 0)), (end, (.55, -1.08, -.35)), (2.9, (.35, -.80, -.2)), (D, S['pel'])], Pelvis=[(0, (0, 0, 0)), (up, (0, 14, 2)), (go, (0, 16, 2)), (end, (0, -14, -2)), (D, (0, 0, 0))],
              Torso=[(0, S['Torso']), (up, (-6, 34, 6)), (go, (-6, 38, 8)), (1.95, (-9, -2, 10)), (end, (-13, -42, 6)), (2.75, (-11, -38, 2)), (D, S['Torso'])],
              UpperArmL=[(0, S['UpperArmL']), (.5, (0, 6, -34)), (up, (0, 24, -70)), (go, (0, 28, -73)), (1.95, (0, -20, -74)), (end, (0, -58, -70)), (2.75, (0, -50, -56)), (3.4, (8, -10, -20)), (D, S['UpperArmL'])], ForearmL=[(0, S['ForearmL']), (up, (34, 0, 0)), (go, (36, 0, 0)), (1.90, (4, 0, 0)), (end, (10, 0, 0)), (D, S['ForearmL'])],
              Claw=[(0, (0, 0, 0)), (up, (0, -40, 0)), (go, (0, -46, 0)), (end, (0, -30, 0)), (3.2, (0, 0, 0))], ClawFingerA=[(0, (10, 0, 0)), (up, (36, 0, 0)), (end, (32, 0, 0)), (2.6, (-10, 0, 0), 'i'), (D, (10, 0, 0))], ClawFingerB=[(0, (10, 0, 0)), (up, (36, 0, 0)), (end, (32, 0, 0)), (2.6, (-10, 0, 0), 'i'), (D, (10, 0, 0))], ClawThumb=[(0, (-10, 0, 0)), (up, (-36, 0, 0)), (end, (-32, 0, 0)), (2.6, (10, 0, 0), 'i'), (D, (-10, 0, 0))],
              UpperArmR=[(0, S['UpperArmR']), (up, (30, 0, 16)), (end, (-30, 0, 26)), (D, S['UpperArmR'])], ForearmR=[(0, S['ForearmR']), (up, (34, 0, 0)), (end, (24, 0, 0)), (D, S['ForearmR'])], Jaw=[(0, (0, 0, 0)), (go, (-12, 0, 0)), (end, (-5, 0, 0)), (3.2, (0, 0, 0))], Crown=[(0, (0, 0, 0)), (go, (0, 0, 5)), (end, (0, 0, -7)), (2.9, (0, 0, 0), 'b')],
              Armour_ShoulderL=[(0, (0, 0, 0))])
    F, m = bake(D, ch); return dict(frames=F, miss=m, duration=D, loop=False, events=[(0.0, 'windup', ''), (go, 'strike', 'Claw'), (end, 'swing_end', 'Claw')], planted={'R': [(0, D)], 'L': [(0, D)]}, hit=(1.68, 2.28))

def stagger():
    S = STANCE; D = 4.6; op = .55; cl = 3.55
    ch = dict(pel=[(0, S['pel']), (.22, (0, -.34, .75), 'o'), (.75, (0, -.95, .95)), (1.3, (.12, -1.15, .80)), (2.4, (-.14, -1.12, .80)), (cl, (.05, -1.0, .75)), (D, S['pel'])], Pelvis=[(0, (0, 0, 0)), (.22, (8, 6, 2), 'o'), (1.0, (3, 3, 3)), (2.3, (2, -3, -3)), (cl, (0, 0, 0))],
              Torso=[(0, S['Torso']), (.22, (18, 10, 4), 'o'), (.95, (-13, 5, 6)), (1.7, (-16, -4, -5)), (2.5, (-14, 5, 5)), (3.3, (-16, 0, 0)), (4.0, (4, 0, 0)), (D, S['Torso'])], Jaw=[(0, (0, 0, 0)), (.30, (-18, 0, 0), 'o'), (3.40, (-16, 0, 0)), (3.62, (0, 0, 0), 'i')],
              Armour_DoorR=[(.18, (0, 0, 0)), (op, (0, -118, 0), 'o'), (.9, (0, -108, 0)), (3.35, (0, -110, 0)), (cl, (0, 0, 0), 'i')], Armour_DoorL=[(.18, (0, 0, 0)), (op + .04, (0, 118, 0), 'o'), (.9, (0, 106, 0)), (3.42, (0, 110, 0)), (cl + .07, (0, 0, 0), 'i')], Armour_Back=[(.18, (0, 0, 0)), (op, (-95, 0, 0), 'o'), (.95, (-82, 0, 0)), (3.35, (-84, 0, 0)), (cl, (0, 0, 0), 'i')],
              UpperArmR=[(0, S['UpperArmR']), (.28, (40, 0, 46), 'o'), (.95, (18, 0, 14)), (1.8, (20, 0, 10)), (2.6, (14, 0, 15)), (3.4, (18, 0, 10)), (D, S['UpperArmR'])], ForearmR=[(0, S['ForearmR']), (.28, (40, 0, 0), 'o'), (1.0, (6, 0, 0)), (3.4, (8, 0, 0)), (D, S['ForearmR'])], Hammer=[(0, S['Hammer']), (.9, (-10, 0, 0)), (3.4, (-10, 0, 0)), (D, S['Hammer'])],
              UpperArmL=[(0, S['UpperArmL']), (.28, (52, 0, -52), 'o'), (.95, (20, 0, -14)), (1.8, (14, 0, -16)), (2.6, (22, 0, -10)), (3.4, (18, 0, -12)), (D, S['UpperArmL'])], ForearmL=[(0, S['ForearmL']), (.28, (44, 0, 0), 'o'), (1.0, (6, 0, 0)), (3.4, (8, 0, 0)), (D, S['ForearmL'])],
              Armour_ShoulderR=[(.1, (0, 0, 0)), (.32, (0, 0, 28), 'o'), (1.0, (0, 0, 16)), (3.4, (0, 0, 16)), (3.6, (0, 0, 0), 'i')], Armour_ShoulderL=[(.1, (0, 0, 0)), (.32, (0, 0, -28), 'o'), (1.0, (0, 0, -16)), (3.4, (0, 0, -16)), (3.6, (0, 0, 0), 'i')], Crown=[(0, (0, 0, 0)), (.25, (8, 0, 5), 'o'), (.9, (-6, 0, -5)), (1.8, (-7, 0, 3)), (3.4, (-7, 0, 0)), (4.1, (0, 0, 0), 'b')],
              footR=[(.08, (0, 0, 0)), (.30, (.10, .55, .9), 'o'), (.52, (.15, 0, 1.55), 'i'), (3.75, (.15, 0, 1.55)), (4.02, (.08, .55, .8), 'o'), (4.30, (0, 0, 0), 'i')], pitchR=[(.08, (0, 0, 0)), (.30, (10, 0, 0)), (.52, (0, 0, 0)), (3.75, (0, 0, 0)), (4.02, (-8, 0, 0)), (4.30, (0, 0, 0))])
    F, m = bake(D, ch, guard=(('R', 0, 1), ('L', 0, 1))); return dict(frames=F, miss=m, duration=D, loop=False, events=[(0.0, 'hit', ''), (.52, 'footstep', 'FootR'), (op, 'weak_open', 'Glow_Weak_Furnace Glow_Weak_Boiler'), (cl, 'weak_close', ''), (4.30, 'footstep', 'FootR')], planted={'L': [(0, D)], 'R': [(0, .08), (.52, 3.75), (4.30, D)]}, exposed=(op, 3.35))

def death():
    S = STANCE; D = 5.2; f0, f1 = 1.55, 2.25; Y = -3.50; B = 2.0
    ch = dict(pel=[(0, S['pel']), (.25, (0, -.36, .5), 'o'), (.9, (.25, -.55, -.1)), (f0, (-.10, -.45, .45)), (f1, (0, Y, B), 'i'), (f1 + .14, (0, Y + .22, B + .05), 'o'), (f1 + .30, (0, Y, B + .08), 'i'), (D, (0, Y, B + .08))], Pelvis=[(0, (0, 0, 0)), (.9, (0, 5, 3)), (f0, (6, 0, 0)), (f1, (12, 0, 0), 'i'), (3.0, (6, 0, 2)), (D, (6, 0, 2))],
              Torso=[(0, S['Torso']), (.25, (16, -8, -4), 'o'), (.9, (-12, 8, 5)), (f0, (12, 0, -2)), (f1, (10, 0, 0), 'i'), (3.05, (-19, 8, 6), 'i'), (3.25, (-15, 8, 6), 'o'), (3.5, (-20, 8, 7), 'i'), (D, (-20, 8, 7))], Jaw=[(0, (0, 0, 0)), (.3, (-18, 0, 0), 'o'), (1.0, (-10, 0, 0)), (f0, (-18, 0, 0)), (D, (-18, 0, 0))],
              Armour_DoorR=[(.15, (0, 0, 0)), (.5, (0, -118, 0), 'o'), (3.05, (0, -100, 0)), (D, (0, -112, 0))], Armour_DoorL=[(.15, (0, 0, 0)), (.55, (0, 118, 0), 'o'), (3.05, (0, 84, 0)), (D, (0, 92, 0))], Armour_Back=[(.15, (0, 0, 0)), (.5, (-95, 0, 0), 'o'), (1.1, (-70, 0, 0)), (f1, (-90, 0, 0)), (2.7, (-6, 0, 0), 'i'), (D, (-6, 0, 0))],
              UpperArmR=[(0, S['UpperArmR']), (.3, (60, 0, 40), 'o'), (.9, (10, 0, 20)), (f0, (62, 0, 44)), (f1, (70, 0, 62), 'i'), (2.95, (16, 0, 48), 'i'), (D, (16, 0, 48))], ForearmR=[(0, S['ForearmR']), (f0, (50, 0, 0)), (f1, (30, 0, 0)), (2.95, (10, 0, 0), 'i'), (D, (10, 0, 0))], Hammer=[(0, S['Hammer']), (f1, (0, 0, 0)), (2.95, (20, 0, 0), 'i'), (D, (20, 0, 0))],
              UpperArmL=[(0, S['UpperArmL']), (.3, (66, 0, -44), 'o'), (.9, (14, 0, -20)), (f0, (70, 0, -40)), (f1, (74, 0, -60), 'i'), (3.0, (22, 0, -46), 'i'), (D, (22, 0, -46))], ForearmL=[(0, S['ForearmL']), (f0, (54, 0, 0)), (f1, (30, 0, 0)), (3.0, (14, 0, 0), 'i'), (D, (14, 0, 0))], Claw=[(0, (0, 0, 0)), (f1, (0, 0, 0)), (3.0, (30, 0, 0)), (D, (30, 0, 0))],
              ClawFingerA=[(0, (10, 0, 0)), (.4, (36, 0, 0)), (f1, (36, 0, 0)), (4.0, (4, 0, 0)), (D, (0, 0, 0))], ClawFingerB=[(0, (10, 0, 0)), (.4, (36, 0, 0)), (f1, (30, 0, 0)), (4.3, (8, 0, 0)), (D, (4, 0, 0))], ClawThumb=[(0, (-10, 0, 0)), (.4, (-36, 0, 0)), (f1, (-36, 0, 0)), (4.1, (-6, 0, 0)), (D, (-4, 0, 0))],
              Crown=[(0, (0, 0, 0)), (.3, (8, 0, 6), 'o'), (.9, (-6, 0, -6)), (f0, (8, 0, 0)), (3.1, (-9, 0, 5), 'i'), (D, (-9, 0, 7))], Armour_ShoulderR=[(.1, (0, 0, 0)), (.32, (0, 0, 28), 'o'), (f1, (0, 0, 28)), (3.0, (0, 0, 20)), (D, (0, 0, 20))], Armour_ShoulderL=[(.1, (0, 0, 0)), (.32, (0, 0, -28), 'o'), (f1, (0, 0, -28)), (3.0, (0, 0, -20)), (D, (0, 0, -20))],
              footR=[(0, (0, 0, 0)), (f0, (0, 0, 0)), (f1, (1.35, 0, -1.25), 'i'), (D, (1.35, 0, -1.25))], footL=[(0, (0, 0, 0)), (f0 + .05, (0, 0, 0)), (f1, (-1.45, 0, -1.30), 'i'), (D, (-1.45, 0, -1.30))], pitchR=[(f0, (0, 0, 0)), (f1, (62, 0, 0), 'i'), (D, (66, 0, 0))], pitchL=[(f0, (0, 0, 0)), (f1, (62, 0, 0), 'i'), (D, (64, 0, 0))])
    def ex(t, c): d = shake(t, .2, 1.55, 1.6, 9); c['Torso'] = c['Torso'] + (0, 0, d); c['Crown'] = np.clip(c['Crown'] + (0, 0, -d), -8, 8)
    F, m = bake(D, ch, extra=ex, guard=(('R', 2, 1), ('L', 2, -1))); return dict(frames=F, miss=m, duration=D, loop=False, events=[(0.0, 'hit', ''), (.5, 'weak_open', ''), (f1, 'impact', 'Pelvis'), (2.95, 'impact', 'Hammer'), (3.05, 'impact', 'Torso'), (3.5, 'lights_out', 'Glow_Eyes Glow_Mouth Glow_Bulbs Glow_Weak_Furnace Glow_Weak_Boiler Glow_Weak_ValveR Glow_Weak_ValveL')], planted={'R': [(0, f0)], 'L': [(0, f0)]}, hold=True)

CLIPS = dict(idle=idle, walk=walk, slam=slam, sweep=sweep, stagger=stagger, death=death)

# ------------------------------------------------------------------ sparse keys, linear between them
def simplify(ts, V, tol):
    keep = [0, len(ts) - 1]
    def rec(a, b):
        if b - a < 2: return
        u = (ts[a+1:b] - ts[a]) / (ts[b] - ts[a]); e = np.abs(V[a+1:b] - (V[a] + (V[b] - V[a]) * u[:, None])).max(1); k = int(e.argmax())
        if e[k] > tol: k += a + 1; keep.append(k); rec(a, k); rec(k, b)
    rec(0, len(ts) - 1); return sorted(keep)
def to_tracks(c, tol=.12, tolp=.004):
    F = c['frames']; ts = np.array([f[0] for f in F]); R = {}; P = {}
    for k in ORDER:
        V = np.array([f[1][k] for f in F], float); lo, hi = V.min(0), V.max(0)
        if np.abs(V).max() < 1e-6: continue
        t_ = tol * (.35 if k[:-1] in ('Thigh', 'Shin', 'Foot') else 1)
        R[k] = [[round(float(ts[i]), 4), *(round(float(x), 2) + 0.0 for x in V[i])] for i in simplify(ts, V, t_)]
    V = np.array([f[2]['Pelvis'] for f in F], float); P['Pelvis'] = [[round(float(ts[i]), 4), *(round(float(x), 4) + 0.0 for x in V[i])] for i in simplify(ts, V, tolp)]
    return R, P
def sample(clip, t):
    """play a JSON clip back: linear interpolation between keys -> (pose, pos)"""
    def at(K):
        if t <= K[0][0]: return tuple(K[0][1:])
        for a, b in zip(K, K[1:]):
            if t <= b[0]: u = (t - a[0]) / (b[0] - a[0]); return tuple(x + (y - x) * u for x, y in zip(a[1:], b[1:]))
        return tuple(K[-1][1:])
    return {k: at(K) for k, K in clip['rotations'].items()}, {k: at(K) for k, K in clip['positions'].items()}
