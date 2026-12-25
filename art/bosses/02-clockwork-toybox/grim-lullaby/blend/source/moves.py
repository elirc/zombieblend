"""Clips for Grim Lullaby.  Roblox axes: x right, y up, z back (forward is negative).
The drum always rolls exactly as far as the body moves, and the crank turns with it through the gears (three turns of the crank for one of the drum)."""
from kit import *
from musicbox import R, RC, AX, HITCH, CASTER, HD, YD, PIN

HERO_T = 2.6
TAIL = ["Comb", "Weapon_LowTeeth", "Weapon_MidTeeth", "Weapon_HighTeeth", "LeftCaster", "RightCaster"]
AXR, HR, PR = b2r(AX).astype(float), b2r(HITCH).astype(float), b2r(PIN).astype(float)
ang = lambda t, keys: float(key(t, keys)[0])
deg = np.degrees
X = lambda a: euler((a, 0, 0))
ev = lambda *q: [dict(t=float(t), name=n) for t, n in sorted(q)]                             # cues for sounds, dust and lights
TURN = 2 * np.pi * R / 3                                                                      # a third of a turn: after that the drum looks the same


def glide(t, pts):
    """Smooth path through [(time, value) ...] that never stops at a point on the way and never overshoots."""
    x, y = np.array(pts, float).T; h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x))
    for i in range(1, len(d)): m[i] = 0 if d[i - 1] * d[i] <= 0 else (h[i - 1] + h[i]) * 3 / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
    if t <= x[0]: return float(y[0])
    if t >= x[-1]: return float(y[-1])
    i = int(np.searchsorted(x, t, "right") - 1); u = (t - x[i]) / h[i]; return float((1 + 2 * u) * (1 - u) ** 2 * y[i] + u * (1 - u) ** 2 * h[i] * m[i] + u * u * (3 - 2 * u) * y[i + 1] + u * u * (u - 1) * h[i] * m[i + 1])


def low(rig, pose, root, parts): return motion._low(rig, rig.solve(pose, root), parts)


def carry(rot, p, w):
    """Root position that brings the point p of the body to the place w in the world."""
    p, w = np.asarray(p, float), np.asarray(w, float); return w - AXR - euler(rot) @ (p - AXR)


def drive(fwd=0.0, pitch=0.0, slip=0.0, crank=0.0, gov=0.0):
    """Drum, crank and governor for a body that has moved `fwd` studs forward and is tipped back by `pitch` degrees.  slip: drum turned on the spot; crank: turned on its own, when the gears have let go."""
    d = -deg(fwd / R) + slip - pitch; return dict(Drum=(d, 0, 0), Crank=(-3 * d + crank, 0, 0), Governor=(gov, 0, 0))


def tail(rig, root, yoke, comb=None, fwd=0.0, teeth=0.0, roll=0.0, bite=0.0):
    """Yoke and comb from their directions in the world.  yoke: degrees turned from rest (negative: up, over the drum and down in front).  comb: the same; None: its tail lies on the floor.
    teeth: degrees the plates flex, one number or three.  bite: how deep the lowest point may press into the floor."""
    pitch = root[1][0]; f = np.ones(3) * teeth if np.isscalar(teeth) else teeth
    def pose(c): return dict(Yoke=(yoke - pitch, 0, 0), Comb=(c - yoke, 0, roll), LowTeeth=(f[0], 0, 0), MidTeeth=(f[1], 0, 0), HighTeeth=(f[2], 0, 0), LeftCaster=(-deg(fwd / RC) - c, 0, 0), RightCaster=(-deg(fwd / RC) - c, 0, 0))
    if comb is not None: return pose(comb)
    a, b = -25.0, 40.0                                                                       # +: the tail goes down
    for _ in range(22):
        m = (a + b) / 2
        if low(rig, pose(m), root, TAIL) > -bite: a = m
        else: b = m
    return pose(a)


def twang(t, t0, amp, freq=6.5, damp=2.2, lag=.05):
    """Three tooth plates ringing after a knock."""
    return np.array([amp * k * math.exp(-damp * (t - t0 - lag * i)) * math.sin(2 * np.pi * (freq + 1.3 * i) * (t - t0 - lag * i)) if t > t0 + lag * i else 0.0 for i, k in enumerate((1.0, .8, .6))])


def pluck(t, T, amp=2.6):
    """The pins catch the teeth one after another: slow lift, quick release."""
    out = []
    for i, (n, o) in enumerate(((6, .0), (9, .35), (12, .7))): q = (t / T * n + o) % 1; out.append(amp * (1 - .2 * i) * (q ** 2.2 if q < .72 else .485 * math.exp(-9 * (q - .72)) * math.cos((q - .72) * 34)))
    return np.array(out)


# ------------------------------------------------------------------ walk: it rolls, and never quite stops grinding
def walk(rig, T=7.0):
    v = TURN / T
    def body(t):
        a = 2 * np.pi * t / T; f = v * t; pitch = 2.2 * np.sin(2 * a) + 1.0 * np.sin(3 * a + 1); rot = (pitch, 1.2 * np.sin(a), 0); root = ((0, 0, 0), rot)
        d = drive(f, pitch, gov=-1800 * t / T); d.update(tail(rig, root, 1.6 * np.sin(3 * a + .6), None, f, pluck(t, T))); d.update(pos=(.10 * np.sin(a), 0, 0), rot=rot); return d
    ts = np.linspace(0, T, 85); A, _ = bake(rig, "walk", T, ts, body, loop=True, groundSpeed=round(v, 4), stridePerCycle=round(TURN, 3), events=ev(*((T * i / 4, "Grind") for i in range(4)))); return A


# ------------------------------------------------------------------ slam: the comb climbs over the drum, stands, and snaps down in front
NEAR, FAR = -9.2, -13.7                                                                      # middles of the two circles in which the comb hurts
YF, CF = -248.5, -184.0                                                                      # yoke and comb when the comb lies in front


def slam(rig, T=8.0, hit=3.32):
    fwd = lambda t: ang(t, [(0, 0), (.7, -.55), (1.5, -.75), (2.3, -.30), (2.92, -.55, "in"), (hit, .75), (hit + .18, .55), (hit + .5, .70), (4.9, .70), (6.6, .10), (T, 0)])
    pit = lambda t: ang(t, [(0, 0), (.6, -5), (1.6, 6), (2.4, 9), (2.92, 11, "in"), (hit, -13), (hit + .3, -6), (hit + .6, -9), (4.8, -8), (5.7, 4), (6.9, 3), (7.3, -3), (T, 0)])
    def over(up, back): return lambda t: glide(t, up) if t < 2.70 else ang(t, [(2.70, up[-1][1]), (2.92, back[0][1] * .06 + up[-1][1] * .88, "in"), (hit, back[0][1])]) if t < hit else glide(t, back)
    yok = over([(.40, 0), (1.0, -18), (1.7, -70), (2.35, -114), (2.70, -120)], [(4.45, YF), (5.2, -182), (5.9, -104), (6.5, -38), (7.05, 0)])
    cmb = over([(.40, 0), (1.0, -7), (1.7, -50), (2.35, -97), (2.70, -103)], [(4.45, CF), (5.2, -138), (5.9, -80), (6.5, -30), (7.05, 0)])
    def flex(t):
        lift = ang(t, [(0, 0), (.45, 0), (1.2, 5), (2.4, 4), (2.92, -9, "in"), (hit, 9), (hit + .1, 0), (T, 0)]); return lift + twang(t, hit, 9) + twang(t, 7.0, 5)
    def body(t):
        rot = (pit(t), 0, 1.6 * math.sin(t * 23) * ang(t, [(0, 0), (1.9, 0), (2.4, 1), (2.8, .6), (2.95, 0), (T, 0)]) * .35); root = ((0, 0, -fwd(t)), rot); y, c = yok(t), cmb(t)
        air = -1.0 if t < .5 or t > 6.95 else 0
        if air: q = tail(rig, root, y, None, fwd(t), flex(t))
        else:
            q = tail(rig, root, y, c, fwd(t), flex(t)); W = rig.solve({**drive(fwd(t), rot[0]), **q}, root); W = {k: M for k, M in W.items()}
            for _ in range(12):                                                              # in front the teeth stop on the floor, whatever the drum does
                lo = low(rig, {**drive(fwd(t), rot[0]), **q}, root, TAIL)
                if lo >= -.02: break
                c += min(-lo * 7, 12) if y < -150 else -min(-lo * 7, 12); q = tail(rig, root, y, c, fwd(t), flex(t))
        d = drive(fwd(t), rot[0], gov=ang(t, [(0, 0), (2.6, -1440), (hit, -2160), (T, -3600)])); d.update(q); d.update(pos=root[0], rot=rot); return d
    ts = motion.grid(T, (.45, hit + .5), hit, 2.92, 7.0); A, _ = bake(rig, "slam", T, ts, body, guard="trunk", windUpEnds=2.92, hitTime=hit, hitWindow=[round(hit - .08, 2), round(hit + .16, 2)], events=ev((0, "WindUp"), (2.92, "Swing"), (hit, "Slam"), (7.05, "Clang"), (T, "Recovered")))
    P = ["Weapon_LowTeeth", "Weapon_MidTeeth", "Weapon_HighTeeth"]; motion.mark_hit(rig, A, hit, P, radius=3.6); reach = A["hitReach"]; motion.second_hit(rig, A, hit, P, window=A["hitWindow"], radius=3.6)      # two circles one behind the other instead of a wide one that reaches past the comb's sides
    for o, x, z in ((A, 0.0, NEAR), (A["secondHit"], -.3, FAR)): o["hitPoint"] = [x, .5, z]; o["hitReach"] = round(min(reach, -z + o["hitRadius"]), 2)
    return A


# ------------------------------------------------------------------ steamroll: rocks back and forth, then rolls over whatever is in front
def steamroll(rig, T=8.6):
    fwd = lambda t: ang(t, [(0, 0), (.75, -.9), (1.45, .55), (2.35, -2.1), (2.70, -2.2), (4.50, 8.0), (4.95, 7.6), (5.35, 7.8), (8.1, 0), (T, 0)])
    def body(t):
        e = .04; vel = (fwd(min(t + e, T)) - fwd(max(t - e, 0))) / (min(t + e, T) - max(t - e, 0)); acc = (fwd(min(t + .16, T)) - 2 * fwd(t) + fwd(max(t - .16, 0))) / .0256
        pitch = float(np.clip(-1.1 * vel - .12 * acc, -15, 15)) if 0 < t < T else 0.0; rot = (pitch * float(ease(t, 0, .25)) * (1 - float(ease(t, T - .3, T))), 0, 0); f = fwd(t); root = ((0, 0, -f), rot)
        y = ang(t, [(0, 0), (.75, 3), (1.45, -4), (2.45, 4), (3.6, -11), (4.6, 3), (5.0, 0), (6, 2), (T, 0)]); d = drive(f, rot[0], gov=ang(t, [(0, 0), (2.75, -900, "in"), (4.5, -3240), (T, -4680)]))
        bounce = max(0, math.sin((t - 2.9) * 11)) * ang(t, [(0, 0), (2.9, 0), (3.5, 1), (4.4, .8), (4.7, 0), (T, 0)]); q = tail(rig, root, y, None, f, pluck(t, 2.4, 3.2) * ang(t, [(0, 0), (.3, 1), (T - .4, 1), (T, 0)]) + bounce * 3)
        if bounce > 0: c = q["Comb"][0] + y - 4.5 * bounce; q = tail(rig, root, y, c, f, pluck(t, 2.4, 3.2) + bounce * 3)
        d.update(q); d.update(pos=root[0], rot=rot); return d
    ts = np.unique(np.round(np.r_[motion.grid(T, (.3, 1.7)), np.linspace(1.7, 5.4, 34)], 4)); A, _ = bake(rig, "steamroll", T, ts, body, guard="trunk", windUpEnds=2.70, hitTime=3.35, hitWindow=[3.1, 3.5], events=ev((0, "WindUp"), (2.70, "Swing"), (3.35, "Slam"), (3.70, "Slam"), (4.10, "Slam"), (T, "Recovered")))
    motion.mark_hit(rig, A, 3.35, ["Drum"], radius=4.6, window=[3.1, 3.5], path=False); motion.second_hit(rig, A, 3.70, ["Drum"], radius=4.6, window=[3.5, 3.9], path=False); motion.second_hit(rig, A, 4.10, ["Drum"], radius=4.6, window=[3.9, 4.4], path=False); return A


# ------------------------------------------------------------------ tipping sideways on one rim
def rocked(tilt, fwd=0.0, pitch=0.0, yaw=0.0):
    """Root for a drum that stands on one rim.  tilt + : the left rim lifts off, - : the right one does."""
    rot = (pitch, yaw, -tilt); s = 1 if tilt > 0 else -1; p = np.array([s * HD, 0, AXR[2]]); q = np.array([s * HD, 0, AXR[2]]) + (0, 0, -fwd); return (carry(rot, p, q), rot)


def stagger(rig, T=5.6):
    tilt = lambda t: ang(t, [(0, 0), (.45, -3, "in"), (.95, 0, "in"), (1.45, 9.0), (1.75, 9.6), (2.1, 8.6), (2.5, 9.4), (2.95, 8.4), (3.35, 9.0, "in"), (3.95, 0), (4.15, -1.8), (4.4, 0), (T, 0)])
    fwd = lambda t: ang(t, [(0, 0), (.35, -.9), (1.0, -1.2), (3.6, -1.2), (5.1, 0), (T, 0)])
    def body(t):
        root = rocked(tilt(t), fwd(t)); y = ang(t, [(0, 0), (.4, -6), (1.0, 0), (T, 0)]); jam = ang(t, [(0, 0), (.4, -9), (.75, 7), (1.05, -7), (1.35, 5), (1.65, -4), (1.95, 2), (2.3, 0), (T, 0)])      # it only rattles in the gears
        d = drive(fwd(t), 0, crank=jam, gov=ang(t, [(0, 0), (.5, -200), (1.35, -372), (1.6, -352), (1.85, -363), (2.1, -360), (3.5, -360), (4.4, -520), (T, -1080)]))
        d.update(tail(rig, root, y, None, fwd(t), twang(t, .3, 6, 5) + twang(t, 4.0, 5), roll=tilt(t))); d.update(pos=root[0], rot=root[1]); return d
    ts = motion.grid(T, (.2, 1.6), (3.3, 4.6), .95); A, _ = bake(rig, "stagger", T, ts, body, guard="trunk", weakSpotOpen=[1.35, 3.55], events=ev((0, "Hit"), (1.35, "WeakSpotOpen"), (3.55, "WeakSpotClosing"), (3.95, "Clang"), (T, "Recovered"))); return A


# ------------------------------------------------------------------ death: it wobbles like a dropped coin and falls on its left end; then the cross bar tears out at the top and the whole comb crashes flat behind it
def wheels_down(rig, pose, root, yaw):
    """Comb that stands on both small wheels wherever its hitch is.  -> its rotation in the world"""
    RB = rig.solve(pose, root)["CrossBar"][:3, :3]; local = lambda q: dict(pose, Comb=tuple(to_euler(RB.T @ euler((q[0], yaw, q[1])))))
    def gap(q): W = rig.solve(local(q), root); return np.array([motion._low(rig, W, [n]) for n in CASTER])
    q = np.zeros(2)
    for _ in range(9):
        g = gap(q)
        if np.abs(g).max() < 1e-3: break
        J = np.stack([(gap(q + d) - g) / .5 for d in np.eye(2) * .5], 1); q = q + np.clip(np.linalg.solve(J, -g), -12, 12)
    return euler((q[0], yaw, q[1])), local(q)["Comb"]


def death(rig, T=7.8, gives=3.05, snap=4.36, crash=4.98):
    tilt = lambda t: ang(t, [(0, 0), (.35, 2, "in"), (.75, 0, "in"), (1.15, 8.5), (1.6, 0, "in"), (2.15, -13), (2.65, -9), (gives, -14, "in"), (4.05, -83), (4.28, -78.5), (4.52, -82.6), (4.7, -81.5), (4.85, -82.6), (T, -82.6)])
    torn = lambda t: ang(t, [(0, 0), (snap, 0), (crash, 1, "in"), (crash + .15, .94), (crash + .30, 1, "in"), (crash + .40, .985), (crash + .5, 1, "in"), (T, 1)])
    DRAG, END = 37.0, 25.0                                                                   # the drum pulls the comb round behind it, so its wheels lag and hardly slide, and the comb comes to lie askew where it shows from the front too
    def body(t):
        a = tilt(t); rp, rot = rocked(a); k = float(ease(-a, 14, 80)); y = -29.5 * k - 3 * bumpy(t); u = torn(t)
        d = drive(0, 0, crank=ang(t, [(0, 0), (.4, -12), (.8, 9), (1.25, -10), (1.65, 8), (2.2, -14), (2.65, 6), (gives, -8), (4.05, -30), (4.4, 52), (4.75, 38), (5.05, 45), (T, 45)]), gov=ang(t, [(0, 0), (1.6, -1300), (3.4, -2340), (4.0, -2430), (T, -2430)]))
        d["Crank"] = (d["Crank"][0], 0, ang(t, [(0, 0), (4.02, 0), (4.40, 27, "in"), (4.55, 23), (4.70, 27, "in"), (T, 27)]))      # its axle bends and the arm drops over the edge of the drum
        d["Yoke"] = (y, 0, 0); lo = low(rig, d, (rp, rot), ["Body", "Drum", "Yoke", "Governor"]); rp = rp - [0, min(lo, 0) if a < -20 else 0, 0]; root = (rp, rot); yaw = DRAG * k + (END - DRAG) * u
        if u > 0:                                                                            # the bar turns about its left end until its right end lies on the floor
            RY = rig.solve(d, root)["Yoke"]; h = float((RY @ np.append(PR, 1))[1]); s = min(max((h - .36) / 6.35, 0), .3); b0 = RY[:3, 0]; c = math.sqrt(1 - s * s); b1 = np.array([c * math.cos(math.radians(END)), -s, -c * math.sin(math.radians(END))]); n = np.cross(b0, b1); full = math.degrees(math.atan2(np.linalg.norm(n), b0 @ b1))
            d["CombPin"] = tuple(to_euler(RY[:3, :3].T @ axis_rot(n / np.linalg.norm(n), full * u) @ RY[:3, :3]))
        RQ, d["Comb"] = wheels_down(rig, d, root, yaw); f = twang(t, 4.05, 6) + twang(t, .75, 4) + twang(t, crash, 9)
        roll = deg((ang(t, [(0, 0), (gives, 0), (4.05, 1.3), (snap, 1.2), (crash, 2.6), (T, 2.6)])) / RC); d.update(LeftCaster=(roll, 0, 0), RightCaster=(roll * .8, 0, 0)); drop = float(ease(t, crash - .12, crash + .10))
        for j, x in zip(("LowTeeth", "MidTeeth", "HighTeeth"), f):                           # the three spring plates have lost their tension and sag to the floor
            if drop > 0:
                p, q = 0.0, 30.0
                for _ in range(12):
                    m = (p + q) / 2
                    if low(rig, {**d, j: (m, 0, 0)}, root, ["Weapon_" + j]) > 0: p = m
                    else: q = m
                x = min(p, p * drop + x)
            d[j] = (x, 0, 0)
        d.update(pos=rp, rot=rot); return d
    ts = motion.grid(T, (.2, 1.7), (gives, 4.9), 4.05, (snap, 4.64), (4.64, crash), (4.80, crash - .02), (crash, crash + .6)); A, _ = bake(rig, "death", T, ts, body, guard="trunk", holds=True, legsGiveWay=gives, events=ev((0, "Hit"), (.75, "Clang"), (1.6, "Clang"), (gives, "LegsGiveWay"), (4.05, "BodyDown"), (snap, "BarSnaps"), (crash, "CombDown"), (crash + .55, "FadeGlow"), (T, "End"))); return A


def bumpy(t): return sum(motion.bump(t, a, a + .5) for a in (.35, 1.15, 2.1))


CLIPS = dict(walk=walk, slam=slam, sweep=None, steamroll=steamroll, stagger=stagger, death=death)
