"""Boltpup's clips.  The back is treated as one curve: every nut gets a direction in the world, and the joint angles follow from that.
Walk: a wave runs down the nuts.  Bite: the hind feet creep up, the back stands up in an arch, then it straightens and throws the head forward.  Howl: the front half rears up from sitting hips.  Death: the nuts fall one after the other."""
import math
from kit import *

m_ = motion
Z = np.zeros(3)
curve_ = m_.curve
CHAIN = ["Root", "Seg1", "Seg2", "Seg3", "Seg4", "Hips"]
MIDDLE = [-2.37, -1.06, .06, 1.18, 2.30, 3.49]                                           # where each nut sits along the body (Roblox z)
six = lambda a: [np.asarray(q, float) if np.ndim(q) else np.array([q, 0, 0], float) for q in a]


class Back:
    """six world directions (pitch, yaw, roll), chest to hips -> pos, rot and joint angles.  hold: 0 keeps the chest where it is, 1 the hips; off: moves that point (x, y, z)."""
    def __init__(self, rig): self.P = [np.array(rig.j[n]["pos"], float) for n in CHAIN]; self.C = [np.array([0, self.P[1][1], z]) for z in MIDDLE]

    def __call__(self, dirs, off=(0, 0, 0), hold=0.0):
        R = [euler((0, y, 0)) @ euler((p, 0, r)) for p, y, r in six(dirs)]; p = [self.P[0]]
        for i in range(1, 6): p.append(p[-1] + R[i - 1] @ (self.P[i] - self.P[i - 1]))
        q = [p[i] + R[i] @ (self.C[i] - self.P[i]) for i in range(6)]; s = (self.C[0] - q[0]) * (1 - hold) + (self.C[5] - q[5]) * hold + np.asarray(off, float)
        self.at = [a + s for a in q]; self.joints = [a + s for a in p]; d = dict(pos=s, rot=to_euler(R[0]))
        for i in range(1, 6): d[CHAIN[i]] = to_euler(R[i - 1].T @ R[i])
        return d


def _low1(rig, W, part): return m_._low(rig, W, [part])


# ---------------------------------------------------------------- walk
def walk(rig, speed=1.25):
    """Low, creeping amble.  The wave starts in the hips and runs up to the head, so the nuts swing past each other."""
    bk = Back(rig); T = 1.44; duty = .66

    def make(sink, reach):
        sw = speed * T * duty

        def body(t):
            a = 2 * math.pi * t / T; d = [((2.2 + 3.6 * (0 < i < 5)) * math.sin(2 * a - .95 * (5 - i) + .4), 8.0 * math.sin(a - .80 * (5 - i) + .9), (3.0 + 3.0 * (0 < i < 5)) * math.sin(a - .80 * (5 - i) - .3)) for i in range(6)]
            q = bk(d, (.0, -.10 - sink + .05 * math.cos(2 * a), .03 * math.sin(2 * a)), .5); y0, p0 = d[0][1], d[0][0]
            q.update(Neck=(-8 + 4 * math.sin(2 * a - .6) - .8 * p0, -.55 * y0 + 2 * math.sin(a), 0), Head=(4 - 4 * math.sin(2 * a - 1.2), -.55 * y0 + 3 * math.sin(a - .6), 5 * math.sin(a - .4)), Jaw=(-7 - 4 * (1 + math.sin(2 * a - 2)), 0, 0), Tail=(5 * math.sin(2 * a - .8), 16 * math.sin(a - .7), 0)); return q
        return bake(rig, "walk", T, np.linspace(0, T, 29), body, lambda l, t: m_._step(rig, l, t, T, sw, duty, .42, 24, .02), True, groundSpeed=round(speed, 3), stridePerCycle=round(speed * T, 3), dutyFactor=duty, events=m_._steps(rig, T, "PawDown"))
    return m_.fit(make, rig, "walk")


# ---------------------------------------------------------------- bite
ARCH = np.array([-14., -60., -27., 30., 62., 16.])


def bite(rig, p=1.0):
    bk = Back(rig); T = 3.9 * p; up, hit = 1.66 * p, 1.90 * p; k = lambda q: [(a * p, *b) for a, *b in q]; bk(list(ARCH)); D = float(bk.C[5][2] - bk.at[5][2])       # how far the arch pulls the hips up to the chest

    def make(sink, rc):
        h_ = lambda t: float(curve_(t / p, [(.15, 0), (.70, .55), (1.20, .97), (1.66, 1), (1.92, -.10, "in"), (2.12, .06), (2.3, 0)])[0]); x_ = lambda t: float(curve_(t / p, [(0, 0), (1.2, -.12), (1.66, -.28), (1.90, D * 1.0, "in"), (2.05, D * 1.03), (2.45, D), (3.55, 0), (3.9, 0)])[0])

        def move(t):
            u = t / p; h, x = h_(t), x_(t); sh = 2.2 * math.sin(t * 41) * ease(u, 1.15, 1.35) * (1 - ease(u, 1.60, 1.66)); w = 8 * math.sin((u - 1.95) * 17) * ease(u, 1.93, 2.0) * (1 - ease(u, 2.3, 2.7)); bk2 = ease(u, 2.45, 2.7) * (1 - ease(u, 3.45, 3.8)); a = 2 * math.pi * (u - 2.45) / .55
            d = [(ARCH[i] * h + 1.5 * bk2 * math.sin(2 * a - .9 * i), .35 * w * (1 - .3 * i) * (i < 4) + 1.6 * bk2 * math.sin(a - .8 * i), sh * 2.0 * (-1) ** i * (0 < i < 5)) for i in range(6)]
            q = tracks(t, y=k([(0, -.10), (.7, -.24), (1.66, -.30), (1.90, -.16, "in"), (2.05, -.34), (2.6, -.18), (3.9, -.10)]), Neck=k([(0, -8), (.7, 0), (1.3, 5), (1.66, 8), (1.80, -14), (1.94, -24), (2.5, -18), (3.9, -8)]), Head=k([(0, 4), (.7, 6), (1.3, 6), (1.66, 4), (1.80, 18), (1.94, 14), (2.5, 10), (3.9, 4)]), Jaw=k([(0, -7), (.8, -14), (1.3, -30), (1.66, -38), (1.82, -46), (1.92, -1), (2.6, -1), (3.2, -10), (3.9, -7)]), Tail=k([(0, 0), (.8, -14), (1.66, -34), (1.92, 24, "in"), (2.2, -8), (2.5, 4), (3.9, 0)]))
            y = float(q.pop("y")[0]); q.update(bk(d, (0, y - sink, -x), 0)); q["Neck"] = q["Neck"] + [0, .5 * w, 0]; q["Head"] = q["Head"] + [0, .5 * w, w]; return q

        def feet(l, t):
            u = t / p; s = l["side"]; right = s > 0
            if "Front" in l["part"]:
                b = (2.62 if right else 2.92); f = curve_(u, [(1.71, 0), (1.89, D * .98), (b + .03, D * .98), (b + .30, D * .30), (b + .75, D * .30), (b + .95, 0)])[0]; y = .50 * bump(u, 1.70, 1.90) + .34 * bump(u, b, b + .34) + .22 * bump(u, b + .72, b + .98); return (0, y, -f), -10 * bump(u, 1.70, 1.89) - 12 * bump(u, b, b + .34)
            a = .22 if right else .52; b = (2.46 if right else 2.76); f = curve_(u, [(a + .03, 0), (a + .26, D * .55), (a + .63, D * .55), (a + .83, D), (b + .03, D), (b + .30, D * .42), (b + .63, D * .42), (b + .88, 0)])[0]; y = .34 * bump(u, a, a + .30) + .30 * bump(u, a + .60, a + .86) + .32 * bump(u, b, b + .34) + .30 * bump(u, b + .60, b + .92); return (0, y, -f), -14 * bump(u, a, a + .30) - 14 * bump(u, a + .60, a + .86)
        ev = [dict(t=round(.22 * p, 3), name="Creep"), dict(t=round(1.2 * p, 3), name="BackUp"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")]
        return bake(rig, "bite", T, m_.grid(T, (1.62 * p, 2.1 * p), (.2 * p, 1.4 * p), hit, n=76), move, feet, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.83 * p, 3), round(2.04 * p, 3)], events=ev)
    return m_.mark_hit(rig, m_.fit(make, rig, "bite"), hit, ["Head", "Jaw"])


# ---------------------------------------------------------------- howl
REAR = np.array([50., 50., 37., 20., 7., 0.])
RATTLE = [0, .9, -1, .7, -.35, 0]


def howl(rig, p=1.0):
    """Sits down, rears the front half up like a snake, paddles with its paws and rattles the whole chain."""
    bk = Back(rig); T = 4.4 * p; k = lambda q: [(a * p, *b) for a, *b in q]; sit = .62

    def make(sink, rc):
        def pose(t):
            u = t / p; h = float(curve_(u, [(.25, 0), (.45, -.10), (1.30, 1.04), (1.5, 1), (3.0, 1), (3.95, -.03, "in"), (4.1, .02), (4.3, 0)])[0]); g = ease(u, .2, .8) * (1 - ease(u, 3.4, 4.1)); on = ease(u, 1.2, 1.5) * (1 - ease(u, 2.9, 3.2)); r = 3.2 * math.sin(t * 33) * on
            return u, h, g, on, bk([(REAR[i] * h, (5 * math.sin(u * 3.4 - .55 * i + .4) * (1 - i / 5.5)) * on, 2.0 * r * RATTLE[i]) for i in range(6)], (0, -.10 * (1 - g) - sink - (sit - sink) * g, .10 * g), 1.0)

        def move(t):
            u, h, g, on, q = pose(t); q.update(tracks(t, Neck=k([(0, -8), (.4, -16), (1.4, -10), (3.0, -12), (3.9, -14), (4.4, -8)]), Head=k([(0, 4), (.4, -4), (1.4, 22), (3.0, 20), (3.9, 6), (4.4, 4)]), Jaw=k([(0, -7), (.5, -3), (1.4, -38), (2.9, -34), (3.4, -8), (4.4, -7)]), Tail=k([(0, 0), (.5, 8), (1.4, -14), (3.0, -14), (3.95, 12), (4.4, 0)])))
            q["Jaw"] = q["Jaw"] + [7 * math.sin(t * 29) * on, 0, 0]; q["Tail"] = q["Tail"] + [0, 16 * math.sin(t * 9) * on, 0]; return q

        def feet(l, t):
            u, h, g, on, q = pose(t); s = l["side"]
            if "Hind" in l["part"]: return (0, 0, 0), 0, 0, 22 * s * g
            j = rig.j[l["up"]]["pos"]; W = rig.solve({n: q[n] for n in CHAIN[1:]}, (q["pos"], q["rot"]))["Chest"]; a = np.array(rig.j[l["foot"]]["pos"], float); f = ease(h, .12, .45); air = (W @ np.array([a[0] - s * .10, a[1] + .22, a[2] - .30, 1]))[:3] - a; air = air + np.array([0, .16, .10]) * math.sin(t * 8 + (0 if s > 0 else math.pi)) * on; return air * f, 40 * f * (1 if h > 0 else 0)
        return bake(rig, "howl", T, m_.grid(T, (.9 * p, 1.6 * p), (3.0 * p, 4.2 * p), n=72), move, feet, events=[dict(t=round(1.35 * p, 3), name="HowlStart"), dict(t=round(3.0 * p, 3), name="HowlEnd"), dict(t=round(3.95 * p, 3), name="PawsDown")])
    return m_.fit(make, rig, "howl")


# ---------------------------------------------------------------- death
def _touch(rig, pose, root, joint, parts, lo, hi):
    a0 = np.array(pose.get(joint, Z), float); f = lambda x: (pose.__setitem__(joint, a0 + [x, 0, 0]), m_._low(rig, rig.solve(pose, root), parts))[1]
    for _ in range(16):
        mid = (lo + hi) / 2
        if f(mid) > 0: hi = mid
        else: lo = mid
    pose[joint] = a0; return (lo + hi) / 2


ROLL = [-14., 30., -30., 30., -30., 13.]; YAW = [13., -17., 19., -19., 17., -12.]           # nuts come to rest on a flat side, so their bolts fall alternately left and right
FALL = [1.62, 1.40, 1.20, 1.02, .86, .70]


def death(rig, p=1.0):
    """The line that holds the nuts snaps at the back.  They drop from the hips forwards, tip over on to a flat side, and the head follows."""
    bk = Back(rig); T = 4.2 * p; give = .52; PARTS = [rig.j[n]["part"] for n in CHAIN]; end = {}; has = bool(getattr(rig, "hull", None)); k = lambda q: [(a * p, *b) for a, *b in q]
    span = [abs(bk.P[1][2] - bk.C[0][2])] + [abs(bk.P[i][2] - bk.P[i + 1][2]) for i in range(1, 5)] + [abs(bk.C[5][2] - bk.P[5][2])]       # length each nut has between its two ends

    def chain(t):
        """heights of the seven ends (chest middle, five joints, hips middle) -> pitches; lifted until no nut is in the floor"""
        u = t / p; dn = [float(curve_(u, [(f - .34, 0), (f, 1, "in"), (f + .10, .93), (f + .20, 1)])[0]) for f in FALL]; tip = [float(curve_(u, [(f + .02, 0), (f + .34, 1.12), (f + .50, 1)])[0]) for f in FALL]; crouch = float(curve_(u, [(0, 0), (.35, .16), (.55, .10), (.8, 0)])[0])
        hgt = 1.70 - crouch - .1 * (1 - ease(u, .3, .8)); low = .62; e = [dn[0]] + [(dn[i - 1] + dn[i]) / 2 for i in range(1, 6)] + [dn[5]]; H = np.array([hgt * (1 - c) + low * c for c in e]); rv = [(ROLL[i] * tip[i], YAW[i] * tip[i]) for i in range(6)]; slide = float(curve_(u, [(.5, 0), (1.7, 1)])[0])

        def build():
            d = [(math.degrees(math.asin(np.clip((H[i] - H[i + 1]) / span[i], -.9, .9))), rv[i][1], rv[i][0]) for i in range(6)]; q = bk(d, (0, 0, 0), .5); dy = H[0] - bk.at[0][1]; q["pos"] = q["pos"] + [0, dy, .10 * slide]; return q
        q = build()
        for _ in range(14 if has else 0):
            W = rig.solve({n: q[n] for n in CHAIN[1:]}, (q["pos"], q["rot"])); bad = 0
            for i, n in enumerate(PARTS):
                g = _low1(rig, W, n)
                if g < -.005: H[i] -= g * .6; H[i + 1] -= g * .6; bad = 1
            if not bad: break
            q = build()
        return q, u

    def move(t):
        q, u = chain(t); q.update(tracks(t, Neck=k([(0, -8), (.35, 22), (.9, 10), (1.5, 16), (4.2, 16)]), Head=k([(0, 4), (.35, 24), (.9, 6), (1.5, 12), (4.2, 12)]), Jaw=k([(0, -7), (.35, -44), (.9, -20), (1.5, -36), (2.2, -14, "in"), (2.35, -26), (2.6, -20), (4.2, -20)]), Tail=k([(0, 0), (.35, -20), (.7, -6), (1.0, (end.get("Tail", 48), 6, 0), "in"), (1.16, (end.get("Tail", 48) - 9, 9, 0)), (1.36, (end.get("Tail", 48), 14, 0)), (4.2, (end.get("Tail", 48), 14, 0))])))
        n = float(curve_(u, [(1.45, 0), (2.12, 1, "in"), (2.26, .90), (2.42, 1)])[0]); q["Neck"] = q["Neck"] * (1 - n) + np.array([end.get("Neck", -20), -10, 0]) * n; q["Head"] = q["Head"] * (1 - n) + np.array([end.get("Head", 42), -8, -22.]) * n; q.update({e: np.array([0, 0, end.get(e, w) * n]) for e, w in (("RightEar", 80.), ("LeftEar", -50.))}); return q

    def feet(l, t):
        u = t / p; s = l["side"]
        if "Hind" in l["part"]: g = float(curve_(u, [(give, 0), (.95, 1, "out")])[0]); return np.array([s * .42, 0, .46]) * g, 0, -26 * s * g, 34 * s * g
        g = float(curve_(u, [(1.15, 0), (1.72, 1, "out")])[0]); return np.array([s * .42, 0, -.46]) * g, 0, -20 * s * g, -34 * s * g
    if has:
        for _ in range(5):                                                               # neck down until the chin lies on the floor, head turned back so that the muzzle is level
            rp, rr, pose = m_.spread(rig, move, T, T, False); a = _touch(rig, pose, (rp, rr), "Neck", ["Head", "Jaw", "Neck"], -70, 45); end["Neck"] = float(np.clip(end.get("Neck", -20) + a, -82, 40)); end["Head"] = float(np.clip(6 - rr[0] - end["Neck"], -70, 72))
        end["Neck"] += .6; rp, rr, pose = m_.spread(rig, move, T, T, False)
        for x in range(40, 93):                                                          # and the tail bolt drops until its head hits the floor
            pose["Tail"] = np.array([float(x), 14, 0])
            if m_._low(rig, rig.solve(pose, (rp, rr)), ["Tail"]) < .04: break
        end["Tail"] = float(x)
        for e, sg in (("RightEar", 1), ("LeftEar", -1)):                                 # each ear folds out just far enough to lie with its tip on the floor
            for z in range(0, 89, 2):
                pose[e] = np.array([0, 0, sg * float(z)])
                if m_._low(rig, rig.solve(pose, (rp, rr)), [e]) > .03: break
            end[e] = sg * float(z)
    ev = [dict(t=round(give * p, 3), name="LineSnaps")] + [dict(t=round(f * p, 3), name="NutDown", part=PARTS[i]) for i, f in reversed(list(enumerate(FALL)))] + [dict(t=round(2.12 * p, 3), name="HeadDown"), dict(t=round(2.6 * p, 3), name="FadeGlow")]
    A, miss = bake(rig, "death", T, m_.grid(T, (.4 * p, 2.5 * p), n=52), move, feet, holds=True, legsGiveWay=round(give * p, 3), events=ev); return A
