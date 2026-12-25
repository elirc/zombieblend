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
def solve_leg(rig, leg, Wp, target, foot_rot, prev=None, swivel=0.0):
    """Closed-form leg: ankle on `target`, foot turned to foot_rot (world).  swivel: degrees the knee is turned round the line from hip to ankle.  -> {joint: angles}, studs it falls short"""
    Hp, K, A = (np.asarray(rig.j[leg[k]]["pos"], float) for k in ("up", "low", "foot")); h = np.array(leg["hinge"]); u = np.array([0, 1.0, 0]); n = np.cross(h, u); B = np.stack([h, u, n])
    d = B @ (np.linalg.inv(Wp) @ np.append(target, 1))[:3] - B @ Hp; v0, w0 = B @ (K - Hp), B @ (A - K); lv, lw = np.hypot(v0[1], v0[2]), np.hypot(w0[1], w0[2]); b0 = np.arctan2(v0[1] * w0[2] - v0[2] * w0[1], v0[1] * w0[1] + v0[2] * w0[2]); s = 1 if b0 >= 0 else -1
    ph = v0[0] + w0[0]; full = np.sqrt(ph * ph + lv ** 2 + lw ** 2 + 2 * lv * lw * np.cos(np.radians(3))); L = np.linalg.norm(d); short = max(L - full, 0); d = d * min(1, full / max(L, 1e-9)); c = s * np.arccos(np.clip((d @ d - ph * ph - lv ** 2 - lw ** 2) / (2 * lv * lw), -1, 1)) - b0
    p = v0 + np.array([w0[0], w0[1] * np.cos(c) - w0[2] * np.sin(c), w0[1] * np.sin(c) + w0[2] * np.cos(c)]); R = max(np.hypot(p[0], p[1]), 1e-9); f = np.arctan2(p[1], p[0]); q = np.arccos(np.clip(d[0] / R, -1, 1)); wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi; b = min((wrap(-f + q), wrap(-f - q)), key=abs)
    U = p[0] * np.sin(b) + p[1] * np.cos(b); a = wrap(np.arctan2(d[2], d[1]) - np.arctan2(p[2], U)); R1 = axis_rot(h, np.degrees(a)) @ axis_rot(n, np.degrees(b)); R2 = axis_rot(h, np.degrees(c)); got = Hp + R1 @ (K - Hp + R2 @ (A - K))
    if swivel: R1 = axis_rot(unit(got - Hp).astype(float), swivel) @ R1
    W = Wp[:3, :3] @ R1 @ R2; short = max(short, float(np.linalg.norm(B.T @ d + Hp - got))); return {leg["up"]: to_euler(R1), leg["low"]: to_euler(R2), leg["foot"]: to_euler(W.T @ foot_rot)}, short


def roll(rig, leg, off, heel):
    """Lift the heel by `heel` degrees while the toes stay put.  off: where the flat foot's ankle would be, relative to rest.  -> offset, pitch"""
    A = np.array(rig.j[leg["foot"]]["pos"], float); toe = A + np.array([0, -A[1] + .02, -leg["toe"]]); return np.array(off, float) + toe + euler((-heel, 0, 0)) @ (A - toe) - A, -heel


# ---------------------------------------------------------------- baking
def spread(rig, body, t, T, loop):
    """Channels -> joints: every head, every arm (with its own delay), every waist."""
    at = lambda s: body((t - s) % T if loop else max(t - s, 0)); ch = body(t); pose = {}; used = {"pos", "rot", "Neck", "Head", "Jaw", "Waist"}
    for h in rig.heads:
        q = at(h["lag"]) if h["lag"] else ch; m = np.array([1, h["side"], h["side"]]); nk, hd = (np.asarray(q.get(k, Z3), float) for k in ("Neck", "Head"))
        if h["neck"]: pose[h["neck"]] = nk * m; pose[h["head"]] = hd * m
        elif h["head"]: pose[h["head"]] = (hd if _on_neck(rig, h["head"]) else nk + hd) * m                  # a head on another head's neck already moves with it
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


def lift_off_floor(rig, pose, root, joint, sign=1, most=80, parts=None):
    """Turn a shoulder or neck just far enough that what it carries (or only `parts` of it) does not go through the floor."""
    ps = parts or _under(rig, joint); a0 = np.array(pose.get(joint, Z3), float); L = rig.j[joint]["limits"]["x"]; most = float(min(most, max(L[1] - a0[0] if sign > 0 else a0[0] - L[0], 0)))      # never past what the joint allows
    if _low(rig, rig.solve(pose, root), ps) >= 0: return
    lo, hi = 0.0, None
    for d in np.unique(np.minimum(np.arange(5, most + 5, 5), most)):
        pose[joint] = a0 + [sign * d, 0, 0]
        if _low(rig, rig.solve(pose, root), ps) >= 0: hi = d; break
        lo = d
    if hi is None: pose[joint] = a0 + [sign * most, 0, 0]; return
    for _ in range(9):
        m = (lo + hi) / 2; pose[joint] = a0 + [sign * m, 0, 0]
        if _low(rig, rig.solve(pose, root), ps) >= 0: hi = m
        else: lo = m
    pose[joint] = a0 + [sign * hi, 0, 0]


def lay_down(rig, pose, root, joint):
    """Shoulder angles that put the whole arm, and what it holds, flat on the floor beside or ahead of a body lying on its front."""
    ps = [p for p in _under(rig, joint) if p in rig.hull]; q = rig.j[joint]["limits"]; a0 = np.array(pose.get(joint, Z3), float); side = 1 if rig.j[joint]["pos"][0] > 0 else -1; best = None; pose = dict(pose)
    for x in np.arange(max(q["x"][0], 0), min(q["x"][1], 200) + 1, 10):
        for z in (6, 28, 50, 72):
            a = np.array([x, 0, np.clip(z * side, *q["z"])]); pose[joint] = a; W = rig.solve(pose, root); h = [rig.hull[p] @ W[p][1, :3] + W[p][1, 3] for p in ps]; low = min(float(y.min()) for y in h); c = float(np.mean([y.mean() for y in h])) + 6 * max(-.01 - low, 0) + .004 * abs(x - a0[0]) + .003 * abs(z - abs(a0[2]))
            if best is None or c < best[0]: best = (c, a)
    return best[1]


def _off_floor(rig, j, fr):
    """Tails, chains and aprons lie on the floor instead of going through it.  They give way in one direction for the whole clip, or they would flip between two keys.  fr: [(root position, root rotation, pose)]"""
    best = None; q0 = [np.array(f[2].get(j, Z3), float) for f in fr]
    if all(_low(rig, rig.solve(f[2], (f[0], f[1])), _under(rig, j)) >= 0 for f in fr): return False
    for sg in (1, -1):
        cost = 0.0; got = []
        for (a, b, p), q in zip(fr, q0): p[j] = q.copy(); lift_off_floor(rig, p, (a, b), j, sg, 60); got.append(p[j]); cost += abs(p[j][0] - q[0]) + 200 * max(-.02 - _low(rig, rig.solve(p, (a, b)), _under(rig, j)), 0)
        if best is None or cost < best[0]: best = (cost, got)
    for f, q in zip(fr, best[1]): f[2][j] = q
    return True


def tidy(rig, anims):
    """Last pass over the finished clips, also those an asset script wrote or changed itself: nothing that swings may end up in the floor."""
    if not getattr(rig, "hull", None): return anims
    for A in anims.values():
        fr = [(np.array(p, float), np.array(r, float), {j: np.array(k[i], float) for j, k in A["joints"].items()}) for i, (p, r) in enumerate(zip(A["root"]["position"], A["root"]["rotation"]))]
        for j in rig.order:
            if not rig.j[j].get("dangle") or j not in A["joints"] or min(_low(rig, rig.solve(f[2], (f[0], f[1])), _under(rig, j)) for f in fr) > -.10: continue
            if _off_floor(rig, j, fr): A["joints"][j] = [[round(float(x), 2) + 0.0 for x in f[2][j]] for f in fr]
    return anims


def turn_away(rig, pose, root, joint):
    """Neck angles that keep a head, with its beard, horns or hat, out of the floor: the ones nearest to the given pose."""
    ps = [p for p in _under(rig, joint) if p in rig.hull]; q = rig.j[joint]["limits"]; a0 = np.array(pose.get(joint, Z3), float); best = None; pose = dict(pose)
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
        off, pitch, yaw, sw = (*feet(l, t), 0, 0)[:4]; R = euler((0, yaw, 0)) @ euler((pitch, 0, 0)); A = np.array(rig.j[l["foot"]]["pos"], float); goal = A + off; h = getattr(rig, "hull", {}).get(rig.j[l["foot"]]["part"])
        if h is not None: goal[1] += max(0.0, -.03 - (((h - A) @ R.T)[:, 1].min() + goal[1]))      # long claws push the foot up instead of sinking in
        a, m = solve_leg(rig, l, W[rig.j[rig.j[l["up"]]["parent"]]["part"]], goal, R, None, sw); pose.update(a); miss = max(miss, m)
    return miss


def trunk(rig):
    """Parts that are not carried by a leg, an arm, a neck or a swinging joint: what comes to rest on the floor in a death."""
    out = {p for k in [l["up"] for l in rig.legs] + [a["sh"] for a in rig.arms] + [h["neck"] or h["head"] for h in rig.heads] + [j for j in rig.order if rig.j[j].get("dangle")] + [rig.j[w["joint"]]["parent"] for w in rig.wheels] for p in _under(rig, k)}; return [p for p in rig.parts if p not in out]


def bake(rig, name, length, times, body, feet=None, loop=False, settle=None, guard=True, fold=None, down=None, prone=False, **meta):
    """Turn channels into plain keyframes.  feet(leg, t) -> (offset, pitch[, yaw[, swivel]]).  down(t) -> 0..1 how far the trunk has come down on to the floor while the feet stay where feet() puts them (deaths).
    prone=True: the arms are laid on the floor as well.
    Channels besides the joints: pos, rot, and Level 0..1 (how strongly level=True joints are kept upright).
    Older way to die: settle(t) -> 0..1 how much the body is dropped on to the floor, fold(t) -> (0..1, {joint: angles}) blends the legs into a given pose.  -> clip, studs that a leg fell short"""
    hands = [a["sh"] for a in rig.arms]; necks = [h["neck"] or h["head"] for h in rig.heads]; dang = [j for j in rig.order if rig.j[j].get("dangle")]; lvl = [j for j in rig.order if rig.j[j].get("level")]; wh = [w["part"] for w in rig.wheels]; shins = [rig.j[l[k]]["part"] for l in rig.legs for k in ("up", "low")]; skip = {rig.j[l[k]]["part"] for l in rig.legs for k in ("up", "low", "foot")} if not settle else set(); skip |= {p for j in hands + necks + dang for p in _under(rig, j)}; low_parts = trunk(rig); firm = [p for p in rig.parts if p not in {q for j in dang for q in _under(rig, j)}]; waists = [j for j in rig.order if j.endswith("Waist")] if down and rig.base == "multi" else []
    short, arms_at, arm_parts = [0.0], {}, {p for j in hands + necks for p in _under(rig, j)}

    def frame_(t, guard=guard):
        rp, rr, pose = spread(rig, body, t, length, loop); rp = rp.copy()
        for fn in getattr(rig, "layers", ()): fn(name, t, length, pose)
        k, target = fold(t) if fold else (0, {})
        for w in rig.wheels:
            if name != "walk": pose[w["joint"]] = np.array([np.degrees(rp[2] / w["radius"]), 0, 0])                                    # wheels roll with every lunge
        up = float(np.ravel(body(t).get("Level", 1))[0]) if lvl else 1
        for j in lvl: e = up * to_euler(rig.solve(pose, (rp, rr))[rig.j[rig.j[j]["parent"]]["part"]][:3, :3].T); pose[j] = np.asarray(pose.get(j, Z3), float) + np.clip([e[0], 0, e[2]], [rig.j[j]["limits"][x][0] for x in "xyz"], [rig.j[j]["limits"][x][1] for x in "xyz"])
        if down: low = _low(rig, rig.solve(pose, (rp, rr)), low_parts); rp[1] -= low * float(down(t)) if low > 0 else low
        for again in range((4 if down else 3) if feet and rig.legs else 0):
            m = _plant(rig, pose, (rp, rr), feet, t); short[0] = max(short[0], m) if k < .02 and not again else short[0]
            low = _low(rig, rig.solve(pose, (rp, rr)), shins)                            # knees stay out of the floor
            if low >= -.01 or fold: break
            rp[1] -= low
        for j, a in target.items(): pose[j] = np.asarray(pose.get(j, Z3), float) * (1 - k) + np.asarray(a, float) * k
        s = settle(t) if settle else 1.0 if wh else 0; low = _low(rig, rig.solve(pose, (rp, rr)), wh if wh and not settle else [p for p in rig.parts if p not in skip])
        if low < 8: rp[1] -= low * s if low > 0 else low * (1 if (s or rig.base == "skirt") else 0)
        if guard:
            for j in waists: lift_off_floor(rig, pose, (rp, rr), j, parts=[p for p in low_parts if p in _under(rig, j)])
            for j in arms_at: pose[j] = np.asarray(pose.get(j, Z3), float) + (arms_at[j] - pose.get(j, Z3)) * float(down(min(t + .03 * length, length)))      # a little ahead of the body, or it would come down on them
            for j in hands + necks if guard != "trunk" else (): lift_off_floor(rig, pose, (rp, rr), j)
        if down:                                                                         # what could not be turned out of the floor lifts the body, and the legs follow
            low = _low(rig, rig.solve(pose, (rp, rr)), firm if guard != "trunk" else [p for p in firm if p not in arm_parts])
            if low < -.02:
                rp[1] -= low
                if feet: _plant(rig, pose, (rp, rr), feet, t)
        return [np.asarray(rp), np.asarray(rr), {j: np.asarray(a, float) for j, a in pose.items()}]
    if prone and getattr(rig, "hull", None): a, b, p = frame_(times[-1], "trunk"); arms_at = {**{j: turn_away(rig, p, (a, b), j) for j in necks}, **{j: lay_down(rig, p, (a, b), j) for j in hands}}
    fr = [frame_(t) for t in times]; miss = short[0]
    if dang:
        swing(rig, fr, times, length, loop, dang); keep_clear(rig, fr, times, loop, dang)
        for j in dang: _off_floor(rig, j, fr)
        for t, f in zip(times, fr) if down else ():                                      # a body can come to lie on top of what hangs from it
            low = _low(rig, rig.solve(f[2], (f[0], f[1])), rig.parts)
            if low < -.03 and down(t) > 0:
                f[0] = f[0] - [0, low, 0]
                if feet: _plant(rig, f[2], (f[0], f[1]), feet, t)
    J = {j: [[round(float(x), 2) + 0.0 for x in np.clip(p.get(j, Z3), [rig.j[j]["limits"][x][0] - 9 for x in "xyz"], [rig.j[j]["limits"][x][1] + 9 for x in "xyz"])] for _, _, p in fr] for j in rig.order}
    return dict(length=round(float(length), 4), loop=loop, times=[round(float(t), 4) for t in times], root=dict(position=[[round(float(x), 4) + 0.0 for x in f[0]] for f in fr], rotation=[[round(float(x), 2) + 0.0 for x in f[1]] for f in fr]), joints=J, **meta), miss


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
        def hits(W, a): M = W[par] @ about(euler(a), J); return sum(int((inside(np.linalg.inv(W[b]) @ M, P0, b) & free[b]).sum()) for b in bodies)
        todo = []
        for t in mid:
            a, b, s = pose_at(t); W = rig.solve(s, (a, b)); a0 = np.asarray(s.get(j, np.zeros(3)), float)
            if hits(W, a0) > .05 * len(P0): todo.append((t, W, a0))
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
                need.append(n); left += k0
            cost = left * 100 + max(need)
            if best is None or cost < best[0]: best = (cost, ax, sg, np.array(need))
        _, ax, sg, need = best; at = np.array([t for t, *_ in todo]); T = times[-1]
        for i, t in enumerate(times):
            dt = np.abs(at - t); dt = np.minimum(dt, T - dt) if loop else dt; gap = (times[min(i + 1, len(times) - 1)] - times[max(i - 1, 0)]) / 2; w = float((need - rate * np.maximum(dt - gap, 0)).max())
            if w > 0: a = np.array(fr[i][2].get(j, np.zeros(3)), float); a[ax] = np.clip(a[ax] + sg * w, *lim[ax]); fr[i][2][j] = a


def sample(A, t):
    """Play a clip back the way game code does: linear between keys.  -> pose, root"""
    ts = np.array(A["times"]); t = t % A["length"] if A["loop"] else min(max(t, 0), A["length"]); i = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2)); u = (t - ts[i]) / (ts[i + 1] - ts[i]); f = lambda k: tuple(np.array(k[i]) * (1 - u) + np.array(k[i + 1]) * u); return {n: f(k) for n, k in A["joints"].items()}, (f(A["root"]["position"]), f(A["root"]["rotation"]))


def fit(make, rig, name):
    """make(sink, reach) -> clip, miss.  Bends the legs a little more and shortens the movement until every foot reaches its target."""
    sink, reach = 0.0, 1.0
    for _ in range(9):
        A, miss = make(sink, reach)
        if miss < .012: break
        sink += .030 * leg_len(rig); reach *= .94
    if miss >= .02: print("   note: %s: a leg is %.2f studs short of its target; use a smaller stride or a lower hip" % (name, miss))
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
    W = rig.solve(*sample(A, t)); P = [rig.hull[p] @ W[p][:3, :3].T + W[p][:3, 3] for p in parts if p in rig.hull] if getattr(rig, "hull", None) else []; return np.concatenate(P) if P else np.zeros((1, 3))


def _round(P, n=300):
    """Smallest circle round points (x, z). -> centre, radius"""
    c = P.mean(0)
    for i in range(1, n): q = P[np.argmax(((P - c) ** 2).sum(1))]; c = c + (q - c) / (i + 1)
    return c, float(np.sqrt(((P - c) ** 2).sum(1).max()))


def mark_hit(rig, A, t, parts, radius=None, window=None, into=None, path=None):
    """Writes hitPoint, hitRadius and hitReach (in the creature's own space) for the blow at time t.  parts: what strikes.
    A blow on the spot (slam, bite, stomp): hitPoint is the middle of the lowest .5 studs of those parts at time t.  A swing (path=True, chosen when the hit window is longer than .4 s): the middle of the ground it passes over in front of the creature.
    hitRadius: how far round hitPoint a player is hurt: the striking parts where they land (less than 3 studs above the lowest point), or the whole path of a swing, plus half a player.
    hitReach: only how far forward of the creature's centre the blow gets; it is not a radius.  into: a dict to write to instead of the clip (see second_hit)."""
    P = _strikes(rig, A, t, parts); o = A if into is None else into; c = P[P[:, 1] < P[:, 1].min() + .5].mean(0); w = o["hitWindow"] = [round(float(x), 3) for x in (window or o.get("hitWindow") or (max(t - .06, 0), min(t + .12, A["length"])))]; top = c[1] + 5.5; R = 0.0; most = max(7.0, .62 * rig.H); W = [_strikes(rig, A, u, parts) for u in np.linspace(max(w[0], 0), min(w[1], A["length"]), 7)]
    if path is None: path = w[1] - w[0] > .4
    if path:
        Q = np.concatenate(W); Q = Q[(Q[:, 2] < .5) & (Q[:, 1] < top)]
        if len(Q) > 4: m, R = _round(Q[:, [0, 2]]); c = np.array([m[0], c[1], m[1]])
    if not R:
        for q in [P] + W[-3:]:                                                           # where the blow has landed, not the way there
            q = q[(q[:, 1] < c[1] + 3) & (q[:, 2] < max(c[2] + 1.0, 0) + 1e-6)] if len(q) > 4 else q                                           # low enough to hit anyone, and not the shoulder behind it
            if len(q): R = max(R, float(np.percentile(np.hypot(q[:, 0] - c[0], q[:, 2] - c[2]), 80)))
    o["hitPoint"] = [round(float(x), 2) for x in c]; o["hitRadius"] = round(float(radius if radius is not None else np.clip(R, .5, most) + HALF_PLAYER), 2); o["hitReach"] = round(float(-min(q[:, 2].min() for q in ([P] + W if path else [P]))), 2); return A


def second_hit(rig, A, t, parts, window=None, radius=None, path=None):
    """A second blow in the same clip: written to A["secondHit"] with the same fields as the first (hitTime, hitWindow, hitPoint, hitRadius, hitReach).  Further blows go to the list A["moreHits"]."""
    w = [round(float(x), 3) for x in (window or (t - .06, t + .10))]; o = dict(hitTime=round(float(t), 3), hitWindow=w); mark_hit(rig, A, t, parts, radius, w, o, path)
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
    """Heavy walk for any base.  pace > 1 is slower, stride is step length, lift is foot height, sway is body roll.  neck, head: how the head is carried (degrees)."""
    return dict(quad=_walk_quad, biped=_walk_biped, multi=_walk_multi, skirt=_glide)[rig.base](rig, pace, stride, lift, bob, sway, neck, head, jaw, speed, **kw)


def _step(rig, l, t, T, sweep, duty, lift, heel, centre=0.0, out=0.0):
    """One foot: slides back at ground speed while planted, swings forward in an arc."""
    u = (t / T - l["phase"]) % 1; z0 = -sweep / 2 + centre
    if u < duty: w = u / duty; return roll(rig, l, (l["side"] * out, 0, z0 + sweep * w), heel * ease(w, .70, 1.0))
    w = (u - duty) / (1 - duty); k = w * w * (3 - 2 * w); o, p = roll(rig, l, (l["side"] * out, 0, z0 + sweep * (1 - k)), heel * (1 - ease(w, 0, .38))); o = o + [0, lift * np.sin(np.pi * w) ** .9, 0]; return o, p - .6 * heel * np.sin(np.pi * ease(w, 0, .75)) * (1 - w) + 6 * np.sin(np.pi * ease(w, .55, 1))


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
        return bake(rig, "walk", T, np.linspace(0, T, 33), body, lambda l, t: _step(rig, l, t, T, sw, duty, .55 * L * lift, 24, c["Front" in l["name"]]), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T, "PawDown"))
    return fit(make, rig, "walk")


def _walk_biped(rig, pace, stride, lift, bob, sway, neck, head, jaw, speed, duty=.62):
    L = scale(rig); T = 1.75 * slow(rig) * pace; nk = 7 if neck is None else neck

    def make(sink, reach):
        sw = 2.7 * L * stride * reach
        def body(t):
            a = 2 * np.pi * t / T; c2 = np.cos(2 * (a - .63)); s = np.sin(a - .38)
            return dict(pos=(-.28 * L * sway * s, -(.30 * L + sink) - .11 * L * bob * c2, 0), rot=(-3 + 1.2 * c2, 7 * np.cos(a), 4 * sway * s), Waist=(-9 - 1.5 * np.cos(2 * a - 2.2), -12 * np.cos(a), -6.5 * sway * s), Neck=(nk + 2 * np.cos(2 * a - 2.8), 5 * np.cos(a), 3 * s), Head=(head - 2, 0, 0), Jaw=(jaw, 0, 0),
                        ArmL=(6 - 22 * np.cos(a - .25), 0, 12), ElbowL=(24 - 9 * np.cos(a - .6), 0, 0), WristL=(6, 0, 0), ArmR=(6 + 22 * np.cos(a - .25), 0, 12), ElbowR=(24 + 9 * np.cos(a - .6), 0, 0), WristR=(6, 0, 0))
        return bake(rig, "walk", T, np.linspace(0, T, 33), body, lambda l, t: _step(rig, l, t, T, sw, duty, .55 * L * lift, 28, .10 * L, .08 * L), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T))
    return fit(make, rig, "walk")


def _walk_multi(rig, pace, stride, lift, bob, sway, neck, head, jaw, speed, duty=.70):
    L = scale(rig); T = 2.3 * slow(rig) * pace; nk = 5 if neck is None else neck

    def make(sink, reach):
        sw = .60 * rig.size["reach"] * stride * reach
        def body(t):
            a = 2 * np.pi * t / T; return dict(pos=(.10 * L * sway * np.sin(a), -(.10 * L + sink) + .07 * L * bob * np.cos(2 * a), 0), rot=(1.2 * np.sin(2 * a), 2.5 * np.sin(a), 2.2 * sway * np.sin(a)), Waist=(-6 + 1.5 * np.sin(2 * a + 1), -5 * np.sin(a), -3 * np.sin(a)), Neck=(nk + 2 * np.sin(2 * a), 4 * np.sin(a), 0), Head=(head, 0, 2 * np.sin(a)), Jaw=(jaw, 0, 0),
                                               ArmR=(12 + 7 * np.sin(a), 0, 12), ArmL=(12 - 7 * np.sin(a), 0, 12), ElbowR=(34 + 6 * np.sin(a - .5), 0, 0), ElbowL=(34 - 6 * np.sin(a - .5), 0, 0), WristR=(4, 0, 0), WristL=(4, 0, 0))
        return bake(rig, "walk", T, np.linspace(0, T, 41), body, lambda l, t: _step(rig, l, t, T, sw, duty, .55 * L * lift, 0), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T))
    return fit(make, rig, "walk")


def _glide(rig, pace, stride, lift, bob, sway, neck, head, jaw, speed):
    U = rig.H / 11; T = 3.2 * pace; nk = 4 if neck is None else neck; g = speed or 2.8 * stride * U ** .5 / pace

    def body(t):
        a = 2 * np.pi * t / T; return dict(pos=(.10 * U * sway * np.sin(a), .05 * U * bob * (1 + np.sin(2 * a)), 0), rot=(-1.5 + .8 * np.sin(2 * a), 5 * np.sin(a), 1.6 * sway * np.sin(a + .6)), Waist=(-5 + 2.5 * np.sin(2 * a + .8), -8 * np.sin(a), -4 * np.sin(a + .6)), Neck=(nk + 2 * np.sin(2 * a + 1.5), 6 * np.sin(a + .5), 4 * np.sin(a)), Head=(head, 0, 0), Jaw=(jaw, 0, 0),
                                           ArmR=(24 + 9 * np.sin(a), 0, 22 + 5 * np.sin(2 * a)), ArmL=(24 + 9 * np.sin(a + 2.2), 0, 22 + 5 * np.sin(2 * a + 1)), ElbowR=(48 + 10 * np.sin(a - .6), 0, 0), ElbowL=(48 + 10 * np.sin(a + 1.6), 0, 0), WristR=(-18 + 8 * np.sin(a - 1.2), 0, 0), WristL=(-18 + 8 * np.sin(a + 1), 0, 0), Hem=(2.5 * np.sin(2 * a + 2), 5 * np.sin(a - .8), 3 * np.sin(a)))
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
        return bake(rig, "bite", T, grid(T, (up, 1.45 * p), hit), body, feet if rig.legs else None, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.26 * p, 3), round(1.45 * p, 3)], events=[dict(t=round(.30 * p, 3), name="Growl"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "bite"); return mark_hit(rig, A, hit, [rig.j[h["head"]]["part"] for h in rig.heads])


def howl(rig, pace=1.1, neck=None, up=34, up_head=33, crouch=1.0, gape=40):
    """Sinks on its haunches, throws the head back and howls.  up, up_head: how far the neck and head tip back."""
    L = scale(rig); p = pace * slow(rig) ** .5; n0 = -7 if neck is None else neck; T = 3.6 * p

    def make(sink, rc):
        def body(t):
            u = t / p; k = float(curve(u, [(0, 0), (1.1, 1), (2.7, 1), (3.6, 0)])[0]); s = np.sin(t * 31) * ease(u, 1, 1.3) * (1 - ease(u, 2.4, 2.7)); c = k * crouch * rc
            return dict(pos=(0, -.10 * L - sink - .16 * L * c, .34 * L * c), rot=(13 * c, 0, 0), Spine=(-13 * c, 0, 0), Neck=(n0 + up * k + .5 * s, 0, 0), Head=(3 + up_head * k + .8 * s, 0, 0), Jaw=curve(u, [(0, -6), (.8, -8), (1.25, -gape), (2.5, -gape * .9), (2.9, -8), (3.6, -6)]), Tail=(-22 * k, 0, 0))
        return bake(rig, "howl", T, np.linspace(0, T, 28), body, (lambda l, t: (np.zeros(3), 0)) if rig.legs else None, events=[dict(t=round(1.2 * p, 3), name="HowlStart"), dict(t=round(2.6 * p, 3), name="HowlEnd")])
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
    A = fit(make, rig, "sweep"); return mark_hit(rig, A, mid, sum((_under(rig, a["sh"]) for a in rig.arms if a["side"] == m), []), path=True)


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
        return bake(rig, name, T, grid(T, (up, hit + .1 * p), hit), body, feet if rig.legs else None, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(hit - .04 * p, 3), round(hit + .12 * p, 3)], events=[dict(t=round(up, 3), name="Swing"), dict(t=round(hit, 3), name="Slam"), dict(t=round(T, 3), name="Recovered")])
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
        return bake(rig, "stagger", T, grid(T, (0, .6 * p), *([(.5 * p, 1.1 * p)] if rig.base == "quad" else [])), body, feet if rig.legs else None, weakSpotOpen=ex, events=[dict(t=0.0, name="Hit"), dict(t=ex[0], name="WeakSpotOpen"), dict(t=ex[1], name="WeakSpotClosing"), dict(t=round(T, 3), name="Recovered")])
    return fit(make, rig, "stagger")


# ================================================================ deaths
def death(rig, pace=1.0, lean=None, slide=None):
    """Staggers, the legs give way, the body comes down and stays lying on its own shape; the last pose is held.  Until `legsGiveWay` (seconds, written to the clip) planted feet do not move at all.
    Dogs: sink on to the belly, the paws slide out by at most `slide` studs.  Two legs: down on the knees, then forward on to the chest.  Skirts: tip over the front edge of the hem.  Many legs: the body drops between the feet and the trunk folds forward.
    lean: final sideways roll in degrees."""
    A = dict(quad=_death_quad, biped=_death_biped, skirt=_death_skirt, multi=_death_multi)[rig.base](rig, pace, lean, slide)[0]; return A


def _splay(rig, amount, turn=lambda t: 0.0):
    """feet(): planted, then sliding outwards by `amount(t)` studs.  turn(t): degrees by which the knees of a dog fall outwards."""
    def feet(l, t):
        d = np.array(rig.j[l["foot"]]["pos"], float); c = np.array(rig.j[rig.order[0]]["pos"], float); d = d - c; d[1] = 0
        if rig.base == "quad": d = np.array([.6 * l["side"], 0, -1.0 if "Front" in l["name"] else 1.0])
        k = turn(t) * l["side"]; return d / max(np.linalg.norm(d), 1e-6) * amount(t), 0, -.4 * k, -k if "Front" in l["name"] else k
    return feet


def _death_quad(rig, pace, lean, slide):
    p = pace * slow(rig) * 1.05; T = 3.2 * p; L = scale(rig); f0, f1 = .45, 1.45; k = lambda q: [(a * p, *b) for a, *b in q]; S = rig.size.get("shoulder", rig.H); ln = (3 if rig.wheels else 10 * float(np.clip(5 / S, .5, 1))) if lean is None else lean; out = min(.17 * S, .8) if slide is None else slide; F_ = {}
    for w in rig.wheels: F_[rig.j[w["joint"]]["parent"]] = (0, 0, 66 * w.get("side", 1 if "Right" in w["joint"] else -1))
    ch = lambda t: tracks(t, pos=k([(0, (0, -.10 * L, 0)), (.3, (0, -.04 * L, .06 * L)), (T / p, (0, -.10 * L, 0))]), rot=k([(0, 0), (.3, 3), (1.0, (-9, 0, 2), "in"), (1.5, (-2, 0, 4)), (2.0, (0, 0, ln), "in"), (T / p, (0, 0, ln))]), Spine=k([(0, 0), (1.0, 7), (1.6, (0, 3, 3)), (T / p, (0, 4, 4))]), Neck=k([(0, -7), (.35, 16), (1.0, (-10, 5, 0), "in"), (1.6, (-24, 10, 2)), (2.1, (-30, 14, 5)), (T / p, (-30, 14, 5))]), Head=k([(0, 3), (.35, 20), (1.0, (2, 0, 6)), (2.1, (2, 8, 34)), (T / p, (2, 8, 36))]), Jaw=k([(0, -6), (.4, -34), (1.2, -12), (2.0, -10), (T / p, -14)]), Tail=k([(0, 0), (.5, 26), (1.7, (-26, 8, 0)), (T / p, (-30, 10, 0))]),
                          Waist=k([(0, -6), (.4, 14), (1.5, (-30, 0, 0), "in"), (T / p, (-34, 6, 6))]), ArmR=k([(0, A0), (.4, (60, 0, 40)), (1.6, (30, 0, 16)), (T / p, (30, 0, 14))]), ArmL=k([(0, A0), (.4, (60, 0, 40)), (1.6, (30, 0, 16)), (T / p, (30, 0, 14))]))
    ev = [dict(t=round(1.2 * p, 3), name="ChestHitsGround"), dict(t=round(1.6 * p, 3), name="BodyDown"), dict(t=round(2.2 * p, 3), name="FadeGlow")]; g = lambda t: float(curve(t / p, [(f0, 0), (f1, 1, "in")])[0]); ts = grid(T, (f0 * p, f1 * p), n=30); more = dict(holds=True, legsGiveWay=round(f0 * p, 3), events=ev)
    if rig.legs:
        best = None
        for turn in (48, 38, 28, 18, 8):                                                 # the knees fall outwards as far as the joints allow
            A, m = bake(rig, "death", T, ts, ch, _splay(rig, lambda t: out * g(t), lambda t: turn * g(t)), down=g, **more); over = sum(max(rig.j[j]["limits"][x][0] - min(k[i] for k in ks), max(k[i] for k in ks) - rig.j[j]["limits"][x][1], 0) for j, ks in A["joints"].items() for i, x in enumerate("xyz"))
            if best is None or over < best[0] - .5: best = (over, A, m)
            if over < .05: break
        return best[1:]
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
    return bake(rig, "death", T, grid(T, (.95 * p, 1.75 * p), (2.15 * p, 3.05 * p), (2.75 * p, 3.4 * p), n=30), body, feet, down=lambda t: float(ease(t, 2.7 * p, 3.05 * p)), prone=True, holds=True, legsGiveWay=round(.95 * p, 3), events=[dict(t=round(1.75 * p, 3), name="KneesDown"), dict(t=round(3.05 * p, 3), name="BodyDown"), dict(t=round(3.3 * p, 3), name="FadeGlow"), dict(t=round(T, 3), name="End")])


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


def clips(rig, kind, change=None):
    """The default set for a "dog" or "boss".  change: {clip: dict(settings)} adjusts a default, {clip: function(rig)} replaces it or adds a new one, {clip: None} leaves it out.
    Any attack also takes hitRadius=<studs> among its settings, to set the radius by hand."""
    base = dict(DOG if kind == "dog" else BOSS); change = dict(change or {})
    if kind != "dog" and not rig.arms and rig.base == "quad": base = dict(walk=walk, stomp=stomp, bite=bite, stagger=stagger, death=death)
    out = {}
    for n in list(base) + [c for c in change if c not in base]:
        c = change.get(n, {})
        if c is None: continue
        hr = None if callable(c) else (c := dict(c)).pop("hitRadius", None)
        r = c(rig) if callable(c) else globals()[n](rig, **c) if n not in base else base[n](rig, **c); out[n] = r[0] if isinstance(r, tuple) else r
        if hr is not None: out[n]["hitRadius"] = round(float(hr), 2)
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
