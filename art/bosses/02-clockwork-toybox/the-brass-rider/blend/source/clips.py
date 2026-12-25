"""Clips of The Brass Rider.  Horse and rider move as one clockwork: the horse rises and falls as if it were still on its pole, the rider turns in ratchet steps.
The rest pose is the carrying pose (elbows bent, lance level), so all arm angles are relative to that."""
from kit import *
import motion

sn, cs, pi = np.sin, np.cos, np.pi
TAIL = -22                       # the tail is carried high in every clip, so that its tip never hangs into view between the hind legs


def stairs(u, n, soft=.35):
    """0..1 climbed in n clockwork ticks."""
    q = np.clip(u, 0, 1) * n; f = np.floor(q); return float((f + ease(q - f, 0, soft)) / n)


def seat(rig, th, drop=0.0, fwd=0.0, end="Hind", yaw=0.0, roll=0.0, side=0.0):
    """Root position that keeps one pair of hips over its hooves while the body pitches by th degrees.  drop, fwd: how far those hips sink and move ahead."""
    J = np.array(rig.j["Root"]["pos"], float); H_ = np.mean([rig.j[l["up"]]["pos"] for l in rig.legs if end in l["name"]], 0); return H_ + [side, -drop, -fwd] - (J + euler((th, yaw, roll)) @ (H_ - J))


def carried(rig, leg, root, loc):
    """Ankle offset (world, from rest) of a leg that is held at `loc` (offset in the body's own frame) while the body is at root."""
    a = np.array(rig.j[leg["foot"]]["pos"], float); J = rig.j["Root"]["pos"]; W = mat(np.eye(3), root[0]) @ about(euler(root[1]), J); return (W @ np.append(a + loc, 1))[:3] - a


def report(name, miss):
    if miss > .02: print("   note: %s: a leg falls %.2f studs short" % (name, miss))


def walk(rig):
    T, sw, duty = 2.9, 2.5, .66
    def make(sink, rc):
        s = sw * rc
        def body(t):
            a = 2 * pi * t / T; tick = stairs((t / T * 2) % 1, 5); look = 15 * (1 - 2 * tick) if (t / T * 2) % 2 < 1 else -15 * (1 - 2 * tick)
            return dict(pos=(.13 * sn(a + .2), -.42 - sink + .17 * cs(2 * (a - .5)), 0), rot=(2.6 * sn(2 * a), 2 * cs(a - .4), -2.4 * sn(a + .2)), Spine=(1.6 * sn(2 * a + 1.2), -3.5 * cs(a - .4), 2.0 * sn(a + .2)), Neck=(4 * sn(2 * a - .8), -2 * cs(a), 1.2 * sn(a)), Head=(-3 + 5 * sn(2 * a - 1.6), 0, 2 * sn(a - .5)), Jaw=(-5 - 6 * (1 + sn(2 * a - 1.9)), 0, 0), Tail=(TAIL + 3 * sn(2 * a), 8 * sn(a - 1), 0),
                        Waist=(-7 + 3.2 * sn(2 * a + 2.6), 5 * cs(a - .4), 3.6 * sn(a - .3)), RiderHead=(-4 + 2.5 * sn(2 * a + 1.8), look, 0), ArmR=(3 * sn(2 * a + 2), 0, 2), ElbowR=(4 + 3.5 * sn(2 * a + 1.4), 0, 0), WristR=(-2 - 2.5 * sn(2 * a + 1), 0, 0), ArmL=(-4 - 4 * sn(2 * a + 2), 0, 5), ElbowL=(5 * sn(2 * a + 1), 0, 0))
        def feet(l, t):
            front = "Front" in l["name"]; o, p = motion._step(rig, l, t, T, s, duty, 1.30 if front else .62, 20, .15 if front else -.10); u = (t / T - l["phase"]) % 1
            if front and u > duty: w = (u - duty) / (1 - duty); o = o + [0, 0, -.35 * sn(pi * w) ** 2]; p = p - 26 * sn(pi * w) ** 2                 # a parade step: the hoof is drawn up under the knee
            return o, p
        return bake(rig, "walk", T, np.linspace(0, T, 49), body, feet, True, groundSpeed=round(s / (duty * T), 3), stridePerCycle=round(s / duty, 3), dutyFactor=duty, events=motion._steps(rig, T, "HoofDown"))
    return motion.fit(make, rig, "walk")


def lance(rig):
    """Skewer: sinks back on the haunches with the lance drawn in, then the whole toy lunges and drives the point down in front of the horse's nose."""
    up, hit, rel, T = 1.95, 2.28, 2.95, 4.9
    def feet(l, t):
        if "Front" not in l["name"]: return motion.roll(rig, l, (0, 0, 0), float(key(t, [(0, 0), (up, 0), (hit, 24), (rel, 22), (4.0, 0)])[0]))
        d = 0.0 if l["side"] > 0 else .09; go = float(key(t, [(up + d * .5, 0), (hit - .03 + d, 1), (3.35 + d * 3, 1), (3.95 + d * 3, 0)])[0]); y = .95 * bump(t, up + d * .5, hit - .03 + d) + .55 * bump(t, 3.35 + d * 3, 3.95 + d * 3); paw = .55 * bump(t, .55, 1.0) + .55 * bump(t, 1.05, 1.5) if l["side"] < 0 else 0        # scrapes the ground before it goes
        return np.array([0, y + paw, -1.75 * go + .55 * paw]), 16 * bump(t, up, hit) - 26 * paw
    def body(t):
        th = [(0, 0), (.9, 3), (up, 5), (hit, -5, "in"), (rel, -4), (T, 0)]
        q = tracks(t, rot=th, pos=[(0, (0, -.45, 0)), (.9, (0, -.95, .75)), (up, (0, -1.15, 1.05)), (hit, (0, -.75, -1.55), "in"), (rel, (0, -.80, -1.45)), (T, (0, -.45, 0))], Spine=[(0, 0), (up, 4), (hit, -5, "in"), (T, 0)],
                   Neck=[(0, 0), (.9, (10, 4, 0)), (up, (15, 8, 0)), (hit, (-9, 12, 0), "in"), (rel, (-7, 12, 0)), (T, 0)], Head=[(0, -3), (up, 12), (hit, -4, "in"), (T, -3)], Jaw=[(0, -5), (up - .3, -14), (up, -32), (hit, -24), (rel, -8), (T, -5)],
                   Waist=[(0, -7), (.9, (4, -20, 0)), (up, (8, -34, 0)), (hit, (-27, 20, 0), "in"), (rel, (-26, 19, 0)), (T, -7)], RiderHead=[(0, -4), (.9, (-6, 20, 0)), (up, (-10, 32, 0)), (hit, (14, -16, 0), "in"), (rel, (12, -14, 0)), (T, -4)],
                   ArmR=[(0, 0), (.9, (-24, 0, 12)), (up, (-36, 0, 16)), (hit, (58, 0, 4), "in"), (rel, (56, 0, 4)), (T, 0)], ElbowR=[(0, 4), (.9, 26), (up, 34), (hit, (-40, 0, 0), "in"), (rel, (-39, 0, 0)), (T, 4)], WristR=[(0, -2), (up, (-6, 18, 0)), (hit, (-5, -10, 0), "in"), (rel, (-5, -10, 0)), (T, -2)],
                   ArmL=[(0, (0, 0, 4)), (up, (10, -14, 30)), (hit, (-22, 0, 24)), (T, (0, 0, 4))], ElbowL=[(0, 0), (up, 12), (hit, 0), (T, 0)], Tail=[(0, TAIL), (.9, -32), (up, -40), (hit, -20), (T, TAIL)])
        shake = ease(t, .9, 1.2) * (1 - ease(t, up - .1, up)) * sn(t * 40); q["RiderHead"] = q["RiderHead"] + [0, 1.6 * shake, 0]; q["Jaw"] = q["Jaw"] + [2.5 * shake, 0, 0]; return q
    A, miss = bake(rig, "lance", T, motion.grid(T, (up, hit + .12), hit), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[hit - .10, hit + .12], events=[dict(t=.55, name="PawGround"), dict(t=1.05, name="PawGround"), dict(t=up, name="Swing"), dict(t=hit, name="Stab"), dict(t=rel, name="Release"), dict(t=T, name="Recovered")])
    report("lance", miss); A = motion.mark_hit(rig, A, hit, ["RightHand"], radius=3.4); A["hitPoint"][2] = round(A["hitPoint"][2] + 1.5, 2); return A        # the whole outer half of the pole hurts, not only its tip


def trample(rig):
    """Rears up on the hind legs, hangs there in small clockwork ticks, then comes down with both front hooves."""
    up, top, hit, T = 1.55, 2.25, 2.62, 4.9
    def root(t):
        th = float(key(t, [(0, 0), (.55, -6), (up, 37), (top, 40), (hit, -5, "in"), (hit + .5, -2), (T, 0)])[0]); dr = float(key(t, [(0, .45), (.55, 1.15), (up, .62), (top, .55), (hit, .95, "in"), (hit + .5, .75), (T, .45)])[0]); f = float(key(t, [(0, 0), (.55, -.35), (up, .10), (top, .05), (hit, .55, "in"), (T, 0)])[0]); return seat(rig, th, dr, f), np.array([th, 0, 0])
    def body(t):
        p, r = root(t); tk = 3.5 * (stairs((t - up) / (top - up), 4) - (t - up) / (top - up)) if up < t < top else 0; r = r + [tk, 0, 0]; p = seat(rig, r[0], 0, 0) - seat(rig, r[0] - tk, 0, 0) + p
        q = tracks(t, Spine=[(0, 0), (.55, 4), (up, -9), (top, -10), (hit, 5, "in"), (T, 0)], Neck=[(0, 0), (.55, -8), (up, (-20, 13, 0)), (top, (-16, 15, 0)), (hit, -14, "in"), (hit + .4, -8), (T, 0)], Head=[(0, -3), (.55, -8), (up, (-4, 4, 0)), (top, (2, 6, 0)), (hit, -6, "in"), (T, -3)], Jaw=[(0, -5), (.6, -6), (up, -34), (top, -38), (hit, -6), (T, -5)],
                   Waist=[(0, -7), (.55, -14), (up, (-16, -16, -4)), (top, (-13, -20, -5)), (hit, (-30, 6, 0), "in"), (hit + .35, (-12, 0, 0)), (T, -7)], RiderHead=[(0, -4), (up, (-14, -12, 0)), (top, (-17, -14, 0)), (hit, 16, "in"), (hit + .4, -10), (T, -4)], ArmR=[(0, 0), (.55, (-10, 0, 6)), (up, (22, 0, 30)), (top, (24, 0, 34)), (hit, (28, 0, 14), "in"), (T, 0)], ElbowR=[(0, 4), (.55, 0), (up, 40), (top, 44), (hit, -10, "in"), (T, 4)], WristR=[(0, -2), (up, 8), (top, 10), (hit, 0, "in"), (T, -2)],
                   ArmL=[(0, (0, 0, 4)), (up, (30, 0, 22)), (top, (34, 0, 24)), (hit, (-6, 0, 18), "in"), (T, (0, 0, 4))], ElbowL=[(0, 0), (up, 34), (hit, 0), (T, 0)], Tail=[(0, TAIL), (.55, -14), (up, -70), (top, -66), (hit, -44), (hit + .55, -14), (T, TAIL)])
        q["pos"] = p; q["rot"] = r; return q
    def feet(l, t):
        if "Front" not in l["name"]: return motion.roll(rig, l, (0, 0, 0), float(key(t, [(0, 0), (hit - .12, 0), (hit, 10), (hit + .6, 0)])[0]))
        k = float(key(t, [(.50, 0), (up - .15, 1), (top + .05, 1), (hit, 0, "in")])[0]); s = 1 if l["side"] > 0 else -1; w = sn((t - .4) * 5.2) * s
        q = body(t); o = carried(rig, l, (q["pos"], q["rot"]), np.array([0, 1.55 + .42 * w + (.35 if s > 0 else -.10), -.95 - .55 * w])); return o * k + [0, .25 * sn(pi * k) * (t > up), 0], (-28 + float(q["rot"][0]) - 30 * w) * k
    A, miss = bake(rig, "trample", T, motion.grid(T, (up, top), (top, hit + .12), hit), body, feet, windUpEnds=top, hitTime=hit, hitWindow=[hit - .05, hit + .15], events=[dict(t=.6, name="RearUp"), dict(t=top, name="Swing"), dict(t=hit, name="Slam"), dict(t=T, name="Recovered")])
    report("trample", miss); return motion.mark_hit(rig, A, hit, ["LeftFrontPaw", "RightFrontPaw"], radius=3.6)


def stagger(rig):
    """Knocked on to its haunches with the breast lifted: the mainspring lies open while the rider lolls over the rump."""
    T, a, b = 5.0, 1.45, 3.5
    def body(t):
        br = 1.4 * sn(t * 7) * ease(t, a, a + .3) * (1 - ease(t, b - .3, b)); th = float(key(t, [(0, 0), (.20, 9), (.55, 4), (1.2, 13), (b, 12), (T, 0)])[0]) + .4 * br; dr = float(key(t, [(0, .45), (.20, .7), (.55, .95), (1.2, 1.95), (b, 1.85), (T, .45)])[0]); f = float(key(t, [(0, 0), (.2, -.35), (.55, -.45), (1.2, -.55), (b, -.5), (T, 0)])[0])
        q = tracks(t, Spine=[(0, 0), (.2, (-6, 5, 0)), (.55, (4, -5, 0)), (1.2, -4), (b, -4), (T, 0)], Neck=[(0, 0), (.18, 20), (.6, (4, -10, -5)), (1.2, (16, -22, -8)), (b, (13, -20, -8)), (T, 0)], Head=[(0, -3), (.18, 18), (.6, -10), (1.2, (14, 0, -14)), (b, (8, 0, -12)), (T, -3)], Jaw=[(0, -5), (.2, -40), (.7, -16), (1.3, -30), (b, -22), (T, -5)],
                   Waist=[(0, -7), (.2, (18, 10, 4)), (.55, (6, -8, -4)), (1.2, (31, -12, 12)), (b, (28, -10, 11)), (4.1, (-16, 0, 0)), (T, -7)], RiderHead=[(0, -4), (.15, -26), (.5, 22), (1.25, (28, 24, 16)), (b, (24, 20, 14)), (4.0, (-14, 0, 0)), (T, -4)], ArmR=[(0, 0), (.25, (24, 0, 40)), (1.2, (12, 0, 34)), (b, (10, 0, 32)), (T, 0)], ElbowR=[(0, 4), (.25, 24), (1.2, -22), (b, -20), (T, 4)], WristR=[(0, -2), (1.2, -10), (b, -10), (T, -2)],
                   ArmL=[(0, (0, 0, 4)), (.25, (30, 0, 44)), (1.2, (-22, 0, 46)), (b, (-20, 0, 44)), (T, (0, 0, 4))], ElbowL=[(0, 0), (.3, 20), (1.2, -26), (b, -24), (T, 0)], Tail=[(0, TAIL), (.3, -38), (1.2, -50), (b, -46), (T, TAIL)])
        yaw = float(key(t, [(0, 0), (.3, 5), (.8, -4), (1.3, 0)])[0]); q["pos"] = seat(rig, th, dr, f, yaw=yaw); q["rot"] = np.array([th, yaw, 0]); return q
    def feet(l, t):
        if "Front" not in l["name"]: return np.zeros(3), 0
        d = 0 if l["side"] > 0 else .22; g = float(key(t, [(.55 + d, 0), (.95 + d, 1), (3.7 + d, 1), (4.2 + d, 0)])[0]); return np.array([l["side"] * .25 * g, .6 * (bump(t, .55 + d, .95 + d) + bump(t, 3.7 + d, 4.2 + d)), .30 * g]), 0
    A, miss = bake(rig, "stagger", T, motion.grid(T, (0, 1.3), n=40), body, feet, weakSpotOpen=[a, b], events=[dict(t=0.0, name="Hit"), dict(t=a, name="WeakSpotOpen"), dict(t=b, name="WeakSpotClosing"), dict(t=T, name="Recovered")]); report("stagger", miss); return A


def death(rig):
    """The mainspring runs out: two slowing ticks, the legs fold outwards, the barrel drops on to the floor and the rider winds down over the horse's neck, his shield arm hanging straight down beside its shoulder."""
    T, f0, f1 = 5.2, 1.25, 2.25; g = lambda t: float(key(t, [(f0, 0), (f1, 1, "in")])[0])
    def body(t):
        q = tracks(t, pos=[(0, (0, -.42, 0)), (.4, (0, -.30, .10)), (1.1, (.12, -.60, 0)), (T, (0, -.5, 0))], rot=[(0, 0), (.35, 4), (.8, (0, 0, 3)), (f0, (2, 0, -3)), (f1, (-3, 0, 2), "in"), (2.7, (0, 0, 5)), (T, (0, 0, 5))], Spine=[(0, 0), (f0, 3), (f1, (3, 2, 2)), (T, (0, 5, 3))],
                   Neck=[(0, 0), (.35, 14), (f0, (4, 6, 0)), (f1 + .1, (-16, 14, 4), "in"), (3.0, (-60, 26, 6), "in"), (3.25, (-56, 26, 6)), (3.5, (-61, 27, 6)), (T, (-62, 27, 6))], Head=[(0, -3), (.35, 14), (f0, -6), (f1, 8), (3.0, (26, 6, 20)), (T, (28, 6, 24))], Jaw=[(0, -5), (.4, -36), (1.2, -10), (f1, -34), (3.0, -20), (T, -24)],
                   Waist=[(0, -7), (.35, (12, 8, 0)), (f0, (-4, -8, 3)), (f1, (6, 0, -6)), (2.75, (-14, 6, -8), "in"), (3.5, (-34, 20, -9)), (3.7, (-31, 20, -9)), (T, (-35, 21, -10))], RiderHead=[(0, -4), (.35, 18), (f0, (0, 24, 0)), (f1, 14), (3.3, (-28, 14, -16)), (T, (-32, 16, -20))],
                   ArmR=[(0, 0), (.4, (20, 0, 24)), (f1, (6, 0, 26)), (3.2, (-10, 0, 18)), (T, (-12, 0, 18))], ElbowR=[(0, 4), (.4, 18), (f1, 10), (3.2, -34), (T, -38)], WristR=[(0, -2), (f1, 4), (3.2, (12, -22, 0)), (T, (12, -24, 0))], ArmL=[(0, (0, 0, 4)), (.4, (30, 0, 30)), (f1, (10, 0, 34)), (3.15, (47, 0, -8), "in"), (3.5, (39, 0, -7)), (3.85, (45, 0, -10)), (T, (44, 0, -10))], ElbowL=[(0, 0), (.4, 24), (f1, 14), (3.15, -44, "in"), (3.55, -56), (3.9, -48), (T, -50)], Tail=[(0, TAIL), (.5, -38), (f1, -34), (T, -30)])
        k = 1 - ease(t, .9, 1.25); q["RiderHead"] = q["RiderHead"] + [0, 22 * (stairs(t / 1.1, 3) - t / 1.1) * k if t < 1.1 else 0, 0]; return q
    out = .8; best = None
    for turn in (44, 34, 24, 14):                                                    # the knees fall outwards as far as the joints allow
        A, m = bake(rig, "death", T, motion.grid(T, (f0, f1 + .15), (2.6, 3.4), n=34), body, motion._splay(rig, lambda t: out * g(t), lambda t: turn * g(t)), down=g, holds=True, legsGiveWay=f0, events=[dict(t=f1 - .1, name="ChestHitsGround"), dict(t=f1 + .1, name="BodyDown"), dict(t=3.4, name="FadeGlow"), dict(t=T, name="End")])
        over_ = sum(max(rig.j[j]["limits"][x][0] - min(q[i] for q in ks), max(q[i] for q in ks) - rig.j[j]["limits"][x][1], 0) for j, ks in A["joints"].items() for i, x in enumerate("xyz"))
        if best is None or over_ < best[0] - .5: best = (over_, A)
        if over_ < .05: break
    return best[1]


def make_clips(rig):
    return {"walk": walk, "slam": None, "sweep": None, "stomp": None, "bite": None, "lance": lance, "trample": trample, "stagger": stagger, "death": death}
