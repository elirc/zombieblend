"""How Glacier moves: like something that has never hurried.  The two halves of the berg grind against each other with every step; it bites by letting its whole front fall; and it dies as icebergs do, by rolling over."""
from kit import *
from motion import scale, slow, fit, grid, roll, mark_hit, second_hit, solve_leg, Z3, _step, _steps, _low


def wade(rig):
    """One huge shove after another.  The front half leans one way, the rear half the other, and the head stays level in between."""
    L = scale(rig); T = 2.40 * slow(rig); duty = .68

    def make(sink, reach):
        sw = 2.20 * L * reach; c = {True: -.10 * L * reach, False: .12 * L * reach}

        def body(t):
            a = 2 * np.pi * t / T; push = np.sin(2 * a - .6); r = np.sin(a + .3)
            return dict(pos=(.11 * L * r, -(.10 * L + sink) - .050 * L * np.cos(2 * a - 1.0), -.05 * L * push), rot=(1.0 * push, 1.8 * np.cos(a - .3), -2.6 * r), Spine=(1.4 * np.sin(2 * a + 1.2), -3.4 * np.cos(a - .3), 4.4 * np.sin(a - .1)),
                        Neck=(-6 - 4.0 * np.sin(2 * a - 1.0), -2.0 * np.cos(a - .3), 1.6 * r), Head=(5 + 3.4 * np.sin(2 * a - 1.5), -2.0 * np.cos(a - .8), 1.8 * np.sin(a - .5)), Jaw=(-6 - 3 * (1 + np.sin(2 * a - 1.9)), 0, 0), Tail=(1.6 * np.sin(2 * a - .5), 2.4 * np.sin(a - .9), 0))
        return bake(rig, "walk", T, np.linspace(0, T, 41), body, lambda l, t: _step(rig, l, t, T, sw, duty, .42 * L, 22, c["Front" in l["name"]]), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T, "PawDown"))
    return fit(make, rig, "walk")


def calve(rig):
    """Heaves its front off the ground, hangs there while the ice creaks, and lets it fall: the jaws close first, then the point under its belly drives into the floor."""
    L = scale(rig); p = 1.22 * slow(rig); T = 3.7 * p; up, hit, keel = 1.55 * p, 1.90 * p, 2.02 * p; k = lambda q: [(a * p, *b) for a, *b in q]; tip = 1.66

    def make(sink, rc):
        r = L * rc

        def feet(l, t):
            t = t / p
            if "Front" not in l["name"]: return roll(rig, l, Z3, float(key(t, [(1.62, 0), (1.92, 16), (2.4, 12), (3.2, 0)])[0]))
            d = 0.0 if l["side"] > 0 else .05; h = float(key(t, [(.55 + d, 0), (1.35 + d, 1), (1.58, 1), (1.86, 0, "in"), (2.75 + d, 0), (2.98 + d, .42), (3.24 + d, 0)])[0]); go = float(key(t, [(1.45, 0), (1.84, .92), (2.75 + d, .92), (3.22 + d, 0)])[0]); return np.array([0, 1.02 * L * h * rc, -go * r]), -24 * float(key(t, [(.55 + d, 0), (1.2 + d, 1), (1.6, 1), (1.84, 0)])[0])

        def body(t):
            y = -.10 * L - sink; s = np.sin(t * 34) * ease(t, .95 * p, 1.2 * p) * (1 - ease(t, up, up + .05)); low = -(tip + .10)
            q = tracks(t, pos=k([(0, (0, y, 0)), (.55, (0, y - .30 * L, .30 * r)), (1.35, (0, y - .02 * L, .62 * r)), (1.55, (0, y + .03 * L, .66 * r)), (1.90, (0, low + .42, -.86 * r), "in"), (2.02, (0, low, -.92 * r)), (2.16, (0, low + .16, -.90 * r)), (2.34, (0, low + .03, -.86 * r)), (2.75, (0, low + .12, -.70 * r)), (3.7, (0, y, 0))]),
                       rot=k([(0, 0), (.55, -3), (1.35, 11.5), (1.55, 13), (1.90, -6, "in"), (2.02, -5.5), (2.75, -4), (3.7, 0)]), Spine=k([(0, 0), (.55, 3), (1.35, -9), (1.55, -10), (1.88, 9, "in"), (2.04, 5), (2.4, 6), (3.7, 0)]),
                       Neck=k([(0, -6), (.55, -14), (1.30, 18), (1.55, 21), (1.86, -34, "in"), (2.02, -40), (2.6, -34), (3.7, -6)]), Head=k([(0, 5), (.55, 12), (1.30, -14), (1.55, -15), (1.80, 40), (1.95, 30), (2.6, 26), (3.7, 5)]), Jaw=k([(0, -6), (.6, -10), (1.35, -34), (1.78, -46), (1.905, 1), (2.6, -1), (3.7, -6)]), Tail=k([(0, 0), (.55, -5), (1.4, 9), (1.9, -14), (2.05, 10), (2.3, -4), (2.7, 1), (3.7, 0)]))
            q["rot"] = q["rot"] + [0, .30 * s, .35 * s]; q["Spine"] = q["Spine"] + [0, 0, -.8 * s]; q["Head"] = q["Head"] + [0, 0, 7 * np.sin((t - 2.0 * p) * 22) * ease(t, 2.0 * p, 2.06 * p) * (1 - ease(t, 2.3 * p, 2.6 * p))]; return q
        return bake(rig, "bite", T, grid(T, (up, 2.2 * p), hit, keel, (.9 * p, 1.4 * p), n=36), body, feet, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.84 * p, 3), round(2.02 * p, 3)], events=[dict(t=round(.95 * p, 3), name="IceCreaks"), dict(t=round(up, 3), name="FrontFalls"), dict(t=round(hit, 3), name="Bite"), dict(t=round(keel, 3), name="KeelStrikes"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "bite"); mark_hit(rig, A, hit, ["Head", "Jaw"]); return second_hit(rig, A, round(keel, 3), ["Weapon_Keel"], window=[round(keel - .03, 3), round(keel + .16, 3)], radius=3.2)


def groan(rig):
    """Sags in the middle until the crack across its back stands wide open and the light comes out, then howls with the whole berg shaking."""
    L = scale(rig); p = 1.25 * slow(rig) ** .5; T = 4.8 * p

    def make(sink, rc):
        def body(t):
            u = t / p; h = float(key(u, [(0, 0), (1.5, 1), (3.5, 1), (4.8, 0)])[0]); s = np.sin(t * 27) * ease(u, 1.4, 1.8) * (1 - ease(u, 3.1, 3.5)); c = h * rc
            return dict(pos=(0, -.10 * L - sink - .26 * L * c, .16 * L * c), rot=(-6.5 * c, 0, .30 * s), Spine=(14.5 * c, 0, -.7 * s), Neck=(-6 + 45 * h + .4 * s, 0, 0), Head=(5 + 24 * h + .7 * s, 0, 0), Jaw=key(u, [(0, -6), (1.0, -8), (1.65, -44), (3.2, -38), (3.8, -8), (4.8, -6)]), Tail=(9 * h + .8 * s, 0, 0))
        return bake(rig, "howl", T, np.linspace(0, T, 45), body, lambda l, t: (np.zeros(3), 0), events=[dict(t=round(.6 * p, 3), name="CrackOpens"), dict(t=round(1.6 * p, 3), name="HowlStart"), dict(t=round(3.2 * p, 3), name="HowlEnd")])
    return fit(make, rig, "howl")


# ---------------------------------------------------------------- the death
def rolling(rig, tilt):
    """How the berg rolls on the floor without sliding, first on its point and then on the edge of its right flank.  tilt(angle) -> the other two turns.  -> angles, positions of the root, height of the middle"""
    thigh = lambda n: (lambda h: h[h[:, 1] > rig.j[n]["pos"][1] - 1.5])(rig.hull[n]); H = np.concatenate([rig.hull["Chest"], rig.hull["Hips"], thigh("RightFrontUpper"), thigh("RightHindUpper")]); base = np.array(rig.j["Root"]["pos"]); A = np.arange(10, -112, -1.0); R = [euler((*tilt(a), a)) for a in A]; Q = [(H - base) @ r.T + base for r in R]; pos = np.zeros((len(A), 3)); i0 = int(np.nonzero(A == 0)[0][0]); mid = rig.hull["Chest"].mean(0)

    def walk_(idx, prev):
        for i in idx:
            j = int(Q[prev][:, 1].argmin()); d = pos[prev] + Q[prev][j]; pos[i] = d - Q[i][j]; pos[i][1] = -Q[i][:, 1].min(); prev = i
    pos[i0] = [0, -Q[i0][:, 1].min(), 0]; walk_(range(i0 - 1, -1, -1), i0); walk_(range(i0 + 1, len(A)), i0); com = np.array([(r @ (mid - base) + base)[1] + p[1] for r, p in zip(R, pos)]); return A, pos, com


LAST_T = (.15, -.30)
# where the paws end up: ankle (x, z) offsets from rest, and the turn of the paw
LAST = dict(RightFront=((.60, -.10), (0, 0, -70)), RightHind=((.90, 1.50), (0, 0, -70)), LeftFront=((3.80, -1.40), (0, 10, -66)), LeftHind=((3.55, .95), (0, -8, -66)))


def capsize(rig):
    """The legs give, the point of the keel hits the floor, the berg balances on it for a moment, and then it goes over on to its right flank."""
    p = 1.25 * slow(rig); T = 4.4 * p; give, land, go, down = .78 * p, 1.14 * p, 1.62 * p, 2.62 * p; L = scale(rig); tilt = lambda a: (np.interp(-a, [-10, 0, 40, 95], [0, 0, 2, 0]), np.interp(-a, [-10, 0, 95], [0, 0, -7])); A, pos, com = rolling(rig, tilt); m = A < -70; END = float(A[m][com[m].argmin()]); X = lambda a: np.array([np.interp(-a, -A, pos[:, i]) for i in range(3)]); y0 = -.10 * L
    hull = lambda l: rig.hull[rig.j[l["foot"]]["part"]] - np.array(rig.j[l["foot"]]["pos"], float); feet_ = {l["name"]: (np.array(rig.j[l["foot"]]["pos"], float), hull(l)) for l in rig.legs}; tr = lambda t, q: key(t, [(x if x > 4.0 * p else x, *y) for x, *y in q])
    def move(t):
        a = float(tr(t, [(0, 0), (land, 0), (land + .24 * p, 5.0), (go, 0), (down, END, "in"), (down + .16 * p, END + 6.5, "out"), (down + .40 * p, END, "in"), (down + .50 * p, END + 1.6), (down + .62 * p, END), (T, END)])[0]); k = float(ease(t, go, down)); q = {}
        stand = tr(t, [(0, (0, y0, 0)), (.45 * p, (0, y0 - .04 * L, .20 * L)), (give, (0, y0 - .06 * L, .16 * L)), (land, (0, 0, 0), "in"), (T, (0, 0, 0))]); w = float(key(t, [(give, 0), (land, 1, "in")])[0]); P = X(a); root = np.array([P[0], stand[1] * (1 - w) + P[1] * w, stand[2] + P[2]]); rx, ry = tilt(a); rot_ = np.array([rx + float(tr(t, [(0, 0), (.45 * p, 4), (give, 3), (land, 0), (T, 0)])[0]), ry, a])
        q["Spine"] = tr(t, [(0, 0), (.45 * p, (8, 0, 0)), (give, (8, 0, 0)), (land, (-5, 0, 0), "in"), (land + .3 * p, (2, 0, -2)), (go, (0, 0, 1)), (down - .1 * p, (0, -3, 6)), (down + .12 * p, (0, 5, -4)), (down + .45 * p, (0, 2, 0)), (T, (0, 2, 0))]); q["Jaw"] = tr(t, [(0, -6), (.45 * p, -44), (give, -38), (land, -8), (go, -20), (down, -6), (down + .2 * p, -26), (T, -22)])
        q["Neck"] = tr(t, [(0, -6), (.45 * p, 30), (give, 24), (land, -20, "in"), (go, (4, 0, 0)), (down, (0, -16, 0)), (down + .22 * p, (-6, -34, 0), "in"), (down + .36 * p, (-6, -30, 0)), (down + .5 * p, (-6, -34, 0)), (T, (-6, -34, 0))]); q["Head"] = tr(t, [(0, 5), (.45 * p, 20), (give, 16), (land, 14), (go, (6, 6, 0)), (down, (4, 6, 8)), (down + .24 * p, (0, -8, -6), "in"), (T, (0, -8, -6))]); q["Tail"] = tr(t, [(0, 0), (.45 * p, 6), (land, -10), (go, 4), (down, (0, -10, 0)), (down + .2 * p, (0, 22, 0), "in"), (T, (0, 20, 0))])
        for j, by in (("Neck", 3.0), ("Head", 3.0)):                                       # the head comes down beside the body and stops on the floor
            for _ in range(20):
                if _low(rig, rig.solve(q, (root, rot_)), ["Head", "Jaw"]) > .02 or a > -30: break
                q[j] = np.asarray(q[j], float) + [0, by, 0]
        for again in range(3):
            W = rig.solve(q, (root, rot_))
            for l in rig.legs:
                c, h = feet_[l["name"]]; (dx, dz), turn = LAST[l["name"]]; right = l["side"] > 0; g = float(ease(t, go + (LAST_T[0] if right else .10) * p, down + (LAST_T[1] if right else .10) * p)); R = euler(np.array(turn) * g); o = c + np.array([dx * g, 0, dz * g]); low = float((h @ R.T)[:, 1].min()); o[1] = -low + (.30 if right else 1.15 * L) * math.sin(math.pi * g)
                e, miss = solve_leg(rig, l, W[rig.j[rig.j[l["up"]]["parent"]]["part"]], o, R); q.update(e)
                if again == 2: worst[1] = max(worst[1], (miss, l["name"], round(t, 2))); worst[0] = worst[1][0]
            low = _low(rig, rig.solve(q, (root, rot_)), ["RightHindUpper", "RightFrontUpper"])
            if low < 0 and again < 2: root = root - [0, low, 0]                             # it has to roll over its own haunch
        return dict(q, pos=root, rot=rot_)
    worst = [0.0, (0, "", 0)]; out = bake(rig, "death", T, grid(T, (give, land), (go, down), (down, down + .65 * p), n=52), move, None, guard=False, holds=True, legsGiveWay=round(give, 3), events=[dict(t=round(.35 * p, 3), name="LastHowl"), dict(t=round(land, 3), name="KeelStrikes"), dict(t=round(down, 3), name="Capsized"), dict(t=round(3.4 * p, 3), name="FadeGlow")])
    if worst[0] > .03: print("   note: death: a leg is %.2f studs short: %s; it lies at %.0f degrees" % (worst[0], worst[1], END))
    return out[0] if isinstance(out, tuple) else out


CLIPS = dict(walk=wade, bite=calve, howl=groan, death=capsize)
