"""Clips of the Chandelier King: a slow procession with the sceptre upright, and a rear-up that brings the two front arms down like spears."""
from kit import *


F3 = lambda *a: np.array(a, float)


def reach(out=0, twist=0, fwd=0, side=1):
    """Upper-arm angles from: degrees lifted sideways, degrees twisted about its own length (minus = forearm turns outwards) and degrees swung forward."""
    return to_euler(euler((fwd, 0, 0)) @ euler((0, 0, side * out)) @ euler((0, side * twist, 0)))


CARRY = {"RightUpperArm": reach(18, 4, 46), "RightLowerArm": (50, 0, 0), "RightHand": (-4, 0, 27), "LeftUpperArm": reach(74, -80, 10, -1), "LeftLowerArm": (106, 0, 0), "LeftHand": (-14, 0, 0)}      # the left elbow is bent far enough for it to walk through a 12 stud gate


def court(name, t, T, pose):
    """Between blows: sceptre upright in front, left claw raised as if it were waiting to be kissed."""
    a = 2 * np.pi * t / T; w = dict(walk=1.0, slam=max(1 - ease(t, 0, .6), ease(t, T - .9, T)), sweep=max(1 - ease(t, 0, .6), ease(t, T - .9, T)), stagger=max(1 - ease(t, 0, .35), ease(t, T - .9, T)), death=1 - ease(t, 0, .4)).get(name)
    if w is None: return
    g = name == "walk"; sway = {"RightUpperArm": (4 * np.sin(a) * g, 0, 0), "RightLowerArm": (-3 * np.sin(a - .5) * g, 0, 0), "LeftUpperArm": (0, 0, -5 * np.sin(a) * g), "LeftLowerArm": (8 * np.sin(a - .7) * g, 0, 0), "LeftHand": (10 * np.sin(a - 1.3) * g, 0, 0)}
    fling = {"LeftUpperArm": reach(84, -74, -6, -1), "LeftLowerArm": (62, 0, 0), "LeftHand": (-26, 0, 0)} if name in ("slam", "sweep") else {}      # the free hand stays up behind it, like a duellist's
    for j, q in CARRY.items(): pose[j] = np.asarray(fling.get(j, pose.get(j, (0, 0, 0))), float) * (1 - w) + (np.asarray(q, float) + sway.get(j, 0)) * w
    if name == "slam": k = ease(t, .8, 1.7) * (1 - ease(t, 2.14, 2.41)); pose["Waist"] = np.asarray(pose.get("Waist", (0, 0, 0)), float) - F3(8 * k, 0, 0); pose["Neck"] = np.asarray(pose.get("Neck", (0, 0, 0)), float) - F3(4 * k, 0, 0); k2 = ease(t, .8, 1.7) * (1 - ease(t, 2.6, 3.1)); cap = lambda j, x: np.minimum(np.asarray(pose[j], float), (180 + (x - 180) * k2, 999, 999)); pose["RightUpperArm"] = cap("RightUpperArm", 112); pose["RightLowerArm"] = cap("RightLowerArm", 42); pose["RightHand"] = np.asarray(pose["RightHand"], float) * (1 - k) + F3(-38, 0, 26) * k      # the sceptre stays in sight over the shoulder
    if fling: pose["RightUpperArm"] = pose["RightUpperArm"] + F3(0, 0, 11 * (1 - w))


def rear(rig):
    """Sinks, heaves the front half up with both front arms curled high (the lamp underneath is open), hangs there, then drives them down in front of it."""
    up, hit, T = 2.15, 2.52, 5.0; front = ("Leg1", "Leg6"); y0 = -.10

    def make(sink, rc):
        def feet(l, t):
            if l["name"] not in front: return np.zeros(3), 0
            d = 0.0 if l["name"] == "Leg1" else .08; k = float(key(t, [(.55 + d, 0), (1.55 + d, 1), (up, 1.06), (hit, 0, "in")])[0]); f = float(key(t, [(.55 + d, 0), (1.55 + d, .55), (up, .75), (hit, 1, "in"), (3.45 + d, 1), (4.15 + d, 0)])[0]); back = bump(t, 3.45 + d, 4.15 + d)
            return np.array([-.25 * l["side"] * f, 3.5 * rc * k + .9 * back, -1.75 * rc * f]), -38 * k

        def body(t):
            y = y0 - sink; tr = .9 * np.sin(t * 19) * ease(t, 1.5, 1.7) * (1 - ease(t, up - .05, up)); q = tracks(t, pos=[(0, (0, y, 0)), (.6, (0, y - .55, .25)), (1.6, (0, y + .75 * rc, .95)), (up, (0, y + .85 * rc, 1.05)), (hit, (0, y - .75, -.55), "in"), (3.3, (0, y - .70, -.50)), (T, (0, y, 0))], rot=[(0, 0), (.6, -5), (1.6, 17 * rc), (up, 20 * rc), (hit, -9, "in"), (3.3, -8), (T, 0)],
                       Waist=[(0, -6), (.6, -14), (1.6, 6), (up, 9), (hit, -26, "in"), (3.3, -24), (T, -6)], Neck=[(0, 5), (.6, 12), (1.6, -8), (up, -12), (hit, 22, "in"), (3.3, 20), (T, 5)], Head=[(0, 2), (1.6, -6), (up, -10), (hit, 12, "in"), (T, 2)])
            q["rot"] = q["rot"] + [tr, 0, 0]; a = lambda r, w, h, s=1: [(0, CARRY[r]), (1.5, w), (up, w), (hit, h, "in"), (3.3, h), (T, CARRY[r])]
            q["RightUpperArm"] = motion.curve(t, a("RightUpperArm", tuple(reach(58, -14, 34)), tuple(reach(26, 10, 46)))); q["RightLowerArm"] = motion.curve(t, a("RightLowerArm", (58, 0, 0), (40, 0, 0))); q["RightHand"] = motion.curve(t, a("RightHand", (-24, 0, 30), (-10, 0, 0)))
            q["LeftUpperArm"] = motion.curve(t, a("LeftUpperArm", tuple(reach(88, -80, 0, -1)), tuple(reach(40, -20, -20, -1)))); q["LeftLowerArm"] = motion.curve(t, a("LeftLowerArm", (70, 0, 0), (30, 0, 0))); q["LeftHand"] = motion.curve(t, a("LeftHand", (-20, 0, 0), (20, 0, 0))); return q
        return bake(rig, "rear", T, motion.grid(T, (.5, 1.7), (up, hit + .12), (3.3, 4.3), hit, n=48), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[2.46, 2.70], weakSpotOpen=[1.3, 2.3], events=[dict(t=0.0, name="WindUp"), dict(t=1.3, name="WeakSpotOpen"), dict(t=up, name="Drop"), dict(t=hit, name="Slam"), dict(t=T, name="Recovered")])
    A = motion.fit(make, rig, "rear"); return motion.mark_hit(rig, A, hit, ["Leg1Foot", "Leg6Foot"])


def stagger(rig):
    """The front legs buckle backwards, it tips up and hangs there swaying with the lamp open, then finds its balance."""
    T = 4.2; ex = [1.2, 2.8]

    def make(sink, rc):
        def feet(l, t):
            if l["name"] not in ("Leg1", "Leg6"): return np.zeros(3), 0
            d = 0.0 if l["name"] == "Leg1" else .16; k = float(key(t, [(.10 + d, 0), (.48 + d, 1), (3.0 + d, 1), (3.55 + d, 0)])[0]); return np.array([l["side"] * .35 * k, .9 * bump(t, .10 + d, .48 + d) + .7 * bump(t, 3.0 + d, 3.55 + d), .75 * k]), 0

        def body(t):
            y = -.12 - sink; br = 1.8 * np.sin(t * 5) * ease(t, 1.0, 1.4) * (1 - ease(t, 2.6, 3.0)); q = tracks(t, pos=[(0, (0, y, 0)), (.22, (0, y + .25, .30)), (.6, (.15, y - .35, .40)), (1.2, (-.10, y + .10, .40)), (2.8, (.10, y + .05, .35)), (T, (0, y, 0))], rot=[(0, 0), (.25, (10, 5, 0)), (.6, (8, 7, -5)), (1.2, (11, -4, 4)), (2.8, (10, 4, -3)), (T, 0)],
                       Waist=[(0, -6), (.22, (0, 8, 0)), (.6, (-9, 8, 7)), (1.2, (-11, -6, -7)), (2.8, (-12, 5, 5)), (T, -6)], Neck=[(0, 5), (.2, -8), (.5, (8, 10, 8)), (1.2, (6, -14, -10)), (2.8, (4, 12, 8)), (T, 5)], Head=[(0, 2), (.5, 6), (1.2, (4, 0, -8)), (2.8, (2, 0, 6)), (T, 2)],
                       ArmR=[(0, 0), (.25, (30, 0, 70)), (.7, (10, 0, 62)), (1.4, (4, 0, 46)), (2.8, (8, 0, 42)), (T, 0)], ElbowR=[(0, 40), (.4, 30), (1.4, 22), (2.8, 26), (T, 40)], WristR=[(0, 0), (.5, -20), (2.8, -14), (T, 0)], ArmL=[(0, 0), (.25, (60, 0, 80)), (.8, (120, 0, 40)), (1.4, (142, 0, 22)), (2.8, (138, 0, 24)), (T, 0)], ElbowL=[(0, 40), (.8, 80), (1.4, 104), (2.8, 100), (T, 40)], WristL=[(0, 0), (1.4, 20), (T, 0)])
            q["rot"] = q["rot"] + [br, 0, .6 * br]; return q
        return bake(rig, "stagger", T, motion.grid(T, (0, .7)), body, feet, weakSpotOpen=ex, events=[dict(t=0.0, name="Hit"), dict(t=ex[0], name="WeakSpotOpen"), dict(t=ex[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])
    return motion.fit(make, rig, "stagger")


def death(rig):
    """One leg after another buckles, then the whole chandelier crashes down: the arms are flung out flat, the bowl tips over forwards on its rim, the lamp rolls out behind it
    and the king lands on his face with the crown in front of him."""
    T = 5.4; t0 = dict(zip(("Leg1", "Leg4", "Leg6", "Leg2", "Leg5", "Leg3"), (.75, .87, .99, 1.11, 1.23, 1.35))); fall, down_at, tip = 1.60, 2.20, -44; far = {}
    end = rig.solve({}, ((0, 0, 0), (tip, 0, 0))); low = motion._low(rig, end, motion.trunk(rig))                             # how far the tipped bowl is above the floor before it drops
    for l in rig.legs:                                                                   # where a foot has to lie so that its long shin fits beside the fallen bowl
        u, k, w = (np.array(rig.j[l[q]]["pos"], float) for q in ("up", "low", "foot")); p = (end["Body"] @ np.append(u, 1))[:3] - [0, low, 0]; a, b = np.linalg.norm(k - u), np.linalg.norm(w - k); d = w * [1, 0, 1]; d = d / np.linalg.norm(d); r = .90 * (a + b)
        h = p * [1, 0, 1]; m = float(h @ d); far[l["name"]] = d * (m + np.sqrt(max(r * r - (p[1] - w[1]) ** 2 - (h @ h - m * m), 0))) - w * [1, 0, 1]

    def feet(l, t):
        a = t0[l["name"]]; d = far[l["name"]]; one = d / np.linalg.norm(d); c = fall + .05 * (a - .75); k, g = float(ease(t, a, a + .36)), float(ease(t, c, down_at + .12)); return one * .55 * k * (1 - g) + d * g + np.array([0, .45 * bump(t, a, a + .36) + 1.1 * bump(t, c, down_at + .12), 0]), 0

    def body(t):
        return tracks(t, pos=[(0, (0, -.12, 0)), (.45, (0, .20, .12)), (.9, (.18, -.30, -.05)), (1.25, (-.18, -.62, .05)), (fall, (.05, -.95, .10)), (down_at, (0, -.95, -.55), "in"), (T, (0, -.95, -.55))], rot=[(0, 0), (.45, (5, 5, 0)), (.9, (-3, -5, -6)), (1.25, (3, 4, 6)), (fall, (7, 0, -3)), (down_at, (tip, 0, 2), "in"), (2.45, (tip + 5, 0, 3)), (2.7, (tip, 0, 4)), (T, (tip, 0, 4))],
                      Waist=[(0, -6), (.45, (-4, 8, 3)), (1.25, (-8, -6, 4)), (fall, (14, 0, 0)), (down_at, (-6, 0, 0), "in"), (2.75, (-40, 4, 3), "in"), (3.0, (-35, 4, 3)), (3.25, (-40, 4, 3)), (T, (-40, 4, 3))], Neck=[(0, 5), (.45, 8), (1.25, 2), (fall, 16), (down_at, -4, "in"), (2.85, (12, 14, 10), "in"), (T, (10, 16, 12))], Head=[(0, 2), (.45, 6), (fall, 10), (down_at, 4), (2.9, (4, 10, 10), "in"), (T, (4, 12, 12))],
                      ArmR=[(0, 0), (.45, (40, 0, 60)), (1.25, (24, 0, 58)), (fall, (50, 0, 70)), (down_at, (70, 0, 50)), (2.8, (110, 0, 40)), (T, (110, 0, 40))], ElbowR=[(0, 40), (.6, 30), (fall, 46), (2.8, 16), (T, 16)], WristR=[(0, 0), (.6, -20), (2.8, -40), (T, -40)], ArmL=[(0, 0), (.45, (70, 0, 70)), (1.25, (50, 0, 70)), (fall, (80, 0, 74)), (down_at, (90, 0, 50)), (2.8, (120, 0, 36)), (T, (120, 0, 36))], ElbowL=[(0, 40), (.6, 70), (fall, 40), (2.8, 22), (T, 22)], WristL=[(0, 0), (2.8, 20), (T, 20)])
    down = lambda t: float(key(t, [(fall, 0), (down_at, 1, "in"), (T, 1)])[0])
    return bake(rig, "death", T, motion.grid(T, (.7, 1.6), (fall, down_at + .1), (2.3, 3.2), n=40), body, feet, down=down, prone=True, holds=True, legsGiveWay=.75, events=[dict(t=.75, name="FirstLegFails"), dict(t=down_at, name="BowlHitsGround"), dict(t=2.75, name="FadeGlow"), dict(t=T, name="End")])


def drape(cr, joint, part, body, field, extra=(), gap=.04):
    """Lays a dangling part on top of another one in every clip: at each key the chain is swung outwards (minus x) by the smallest angle at which none of its points is inside `field`."""
    plain = cr.clips; rig = cr.rig; ang = np.arange(0, -100, -2.0)

    def clips():
        A = plain(); H = rig.hull[part]; pts = np.concatenate([H] + [np.asarray([[x, z, -y]], float) for x, y, z in extra])
        for A_ in A.values():
            keys = A_["joints"][joint]; need = []
            for i, t in enumerate(A_["times"]):
                pose, root = motion.sample(dict(A_, loop=False), t); X = []; a0 = np.asarray(keys[i], float)
                for a in ang: pose[joint] = tuple(a0 + (a, 0, 0)); W = rig.solve(pose, root); M = np.linalg.inv(W[body]) @ W[part]; X.append(pts @ M[:3, :3].T + M[:3, 3])
                X = np.concatenate(X).astype(np.float32); d = field(np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1)).reshape(len(ang), -1).min(1); ok = np.flatnonzero(d > gap); need.append(float(ang[ok[0]]) if len(ok) else float(ang[int(np.argmax(d))]))
            n = np.array(need); lim = rig.j[joint]["limits"]["x"][0]
            for i in range(len(keys)): keys[i] = [round(float(max(keys[i][0] + n[max(i - 1, 0):i + 2].min(), lim)), 2)] + list(keys[i][1:])      # the neighbour keys too, so nothing dips in between them
            if A_["loop"]: keys[-1] = list(keys[0]) if abs(keys[0][0]) > abs(keys[-1][0]) else keys[-1]; keys[0] = list(keys[-1])
        return A
    cr.clips = clips
