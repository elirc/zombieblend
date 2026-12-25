"""Mother Tallow's motion.  Every arm is solved from where its wrist should be, so the lower hands stay on the floating eye and blows land on the table.
Targets are Blender axes in studs, written for her RIGHT side.  frame "T" moves with the torso, "R" with the table, "E" with the eye.  Hand turns are degrees in Roblox axes, change from rest."""
from kit import *

SIDES = ((1, "Right"), (-1, "Left"))
A_REST, B_REST = (3.70, .70, 9.70), (1.62, 1.60, 6.22)
A_POLE, B_POLE = (1.0, -.45, -.55), (1.0, .0, -.35)
_last = {}
EYE_DOWN = [20.0]                                                                            # how far the eye has to turn away from the floor at the end of the death; death() works it out


def _F(a, n): a = a / np.linalg.norm(a); n = n - a * (n @ a); n = n / np.linalg.norm(n); return np.stack([a, n, np.cross(a, n)], 1)


def _near(e, prev):
    """The same rotation written with the angles closest to the previous key, so that playback between keys never spins round."""
    alt = [np.array(e, float), np.array([e[0] + 180, 180 - e[1], e[2] + 180], float)]
    return min((prev + (q - prev + 180) % 360 - 180 for q in alt), key=lambda q: np.abs(q - prev).sum())


def reach(rig, pose, names, target, pole, turn):
    """Two-bone arm to a wrist position, both given in the root's frame (Roblox axes).  turn: hand rotation relative to the torso."""
    sh, el, wr = names; W = rig.solve({k: pose.get(k, (0, 0, 0)) for k in ("Waist",)})["UpperTorso"]; Wi = np.linalg.inv(W); S, E, H = (np.array(rig.j[n]["pos"], float) for n in names)
    T = (Wi @ np.append(target, 1))[:3]; p = Wi[:3, :3] @ pole; a, b = E - S, H - E; la, lb = np.linalg.norm(a), np.linalg.norm(b); d = T - S; L = np.linalg.norm(d); u = d / L; L = np.clip(L, abs(la - lb) + .05, (la + lb) * .995); w = p - u * (p @ u); w /= np.linalg.norm(w)
    c = (la * la + L * L - lb * lb) / (2 * la * L); a2 = u * la * c + w * la * np.sqrt(max(1 - c * c, 0)); b2 = u * L - a2; n0, n2 = np.cross(a, b), np.cross(a2, b2)
    R1 = _F(a2, n2) @ _F(a, n0).T; R12 = _F(b2, n2) @ _F(b, n0).T; out = dict(zip(names, (to_euler(R1), to_euler(R1.T @ R12), to_euler(R12.T @ euler(turn)))))
    for j, e in out.items(): pose[j] = _last[j] = _near(e, _last.get(j, np.zeros(3)))


def _to_root(rig, pose, frame_, p):
    """Point (Blender axes) carried by the torso, the table or the eye -> root frame, Roblox axes."""
    p = b2r(np.asarray(p, float))
    if frame_ == "R": return p
    W = rig.solve({k: pose.get(k, (0, 0, 0)) for k in ("Waist", "Eye")}); return (W["UpperTorso" if frame_ == "T" else "Weak_Eye"] @ np.append(p, 1))[:3]


def place(rig, pose, t, keys):
    """keys: {"A" or "B" (+ "R"/"L" for one side): [(time, frame, wrist, pole, turn[, "in"]) ...]}: blends between the keys and solves both arms of the pair."""
    for s, n in SIDES:
        for pr, tag in (("A", ""), ("B", "2")):
            k = keys.get(pr + ("R" if s > 0 else "L")) or keys[pr]; i = max([q for q in range(len(k)) if k[q][0] <= t] or [0]); g = k[i]; h = k[min(i + 1, len(k) - 1)]; u = float(np.clip((t - g[0]) / max(h[0] - g[0], 1e-6), 0, 1)); m = h[5] if len(h) > 5 else ""; u = u ** 2.4 if m == "in" else 1 - (1 - u) ** 2.4 if m == "out" else u * u * (3 - 2 * u); fl = np.array([s, 1, 1.0]); q = []
            for z in (g, h): q.append((_to_root(rig, pose, z[1], np.asarray(z[2], float) * fl), b2r(np.asarray(z[3], float) * fl), np.asarray(z[4], float) * np.array([1, s, s])))
            reach(rig, pose, [n + x + tag for x in ("UpperArm", "LowerArm", "Hand")], *(q[0][c] * (1 - u) + q[1][c] * u for c in range(3)))


def rest(t0, dA=(0, 0, 0), tA=(0, 0, 0), dB=(0, 0, 0), tB=(0, 0, 0)): return (t0, "T", tuple(np.add(A_REST, dA)), A_POLE, tA), (t0, "E", tuple(np.add(B_REST, dB)), B_POLE, tB)


def clip_layers(rig):
    """The hook the kit calls for every key of every clip."""
    def layer(name, t, T, pose):
        if t == 0: _last.clear()
        a = 2 * np.pi * t / T; ra, rb = rest(0); A, B, E = [ra, (T, *ra[1:])], [rb, (T, *rb[1:])], None; keys = dict(A=A, B=B)
        if name == "walk":                                                                    # conducting slowly, one hand after the other
            E = (2.6 * np.sin(2 * a + 1), 4.5 * np.sin(a), 0); sw = lambda p: (0.0, "T", (3.70 + .22 * np.sin(a + p), .70 + .40 * np.cos(a + p), 9.70 + .42 * np.sin(a + p)), A_POLE, (16 * np.sin(a + p - 1.0), 8 * np.cos(a + p), 6 * np.sin(a + p))); keys = dict(AR=[sw(0)], AL=[sw(2.2)], B=[(0, "E", B_REST, B_POLE, (5 * np.sin(2 * a), 0, 0))])
        if name == "stagger":                                                                 # hands fly up, then she clutches her head and leaves the eye unguarded
            p = T / 3.5; E = key(t / p, [(0, 0), (.25, (14, -10, 0)), (.8, (-5, 14, 5)), (1.5, (-4, -9, 0)), (2.6, (-4, 6, 0)), (3.5, 0)])
            keys = dict(A=[ra, (.25 * p, "T", (4.1, -.1, 10.6), A_POLE, (50, 0, 0), "out"), (1.3 * p, "T", (1.25, 1.05, 10.35), (1, .5, -.6), (62, 62, 0)), (2.6 * p, "T", (1.25, 1.05, 10.30), (1, .5, -.6), (62, 62, 0)), (T, *ra[1:])],
                        B=[rb, (.3 * p, "T", (3.0, 1.2, 7.6), B_POLE, (30, 0, 0), "out"), (1.2 * p, "R", (2.15, 1.75, 5.02), (1, 0, .3), (-8, -10, 80)), (2.6 * p, "R", (2.15, 1.75, 5.02), (1, 0, .3), (-8, -10, 80)), (T, *rb[1:])])
        if name == "death":                                                                   # falls across her own table; the eye drops and rolls aside
            p = T / 4.4; E = key(t / p, [(0, 0), (.6, (16, 0, 0)), (1.5, (6, 8, 0)), (2.3, (-5, 26, 0), "in"), (3.0, (EYE_DOWN[0], 40, 0), "in"), (4.4, (EYE_DOWN[0], 40, 0))])
            keys = dict(A=[ra, (.6 * p, "T", (3.9, .1, 10.9), A_POLE, (55, 0, 0)), (1.7 * p, "T", (3.3, 1.9, 8.6), A_POLE, (10, 0, 0)), (3.0 * p, "R", (2.05, 2.75, 4.98), (1, -.2, .7), (-26, 8, 0), "in"), (T, "R", (2.05, 2.80, 4.95), (1, -.2, .7), (-30, 8, 0))],
                        B=[rb, (.6 * p, "E", (2.0, 1.6, 6.5), B_POLE, (20, 0, 0)), (1.6 * p, "T", (2.5, 1.0, 6.6), B_POLE, (20, 0, 30)), (2.9 * p, "R", (1.15, 2.35, 4.98), (1, 0, .4), (-12, 12, 82), "in"), (T, "R", (1.15, 2.35, 4.98), (1, 0, .4), (-12, 12, 82))])
        if name == "rap":                                                                      # all four hands go up, hang there trembling, and slam on the table
            j = .05 * np.sin(t * 41) * ease(t, 1.1, 1.4) * (1 - ease(t, 1.95, 2.0)); up_, hit, rel = 2.0, 2.28, 3.0; E = key(t, [(0, 0), (up_, (-3, 0, 0)), (hit, (-4, 0, 0), "in"), (hit + .28, (13, 0, 0), "out"), (hit + .72, (-3, 0, 0), "in"), (hit + .95, (3, 0, 0), "out"), (hit + 1.2, 0), (T, 0)])
            keys = dict(A=[ra, (1.25, "T", (2.75, -.15, 11.55), (1, -.5, -.1), (72, 0, 0)), (up_, "T", (2.55 + j, -.45, 11.75), (1, -.5, -.1), (84, 0, 0)), (hit, "R", (2.30, 1.55, 5.02), (1, -.3, .6), (-6, 12, 0), "in"), (rel, "R", (2.30, 1.55, 5.02), (1, -.3, .6), (-6, 12, 0)), (T - .3, *ra[1:]), (T, *ra[1:])],
                        B=[rb, (1.25, "T", (2.30, 1.15, 8.35), (1, -.2, -.6), (62, 0, 0)), (up_, "T", (2.35 + j, .95, 8.60), (1, -.2, -.6), (74, 0, 0)), (hit, "R", (1.38, 2.10, 5.02), (1, 0, .4), (-10, 10, 84), "in"), (rel, "R", (1.38, 2.10, 5.02), (1, 0, .4), (-10, 10, 84)), (T - .3, *rb[1:]), (T, *rb[1:])])
        if name == "gaze":                                                                     # the eye rises, all hands frame it, and its stare sweeps across the arena
            up_, hit, end = 2.2, 2.5, 4.0; tr = (.8 * np.sin(t * 37) * ease(t, 1.2, 1.6) * (1 - ease(t, end, end + .3)), 0, 0); E = key(t, [(0, 0), (.5, (-3, 0, 0)), (up_, (31, 0, 0)), (hit, (24, 0, 0), "in"), (end, (24, 0, 0)), (T - .4, 0), (T, 0)]) + tr
            keys = dict(A=[ra, (1.5, "T", (4.05, -.55, 10.5), A_POLE, (58, -18, 0)), (up_, "T", (4.15, -.75, 10.8), A_POLE, (72, -22, 0)), (hit, "E", (1.75, 1.55, 7.55), (1, -.4, .3), (4, 34, 34), "in"), (end, "E", (1.75, 1.55, 7.55), (1, -.4, .3), (4, 34, 34)), (T - .3, *ra[1:]), (T, *ra[1:])], B=[rb, (up_, "E", B_REST, B_POLE, (14, 0, 0)), (end, "E", B_REST, B_POLE, (10, 0, 0)), (T, *rb[1:])])
        if name == "sweep":                                                                    # the upper left hand rakes round the front at chest height
            up_, mid, end = 1.8, 2.15, 2.5; E = key(t, [(0, 0), (up_, (4, -10, 0)), (end, (2, 12, 0)), (T, 0)]); far = lambda x, y, z: ("R", (x, y, z), (1, .1, .8))
            keys = dict(AL=[ra, (.9, "T", (4.3, -.9, 9.6), A_POLE, (20, -30, 0)), (up_, "T", (4.5, -1.5, 9.2), (1, -.6, .3), (10, -48, 0)), (mid, *far(4.35, 2.9, 5.8), (-8, 6, 10), "in"), (end, *far(1.0, 4.45, 5.7), (-6, 62, 0), "out"), (end + .45, *far(.4, 4.2, 6.2), (-6, 70, 0)), (T - .3, *ra[1:]), (T, *ra[1:])],
                        AR=[ra, (up_, "T", (3.5, 1.1, 10.1), A_POLE, (30, 10, 0)), (end, "T", (4.1, -.4, 9.2), A_POLE, (10, -20, 0)), (T, *ra[1:])], B=B)
        if E is None: E = (0, 0, 0)
        pose["Eye"] = np.asarray(E, float); place(rig, pose, t, keys)
    return layer


def rap(rig):
    up, hit, rel, T = 2.0, 2.28, 3.0, 4.5
    def move(t): return tracks(t, pos=[(0, 0), (up, (0, .30, .35)), (hit, (0, 0, -.30), "in"), (rel, (0, 0, -.25)), (T, 0)], rot=[(0, 0), (up, 4), (hit, -5, "in"), (rel, -4), (T, 0)], Waist=[(0, -5), (1.25, 8), (up, 13), (hit, -27, "in"), (hit + .25, -22), (rel, -23), (T, -5)], Neck=[(0, 4), (up, (-10, 0, 0)), (hit, 12, "in"), (rel, 14), (T, 4)], Head=[(0, 0), (up, -8), (hit, 14, "in"), (rel, 10), (T, 0)], Hem=[(0, 0), (up, -1.5), (hit, 0, "in"), (hit + .25, (0, 3, 0)), (hit + .55, (0, -2, 0)), (rel, 0), (T, 0)])
    A = bake(rig, "rap", T, motion.grid(T, (up, hit + .16), (hit + .1, hit + 1.2), hit), move, windUpEnds=up, hitTime=hit, hitWindow=[2.24, 2.42], shockwave=dict(origin="table", at=hit, note="a ring of hot wax runs out along the floor from under the hem"), events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=hit, name="TableRap"), dict(t=rel, name="Release"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A[0], hit, ["RightHand", "LeftHand", "RightHand2", "LeftHand2"]), A[1]


def gaze(rig):
    up, hit, end, T = 2.2, 2.5, 4.0, 5.6
    def move(t): return tracks(t, pos=[(0, 0), (up, (0, .25, .45)), (hit, (0, .1, -.25), "in"), (end, (0, .1, -.25)), (T, 0)], rot=[(0, 0), (up, (3, 26, 0)), (hit, (-3, 26, 0)), (end, (-3, -26, 0)), (T - .3, 0), (T, 0)], Waist=[(0, -5), (up, 9), (hit, -9, "in"), (end, -9), (T, -5)], Neck=[(0, 4), (up, (-12, 0, 0)), (hit, 6, "in"), (end, 6), (T, 4)], Head=[(0, 0), (up, (-16, 0, 0)), (hit, 0), (T, 0)], Hem=[(0, 0), (up, (-1, 6, 0)), (hit, (1, 8, 0)), (end, (.5, -8, 0)), (T, 0)])
    A = bake(rig, "gaze", T, motion.grid(T, (up, hit + .1), hit, end, n=50), move, windUpEnds=up, hitTime=hit, hitWindow=[hit, end], beam=dict(origin="Weak_Eye", direction="straight ahead of the eye", note="turns from her left to her right"), events=[dict(t=0.0, name="WindUp"), dict(t=up, name="EyeOpens"), dict(t=hit, name="BeamStart"), dict(t=end, name="BeamEnd"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A[0], hit, ["Weak_Eye"]), A[1]


def rake(rig):
    up, mid, end, T = 1.8, 2.15, 2.5, 4.3
    def move(t): return tracks(t, pos=[(0, 0), (up, (0, 0, .3)), (end, (0, 0, -.3)), (T, 0)], rot=[(0, 0), (up, (0, 16, 0)), (end, (-3, -16, 0)), (end + .4, (-2, -12, 0)), (T, 0)], Waist=[(0, -5), (up, (-2, 24, 3)), (mid, (-24, 6, 6), "in"), (end, (-22, -24, 2), "out"), (end + .45, (-16, -20, 0)), (T, -5)], Neck=[(0, 4), (up, (4, -16, 0)), (mid, (14, -4, 0)), (end, (10, 14, 0)), (T, 4)], Hem=[(0, 0), (up, (0, 8, 0)), (end, (.5, -10, 0)), (T, 0)])
    A = bake(rig, "sweep", T, motion.grid(T, (up, end + .1), mid), move, windUpEnds=up, hitTime=mid, hitWindow=[1.98, end], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=end, name="SwingEnd"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A[0], mid, ["LeftHand"]), A[1]


def death(rig):
    """She drops across her own table, her weight tips it over the front of the hem, and it crashes on to its side: the table lies on its cloth, she lies in front of it with her cheek on the floor and her arms flung out."""
    p = (rig.H / 11) ** .5 * 1.05; T = 4.4 * p; Z = (0, 0, 0); J = np.array(rig.j["Root"]["pos"], float); low = lambda ps, pose={}: motion._low(rig, rig.solve(pose, (Z, (flat, 0, 0))), ps); k = lambda q: [(c * p, *e) for c, *e in q]
    flat = 0; flat = motion._tilt(rig, ["Hem"], ["Skirt"], {}, -120, -75); floor = low(["Hem"])                  # the pitch at which the rim of the table and the hem touch the floor together
    EYE_DOWN[0] = float(min(range(12, 61), key=lambda x: abs(low(["Weak_Eye"], {"Eye": (x, 40, 0)}) - floor - .03)))
    H = rig.hull["Hem"]; edge = H[H[:, 1] < H[:, 1].min() + 1.0]; edge = edge[edge[:, 2].argmin()] * [0, 1, 1]; waist, neck, head = (-14, 0, 0), (56, 25, 10), (-20, 0, 0)

    def body(t):
        s = 1.2 * np.sin(t * 9) * ease(t, 1.1 * p, 1.4 * p) * (1 - ease(t, 1.9 * p, 2.1 * p))
        q = tracks(t, rot=k([(0, 0), (.5, (6, 8, 2)), (.95, (2, -8, -2)), (1.6, (-5, 0, 0), "in"), (2.0, (-7, 0, 0)), (3.0, (flat, 4, 0), "in"), (3.4, (flat, 7, 0)), (T / p, (flat, 7, 0))]), Waist=k([(0, -5), (.5, (16, 10, 0)), (.95, (4, -10, 0)), (1.6, -30, "in"), (2.0, -34), (3.0, waist), (T / p, waist)]),
                   Neck=k([(0, 4), (.5, 20), (1.6, -22, "in"), (2.0, -14), (3.0, neck), (T / p, neck)]), Head=k([(0, 0), (.5, 8), (1.6, -8), (2.4, -4), (3.0, head), (T / p, head)]), Level=k([(0, 1), (1.9, 1), (2.3, 0), (T / p, 0)]))
        q["rot"] = q["rot"] + [s, 0, 0]; tip = J + euler(q["rot"]) @ (edge - J); q["pos"] = np.array([0, (max(edge[1] - tip[1], 0) if q["rot"][0] < -7 else 0) + .12 * bump(t, 3.0 * p, 3.3 * p), (edge - tip)[2] * ease(-q["rot"][0], 0, 12) if q["rot"][0] < 0 else 0]); return q
    return bake(rig, "death", T, motion.grid(T, (2.0 * p, 3.05 * p), (2.7 * p, 3.4 * p), n=36), body, None, down=lambda t: float(ease(t, 2.7 * p, 3.0 * p)), prone=True, holds=True, legsGiveWay=round(2.0 * p, 3), events=[dict(t=round(2.0 * p, 3), name="Topples"), dict(t=round(3.0 * p, 3), name="BodyDown"), dict(t=round(3.3 * p, 3), name="FadeGlow"), dict(t=round(T, 3), name="End")])


def tighten(rig, anims, joints, slack=8):
    """Safe limits for the solved arms: what the clips use, plus a little."""
    for j in joints:
        k = np.concatenate([np.array(A["joints"][j]) for A in anims.values()]); rig.j[j]["limits"] = {x: (float(np.floor(k[:, i].min() - slack)), float(np.ceil(k[:, i].max() + slack))) for i, x in enumerate("xyz")}
    return anims
