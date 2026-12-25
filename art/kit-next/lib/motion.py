"""Keyframe clips that adapt to any rig from rig.py (plain numpy).

Roblox axes, degrees, seconds, studs.  Distances in the clips are multiplied by the leg length, so one clip fits a pug and a giant.
A clip body(t) returns a dict of channels:  pos, rot (the whole body), Spine, Waist, Neck, Head, Jaw, Tail, ArmR, ElbowR, WristR, ArmL, ElbowL, WristL.
Arm channels are written for the right arm and mirrored for the left; Neck/Head/Jaw go to every head.  Any other key is taken as a joint name.
Feet are solved so planted feet stay planted.  Joints with `dangle` swing by themselves.  Hands and heads are lifted off the floor if they would sink into it.
"""
from rig import *

Z3 = (0, 0, 0)


def ease(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def curve(t, keys):
    """Value at time t of [(time, number or (x, y, z)) ...], eased between keys.  A key may add "in" to speed up into it (blows, falls) or "out" to brake."""
    val = lambda q: np.array((q, 0, 0) if np.isscalar(q) else q, float)
    if t <= keys[0][0]: return val(keys[0][1])
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / max(b[0] - a[0], 1e-6); m = b[2] if len(b) > 2 else ""; u = u ** 2.4 if m == "in" else 1 - (1 - u) ** 2.4 if m == "out" else u * u * (3 - 2 * u); return val(a[1]) + (val(b[1]) - val(a[1])) * u
    return val(keys[-1][1])


def tracks(t, **k): return {n: curve(t, q) for n, q in k.items()}
def bump(t, a, b): return float(np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)))


# ---------------------------------------------------------------- legs
class Miss(float):
    """Studs by which a foot misses its place.  fold=True: the leg is long enough, but it cannot fold up any further."""
    fold = False


def solve_leg(rig, leg, Wp, target, foot_rot, prev=None, swivel=0.0):
    """Closed-form leg: ankle on `target`, foot turned to foot_rot (world).  swivel: degrees the knee is turned round the line from hip to ankle.  -> {joint: angles}, studs it falls short"""
    Hp, K, A = (np.asarray(rig.j[leg[k]]["pos"], float) for k in ("up", "low", "foot")); h = np.array(leg["hinge"]); u = np.array([0, 1.0, 0]); n = np.cross(h, u); B = np.stack([h, u, n])
    d = B @ (np.linalg.inv(Wp) @ np.append(target, 1))[:3] - B @ Hp; v0, w0 = B @ (K - Hp), B @ (A - K); lv, lw = np.hypot(v0[1], v0[2]), np.hypot(w0[1], w0[2]); b0 = np.arctan2(v0[1] * w0[2] - v0[2] * w0[1], v0[1] * w0[1] + v0[2] * w0[2]); s = 1 if b0 >= 0 else -1
    ph = v0[0] + w0[0]; full = np.sqrt(ph * ph + lv ** 2 + lw ** 2 + 2 * lv * lw * np.cos(np.radians(3))); L = np.linalg.norm(d); short = max(L - full, 0); d = d * min(1, full / max(L, 1e-9)); c = s * np.arccos(np.clip((d @ d - ph * ph - lv ** 2 - lw ** 2) / (2 * lv * lw), -1, 1)) - b0
    p = v0 + np.array([w0[0], w0[1] * np.cos(c) - w0[2] * np.sin(c), w0[1] * np.sin(c) + w0[2] * np.cos(c)]); R = max(np.hypot(p[0], p[1]), 1e-9); f = np.arctan2(p[1], p[0]); q = np.arccos(np.clip(d[0] / R, -1, 1)); wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi; b = min((wrap(-f + q), wrap(-f - q)), key=abs)
    U = p[0] * np.sin(b) + p[1] * np.cos(b); a = wrap(np.arctan2(d[2], d[1]) - np.arctan2(p[2], U)); R1 = axis_rot(h, np.degrees(a)) @ axis_rot(n, np.degrees(b)); R2 = axis_rot(h, np.degrees(c)); got = Hp + R1 @ (K - Hp + R2 @ (A - K))
    if swivel: R1 = axis_rot(unit(got - Hp).astype(float), swivel) @ R1
    W = Wp[:3, :3] @ R1 @ R2; short = Miss(max(short, float(np.linalg.norm(B.T @ d + Hp - got)))); short.fold = bool(L < full); return {leg["up"]: to_euler(R1), leg["low"]: to_euler(R2), leg["foot"]: to_euler(W.T @ foot_rot)}, short


def roll(rig, leg, off, heel):
    """Lift the heel by `heel` degrees while the toes stay put.  off: where the flat foot's ankle would be, relative to rest.  -> offset, pitch"""
    A = np.array(rig.j[leg["foot"]]["pos"], float); toe = A + np.array([0, -A[1] + .02, -leg["toe"]]); return np.array(off, float) + toe + euler((-heel, 0, 0)) @ (A - toe) - A, -heel


def toe_of(rig, l):
    """How far ahead of the ankle the standing foot can roll without going into the floor: the front edge of its sole, claws included."""
    A = np.array(rig.j[l["foot"]]["pos"], float); q = rig.hull[l["part"]] - A; return float(np.mean([-q[(q @ euler((-a, 0, 0)).T)[:, 1].argmin(), 2] for a in (8, 16, 24)]))


def measure_toes(rig):
    """Feet that came with the kit's skeletons, and legs made without a toe length, get it from their sculpted foot.  A length that a script has set stays, but is compared.  -> notes"""
    out = []
    for l in rig.legs if getattr(rig, "hull", None) else ():
        if l["part"] not in rig.hull: continue
        t = toe_of(rig, l)
        if l.get("guess") is not None and l["toe"] == l["guess"]: l["toe"] = l["guess"] = round(max(t, .01), 3)
        elif abs(t - l["toe"]) > max(.10 * leg_len(rig), .10): out.append("note: %s: its toe length is %.2f, but the sculpted foot touches the floor up to %.2f studs ahead of the ankle, so it slides when the heel comes up.  Use toe=%.2f, or leave it out and it is measured" % (l["part"], l["toe"], t, t))
    return out


# ---------------------------------------------------------------- baking
def spread(rig, body, t, T, loop):
    """Channels -> joints: every head, every arm (with its own delay), every waist."""
    at = lambda s: body((t - s) % T if loop else max(t - s, 0)); ch = body(t); pose = {}; used = {"pos", "rot", "Neck", "Head", "Jaw", "Waist"}; spine = "Neck" in rig.j and not any("Neck" in (h["neck"], h["head"]) for h in rig.heads)      # a joint called Neck that is no head's own neck: part of a long spine
    if spine: used.discard("Neck")
    for h in rig.heads:
        q = at(h["lag"]) if h["lag"] else ch; m = np.array([1, h["side"], h["side"]]); nk, hd = (np.asarray(q.get(k, Z3), float) for k in ("Neck", "Head"))
        if h["neck"]: pose[h["neck"]] = nk * m; pose[h["head"]] = hd * m
        elif h["head"]: pose[h["head"]] = (hd if _on_neck(rig, h["head"]) or spine and rig.j[h["head"]]["part"] in _under(rig, "Neck") else nk + hd) * m                  # a head on another head's neck already moves with it
        if h["jaw"]: pose[h["jaw"]] = np.asarray(q.get("Jaw", Z3), float)
    for a in rig.arms:
        s = "R" if a["side"] > 0 else "L"; q = at(a["lag"]) if a["lag"] else ch; m = np.array([1, a["side"], a["side"]]); g = a["gain"]; ex = np.array([0, 0, a.get("splay", 0)])
        for j, k in ((a["sh"], "Arm"), (a["el"], "Elbow"), (a["wr"], "Wrist")): pose[j] = (np.asarray(q.get(k + s, Z3), float) * g + (ex if k == "Arm" else 0)) * m
        used |= {k + s for k in ("Arm", "Elbow", "Wrist")}
    for j in rig.order:
        if j.endswith("Waist"): pose[j] = np.asarray(ch.get("Waist", Z3), float)
        elif j in ch and j not in used: pose[j] = np.asarray(ch[j], float)
    return np.asarray(ch.get("pos", Z3), float), np.asarray(ch.get("rot", Z3), float), pose


def _on_neck(rig, joint):
    """Does this joint hang on a neck that the clips already bend?"""
    necks = {h["neck"] for h in rig.heads if h["neck"]}; p = rig.j[joint]["parent"]
    while p and p not in necks: p = rig.j[p]["parent"]
    return bool(p)


def _low(rig, W, parts):
    hull = getattr(rig, "hull", None) or {}; ys = [(hull[p] @ W[p][1, :3]).min() + W[p][1, 3] for p in parts if p in hull and p in W]; return min(ys) if ys else 9.0


def _under(rig, joint):
    """Parts carried by a joint."""
    out = [rig.j[joint]["part"]]
    for k in rig.order:
        if rig.j[k]["parent"] == joint: out += _under(rig, k)
    return out


def lift_off_floor(rig, pose, root, joint, sign=1, most=80, parts=None, axis=0):
    """Turn a shoulder or neck just far enough that what it carries (or only `parts` of it) does not go through the floor.  sign, axis: which way, about x (0), y (1) or z (2).  -> studs that are still under the floor"""
    ps = parts or _under(rig, joint); a0 = np.array(pose.get(joint, Z3), float); L = rig.j[joint]["limits"]["xyz"[axis]]; most = float(min(most, max(L[1] - a0[axis] if sign > 0 else a0[axis] - L[0], 0))); u = np.eye(3)[axis] * sign      # never past what the joint allows
    under = lambda: -_low(rig, rig.solve(pose, root), ps); g = under()
    if g <= 0: return 0.0
    lo, hi = 0.0, None
    for d in np.unique(np.minimum(np.arange(5, most + 5, 5), most)):
        pose[joint] = a0 + u * d; g = under()
        if g <= 0: hi = d; break
        lo = d
    if hi is None: pose[joint] = a0 + u * most; return g
    for _ in range(9):
        m = (lo + hi) / 2; pose[joint] = a0 + u * m
        if under() <= 0: hi = m
        else: lo = m
    pose[joint] = a0 + u * hi; return 0.0


WAYS = ((0, 1), (0, -1), (2, 1), (2, -1))


def clear_floor(rig, pose, root, joint, parts, last=None, ways=WAYS, least=False):
    """lift_off_floor, but when turning forward (+x) does not get the limb out of the floor the other ways are tried as well.  With the trunk bent far over, or on its back, "forward" can point into the floor.
    last: the way that was used in the frame before; it is kept as long as it works, so a limb does not flip between two keys.  least=True: of all ways the one that turns it least.  -> (axis, sign) or None"""
    if _low(rig, rig.solve(pose, root), parts) >= 0: return last
    a0 = np.array(pose.get(joint, Z3), float); best = None
    for w in ([last] if last else []) + [w for w in ways if w != last]:
        pose[joint] = a0.copy(); g = lift_off_floor(rig, pose, root, joint, w[1], 80 if w[0] == 0 else 60, parts, w[0]); c = 200 * max(g - .02, 0) + float(np.abs(pose[joint] - a0).sum())
        if best is None or c < best[0]: best = (c, w, pose[joint])
        if g <= .02 and (not least or w == last): break
    pose[joint] = best[2]; return best[1]


def loose(rig):
    """Parts that hang from a swinging joint or a rope."""
    return {p for j in rig.order if rig.j[j].get("dangle") for p in _under(rig, j)}


def ears(rig, neck):
    """Joints on a head that can be folded away on their own: ears, whiskers, horns, but no jaw, no piece of the neck, no second head and nothing that swings."""
    known = {h[k] for h in rig.heads for k in ("neck", "head", "jaw")}; out = []; go = [neck]
    leads = lambda j: j in known or any(leads(k) for k in rig.order if rig.j[k]["parent"] == j)
    while go:
        for k in [k for k in rig.order if rig.j[k]["parent"] == go[0]]:
            if leads(k): go.append(k)
            elif not rig.j[k].get("dangle"): out.append(k)
        go.pop(0)
    return out


def lay_down(rig, pose, root, joint):
    """Shoulder angles that put the whole arm, and what it holds, flat on the floor beside or ahead of a body lying on its front."""
    off = loose(rig); ps = [p for p in _under(rig, joint) if p in rig.hull and p not in off] or [p for p in _under(rig, joint) if p in rig.hull]; q = rig.j[joint]["limits"]; a0 = np.array(pose.get(joint, Z3), float); side = 1 if rig.j[joint]["pos"][0] > 0 else -1; best = None; pose = dict(pose)
    for x in np.arange(max(q["x"][0], 0), min(q["x"][1], 200) + 1, 10):
        for z in (6, 28, 50, 72):
            a = np.array([x, 0, np.clip(z * side, *q["z"])]); pose[joint] = a; W = rig.solve(pose, root); h = [rig.hull[p] @ W[p][1, :3] + W[p][1, 3] for p in ps]; low = min(float(y.min()) for y in h); c = float(np.mean([y.mean() for y in h])) + 6 * max(-.01 - low, 0) + .004 * abs(x - a0[0]) + .003 * abs(z - abs(a0[2]))
            if best is None or c < best[0]: best = (c, a)
    return best[1]


def _off_floor(rig, j, fr):
    """Tails, chains and aprons lie on the floor instead of going through it.  They give way in one direction for the whole clip, or they would flip between two keys.  fr: [(root position, root rotation, pose)]"""
    best = None; q0 = [np.array(f[2].get(j, Z3), float) for f in fr]
    if all(_low(rig, rig.solve(f[2], (f[0], f[1])), _under(rig, j)) >= 0 for f in fr): return False
    for ax, sg in WAYS:                                                                  # sideways only when neither forward nor back gets it out
        cost = 0.0; got = []; left = 0.0
        for (a, b, p), q in zip(fr, q0): p[j] = q.copy(); g = lift_off_floor(rig, p, (a, b), j, sg, 110, None, ax); got.append(p[j]); left = max(left, g); cost += float(np.abs(p[j] - q).sum()) + 200 * max(g - .02, 0)
        if best is None or cost < best[0]: best = (cost, got, left)
        if ax == 0 and sg < 0 and best[2] <= .03: break
    for f, q in zip(fr, best[1]): f[2][j] = q
    return True


def tidy(rig, anims):
    """Last pass over the finished clips, also those an asset script wrote or changed itself: nothing that swings may end up in the floor."""
    if not getattr(rig, "hull", None): return anims
    for A in anims.values():
        fr = [(np.array(p, float), np.array(r, float), {j: np.array(k[i], float) for j, k in A["joints"].items()}) for i, (p, r) in enumerate(zip(A["root"]["position"], A["root"]["rotation"]))]
        for j in rig.order:
            if not rig.j[j].get("dangle") or j not in A["joints"] or min(_low(rig, rig.solve(f[2], (f[0], f[1])), _under(rig, j)) for f in fr) > -.10: continue
            was = [np.array(f[2][j], float) for f in fr]
            if _off_floor(rig, j, fr):
                A["joints"][j] = [[round(float(x), 2) + 0.0 for x in f[2][j]] for f in fr]; d = [float(np.degrees(np.arccos(np.clip((np.trace(euler(a).T @ euler(f[2][j])) - 1) / 2, -1, 1)))) for a, f in zip(was, fr)]; i = int(np.argmax(d)); q = A.setdefault("turnedByKit", {})
                if d[i] > max(10, q.get(j, (0,))[0]): q[j] = [round(d[i], 1), A["times"][i], "out of the floor"]
                if not q: del A["turnedByKit"]
    return anims


def turn_away(rig, pose, root, joint):
    """Neck angles that keep a head, with its beard, horns or hat, out of the floor: the ones nearest to the given pose."""
    off = loose(rig) | {p for e in ears(rig, joint) for p in _under(rig, e)}; ps = [p for p in _under(rig, joint) if p in rig.hull and p not in off] or [p for p in _under(rig, joint) if p in rig.hull]; q = rig.j[joint]["limits"]; a0 = np.array(pose.get(joint, Z3), float); best = None; pose = dict(pose)
    for x in np.arange(max(q["x"][0], -40), q["x"][1] + .1, 7.5):
        for y in (0, 30, 60, -30, -60):
            for z in (0, 25, -25):
                a = np.array([x, np.clip(y, *q["y"]), np.clip(z, *q["z"])]); pose[joint] = a; W = rig.solve(pose, root); low = min(float((rig.hull[p] @ W[p][1, :3]).min() + W[p][1, 3]) for p in ps); c = 10 * max(-.01 - low, 0) + .006 * float(np.abs(a - a0).sum())
                if best is None or c < best[0]: best = (c, a)
    return best[1]


def _plant(rig, pose, root, feet, t):
    """Legs that put every foot where feet() wants it, for a body at root.  -> largest distance a leg falls short"""
    W = rig.solve(pose, root); miss = 0.0
    for l in rig.legs:
        off, pitch, yaw, sw, tilt = (*feet(l, t), 0, 0, 0)[:5]; R = euler((0, yaw, 0)) @ euler((pitch, 0, 0)) @ euler((0, 0, tilt)); A = np.array(rig.j[l["foot"]]["pos"], float); goal = A + off; h = getattr(rig, "hull", {}).get(rig.j[l["foot"]]["part"])
        if h is not None: goal[1] += max(0.0, -.03 - (((h - A) @ R.T)[:, 1].min() + goal[1]))      # long claws push the foot up instead of sinking in
        a, m = solve_leg(rig, l, W[rig.j[rig.j[l["up"]]["parent"]]["part"]], goal, R, None, sw); pose.update(a); miss = max(miss, m)
    return miss


def trunk(rig):
    """Parts that are not carried by a leg, an arm, a neck or a swinging joint: what comes to rest on the floor in a death."""
    out = {p for k in [l["up"] for l in rig.legs] + [a["sh"] for a in rig.arms] + [h["neck"] or h["head"] for h in rig.heads] + [j for j in rig.order if rig.j[j].get("dangle")] + axles(rig) for p in _under(rig, k)}; return [p for p in rig.parts if p not in out]


def axles(rig):
    """Wheel joints, and the axles or stiff legs that carry nothing but wheels.  A body that has other things on it as well is not an axle, and neither is the root."""
    out = [w["joint"] for w in rig.wheels]
    while out:
        new = [j for j in rig.order[1:] if j not in out and (ks := [k for k in rig.order if rig.j[k]["parent"] == j]) and all(k in out for k in ks)]
        if not new: break
        out += new
    return out


def bake(rig, name, length, times, body, feet=None, loop=False, settle=None, guard=True, fold=None, down=None, prone=False, probe=None, **meta):
    """Turn channels into plain keyframes.  feet(leg, t) -> (offset, pitch[, yaw[, swivel[, tilt]]]): where the ankle is (studs from rest), heel up (-) or toes up (+), the way the foot points, how far the knee is turned round the line from hip to ankle, and sideways tilt.  down(t) -> 0..1 how far the trunk has come down on to the floor while the feet stay where feet() puts them (deaths).
    prone=True: the arms are laid on the floor as well.
    guard: what happens when an arm or a head reaches under the floor.  True: it is turned out of the floor, and if that is not enough the body is lifted.  "trunk" or False: arms and heads stay exactly as posed; place them yourself.  They never lift the body, except by up to .02 of its height in a death.  A list of joints or parts (["RightHand", "Neck", "Feeler1"]): only these are turned out of the floor, everything else is treated as with "trunk".
    Whatever is turned out of the floor or out of the body by more than 10 degrees is written to the clip (turnedByKit), and the motion check prints it.
    Swinging parts and ropes never lift anything.  Ears and other joints on a head are folded away before the neck is lifted.
    Wheels: they roll with the body unless body() or a layer sets the wheel's own channel, and they stand on the floor before the feet are planted.
    Channels besides the joints: pos, rot, and Level 0..1 (how strongly level=True joints are kept upright).  probe=t: only the frame at t, without swinging parts -> (root position, root rotation, pose), miss.
    Older way to die: settle(t) -> 0..1 how much the body is dropped on to the floor, fold(t) -> (0..1, {joint: angles}) blends the legs into a given pose.  -> clip, studs that a leg fell short"""
    hands = [a["sh"] for a in rig.arms]; necks = [h["neck"] or h["head"] for h in rig.heads]; ropes = [j for q in rig.ropes for j in q["joints"]]; hang = [j for j in rig.order if rig.j[j].get("dangle")]; dang = [j for j in hang if j not in ropes]; lvl = [j for j in rig.order if rig.j[j].get("level")]; wh = [w["part"] for w in rig.wheels]; shins = [rig.j[l[k]]["part"] for l in rig.legs for k in ("up", "low")]
    skip = {rig.j[l[k]]["part"] for l in rig.legs for k in ("up", "low", "foot")} if not settle else set(); skip |= {p for j in hands + necks + hang for p in _under(rig, j)}; low_parts = trunk(rig); firm = [p for p in rig.parts if p not in {q for j in hang for q in _under(rig, j)}]; waists = [j for j in rig.order if j.endswith("Waist")] if down and rig.base == "multi" else []
    short, arms_at, arm_parts, way = [0.0], {}, {p for j in hands + necks for p in _under(rig, j)}, {}; early = bool(wh) and not settle and not fold; fold_away = {n: ears(rig, n) for n in necks}; lifts = hands + necks if guard is True else []; turned = {}
    if isinstance(guard, (list, tuple, set)): odd = [n for n in guard if n not in rig.j and n not in rig.by_part]; assert not odd, "guard: there is no joint or part called %s" % ", ".join(odd); lifts = [n if n in rig.j else rig.by_part[n] for n in guard]; guard = True
    held_ = {p for j in lifts for p in _under(rig, j)}; arm_parts -= held_; carried = {j: [p for p in _under(rig, j) if p in firm] for j in set(hands + necks + lifts)}      # arm_parts: arms and heads that stay exactly as posed
    def told(j, a, b, t, why):                                                           # remember what was turned, and how far
        c = (np.trace(euler(a).T @ euler(b)) - 1) / 2; d = float(np.degrees(np.arccos(np.clip(c, -1, 1))))
        if d > max(10, turned.get(j, (0,))[0]): turned[j] = [round(d, 1), round(float(t), 2), why]
    def fold_in(pose, t):                                                                # the legs go back into the pose that fold() asks for
        k, target = fold(t) if fold else (0, {})
        for j, a in target.items(): pose[j] = np.asarray(pose.get(j, Z3), float) * (1 - k) + np.asarray(a, float) * k

    def frame_(t, guard=guard):
        rp, rr, pose = spread(rig, body, t, length, loop); rp = rp.copy()
        for fn in getattr(rig, "layers", ()): fn(name, t, length, pose)
        k, target = fold(t) if fold else (0, {})
        for w in rig.wheels: pose.setdefault(w["joint"], np.array([np.degrees((rp[2] - meta.get("groundSpeed", 0) * t) / w["radius"]), 0, 0]))        # wheels roll with the walk and with every lunge
        up = float(np.ravel(body(t).get("Level", 1))[0]) if lvl else 1
        for j in lvl: e = up * to_euler(rig.solve(pose, (rp, rr))[rig.j[rig.j[j]["parent"]]["part"]][:3, :3].T); pose[j] = np.asarray(pose.get(j, Z3), float) + np.clip([e[0], 0, e[2]], [rig.j[j]["limits"][x][0] for x in "xyz"], [rig.j[j]["limits"][x][1] for x in "xyz"])
        if early: low = _low(rig, rig.solve(pose, (rp, rr)), wh + (low_parts if down else [])); rp[1] -= low if low < 8 else 0
        elif down: low = _low(rig, rig.solve(pose, (rp, rr)), low_parts); rp[1] -= low * float(down(t)) if low > 0 else low
        for again in range((4 if down else 3) if feet and rig.legs else 0):
            m = _plant(rig, pose, (rp, rr), feet, t); short[0] = max(short[0], m) if k < .02 and not again else short[0]
            low = _low(rig, rig.solve(pose, (rp, rr)), shins)                            # knees stay out of the floor
            if low >= -.01 or fold: break
            rp[1] -= low
        for j, a in target.items(): pose[j] = np.asarray(pose.get(j, Z3), float) * (1 - k) + np.asarray(a, float) * k
        s = settle(t) if settle else 1.0 if wh and not early else 0; low = _low(rig, rig.solve(pose, (rp, rr)), wh if wh and not settle else [p for p in rig.parts if p not in skip])
        if low < 8 and not early: rp[1] -= low * s if low > 0 else low * (1 if (s or rig.base == "skirt" or not rig.legs) else 0)      # nothing to stand on but the body itself: that never sinks in
        if guard:
            for j in waists: lift_off_floor(rig, pose, (rp, rr), j, parts=[p for p in low_parts if p in _under(rig, j)])
            for j in arms_at: pose[j] = np.asarray(pose.get(j, Z3), float) + (arms_at[j] - pose.get(j, Z3)) * float(down(min(t + .03 * length, length)))      # a little ahead of the body, or it would come down on them
            for j in lifts if guard != "trunk" else ():
                was = {q: np.array(pose.get(q, Z3), float) for q in [j, *fold_away.get(j, ())]}
                for e in fold_away.get(j, ()):
                    ps = [p for p in _under(rig, e) if p in firm]
                    if ps and _low(rig, rig.solve(pose, (rp, rr)), ps) < 0: way[e] = clear_floor(rig, pose, (rp, rr), e, ps, way.get(e), least=True)
                if j not in necks: way[j] = clear_floor(rig, pose, (rp, rr), j, carried[j], way.get(j))
                else: lift_off_floor(rig, pose, (rp, rr), j, parts=carried[j])
                for q, a in was.items(): told(q, a, pose.get(q, Z3), t, "out of the floor") if pose.get(q) is not None else None
        if down and guard == "trunk" and arm_parts or down and guard is True and arm_parts:                                      # placed by hand, and a finger or an elbow is a little too low
            low = _low(rig, rig.solve(pose, (rp, rr)), [p for p in arm_parts if p in firm])
            if low < -.02:
                rp[1] += min(-low, .02 * rig.H) * float(down(t))
                if feet: _plant(rig, pose, (rp, rr), feet, t); fold_in(pose, t)
        if down:                                                                         # what could not be turned out of the floor lifts the body, and the legs follow
            low = _low(rig, rig.solve(pose, (rp, rr)), [p for p in firm if p not in arm_parts])
            if low < -.02:
                rp[1] -= low
                if feet: _plant(rig, pose, (rp, rr), feet, t); fold_in(pose, t)
        return [np.asarray(rp), np.asarray(rr), {j: np.asarray(a, float) for j, a in pose.items()}]
    if prone and getattr(rig, "hull", None): a, b, p = frame_(times[-1], "trunk"); arms_at = {**{j: turn_away(rig, p, (a, b), j) for j in necks}, **{j: lay_down(rig, p, (a, b), j) for j in hands}}
    if probe is not None: short[0] = 0.0; f = frame_(probe); return f, short[0]
    way.clear(); turned.clear(); times = [float(t) for t in times]; fr = [frame_(t) for t in times]; miss = short[0]
    if dang:
        swing(rig, fr, times, length, loop, dang)
        for why, turn in (("out of the body", lambda: keep_clear(rig, fr, times, loop, dang)), ("out of the floor", lambda: [_off_floor(rig, j, fr) for j in dang])):
            was = [{j: np.array(f[2].get(j, Z3), float) for j in dang} for f in fr]; turn()
            for t, a, f in zip(times, was, fr):
                for j in dang:
                    if np.abs(a[j] - f[2].get(j, Z3)).max() > 3: told(j, a[j], f[2][j], t, why)
        for t, f in zip(times, fr) if down else ():                                      # a body can come to lie on top of what hangs from it
            low = _low(rig, rig.solve(f[2], (f[0], f[1])), [p for p in rig.parts if p not in {q for j in ropes for q in _under(rig, j)} and p not in arm_parts])
            if low < -.03 and down(t) > 0:                                               # by the thickness of a strap or a hem, not by the length of a chain
                f[0] = f[0] - [0, max(low, -.05 * rig.H), 0]
                if feet: _plant(rig, f[2], (f[0], f[1]), feet, t); fold_in(f[2], t)
    for q in rig.ropes: q["clip"] = name; drag(rig, fr, times, length, loop, q, meta.get("groundSpeed", 0) if not meta.get("glides") else meta["groundSpeed"])
    J, wide = {}, {}
    for j in rig.order:
        L = np.array([rig.j[j]["limits"][x] for x in "xyz"], float); K = np.array([np.asarray(p.get(j, Z3), float) for _, _, p in fr]); J[j] = [[round(float(x), 2) + 0.0 for x in a] for a in np.clip(K, L[:, 0] - 9, L[:, 1] + 9)]
        for i, x in enumerate("xyz"):
            if K[:, i].min() < L[i, 0] - 9 or K[:, i].max() > L[i, 1] + 9: wide.setdefault(j, {})[x] = [round(float(K[:, i].min())), round(float(K[:, i].max()))]
    if turned: meta["turnedByKit"] = turned
    if wide: meta["askedFor"] = wide                                                     # what the pose wanted where the clip was cut off 9 degrees past the limit
    return dict(length=round(float(length), 4), loop=loop, times=[round(float(t), 4) for t in times], root=dict(position=[[round(float(x), 4) + 0.0 for x in f[0]] for f in fr], rotation=[[round(float(x), 2) + 0.0 for x in f[1]] for f in fr]), joints=J, **meta), miss


def drag(rig, fr, times, T, loop, rope, speed=0.0, hz=120, tight=16):
    """A rope, chain or train made with rig.rope(): it hangs from its first joint, is pulled along, slides over the floor and keeps out of the body.  Writes its joints into the frames, and adds keys to the clip wherever its links turn fast.
    A load at its end pulls the links along, a held end follows the part that holds it, a flat rope keeps its upper side up, and every clip but the walk starts in the first pose of the walk and comes back to it: see rig.rope for the settings."""
    N = rope["joints"]; n = len(N); P0 = np.array([rig.j[j]["pos"] for j in N] + [rope["end"]], float); R0 = np.diff(P0, axis=0); L = np.maximum(np.linalg.norm(R0, axis=1), 1e-3); R0 = R0 / L[:, None]; par = rig.j[rig.j[N[0]]["parent"]]["part"]; hull = getattr(rig, "hull", None) or {}; clip = rope.get("clip"); load, hold, guide = rope.get("load"), rope.get("hold"), rope.get("guide")
    up = np.array([0, 1.0, 0]); N0 = np.array([unit((up if abs(d[1]) < .8 else np.array([0, 0, 1.0])) - d * ((up if abs(d[1]) < .8 else np.array([0, 0, 1.0])) @ d)) for d in R0]).astype(float)      # the side of every link that faces up, or backwards where it hangs
    def half(i):                                                                         # half the thickness of a link
        if rope.get("thick"): return float(rope["thick"])
        h = hull.get(rig.j[N[i]]["part"])
        if h is None: return rig.j[N[i]]["r"]
        h = h - P0[i]; h = h[h @ R0[i] < .6 * L[i]] if load and i == n - 1 and (h @ R0[i] < .6 * L[i]).any() else h; return float(np.percentile(np.abs(h @ N0[i]) if rope.get("flat") else np.linalg.norm(np.cross(h, R0[i]), axis=1), 90))
    thick = np.array([half(i) for i in range(n)]); low = np.r_[thick[0], np.maximum(thick[1:], thick[:-1]), thick[-1]] + .02; weight = 1.0
    if load:                                                                             # its size: what lies round the free end
        h = hull.get(rig.j[N[-1]]["part"]); weight = max(float(load["weight"]), 1.0); far = np.linalg.norm(np.cross(h - P0[n], R0[-1]), axis=1)[(h - P0[n - 1]) @ R0[-1] > .5 * L[-1]] if h is not None else np.zeros(0); low[n] = (load.get("r") or (float(np.percentile(far, 90)) if len(far) else low[n])) + .02
    m = max(int(round(T * hz)), 2); dt = T / m; at = []; off = loose(rig) | {p for a in rig.arms for p in _under(rig, a["sh"])}; bodies = [b for b in (getattr(rig, "solid", None) or {}) if b not in off]; ctr = {b: rig.hull[b].mean(0) for b in bodies}; ts = np.linspace(0, T, m + 1)
    def frame_at(t): i = int(np.clip(np.searchsorted(times, t, "right") - 1, 0, len(times) - 2)); u = (t - times[i]) / (times[i + 1] - times[i]); a, b = fr[i], fr[i + 1]; return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, {j: np.asarray(a[2].get(j, np.zeros(3))) * (1 - u) + np.asarray(b[2].get(j, np.zeros(3))) * u for j in set(a[2]) | set(b[2])}]
    for t in ts: a, b, s = frame_at(t); at.append(rig.solve(s, (a, b)))
    hook = np.array([(W[par] @ np.append(P0[0], 1))[:3] for W in at]); hand = np.array([(W[hold[0]] @ np.append(hold[1], 1))[:3] for W in at]) if hold else None; rest = rope.get("rest") if rope.get("home", True) and not loop else None; fast = rope.get("top", 11.0) * dt; rec = np.zeros((m + 1, n + 1, 3)); w_ = np.ones(n + 1); w_[0] = 0; w_[n] = 0 if hold else 1 / weight
    pins = [{int(k): b2r(np.asarray(q, float)) for k, q in (guide(clip, float(t)) or {}).items()} if guide else {} for t in ts]

    def exact(p, i, rounds=8):                                                           # link lengths to the last digit, beginning at the hook; a link that would dip into the floor lies on it
        p = p.copy()
        for r in range(rounds if hold else 1):
            if hold and r < rounds - 1:
                p[n] = hand[i]
                for k in range(n - 1, 0, -1): d = p[k] - p[k + 1]; p[k] = p[k + 1] + d * L[k] / max(np.linalg.norm(d), 1e-9)
            p[0] = hook[i]
            for k in range(n):
                d = p[k + 1] - p[k]; q = p[k] + d * L[k] / max(np.linalg.norm(d), 1e-9)
                if q[1] < low[k + 1] and not (hold and k == n - 1):                      # turned up about the node before, sideways the same way
                    y = max(low[k + 1] - p[k][1], -L[k] * .999); h = np.array([d[0], 0, d[2]]); h = h / np.linalg.norm(h) if np.linalg.norm(h) > 1e-6 else np.array([0, 0, 1.0]); q = p[k] + h * np.sqrt(max(L[k] ** 2 - y * y, 0)) + [0, min(y, L[k]), 0]
                p[k + 1] = q
        return p
    if rest is not None: p = exact(rest, 0)
    else: p = P0 + (hook[0] - P0[0]); p = exact(p, 0) if hold else p
    q = p.copy()

    def push(p, W):                                                                      # nodes inside the body move away from its middle
        for b in bodies:
            lo, vox, g = rig.solid[b]; Q = (p[1:] - W[b][:3, 3]) @ W[b][:3, :3]; k = np.round((Q - lo) / vox).astype(int); ok = ((k >= 0) & (k < g.shape)).all(1); ins = np.zeros(n, bool); ins[ok] = g[tuple(k[ok].T)]
            for e in np.nonzero(ins)[0]:
                if not w_[e + 1]: continue
                d = p[e + 1] - (W[b][:3, :3] @ ctr[b] + W[b][:3, 3]); d[1] *= .3; p[e + 1] += d / max(np.linalg.norm(d), 1e-6) * vox * 1.5
    air = np.tile([.92, .97, .955], (n + 1, 1)) ** (90 * dt); air[n] = air[n] ** (1 / weight ** .5); slip = np.full(n + 1, .15); slip[n] = .15 if weight < 2 else .5
    for c, i in [(-1, 0)] * (hz if rest is None else 0) + [(c, i) for c in range(3 if loop else 1) for i in range(m + 1)]:
        if c > 0 and i == 0: continue                                                    # the first and the last key of a loop are the same moment
        if c == 0 and i == 0 and rest is not None: rec[0] = p; continue
        vel = np.clip(p - q, -fast, fast) * air; g = p[:, 1] <= low + .02; vel[g] = vel[g] * np.stack([slip[g], slip[g] * 0 + 1, slip[g]], 1) + np.array([0, 0, speed * dt]) * .85; q = p.copy(); p = p + vel + [0, -32 * dt * dt, 0]; pin = pins[i]; w = w_.copy(); w[list(pin)] = 0
        for r in range(tight):
            p[0] = hook[i]
            for k, x in pin.items(): p[k] = x
            if hold: p[n] = hand[i]
            for k in range(n):
                d = p[k + 1] - p[k]; e = max(np.linalg.norm(d), 1e-9); a, b = w[k], w[k + 1]
                if a + b: d = d * (e - L[k]) / e / (a + b); p[k] += d * a; p[k + 1] -= d * b
            if bodies and r % 4 == 3: push(p, at[i])
            f = slice(1, n if hold else None); p[f, 1] = np.maximum(p[f, 1], low[f])
        if c >= 0: rec[i] = p
    if loop: rec[0] = rec[m]
    k_ = np.array([1, 2, 3, 2, 1]) / 9; pad = np.concatenate([rec[-3:-1], rec, rec[1:3]] if loop else [rec[:1]] * 2 + [rec] + [rec[-1:]] * 2); soft = sum(a * pad[i:i + m + 1] for i, a in enumerate(k_))      # links that flicker at every step
    if not loop: soft[0] = rec[0]
    if rest is not None and clip != "death":                                             # home again: from the hook outwards, link after link, a little off the floor when it is far
        goal = exact(rest, m); far = np.linalg.norm(goal - soft[m], axis=1); D = min(max(.8, float(far.max()) / 7) if rope["home"] is True else float(rope["home"]), .6 * T)
        for i in range(m + 1):
            for k in range(1, n + 1): lag = .35 * D * k / n; s = float(ease(ts[i], T - D + lag, T - .35 * D + lag)); soft[i, k] = soft[i, k] * (1 - s) + goal[k] * s + [0, min(.22 * far[k], 1.2) * np.sin(np.pi * s) * (k < n or weight < 2), 0]
    rec = np.array([exact(p, i) for i, p in enumerate(soft)])
    if loop: rec[m] = rec[0]
    if hold: gap = float(np.linalg.norm(rec[:, n] - hand, axis=1).max()); gap > .05 and _note(rig, (clip, rope["name"]), "note: %s: the rope %s is %.1f studs too short to reach from its hook to %s at every moment: more or longer links, or less movement" % (clip, rope["name"], gap, hold[0]))

    def links(q, W, last):                                                               # node positions -> joint angles
        R = W[par][:3, :3]; out = []
        for k in range(n):
            d = q[k + 1] - q[k]; d = d / max(np.linalg.norm(d), 1e-9); a = R @ R0[k]; w = np.cross(a, d); s = np.linalg.norm(w); G = (axis_rot(w / s, np.degrees(np.arctan2(s, a @ d))) if s > 1e-7 else np.eye(3)) @ R
            if rope.get("flat"):                                                         # turned round its own length until the right side is up, the more the flatter it lies
                f = up - d * d[1]
                if np.linalg.norm(f) > .35: f = f / np.linalg.norm(f); u = G @ N0[k]; G = axis_rot(d, np.degrees(np.arctan2(np.cross(u, f) @ d, u @ f)) * float(ease(np.linalg.norm([d[0], d[2]]), .35, .75))) @ G
            e = to_euler(R.T @ G); e = min((c - 360 * np.round((c - last[k]) / 360) for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180]))), key=lambda c: float(np.abs(c - last[k]).sum())); out.append(e); R = G
        return np.array(out)
    E = []; last = np.zeros((n, 3))
    for i in range(m + 1): last = links(rec[i], at[i], last); E.append(last)
    E = np.array(E)
    if loop: E[m] = E[0] + 360 * np.round((E[m] - E[0]) / 360)
    ends = lambda W, K: _ends(W[par] @ np.append(P0[0], 1), W[par][:3, :3], K, R0, L)
    def near(t): x = min(max(t / dt, 0), m); i = min(int(x), m - 1); u = x - i; return E[i] * (1 - u) + E[i + 1] * u
    keys = [(float(t), near(t)) for t in times]; tol = max(.06, .012 * rig.H); i = 0
    while i < len(keys) - 1 and len(keys) < 40 * T + 60:                                 # a key more wherever straight lines between two keys lead a link astray
        (t0, a), (t1, b) = keys[i], keys[i + 1]; ins = [x for x in range(int(np.ceil(t0 / dt + .3)), int(np.floor(t1 / dt - .3)) + 1)]; bad = None
        for x in ins[:: max(len(ins) // 6, 1)]:
            u = (ts[x] - t0) / (t1 - t0); g = float(np.linalg.norm(ends(at[x], a * (1 - u) + b * u) - rec[x][1:], axis=1).max())
            if g > tol and (bad is None or g > bad[0]): bad = (g, x)
        if bad is None or t1 - t0 < 3 * dt: i += 1; continue
        keys.insert(i + 1, (float(ts[bad[1]]), E[bad[1]]))
    fresh = [(t, frame_at(t)) for t, _ in keys]; times[:] = [t for t, _ in keys]; fr[:] = [f for _, f in fresh]
    for f, (_, K) in zip(fr, keys): f[2].update({j: K[k].copy() for k, j in enumerate(N)})
    if loop: fr[-1][2].update({j: fr[0][2][j] + 360 * np.round((fr[-1][2][j] - fr[0][2][j]) / 360) for j in N})
    if clip == "walk": rope["rest"] = np.concatenate([hook[:1], ends(at[0], keys[0][1])])


def _ends(p, R, K, R0, L):
    """The far end of every link, from joint angles."""
    p = np.asarray(p, float)[:3]; out = []
    for a, d, s in zip(K, R0, L): R = R @ euler(a); p = p + R @ d * s; out.append(p)
    return np.array(out)


def _note(rig, key, text):
    """A remark that is printed once with the finished clips, however often a clip is tried."""
    rig.__dict__.setdefault("notes", {})[key] = text


def homeward(rig, A, walk, joints, lag=1.0, lead=0.0):
    """For chains, whips and trains that a script moves itself: the last `lag` seconds of clip A bring them into the first pose of the walk, one joint after the other from the hook outwards; with lead > 0 the first seconds start from there.  joints: from the hook to the tip.  walk: the finished walk clip.  Directions are blended in the creature's space, so the body may stand differently."""
    W0 = rig.solve(*sample(walk, 0)); part = [rig.j[j]["part"] for j in joints]; goal = [W0[p][:3, :3] for p in part]; T = A["length"]; n = len(joints); last = None; par = rig.j[rig.j[joints[0]]["parent"]]["part"]
    for i, t in enumerate(A["times"]):
        W = rig.solve({j: k[i] for j, k in A["joints"].items()}, (A["root"]["position"][i], A["root"]["rotation"][i])); up = W[par][:3, :3]; new = []
        for k, j in enumerate(joints):
            a = max(float(ease(t, T - lag * (1 - .4 * k / n), T - .4 * lag * (1 - k / n))), 1 - float(ease(t, .4 * lead * k / n, lead * (.6 + .4 * k / n))) if lead else 0.0); G = _slerp(W[part[k]][:3, :3], goal[k], a); e = to_euler(up.T @ G); q = np.array(A["joints"][j][i], float) if last is None else last[k]; new.append(min((c - 360 * np.round((c - q) / 360) for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180]))), key=lambda c: float(np.abs(c - q).sum()))); up = G
        last = new
        for j, e in zip(joints, new): A["joints"][j][i] = [round(float(x), 2) + 0.0 for x in e]
    return A


def _slerp(A, B, g):
    """The rotation g (0..1) of the way from A to B."""
    R = A.T @ B; a = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    if a < .05 or g <= 0: return A
    u = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a > 179: k = int(np.argmax(np.diag(R))); u = R[:, k] + np.eye(3)[k]
    return A @ axis_rot(u / np.linalg.norm(u), a * g)


def swing(rig, fr, times, T, loop, dang):
    """Damped pendulum for every dangling joint, driven by how its parent moves."""
    times = np.asarray(times, float); dt = 1 / 60; n = max(int(round(T / dt)), 2); ts = np.arange(n + 1) * T / n; hull = getattr(rig, "hull", None) or {}
    def frame_at(t):
        i = int(np.clip(np.searchsorted(times, t, "right") - 1, 0, len(times) - 2)); u = (t - times[i]) / (times[i + 1] - times[i]); a, b = fr[i], fr[i + 1]; return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, {j: a[2].get(j, np.zeros(3)) * (1 - u) + b[2].get(j, np.zeros(3)) * u for j in set(a[2]) | set(b[2])}
    for j in dang:
        q = rig.j[j]; d = {**dict(stiff=1.6, damp=.35, hang=0, max=35, gain=1.0), **q["dangle"]}; p = np.array(q["pos"], float); part = q["part"]; c = hull[part].mean(0) - p if part in hull else np.array([0, -1.0, 0]); ln = max(np.linalg.norm(c), .2); d0 = c / ln; par = rig.j[q["parent"]]["part"]; PP, RR = [], []
        for t in ts: a, b, s = frame_at(t); W = rig.solve(s, (a, b))[par]; PP.append((W @ np.append(p, 1))[:3]); RR.append(W[:3, :3])
        PP = np.array(PP); RR = np.array(RR); acc = np.gradient(np.gradient(PP, dt, axis=0), dt, axis=0); acc = np.clip(acc, -60, 60) * d["gain"]; w = 2 * np.pi * d["stiff"]; plumb = _plumb(RR, d0, d.get("plumb")); goal = lambda i: unit((RR[i] @ d0) * (1 - d["hang"]) + plumb[i] * d["hang"]) if d["hang"] else RR[i] @ d0; x = goal(0); vel = np.zeros(3); out = np.zeros((n + 1, 3))
        for rnd in range(4 if loop else 1):
            for i in range(n + 1):
                if not (loop and rnd and i == 0):
                    for _ in range(2): h = dt / 2; f = w * w * (goal(i) - x) - 2 * d["damp"] * w * vel - acc[i] / ln; vel = vel + f * h; vel = vel - x * (vel @ x); x = unit(x + vel * h)
                y = RR[i].T @ x; ax = np.cross(d0, y); s = np.linalg.norm(ax); ang = np.degrees(np.arctan2(s, d0 @ y)); out[i] = to_euler(axis_rot(ax / s, min(ang, d["max"]))) if s > 1e-6 else 0
        if loop: k = np.linspace(0, 1, n + 1)[:, None]; out = out + (out[0] - out[-1]) * k ** 4
        lim = np.array([[q["limits"][a][0], q["limits"][a][1]] for a in "xyz"], float)
        for i, t in enumerate(times): fr[i][2][j] = np.clip(np.array([np.interp(t, ts, out[:, a]) for a in range(3)]) + fr[i][2].get(j, 0), lim[:, 0], lim[:, 1])


def _plumb(RR, d0, straight=None):
    """Which way a part that hangs freely points: as sculpted while the body is upright, so flared panels keep their flare; it turns with the body but does not tip with it.  straight=True: always straight down."""
    if straight: return np.tile([0, -1.0, 0], (len(RR), 1))
    out = []; y = 0.0
    for R in RR:
        f = R @ [0, 0, -1.0]
        if np.hypot(f[0], f[2]) > .35: y = np.degrees(np.arctan2(-f[0], -f[2]))
        out.append(euler((0, y, 0)) @ d0)
    return np.array(out)


def keep_clear(rig, fr, times, loop, dang, step=4.0, rate=70.0):
    """Swinging parts are turned outwards, by the smallest angle that does it, wherever they would hang inside the trunk or a leg.  rig.add(..., dangle=dict(clear=False)) switches it off for one joint."""
    solid, skin = getattr(rig, "solid", None), getattr(rig, "skin", None)
    if not solid or not skin: return
    arms = {p for a in rig.arms for p in _under(rig, a["sh"])}; loose = {p for j in dang for p in _under(rig, j)}; times = np.asarray(times, float); mid = np.r_[times, (times[1:] + times[:-1]) / 2]
    def inside(M, P, b):
        lo, vox, g = solid[b]; q = np.round((P @ M[:3, :3].T + M[:3, 3] - lo) / vox).astype(int); ok = ((q >= 0) & (q < g.shape)).all(-1); out = np.zeros(ok.shape, bool); r = q[ok]; out[ok] = g[r[:, 0], r[:, 1], r[:, 2]]; return out
    for j in dang:
        q = rig.j[j]; part = q["part"]; par = rig.j[q["parent"]]["part"]; bodies = [b for b in solid if b not in arms and b not in loose and b != part]
        if q["dangle"].get("clear", True) is False or part not in skin or part in arms or not bodies: continue
        P = skin[part]; J = np.array(q["pos"], float); P0 = P[np.linalg.norm(P - J, axis=1) > .25 * np.linalg.norm(P - J, axis=1).max()]; free = {b: ~inside(np.eye(4), P0, b) for b in bodies}; lim = np.array([[q["limits"][a][0], q["limits"][a][1]] for a in "xyz"], float)
        def pose_at(t):
            i = int(np.clip(np.searchsorted(times, t, "right") - 1, 0, len(times) - 2)); u = (t - times[i]) / (times[i + 1] - times[i]); a, b = fr[i], fr[i + 1]; return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, {k: a[2].get(k, np.zeros(3)) * (1 - u) + b[2].get(k, np.zeros(3)) * u for k in set(a[2]) | set(b[2])}
        far = float(np.linalg.norm(P0 - J, axis=1).max()); mid_ = {b: solid[b][0] + solid[b][1] * np.array(solid[b][2].shape) / 2 for b in bodies}; rad = {b: solid[b][1] * float(np.linalg.norm(solid[b][2].shape)) / 2 for b in bodies}
        def hits(W, a): M = W[par] @ about(euler(a), J); return sum(int((inside(I @ M, P0, b) & free[b]).sum()) for b, I in W["near"])
        todo = []
        for t in mid:
            a, b, s = pose_at(t); W = dict(rig.solve(s, (a, b))); a0 = np.asarray(s.get(j, np.zeros(3)), float); at = (W[par] @ np.append(J, 1))[:3]; W["near"] = [(b, np.linalg.inv(W[b])) for b in bodies if np.linalg.norm(W[b][:3, :3] @ mid_[b] + W[b][:3, 3] - at) < far + rad[b]]
            if W["near"] and hits(W, a0) > .05 * len(P0): todo.append((t, W, a0))
        if not todo: continue
        best = None
        for ax, sg in ((0, 1), (0, -1), (2, 1), (2, -1)):
            need = []; left = 0
            for t, W, a0 in todo:
                n, k0 = 0.0, None
                for k in np.arange(step, 61, step):
                    a = a0.copy(); a[ax] = np.clip(a[ax] + sg * k, *lim[ax]); h = hits(W, a)
                    if k0 is None or h < k0: n, k0 = k, h
                    if h <= .05 * len(P0) or a[ax] in lim[ax]: break
                need.append(n); left += max(k0 / len(P0) - .05, 0)
            cost = left / len(todo) * 600 + .6 * max(need) + .4 * float(np.mean(need))      # one point that still touches in one frame is no reason to swing the whole part to the other side
            if best is None or cost < best[0]: best = (cost, ax, sg, np.array(need))
        _, ax, sg, need = best; at = np.array([t for t, *_ in todo]); T = times[-1]
        for i, t in enumerate(times):
            dt = np.abs(at - t); dt = np.minimum(dt, T - dt) if loop else dt; gap = (times[min(i + 1, len(times) - 1)] - times[max(i - 1, 0)]) / 2; w = float((need - rate * np.maximum(dt - gap, 0)).max())
            if w > 0: a = np.array(fr[i][2].get(j, np.zeros(3)), float); a[ax] = np.clip(a[ax] + sg * w, *lim[ax]); fr[i][2][j] = a


def sample(A, t):
    """Play a clip back the way game code does: linear between keys.  -> pose, root"""
    ts = np.array(A["times"]); t = t % A["length"] if A["loop"] else min(max(t, 0), A["length"]); i = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2)); u = (t - ts[i]) / (ts[i + 1] - ts[i]); f = lambda k: tuple(np.array(k[i]) * (1 - u) + np.array(k[i + 1]) * u); return {n: f(k) for n, k in A["joints"].items()}, (f(A["root"]["position"]), f(A["root"]["rotation"]))


def fit(make, rig, name):
    """make(sink, reach) -> clip, miss.  Until every foot reaches its place the movement gets smaller, and the hips a little lower when a leg is too short, or a little higher when it is folded as far as it goes."""
    sink, reach, best = 0.0, 1.0, None
    for _ in range(9):
        A, miss = make(sink, reach); fold = getattr(miss, "fold", False)
        if best is None or miss < best[1]: best = (A, miss)
        if miss < .012: break
        sink = max(sink - .030 * leg_len(rig), -.10 * leg_len(rig)) if fold else sink + .030 * leg_len(rig); reach *= .94
    A, miss = best
    if miss >= .02 and getattr(miss, "fold", False): a, b = max(((np.linalg.norm(np.subtract(rig.j[l["low"]]["pos"], rig.j[l["up"]]["pos"])), np.linalg.norm(np.subtract(rig.j[l["foot"]]["pos"], rig.j[l["low"]]["pos"]))) for l in rig.legs), key=lambda q: abs(q[0] - q[1])); print("   note: %s: a leg would have to fold %.2f studs closer than it can (thigh %.1f, shin %.1f studs).  Raise the hips, lift the feet less, or make thigh and shin more alike; a smaller stride does not help" % (name, miss, a, b))
    elif miss >= .02: print("   note: %s: a leg is %.2f studs short of its target; use a smaller stride or a lower hip" % (name, miss))
    return A


def leg_len(rig): return float(np.mean([rig.j[l["up"]]["pos"][1] for l in rig.legs])) if rig.legs else rig.H * .36
def scale(rig): return leg_len(rig) / (3.1 if rig.base == "quad" else 3.95 if rig.base == "biped" else 4.6)
def slow(rig): return float(np.clip(scale(rig), .5, 2.6)) ** .5
def grid(T, *marks, n=None):
    """Key times: an even spread plus extra keys round fast moments: (start, end) or a single time."""
    n = n or max(26, int(np.ceil(T * 8)))                                                    # long clips need more keys, or planted feet creep between them
    return np.unique(np.round(np.concatenate([np.linspace(0, T, n)] + [np.linspace(*q, 9) if np.ndim(q) else np.array([q]) for q in marks]), 4))


HALF_PLAYER = .75                                                                        # studs added to every hit radius, so a player is hurt when his edge is touched, not only his middle


def _strikes(rig, A, t, parts):
    """Outermost points of the given parts or single meshes at time t."""
    if not getattr(rig, "hull", None): return np.zeros((1, 3))
    W = rig.solve(*sample(A, t)); one = getattr(rig, "mesh_hull", {}); P = []; parts = [parts] if isinstance(parts, str) else parts; odd = [p for p in parts if p not in rig.hull and p not in one and p not in rig.parts]
    assert not odd, "there is no part or mesh called %s to strike with.  Parts: %s.  Meshes that ride on a part: %s" % (", ".join(odd), ", ".join(rig.hull), ", ".join(n for n in one if n not in rig.hull) or "none")
    for p in parts:
        b, q = (p, rig.hull[p]) if p in rig.hull else one[p] if p in one else (None, None)
        if b: P.append(q @ W[b][:3, :3].T + W[b][:3, 3])
    assert P, "none of these parts has a mesh yet: %s" % ", ".join(parts); return np.concatenate(P)


def _round(P, n=300):
    """Smallest circle round points (x, z). -> centre, radius"""
    c = P.mean(0)
    for i in range(1, n): q = P[np.argmax(((P - c) ** 2).sum(1))]; c = c + (q - c) / (i + 1)
    return c, float(np.sqrt(((P - c) ** 2).sum(1).max()))


def _swept(Q, axis, most):
    """The circle that fits the ground a swing passes over.  Q: points (x, z) of the striking parts all through the swing, axis: the middle of the body.
    A swing that goes all the way round gets a circle round the body.  Any other gets the circle that covers most of the ground between body and tip while it leaves out what the swing does not reach, above all behind the creature.  -> centre, radius"""
    d = Q - axis; n = 36; b = ((np.degrees(np.arctan2(d[:, 0], -d[:, 1])) + 360) % 360 // (360 / n)).astype(int) % n; r = np.hypot(*d.T); reach = np.zeros(n); np.maximum.at(reach, b, r); hit = reach > .35 * reach.max(); gap = hit | np.roll(hit, 1) & np.roll(hit, -1)
    if gap.mean() >= .83: return axis, float(min(np.percentile(reach[hit], 75), most))
    reach = np.where(hit, reach, np.where(gap, (np.roll(reach, 1) + np.roll(reach, -1)) / 2, 0)); h = max(reach.max() / 14, .2); g = np.arange(-reach.max() * 1.6, reach.max() * 1.6 + h, h); X, Z = np.meshgrid(g, g); X, Z = X.ravel(), Z.ravel(); a = ((np.degrees(np.arctan2(X, -Z)) + 360) % 360 // (360 / n)).astype(int) % n; swept = np.hypot(X, Z) <= reach[a]
    w = np.where(swept, 1.0, np.where(Z > 0, -.9, -.45)); best = None                     # a player who is hit from nowhere is worse than one who gets away
    for cx in g[::2]:
        for cz in g[::2]:
            e = np.hypot(X - cx, Z - cz); o = np.argsort(e); s = np.cumsum(w[o]); i = int(s[: np.searchsorted(e[o], most) + 1].argmax()) if e.min() < most else 0
            if best is None or s[i] > best[0]: best = (float(s[i]), cx, cz, float(e[o][i]))
    return axis + np.array(best[1:3]), best[3]


def mark_hit(rig, A, t, parts, radius=None, window=None, into=None, path=None, at=None):
    """Writes hitPoint, hitRadius and hitReach (in the creature's own space) for the blow at time t.  parts: what strikes: names of rig parts ("RightHand": with everything it carries) or of single meshes ("Weapon_Mace").
    A blow on the spot (slam, bite, stomp): hitPoint is the middle of the lowest .5 studs of those parts at time t, or, when that makes the circle much larger than it has to be (long jaws that point down, two arms of different length, wings that clap shut), the middle of everything that strikes.  A swing (path=True, chosen when the hit window is longer than .4 s): the circle that fits the ground it passes over; a swing right round the body gives a circle round the body.
    hitRadius: how far round hitPoint a player is hurt: the striking parts where they land (less than 3 studs above the lowest point), or the ground of a swing, plus half a player.
    at: the middle by hand, in the creature's own space (Roblox axes): (x, y, z), or (x, z) on the ground.  hitRadius is then measured from there.
    hitReach: only how far forward of the creature's centre the blow gets; it is not a radius.  into: a dict to write to instead of the clip (see second_hit)."""
    P = _strikes(rig, A, t, parts); o = A if into is None else into; c = P[P[:, 1] < P[:, 1].min() + .5].mean(0); w = o["hitWindow"] = [round(float(x), 3) for x in (window or o.get("hitWindow") or (max(t - .06, 0), min(t + .12, A["length"])))]; top = c[1] + 5.5; R = 0.0; most = max(7.0, .62 * rig.H)
    if path is None: path = w[1] - w[0] > .4
    W = [_strikes(rig, A, u, parts) for u in np.linspace(max(w[0], 0), min(w[1], A["length"]), 25 if path else 7)]
    if at is not None: c = np.array([at[0], at[1] if len(at) > 2 else c[1], at[-1]], float)
    if path and at is not None:
        q = np.concatenate(W); q = q[q[:, 1] < max(5.5, q[:, 1].min() + .5)]; R = float(np.percentile(np.hypot(q[:, 0] - c[0], q[:, 2] - c[2]), 75))
    elif path and getattr(rig, "hull", None):
        Q = np.concatenate(W); tops = max(5.5, min(q[:, 1].min() for q in W) + .5); Q = Q[Q[:, 1] < tops]; root = rig.j[rig.order[0]]; m = (rig.solve(*sample(A, t))[root["part"]] @ np.append(root["pos"], 1))[[0, 2]]      # what passes over a player's head does not count
        if len(Q) > 4: m, R = _swept(Q[:, [0, 2]], m, most); c = np.array([m[0], c[1], m[1]])
    if not R:
        G = [q[(q[:, 1] < c[1] + 3) & (q[:, 2] < max(c[2] + 1.0, 0) + 1e-6)] if len(q) > 4 else q for q in [P] + W[-3:]]      # where the blow has landed, not the way there; low enough to hit anyone, and not the shoulder behind it
        for q in G:
            if len(q): R = max(R, float(np.percentile(np.hypot(q[:, 0] - c[0], q[:, 2] - c[2]), 80)))
        G = np.concatenate(G)
        if at is None and len(G) > 4:                                                    # the lowest points can be the far end of something long: then the middle of all of it makes a smaller circle
            m, _ = _round(G[:, [0, 2]]); r = float(np.percentile(np.hypot(*(G[:, [0, 2]] - m).T), 90))
            if r < .75 * R: c, R = np.array([m[0], c[1], m[1]]), r
    o["hitPoint"] = [round(float(x), 2) for x in c]; o["hitRadius"] = round(float(radius if radius is not None else np.clip(R, .5, most) + HALF_PLAYER), 2); o["hitReach"] = round(float(-min(q[:, 2].min() for q in ([P] + W if path else [P]))), 2); o["hitParts"] = [parts] if isinstance(parts, str) else list(parts); return A


def room(rig, A):
    """How much space a clip needs, in studs: width (its middle has to pass, so twice the farther side), ahead and behind (from its middle), height."""
    lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    for t in np.linspace(0, A["length"], max(int(A["length"] * 16), 12)):
        W = rig.solve(*sample(dict(A, loop=False), t))
        for p, P in rig.hull.items():
            if p in W: q = P @ W[p][:3, :3].T + W[p][:3, 3]; lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0))
    return dict(width=round(float(2 * max(-lo[0], hi[0])), 1), ahead=round(float(-lo[2]), 1), behind=round(float(hi[2]), 1), height=round(float(hi[1]), 1))


def in_reach(rig, A):
    """For a swing: a long arm may still be out at the side at hitTime, while the hit area lies in front.  Then hitTime moves to the moment in the hit window at which the arm is nearest to hitPoint; otherwise nothing changes."""
    if not getattr(rig, "hull", None): return A
    c = np.array(A["hitPoint"])[[0, 2]]; near = lambda t: float(np.hypot(*(_strikes(rig, A, t, A["hitParts"])[:, [0, 2]] - c).T).min())
    if near(A["hitTime"]) > A["hitRadius"] - .1: A["hitTime"] = round(float(min(np.linspace(*A["hitWindow"], 41), key=near)), 3)
    return A


def second_hit(rig, A, t, parts, window=None, radius=None, path=None, at=None):
    """A second blow in the same clip: written to A["secondHit"] with the same fields as the first (hitTime, hitWindow, hitPoint, hitRadius, hitReach).  Further blows go to the list A["moreHits"].  The other settings are those of mark_hit."""
    w = [round(float(x), 3) for x in (window or (t - .06, t + .10))]; o = dict(hitTime=round(float(t), 3), hitWindow=w); mark_hit(rig, A, t, parts, radius, w, o, path, at)
    if "secondHit" in A: A.setdefault("moreHits", []).append(o)
    else: A["secondHit"] = o
    return A


def blows(A):
    """Every blow of a clip: the clip itself, its secondHit and its moreHits.  -> [(name, dict)]"""
    return ([("", A)] if "hitTime" in A else []) + ([("secondHit", A["secondHit"])] if isinstance(A.get("secondHit"), dict) else []) + [("moreHits %d" % (i + 1), q) for i, q in enumerate(A.get("moreHits", []))]


def fill_hits(rig, anims):
    """Attacks written by hand may lack hitPoint, hitReach or hitRadius: work them out from the part that is nearest to the given hitPoint, or else from the head, hand, foot or weapon that moves fastest.  -> notes"""
    out = []; body = {p for l in rig.legs for k in ("up", "low") for p in [rig.j[l[k]]["part"]]}; still = set(trunk(rig)) if rig.heads or rig.arms else set()                       # a head, hand or foot strikes, not the chest it hangs on
    for n, A in anims.items():
        for w, o in blows(A):
            t = o.get("hitTime", o.get("time"))
            if t is None or not getattr(rig, "hull", None) or all(k in o for k in ("hitPoint", "hitRadius")): continue
            o.setdefault("hitTime", t)
            if "hitWindow" not in o: o["hitWindow"] = o.get("window") or [round(max(t - .06, 0), 3), round(min(t + .12, A["length"]), 3)]
            W1, W0 = rig.solve(*sample(A, t)), rig.solve(*sample(A, max(t - .08, 0))); at = lambda W, p: rig.hull[p] @ W[p][:3, :3].T + W[p][:3, 3]
            if "hitPoint" in o: c = np.array(o["hitPoint"], float); parts = [min((p for p in rig.hull if p not in body), key=lambda p: np.linalg.norm(at(W1, p) - c, axis=1).min())]; had = dict(hitPoint=o["hitPoint"], **({"hitReach": o["hitReach"]} if "hitReach" in o else {}))
            else: parts = [o["part"]] if o.get("part") in rig.hull else [max([p for p in rig.hull if p not in body and p not in still] or [p for p in rig.hull if p not in body], key=lambda p: float(np.linalg.norm(at(W1, p).mean(0) - at(W0, p).mean(0)) - .1 * at(W1, p)[:, 2].min()))]; had = {}
            r = o.get("hitRadius"); mark_hit(rig, A, t, parts, r, o["hitWindow"], o); o.update(had); out.append("note: %s%s: %s worked out from %s: hitPoint %s, hitRadius %.2f.  Check them, or call motion.mark_hit yourself" % (n, " " + w if w else "", "hitRadius" if had else "hitPoint and hitRadius", parts[0], o["hitPoint"], o["hitRadius"]))
    return out


# ================================================================ walks
def walk(rig, pace=1.1, stride=1.0, lift=1.0, bob=1.0, sway=1.0, neck=None, head=2, jaw=-6, speed=None, **kw):
    """Heavy walk for any base.  pace > 1 is slower, stride is step length, lift is foot height, sway is body roll.  neck, head: how the head is carried (degrees).
    A boss whose arms would swing wider than the 12 stud gates carries them closer to the body: tuck, 0..12 degrees, found by itself."""
    make = lambda **k: dict(quad=_walk_quad, biped=_walk_biped, multi=_walk_multi, skirt=_glide)[rig.base](rig, pace, stride, lift, bob, sway, neck, head, jaw, speed, **{**kw, **k})
    A = make()
    if rig.base != "quad" and "tuck" not in kw and rig.arms and getattr(rig, "hull", None):
        for tuck in (4, 8, 12):
            if not 11.6 < wide(rig, A) or wide(rig, make_ := make(tuck=tuck)) >= wide(rig, A): break
            A = make_
    return A


def wide(rig, A):
    """How wide a gate must be for the creature to pass through its middle during clip A."""
    out = 0.0
    for t in np.linspace(0, A["length"], 25):
        W = rig.solve(*sample(A, t)); out = max([out] + [float(np.abs(P @ W[p][0, :3] + W[p][0, 3]).max()) for p, P in rig.hull.items() if p in W])
    return 2 * out


def _step(rig, l, t, T, sweep, duty, lift, heel, centre=0.0, out=0.0):
    """One foot: slides back at ground speed while planted, swings forward in an arc."""
    u = (t / T - l["phase"]) % 1; z0 = -sweep / 2 + centre
    if u < duty: w = u / duty; return roll(rig, l, (l["side"] * out, 0, z0 + sweep * w), heel * ease(w, .70, 1.0))
    w = (u - duty) / (1 - duty); k = w * w * (3 - 2 * w); o, p = roll(rig, l, (l["side"] * out, 0, z0 + sweep * (1 - k)), heel * (1 - ease(w, 0, .38))); o = o + [0, lift * np.sin(np.pi * w) ** .9, 0]; p = p - .6 * heel * np.sin(np.pi * ease(w, 0, .75)) * (1 - w) + 6 * np.sin(np.pi * ease(w, .55, 1))
    if (h := (getattr(rig, "hull", None) or {}).get(l["part"])) is not None:             # the tip of a stiff sole comes off the floor at once instead of scraping along it for the first tenth of a second
        A = np.array(rig.j[l["foot"]]["pos"], float); gap = float(((h - A) @ euler((p, 0, 0)).T)[:, 1].min() + A[1] + o[1]); o = o + [0, max(min(.16 * lift, 2.2 * lift * w) - gap, 0) * (1 - ease(w, .45, .75)), 0]
    return o, p


def _mild(rig, body):
    """The kit's own clips swing the tail; one with narrow limits only gets as far as it goes."""
    if "Tail" not in rig.j or rig.j["Tail"].get("dangle"): return body
    L = np.array([rig.j["Tail"]["limits"][x] for x in "xyz"], float)

    def body_(t):
        q = body(t)
        if "Tail" in q: q["Tail"] = np.clip(np.asarray(q["Tail"], float), L[:, 0], L[:, 1])
        return q
    return body_


def _steps(rig, T, name="FootDown"): return [dict(t=round((l["phase"] % 1) * T, 3), name=name, part=l["part"]) for l in rig.legs]


def _walk_quad(rig, pace, stride, lift, bob, sway, neck, head, jaw, speed, duty=.63, lead=.10):
    L = scale(rig); T = 1.3 * slow(rig) * pace; nk = -7 if neck is None else neck
    if rig.wheels:
        r = rig.wheels[0]["radius"]; T = 2 * np.pi * r / (speed or 2.4 * slow(rig) / pace); T = T / max(1, round(T / 2.6)) if 0 else T
        def body(t):
            a = 2 * np.pi * t / T; d = dict(pos=(0, .03 * L * abs(np.sin(3 * a)), 0), rot=(.6 * np.sin(3 * a), 0, 1.4 * sway * np.sin(2 * a)), Spine=(1.2 * np.sin(3 * a + 1), 2 * np.sin(a), 0), Neck=(nk + 3 * np.sin(2 * a), 5 * np.sin(a), 0), Head=(head + 3 * np.sin(2 * a - .7), 4 * np.sin(a - .6), 3 * np.sin(a)), Jaw=(jaw - 5 * (1 + np.sin(3 * a)), 0, 0)); d.update({w["joint"]: (-360 * t / T * r / w["radius"], 0, 0) for w in rig.wheels}); return d
        return bake(rig, "walk", T, np.linspace(0, T, 37), body, None, True, groundSpeed=round(2 * np.pi * r / T, 3), stridePerCycle=round(2 * np.pi * r, 3), events=[dict(t=0.0, name="WheelTurn")])[0]

    def make(sink, reach):
        sw = 2.25 * L * stride * reach; c = {True: -.36 * L * reach, False: .30 * L * reach}
        def body(t):
            a = 2 * np.pi * (t / T - lead); y = -(.18 * L + sink) - .09 * L * bob * np.cos(2 * (a - .55)); r = 4.2 * sway
            return dict(pos=(.10 * L * sway * np.sin(a + .2), y, 0), rot=(1.6 * np.sin(2 * a), 3 * np.cos(a - .4), -r * np.sin(a + .2)), Spine=(1.8 * np.sin(2 * a + 1.2), -5.5 * np.cos(a - .4), 1.1 * r * np.sin(a + .2)), Neck=(nk + 3.6 * np.sin(2 * a - .8), -2.5 * np.cos(a - .4), 1.5 * np.sin(a)),
                        Head=(head + 3.2 * np.sin(2 * a - 1.5), -2.5 * np.cos(a - .9), 2.2 * np.sin(a - .5)), Jaw=(jaw - 4 * (1 + np.sin(2 * a - 1.9)), 0, 0), Tail=(4 * np.sin(2 * a), 9 * np.sin(a - 1), 0), ArmR=(8 + 6 * np.cos(a), 0, 8), ArmL=(8 - 6 * np.cos(a), 0, 8), ElbowR=(30, 0, 0), ElbowL=(30, 0, 0))
        return bake(rig, "walk", T, np.linspace(0, T, 33), _mild(rig, body), lambda l, t: _step(rig, l, t, T, sw, duty, .55 * L * lift, 24, c["Front" in l["name"]]), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T, "PawDown"))
    return fit(make, rig, "walk")


def _walk_biped(rig, pace, stride, lift, bob, sway, neck, head, jaw, speed, duty=.62, tuck=0):
    L = scale(rig); T = 1.75 * slow(rig) * pace; nk = 7 if neck is None else neck

    def make(sink, reach):
        sw = 2.7 * L * stride * reach
        def body(t):
            a = 2 * np.pi * t / T; c2 = np.cos(2 * (a - .63)); s = np.sin(a - .38)
            return dict(pos=(-.28 * L * sway * s, -(.30 * L + sink) - .11 * L * bob * c2, 0), rot=(-3 + 1.2 * c2, 7 * np.cos(a), 4 * sway * s), Waist=(-9 - 1.5 * np.cos(2 * a - 2.2), (-12 + .7 * tuck) * np.cos(a), (-6.5 + .4 * tuck) * sway * s), Neck=(nk + 2 * np.cos(2 * a - 2.8), 5 * np.cos(a), 3 * s), Head=(head - 2, 0, 0), Jaw=(jaw, 0, 0),
                        ArmL=(6 - 22 * np.cos(a - .25), 0, 12 - tuck), ElbowL=(24 - 9 * np.cos(a - .6), 0, 0), WristL=(6, 0, 0), ArmR=(6 + 22 * np.cos(a - .25), 0, 12 - tuck), ElbowR=(24 + 9 * np.cos(a - .6), 0, 0), WristR=(6, 0, 0))
        return bake(rig, "walk", T, np.linspace(0, T, 33), body, lambda l, t: _step(rig, l, t, T, sw, duty, .55 * L * lift, 28, .10 * L, .08 * L), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T))
    return fit(make, rig, "walk")


def _walk_multi(rig, pace, stride, lift, bob, sway, neck, head, jaw, speed, duty=.70, tuck=0):
    L = scale(rig); T = 2.3 * slow(rig) * pace; nk = 5 if neck is None else neck

    def make(sink, reach):
        sw = .60 * rig.size["reach"] * stride * reach
        def body(t):
            a = 2 * np.pi * t / T; return dict(pos=(.10 * L * sway * np.sin(a), -(.10 * L + sink) + .07 * L * bob * np.cos(2 * a), 0), rot=(1.2 * np.sin(2 * a), 2.5 * np.sin(a), 2.2 * sway * np.sin(a)), Waist=(-6 + 1.5 * np.sin(2 * a + 1), -5 * np.sin(a), -3 * np.sin(a)), Neck=(nk + 2 * np.sin(2 * a), 4 * np.sin(a), 0), Head=(head, 0, 2 * np.sin(a)), Jaw=(jaw, 0, 0),
                                               ArmR=(12 + 7 * np.sin(a), 0, 12 - tuck), ArmL=(12 - 7 * np.sin(a), 0, 12 - tuck), ElbowR=(34 + 6 * np.sin(a - .5), 0, 0), ElbowL=(34 - 6 * np.sin(a - .5), 0, 0), WristR=(4, 0, 0), WristL=(4, 0, 0))
        return bake(rig, "walk", T, np.linspace(0, T, 41), body, lambda l, t: _step(rig, l, t, T, sw, duty, .55 * L * lift, 0), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T))
    return fit(make, rig, "walk")


def _glide(rig, pace, stride, lift, bob, sway, neck, head, jaw, speed, tuck=0):
    U = rig.H / 11; T = 3.2 * pace; nk = 4 if neck is None else neck; g = speed or 2.8 * stride * U ** .5 / pace
    if rig.wheels: round_ = 2 * np.pi * rig.wheels[0]["radius"] / g; T = round_ * max(1, round(T / round_))      # whole turns, so that the loop closes

    def body(t):
        a = 2 * np.pi * t / T; return dict(pos=(.10 * U * sway * np.sin(a), .05 * U * bob * (1 + np.sin(2 * a)), 0), rot=(-1.5 + .8 * np.sin(2 * a), 5 * np.sin(a), 1.6 * sway * np.sin(a + .6)), Waist=(-5 + 2.5 * np.sin(2 * a + .8), -8 * np.sin(a), -4 * np.sin(a + .6)), Neck=(nk + 2 * np.sin(2 * a + 1.5), 6 * np.sin(a + .5), 4 * np.sin(a)), Head=(head, 0, 0), Jaw=(jaw, 0, 0),
                                           ArmR=(24 + 9 * np.sin(a), 0, 22 - 1.5 * tuck + 5 * np.sin(2 * a)), ArmL=(24 + 9 * np.sin(a + 2.2), 0, 22 - 1.5 * tuck + 5 * np.sin(2 * a + 1)), ElbowR=(48 + 10 * np.sin(a - .6), 0, 0), ElbowL=(48 + 10 * np.sin(a + 1.6), 0, 0), WristR=(-18 + 8 * np.sin(a - 1.2), 0, 0), WristL=(-18 + 8 * np.sin(a + 1), 0, 0), Hem=(2.5 * np.sin(2 * a + 2), 5 * np.sin(a - .8), 3 * np.sin(a)))
    return bake(rig, "walk", T, np.linspace(0, T, 33), body, None, True, groundSpeed=round(g, 3), stridePerCycle=round(g * T, 3), glides=True, events=[])[0]


# ================================================================ dog clips
def bite(rig, pace=1.15, reach=1.0, neck=None, rear=17, rear_head=-8, gape=46, shake=7):
    """Lunging bite.  Sinks back with the jaws opening (long, readable), throws itself forward, snaps, shakes, recovers.  rear: how high the neck is thrown back."""
    L = scale(rig); p = pace * slow(rig); n0 = -7 if neck is None else neck; h0 = 3; T = 2.6 * p; up, hit = 1.05 * p, 1.32 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        r = L * reach * rc
        def feet(l, t):
            t = t / p
            if "Front" not in l["name"]: return roll(rig, l, Z3, float(curve(t, [(0, 0), (1.05, 0), (1.30, 26), (1.75, 22), (2.4, 0)])[0]))
            d = 0.0 if l["side"] > 0 else .05; go = float(curve(t, [(1.08 + d, 0), (1.30 + d, 1.2), (1.95 + d, 1.2), (2.35 + d, 0)])[0]); y = .55 * bump(t, 1.08 + d, 1.32 + d) + .42 * bump(t, 1.95 + d, 2.35 + d); return np.array([0, y * L, -go * r]), 14 * bump(t, 1.08 + d, 1.32 + d) - 6 * bump(t, 1.95 + d, 2.35 + d)

        def body(t):
            s = 1.2 * np.sin(t * 43) * ease(t, .55 * p, .8 * p) * (1 - ease(t, 1.02 * p, 1.08 * p)); w = shake * np.sin((t - 1.4 * p) * 26) * ease(t, 1.36 * p, 1.42 * p) * (1 - ease(t, 1.65 * p, 1.95 * p)); y = -.10 * L - sink
            q = tracks(t, pos=k([(0, (0, y, 0)), (.75, (0, y - .42 * L, .62 * r)), (1.05, (0, y - .47 * L, .70 * r)), (1.32, (0, y - .06 * L, -1.22 * r), "in"), (1.60, (0, y - .22 * L, -1.15 * r)), (1.95, (0, y - .18 * L, -.95 * r)), (2.6, (0, y, 0))]), rot=k([(0, 0), (.75, -5), (1.05, -6), (1.26, 7), (1.36, -4), (1.75, -5), (2.6, 0)]), Spine=k([(0, 0), (.8, 7), (1.05, 8), (1.30, -9), (1.8, -3), (2.6, 0)]),
                       Neck=k([(0, n0), (.8, rear), (1.05, rear + 2), (1.28, n0 + 5), (1.40, n0 - 6), (1.95, n0 - 8), (2.6, n0)]), Head=k([(0, h0), (.8, rear_head), (1.05, rear_head + 2), (1.26, 17), (1.40, h0 - 6), (1.95, h0 + 1), (2.6, h0)]), Jaw=k([(0, -6), (.45, -10), (1.0, -.74 * gape), (1.26, -gape), (1.33, 1), (1.75, 0), (2.6, -6)]), Tail=k([(0, 0), (.9, 26), (1.3, -10), (2.6, 0)]))
            q["rot"] = q["rot"] + [0, s, 0]; q["Head"] = q["Head"] + [0, 0, w]; return q
        return bake(rig, "bite", T, grid(T, (up, 1.45 * p), hit), _mild(rig, body), feet if rig.legs else None, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.26 * p, 3), round(1.45 * p, 3)], events=[dict(t=round(.30 * p, 3), name="Growl"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "bite"); return mark_hit(rig, A, hit, [rig.j[h["head"]]["part"] for h in rig.heads])


def howl(rig, pace=1.1, neck=None, up=34, up_head=33, crouch=1.0, gape=40):
    """Sinks on its haunches, throws the head back and howls.  up, up_head: how far the neck and head tip back."""
    L = scale(rig); p = pace * slow(rig) ** .5; n0 = -7 if neck is None else neck; T = 3.6 * p

    def make(sink, rc):
        def body(t):
            u = t / p; k = float(curve(u, [(0, 0), (1.1, 1), (2.7, 1), (3.6, 0)])[0]); s = np.sin(t * 31) * ease(u, 1, 1.3) * (1 - ease(u, 2.4, 2.7)); c = k * crouch * rc
            return dict(pos=(0, -.10 * L - sink - .16 * L * c, .34 * L * c), rot=(13 * c, 0, 0), Spine=(-13 * c, 0, 0), Neck=(n0 + up * k + .5 * s, 0, 0), Head=(3 + up_head * k + .8 * s, 0, 0), Jaw=curve(u, [(0, -6), (.8, -8), (1.25, -gape), (2.5, -gape * .9), (2.9, -8), (3.6, -6)]), Tail=(-22 * k, 0, 0))
        return bake(rig, "howl", T, np.linspace(0, T, 28), _mild(rig, body), (lambda l, t: (np.zeros(3), 0)) if rig.legs else None, events=[dict(t=round(1.2 * p, 3), name="HowlStart"), dict(t=round(2.6 * p, 3), name="HowlEnd")])
    return fit(make, rig, "howl")


# ================================================================ boss attacks
A0, E0, W0 = (6, 0, 12), 24, 6


def _foot_step(rig, side, back, t0, t1, t2, t3, heel=0.0, h0=0, h1=0, h2=0):
    """feet() for a biped that steps one foot back (+) between t0 and t1 and returns it between t2 and t3; everyone else keeps their feet planted."""
    L = scale(rig)
    def feet(l, t):
        if rig.base != "biped": return np.zeros(3), 0
        k = float(curve(t, [(t0, 0), (t1, 1), (t2, 1), (t3, 0)])[0]) if l["side"] == side else 0.0; y = .5 * L * (bump(t, t0, t1) + bump(t, t2, t3)) if l["side"] == side else 0.0; o, p = roll(rig, l, (l["side"] * .25 * L * k, 0, back * L * k), heel * float(curve(t, [(h0, 0), (h1, 1), (h2, 1), (h2 + .6, 0)])[0]) if heel and l["side"] == side else 0); return o + [0, y, 0], p
    return feet


def slam(rig, arm="Right", pace=1.0, wind=1.75, hold=.75, bend=1.0, turn=1.0, high=165, hammer=None):
    """Overhead slam.  arm: "Right", "Left" or "Both".  wind: seconds of wind-up.  The arm comes down until the hand or weapon meets the floor, and the trunk bends further if it cannot reach.
    hammer: the hand holds something that points forward while the arm hangs (worked out from Weapon_ parts riding on that hand); the wrist then brings its head down.
    A boss without arms rears up and stomps (four legs) or drops its whole weight instead."""
    if not rig.arms: return stomp(rig, pace) if rig.base == "quad" else stomp(rig, pace, "slam")
    p = pace * (rig.H / 11) ** .5; m = 1 if arm != "Left" else -1; both = arm == "Both"; up = wind * p; hit = up + .27 * p; rel = hit + hold * p; T = rel + 1.55 * p; L = scale(rig) * dict(biped=1, quad=.35, multi=.4, skirt=.45)[rig.base]; tw = 0 if both else turn * m * (.45 if rig.base == "multi" else 1); side = "R" if m > 0 else "L"; oth = "L" if m > 0 else "R"; ham = any(rig.j[a["wr"]]["part"] in getattr(rig, "held", ()) for a in rig.arms if both or a["side"] == m) if hammer is None else hammer; af, wf, bend = (28, -74, bend * .8) if ham else (16, 20, bend)

    def make(sink, rc, more=0.0):
        r = L * rc; B = min(33 * bend + more, 64); B = min(B, 34) if rig.base == "multi" else B; low_ = (.66 + (.024 if rig.base == "biped" else .012 if rig.base == "multi" else 0) * more) * L
        def body(t):
            y = -.30 * L - sink; f = 15 * bend + .35 * more if rig.base == "biped" else 6 + .15 * more
            q = tracks(t, pos=[(0, (0, y, 0)), (.45 * up, (.12 * m * r, y - .20 * L, .45 * r)), (up, (.10 * m * r, y + .02 * L, .70 * r)), (hit, (0, y - low_, -.60 * r), "in"), (rel, (0, y - low_, -.55 * r)), (T, (0, y, 0))], rot=[(0, 0), (up, (7, -18 * tw, 0)), (hit, (-f, 10 * tw, 0), "in"), (rel, (-f, 9 * tw, 0)), (T, 0)],
                       Waist=[(0, -8), (.45 * up, (3, -12 * tw, 0)), (up, (16, -22 * tw, 0)), (hit, (-B, 13 * tw, 0), "in"), (rel, (-B, 12 * tw, 0)), (T, -8)], Neck=[(0, 7), (up, (-5, 26 * tw, 0)), (hit, (20 + .4 * more, -7 * tw, 0), "in"), (rel, (22 + .4 * more, -6 * tw, 0)), (T, 7)], Jaw=[(0, -6), (up, -30), (hit, -8), (T, -6)])
            on = tracks(t, Arm=[(0, A0), (.25 * up, (-14, 0, 24)), (.55 * up, (60, 0, 34)), (.85 * up, (high - 12, 0, 14)), (up, (high, 0, 8)), (hit, (af + f + B, 0, -4), "in"), (rel, (af + f + B, 0, -4)), (rel + .6 * p, (52, 0, 16)), (T, A0)], Elbow=[(0, E0), (.55 * up, 74), (up, 62), (hit, 8, "in"), (rel, 8), (rel + .6 * p, 48), (T, E0)], Wrist=[(0, W0), (.5 * up, -30), (up, 10), (hit, wf, "in"), (rel, wf), (rel + .6 * p, wf * .3), (T, W0)])
            off = on if both else tracks(t, Arm=[(0, A0), (.5 * up, (46, 0, 14)), (up, (60, 0, 26)), (hit, (-26, 0, 42), "in"), (rel, (-20, 0, 36)), (T, A0)], Elbow=[(0, E0), (up, 12), (hit, 30), (rel, 34), (T, E0)], Wrist=[(0, W0), (up, -18), (hit, 14), (T, W0)])
            for k in ("Arm", "Elbow", "Wrist"): q[k + side] = on[k]; q[k + oth] = off[k]
            return q
        return bake(rig, "slam", T, grid(T, (up, hit + .1 * p), hit), body, _foot_step(rig, m if not both else 1, .95, .12 * up, .52 * up, rel + .3 * p, rel + .95 * p), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(hit - .06 * p, 3), round(hit + .12 * p, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=round(up, 3), name="Swing"), dict(t=round(hit, 3), name="Slam"), dict(t=round(rel, 3), name="Release"), dict(t=round(T, 3), name="Recovered")])
    hands = sum((_under(rig, a["sh"]) for a in rig.arms if both or a["side"] == m), []); A = None
    for more in (0, 8, 16, 24, 32):                                                         # bend further until the blow reaches the floor
        A = fit(lambda s, r: make(s, r, more), rig, "slam"); low = _low(rig, rig.solve(*sample(A, hit)), hands)
        if low < .25 or not getattr(rig, "hull", None): break
    else: print("   note: slam: the blow stops %.1f studs above the floor.  To hit the ground give it longer arms, a weapon or a lower waist" % low)
    W = rig.solve(*sample(A, hit)); each = [_under(rig, a["sh"]) for a in rig.arms if both or a["side"] == m]; down = [_low(rig, W, q) for q in each]        # with several arms on a side only those that come right down strike
    return mark_hit(rig, A, hit, sum((q for q, y in zip(each, down) if y < min(down) + 1.2), []))


def sweep(rig, arm="Left", pace=1.0, wind=1.5, lift=72, turn=1.0):
    """Wide sideways swing at chest height.  arm: "Left" or "Right" (it travels across the front).  lift: how high the arm is held out."""
    if not rig.arms: return bite(rig, pace * 1.15) if rig.base == "quad" and rig.heads else stomp(rig, pace, "sweep")
    p = pace * (rig.H / 11) ** .5; m = 1 if arm == "Right" else -1; up = wind * p; end = up + .72 * p; T = end + 1.6 * p; L = scale(rig) * dict(biped=1, quad=.3, multi=.4, skirt=.4)[rig.base]; mid = (up + end) / 2; s, o = ("R", "L") if m > 0 else ("L", "R"); q3 = lambda x, y, z=0: (x, y * m * turn, z * m)

    def make(sink, rc):
        r = L * rc
        def body(t):
            y = -.30 * L - sink; q = tracks(t, pos=[(0, (0, y, 0)), (up, (.35 * m * r, y - .40 * L, .25 * r)), (mid, (0, y - .62 * L, 0)), (end, (-.40 * m * r, y - .55 * L, -.30 * r)), (T, (0, y, 0))], rot=[(0, 0), (up, q3(0, -14, -2)), (end, q3(0, 13, 2)), (T, 0)], Waist=[(0, -8), (up, q3(-6, -36, -6)), (mid, q3(-10, 2, -8)), (end, q3(-13, 40, -5)), (end + .5 * p, q3(-11, 36, -2)), (T, -8)], Neck=[(0, 7), (up, q3(2, 26)), (end, q3(6, -20)), (T, 7)], Jaw=[(0, -6), (up, -26), (end, -8), (T, -6)])
            q.update({"Arm" + s: curve(t, [(0, A0), (.35 * up, (0, 6, 36)), (up, (0, -26, lift)), (mid, (0, 20, lift + 3)), (end, (0, 56, lift - 2)), (end + .45 * p, (4, 48, lift * .75)), (T, A0)]), "Elbow" + s: curve(t, [(0, E0), (up, 38), (mid, 6), (end, 12), (T, E0)]), "Wrist" + s: curve(t, [(0, W0), (up, -20), (mid, 8), (T, W0)]), "Arm" + o: curve(t, [(0, A0), (up, (32, 0, 18)), (end, (-28, 0, 28)), (T, A0)]), "Elbow" + o: curve(t, [(0, E0), (up, 36), (T, E0)])}); return q
        return bake(rig, "sweep", T, grid(T, (up, end), mid), body, _foot_step(rig, m, .7, .15 * up, .6 * up, end + .5 * p, end + 1.1 * p), windUpEnds=round(up, 3), hitTime=round(mid, 3), hitWindow=[round(up + .1 * p, 3), round(end, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=round(up, 3), name="Swing"), dict(t=round(end, 3), name="SwingEnd"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "sweep"); return in_reach(rig, mark_hit(rig, A, mid, sum((_under(rig, a["sh"]) for a in rig.arms if a["side"] == m), []), path=True))


def stomp(rig, pace=1.0, name="stomp", rise=1.0):
    """Four legs: rears up and crashes down on the front feet.  Anything else: crouches, heaves up and drops."""
    L = scale(rig); p = pace * slow(rig); up = 1.45 * p; hit = 1.80 * p; T = 3.6 * p; quad = rig.base == "quad" and rig.legs

    def make(sink, rc):
        a = 26 * rise * rc
        def feet(l, t):
            if not quad or "Front" not in l["name"]: return np.zeros(3), 0
            k = float(curve(t, [(.55 * p, 0), (up, 1), (hit, 0, "in")])[0]); return np.array([0, 2.1 * L * rise * rc * k, -.55 * L * k]), -34 * k
        def body(t):
            y = -.12 * L - sink; return tracks(t, pos=[(0, (0, y, 0)), (.5 * p, (0, y - .42 * L, .25 * L)), (up, (0, y + (.85 if quad else .10) * L * rise * rc, .55 * L * rc)), (hit, (0, y - .30 * L, 0), "in"), (hit + .5 * p, (0, y - .24 * L, 0)), (T, (0, y, 0))], rot=[(0, 0), (.5 * p, -4), (up, a if quad else 6), (hit, -3, "in"), (T, 0)], Spine=[(0, 0), (up, -10), (hit, 4, "in"), (T, 0)], Waist=[(0, -6), (up, 14), (hit, -26, "in"), (T, -6)], Neck=[(0, -4), (up, 12), (hit, -16, "in"), (T, -4)], Head=[(0, 3), (up, 6), (hit, 12), (T, 3)], Jaw=[(0, -6), (up, -36), (hit, -4), (T, -6)], ArmR=[(0, A0), (up, (110, 0, 30)), (hit, (20, 0, 30), "in"), (T, A0)], ArmL=[(0, A0), (up, (110, 0, 30)), (hit, (20, 0, 30), "in"), (T, A0)], ElbowR=[(0, E0), (up, 50), (T, E0)], ElbowL=[(0, E0), (up, 50), (T, E0)], Tail=[(0, 0), (up, -24), (hit, 18), (T, 0)])
        return bake(rig, name, T, grid(T, (up, hit + .1 * p), hit), _mild(rig, body), feet if rig.legs else None, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(hit - .04 * p, 3), round(hit + .12 * p, 3)], events=[dict(t=round(up, 3), name="Swing"), dict(t=round(hit, 3), name="Slam"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, name); return mark_hit(rig, A, hit, [l["part"] for l in rig.legs] or rig.parts[:1])


def stagger(rig, pace=1.0, back=1.0):
    """Knocked back, sags with the weak spot open, then straightens.  The longest opening for the players: 1.5 to 2.6 s."""
    p = pace * (rig.H / 11) ** .5 if rig.base != "quad" else pace * slow(rig); T = 3.5 * p; L = scale(rig) * dict(biped=1, quad=.45, multi=.45, skirt=1)[rig.base] * back; k = lambda q: [(a * p, *b) for a, *b in q]; ex = [round(1.5 * p, 3), round(2.6 * p, 3)]

    def make(sink, rc):
        r = L * rc
        def feet(l, t):
            if rig.base != "biped": return np.zeros(3), 0
            u = t / p; a, b, D, c, d = (.12, .52, 1.20, 2.70, 3.05) if l["side"] > 0 else (.55, .98, .80, 3.05, 3.42); g = float(curve(u, [(a, 0), (b, 1), (c, 1), (d, 0)])[0]); return np.array([l["side"] * .25 * r * g, .5 * L * (bump(u, a, b) + .8 * bump(u, c, d)), D * r * g]), 8 * bump(u, a, b)
        def body(t):
            y = -.28 * L - sink; br = 1.6 * np.sin(t * 6) * ease(t, 1.4 * p, 1.7 * p) * (1 - ease(t, 2.5 * p, 2.8 * p)); arm = lambda s: k([(0, A0), (.22, (46, 0, 58)), (.6, (22, 0, 60)), (1.05, (30, 0, 32)), (1.6, (22, 0, 24 + s)), (2.6, (21, 0, 24 + s)), (3.5, A0)])
            q = tracks(t, pos=k([(0, (0, y, 0)), (.18, (0, y + .08 * L, .30 * r)), (.55, (.12 * r, y - .18 * L, .95 * r)), (1.0, (-.10 * r, y - .42 * L, 1.15 * r)), (1.6, (0, y - .60 * L, 1.0 * r)), (2.6, (0, y - .56 * L, .90 * r)), (3.5, (0, y, 0))]), rot=k([(0, 0), (.18, (9, 6, 0)), (.55, (11, 9, -4)), (1.0, (4, -6, 4)), (1.6, -8), (2.6, -7), (3.5, 0)]), Spine=k([(0, 0), (.25, (-8, 6, 0)), (1.0, (6, -8, 4)), (1.8, 4), (3.5, 0)]), Waist=k([(0, -8), (.18, (20, 12, 0)), (.55, (17, 14, 5)), (1.0, (2, -8, -4)), (1.6, -20), (2.6, -18), (3.5, -8)]),
                       Neck=k([(0, 5), (.14, -10), (.45, (24, 10, 6)), (1.0, (8, -14, -6)), (1.6, -20), (2.5, -16), (3.0, 10), (3.5, 5)]), Jaw=k([(0, -6), (.3, -30), (1.5, -14), (2.6, -12), (3.5, -6)]), ArmR=arm(0), ArmL=arm(8), ElbowR=k([(0, E0), (.22, 44), (.6, 30), (1.05, 42), (1.6, 28), (2.6, 28), (3.5, E0)]), ElbowL=k([(0, E0), (.22, 40), (.6, 30), (1.05, 60), (1.6, 40), (2.6, 40), (3.5, E0)]), WristR=k([(0, W0), (.3, -26), (1.6, 10), (3.5, W0)]), WristL=k([(0, W0), (.3, -22), (1.6, 12), (3.5, W0)]), Tail=k([(0, 0), (.3, 30), (1.2, -20), (3.5, 0)]))
            q["Waist"] = q["Waist"] + [br, 0, 0]; return q
        return bake(rig, "stagger", T, grid(T, (0, .6 * p), *([(.5 * p, 1.1 * p)] if rig.base == "quad" else [])), _mild(rig, body), feet if rig.legs else None, weakSpotOpen=ex, events=[dict(t=0.0, name="Hit"), dict(t=ex[0], name="WeakSpotOpen"), dict(t=ex[1], name="WeakSpotClosing"), dict(t=round(T, 3), name="Recovered")])
    return fit(make, rig, "stagger")


# ================================================================ deaths
def death(rig, pace=1.0, lean=None, slide=None, side=None, pose=None):
    """Staggers, the legs give way, the body comes down and stays lying on its own shape; the last pose is held.  Until `legsGiveWay` (seconds, written to the clip) planted feet do not move at all.
    Dogs: sink on to the belly, the paws slide out by at most `slide` studs.  Two legs: down on the knees, then forward on to the chest.  Skirts: tip over the front edge of the hem.  Many legs: the body drops between the feet and the trunk folds forward.
    lean: final sideways roll in degrees.
    side="Right" or "Left" (four legs): it falls over on to that side and its legs come to lie on the floor.  pose={joint: angles}: where ears, wings, ruffs and the like end up.  A dog whose legs do not fit under its belly falls on its side by itself; side=False keeps it on its belly."""
    if rig.base == "quad" and side: return _within(rig, *_death_side(rig, pace, side, pose))[0]
    assert not side, "side= is for bodies on four legs; use lean= for the others"
    A = dict(quad=_death_quad, biped=_death_biped, skirt=_death_skirt, multi=_death_multi)[rig.base](rig, pace, lean, slide)[0]
    if rig.base == "quad" and rig.legs and getattr(rig, "hull", None):
        if max((np.abs(np.diff(np.array(A["joints"][l[k]]), axis=0)).max() for l in rig.legs for k in ("up", "low", "foot")), default=0) > 45: no_flip(rig, A)
        if _low(rig, rig.solve(*sample(dict(A, loop=False), A["length"])), [l["part"] for l in rig.legs]) < -.05 or min(_low(rig, rig.solve(*sample(dict(A, loop=False), t)), [l["part"] for l in rig.legs]) for t in A["times"]) < -.12: soles_up(rig, A)
        if side is None and lean is None and (bad := _unwell(rig, A)) > .05:
            B = min((_within(rig, *_death_side(rig, pace, q, pose))[0] for q in ("Right", "Left")), key=lambda B: _unwell(rig, B))
            if _unwell(rig, B) < .6 * bad: _note(rig, "death", "note: death: its legs do not fit under its belly, so it falls on its side (death=dict(side=False) keeps it on its belly, side=\"Left\" or \"Right\" chooses the side)"); A = B
    return A


def _splay(rig, amount, turn=lambda t: 0.0):
    """feet(): planted, then sliding outwards by `amount(t)` studs.  turn(t): degrees by which the knees of a dog fall outwards."""
    def feet(l, t):
        d = np.array(rig.j[l["foot"]]["pos"], float); c = np.array(rig.j[rig.order[0]]["pos"], float); d = d - c; d[1] = 0
        if rig.base == "quad": d = np.array([.6 * l["side"], 0, -1.0 if "Front" in l["name"] else 1.0])
        k = turn(t) * l["side"]; return d / max(np.linalg.norm(d), 1e-6) * amount(t), 0, -.4 * k, -k if "Front" in l["name"] else k
    return feet


def _fold_legs(rig, W, S):
    """Where the feet have to slide so that a body lying on its belly fits between its own legs.  W: the parts with the trunk on the floor.  Every leg is tried on its own.  -> {leg: (sideways, forward (-) or back, heel lifted, knee fallen outwards)}"""
    out = {}
    for l in rig.legs:
        A = np.array(rig.j[l["foot"]]["pos"], float); js = [l["up"], l["low"], l["foot"]]; ps = [rig.j[j]["part"] for j in js]; Wp = W[rig.j[rig.j[l["up"]]["parent"]]["part"]]; at = [np.array(rig.j[j]["pos"], float) for j in js]; L = [np.array([rig.j[j]["limits"][x] for x in "xyz"], float) for j in js]; fr = "Front" in l["name"]; s = l["side"]; best = None; h = rig.hull.get(ps[2])
        for a in (.02, .10, .18, .27):
            for f in (0, .10, .20, .30):
                if np.hypot(a, f) * S > .92: continue                                    # the feet may slide one stud
                for heel in (0, 20, 45, 70):
                    o, x = roll(rig, l, np.array([a * s, 0, -f if fr else f]) * S, heel)
                    for tw in (0, 12, 24, 36, 48, 60):
                        w = tw * s; R = euler((0, -.4 * w, 0)) @ euler((x, 0, 0)); goal = A + o
                        if h is not None: goal[1] += max(0.0, -.03 - (((h - A) @ R.T)[:, 1].min() + goal[1]))
                        q, m = solve_leg(rig, l, Wp, goal, R, None, -w if fr else w); M = Wp; low = 9.0; over = 0.0
                        for j, p, c, lim in zip(js, ps, at, L):
                            M = M @ about(euler(q[j]), c); e = np.asarray(q[j], float); over += float((np.maximum(lim[:, 0] - e, 0) + np.maximum(e - lim[:, 1], 0)).sum())
                            if p in rig.hull and p != ps[2]: low = min(low, float((rig.hull[p] @ M[1, :3]).min() + M[1, 3]))
                        c = 8 * max(-.02 - low, 0) + (.3 if over > .05 else 0) + .06 * over + 5 * m + .25 * f + .25 * abs(a - .10) + .002 * tw + .002 * heel
                        if best is None or c < best[0]: best = (c, a * S, (-f if fr else f) * S, heel, tw)
        out[l["name"]] = best[1:]
    return out


def _lie(rig, way, g):
    """feet() for the places found by _fold_legs, g(t): 0..1"""
    def feet(l, t):
        u, s = g(t), l["side"]; a, f, heel, tw = way[l["name"]]; o, q = roll(rig, l, np.array([a * s, 0, f]) * u, heel * u); w = tw * s * u; return o, q, -.4 * w, -w if "Front" in l["name"] else w
    return feet


def _within(rig, A, miss, most=7):
    """The few degrees by which a falling leg passes its limits are taken off: a foot that is sliding anyway moves a little differently."""
    for l in rig.legs:
        for j in (l["up"], l["low"], l["foot"]):
            L = np.array([rig.j[j]["limits"][x] for x in "xyz"], float); K = np.array(A["joints"][j]); C = np.clip(K, L[:, 0], L[:, 1])
            if 0 < np.abs(K - C).max() <= most: A["joints"][j] = [[round(float(x), 2) + 0.0 for x in a] for a in C]
    return A, miss


def _over(rig, pose):
    """Degrees by which a pose leaves the joint limits, all joints together."""
    return float(sum(max(rig.j[j]["limits"][x][0] - a[i], a[i] - rig.j[j]["limits"][x][1], 0) for j, a in pose.items() for i, x in enumerate("xyz")))


def _head_down(rig, body, T, feet, g):
    """Neck and head channels for the last pose of a death that lay the head on the floor instead of leaving it in the air.  Ears are left to fold by themselves."""
    (a, b, q), _ = bake(rig, "death", T, [T], body, feet if rig.legs else None, down=g, probe=T, guard="trunk"); h = min(rig.heads, key=lambda h: 0 if h["neck"] else 1); n, hd = h["neck"], h["head"]; joint = n or hd; off = loose(rig) | {p for e in ears(rig, joint) for p in _under(rig, e)}; ps = [p for p in _under(rig, joint) if p in rig.hull and p not in off]; ch = body(T); n0, h0 = np.asarray(ch["Neck"], float), np.asarray(ch["Head"], float); best = None; q = dict(q); m = np.array([1, h["side"], h["side"]])
    if not ps: return {}
    Ln, Lh = (rig.j[j]["limits"]["x"] if j else (0, 0) for j in (n, hd))
    for x in np.unique(np.clip(np.r_[n0[0], np.arange(-60, 41, 10)], *Ln)) if n else [0]:
        for y in np.unique(np.clip(np.r_[h0[0], np.arange(-50, 56, 10)], *Lh)):
            for z in (h0[2], h0[2] * .4, 0):                                             # a long muzzle cannot always lie on its cheek
                if n: q[n] = np.array([x, n0[1], n0[2]]) * m
                q[hd] = (np.array([y, h0[1], z]) if n else np.array([y, h0[1], z])) * m; W = rig.solve(q, (a, b)); H = [rig.hull[p] @ W[p][1, :3] + W[p][1, 3] for p in ps]; low = min(float(e.min()) for e in H); c = float(np.mean([e.mean() for e in H])) + 8 * max(-.01 - low, 0) + .004 * (abs(x - n0[0]) + abs(y - h0[0]) + .5 * abs(z - h0[2]))
                if best is None or c < best[0]: best = (c, x, y, z)
    _, x, y, z = best; return dict(Neck=(float(x), n0[1], n0[2]), Head=(float(y), h0[1], float(z))) if n else dict(Neck=(0, 0, 0), Head=(float(y), h0[1], float(z)))


def _leg_axes(rig, l):
    """The knee's axis and the one across it, as solve_leg uses them."""
    h = np.array(l["hinge"], float); return h, np.cross(h, [0, 1.0, 0])


def lay_legs(rig, pose, root, stood=None, tries=3):
    """For a body that lies on its side, its back or its belly with the trunk already on the floor: turns every leg until all of it rests on the floor, with the paws as close as possible to where they stood and the legs beside each other instead of inside each other.
    -> {joint: angles}, (sideways, back) by which the body should be moved so that the paws end nearest to where they stood"""
    hull = rig.hull; Lg = leg_len(rig); out = {}; line = {}; W0 = rig.solve({}); foot = lambda l, M: (M @ np.append(rig.j[l["foot"]]["pos"], 1))[:3]; at0 = {l["name"]: np.array(rig.j[l["foot"]]["pos"], float) for l in rig.legs}; shift = np.zeros(3); W = rig.solve(pose, root)
    def order(l): return float((W[rig.j[l["up"]]["part"]] @ np.append(rig.j[l["up"]]["pos"], 1))[1])                                   # from the bottom up: first the legs that lie on the floor, then those that fall over them
    legs = sorted((l for l in rig.legs if all(rig.j[l[k]]["part"] in hull for k in ("up", "low", "foot"))), key=order); r_ = {l["name"]: [float(rig.j[l[k]]["r"]) for k in ("up", "low", "foot")] for l in legs}
    for again in range(tries):
        for l in legs:
            js = [l["up"], l["low"], l["foot"]]; ps = [rig.j[j]["part"] for j in js]; c = [np.array(rig.j[j]["pos"], float) for j in js]; lim = [np.array([rig.j[j]["limits"][x] for x in "xyz"], float) for j in js]; Wp = W[rig.j[rig.j[l["up"]]["parent"]]["part"]]; h, n = _leg_axes(rig, l); best = None; rest = [line[q["name"]] for q in legs if q is not l and q["name"] in line]; H = [np.c_[hull[p], np.ones(len(hull[p]))] for p in ps]; toe = c[2] + [0, -c[2][1], -l["toe"]]

            def cost(a, b, k, d):
                R = [axis_rot(h, a) @ axis_rot(n, b), axis_rot(h, k), axis_rot(h, d)]; e = [to_euler(q) for q in R]; over = sum(float((np.maximum(m[:, 0] - x, 0) + np.maximum(x - m[:, 1], 0)).sum()) for x, m in zip(e, lim)); M = Wp; ys = []; Ms = []
                for q, p in zip(R, c): M = M @ about(q, p); Ms.append(M)
                ys = [(q @ m[1]) for q, m in zip(H, Ms)]; low = min(float(y.min()) for y in ys); up = float(np.mean([y.mean() for y in ys[1:]])); A, K, F_, E = ((m @ np.append(p, 1))[:3] for m, p in ((Ms[0], c[0]), (Ms[1], c[1]), (Ms[2], c[2]), (Ms[2], toe))); P = np.concatenate([A + (K - A) * np.linspace(.35, 1, 5)[:, None], K + (F_ - K) * np.linspace(.2, 1, 5)[:, None], F_ + (E - F_) * np.linspace(.4, 1, 3)[:, None]]); near = 0.0
                for Q, q in rest: near += max(0.0, .8 * (r_[l["name"]][1] + q) - float(np.sqrt(((P[:, None] - Q[None]) ** 2).sum(2)).min()))
                g = foot(l, Ms[2]) - at0[l["name"]] - shift; return 14 * max(-.02 - low, 0) + 2.2 * max(up, 0) + 1.2 * max(float(ys[2].min()) - .03, 0) + 4 * near + .22 * float(np.hypot(g[0], g[2])) * (again > 0) + .05 * over + .004 * abs(a) + .003 * abs(k) + .003 * abs(d) + .002 * abs(b), e, P
            grid_ = [(a, b, k, d) for a in range(-45, 46, 15) for b in range(-20, 81, 20) for k in range(-75, 76, 25) for d in (-30, 0, 30)] if again == 0 else []
            for q in grid_ + ([(a, -b, k, d) for a, b, k, d in grid_ if b > 20]) if not l.get("_lay") else [l["_lay"]]:
                x = cost(*q)
                if best is None or x[0] < best[0]: best = (*x, q)
            for step in (10, 5, 2.5):                                                    # downhill from the best of the grid
                moved = True; turns = 0
                while moved and turns < 12:
                    moved = False; turns += 1
                    for i in range(4):
                        for sg in (step, -step):
                            q = list(best[3]); q[i] += sg; x = cost(*q)
                            if x[0] < best[0] - 1e-4: best = (*x, tuple(q)); moved = True
            l["_lay"] = best[3]; out.update({j: tuple(float(np.clip(round(float(x), 1), *m)) for x, m in zip(e, L)) for j, e, L in zip(js, best[1], lim)}); line[l["name"]] = (best[2], r_[l["name"]][1])
        now = rig.solve({**pose, **{j: np.array(a) for j, a in out.items()}}, root); shift = np.mean([foot(l, now[l["part"]]) - at0[l["name"]] for l in legs], 0) if legs else np.zeros(3)
    [l.pop("_lay", None) for l in rig.legs]; return out, (float(shift[0]), float(shift[2]))


def rest_on_floor(rig, pose, root, joint, parts=None, axes="xyz", most=70, step=14, firm=.004):
    """Angles for one joint (a neck, a tail, an ear) that let what it carries come down on to the floor without going into it, as near to the given pose as possible."""
    off = loose(rig); ps = parts or [p for p in _under(rig, joint) if p in rig.hull and p not in off] or [p for p in _under(rig, joint) if p in rig.hull]; a0 = np.array(pose.get(joint, Z3), float); L = np.array([rig.j[joint]["limits"][x] for x in "xyz"], float)
    if not ps: return a0
    W = rig.solve(pose, root); par = W[rig.j[rig.j[joint]["parent"]]["part"]]; own = rig.j[joint]["part"]; rel = {p: np.linalg.inv(W[own]) @ W[p] for p in ps}; J = rig.j[joint]["pos"]; H = {p: np.c_[rig.hull[p], np.ones(len(rig.hull[p]))] for p in ps}

    def cost(a): M = par @ about(euler(a), J); y = [H[p] @ (M @ rel[p])[1] for p in ps]; return 9 * max(-.01 - min(float(q.min()) for q in y), 0) + float(np.mean([q.mean() for q in y])) + 1.0 * max(min(float(q.min()) for q in y), 0) + firm * float(np.abs(a - a0).sum())
    best = (cost(a0), a0); g = lambda i: np.unique(np.clip(a0[i] + np.arange(-most, most + 1, step), *L[i])) if "xyz"[i] in axes else [a0[i]]
    for x in g(0):
        for y in g(1):
            for z in g(2):
                a = np.array([x, y, z], float); c = cost(a)
                if c < best[0]: best = (c, a)
    for s in (step / 2, step / 4, step / 8):
        for _ in range(4):
            for i in range(3):
                for sg in (s, -s):
                    if "xyz"[i] in axes: a = best[1].copy(); a[i] = np.clip(a[i] + sg, *L[i]); c = cost(a); best = (c, a) if c < best[0] else best
    return best[1]


def _death_side(rig, pace, side, pose=None, spine=None):
    """Four legs: one last snarl, the front sinks, then the whole weight goes over on to one side; the legs come to lie on the floor, the head drops last."""
    s = 1 if side in ("Right", "right", 1) else -1; p = 1.2 * pace * slow(rig); T = 3.9 * p; a, b = 1.05, 2.05; L = scale(rig); k_ = lambda q: [(x * p, *y) for x, *y in q]; extra = {j: np.asarray(x, float) for j, x in (pose or {}).items()}; low_ = trunk(rig); hullok = bool(getattr(rig, "hull", None)); has = lambda j: j in rig.j; sp = {"Spine": np.array([3.0, 0, -3.0 * s])} if has("Spine") and rig.j["Spine"]["parent"] else {}
    turn = 84.0
    if hullok and low_:                                                                  # the angle at which the trunk lies lowest: flat on its flank, whatever its shape
        def height(r): W = rig.solve({**sp, **extra}, ((0, 0, 0), (0, 0, -s * r))); y = [rig.hull[q] @ W[q][1, :3] + W[q][1, 3] for q in low_ if q in rig.hull]; m = min(float(x.min()) for x in y); return float(np.mean([x.mean() for x in y])) - m + .0006 * abs(r - 86) * rig.H
        turn = float(min(np.arange(66, 109, 3.0), key=height))
    end = {**sp, **extra}; root = ((0, 0, 0), (0, 0, -s * turn)); lie, shift, heads = {}, (0.0, 0.0), {}
    if hullok and low_:
        root = ((0, -_low(rig, rig.solve(end, root), low_), 0), root[1]); lie, shift = lay_legs(rig, end, root) if rig.legs else ({}, shift); end.update({j: np.array(x) for j, x in lie.items() if j not in extra})
        for h in rig.heads:
            for j in (h["neck"], h["head"]):
                if j and j not in extra: end[j] = heads[j] = rest_on_floor(rig, end, root, j, axes="xyz" if j == h["neck"] or not h["neck"] else "xz", most=56 if j == h["neck"] or not h["neck"] else 30, firm=.003 * rig.H / 4)
        for j in [q for q in rig.order if q.startswith("Tail") and not rig.j[q].get("dangle") and q not in extra]: end[j] = heads[j] = rest_on_floor(rig, end, root, j, most=42)
        for r in rig.arms:
            if r["sh"] not in extra: lie[r["sh"]] = tuple(lay_down(rig, end, root, r["sh"]))
    up = {h[k]: k for h in rig.heads for k in ("neck", "head") if h[k]}; g = lambda t: float(curve(t / p, [(a, 0), (b, 1, "in")])[0])

    def body(t):
        e = T / p; u = g(t); q = tracks(t, pos=k_([(0, (0, -.10 * L, 0)), (.45, (0, -.04 * L, .10 * L)), (a, (0, -.26 * L, 0)), (e, (0, -.26 * L, 0))]), rot=k_([(0, 0), (.45, (6, 0, 2 * s)), (a, (-7, 0, -4 * s)), (b, (-1, 0, -s * (turn + 3)), "in"), (2.30, (0, 0, -s * (turn - 3))), (2.55, (0, 0, -s * turn)), (e, (0, 0, -s * turn))]), Jaw=k_([(0, -6), (.45, -34), (a, -22), (b, -6), (2.55, -18), (e, -15)]))
        if sp: q["Spine"] = curve(t, k_([(0, 0), (.45, -5), (a, 5), (b, tuple(sp["Spine"])), (e, tuple(sp["Spine"]))]))
        for j, f in heads.items():
            m = up.get(j); w = dict(neck=(-7, 14, -8), head=(3, 16, 2)).get(m, (0, 14, 4)); q[j] = curve(t, k_([(0, w[0]), (.45, w[1]), (a, w[2]), (b, tuple(np.asarray(f) * .45)), (2.42, tuple(f), "in"), (2.60, tuple(np.asarray(f) * .93)), (2.85, tuple(f)), (e, tuple(f))]))
        for j, x in extra.items(): q[j] = np.asarray(q.get(j, Z3), float) * (1 - u) + x * u
        q["pos"] = q["pos"] - np.array([shift[0], 0, shift[1]]) * u; return q

    def feet(l, t): return np.array([0, .10 * L * bump(t / p, a + .10, b + .05), 0]), 0  # the paws let go of the floor a little as the body goes over, so they are not dragged
    ts = grid(T, (a * p, 2.6 * p), b * p, n=36); legs_ = {j: x for j, x in lie.items() if j not in extra}
    return bake(rig, "death", T, ts, body, feet if rig.legs else None, settle=lambda t: float(ease(t / p, a, b)), fold=lambda t: (g(t), legs_), guard=False, holds=True, legsGiveWay=round(a * p, 3), events=[dict(t=round(.35 * p, 3), name="LastSnarl"), dict(t=round(b * p, 3), name="BodyDown"), dict(t=round(2.6 * p, 3), name="FadeGlow")])


def no_flip(rig, A, jump=45):
    """A folding leg passes a point where its knee could go either way, and the solver changes its mind.  The keys on both sides of that moment are joined directly instead."""
    ts = np.array(A["times"])
    for l in rig.legs:
        js = [l["up"], l["low"], l["foot"]]; K = {j: np.array(A["joints"][j], float) for j in js}; bad = [i for i in range(1, len(ts)) if max(abs(K[j][i] - K[j][i - 1]).max() for j in js) > jump]
        if not bad: continue
        a, b = max(min(bad) - 1, 0), min(max(bad), len(ts) - 1)
        for j in js:
            for i in range(a + 1, b): u = ease(ts[i], ts[a], ts[b]); A["joints"][j][i] = [round(float(x), 2) for x in K[j][a] * (1 - u) + K[j][b] * u]
    return A


def soles_up(rig, A, most=.05):
    """While the legs fold, a paw that would dip into the floor is turned back towards flat, only as far as needed."""
    for i, t in enumerate(A["times"]):
        W = rig.solve(*sample(dict(A, loop=False), t))
        for l in rig.legs:
            n, sh = l["foot"], rig.j[l["low"]]["part"]; H = rig.hull.get(l["part"])
            if H is None: continue
            J = np.array(rig.j[n]["pos"], float); now = euler(A["joints"][n][i]); y0 = float((W[sh] @ np.append(J, 1))[1]); low = lambda R: float(((H - J) @ (W[sh][:3, :3] @ R).T)[:, 1].min() + y0)
            if low(now) >= -most: continue
            f = W[sh][:3, :3] @ now @ [0, 0, -1.0]; flat = W[sh][:3, :3].T @ euler((0, np.degrees(np.arctan2(-f[0], -f[2])), 0)); best = max(np.linspace(0, 1, 11), key=lambda g: min(low(_slerp(now, flat, g)), -most) - .001 * g); e = to_euler(_slerp(now, flat, best)); q = np.array(A["joints"][n][max(i - 1, 0)], float)
            A["joints"][n][i] = [round(float(x), 2) + 0.0 for x in min((c - 360 * np.round((c - q) / 360) for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180]))), key=lambda c: float(np.abs(c - q).sum()))]
    return A


def _unwell(rig, A):
    """What is wrong with a death, in studs: parts deep under the floor while it falls, a body that ends propped up, legs that flip."""
    big = rig.size.get("shoulder", rig.H) / 4.3; firm = [p for p in rig.parts if p not in loose(rig)]; k = [rig.solve(*sample(dict(A, loop=False), t)) for t in A["times"]]; under = -min(_low(rig, W, firm) for W in k); up = _low(rig, k[-1], trunk(rig)); W0 = rig.solve({}); mean = lambda W: float(np.mean([(rig.hull[p] @ W[p][1, :3]).mean() + W[p][1, 3] for p in trunk(rig) if p in rig.hull] or [0])); tall = mean(k[-1]) / max(mean(W0), 1e-6)
    return max(under - .28 * big, 0) + max(up - .30 * big, 0) + max(tall - .74, 0) * big * 2


def _death_quad(rig, pace, lean, slide):
    p = pace * slow(rig) * 1.05; T = 3.2 * p; L = scale(rig); f0, f1 = .45, 1.45; k = lambda q: [(a * p, *b) for a, *b in q]; S = rig.size.get("shoulder", rig.H); ln = (3 if rig.wheels else 10 * float(np.clip(5 / S, .5, 1))) if lean is None else lean; out = min(.17 * S, .8) if slide is None else slide; F_ = {}
    for w in rig.wheels: F_[rig.j[w["joint"]]["parent"]] = (0, 0, 66 * w.get("side", 1 if "Right" in w["joint"] else -1))
    ch = lambda t: tracks(t, pos=k([(0, (0, -.10 * L, 0)), (.3, (0, -.04 * L, .06 * L)), (T / p, (0, -.10 * L, 0))]), rot=k([(0, 0), (.3, 3), (1.0, (-9, 0, 2), "in"), (1.5, (-2, 0, 4)), (2.0, (0, 0, ln), "in"), (T / p, (0, 0, ln))]), Spine=k([(0, 0), (1.0, 7), (1.6, (0, 3, 3)), (T / p, (0, 4, 4))]), Neck=k([(0, -7), (.35, 16), (1.0, (-10, 5, 0), "in"), (1.6, (-24, 10, 2)), (2.1, (-30, 14, 5)), (T / p, (-30, 14, 5))]), Head=k([(0, 3), (.35, 20), (1.0, (2, 0, 6)), (2.1, (2, 8, 34)), (T / p, (2, 8, 36))]), Jaw=k([(0, -6), (.4, -34), (1.2, -12), (2.0, -10), (T / p, -14)]), Tail=k([(0, 0), (.5, 26), (1.7, (-26, 8, 0)), (T / p, (-30, 10, 0))]),
                          Waist=k([(0, -6), (.4, 14), (1.5, (-30, 0, 0), "in"), (T / p, (-34, 6, 6))]), ArmR=k([(0, A0), (.4, (60, 0, 40)), (1.6, (30, 0, 16)), (T / p, (30, 0, 14))]), ArmL=k([(0, A0), (.4, (60, 0, 40)), (1.6, (30, 0, 16)), (T / p, (30, 0, 14))]))
    ev = [dict(t=round(1.2 * p, 3), name="ChestHitsGround"), dict(t=round(1.6 * p, 3), name="BodyDown"), dict(t=round(2.2 * p, 3), name="FadeGlow")]; g = lambda t: float(curve(t / p, [(f0, 0), (f1, 1, "in")])[0]); ts = grid(T, (f0 * p, f1 * p), n=30); more = dict(holds=True, legsGiveWay=round(f0 * p, 3), events=ev)
    if rig.legs:
        own = dict(Neck=(-30, 14, 5), Head=(2, 8, 36)); lay = dict(own); hull = getattr(rig, "hull", None); big = S / 4.3; low_ = trunk(rig)

        def body(t): q = ch(t); q.update({c: q[c] + (np.array(lay[c], float) - own[c]) * ease(t / p, 1.0, 2.1) for c in lay}); q["rot"] = q["rot"] * [1, 1, tip]; return q

        def judge(way):                                                                  # the last pose: how far the belly, the legs and the joints are from lying well
            (a, b, q), m = bake(rig, "death", T, ts, body, way, down=g, probe=T); W = rig.solve(q, (a, b)); over = _over(rig, q); return max(_low(rig, W, low_), 0) / big + .05 * over + (.1 if over > .05 else 0) + 3 * m + max(max(_low(rig, W, [l["part"]]) for l in rig.legs) - .2 * big, 0)
        tip = 1.0; ways = [_splay(rig, lambda t: out * g(t), lambda t, turn=turn: turn * g(t)) for turn in (48, 38, 28, 18, 8)]; best = None       # the knees fall outwards as far as the joints allow
        if hull and rig.heads: lay.update(_head_down(rig, body, T, ways[1], g))
        for w in ways if hull and low_ else ways[:1]:
            c = judge(w)
            if best is None or c < best[0] - .02: best = (c, w, tip)
            if c < .08: break
        for tip in (1.0, .5, 0.0) if best[0] > .15 and low_ else ():                     # it would lie propped up on its own legs: find a place for every leg, and tip the body less if that is not enough
            if best[0] < .15 or lean is not None and tip < 1: break
            a, b, q = bake(rig, "death", T, ts, body, None, down=g, probe=T, guard="trunk")[0]; a = a - [0, _low(rig, rig.solve(q, (a, b)), low_) - .03 * big, 0]; W = rig.solve(q, (a, b)); w = _lie(rig, _fold_legs(rig, W, leg_len(rig)), g); c = judge(w)
            if c < best[0]: best = (c, w, tip)
        tip = best[2]
        if hull and rig.heads: lay.update(_head_down(rig, body, T, best[1], g))
        return _within(rig, *bake(rig, "death", T, ts, body, best[1], down=g, **more))
    return bake(rig, "death", T, ts, ch, None, settle=lambda t: 1.0, fold=(lambda t: (g(t), F_)) if F_ else None, **more)


def _tilt(rig, low_a, low_b, pose, lo, hi):
    """Body pitch at which both groups of parts touch the floor together."""
    f = lambda x: _low(rig, rig.solve(pose, ((0, 0, 0), (x, 0, 0))), low_b) - _low(rig, rig.solve(pose, ((0, 0, 0), (x, 0, 0))), low_a)      # > 0: the upper body is still in the air
    if f(hi) <= 0: return hi
    if f(lo) >= 0: return lo
    for _ in range(18):
        m = (lo + hi) / 2
        if f(m) > 0: hi = m
        else: lo = m
    return (lo + hi) / 2


def _death_biped(rig, pace, lean, slide):
    p = pace * (rig.H / 11) ** .5 * 1.05; T = 4.4 * p; L = scale(rig); ln = 6 if lean is None else lean; J = np.array(rig.j[rig.order[0]]["pos"], float); kn = -8.0; j = lambda l, k: np.array(rig.j[l[k]]["pos"], float); mean = lambda f: np.mean([f(l) for l in rig.legs], 0)
    hip = mean(lambda l: j(l, "up")); a = float(mean(lambda l: np.linalg.norm((j(l, "low") - j(l, "up"))[1:]))); b = float(mean(lambda l: np.linalg.norm((j(l, "foot") - j(l, "low"))[1:]))); rk = float(mean(lambda l: rig.j[l["low"]]["r"])); heel = 74.0
    ank = mean(lambda l: j(l, "foot") + roll(rig, l, Z3, heel)[0]); knee = np.array([0, rk, ank[2] - np.sqrt(max(b * b - (ank[1] - rk) ** 2, .1))]); top = trunk(rig); waist = next((q for q in rig.order if q.endswith("Waist")), None); up_ = [q for q in top if waist and q in _under(rig, waist)]; lo_ = [q for q in top if q not in up_]; hullok = bool(getattr(rig, "hull", None))
    end = dict(Waist=(-3, 0, 0)); flat = _tilt(rig, lo_, up_, {waist: end["Waist"]}, -100, -60) if waist and up_ and hullok else -88.0; rest = -_low(rig, rig.solve({waist: end["Waist"]} if waist else {}, ((0, 0, 0), (flat, 0, 0))), top) if hullok else .1 * rig.H; at = lambda x: J + euler((x, 0, 0)) @ (hip - J)
    kneel = knee + np.array([0, a * .985, a * .12]) - at(kn); d = at(flat)[1] + rest - knee[1]; prone = np.array([0, rest, knee[2] - np.sqrt(max(a * a * .985 - d * d, .1)) - at(flat)[2]]); k = lambda q: [(c * p, *e) for c, *e in q]; th = lambda t: float(curve(t / p, [(2.15, 0), (3.05, 1, "in")])[0])

    def body(t):
        u = th(t); q = tracks(t, pos=k([(0, (0, -.30 * L, 0)), (.5, (.2 * L, -.24 * L, .2 * L)), (.95, (-.15 * L, -.45 * L, .1 * L)), (1.75, kneel, "in"), (2.15, kneel + [0, 0, .05 * L])]), rot=k([(0, 0), (.5, (7, 8, 3)), (.95, (2, -8, -3)), (1.75, (kn, 0, 0), "in"), (2.15, (kn + 5, 0, 0))]), Waist=k([(0, -8), (.5, (14, 10, 0)), (.95, (4, -10, 0)), (1.75, -26, "in"), (2.15, -8), (3.05, end["Waist"]), (T / p, end["Waist"])]), Neck=k([(0, 7), (.5, 20), (1.75, -20, "in"), (2.15, 6), (2.9, (18, 10, 0)), (3.25, (4, 34, 0), "in"), (T / p, (4, 36, 0))]), Jaw=k([(0, -6), (.5, -32), (3.0, -12), (T / p, -14)]),
                              ArmL=k([(0, A0), (.5, (44, 0, 40)), (1.75, (30, 0, 26)), (2.15, (40, 0, 24)), (3.0, (140, 0, 18)), (T / p, (146, 0, 16))]), ElbowL=k([(0, E0), (.5, 60), (1.75, 26), (3.0, (30, -20, 0)), (T / p, (4, -30, 0))]), ArmR=k([(0, A0), (.5, (26, 0, 34)), (1.75, (36, 0, 30)), (2.15, (48, 0, 30)), (3.0, (112, 0, 46)), (T / p, (118, 0, 48))]), ElbowR=k([(0, E0), (.5, 40), (1.75, 30), (3.0, (36, -20, 0)), (T / p, (8, -30, 0))]), WristR=k([(0, W0), (2.4, 0), (3.0, (0, -50, 0)), (T / p, (-4, -55, 0))]), WristL=k([(0, W0), (2.4, 0), (3.0, (0, -50, 0)), (T / p, (-4, -55, 0))]))
        if u > 0:                                                                        # swings over the knees like a felled tree
            x0 = kneel + [0, 0, .05 * L]; w = u * np.pi / 2; q["pos"] = np.array([0, prone[1] + (x0[1] - prone[1]) * np.cos(w), x0[2] + (prone[2] - x0[2]) * np.sin(w)]); q["rot"] = np.array([kn + 5 + (flat - kn - 5) * u, 0, 0]) + np.array([0, ln, 0]) * ease(t, 2.6 * p, 3.2 * p); hop = bump(t, 3.05 * p, 3.4 * p); q["pos"][1] += .10 * L * hop
        return q

    def feet(l, t):
        o, x = roll(rig, l, Z3, heel * float(curve(t / p, [(.95, 0), (1.75, 1, "in")])[0])); return o, x
    A, m = bake(rig, "death", T, grid(T, (.95 * p, 1.75 * p), (2.15 * p, 3.05 * p), (2.75 * p, 3.4 * p), n=30), body, feet, down=lambda t: float(ease(t, 2.7 * p, 3.05 * p)), prone=True, holds=True, legsGiveWay=round(.95 * p, 3), events=[dict(t=round(1.75 * p, 3), name="KneesDown"), dict(t=round(3.05 * p, 3), name="BodyDown"), dict(t=round(3.3 * p, 3), name="FadeGlow"), dict(t=round(T, 3), name="End")])
    legs = lambda A: max((_over(rig, {j: k[i] for l in rig.legs for j, k in ((q, A["joints"][q]) for q in (l["up"], l["low"], l["foot"]))}) for i in range(len(A["times"]))), default=0)
    if hullok and (m > .45 or legs(A) > 1):                                              # very short legs cannot kneel: they bend past their limits or drag the feet along
        B, m2 = _death_topple(rig, pace, ln, flat, end)
        if m2 + .05 * legs(B) < m + .05 * legs(A): return B, m2
    return A, m


def _death_topple(rig, pace, ln, flat, end):
    """Short legs: sways, then goes over its own toes like a felled post, feet and all.  flat: the pitch at which hips and chest lie on the floor together."""
    p = pace * (rig.H / 11) ** .5 * 1.05; T = 4.6 * p; L = scale(rig); g0, g1 = 1.05, 2.35; J = np.array(rig.j[rig.order[0]]["pos"], float); toe = np.array([0, .02, np.mean([rig.j[l["foot"]]["pos"][2] - l["toe"] for l in rig.legs])]); k = lambda q: [(c * p, *e) for c, *e in q]; fall = lambda t: float(curve(t / p, [(g0, 0), (g0 + .30, .05), (g1, 1, "in")])[0])

    def body(t):
        u = fall(t); q = tracks(t, pos=k([(0, (0, -.16 * L, 0)), (.30, (0, -.12 * L, .18 * L)), (.75, (.12 * L, -.26 * L, 0)), (g0, (-.06 * L, -.20 * L, .04 * L)), (g0 + .35, (0, -.12 * L, 0))]), rot=k([(0, 0), (.30, (6, 6, 3)), (.75, (-2, -7, -5)), (g0, (3, 3, 3)), (g0 + .35, 0)]), Waist=k([(0, -8), (.30, (14, 10, 0)), (.75, (-12, -10, -4)), (g0, (6, 4, 4)), (g1 - .1, (4, 0, 0)), (g1 + .15, end["Waist"], "in"), (T / p, end["Waist"])]), Neck=k([(0, 7), (.30, -16), (.75, (16, 12, 8)), (g0, -10), (g1 - .1, (24, 8, 0)), (g1 + .2, (4, 30, 0), "in"), (T / p, (4, 36, 0))]), Jaw=k([(0, -6), (.35, -34), (g1, -30), (g1 + .3, -10), (T / p, -14)]),
                              ArmL=k([(0, A0), (.30, (44, 0, 50)), (.9, (20, 0, 60)), (g1, (140, 0, 20)), (T / p, (146, 0, 16))]), ElbowL=k([(0, E0), (.35, 56), (g1, 30), (T / p, (4, -30, 0))]), ArmR=k([(0, A0), (.30, (26, 0, 40)), (.9, (34, 0, 54)), (g1, (112, 0, 46)), (T / p, (118, 0, 48))]), ElbowR=k([(0, E0), (.35, 44), (g1, 34), (T / p, (8, -30, 0))]), WristR=k([(0, W0), (g1 - .5, 0), (g1, (0, -50, 0)), (T / p, (-4, -55, 0))]), WristL=k([(0, W0), (g1 - .5, 0), (g1, (0, -50, 0)), (T / p, (-4, -55, 0))]))
        if u > 0: th = flat * u; q["pos"] = toe + euler((th, 0, 0)) @ (J + q["pos"] * [1, 1, 1 - u] - toe) - J; q["rot"] = q["rot"] * (1 - u) + np.array([th + 3 * bump(t, g1 * p, (g1 + .4) * p), 0, 0]) + np.array([0, ln, 0]) * ease(t, (g1 - .3) * p, (g1 + .2) * p)
        return q
    return _within(rig, *bake(rig, "death", T, grid(T, (0, .8 * p), (g0 * p, g1 * p), (g1 * p, (g1 + .6) * p), n=32), body, lambda l, t: roll(rig, l, Z3, min(-flat, 78) * fall(t)), down=lambda t: float(ease(t, (g1 - .25) * p, g1 * p)), prone=True, holds=True, legsGiveWay=round((g0 + .1) * p, 3), events=[dict(t=0.0, name="Hit"), dict(t=round(g0 * p, 3), name="Topples"), dict(t=round(g1 * p, 3), name="BodyDown"), dict(t=round((g1 + .5) * p, 3), name="FadeGlow"), dict(t=round(T, 3), name="End")]))


def _death_skirt(rig, pace, lean, slide):
    p = pace * (rig.H / 11) ** .5 * 1.05; T = 4.4 * p; U = rig.H / 11; ln = 8 if lean is None else lean; J = np.array(rig.j[rig.order[0]]["pos"], float); top = trunk(rig); waist = next((q for q in rig.order if q.endswith("Waist")), None); up_ = [q for q in top if waist and q in _under(rig, waist)]; lo_ = [q for q in top if q not in up_]; k = lambda q: [(c * p, *e) for c, *e in q]
    H_ = np.concatenate([rig.hull[q] for q in lo_ if q in rig.hull]) if getattr(rig, "hull", None) else np.array([[0, 0, -rig.size.get("radius", .3 * rig.H)]]); foot = H_[H_[:, 1] < H_[:, 1].min() + .12 * rig.H]; edge = foot[foot[:, 2].argmin()] * [0, 1, 1]; lim = rig.j[rig.order[0]]["limits"]["x"][0]
    flat = _tilt(rig, lo_, up_, {waist: (-2, 0, 0)}, max(lim, -125) + 1, -60) if waist and up_ and getattr(rig, "hull", None) else max(lim, -90)

    def body(t):
        u = float(curve(t / p, [(2.0, 0), (3.05, 1, "in")])[0]); s = 1.2 * np.sin(t * 9) * ease(t, 1.1 * p, 1.4 * p) * (1 - ease(t, 1.9 * p, 2.1 * p))
        q = tracks(t, rot=k([(0, 0), (.5, (6, 8, 2)), (.95, (2, -8, -2)), (1.6, (-5, 0, 0), "in"), (2.0, (-7, 0, 0))]), Waist=k([(0, -5), (.5, (16, 10, 0)), (.95, (4, -10, 0)), (1.6, -30, "in"), (2.0, -34), (3.05, -2), (T / p, -2)]), Neck=k([(0, 4), (.5, 20), (1.6, -22, "in"), (2.0, -14), (2.9, (20, 10, 0)), (3.25, (6, 30, 0), "in"), (T / p, (6, 32, 0))]), Jaw=k([(0, -6), (.5, -32), (3.0, -12), (T / p, -14)]), Level=k([(0, 1), (1.9, 1), (2.3, 0), (T / p, 0)]),
                   ArmL=k([(0, A0), (.5, (44, 0, 44)), (1.6, (26, 0, 24)), (2.0, (34, 0, 24)), (3.0, (138, 0, 20)), (T / p, (144, 0, 18))]), ElbowL=k([(0, E0), (.5, 60), (1.6, 30), (3.0, (30, -20, 0)), (T / p, (4, -30, 0))]), ArmR=k([(0, A0), (.5, (26, 0, 38)), (1.6, (30, 0, 26)), (2.0, (40, 0, 26)), (3.0, (110, 0, 46)), (T / p, (116, 0, 48))]), ElbowR=k([(0, E0), (.5, 40), (1.6, 40), (3.0, (36, -20, 0)), (T / p, (8, -30, 0))]), WristR=k([(0, W0), (2.4, 0), (3.0, (0, -50, 0)), (T / p, (-4, -55, 0))]), WristL=k([(0, W0), (2.4, 0), (3.0, (0, -50, 0)), (T / p, (-4, -55, 0))]))
        q["rot"] = q["rot"] + [s, 0, 0] if u <= 0 else np.array([-7 + (flat + 7) * u, ln * ease(t, 2.6 * p, 3.2 * p), 0]); tip = J + euler(q["rot"]) @ (edge - J); w = ease(-q["rot"][0], 0, 12); q["pos"] = np.array([0, 0, (edge - tip)[2] * w]) if q["rot"][0] < 0 else np.zeros(3); q["pos"][1] = max(edge[1] - tip[1], 0) if u > 0 else 0; q["pos"][1] += .10 * U * bump(t, 3.05 * p, 3.4 * p); return q
    return bake(rig, "death", T, grid(T, (2.0 * p, 3.05 * p), (2.75 * p, 3.4 * p), n=32), body, None, down=lambda t: float(ease(t, 2.7 * p, 3.05 * p)), prone=True, holds=True, legsGiveWay=round(2.0 * p, 3), events=[dict(t=round(2.0 * p, 3), name="Topples"), dict(t=round(3.05 * p, 3), name="BodyDown"), dict(t=round(3.3 * p, 3), name="FadeGlow"), dict(t=round(T, 3), name="End")])


def _death_multi(rig, pace, lean, slide):
    p = pace * (rig.H / 11) ** .5 * 1.05; T = 4.4 * p; L = scale(rig); f0, f1 = .95, 1.75; ln = 4 if lean is None else lean; k = lambda q: [(a * p, *b) for a, *b in q]; out = min(.16 * rig.size["reach"], .85) if slide is None else slide; g = lambda t: float(curve(t / p, [(f0, 0), (f1, 1, "in")])[0]); far = {}
    drop = max(_low(rig, rig.solve({}, ((0, 0, 0), (-9, 0, 0))), trunk(rig)), 0) if getattr(rig, "hull", None) else .6 * rig.size["body"]
    for l in rig.legs:                                                                   # long shins cannot fold up beside the body: such feet are flung outwards, through the air, until the leg fits
        u, v_, w = (np.array(rig.j[l[q]]["pos"], float) for q in ("up", "low", "foot")); a, b = np.linalg.norm(v_ - u), np.linalg.norm(w - v_); r = abs(a - b) + .10 * (a + b); far[l["foot"]] = max(np.sqrt(max(r * r - (u[1] - drop - w[1]) ** 2, 0)) - float(np.hypot(*(w - u)[[0, 2]])), out)
    slip = _splay(rig, lambda t: 1.0)

    def feet(l, t):
        d = slip(l, t)[0]; x = far[l["foot"]]; h = g(t - .06 * p * (rig.legs.index(l) % 3)); return d * x * h + [0, min(.5 * x, .6 * L) * np.sin(np.pi * h) if x > out + .05 else 0, 0], 0
    ch = lambda t: tracks(t, pos=k([(0, (0, -.10 * L, 0)), (.5, (.08 * L, -.06 * L, .08 * L)), (.95, (-.06 * L, -.16 * L, .04 * L)), (1.75, (0, -.2 * L, 0)), (T / p, (0, -.2 * L, 0))]), rot=k([(0, 0), (.5, (4, 5, 2)), (.95, (1, -5, -2)), (1.75, (-9, 0, 0), "in"), (3.0, (-9, 0, ln)), (T / p, (-9, 0, ln))]), Waist=k([(0, -8), (.5, (14, 10, 0)), (.95, (4, -10, 0)), (1.75, -26, "in"), (2.1, -18), (3.0, (-62, 0, 4), "in"), (3.3, (-58, 0, 4)), (3.6, (-62, 0, 5)), (T / p, (-62, 0, 5))]), Neck=k([(0, 5), (.5, 20), (1.75, -12, "in"), (2.1, 4), (3.0, (-24, 0, 8), "in"), (T / p, (-22, 0, 10))]), Jaw=k([(0, -6), (.5, -32), (3.0, -12), (T / p, -14)]),
                          ArmL=k([(0, A0), (.5, (44, 0, 40)), (1.75, (34, 0, 34)), (3.0, (60, 0, 26)), (T / p, (60, 0, 26))]), ElbowL=k([(0, E0), (.5, 60), (1.75, 40), (3.0, 26), (T / p, 26)]), ArmR=k([(0, A0), (.5, (26, 0, 34)), (1.75, (44, 0, 36)), (3.0, (66, 0, 30)), (T / p, (66, 0, 30))]), ElbowR=k([(0, E0), (.5, 40), (1.75, 50), (3.0, 30), (T / p, 30)]), WristR=k([(0, W0), (3.0, 20), (T / p, 20)]), WristL=k([(0, W0), (3.0, 24), (T / p, 24)]))
    return bake(rig, "death", T, grid(T, (f0 * p, f1 * p), (2.1 * p, 3.0 * p), n=30), ch, feet, down=g, holds=True, legsGiveWay=round(f0 * p, 3), events=[dict(t=round(1.75 * p, 3), name="BodyDown"), dict(t=round(3.0 * p, 3), name="FadeGlow"), dict(t=round(T, 3), name="End")])


# ================================================================ sets
DOG = dict(walk=walk, bite=bite, howl=howl, death=death)
BOSS = dict(walk=walk, slam=slam, sweep=sweep, stagger=stagger, death=death)


def _by_hand(rig, A, radius=None, point=None):
    """The settings hitRadius and hitPoint of an attack."""
    if point is not None: mark_hit(rig, A, A["hitTime"], A["hitParts"], at=point)
    if radius is not None: A["hitRadius"] = round(float(radius), 2)
    return A


def _with(fn, settings):
    """A rig's own clip with other settings."""
    hr, hp = settings.get("hitRadius"), settings.get("hitPoint"); kw = {k: x for k, x in settings.items() if k not in ("hitRadius", "hitPoint")}

    def make(rig):
        r = fn(rig, **kw); return _by_hand(rig, r[0] if isinstance(r, tuple) else r, hr, hp)
    return make


def clips(rig, kind, change=None):
    """The default set for a "dog" or "boss".  change: {clip: dict(settings)} adjusts a default, {clip: function(rig)} replaces it or adds a new one, {clip: None} leaves it out.
    Any attack also takes hitRadius=<studs> and hitPoint=(x, y, z) or (x, z) among its settings (Roblox axes: -z is ahead), to set them by hand.
    A rig may bring clips of its own in rig.clips, written the same way.  They count as the defaults for that rig: change can adjust them ({"slam": dict(pace=1.2)} goes to the rig's own slam), replace them or leave them out."""
    base = dict(DOG if kind == "dog" else BOSS); own = dict(getattr(rig, "clips", None) or {}); change = {**own, **(change or {})}
    for n, c in own.items():
        u = change[n]
        if u is c or callable(u) or u is None: continue
        change[n] = {**c, **u} if isinstance(c, dict) else _with(c, u) if callable(c) else u
    if kind != "dog" and not rig.arms and rig.base == "quad": base = dict(walk=walk, stomp=stomp, bite=bite, stagger=stagger, death=death)
    out = {}; rig.toe_notes = measure_toes(rig)
    for n in list(base) + [c for c in change if c not in base]:
        c = change.get(n, {})
        if c is None: continue
        hr, hp = (None, None) if callable(c) else ((c := dict(c)).pop("hitRadius", None), c.pop("hitPoint", None))
        r = c(rig) if callable(c) else globals()[n](rig, **c) if n not in base else base[n](rig, **c); out[n] = r[0] if isinstance(r, tuple) else r
        _by_hand(rig, out[n], hr, hp)
    return out


# ================================================================ for the pictures
def view_axes(yaw, pitch):
    """Camera at `yaw` degrees round the creature: 0 = in front, 90 = its right side, -35 = front three-quarter."""
    a, p = np.radians(yaw), np.radians(pitch); d = np.array([np.sin(a) * np.cos(p), np.cos(a) * np.cos(p), np.sin(p)]); r = np.cross([0, 0, 1.0], d); r /= np.linalg.norm(r); return r, np.cross(d, r), d


def main_attack(anims, hero=None):
    """The attack shown in motion.png: hero=dict(attack="..."), or the first of bite, slam, stomp, sweep, or any clip with a hitTime."""
    return next((n for n in ((hero or {}).get("attack"), "bite", "slam", "stomp", "sweep", *(n for n, a in anims.items() if "hitTime" in a)) if n in anims), list(anims)[0])


def hero_pose(cr_hero, anims):
    """-> clip, time.  Defaults: just before the bite lands, or the top of the slam."""
    c = cr_hero.get("clip") or main_attack(anims, cr_hero); assert c in anims, "hero clip %s does not exist (%s)" % (c, ", ".join(anims)); A = anims[c]; t = cr_hero.get("t"); return c, float(t if t is not None else (A["hitTime"] + .02 if c == "bite" and "hitTime" in A else A.get("windUpEnds", A["length"] * .4) * (.6 if c == "slam" else 1)))
