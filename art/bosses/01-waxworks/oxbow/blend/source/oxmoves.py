"""Clips for Oxbow.  The kit's legs have three joints, the horns only two (root and halfway), so the horns get a solver of their own here:
the tip is put on the floor and rolls over its own rounded end, the halfway joint bends in the plane of the horn.
Offsets are in Roblox axes: x right, y up, z back (forward is negative)."""
from kit import *

TIP_R = .24                                                                                  # radius of the rounded horn tip


def arm(rig, horn):
    """Tells the rig where the horns are and makes the kit's bake() place them together with the feet."""
    rig.horn = {s: tuple(b2r(np.asarray(horn[k], float) * [s, 1, 1]) for k in ("root", "mid", "tip")) for s in (1, -1)}
    if getattr(motion, "_ox", False): return
    plain = motion._plant; motion._ox = True

    def plant(rig, pose, root, feet, t):
        miss = plain(rig, pose, root, feet, t); f = getattr(rig, "horns", None); fold = getattr(rig, "fold", None)
        if fold:                                                                             # legs that have let go of the floor turn smoothly into a given pose
            for j, a in fold[1].items(): k = fold[0](j, t); R0 = euler(pose[j]); w = rotvec(R0.T @ euler(a)) * k; n = np.linalg.norm(w); pose[j] = to_euler(R0 @ (axis_rot(w / n, np.degrees(n)) if n > 1e-7 else np.eye(3)))
        if fold and len(fold) > 2:
            for j, a in fold[2](t).items(): pose[j] = pose[j] + np.asarray(a, float)
        if f is None: return miss
        W = rig.solve(pose, root)["Head"]
        for s in (1, -1):
            spec = list(f(s, t)); spec[0] = np.array(spec[0], float); n = "Right" if s > 0 else "Left"
            for _ in range(5 if fold else 1):                                                # falling: the bow of the horn may reach the floor before its tip does
                a, m = solve_horn(rig, s, W, *spec); pose.update(a)
                if not fold: break
                low = motion._low(rig, rig.solve(pose, root), [n + "HornLower"])
                if low > -.03: break
                spec[0][1] += -low * 1.15
            miss = max(miss, m)
        return miss
    motion._plant = plant


def rotvec(R):
    a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)); w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]); return w * (a / (2 * np.sin(a)) if a > 1e-5 else .5)


def arc(a, b):
    """Shortest rotation that turns direction a into b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); w = np.cross(a, b); s = np.linalg.norm(w); return np.eye(3) if s < 1e-9 else axis_rot(w / s, np.degrees(np.arctan2(s, a @ b)))


def solve_horn(rig, s, W, off, air=0.0, loc=(0, 0, 0), swivel=0.0, ground=True):
    """off: where the tip stands, from its rest place (world).  air 0..1: how far it is carried by the head instead, at loc from its place on the head.  swivel: turns the halfway joint round the line from root to tip."""
    H, K, A = rig.horn[s]; n = "Right" if s > 0 else "Left"; v0, w0 = K - H, A - K; h = np.cross(v0, w0); h /= np.linalg.norm(h); a, b = np.linalg.norm(v0), np.linalg.norm(w0); b0 = np.arctan2(np.linalg.norm(np.cross(v0, w0)), v0 @ w0); roll_ = np.zeros(3); m = np.array([s, 1, 1.0])
    for _ in range(4):
        held = (W @ np.append(A + np.asarray(loc, float) * m, 1))[:3]; goal = (A + np.asarray(off, float) * m + roll_) * (1 - air) + held * air; goal[1] = max(goal[1], A[1] + 1.6 * air) if ground else goal[1]      # off the floor before it moves sideways, and down only where it lands
        d = W[:3, :3].T @ (goal - (W @ np.append(H, 1))[:3]); L = np.linalg.norm(d); full, least = np.sqrt(a * a + b * b + 2 * a * b * np.cos(np.radians(6))), abs(a - b) * 1.02; short = max(L - full, least - L, 0); L_ = np.clip(L, least, full)
        c = np.arccos(np.clip((L_ ** 2 - a * a - b * b) / (2 * a * b), -1, 1)) - b0; R2 = axis_rot(h, np.degrees(c)); p = v0 + R2 @ w0; R1 = arc(p, d)
        if swivel: R1 = axis_rot(d / np.linalg.norm(d), swivel * s) @ R1
        G = W[:3, :3] @ R1 @ R2; roll_ = TIP_R * np.cross(rotvec(G), [0, 1.0, 0])             # a ball that rolls on the floor: its middle moves, the point that touches does not slide
    return {n + "HornUpper": to_euler(R1), n + "HornLower": to_euler(R2)}, short


def lay_horn(rig, s, W, other=None):
    """Where a horn comes to lie when the head is at W: tip, collar and everything between them as near to the floor as the joints allow, and not through the head or the body.  -> tip offset, swivel, cost"""
    n = "Right" if s > 0 else "Left"; up, low = n + "HornUpper", n + "HornLower"; best = None; H = W["Head"]; A = rig.horn[s][2]; here = (H @ np.append(rig.horn[s][0], 1))[:3]; C, R, mid = rig.horn_line; C = b2r(C * [s, 1, 1]); back = {p: np.linalg.inv(W[p]) for p in rig.shapes}
    def cut(M1, M2):                                                                         # deepest point of the horn inside the head, neck or body
        P = np.concatenate([C[4:mid] @ M1[:3, :3].T + M1[:3, 3], C[mid:] @ M2[:3, :3].T + M2[:3, 3]]); r = np.r_[R[4:mid], R[mid:]]; gap = -9.0 if other is None else float((r[:, None] + other[1][None] - np.linalg.norm(P[:, None] - other[0][None], axis=2)).max()); return max(gap, *[float((r - f(r2b(P @ back[p][:3, :3].T + back[p][:3, 3]).astype(F))).max()) for p, f in rig.shapes.items()]), P, r
    todo = []
    for x in np.arange(-9, 9.1, 1.0):
        for z in np.arange(-9, 5.1, 1.0):
            if not 3.0 < np.hypot(x, z) < 9.4 or s < 0 and z > -2: continue
            for sw in np.arange(-180, 180, 20):
                off = np.array([s * (here[0] + x - s * abs(A[0])), 0, here[2] + z - A[2]]); a, miss = solve_horn(rig, s, H, off, swivel=sw)
                if miss > .05: continue
                M1 = H @ about(euler(a[up]), rig.j[up]["pos"]); M2 = M1 @ about(euler(a[low]), rig.j[low]["pos"]); y1 = rig.hull[up] @ M1[1, :3] + M1[1, 3]; y2 = rig.hull[low] @ M2[1, :3] + M2[1, 3]; over = sum(max(abs(e) - l, 0) for q in a.values() for e, l in zip(q, (118, 85, 118)))
                todo.append((16 * max(-.02 - y2.min(), 0) + 16 * max(-.06 - y1.min(), 0) + .5 * over + (y1.mean() + 1.4 * y2.mean() + .0010 * abs(sw) if s < 0 else .25 * (y1.mean() + y2.mean()) + .012 * abs(sw) + .10 * abs(np.hypot(x, z) - 6.0)), off, float(sw), M1, M2))
    for c, off, sw, M1, M2 in sorted(todo, key=lambda q: q[0]):
        if best is not None and c >= best[2]: break
        d, P, r = cut(M1, M2); c += 5 * max(d - .10, 0)
        if best is None or c < best[2]: best = (off, sw, float(c), (P, r))
    return best


# ------------------------------------------------------------------ helpers
def about_hips(rig, rot, spine, hip):
    """Root position that puts the middle between the hip joints `hip` studs from its rest place, for a body turned by rot."""
    H = np.mean([rig.j[l["up"]]["pos"] for l in rig.legs], 0); W = rig.solve({"Spine": spine}, ((0, 0, 0), rot))["Hips"]; return H + np.asarray(hip, float) - (W @ np.append(H, 1))[:3]


def clip(rig, name, T, times, tr, feet, horns, **meta):
    """tr(t) -> channels with `hip` (how far the hips are moved) instead of `pos`."""
    def move(t):
        q = tr(t); q["pos"] = about_hips(rig, q["rot"], q.get("Spine", (0, 0, 0)), q.pop("hip")); return q
    rig.horns = horns; A, miss = bake(rig, name, T, np.unique(np.round(times, 4)), move, feet, guard="trunk", **meta); rig.horns = None
    if miss > .02:
        print("   note: %s: a leg or horn falls %.2f studs short" % (name, miss))
    return A


still = lambda l, t: ((0, 0, 0), 0)
BASE = dict(hip=(0, -.16, 0), rot=(0, 0, 0), Neck=(0, 0, 0), Head=(0, 0, 0), Jaw=(-3, 0, 0))


# ------------------------------------------------------------------ walk
def walk(rig, T=3.4, duty=.70, sweep=3.0):
    """Like a man on crutches: hind foot, horn, hind foot, horn.  Before a horn is lifted the whole front leans on to the other one, and the head throws the free horn forward."""
    ph = {1: .78, -1: .28}                                                                   # when each horn lands; hind feet: left 0, right .5
    def feet(l, t): return motion._step(rig, l, t, T, sweep, duty, .85, 26, .10)
    def horns(s, t):
        u = (t / T - ph[s]) % 1; z0 = -sweep / 2 - .15
        if u < duty: return (0, 0, z0 + sweep * u / duty),
        w = (u - duty) / (1 - duty); k = w * w * (3 - 2 * w); return (1.15 * np.sin(np.pi * w), 1.45 * np.sin(np.pi * w) ** .8, z0 + sweep * (1 - k)),
    def tr(t):
        a = 2 * np.pi * t / T; q = a - 2 * np.pi * (ph[1] - .15)                              # q = 0: the right horn is in the middle of its swing
        lean = np.cos(q); heave = np.cos(2 * q)
        return dict(hip=(.22 * np.sin(a + .5), -.34 + .10 * np.cos(2 * a - .6), 0), rot=(2.2 * heave + 1.0, 4.5 * np.cos(q + .5), 5.5 * lean), Spine=(-1.5 * heave, -5 * np.cos(q + .5), -4.5 * lean), Neck=(2.5 * np.cos(2 * q - .7), 7 * np.cos(q + .35), 3 * lean), Head=(-2 + 3 * np.cos(2 * q - 1.3), 5 * np.cos(q + .1), 3 * np.cos(q - .3)), Jaw=(-5 - 4 * np.cos(2 * q - 1.6), 0, 0))
    ev = [dict(t=round(ph[s] * T, 3), name="HornDown", part=("Right" if s > 0 else "Left") + "HornLower") for s in (-1, 1)] + motion._steps(rig, T, "HoofDown")
    return clip(rig, "walk", T, np.linspace(0, T, 41), tr, feet, horns, loop=True, groundSpeed=round(sweep / (duty * T), 3), stridePerCycle=round(sweep / duty, 3), dutyFactor=duty, events=sorted(ev, key=lambda e: e["t"]))


# ------------------------------------------------------------------ slam: rocks back, drives both tips down together
def slam(rig):
    T, up, hit = 5.4, 2.30, 2.58; land = np.array([-.35, 0, -2.7])
    def tr(t):
        q = tracks(t, hip=[(0, (0, -.16, 0)), (.6, (0, -.45, -.45)), (1.8, (0, -.55, .10)), (up, (0, -.42, .22)), (hit, (0, -.38, -1.15), "in"), (2.8, (0, -.72, -1.15)), (3.5, (0, -.45, -.80)), (T, (0, -.16, 0))],
                   rot=[(0, 0), (.6, -5), (1.8, (25, 0, 0)), (up, (29, 0, 0)), (hit, (-12, 0, 0), "in"), (2.8, (-13.5, 0, 0)), (3.3, (-7, 0, 0)), (3.95, (-3, 3, 4)), (4.6, (-1, -3, -4)), (T, 0)],
                   Spine=[(0, 0), (.6, 3), (1.8, -14), (up, -16), (hit, 8, "in"), (3.4, 5), (T, 0)],
                   Neck=[(0, 0), (.6, -9), (1.8, 14), (up, 21), (hit, -20, "in"), (2.9, -21.5), (3.5, -10), (4.2, (4, -6, 0)), (T, 0)],
                   Head=[(0, 0), (.6, -8), (1.8, 12), (up, 18), (hit, 6, "in"), (2.9, 2), (3.6, 4), (T, 0)],
                   Jaw=[(0, -3), (1.2, -8), (up, -30), (hit, -4), (3.0, -16), (T, -3)])
        q["rot"] = q["rot"] + [0, 0, .7 * np.sin(t * 17) * ease(t, 1.7, 1.9) * (1 - ease(t, 2.25, 2.35))]; return q
    def horns(s, t):
        o0, o1 = (3.35, 4.05) if s > 0 else (4.15, 4.85); back = float(ease(t, o0, o1)); off = land * (1 - back) + np.array([.5, 1.25, 0]) * np.sin(np.pi * np.clip((t - o0) / (o1 - o0), 0, 1))
        if t < up: return np.zeros(3), float(ease(t, 1.08, 1.70)), np.array([.55, .25, -.35]) * ease(t, 1.1, up), 0
        k = float(key(t, [(up, 1), (hit, 0, "in")])[0]); return off, k, np.array([.55, .25, -.35]), 0
    A = clip(rig, "slam", T, motion.grid(T, (.6, 1.3), (up, hit + .12), hit, n=40), tr, still, horns, windUpEnds=up, hitTime=hit, hitWindow=[hit - .05, hit + .14], events=[dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=3.35, name="PullsFree"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["RightHornLower", "LeftHornLower"])


# ------------------------------------------------------------------ sweep: leans on the left horn, drags the right one across the floor
def sweep(rig):
    T, up, end = 6.0, 2.15, 3.45; hit = 2.95
    c = np.array([1.0, -4.2])                                                                # middle of the arc on the floor (x, z in Roblox axes)
    def path(t):                                                                             # the right tip: out to the side, across the floor, home again
        A = np.array(rig.horn[1][2]); u = float(key(t, [(up, 0), (end, 1)])[0]); g = np.radians(100 - 112 * u); r = 5.9 + .5 * np.sin(np.pi * u); q = np.array([c[0] + r * np.sin(g), A[1] + .17, c[1] - r * np.cos(g)]); return q - A
    def horns(s, t):
        if s < 0: k = float(ease(t, .35, .95) - ease(t, 4.9, 5.55)); return np.array([.75, 0, .35]) * k + np.array([0, .8, 0]) * (np.sin(np.pi * ease(t, .35, .95)) + np.sin(np.pi * ease(t, 4.9, 5.55))),
        a = float(ease(t, .95, up)); z = float(ease(t, end, 4.75)); p0 = path(up); p1 = path(end)
        if t < up: return p0 * a + np.array([.6, 2.1, 0]) * np.sin(np.pi * a) ** .9,
        if t < end: return path(t),
        return p1 * (1 - z) + np.array([.9, 1.7, 0]) * np.sin(np.pi * z),
    def tr(t):
        return tracks(t, hip=[(0, (0, -.16, 0)), (.5, (.2, -.3, 0)), (1.3, (-.55, -.55, .15)), (up, (-.60, -.85, .10)), (end, (-.35, -.95, -.35)), (4.3, (-.25, -.5, -.1)), (T, (0, -.16, 0))],
                      rot=[(0, 0), (.5, (0, 2, -3)), (1.3, (-3, -8, 9)), (up, (-8, -13, 11)), (end, (-9, 11, 8)), (4.0, (-5, 8, 5)), (T, 0)],
                      Spine=[(0, 0), (up, (4, 9, -8)), (end, (5, -9, -6)), (T, 0)],
                      Neck=[(0, 0), (.5, (3, 5, 0)), (1.4, (2, -18, 3)), (up, (0, -24, 4)), (end, (4, 24, -2)), (4.2, (4, 10, 0)), (T, 0)],
                      Head=[(0, 0), (1.4, (4, -14, 6)), (up, (8, -20, 8)), (end, (12, 18, -2)), (4.3, (3, 6, 0)), (T, 0)],
                      Jaw=[(0, -3), (up, -12), (hit, -24), (4.0, -8), (T, -3)])
    A = clip(rig, "sweep", T, motion.grid(T, (up, end), hit, n=46), tr, still, horns, windUpEnds=up, hitTime=hit, hitWindow=[up + .1, end], events=[dict(t=up, name="Swing"), dict(t=hit, name="Sweep"), dict(t=round(T, 3), name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["RightHornLower"], path=True)


# ------------------------------------------------------------------ stagger: the horns bow out and the crown with the wick hollow comes down in front of the players
def stagger(rig):
    T = 4.4; op = [1.55, 3.15]
    def tr(t):
        q = tracks(t, hip=[(0, (0, -.16, 0)), (.22, (0, -.45, .32)), (.75, (.15, -.50, .25)), (1.45, (0, -.30, .05)), (3.1, (0, -.28, .05)), (T, (0, -.16, 0))],
                   rot=[(0, 0), (.22, (4, 4, 2)), (.75, (-4, -5, -5)), (1.45, (-17, 0, 2)), (3.1, (-16, 0, 2)), (3.8, (-3, 0, 0)), (T, 0)], Spine=[(0, 0), (.25, (-6, -4, 0)), (1.45, 12), (3.1, 11), (T, 0)],
                   Neck=[(0, 0), (.2, (9, 8, 3)), (.7, (3, -11, -5)), (1.45, -12), (3.1, -11), (3.8, 6), (T, 0)], Head=[(0, 0), (.2, (14, 6, 4)), (.8, (4, -11, -6)), (1.45, -9), (3.1, -8), (3.8, 6), (T, 0)], Jaw=[(0, -3), (.25, -34), (1.2, -14), (3.1, -18), (T, -3)])
        q["Head"] = q["Head"] + [1.4 * np.sin(t * 5.5) * ease(t, 1.5, 1.8) * (1 - ease(t, 2.9, 3.2)), 0, 0]; return q
    def horns(s, t): b = ((.10, .55) if s > 0 else (.55, 1.0)); e = ((3.25, 3.75) if s > 0 else (3.7, 4.2)); k = float(ease(t, *b) - ease(t, *e)); return np.array([1.15, 0, .55]) * k + np.array([0, .75, 0]) * (np.sin(np.pi * ease(t, *b)) + np.sin(np.pi * ease(t, *e))),
    return clip(rig, "stagger", T, motion.grid(T, (0, .5), (.5, 1.1), n=46), tr, still, horns, weakSpotOpen=op, events=[dict(t=0.0, name="Hit"), dict(t=op[0], name="WeakSpotOpen"), dict(t=op[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])


# ------------------------------------------------------------------ death: the left horn folds under it and the whole hill of wax topples over on to its left side
def rest_leg(rig, leg, Wp):
    """Joint angles with which a hind leg comes to lie on the floor under or beside a body on its side."""
    js = [leg["up"], leg["low"], leg["foot"]]; at = [np.array(rig.j[j]["pos"], float) for j in js]; best = None
    for ux in (-50, -35, -20, -5, 10, 25):
        for uz in range(-88, 89, 8):
            U = Wp @ about(euler((ux, 0, uz)), at[0])
            for lx in (-40, -15, 10, 35, 60):
                Lw = U @ about(euler((lx, 0, 0)), at[1])
                for fz in (-60, -30, 0, 30):
                    fx = -15; Fw = Lw @ about(euler((fx, 0, fz)), at[2]); y = [rig.hull[j] @ M[1, :3] + M[1, 3] for j, M in zip(js, (U, Lw, Fw))]; low = min(float(q.min()) for q in y); c = 6 * max(-.03 - low, 0) + 2.0 * max(float(y[2].min()) - .10, 0) + .5 * float(np.mean([q.mean() for q in y])) + .003 * (abs(ux + 12) + abs(uz) + .7 * abs(lx - 12) + .5 * abs(fz))
                    if best is None or c < best[0]: best = (c, dict(zip(js, ((ux, 0, uz), (lx, 0, 0), (fx, 0, fz)))))
    return best


TUCK = (-45, 18, 2.05, 3.25)                                                                 # the leg it falls on is drawn up on the way down


def death(rig):
    T, g0, g1 = 6.4, 1.55, 2.95; fall = lambda t: float(key(t, [(g0, 0), (g0 + .45, .10), (g1, 1, "in")])[0]); J = np.array(rig.j["Root"]["pos"], float); side = np.array([-3, -4, 81.0]); edge = np.array([-2.6, 0, 0])      # it goes over the edge of its left side
    end = dict(Neck=np.array([-6, 24, 0.0]), Head=np.array([14, 16, 0.0]))

    def tr(t):
        u = fall(t); q = tracks(t, hip=[(0, (0, -.16, 0)), (.30, (0, -.42, .30)), (.85, (.25, -.46, .10)), (g0, (-.22, -.42, 0)), (T, (-.22, -.42, 0))], rot=[(0, 0), (.30, (4, 5, 3)), (.85, (-3, -5, -6)), (g0, (0, 3, 5)), (T, (0, 3, 5))],
                   Spine=[(0, 0), (.30, (-6, 0, 0)), (.85, (3, 5, 5)), (g0, (0, -2, -3)), (g1, (4, 5, 0)), (g1 + .25, (0, 3, 0)), (T, (0, 3, 0))],
                   Neck=[(0, 0), (.25, (9, 8, 3)), (.85, (-2, -11, -5)), (g0, (5, 6, 4)), (g1 - .1, (10, -14, -8)), (g1 + .28, end["Neck"], "in"), (g1 + .55, end["Neck"] - [0, 5, 0]), (g1 + .8, end["Neck"]), (T, end["Neck"])],
                   Head=[(0, 0), (.25, (12, 6, 3)), (.85, (-2, -10, -5)), (g0, (8, 4, 4)), (g1 - .1, (16, -12, -8)), (g1 + .28, end["Head"], "in"), (T, end["Head"])], Jaw=[(0, -3), (.35, -30), (g0, -14), (g1, -32), (g1 + .4, -6), (T, -9)], Level=[(0, 1), (g1, 1), (g1 + .6, .35), (T, .35)])
        r = q["rot"] * (1 - u) + side * u; q["pos"] = about_hips(rig, q["rot"], q["Spine"], q.pop("hip"))
        if u > 0: c = J + q["pos"] - edge; c[1] *= 1 - .22 * u; w = np.radians(side[2] * u); p = edge + np.array([c[0] * np.cos(w) - c[1] * np.sin(w), c[0] * np.sin(w) + c[1] * np.cos(w), c[2]]); q["pos"] = p - J; q["pos"][1] += .25 * bump(t, g1, g1 + .35)
        q["rot"] = r; return q
    rig.horns = rig.fold = None; probe = lambda: bake(rig, "death", T, [T], tr, None, down=lambda t: 1.0, probe=T, guard="trunk")[0]; head = [p for p in motion._under(rig, "Neck") if "Horn" not in p and p in rig.hull and p != "NoseRing"]; best = None
    for y in range(-10, 46, 5):                                                              # how far the neck turns until the cheek lies on the floor
        end["Neck"][1] = y; a, b, q = probe(); W = rig.solve(q, (a, b)); low = min(motion._low(rig, W, head), float((W["Head"] @ np.append(rig.horn[-1][0], 1))[1]) - .86); c = abs(low + .02) + (3 if low < -.05 else 0)
        if best is None or c < best[0]: best = (c, y)
    end["Neck"][1] = best[1]; a, b, q = probe(); W = rig.solve(q, (a, b)); left = lay_horn(rig, -1, W); flat = {-1: left, 1: lay_horn(rig, 1, W, left[3])}; legs = {}; print("   neck turns %d, cost %.2f; horns at rest: %s" % (best[1], best[0], {("right" if s > 0 else "left"): [round(float(x), 2) for x in (*f[0], f[1], f[2])] for s, f in flat.items()}))
    for l in rig.legs: c, q = rest_leg(rig, l, W["Hips"]); legs.update(q); print("   %s at rest: cost %.2f %s" % (l["name"], c, list(q.values())))
    late = lambda j: (g0 + .60, g1 - .05) if j.startswith("Right") else (g0 + .85, g1 + .10); rig.fold = (lambda j, t: float(ease(t, *late(j))), legs, lambda t: {"LeftHindLower": (TUCK[0] * bump(t, *TUCK[2:]), 0, 0), "LeftHindUpper": (TUCK[1] * bump(t, *TUCK[2:]), 0, 0)})

    def horns(s, t):
        k = float(key(t, [(g0 + .35, 0), (g1 + .30, 1, "in")] if s > 0 else [(g0 + .15, 0), (g1 - .15, 1)])[0]); off, sw = flat[s][:2]; return off * k + np.array([0, 2.2 if s > 0 else 1.3, 0]) * np.sin(np.pi * k), 0, (0, 0, 0), sw * k
    rig.horns = horns; A, miss = bake(rig, "death", T, np.unique(np.round(motion.grid(T, (0, .5), (g0, g1), (g1, g1 + .6), n=46), 4)), tr, still, guard="trunk", down=lambda t: float(ease(t, g0, g1)), holds=True, legsGiveWay=g0, events=[dict(t=0.0, name="Hit"), dict(t=g0, name="Topples"), dict(t=g1, name="BodyDown"), dict(t=round(g1 + .28, 3), name="HeadDown"), dict(t=round(g1 + .6, 3), name="FadeGlow"), dict(t=T, name="End")]); rig.horns = rig.fold = None
    if miss > .02: print("   note: death: %.2f studs short" % miss)
    return A


CLIPS = dict(walk=walk, slam=slam, sweep=sweep, stagger=stagger, death=death)


def also_feet(cr):
    """The horn tips are feet as well: the checks watch the hoofs and the lower horns alike."""
    make_ = cr.final_clips

    def final():
        cr.rig.legs = [l for l in cr.rig.legs if "Horn" not in l["name"]]; A = make_()
        for n in ("Left", "Right"): cr.rig.legs.append(dict(name=n + "Horn", up=n + "HornUpper", low=n + "HornLower", foot=n + "HornLower", part=n + "HornLower", toe=0.0, hinge=[0, 0, 1.0], phase=0.0, side=-1 if n == "Left" else 1, front=4.0))
        return A
    cr.final_clips = final; return cr
