"""How Snowmaul moves: every step is a weight to be dragged loose, swung and dropped, and the small body pays for it with a jolt.  To fight it rears up with both front balls in the air and brings them down like hammers, then bites what is left."""
from kit import *
from motion import scale, slow, fit, grid, mark_hit, second_hit, solve_leg, Z3, _steps, _low


def stump(rig):
    """Both weights of one side go together, so it waddles.  A ball is torn loose, hangs back, swings through and lands flat."""
    L = scale(rig); T = 1.95 * slow(rig); duty = .64

    def make(sink, reach):
        sw = 1.42 * L * reach; lift = .50 * L; ph = {l["name"]: l["phase"] for l in rig.legs}

        def feet(l, t):
            u = (t / T - ph[l["name"]]) % 1
            if u < duty: return np.array([0, 0, -sw / 2 + sw * u / duty]), 0
            w = (u - duty) / (1 - duty); k = float(ease(w, .10, .96)); y = lift * math.sin(math.pi * w ** .82) ** .85; return np.array([l["side"] * .13 * L * math.sin(math.pi * w), y, sw / 2 - sw * k]), -26 * math.sin(2 * math.pi * w ** .9) * (1 - .35 * w)

        def body(t):
            a = 2 * np.pi * t / T; heave = np.sin(2 * a + .4); jolt = sum(math.exp(-7.5 * u) * math.sin(24 * u) for u in (((t / T - ph[n]) % 1) for n in ph)); r = np.sin(a + 2.35)
            return dict(pos=(.115 * L * r, -(.17 * L + sink) + .040 * L * heave - .030 * L * jolt, 0), rot=(1.6 * heave, 2.6 * np.cos(a + 2.0), -5.2 * r), Spine=(1.5 * np.sin(2 * a + 1.4), -5.0 * np.cos(a + 2.0), 4.4 * np.sin(a + 2.0)),
                        Neck=(-4 + 6.0 * np.sin(2 * a + 1.3), -2.0 * np.cos(a + 2.0), 2.6 * r), Head=(3 + 4.0 * np.sin(2 * a + .5) - 2.2 * jolt, -2.0 * np.cos(a + 1.6), 3.0 * np.sin(a + 1.8)), Jaw=(-5 - 3.5 * (1 + np.sin(2 * a + .2)), 0, 0), Tail=(5 * np.sin(2 * a + .4) - 4 * jolt, 11 * np.sin(a + 1.4), 0))
        return bake(rig, "walk", T, np.linspace(0, T, 41), body, feet, True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T, "SnowballDown"))
    return fit(make, rig, "walk")


def maul(rig):
    """Sinks back, hauls both front balls off the ground until it stands on its hind pair, shakes with the strain, and hammers them down side by side.  Then the jaws come over the top."""
    L = scale(rig); p = 1.10 * slow(rig); T = 4.0 * p; up, hit, snap_ = 1.72 * p, 2.02 * p, 2.52 * p; k = lambda q: [(a * p, *b) for a, *b in q]; one = lambda t, q, **kw: float(key(t, q)[0])

    def make(sink, rc):
        r = L * rc

        def feet(l, t):
            t = t / p
            if "Front" not in l["name"]: return np.zeros(3), 0
            d = 0.0 if l["side"] < 0 else .09; b = 0.0 if l["side"] < 0 else .24
            h = one(t, [(.52 + d, 0), (1.30 + d, 1), (1.72, 1.06), (2.02, 0, "in"), (2.96 + b, 0), (3.06 + b, .15), (3.20 + b, .24), (3.34 + b, .17), (3.44 + b, 0, "in")]); go = one(t, [(.58 + d, 0), (1.30 + d, .10), (1.72, .02), (1.98, .74, "in"), (3.04 + b, .74), (3.36 + b, 0)])
            tip = one(t, [(.64 + d, 0), (.88 + d, -34), (1.30 + d, 16), (1.52, 2), (1.72, 10), (1.86, -26), (1.96, 0), (3.07 + b, 0), (3.20 + b, -20), (3.36 + b, 0)]); return np.array([l["side"] * .10 * L * h, 1.46 * L * h * rc, -go * r]), tip

        def body(t):
            y = -.14 * L - sink; s = np.sin(t * 40) * ease(t, 1.05 * p, 1.3 * p) * (1 - ease(t, up, up + .05)); w = np.sin((t - snap_) * 27) * ease(t, snap_ + .04, snap_ + .10) * (1 - ease(t, 2.80 * p, 3.05 * p))
            q = tracks(t, pos=k([(0, (0, y, 0)), (.50, (0, y - .24 * L, .26 * r)), (1.30, (0, y + .22 * L, .54 * r)), (1.72, (0, y + .26 * L, .60 * r)), (2.02, (0, y - .30 * L, -.34 * r), "in"), (2.14, (0, y - .20 * L, -.32 * r)), (2.36, (0, y - .16 * L, -.16 * r)), (2.52, (0, y - .24 * L, -.62 * r), "in"), (2.95, (0, y - .20 * L, -.52 * r)), (3.35, (0, y - .06 * L, -.10 * r)), (4.0, (0, y, 0))]),
                       rot=k([(0, 0), (.50, -6), (1.30, 27), (1.72, 31), (2.02, -9, "in"), (2.14, -5), (2.52, -7), (3.0, -4), (4.0, 0)]), Spine=k([(0, 0), (.50, 6), (1.30, -14), (1.72, -16), (2.02, 9, "in"), (2.20, 3), (2.52, 6), (4.0, 0)]),
                       Neck=k([(0, -4), (.50, -12), (1.25, (21, 9, 0)), (1.72, (26, 12, 0)), (2.02, 4), (2.12, -8), (2.34, 22), (2.50, -12, "in"), (2.60, -20), (3.0, -14), (4.0, -4)]), Head=k([(0, 3), (.50, 2), (1.25, (-23, 9, 6)), (1.72, (-21, 11, 8)), (2.02, 10), (2.12, 2), (2.36, 20), (2.52, -4, "in"), (3.0, -2), (4.0, 3)]),
                       Jaw=k([(0, -5), (.55, -8), (1.25, -36), (1.72, -44), (1.98, -30), (2.04, -8), (2.20, -30), (2.42, -46), (2.53, 6, "in"), (2.95, 3), (3.4, -12), (4.0, -5)]), Tail=k([(0, 0), (.5, -18), (1.4, 22), (2.02, -30), (2.18, 14), (2.52, -16), (3.0, 4), (4.0, 0)]))
            q["rot"] = q["rot"] + [0, .5 * s, .7 * s]; q["Spine"] = q["Spine"] + [0, 0, -1.2 * s]; q["Head"] = q["Head"] + [0, 3 * w, 11 * w]; q["Neck"] = q["Neck"] + [0, 5 * w, 0]; return q
        return bake(rig, "bite", T, grid(T, (up, 2.2 * p), hit, snap_, (2.4 * p, 2.9 * p), n=44), body, feet, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(hit - .06, 3), round(hit + .12, 3)], events=[dict(t=round(.52 * p, 3), name="BallsTearLoose"), dict(t=round(up, 3), name="BallsFall"), dict(t=round(hit, 3), name="BallsStrike"), dict(t=round(snap_, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "bite"); mark_hit(rig, A, hit, ["LeftFrontPaw", "RightFrontPaw"]); return second_hit(rig, A, round(snap_, 3), ["Head", "Jaw"])


def tantrum(rig):
    """Howls with its nose in the air and stamps the split ball on the ground, twice, so that the light in it shows."""
    L = scale(rig); p = 1.15 * slow(rig) ** .5; T = 4.3 * p; hits = (1.95, 2.75)

    def make(sink, rc):
        stampd = lambda u: sum(float(key(u, [(h - .62, 0), (h - .22, 1), (h - .15, 1), (h, 0, "in")])[0]) for h in hits)

        def feet(l, t):
            if l["name"] != "LeftFront": return np.zeros(3), 0
            h = stampd(t / p); return np.array([-.10 * h, .82 * L * h * rc, -.16 * L * h]), 12 * h

        def body(t):
            u = t / p; k = float(key(u, [(0, 0), (1.1, 1), (3.3, 1), (4.3, 0)])[0]); s = np.sin(t * 34) * ease(u, 1.0, 1.3) * (1 - ease(u, 3.0, 3.3)); h = stampd(u); j = sum(math.exp(-9 * (u - q)) * math.sin(26 * (u - q)) for q in hits if u > q); c = k * rc
            return dict(pos=(.10 * L * h, -.14 * L - sink - .12 * L * c + .06 * L * h - .05 * L * j, .26 * L * c), rot=(9 * c + 3 * h, 0, -4.5 * h + .35 * s), Spine=(-8 * c, 0, 3 * h - .8 * s), Neck=(-4 + 33 * k + .7 * s - 2 * j, 0, 0), Head=(3 + 27 * k + 1.0 * s - 5 * j, 0, 3 * s * .4), Jaw=key(u, [(0, -5), (.8, -8), (1.2, -46), (3.0, -40), (3.4, -8), (4.3, -5)]), Tail=(-20 * k + 8 * j + 1.5 * s, 0, 0))
        return bake(rig, "howl", T, np.unique(np.r_[grid(T, n=36), [h * p for h in hits], [(h - .18) * p for h in hits]]), body, feet, events=[dict(t=round(1.2 * p, 3), name="HowlStart")] + [dict(t=round(h * p, 3), name="Stamp") for h in hits] + [dict(t=round(3.1 * p, 3), name="HowlEnd")])
    return fit(make, rig, "howl")


# where the balls come to rest: how far each one skids (sideways, forward is negative) and how far it tips towards the body
LAST = dict(LeftFront=((-.66, -.38), 20), RightFront=((.68, -.36), 18), LeftHind=((-.50, .46), 20), RightHind=((.46, .58), 22))


def skid(rig):
    """The weights win: all four balls skid away from under it at once, like a colt on ice, and the little body drops flat between them."""
    p = 1.15 * slow(rig); T = 4.2 * p; give, land, rump = .85 * p, 1.32 * p, 1.52 * p; L = scale(rig); k = lambda q: [(a * p if a < 4 else T, *b) for a, *b in q]; y0 = -.14 * L; low_ = [q for q in ("Chest", "Hips") if q in rig.hull]; worst = [0.0, "", 0.0]
    info = {}
    for l in rig.legs: A = np.array(rig.j[l["foot"]]["pos"], float); H = rig.hull[l["part"]]; c = np.array([A[0], (H[:, 1].max() + 0) * .47, A[2]]); info[l["name"]] = (A, H, c)

    def move(t):
        q = tracks(t, Spine=k([(0, 0), (.42, (6, 0, 0)), (.85, (7, 0, 0)), (1.32, (-9, 0, 2), "in"), (1.52, (4, 0, 2)), (1.72, (-1, 3, 2)), (4.2, (-1, 3, 2))]), Neck=k([(0, -4), (.42, 30), (.85, 24), (1.32, 24), (1.66, (-10, 4, 0), "in"), (1.82, (-5, 5, 0)), (1.98, (-10, 6, 0)), (4.2, (-10, 6, 0))]), Head=k([(0, 3), (.42, 22), (.85, 14), (1.32, 22), (1.66, (8, 4, 4), "in"), (1.82, (10, 5, 7)), (1.98, (6, 6, 9)), (4.2, (6, 6, 9))]),
                   Jaw=k([(0, -5), (.42, -46), (.85, -36), (1.32, -20), (1.60, -4, "in"), (1.76, -13), (1.95, -6), (4.2, -7)]), Tail=k([(0, 0), (.42, -20), (1.1, 26), (1.52, -26), (1.75, 6), (2.2, (-42, 12, 0)), (4.2, (-46, 14, 0))]))
        shake = math.sin(t * 38) * float(ease(t, .30 * p, .5 * p) * (1 - ease(t, give, give + .1))); root = tracks(t, a=k([(0, (0, y0, 0)), (.42, (0, y0 + .02 * L, .10 * L)), (.85, (0, y0 - .06 * L, .08 * L)), (4.2, (0, y0 - .06 * L, .08 * L))]))["a"]; rot_ = tracks(t, a=k([(0, 0), (.42, 5), (.85, 3), (1.32, (-7, 0, 1), "in"), (1.52, (1, 0, 2)), (1.72, (0, 0, 3)), (4.2, (0, 0, 3))]))["a"] + np.array([0, 0, 1.2 * shake]); q["Spine"] = np.asarray(q["Spine"], float) + [0, 0, -1.5 * shake]
        f = float(key(t, [(give + .06 * p, 0), (land, 1, "in"), (land + .16 * p, .955, "out"), (land + .32 * p, 1, "in")])[0]); low = _low(rig, rig.solve(q, (root, rot_)), low_); root = root - np.array([0, (low - .03) * f, 0])
        for j, by in (("Neck", 2.0), ("Head", 2.0)):                                       # the chin stops on the floor
            for _ in range(24):
                if t < give or _low(rig, rig.solve(q, (root, rot_)), ["Head", "Jaw"]) > .01: break
                q[j] = np.asarray(q[j], float) + [by, 0, 0]
        W = rig.solve(q, (root, rot_))
        for l in rig.legs:
            A, H, c = info[l["name"]]; (dx, dz), tip = LAST[l["name"]]; s = l["side"]; fr = "Front" in l["name"]; g = float(key(t, [(give, 0), (land - .02 * p, .86, "in"), (land + .30 * p, 1, "out")])[0]); n = l["name"]; rock = math.exp(-2.2 * max(t - rump, 0)) * math.sin(max(t - rump, 0) * 6.5) * (7 if n == "LeftFront" else 4) * float(t > rump)
            R = euler((0, 0, s * (tip * g + rock))) @ euler(((-1 if fr else 1) * 10 * g, 0, 0)); o = c + np.array([dx * g, 0, dz * g]); low = float(((H - c) @ R.T)[:, 1].min() + o[1]); o[1] -= low; goal = o + R @ (A - c)
            e, miss = solve_leg(rig, l, W[rig.j[rig.j[l["up"]]["parent"]]["part"]], goal, R, None, (-s if fr else s) * 78 * g); q.update(e)
            if miss > worst[0]: worst[:] = [miss, n, round(t, 2)]
        return dict(q, pos=root, rot=rot_)
    A = bake(rig, "death", T, grid(T, (give, land), (land, rump + .5 * p), land, rump, n=52), move, None, guard=False, holds=True, legsGiveWay=round(give, 3), events=[dict(t=round(.40 * p, 3), name="LastHowl"), dict(t=round(land, 3), name="BodyDown"), dict(t=round(1.6 * p, 3), name="ChinDown"), dict(t=round(3.2 * p, 3), name="FadeGlow")])
    if worst[0] > .02: print("   note: death: a leg is %.2f studs short: %s at %.2f s" % tuple(worst))
    return A[0] if isinstance(A, tuple) else A


CLIPS = dict(walk=stump, bite=maul, howl=tantrum, death=skid)
