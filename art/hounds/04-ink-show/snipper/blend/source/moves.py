"""How Snipper moves: a trained dog that never stopped performing.  Its jaws snip at every second step; to bite it begs, up on its hind legs with the shears wide open, and then chops down."""
from kit import *
from motion import grid, roll

R1 = lambda t, q: float(key(t, q)[0])
SHUT = 25                                                                                # degrees from the resting gap until the blades have crossed


def snips(name, t, T, pose):
    """The jaws work by themselves while it walks."""
    if name == "walk":
        a = 2 * math.pi * t / T; w = .5 + .5 * math.sin(2 * a - 1.2); pose["Jaw"] = np.array([-9 + 29 * w ** 3, 0, 0]); pose["Tail"] = np.asarray(pose.get("Tail", (0, 0, 0)), float) * [1, .6, 1]


def bite(rig):
    T, up, hit = 3.9, 1.62, 1.92

    def move(t):
        shake = math.sin((t - hit) * 27) * float(ease(t, hit + .08, hit + .16) * (1 - ease(t, 2.35, 2.6))); tremble = math.sin(t * 47) * float(ease(t, 1.15, 1.35) * (1 - ease(t, up, up + .05)))
        q = tracks(t, pos=[(0, (0, -.04, 0)), (.42, (0, -.22, .12)), (1.15, (0, .42, .30)), (up, (0, .46, .36)), (hit, (0, -.24, -.58), "in"), (2.4, (0, -.22, -.54)), (3.2, (0, -.12, -.14)), (T, (0, -.04, 0))],
                   rot=[(0, 0), (.42, -5), (1.15, 30), (up, 34), (hit, -7, "in"), (2.4, -5), (3.2, -1), (T, 0)], Spine=[(0, 0), (.42, 5), (1.15, -10), (up, -12), (hit, 8), (2.4, 5), (T, 0)],
                   Neck=[(0, 0), (.42, -8), (1.15, 6), (up, 9), (hit - .08, 4), (hit, -16), (2.4, -15), (3.2, -6), (T, 0)], Head=[(0, 0), (.42, -8), (1.15, 8), (up, 12), (hit - .08, 14), (hit, -13), (2.4, -12), (3.2, -2), (T, 0)],
                   Jaw=[(0, 0), (.30, 12), (.45, -10), (.72, -14), (.86, -32), (1.10, -35), (1.25, -52), (up, -56), (hit - .06, -58), (hit, SHUT), (2.45, SHUT), (2.72, -14), (2.82, -14), (2.92, 22), (3.3, 6), (T, 0)], Tail=[(0, 0), (1.15, -22), (up, -26), (hit, 18), (2.4, 8), (T, 0)])
        q["Head"] = q["Head"] + [.9 * tremble, 0, 8 * shake]; q["Neck"] = q["Neck"] + [0, 5 * shake, 0]; return q

    def feet(l, t):
        if "Hind" in l["name"]: return roll(rig, l, np.zeros(3), R1(t, [(0, 0), (up, 0), (hit, 24), (2.4, 20), (2.9, 0)]))
        d = 0.0 if l["side"] > 0 else .06; back = 0.0 if l["side"] > 0 else .28
        z = R1(t, [(0, 0), (.52 + d, 0), (1.10 + d, -.42), (up, -.46), (hit - .02, -.52), (2.42 + back, -.52), (2.78 + back, 0)]); y = R1(t, [(0, 0), (.50 + d, 0), (1.05 + d, .98), (up, 1.04), (hit - .02, 0, "in")]) + .28 * bump(t, 2.42 + back, 2.78 + back)
        return np.array([0, y, z]), R1(t, [(0, 0), (.50 + d, 0), (1.0 + d, -48), (up, -44), (hit - .04, 0)]) - 10 * bump(t, 2.42 + back, 2.78 + back)
    A, miss = bake(rig, "bite", T, grid(T, (up, hit + .12), hit, n=46), move, feet, windUpEnds=up, hitTime=hit, hitWindow=[hit - .06, hit + .14], events=[dict(t=.30, name="Snip"), dict(t=.55, name="RearsUp"), dict(t=up, name="LungeStart"), dict(t=hit, name="Bite"), dict(t=2.92, name="Snip"), dict(t=T, name="Recovered")])
    if miss > .02: print("   note: bite: a leg is %.2f studs short" % miss)
    motion.mark_hit(rig, A, hit, ["Head", "Jaw"]); P = motion._strikes(rig, A, hit, ["Head", "Jaw"])      # the kit centres the area on the lowest half stud, here the tips, and stretches it back to the skull; what cuts is the length of the blades
    W = rig.solve(*motion.sample(A, hit)); j = rig.j["Jaw"]; pivot = (W[j["part"]] @ np.append(j["pos"], 1))[:3]; tip = P[P[:, 2].argmin()]; mid = (pivot + tip) / 2; A["hitPoint"] = [0.0, round(float(mid[1]), 2), round(float(mid[2]), 2)]; A["hitRadius"] = round(float(np.hypot(*(tip - pivot)[[0, 2]])) / 2 + motion.HALF_PLAYER, 2); return A


def howl(rig):
    """Points the open shears at the sky, holds them there, then clatters them shut three times."""
    T = 4.2

    def move(t):
        k = R1(t, [(0, 0), (.35, -.12), (1.2, 1), (3.2, 1), (T, 0)]); s = math.sin(t * 33) * float(ease(t, 1.2, 1.5) * (1 - ease(t, 2.1, 2.3)))
        q = dict(pos=(0, -.04 - .20 * k, .24 * k), rot=(15 * k, 0, 0), Spine=(-13 * k, 0, 0), Neck=(26 * k + .6 * s, 0, 0), Head=(32 * k + .9 * s, 0, 0), Tail=(-18 * k, 0, 0)); q.update(tracks(t, Jaw=[(0, 0), (.35, 10), (1.2, -44), (2.15, -40), (2.27, 22), (2.42, -28), (2.52, -28), (2.62, 22), (2.77, -28), (2.87, -28), (2.98, 22), (3.4, 4), (T, 0)])); return q
    A, miss = bake(rig, "howl", T, np.unique(np.r_[grid(T, n=34), 2.15, 2.27, 2.42, 2.52, 2.62, 2.77, 2.87, 2.98]), move, lambda l, t: (np.zeros(3), 0), events=[dict(t=1.2, name="HowlStart"), dict(t=2.27, name="Snip"), dict(t=2.62, name="Snip"), dict(t=2.98, name="Snip"), dict(t=3.2, name="HowlEnd")])
    if miss > .02: print("   note: howl: a leg is %.2f studs short" % miss)
    return A


def death(rig):
    """Its last trick is playing dead: it bows, sways to the left, keels over flat on to its right side with all four legs out, and the shears close once more before they fall open."""
    from motion import solve_leg, _low, loose
    from rig import to_euler, euler, mat, about
    T = 4.3; give, bow, tip, lie = .80, 1.30, 1.70, 2.38; base = rig.j["Root"]["pos"]; firm = [p for p in rig.parts if p not in loose(rig)]; edge = .84

    def move(t):
        k = R1(t, [(tip, 0), (lie, 1, "in")]); ang = R1(t, [(bow, 0), (tip, 7), (lie, 0)]) - 86 * k + R1(t, [(lie, 0), (lie + .13, 7), (lie + .30, 0)]); g = R1(t, [(tip, 0), (lie + .10, 1, "in")]); f = R1(t, [(tip + .1, 0), (lie, 1)])
        q = tracks(t, pos=[(0, (0, -.04, 0)), (.40, (0, .02, .12)), (give, (0, -.06, .08)), (bow, (0, -.52, -.10), "in"), (tip, (0, -.46, -.04)), (lie, (0, -.30, 0)), (T, (0, -.30, 0))], rot=[(0, 0), (.40, 8), (give, 5), (bow, -15, "in"), (tip, -8), (lie, 0), (T, 0)], Spine=[(0, 0), (.40, -6), (bow, 9), (lie, 0), (T, 0)],
                   Neck=[(0, 0), (.40, 14), (give, 10), (bow, -5), (tip, -2), (lie, (-6, 0, 5)), (T, (-6, 0, 5))], Head=[(0, 0), (.40, 20), (give, 14), (bow, -5), (tip, 6), (lie, (-2, 0, 14)), (lie + .13, (-2, 0, 6)), (lie + .34, (-2, 0, 14)), (T, (-2, 0, 14))],
                   Jaw=[(0, 0), (.40, -46), (give, -36), (bow, 20), (bow + .15, 18), (tip, 4), (lie, -30), (lie + .13, -18), (3.10, -34), (3.32, -34), (3.42, 20), (3.62, 16), (T, -30)], Tail=[(0, 0), (.4, -20), (bow, 20), (lie, (-10, 0, 0)), (lie + .3, (-14, 0, -20)), (T, (-14, 0, -20))])
        pos, rot_ = q["pos"], q["rot"]; pose = {j: np.asarray(a, float) for j, a in q.items() if j in rig.j}; W = rig.solve(pose, (pos, rot_))
        for l in rig.legs:                                                               # they fold with the paws where they stood, then stretch out as it falls
            a, _ = solve_leg(rig, l, W[rig.j[rig.j[l["up"]]["parent"]]["part"]], np.array(rig.j[l["foot"]]["pos"], float), np.eye(3)); front = "Front" in l["name"]
            low_side = l["side"] > 0
            a[l["up"]] = to_euler(euler((0, 0, 0 if low_side else (64 if front else 54) * g)) @ euler(((-6 if front else 4) * f if low_side else (38 if front else -34) * g, 0, 0)) @ euler(a[l["up"]])); a[l["foot"]] = np.asarray(a[l["foot"]], float) + [-26 * f, 0, 0]; pose.update(a)
        R = euler(rot_); M = mat(np.eye(3), pos) @ about(R, base); Q = about(euler((0, 0, ang)), (edge if ang < 0 else -.58, 0, 0)); N = Q @ M; Rn = N[:3, :3]; pos = N[:3, 3] - np.array(base) + Rn @ np.array(base); rot_ = to_euler(Rn)
        if k > 0: low = _low(rig, rig.solve(pose, (pos, rot_)), firm); pos = pos - [0, low * min(k * 6, 1), 0]
        return dict(pose, pos=pos, rot=rot_)
    return bake(rig, "death", T, np.unique(np.r_[grid(T, (give, bow), (tip, lie), lie + .13, n=40), 3.32, 3.42]), move, None, guard=False, holds=True, legsGiveWay=give, events=[dict(t=.40, name="LastSnarl"), dict(t=bow, name="Bow"), dict(t=lie, name="BodyDown"), dict(t=3.42, name="Snip"), dict(t=3.5, name="FadeGlow")])
