"""Clips for Taperback.  Offsets are in Roblox axes: x right, y up, z back (forward is negative).
The loose end of the taper is a chain of short pieces.  A clip says in which direction every piece should point (in the creature's space); chain() turns that into joint angles, piece by piece, and keeps the chain out of the floor.
Pieces that are still wound keep their place on the shell, whatever the shell does."""
from kit import *
import taper as tp

N = tp.N
D0 = [unit(b2r(b - a)).astype(float) for a, b in zip(tp.JOINTS, tp.JOINTS[1:])]               # rest directions
LEN = [float(np.linalg.norm(b - a)) for a, b in zip(tp.JOINTS, tp.JOINTS[1:])]
still = lambda l, t: ((0, 0, 0), 0)


def turn(a, b):
    """Smallest rotation that turns direction a into b."""
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float)); c = np.cross(a, b); s = np.linalg.norm(c)
    if s < 1e-7: return np.eye(3)
    return axis_rot(c / s, np.degrees(np.arctan2(s, a @ b)))


def between(a, b, s):
    """Direction part of the way from a to b."""
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float)); c = np.cross(a, b); n = np.linalg.norm(c)
    if n < 1e-7 or s <= 0: return a if s < 1 else b
    return axis_rot(c / n, np.degrees(np.arctan2(n, a @ b)) * s) @ a


def sag(deg, side=0.0):
    """Direction in the plane of symmetry: 0 straight up, 90 forward, 180 down; side turns it towards the creature's right."""
    a, b = np.radians(deg), np.radians(side); return np.array([np.sin(b), np.cos(a) * np.cos(b), -np.sin(a) * np.cos(b)])


def chain(M, want, loose, floor=.02):
    """M: world matrix of the shell.  want(i) -> direction of piece i, loose(i) -> 0 wound, 1 free.  -> angles of the taper's joints and of the flame, which always stands upright"""
    out = {}; R = M[:3, :3]; p = R @ b2r(tp.JOINTS[0]) + M[:3, 3]; S = R; free = False
    for i in range(N):
        s = float(np.clip(loose(i), 0, 1)) if loose else 0.0; free = free or s > 0; d = between(S @ D0[i], want(i), s) if s > 0 else S @ D0[i]; low = tp.RAD[i + 1] + floor; L = LEN[i] + (.40 if i == N - 1 else 0)      # with the wick
        if s > 0 and p[1] + d[1] * L < low:                                             # this end would sink into the floor: lay it on the floor instead
            y = float(np.clip((low - p[1]) / L, -.995, .995)); h = np.array([d[0], 0, d[2]]); h = h / max(np.linalg.norm(h), 1e-6) if np.linalg.norm(h) > .02 else np.array([0, 0, -1.0]); d = h * np.sqrt(1 - y * y) + [0, y, 0]
        R1 = turn(R @ D0[i], d) @ R if free else R; out["Taper%d" % (i + 1)] = to_euler(R.T @ R1); p = p + R1 @ D0[i] * LEN[i]; R = R1
    out["Flame"] = R; return out


def smooth_flame(A, F_):
    """The flame is round, so it may turn about its own axis: for every key take the turn, and the way of writing the angles, that is nearest to the key before.  F_: rotation of the last piece at every key"""
    K = A["joints"]["Flame"]; R0 = np.eye(3); p = np.zeros(3)
    for i, R in enumerate(F_):
        M = R0.T @ R.T; y = np.degrees(np.arctan2(M[2, 0] - M[0, 2], M[0, 0] + M[2, 2])); R0 = R.T @ euler((0, y, 0)); a = to_euler(R0); c = [b + [360 * u, 360 * w, 360 * x] for b in (a, np.array([a[0] + 180, 180 - a[1], a[2] + 180])) for u in (-2, -1, 0, 1, 2) for w in (-1, 0, 1) for x in (-2, -1, 0, 1, 2)]; p = min(c, key=lambda b: np.abs(b - p).sum()); K[i] = [round(float(x), 2) + 0.0 for x in p]
    return A


def clip(rig, name, T, times, move, feet=still, aim=lambda t: (None, None), **meta):
    """bake, then lay the taper on the shell as it really moves: aim(t) -> want, loose for chain()."""
    A, miss = bake(rig, name, T, np.unique(np.round(times, 4)), move, feet, guard="trunk", **meta)
    if miss > .02: print("   note: %s: a slab hangs %.2f studs short" % (name, miss))
    last = []
    for k, t in enumerate(A["times"]):
        W = rig.solve({"Shell": A["joints"]["Shell"][k]}, (A["root"]["position"][k], A["root"]["rotation"][k]))["Shell"]
        c = chain(W, *aim(t)); last.append(c.pop("Flame"))
        for j, a in c.items(): A["joints"][j][k] = [round(float(x), 2) + 0.0 for x in a]
    return smooth_flame(A, last)


def with_fore(rig, move, share):
    """Slabs 1 and 2 go up with the front of the body: share = how much of its turn each one follows.  As soon as one tilts it is held clear of the floor, so that its back edge does not scrape."""
    def feet(l, t):
        k = share.get(l["name"])
        if not k: return (0, 0, 0), 0
        q = move(t); a = np.asarray(q["Fore"], float) if np.ndim(q["Fore"]) else np.array([q["Fore"], 0, 0], float); x = a[0] * k(t); A = np.array(rig.j[l["foot"]]["pos"], float); W = rig.solve({"Fore": (x, 0, 0)}, (q["pos"], (0, 0, 0)))["Fore"]; o = (W[:3, :3] @ A + W[:3, 3] - A) * float(ease(x, 1.0, 4.0)); x = x * float(ease(x, .4, 2.0)); h = getattr(rig, "hull", {}).get(rig.j[l["foot"]]["part"])
        if h is not None: low = float(((h - A) @ euler((x, 0, 0)).T)[:, 1].min()) + A[1] + o[1]; o[1] += max(.13 * float(ease(x, .3, 1.5)) - low, 0) if x > .3 else 0
        return o, x
    return feet


# ------------------------------------------------------------------ walk: one slab after another lifts, sets down further on; the spire nods after the body
def walk(rig, T=3.0, duty=.66, sweep=1.5):
    def feet(l, t):
        u = (t / T - l["phase"]) % 1; h = sweep / 2
        if u < duty: return (0, 0, -h + sweep * u / duty), 0
        w = (u - duty) / (1 - duty); return (0, (.34 if l["name"] == "Slab6" else .48) * np.sin(np.pi * w) ** .6, h - sweep * ease(w, .10, .90)), 4.0 * np.sin(2 * np.pi * w) * np.sin(np.pi * w)      # first up, then forward, then down: no edge drags
    def move(t):
        a = 2 * np.pi * t / T; s, c = np.sin(a), np.cos(a); q = dict(pos=(.10 * s, -.05 + .05 * np.cos(2 * a), 0), rot=(.8 * np.sin(2 * a), 2.0 * c, 1.0 * s), Fore=(2.2 * np.sin(a + .8), -3.5 * np.cos(a + .5), 1.2 * s), Head=(-2 + 4 * np.sin(a + .1), -5 * np.cos(a - .1), 2 * s), Tail=(1.8 * np.sin(a - 1.5), 5 * np.cos(a - 1.0), 0),
                 Shell=(1.6 * np.sin(2 * a - 1.0) + .8, 1.5 * np.sin(a - .4), 3.2 * np.sin(a - .9)), RightStalk=(5 * np.sin(a - .8), 0, 5 * np.sin(a - .6)), LeftStalk=(7 * np.sin(a - 1.1), 5 * np.sin(a - .5), 6 * np.sin(a - 1.0))); return q
    return clip(rig, "walk", T, np.linspace(0, T, 37), move, feet, loop=True, groundSpeed=round(sweep / (duty * T), 3), stridePerCycle=round(sweep / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))


# ------------------------------------------------------------------ lash: three turns unwind from the tip down and stand up straight, then the whole length cracks down over the head
def lash(rig):
    T, tall, up, hit, lift, wind = 9.4, 2.85, 3.75, 4.22, 5.1, 6.2; REST = 35.0                # tall: the whole taper stands in one line; up: drawn back; hit: on the floor
    spire = [(0, 0), (tall - .25, 30), (tall + .1, 30), (up, -10), (hit, 74, "in"), (lift, 70), (wind + .3, 14), (T - .8, -2), (T, 0)]      # degrees the spire has come up from its lean of 35
    over = lambda i: float(np.interp(i / (N - 1), (0, .10, .22, .50, .80, 1), (74, 104, 134, 151, 158, 146)))
    def move(t):
        q = tracks(t, pos=[(0, 0), (1.2, (0, -.05, .1)), (up, (0, -.05, .40)), (hit, (0, -.20, -.42), "in"), (lift, (0, -.18, -.34)), (wind + .5, (0, -.05, .1)), (T, 0)], rot=[(0, 0), (up, (2.5, 0, 0)), (hit, (-3.0, 0, 0), "in"), (lift, (-2.5, 0, 0)), (wind, 0), (T, 0)],
                   Fore=[(0, 0), (tall, 1), (up, 4), (hit, (2.5, 0, 0), "in"), (lift, 2.5), (wind, 1), (T, 0)], Head=[(0, 0), (1.4, (6, 8, 0)), (tall, (12, -5, 0)), (up, (14, 0, 0)), (hit, (4, 0, 0), "in"), (lift, 3), (wind, 4), (T, 0)], Tail=[(0, 0), (up, -3), (hit, 5, "in"), (lift, 4), (T, 0)],
                   RightStalk=[(0, 0), (1.4, (12, 0, 0)), (up, (20, 0, -6)), (hit - .15, (44, 0, -14), "in"), (hit + .2, (50, 0, -14)), (lift, (38, 0, -10)), (wind + 1, (4, 0, 0)), (T, 0)], LeftStalk=[(0, 0), (up, (14, 0, 6)), (hit, (-10, 0, 0), "in"), (hit + .25, (12, 0, 8)), (lift, 0), (T, 0)])
        q["Shell"] = (-key(t, spire)[0], 0, 2.5 * np.sin(2.4 * t) * ease(t, .3, 1) * (1 - ease(t, tall - .6, tall))); return q
    def aim(t):
        go = lambda i: ease(t, .40 + (N - 1 - i) * .088, .98 + (N - 1 - i) * .088); back = lambda i: ease(t, wind + .1 + i * .118, wind + .72 + i * .118); lean = key(t, spire)[0] - REST
        def want(i):
            u = i / (N - 1); sway = 10 * np.sin(2.6 * t - i * .32) * (1 - ease(t, tall - .7, tall - .1)) + 7 * np.sin(2.4 * t - i * .3) * ease(t, wind - .3, wind + .4); col = lean - 9 * u * ease(t, tall, up) - 6 * (1 - ease(t, tall - .8, tall - .1)); lag = .0125 * i
            k = float(np.clip((t - up - lag) / (hit - up - .0125 * (N - 1)), 0, 1)) ** 1.8; r = ease(t, lift + .030 * i, wind + .15 + .02 * i); deg = col + (over(i) - col) * k; deg = deg + (lean - 6 * u - deg) * r; return sag(deg, sway * .8 + 5 * np.sin(i * .55) * k * (1 - r))
        return want, lambda i: go(i) * (1 - back(i))
    A = clip(rig, "lash", T, motion.grid(T, (tall, up), (up, hit + .06), (hit + .06, hit + .5), hit, n=80), move, aim=aim, windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .06, 3), hit + .12], weakSpotOpen=[1.7, 7.4], events=[dict(t=.40, name="Unwind"), dict(t=tall, name="StandsUp"), dict(t=up, name="Swing"), dict(t=hit, name="Crack"), dict(t=wind, name="Rewind"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["Taper%d" % i for i in range(N - 5, N + 1)], path=False)


# ------------------------------------------------------------------ wave: the front of the foot peels off the floor, stands up like a breaking wave and falls flat
def wave(rig):
    T, up, hit = 7.0, 2.7, 3.12; PK = 54.0
    def move(t):
        q = tracks(t, pos=[(0, 0), (up - .4, (0, -.10, .50)), (up, (0, -.08, .55)), (hit, (0, -.20, -.10), "in"), (hit + .5, (0, -.16, -.05)), (T, 0)], rot=[(0, 0), (T, 0)],
                   Fore=[(0, 0), (.45, 0), (up - .45, PK), (up, PK + 5), (hit, 0, "in"), (hit + .14, 3.0), (hit + .3, 0, "in"), (T, 0)], Head=[(0, 0), (.45, -8), (1.5, 12), (up - .45, -20), (up, -30), (hit - .12, -14), (hit, -3, "in"), (hit + .5, -8), (5.2, 2), (T, 0)],
                   Tail=[(0, 0), (up, 5), (hit, -5, "in"), (4.4, 1), (T, 0)], Shell=[(0, 0), (up - .4, (5, 0, 0)), (up, (7, 0, 0)), (hit, (-6, 0, 0), "in"), (hit + .35, (5, 0, 3)), (hit + .8, (-3, 0, -2)), (hit + 1.3, (1.5, 0, 1)), (5.6, 0), (T, 0)],
                   RightStalk=[(0, 0), (1.3, (14, 0, 0)), (up, (-22, 0, 0)), (hit, (30, 0, 0), "in"), (hit + .25, (-30, 0, 0)), (hit + .7, (12, 0, 0)), (5.0, 0), (T, 0)], LeftStalk=[(0, 0), (1.3, (10, 0, 0)), (up, (-30, 0, 0)), (hit, (24, 0, 0), "in"), (hit + .25, (-36, 0, 4)), (hit + .7, (14, 0, 0)), (5.0, 0), (T, 0)])
        return q
    feet = with_fore(rig, move, dict(Slab1=lambda t: float(key(t, [(0, 1.0), (up, 1.03), (hit, 1.0, "in"), (T, 1)])[0]), Slab2=lambda t: .70))
    A = clip(rig, "wave", T, motion.grid(T, (.4, 1.2), (up, hit + .3), hit, n=60), move, feet, windUpEnds=up, hitTime=hit, hitWindow=[hit - .05, hit + .15], weakSpotOpen=[1.3, hit - .08], events=[dict(t=.45, name="Peel"), dict(t=up, name="Fall"), dict(t=hit, name="Slap"), dict(t=T, name="Recovered")])
    return motion.mark_hit(rig, A, hit, ["Slab1Sole", "Slab2Sole", "Head"], path=False)


# ------------------------------------------------------------------ stagger: the loose turns slump off the spire and leave the glowing stump bare
def stagger(rig):
    T, op, cl = 6.4, 1.35, 3.5
    def move(t):
        q = tracks(t, pos=[(0, 0), (.25, (0, -.05, .45)), (.8, (.2, -.22, .25)), (1.4, (0, -.30, .15)), (cl, (0, -.30, .12)), (T, 0)], rot=[(0, 0), (.25, (3, 3, 3)), (.8, (-1, -3, -3)), (1.4, 0), (T, 0)],
                   Fore=[(0, 0), (.25, (9, 6, 3)), (.8, (0, -8, -3)), (1.4, (1, 0, 0)), (cl, (1, 0, 0)), (T, 0)], Head=[(0, 0), (.25, (24, 10, 6)), (.8, (4, -14, -6)), (1.5, (1, 6, 5)), (2.4, (3, -5, 4)), (cl, (1, 4, 5)), (5.0, 3), (T, 0)], Tail=[(0, 0), (.3, (4, 8, 0)), (.9, (-3, -8, 0)), (1.5, 0), (T, 0)],
                   Shell=[(0, 0), (.3, (10, 0, 7)), (.85, (-5, 0, -10)), (1.4, (3, 0, -5)), (1.9, (0, 0, -7)), (cl, (0, 0, -6)), (5.0, (0, 0, 1)), (T, 0)], RightStalk=[(0, 0), (.25, (28, 0, 10)), (.8, (-20, 0, -14)), (1.5, (-34, 0, -12)), (cl, (-30, 0, -10)), (4.6, (8, 0, 0)), (T, 0)], LeftStalk=[(0, 0), (.25, (20, 0, 14)), (.8, (-16, 0, -10)), (1.5, (6, 0, 8)), (cl, 4), (T, 0)])
        return q
    def aim(t):
        go = lambda i: float(key(t, [(.22 + .012 * (N - 1 - i), 0), (1.0 + .022 * (N - 1 - i), 1)])[0]); back = lambda i: ease(t, cl + .07 * i, cl + .75 + .07 * i)
        def want(i):
            u = i / (N - 1); sw = 7 * np.sin(4.2 * t - i * .35) * np.exp(-max(t - 1.2, 0) * .9); out = np.interp(u, (0, .10, .22, .40, .75, 1), (60, 72, 66, 40, 22, 40)) + sw; a, b = np.radians(out), np.radians(-20 + 50 * u); return np.array([np.sin(a) * np.cos(b), -np.cos(a) if u > .12 else .12, np.sin(a) * np.sin(b)])
        return want, lambda i: go(i) * (1 - back(i))
    return clip(rig, "stagger", T, np.concatenate([motion.grid(T, (0, .5), (cl, 5.6), n=60), np.linspace(.2, 2.2, 30)]), move, with_fore(rig, move, dict(Slab1=lambda t: 1.0, Slab2=lambda t: .7)), aim, weakSpotOpen=[op, cl + .2], events=[dict(t=0.0, name="Hit"), dict(t=op, name="WeakSpotOpen"), dict(t=cl, name="WeakSpotClosing"), dict(t=T, name="Recovered")])


# ------------------------------------------------------------------ death: the slabs spread, the spire topples to the right, the taper runs out along the floor
def death(rig):
    T, g0, g1, s0, s1 = 8.0, 1.3, 2.3, 2.0, 3.55; k = lambda t: float(key(t, [(g0, 0), (g1, 1, "in")])[0]); A0 = b2r(tp.AX[:, 2]).astype(float); goal = dict(drop=6.0, head=6.0); SINK = .36
    fall = lambda: unit(np.array([.86, -np.tan(np.radians(goal["drop"])), .50]))
    def shell(t):
        a = float(key(t, [(s0, 0), (s1, 1, "in"), (s1 + .16, .965), (s1 + .34, 1, "in"), (T, 1)])[0]); w = key(t, [(0, 0), (.3, (9, 0, 5)), (.85, (-5, 0, -7)), (s0, (2, 0, -3)), (s1, 0), (T, 0)]); return to_euler(turn(A0, between(A0, fall(), a)) @ euler(w))
    def move(t):
        h = goal["head"]; q = tracks(t, pos=[(0, 0), (.3, (0, .02, .40)), (.9, (.12, -.12, .18)), (g0, (0, -.10, 0)), (g1, (0, -SINK, 0), "in"), (T, (0, -SINK, 0))], rot=[(0, 0), (.3, (3, 3, 2)), (.9, (-1, -3, -2)), (g0, 0), (T, 0)],
                   Fore=[(0, 0), (.3, (10, 6, 3)), (.9, (0, -8, -3)), (g0, 3), (g1, (0, 5, 0), "in"), (T, (0, 6, 0))], Head=[(0, 0), (.3, (24, 10, 6)), (.9, (4, -12, -5)), (g0 + .3, 16), (g1 + .4, (h, 6, 3), "in"), (g1 + .6, (h + 3, 6, 3)), (g1 + .8, (h, 6, 3), "in"), (T, (h, 6, 3))], Tail=[(0, 0), (.3, (3, 8, 0)), (.9, (-3, -8, 0)), (g1, (0, -7, 0)), (T, (0, -7, 0))],
                   RightStalk=[(0, 0), (.3, (28, 0, 8)), (.9, (-16, 0, -12)), (g1 + .3, (-20, 0, -10)), (3.4, (-62, 0, -24), "in"), (3.6, (-55, 0, -24)), (3.8, (-62, 0, -24), "in"), (T, (-62, 0, -24))], LeftStalk=[(0, 0), (.3, (20, 0, 12)), (.9, (-10, 0, -10)), (g1 + .2, (-8, 0, 6)), (3.0, (-14, 0, 14), "in"), (T, (-14, 0, 14))])
        q["Shell"] = shell(t); return q
    def aim(t):
        go = lambda i: float(key(t, [(.5 + .05 * (N - 1 - i), 0), (1.7 + .05 * (N - 1 - i), 1)])[0])
        def want(i):
            u = i / (N - 1); f = ease(t, s0 + .3, s1); sw = 8 * np.sin(3.5 * t - .35 * i) * (1 - ease(t, 2.6, 3.6)); a = np.radians(np.interp(u, (0, .10, .22, .40, .75, 1), (58, 66, 58, 34, 20, 30)) + sw); b = np.radians(-20 + 45 * u); h = np.array([np.sin(a) * np.cos(b), -np.cos(a), np.sin(a) * np.sin(b)])
            r = np.radians(np.interp(u, (0, .35, .7, 1), (28, 6, -34, -66)) + 6 * np.sin(1.1 * i)); lie = np.array([np.cos(r), -.55, np.sin(r)]); return between(h, unit(lie), f)
        return want, go
    def rest(j, lo, hi, set_):
        """Turns something until it just lies on the floor: set_(x) at lo is above the floor, at hi below."""
        (a, b, p), _ = bake(rig, "death", T, [T], move, still, guard="trunk", probe=T); part = rig.j[j]["part"]
        for _ in range(12):
            m = (lo + hi) / 2; set_(m); q = move(T); p.update({n: np.ravel(np.asarray(q[n], float) if np.ndim(q[n]) else [q[n], 0, 0]) for n in ("Shell", "Head", "Fore")}); W = rig.solve(p, (q["pos"], np.zeros(3)))[part]; y = float((rig.hull[part] @ W[1, :3] + W[1, 3]).min()); lo, hi = (m, hi) if y > -.02 else (lo, m)
        set_(lo); return lo
    if getattr(rig, "hull", None): print("   the spire lies %.1f degrees below level, the head turns %.1f" % (rest("Shell", -25.0, 40.0, lambda x: goal.update(drop=x)), rest("Head", 30.0, -30.0, lambda x: goal.update(head=x))))
    splay = with_fore(rig, move, dict(Slab1=lambda t: 1.0, Slab2=lambda t: .7)); out = dict(Slab1=-.40, Slab2=-.20, Slab5=.2, Slab6=.35)
    def feet(l, t): o, p = splay(l, t) if t < g0 else ((0, 0, 0), 0); return np.asarray(o, float) + [0, 0, out.get(l["name"], 0) * ease(t, g0 + .1, g1)], p
    return clip(rig, "death", T, np.concatenate([motion.grid(T, (0, .5), (g0, g1), n=64), np.linspace(1.4, 3.9, 56)]), move, feet, aim, holds=True, legsGiveWay=g0, events=[dict(t=0.0, name="Hit"), dict(t=g0, name="LegsGiveWay"), dict(t=g1, name="BodyDown"), dict(t=s1, name="SpireDown"), dict(t=4.4, name="FadeGlow"), dict(t=T, name="End")])


CLIPS = dict(walk=walk, slam=None, sweep=None, lash=lash, wave=wave, stagger=stagger, death=death)
