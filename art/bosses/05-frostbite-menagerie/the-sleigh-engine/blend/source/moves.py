"""Clips of The Sleigh Engine.  Roblox axes: -z forward, +y up, +x its right.  The runners are the feet; the blade is always placed by the height of its lowest point and by its tilt, and the boom is worked out from that."""
import numpy as np
import motion
from motion import curve as key, ease, bump, bake, mark_hit, solve_leg, _low
from rig import euler, to_euler

V = lambda *a: np.array(a, float)
K = lambda t, k: float(key(t, k)[0])


def _plant(rig, pose, root, feet, t):
    """The kit's _plant, with one more value from feet(): a sideways roll, so that a runner can tip over on to its side."""
    W = rig.solve(pose, root); miss = 0.0
    for l in rig.legs:
        off, pitch, yaw, sw, roll = (*feet(l, t), 0, 0, 0)[:5]; R = euler((0, yaw, 0)) @ euler((0, 0, roll)) @ euler((pitch, 0, 0)); A = V(*rig.j[l["foot"]]["pos"]); goal = A + off; h = getattr(rig, "hull", {}).get(rig.j[l["foot"]]["part"])
        if h is not None: goal[1] += max(0.0, -.03 - (((h - A) @ R.T)[:, 1].min() + goal[1]))
        a, m = solve_leg(rig, l, W[rig.j[rig.j[l["up"]]["parent"]]["part"]], goal, R, None, sw); pose.update(a); miss = max(miss, m)
    return miss


motion._plant = _plant


def boom(rig, pos, rot, low, tilt, yaw=0.0):
    """Angles of Boom and Blade that put the lowest point of the blade `low` studs above the floor and lean the blade back by `tilt` degrees (negative: forwards, -87 lies on its face)."""
    if not getattr(rig, "hull", None): return dict(Boom=V(0, yaw, 0), Blade=V(0, 0, 0))
    root = (V(*pos), V(*rot)); a, b = -30.0, 82.0; p = lambda x: dict(Boom=V(x, yaw, 0), Blade=V(tilt - rot[0] - x, 0, 0)); f = lambda x: _low(rig, rig.solve(p(x), root), ["Blade"])
    if f(a) >= low: return p(a)
    if f(b) <= low: return p(b)
    for _ in range(16):
        m = (a + b) / 2
        if f(m) < low: a = m
        else: b = m
    return p((a + b) / 2)


def raise_(rig, l, p):
    """How far the mounting of a runner has to go up when its nose is lifted by p degrees, so that its tail only just stays on the floor."""
    A = V(*rig.j[l["foot"]]["pos"]); h = getattr(rig, "hull", {}).get(rig.j[l["foot"]]["part"])
    return 0.0 if h is None else max(0.0, -float(((h - A) @ euler((p, 0, 0)).T)[:, 1].min()) - A[1])


def report(name, miss):
    if miss > .02: print("   note: %s: a runner is %.2f studs out of reach" % (name, miss))


def walk(rig):
    """Like a very heavy skier: it leans over one runner, heaves the other one up nose first, shoves it forward and slaps it down; the whole machine jolts."""
    T, duty, sp = 4.6, .62, 1.22; sw = sp * duty * T; thud = lambda u, at, w: np.exp(-((((u - at + .5) % 1) - .5) / w) ** 2); ph = {l["name"]: l["phase"] for l in rig.legs}

    def body(t):
        u = t / T; a = 2 * np.pi; lean = np.cos(a * (u - .31)); lean = np.sign(lean) * abs(lean) ** .7; hit = thud(u, .015, .045) + thud(u, .515, .045); heave = thud(u, .30, .12) + thud(u, .80, .12); pos = V(-.55 * lean, .10 + .20 * heave - .20 * hit, -.20 * np.sin(2 * a * (u - .12))); rot = V(2.6 * heave - 2.4 * hit, -3.2 * np.cos(a * u), 3.6 * lean)
        after = thud(u, .06, .05) + thud(u, .56, .05); return dict(pos=pos, rot=rot, **boom(rig, pos, rot, .42 + .30 * heave - .12 * hit, 2.0 * heave - 3.0 * after, 2.4 * np.cos(a * (u - .04))),
                    Stack=(1.2 * heave - 2.2 * after, 0, -2.2 * np.cos(a * (u - .36))), Sled=(-2.0 * heave + 3.2 * after, 3.5 * np.cos(a * (u - .10)), -1.6 * np.cos(a * (u - .38))), Flywheel=(-720 * u, 0, 0))

    def feet(l, t):
        u = (t / T - l["phase"]) % 1; z0 = -sw / 2 + .10
        if u < duty: return V(0, 0, z0 + sw * u / duty), 0
        w = (u - duty) / (1 - duty); p = 12.5 * ease(w, .02, .40) * (1 - ease(w, .74, 1.0) ** 1.4); return V(l["side"] * .10 * np.sin(np.pi * w), raise_(rig, l, p) + .30 * np.sin(np.pi * np.clip(w * 1.02, 0, 1)) ** .8, z0 + sw * (1 - ease(w, .16, .80))), p
    A, miss = bake(rig, "walk", T, np.linspace(0, T, 57), body, feet, True, groundSpeed=round(sp, 3), stridePerCycle=round(sp * T, 3), events=[dict(t=round(ph[l["name"]] * T, 3), name="RunnerDown", part=l["part"]) for l in rig.legs]); report("walk", miss); return A


still = lambda l, t: (V(0, 0, 0), 0)


def fall(rig):
    """The wall comes down: it rears back on its runners with the blade held high, the furnace bare beneath it, then throws the whole blade flat on its face."""
    up, hit, T = 3.0, 3.52, 7.8; W = [(0, 0), (.6, -2.5), (2.2, 11), (up, 13), (hit, -6, "in"), (hit + .2, -3.5), (hit + .45, -5), (5.0, -5), (5.7, 2), (6.7, 3), (7.1, -1), (T, 0)]; P = [(0, (0, .1, 0)), (.6, (0, -.35, -.35)), (2.2, (0, .55, .85)), (up, (0, .6, .95)), (hit, (0, -.55, -1.0), "in"), (hit + .2, (0, -.3, -.95)), (5.0, (0, -.45, -.85)), (5.7, (0, .2, .1)), (6.7, (0, .2, .35)), (7.1, (0, -.05, .1)), (T, (0, .1, 0))]
    low = [(0, .42), (.6, .06), (2.2, 4.7), (up, 5.1), (hit, 0, "in"), (5.0, 0), (5.9, .1), (6.7, 1.0), (7.1, .30, "in"), (T, .42)]; tilt = [(0, 0), (.6, -5), (2.2, 17), (up, 22), (hit, -87, "in"), (hit + .14, -84.5), (hit + .28, -87), (5.0, -87), (6.7, 6), (7.1, -2), (T, 0)]

    def body(t):
        shake = 1.0 * np.sin(38 * t) * bump(t, 2.1, up + .05); pos, rot = key(t, P), V(K(t, W), 0, .5 * shake); after = np.exp(-max(t - hit, 0) * 3.2) * np.sin(15 * max(t - hit, 0)) * (t > hit); rot[2] += 1.6 * after
        return dict(pos=pos, rot=rot, **boom(rig, pos, rot, K(t, low), K(t, tilt) + .6 * shake), Stack=(K(t, [(0, 0), (.6, 2), (2.2, -4), (up, -5), (hit, 7, "in"), (hit + .4, -2), (5, 0), (T, 0)]) + 3 * after, 0, 1.2 * shake), Sled=(K(t, [(0, 0), (.6, 3), (2.2, -8), (up, -9), (hit, 10, "in"), (hit + .5, -2), (5, 1), (6.7, -3), (T, 0)]) - 3 * after, 0, 0), Flywheel=(-1440 * K(t, [(0, 0), (up, .6), (hit, .8), (T, 1)]), 0, 0))
    A, miss = bake(rig, "slam", T, motion.grid(T, (up - .1, hit + .3), (hit, hit + .9), (5.0, 7.1), hit, n=52), body, still, windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .05, 3), round(hit + .12, 3)], weakSpotOpen=[1.4, 6.1], events=[dict(t=.6, name="Strain"), dict(t=1.4, name="WeakSpotOpen"), dict(t=up, name="Falls"), dict(t=hit, name="BladeDown"), dict(t=5.0, name="HaulsUp"), dict(t=6.1, name="WeakSpotClosed"), dict(t=T, name="Recovered")])
    report("slam", miss); mark_hit(rig, A, hit, ["Blade"])
    if getattr(rig, "hull", None): q = motion._strikes(rig, A, hit, ["Blade"]); a, b = q.min(0), q.max(0); m = (a + b) / 2; A.update(hitPoint=[round(float(m[0]), 2), A["hitPoint"][1], round(float(m[2]), 2)], hitRadius=round(float(np.percentile(np.hypot(q[:, 0] - m[0], q[:, 2] - m[2]), 80)) + motion.HALF_PLAYER, 2))      # the whole blade lands flat, so the circle belongs under its middle, not under its lowest edge
    return A


def scythe(rig):
    """Swings the blade far out to its right, scraping the ground, and shovels everything in front of it across to the left."""
    up, hit, end, T = 2.1, 2.55, 3.0, 6.2

    def body(t):
        after = np.exp(-max(t - end, 0) * 3) * np.sin(13 * max(t - end, 0)) * (t > end); pos = key(t, [(0, (0, .1, 0)), (1.6, (-.75, -.05, .35)), (up, (-.85, -.1, .45)), (end, (.75, -.25, -.4), "in"), (4.0, (.6, -.2, -.25)), (5.4, (0, .1, 0)), (T, (0, .1, 0))]); rot = V(K(t, [(0, 0), (1.6, 3), (up, 4), (end, -2, "in"), (4, -1.5), (5.4, 0), (T, 0)]), K(t, [(0, 0), (.4, 1.5), (1.6, -12), (up, -14), (end, 15, "in"), (4.0, 13), (5.4, 0), (T, 0)]), K(t, [(0, 0), (1.6, 4), (up, 5), (end, -5, "in"), (4.0, -3), (5.4, 0), (T, 0)]) + 1.2 * after)
        b = boom(rig, pos, rot, K(t, [(0, .42), (.8, .9), (1.6, 1.3), (up, 1.1), (hit, .22), (end, .22), (4.0, .22), (5.0, .7), (T, .42)]), K(t, [(0, 0), (1.6, 7), (up, 9), (hit, -8), (end, -12), (4.0, -4), (5.4, 0), (T, 0)]), K(t, [(0, 0), (.4, 3), (1.6, -21), (up, -24), (end, 25, "in"), (4.0, 22), (5.4, 0), (T, 0)]) + 1.5 * after)
        return dict(pos=pos, rot=rot, **b, Stack=(0, 0, K(t, [(0, 0), (1.6, -3), (up, -3), (end, 7, "in"), (3.5, -3), (4.2, 1), (T, 0)])), Sled=(0, K(t, [(0, 0), (1.6, 9), (up, 10), (end, -13, "in"), (3.6, -5), (5.4, 0), (T, 0)]), 0), Flywheel=(-1440 * K(t, [(0, 0), (up, .5), (end, .75), (T, 1)]), 0, 0))
    A, miss = bake(rig, "sweep", T, motion.grid(T, (up - .1, end + .1), hit, n=48), body, still, windUpEnds=up, hitTime=hit, hitWindow=[round(up + .12, 3), round(end, 3)], events=[dict(t=.4, name="SwingsOut"), dict(t=up, name="Swing"), dict(t=hit, name="Hit"), dict(t=end, name="SwingEnds"), dict(t=T, name="Recovered")])
    report("sweep", miss); return mark_hit(rig, A, hit, ["Blade"], path=True)


def stamp(rig):
    """Leans right over on its left runner, lifts the other one high with its scroll in the air, and slaps the whole length of it down."""
    up, hit, T = 2.6, 3.02, 6.4

    def body(t):
        after = np.exp(-max(t - hit, 0) * 3) * np.sin(14 * max(t - hit, 0)) * (t > hit); pos = key(t, [(0, (0, .1, 0)), (.5, (.25, -.2, .1)), (1.8, (-1.0, .15, .2)), (up, (-1.1, .25, .25)), (hit, (.35, -.45, -.35), "in"), (hit + .25, (.25, -.2, -.3)), (3.9, (.1, -.2, -.2)), (4.5, (-.6, .1, 0)), (5.4, (0, .1, 0)), (T, (0, .1, 0))]); rot = V(K(t, [(0, 0), (1.8, 4), (up, 5), (hit, -3, "in"), (3.9, -2), (T, 0)]) + after, K(t, [(0, 0), (1.8, 7), (up, 8), (hit, 2, "in"), (3.9, 3), (5.4, 0), (T, 0)]), K(t, [(0, 0), (.5, -2), (1.8, 9), (up, 10), (hit, -4, "in"), (hit + .3, -1), (3.9, -1.5), (4.5, 4), (5.4, 0), (T, 0)]) + 1.5 * after)
        return dict(pos=pos, rot=rot, **boom(rig, pos, rot, K(t, [(0, .42), (1.8, .5), (up, .6), (hit, .15), (3.9, .2), (T, .42)]), K(t, [(0, 0), (1.8, -7), (up, -8), (hit, -7), (3.9, -5), (T, 0)]), K(t, [(0, 0), (1.8, 7), (up, 8), (hit, 9), (3.9, 7), (5.4, 0), (T, 0)])), Stack=(0, 0, K(t, [(0, 0), (1.8, -4), (up, -5), (hit, 6, "in"), (3.5, -2), (T, 0)]) - 2 * after), Sled=(3 * after, K(t, [(0, 0), (1.8, -6), (up, -7), (hit, 3), (T, 0)]), 0), Flywheel=(-1440 * t / T, 0, 0))

    def feet(l, t):
        if l["side"] < 0: return V(0, 0, 0), 0
        p = K(t, [(0, 0), (.5, 0), (1.8, 21), (up, 23), (hit, 0, "in"), (3.9, 0), (4.4, 7), (4.75, 7), (5.2, 0), (T, 0)]); o = key(t, [(0, (0, 0, 0)), (.5, (0, 0, 0)), (.75, (.01, .16, 0)), (1.8, (.35, .85, -1.7)), (up, (.45, 1.05, -1.9)), (hit, (.55, 0, -1.7), "in"), (3.95, (.55, 0, -1.7)), (4.15, (.53, .16, -1.66)), (4.6, (.25, .35, -.8)), (5.0, (.02, .12, -.03)), (5.2, (0, 0, 0)), (T, (0, 0, 0))]); return o + V(0, raise_(rig, l, p), 0), p
    A, miss = bake(rig, "stomp", T, motion.grid(T, (up - .1, hit + .2), (3.9, 5.2), hit, n=50), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .05, 3), round(hit + .12, 3)], events=[dict(t=.5, name="LeansOver"), dict(t=up, name="RunnerFalls"), dict(t=hit, name="RunnerDown"), dict(t=5.2, name="RunnerDown"), dict(t=T, name="Recovered")])
    report("stomp", miss); mark_hit(rig, A, hit, ["RightRunner"]); return A


def stagger(rig):
    """A hard knock: the blade is thrown up and the furnace lies bare; it rocks from runner to runner and the smoke stack rattles until the blade drops shut."""
    T, o0, o1 = 4.8, .45, 3.1

    def body(t):
        rock = np.exp(-t * .55) * np.sin(6.3 * t) * ease(t, 0, .25) * (1 - ease(t, 3.4, 4.2)); jolt = np.exp(-max(t - 3.45, 0) * 4) * np.sin(16 * max(t - 3.45, 0)) * (t > 3.45); pos = key(t, [(0, (0, .1, 0)), (.25, (.2, .3, 1.0)), (.8, (-.25, -.1, .9)), (1.5, (.2, 0, .7)), (2.9, (0, .05, .5)), (3.45, (0, -.3, -.2), "in"), (T, (0, .1, 0))]) + V(-.35 * rock, 0, 0); rot = V(K(t, [(0, 0), (.25, 9), (.8, 4), (1.4, 7), (2.1, 4), (2.9, 5), (3.45, -4, "in"), (3.8, 0), (T, 0)]), 3 * rock, 6.5 * rock + 1.5 * jolt)
        return dict(pos=pos, rot=rot, **boom(rig, pos, rot, K(t, [(0, .42), (.42, 4.6, "out"), (.9, 3.6), (1.5, 4.2), (2.9, 3.6), (3.45, 0, "in"), (3.8, .5), (T, .42)]), K(t, [(0, 0), (.42, 26, "out"), (.95, 8), (1.5, 17), (2.2, 9), (2.9, 11), (3.45, -5, "in"), (3.8, 1), (T, 0)]), 5 * rock), Stack=(K(t, [(0, 0), (.25, -9), (.6, 7), (1.0, -5), (1.5, 3), (T, 0)]) + 3 * jolt, 0, -9 * rock), Sled=(K(t, [(0, 0), (.25, -9), (.7, 8), (1.2, -3), (2, 0), (3.45, 6, "in"), (3.9, -2), (T, 0)]), -6 * rock, 0), Flywheel=(-720 * K(t, [(0, 0), (.5, .15), (2.5, .35), (T, 1)]), 0, 0))
    A, miss = bake(rig, "stagger", T, motion.grid(T, (0, .8), (2.9, 3.8), n=44), body, still, weakSpotOpen=[o0, o1], events=[dict(t=0.0, name="Hit"), dict(t=o0, name="WeakSpotOpen"), dict(t=o1, name="WeakSpotClosed"), dict(t=3.45, name="BladeDrops"), dict(t=T, name="Recovered")]); report("stagger", miss); return A


def death(rig):
    """The furnace chokes.  It heaves twice, the runners splay, the body drops on to its belly between them, the chimney snaps over, and last of all the blade topples on to its face."""
    give, down_, slap, T = 2.5, 3.15, 3.95, 6.2; roll = dict(Right=(-25, give, give + .75), Left=(13, give + .12, give + .9)); belly = ["Chassis", "Sled"]
    pose_ = lambda t: dict(Stack=V(K(t, [(0, 0), (.3, -5), (.8, 3), (give, 0), (down_, 6, "in"), (3.6, 10), (T, 10)]), 0, K(t, [(0, 0), (.4, 4), (1.4, -4), (down_ - .1, -3), (3.62, -34, "in"), (3.8, -31), (4.0, -33), (T, -33)])), Sled=V(K(t, [(0, 0), (.3, -5), (1.3, 3), (give, -2), (down_, 6, "in"), (3.4, -3), (3.7, -1.5), (T, -1.5)]), K(t, [(0, 0), (give, 0), (3.4, 6), (T, 6)]), 0))
    fin = {}

    def body(t):
        shudder = np.sin(34 * t) * (.8 * bump(t, .9, 2.4)); g = K(t, [(give, 0), (down_, 1, "in")]); after = np.exp(-max(t - slap, 0) * 4) * np.sin(15 * max(t - slap, 0)) * (t > slap); rot = V(K(t, [(0, 0), (.3, 7), (.9, -2), (1.5, 5), (2.1, -3), (give, -3), (down_, -4, "in"), (3.4, -2), (T, -2)]), K(t, [(0, 0), (1.5, 3), (give, 0), (down_, -4), (T, -4)]), K(t, [(0, 0), (.4, 4), (1.5, -4), (give, -1), (down_, -7, "in"), (3.4, -5), (T, -5)]) + .7 * shudder + 1.0 * after); pos = key(t, [(0, (0, .1, 0)), (.3, (0, .3, .5)), (.9, (0, -.2, .1)), (1.5, (0, .35, .1)), (2.1, (0, -.3, -.2)), (give, (0, -.35, -.2)), (T, (0, -.35, -.2))]); q = pose_(t)
        if g > 0 and getattr(rig, "hull", None): lo = _low(rig, rig.solve(q, (pos * V(1, 0, 1), rot)), belly); pos = V(pos[0], pos[1] * (1 - g) + (-lo - .04) * g, pos[2])
        b = boom(rig, pos, rot, K(t, [(0, .42), (.3, 2.6, "out"), (.9, .2), (1.5, 2.0), (2.1, .1), (give, .1), (down_, 0), (T, 0)]), K(t, [(0, 0), (.3, 14, "out"), (.9, -3), (1.5, 9), (2.1, -4), (give, -5), (down_ + .15, -14), (slap, -87, "in"), (slap + .15, -84), (slap + .3, -87), (T, -87)]))
        return dict(pos=pos, rot=rot, **b, **q, Flywheel=(-1080 * K(t, [(0, 0), (1.5, .55), (3.2, .95, "out"), (4.4, 1, "out"), (T, 1)]), 0, 0))

    def feet(l, t):
        r, a, b = roll[l["name"]]; r = r * K(t, [(a, 0), (b, 1, "in"), (b + .15, .94), (b + .3, 1)]); A = V(*rig.j[l["foot"]]["pos"]); edge = V(l["side"] * 4.2, 0, A[2]); return edge + euler((0, 0, r)) @ (A - edge) - A, 0, 0, 0, r
    A, miss = bake(rig, "death", T, motion.grid(T, (0, .9), (give, 4.4), n=54), body, feet, guard="trunk", holds=True, legsGiveWay=give, events=[dict(t=0.0, name="Hit"), dict(t=give, name="RunnersGiveWay"), dict(t=down_, name="BodyDown"), dict(t=3.62, name="StackSnaps"), dict(t=slap, name="BladeDown"), dict(t=4.3, name="FadeGlow"), dict(t=T, name="End")]); report("death", miss); return A
