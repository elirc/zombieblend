"""How Clamjaw moves: it waddles with its shell ajar and clacking, opens it a click at a time in a play bow, and snaps it shut on whoever stands in front."""
from kit import *
from motion import scale, slow, fit, grid, roll, mark_hit, sample, Z3

RIG = [None]


def ears(A, back):
    """Adds to the ears' own bobbing.  back(t) -> (degrees laid back, degrees fallen outwards)"""
    for n, s in (("RightEar", 1), ("LeftEar", -1)): A["joints"][n] = [[round(float(np.clip(e[0] + b, -58, 58)), 2), e[1], round(float(np.clip(e[2] - s * o, -58, 58)), 2)] for e, (b, o) in ((e, back(t)) for e, t in zip(A["joints"][n], A["times"]))]
    return A


NECK, OUT, TURN = -4, .45, 0                                                          # the dead head hangs this far, the feet slide this far, the knees fall this far


def slerp(A, B, g):
    """Rotation g (0..1) of the way from A to B."""
    R = A.T @ B; c = np.clip((np.trace(R) - 1) / 2, -1, 1); a = np.degrees(np.arccos(c))
    if a < .05: return A
    u = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a > 179: k = np.argmax(np.diag(R)); u = R[:, k] + np.eye(3)[k]
    return A @ axis_rot(u / np.linalg.norm(u), a * g)


def near(e, last):
    """The same rotation, written with the angles closest to the ones before."""
    return min((c - 360 * np.round((c - last) / 360) for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180]))), key=lambda c: float(np.abs(c - last).sum()))


def soles_up(rig, A, most=.05):
    """While the legs fold, a paw that would dip into the floor is turned back towards flat, only as far as needed."""
    for i, t in enumerate(A["times"]):
        W = rig.solve(*sample(dict(A, loop=False), t))
        for l in rig.legs:
            n, sh = l["foot"], rig.j[l["low"]]["part"]; H = rig.hull[l["part"]]; J = np.array(rig.j[n]["pos"], float); now = euler(A["joints"][n][i]); low = lambda R: float(((H - J) @ (W[sh][:3, :3] @ R).T)[:, 1].min() + (W[sh] @ np.append(J, 1))[1])
            if low(now) >= -most: continue
            G = W[sh][:3, :3] @ now; f = G @ [0, 0, -1.0]; y = np.degrees(np.arctan2(-f[0], -f[2])); flat = W[sh][:3, :3].T @ euler((0, y, 0)); best = max(np.linspace(0, 1, 11), key=lambda g: min(low(slerp(now, flat, g)), -most) - .001 * g); A["joints"][n][i] = [round(float(x), 2) for x in near(to_euler(slerp(now, flat, best)), np.array(A["joints"][n][max(i - 1, 0)]))]
    return A


def no_flip(rig, A, jump=28):
    """A folding leg passes a point where its knee could go either way, and the solver changes its mind.  The keys on both sides of that moment are joined directly instead."""
    ts = np.array(A["times"])
    for l in rig.legs:
        js = [l["up"], l["low"], l["foot"]]; K = {j: np.array(A["joints"][j], float) for j in js}; bad = [i for i in range(1, len(ts)) if max(abs(K[j][i] - K[j][i - 1]).max() for j in js) > jump]
        if not bad: continue
        a, b = max(min(bad) - 1, 0), min(max(bad), len(ts) - 1)
        for j in js:
            for i in range(a + 1, b): u = ease(ts[i], ts[a], ts[b]); A["joints"][j][i] = [round(float(x), 2) for x in K[j][a] * (1 - u) + K[j][b] * u]
    return A


def _hop(L, p, go, start, land, back, home, r):
    """Front paws come forward with the lunge and go home again; hind paws push off."""
    def feet(l, t):
        t = t / p
        if "Front" not in l["name"]: return roll(RIG[0], l, Z3, float(key(t, [(0, 0), (start, 0), (land, 26), (back - .1, 18), (home, 0)])[0]))
        d = 0.0 if l["side"] > 0 else .07; k = float(key(t, [(start + d, 0), (land + d, go), (back + d, go), (home - .08 + d, 0)])[0]); y = .60 * bump(t, start + d, land + d) + .40 * bump(t, back + d, home - .08 + d); return np.array([0, y * L, -k * r]), 14 * bump(t, start + d, land + d)
    return feet


def walk(rig): return motion.walk(rig, pace=1.62, stride=.92, lift=1.05, bob=.9, sway=1.55, neck=-3, head=1, jaw=-2)


def bite(rig):
    """A play bow: rump up, chest down, while the shell opens in three clicks.  It trembles wide open, hops forwards and snaps shut, then shakes what it caught like a toy."""
    RIG[0] = rig; L = scale(rig); p = 1.62 * slow(rig); T = 3.5 * p; up, hit = 1.46 * p, 1.76 * p; k = lambda q: [(a * p, *b) for a, *b in q]
    clicks = lambda *v_: [(0, v_[0]), (.30, v_[0]), (.44, v_[1]), (.66, v_[1] + .06 * (v_[2] - v_[1])), (.80, v_[2]), (1.02, v_[2] + .06 * (v_[3] - v_[2])), (1.16, v_[3])]

    def make(sink, rc):
        r = L * rc

        def body(t):
            y = -.10 * L - sink; w = 11 * np.sin((t - 1.95 * p) * 17) * ease(t, 1.90 * p, 2.02 * p) * (1 - ease(t, 2.3 * p, 2.65 * p)); tr = 1.2 * np.sin(t * 34) * ease(t, 1.1 * p, 1.25 * p) * (1 - ease(t, 1.44 * p, 1.50 * p))
            q = tracks(t, pos=k([(0, (0, y, 0)), (1.16, (0, y - .30 * L, .42 * r)), (1.46, (0, y - .34 * L, .50 * r)), (1.76, (0, y - .20 * L, -1.15 * r), "in"), (2.05, (0, y - .30 * L, -1.10 * r)), (2.6, (0, y - .16 * L, -.80 * r)), (3.5, (0, y, 0))]),
                       rot=k([(0, 0), (1.16, -9), (1.46, -11), (1.72, 3), (1.86, -4), (2.4, -2), (3.5, 0)]), Spine=k([(0, 0), (1.16, -5), (1.46, -6), (1.76, 3), (2.4, 2), (3.5, 0)]),
                       Neck=k([(0, -3), (1.16, 20), (1.46, 24), (1.74, 0, "in"), (1.88, -6), (2.5, -4), (3.5, -3)]), Head=k(clicks(1, 12, 23, 33) + [(1.46, 36), (1.76, -5, "in"), (1.92, 0), (2.5, 2), (3.5, 1)]), Jaw=k(clicks(-2, -22, -42, -62) + [(1.46, -66), (1.755, 11, "in"), (2.55, 10), (2.95, -9), (3.5, -2)]), Tail=k([(0, 0), (1.2, -14), (1.46, -18), (1.8, 16), (3.5, 0)]))
            q["Head"] = q["Head"] + [tr, .8 * w, w]; q["Neck"] = q["Neck"] + [0, .5 * w, 0]; q["Tail"] = q["Tail"] + [0, 16 * np.sin(t * 13) * ease(t, .5 * p, .9 * p) * (1 - ease(t, 1.4 * p, 1.6 * p)), 0]; return q
        return bake(rig, "bite", T, grid(T, (up, 2.05 * p), hit, n=int(T * 12)), body, _hop(L, p, 1.05, 1.48, 1.74, 2.55, 3.2, r), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.70 * p, 3), round(1.86 * p, 3)], events=[dict(t=round(a * p, 3), name="ShellClick") for a in (.44, .80, 1.16)] + [dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = ears(fit(make, rig, "bite"), lambda t: (float(key(t / p, [(0, 0), (.3, 0), (1.16, 26), (1.60, 34), (1.76, 0), (1.86, -10), (2.1, 0), (3.5, 0)])[0]), 0)); return mark_hit(rig, A, hit, ["Head", "Jaw"])


def howl(rig): return motion.howl(rig, pace=1.55, neck=-3, up=20, up_head=36, gape=62)


def death(rig):
    """The shell gapes, the front legs give way and it claps down on its chin, the rump stays up for a moment and flops, and the shell falls slowly open for good."""
    L = scale(rig); p = 1.60 * slow(rig); T = 3.3 * p; f0, f1 = .55, 1.75; k = lambda q: [(a * p, *b) for a, *b in q]; g = lambda t: float(key(t / p, [(f0, 0), (f1, 1, "in")])[0])
    trem = lambda t: 1.6 * np.sin(t * 27) * ease(t, .1 * p, .3 * p) * (1 - ease(t, .5 * p, .62 * p))

    def body(t):
        q = tracks(t, pos=k([(0, (0, -.10 * L, 0)), (.40, (0, -.02 * L, .16 * L)), (3.3, (0, -.10 * L, 0))]), rot=k([(0, 0), (.40, 4), (1.10, (-9, 0, 2), "in"), (1.45, (-8, 0, 2)), (1.90, (0, 0, -3), "in"), (3.3, (0, 0, -3))]), Spine=k([(0, 0), (1.10, -4), (1.5, (-6, 0, 0)), (1.95, (0, 0, 2)), (3.3, (0, 0, 2))]),
                   Neck=k([(0, -3), (.40, 14), (1.10, 5, "in"), (1.30, 8), (1.95, NECK), (3.3, NECK)]), Head=k([(0, 1), (.40, 24), (1.10, -2, "in"), (1.30, 5), (1.60, 0), (2.1, 2), (2.9, (9, 0, 5)), (3.3, (9, 0, 5))]), Jaw=k([(0, -2), (.36, -48), (1.10, 9, "in"), (1.26, -5), (1.42, 8), (2.0, 4), (2.9, -13), (3.3, -13)]), Tail=k([(0, 0), (.4, -18), (1.5, -12), (2.2, (32, 10, 0)), (3.3, (38, 14, 0))]))
        q["Head"] = q["Head"] + [trem(t), 0, .7 * trem(t)]; return q
    A = soles_up(rig, bake(rig, "death", T, grid(T, (f0 * p, f1 * p), n=36), body, motion._splay(rig, lambda t: OUT * g(t), lambda t: TURN * g(t)), down=g, holds=True, legsGiveWay=round(f0 * p, 3), events=[dict(t=round(1.10 * p, 3), name="ChestHitsGround"), dict(t=round(1.90 * p, 3), name="BodyDown"), dict(t=round(2.4 * p, 3), name="FadeGlow")])[0]); return ears(A, lambda t: (float(key(t / p, [(0, 0), (.4, 20), (1.1, -8), (1.9, 0), (3.1, 30)])[0]), float(key(t / p, [(0, 0), (1.6, 0), (3.1, 34)])[0])))


CLIPS = dict(walk=walk, bite=bite, howl=howl, death=death)
