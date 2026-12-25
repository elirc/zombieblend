"""How Longshade moves: like a puppet on pins.  Everything turns in its own flat plane; it steps high and slow, folds its front legs with the elbows jutting up behind it to bite, and dies when the pins give and it falls over flat."""
from kit import *
from motion import grid, solve_leg, roll, _low, _under, loose, walk

R3 = lambda t, q: key(t, q)


def flatten(name, t, T, pose):
    """A cut-out has no sideways bend: the spine only turns in its own plane, neck and head hardly leave it."""
    for j, k in (("Spine", 0.0), ("Neck", .30), ("Head", .45)):
        if j in pose and name != "death": pose[j] = np.asarray(pose[j], float) * [1, k, k]
    if name != "death" and "Tail" in pose: pose["Tail"] = np.asarray(pose["Tail"], float) * [1, 0, 0]; pose.setdefault("TailTip", pose["Tail"] * .8)
    if name == "walk":
        a = 2 * math.pi * t / T; e = 5 * math.sin(2 * a - 1.1); pose["RightEar"] = np.array([e, 0, 0]); pose["LeftEar"] = np.array([5 * math.sin(2 * a - 1.5), 0, 0]); pose["Neck"] = pose["Neck"] + [2.5 * math.sin(2 * a - .5), 0, 0]


def stance(rig): return -.20


def bite(rig):
    """Lifts its head, folds the front legs until the elbows stand up behind it, opens its jaws over the player, holds, then drops on him."""
    T, up, hit = 5.2, 2.05, 2.34; y0 = stance(rig)
    def move(t):
        shake = math.sin((t - hit) * 21) * float(ease(t, hit + .08, hit + .18) * (1 - ease(t, 2.75, 3.05))); tremble = math.sin(t * 38) * float(ease(t, 1.5, 1.8) * (1 - ease(t, up, up + .06)))
        q = tracks(t, pos=[(0, (0, y0, 0)), (.55, (0, y0 + .10, .45)), (1.70, (0, -2.55, .15)), (up, (0, -2.75, .35)), (hit, (0, -4.35, -2.15), "in"), (2.75, (0, -4.2, -1.95)), (3.35, (0, -2.7, -.55)), (4.35, (0, y0 - .25, .15)), (T, (0, y0, 0))],
                   rot=[(0, 0), (.55, 5), (1.70, -27), (up, -26), (hit, -40, "in"), (2.75, -38), (3.35, -25), (4.35, -3), (T, 0)], Spine=[(0, 0), (.55, -4), (1.70, 14), (up, 16), (hit, 10), (2.75, 12), (4.35, 0), (T, 0)],
                   Neck=[(0, -3), (.55, 24), (1.70, 56), (up, 62), (hit, 52, "in"), (2.75, 48), (3.35, 40), (4.35, 6), (T, -3)], Head=[(0, 1), (.55, 14), (1.70, 24), (up, 28), (hit - .10, 30), (hit, 16), (2.75, 12), (4.35, 6), (T, 1)],
                   Jaw=[(0, -3), (.55, -8), (1.70, -40), (up, -50), (hit - .08, -54), (hit, -1), (2.75, -1), (3.2, -8), (T, -3)])
        q["Neck"] = q["Neck"] + [.8 * tremble, 0, 7 * shake]; q["Head"] = q["Head"] + [0, 5 * shake, 6 * shake]
        q["RightEar"] = q["LeftEar"] = R3(t, [(0, 0), (.55, 8), (1.70, -46), (up, -52), (hit, -64), (2.75, -58), (4.35, 4), (T, 0)]); return q
    def feet(l, t):
        if "Front" in l["name"]: return np.zeros(3), 0
        return roll(rig, l, np.zeros(3), float(R3(t, [(0, 0), (1.3, 0), (up, 4), (hit, 26), (2.75, 24), (3.5, 6), (4.2, 0)])[0]))
    A, miss = bake(rig, "bite", T, grid(T, (up, hit + .12), hit, n=44), move, feet, windUpEnds=up, hitTime=hit, hitWindow=[hit - .06, hit + .16], events=[dict(t=.30, name="Growl"), dict(t=.75, name="FrontFolds"), dict(t=up, name="LungeStart"), dict(t=hit, name="Bite"), dict(t=T, name="Recovered")])
    if miss > .02: print("   note: bite: a leg is %.2f studs short" % miss)
    return motion.mark_hit(rig, A, hit, ["Head", "Jaw"])


def howl(rig):
    """Sinks at the back, hooks its whole flat head up to the sky and howls."""
    T = 5.0; y0 = stance(rig)
    def move(t):
        k = float(R3(t, [(0, 0), (1.45, 1), (3.55, 1), (T, 0)])[0]); s = math.sin(t * 27) * float(ease(t, 1.4, 1.7) * (1 - ease(t, 3.1, 3.5)))
        q = tracks(t, pos=[(0, (0, y0, 0)), (.5, (0, y0 - .35, -.1)), (1.45, (0, y0 - .95, .95)), (3.55, (0, y0 - .95, .95)), (T, (0, y0, 0))], rot=[(0, 0), (.5, -5), (1.45, 14), (3.55, 14), (T, 0)], Spine=[(0, 0), (1.45, -8), (3.55, -8), (T, 0)],
                   Neck=[(0, -3), (.5, -14), (1.45, 50), (3.55, 50), (T, -3)], Head=[(0, 1), (.5, -8), (1.6, 40), (3.45, 40), (T, 1)], Jaw=[(0, -3), (1.1, -6), (1.65, -46), (3.2, -42), (3.75, -8), (T, -3)])
        q["Neck"] = q["Neck"] + [.7 * s, 0, 0]; q["Head"] = q["Head"] + [1.2 * s, 0, 0]; q["RightEar"] = q["LeftEar"] = np.array([-62 * k, 0, 0]); return q
    A, miss = bake(rig, "howl", T, grid(T, n=40), move, lambda l, t: (np.zeros(3), 0), events=[dict(t=1.6, name="HowlStart"), dict(t=3.3, name="HowlEnd")])
    if miss > .02: print("   note: howl: a leg is %.2f studs short" % miss)
    return A


def death(rig):
    """The pins give one after the other: the front folds up, then the back, and the flat thing tips over on to its right side and lies there like a dropped cut-out."""
    T = 4.6; give, down, lie = .75, 1.55, 2.45; y0 = stance(rig); base = rig.j["Root"]["pos"]; firm = [p for p in rig.parts if p not in loose(rig)]; own = {l[k] for l in rig.legs for k in ("up", "low", "foot")}; edge = 1.35
    def move(t):
        k = float(R3(t, [(1.35, 0), (lie, 1, "in")])[0]); ang = -89 * k + float(R3(t, [(lie, 0), (lie + .16, 5), (lie + .36, 0)])[0]); f = float(R3(t, [(1.5, 0), (2.4, 1)])[0]); g = float(R3(t, [(1.45, 0), (lie + .12, 1, "in")])[0])
        q = tracks(t, pos=[(0, (0, y0, 0)), (.42, (0, y0 + .12, .35)), (give, (0, y0 - .3, .25)), (1.20, (0, -3.0, -.55), "in"), (down, (0, -4.15, -.35)), (T, (0, -4.15, -.35))], rot=[(0, 0), (.42, 9), (give, 5), (1.20, -24, "in"), (down, -9), (lie, -3), (T, -3)], Spine=[(0, 0), (.42, -8), (1.20, 16), (down, 4), (T, 2)],
                   Neck=[(0, -3), (.42, 34), (give, 26), (1.20, 8, "in"), (down, 22), (lie, 14), (T, 14)], Head=[(0, 1), (.42, 30), (give, 24), (1.20, 26), (down, 24), (lie, 16), (T, 16)], Jaw=[(0, -3), (.42, -44), (give, -34), (1.20, -8), (down, -14), (lie, -6), (lie + .2, -24), (T, -20)])
        q["RightEar"] = R3(t, [(0, 0), (.42, -34), (1.2, -10), (lie, (-26, 0, 0)), (T, (-26, 0, 0))]); q["LeftEar"] = R3(t, [(0, 0), (.42, -34), (1.2, -10), (lie, (-14, 0, 24)), (lie + .30, (-14, 0, -40), "in"), (lie + .45, (-14, 0, -32)), (lie + .6, (-14, 0, -36)), (T, (-14, 0, -36))])
        pos, rot_ = q["pos"], q["rot"]; pose = {j: np.asarray(a, float) for j, a in q.items() if j in rig.j}; W = rig.solve(pose, (pos, rot_))
        for l in rig.legs:                                                               # the legs fold with their feet where they stood; as it tips over, the upper pair drops on to the lower one
            A = np.array(rig.j[l["foot"]]["pos"], float); a, _ = solve_leg(rig, l, W[rig.j[rig.j[l["up"]]["parent"]]["part"]], A, np.eye(3)); front = "Front" in l["name"]
            if l["side"] > 0: a[l["up"]] = to_euler(euler((0, 0, (-3 if front else -7) * f)) @ euler(a[l["up"]]))
            else: a[l["up"]] = to_euler(euler((0, 0, (35 if front else 39) * g)) @ euler(a[l["up"]]))
            pose.update(a)
        R = euler(rot_); M = mat(np.eye(3), pos) @ about(R, base); Q = about(euler((0, 0, ang)), (edge, 0, 0)); N = Q @ M; Rn = N[:3, :3]; pos = N[:3, 3] - np.array(base) + Rn @ np.array(base); rot_ = to_euler(Rn)
        if k > 0: low = _low(rig, rig.solve(pose, (pos, rot_)), firm); pos = pos - [0, low * min(k * 6, 1), 0]
        return dict(pose, pos=pos, rot=rot_)
    return bake(rig, "death", T, grid(T, (give, 1.35), (1.4, lie), lie + .16, n=40), move, None, guard=False, holds=True, legsGiveWay=give, events=[dict(t=.35, name="LastSnarl"), dict(t=1.20, name="FrontGivesWay"), dict(t=lie, name="BodyDown"), dict(t=3.0, name="FadeGlow")])
