"""Clips of Old Sunup.  Legs stay peg straight wherever they can, the body tips on the axle, and the seat never passes through the shins: it hangs against them, is kicked ahead by them, or swings out in front."""
from kit import *

AZ, LEG = 7.40, 6.78                                            # axle height, axle to ankle
BAR = (5.10, 6.10, 3.0)                                         # the seat in polar form round the axle: from, to, angle of its back edge at rest
TAILS = ("TailA", "TailB", "TailC", "TailD", "TailE")
BEAK = b2r((0, 6.66 * .96, AZ + (9.85 - 6.5) * .86))


def lean(f, up=0.0):
    """Body position when both straight legs lean forward by f degrees."""
    a = np.radians(f); return np.array([0, -LEG * (1 - np.cos(a)) - .05 + up, -LEG * np.sin(a)])


def strike(rig, f, neck, head, height=0.0):
    """How far the body must tip for the beak to meet the floor."""
    tip = lambda r: (rig.solve(dict(Neck=(neck, 0, 0), Head=(head, 0, 0)), (lean(f), (r, 0, 0)))["Head"] @ np.append(BEAK, 1))[1] - height
    r = -20.0
    while tip(r) > 0 and r > -125: r -= .25
    return r


def feathers_shake(rot, t, wide=lambda t: 0.0, k=.30):
    """Tail blades trail behind the body, the lower ones later; wide(t) opens the fan."""
    out = {}
    for i, n in enumerate(TAILS): lag = .07 + .035 * i; d = float(rot(max(t - lag, 0)) - rot(t)); out[n] = (float(np.clip(d * k, -20, 20)) + wide(t) * (2 - i) * 2.4, wide(t) * (1 if i % 2 else -1) * 2.0, 0)
    return out


def seat(rig, A, want):
    """Turns the seat afterwards: want(t) is its angle to the vertical, but it always stays ahead of both shins and feet."""
    T = A["length"]; fine = np.unique(np.r_[A["times"], np.linspace(0, T, 160)]); need = []; rx = []
    for t in fine:
        pose, root = motion.sample(dict(A, loop=False), t); W = rig.solve(pose, root); Q = np.linalg.inv(W["Body"]); worst = -200.0; rx.append(root[1][0])
        for n in ("Left", "Right"):
            k, a = (np.asarray(rig.j[n + q]["pos"], float) for q in ("Shank", "Foot")); u = np.linspace(0, 1, 12)[:, None]; P = [np.c_[k + (a - k) * u + [0, 0, -.27], np.ones(12)] @ (Q @ W[n + "Shank"]).T]; F_ = rig.hull[n + "Foot"]; F_ = np.concatenate([F_, F_ * .5 + a * .5]); P.append(np.c_[F_, np.ones(len(F_))] @ (Q @ W[n + "Foot"]).T); P = np.concatenate(P)
            y, z = P[:, 1] - AZ, -P[:, 2]; r = np.hypot(y, z); m = (r > BAR[0]) & (r < BAR[1])
            if m.any(): worst = max(worst, float(np.degrees(np.arctan2(z[m], -y[m])).max()))
        g = worst - BAR[2] + .6; f = lambda q: -.02 - lowest(rig, ["Weight"], {**pose, "Weight": (q, 0, 0)}, root)
        h = max(g, want(t) - root[1][0], 0)
        if AZ + root[0][1] < 6.6 and f(h) > 0: g = until(f, h, 140)
        need.append(g)
    need, rx = np.array(need), np.array(rx); free = np.array([want(t) for t in fine]) - rx; w = np.maximum(need, free)
    dt = .10; per = A["loop"]; g = []                                                       # a clang is soft enough to look at: widened, then smoothed
    for t in fine: d = np.abs(fine - t); d = np.minimum(d, T - d) if per else d; m = d <= dt; g.append(need[m].max())
    g = np.maximum(np.array(g), free); s = []
    for t in fine: d = np.abs(fine - t); d = np.minimum(d, T - d) if per else d; k = np.clip(1 - d / dt, 0, 1); s.append(float((g * k).sum() / k.sum()))
    s = np.maximum(np.array(s), need)
    if per: s[-1] = s[0]
    A["joints"]["Weight"] = [[round(float(np.interp(t, fine, s)), 2), 0.0, 0.0] for t in A["times"]]; return A


STILL = lambda l, t: ((0, 0, 0), 0)


def peck(rig):
    T, up, hit, up2, hit2 = 4.7, 1.55, 1.92, 2.42, 2.72; f1, f2 = 30, 27; r1, r2 = strike(rig, f1, -2, 16, -.06), strike(rig, f2, 2, 18, -.06)
    rot_ = lambda t: float(curve_(t, [(0, 0), (.35, -7), (up, 34, "out"), (hit, r1, "in"), (hit + .06, r1 + 3), (up2, r1 + 40), (hit2, r2, "in"), (hit2 + .45, r2 + 1), (T - .55, 5), (T, 0)]))
    leg = lambda t: float(curve_(t, [(0, 0), (.35, 2), (up, -9), (hit, f1, "in"), (up2, 22), (hit2, f2, "in"), (hit2 + .45, f2), (T - .5, -2), (T, 0)]))
    def move(t):
        r = rot_(t); d = tracks(t, Neck=[(0, 0), (.85, 26), (up, -26), (hit - .12, -8), (hit, -2, "in"), (up2, 14), (hit2, 2, "in"), (hit2 + .45, 2), (T, 0)], Head=[(0, 0), (.85, 14), (up, -9), (hit - .12, 4), (hit, 16), (up2, 4), (hit2, 18), (hit2 + .45, 18), (T, 0)], Jaw=[(0, 0), (.4, -8), (.85, -40), (1.2, -20), (up, -12), (hit - .06, -28), (hit, 5, "in"), (up2, -16), (hit2, 5, "in"), (hit2 + .5, 0), (T, 0)],
                                RightWing=[(0, 0), (up, (0, 0, 30)), (hit, (0, 0, 6)), (up2, (0, 0, 16)), (hit2, 0), (T, 0)], LeftWing=[(0, 0), (up, (0, 0, -30)), (hit, (0, 0, -6)), (up2, (0, 0, -16)), (hit2, 0), (T, 0)])
        d.update(pos=lean(leg(t)), rot=(r, 0, 0), **feathers_shake(rot_, t, lambda t: float(bump(t, .4, hit + .2)))); return d
    A, miss = bake(rig, "peck", T, motion.grid(T, (0, .4), (up, hit + .1), (hit, up2), (up2, hit2 + .1), hit, hit2), move, STILL, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .06, 3), round(hit + .10, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=hit2, name="Slam"), dict(t=T, name="Recovered")])
    seat(rig, A, lambda t: float(curve_(t, [(0, 0), (.35, -4), (up - .15, 46), (up, 47), (hit, -60, "in"), (hit + .05, -60), (up2 - .05, 12), (hit2, -60, "in"), (T - .9, -40), (T, 0)])))
    motion.mark_hit(rig, A, hit, ["Head"]); return motion.second_hit(rig, A, hit2, ["Head"])


def swing_seat(rig):
    T, tap, up, hit, top = 4.9, .95, 1.75, 2.12, 2.30
    rot_ = lambda t: float(curve_(t, [(0, 0), (.45, 8), (tap, -10), (up, -40), (hit, 14, "in"), (top + .05, 30, "out"), (3.05, -14), (3.7, 7), (4.3, -2), (T, 0)]))
    leg = lambda t: float(curve_(t, [(0, 0), (.45, -3), (tap, 1), (up, -12), (hit, 12, "in"), (top, 16, "out"), (3.0, 3), (T, 0)]))
    def move(t):
        r = rot_(t); d = tracks(t, Neck=[(0, 0), (tap, 6), (up, 20), (hit, 10), (top, -14), (3.05, 12), (T, 0)], Head=[(0, 0), (up, 22), (hit, 6), (top, -10), (3.05, 6), (T, 0)], Jaw=[(0, 0), (tap, -6), (up, -10), (hit, -36), (3.0, -20), (T, 0)],
                                RightWing=[(0, 0), (up, 0), (hit, (0, 0, 44)), (top + .2, (0, 0, 50)), (3.3, (0, 0, 4)), (T, 0)], LeftWing=[(0, 0), (up, 0), (hit, (0, 0, -44)), (top + .2, (0, 0, -50)), (3.3, (0, 0, -4)), (T, 0)])
        d.update(pos=lean(leg(t)), rot=(r, 0, 0), **feathers_shake(rot_, t, lambda t: float(bump(t, up - .5, 3.0)))); return d
    A, miss = bake(rig, "seat_swing", T, motion.grid(T, (.3, tap + .1), (up, top + .1), (top, 3.1), hit), move, STILL, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .16, 3), round(top, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=tap, name="Clang"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=3.0, name="Clang"), dict(t=T, name="Recovered")])
    seat(rig, A, lambda t: float(curve_(t, [(0, 0), (.45, 24), (tap, -40, "in"), (tap + .1, -40), (up, -12), (hit, 38, "in"), (top + .06, 74, "out"), (3.0, -40, "in"), (3.05, -40), (3.45, 16), (3.95, -12), (T, 0)])))
    return motion.mark_hit(rig, A, hit, ["Weight"], path=False)


def walk(rig):
    """A stiff stalk: vaults over each straight leg, folds the foot in the air, and nods against the beat like a hen.  Each step kicks the seat."""
    T, duty, sw, lift = 2.8, .62, 3.5, 1.25
    def foot(l, t):
        u = (t / T - l["phase"]) % 1; z0 = -sw / 2
        if u < duty: w = u / duty; return motion.roll(rig, l, (0, 0, z0 + sw * w), 20 * motion.ease(w, .74, 1.0))
        w = (u - duty) / (1 - duty); k = w * w * (3 - 2 * w); o, p = motion.roll(rig, l, (0, 0, z0 + sw * (1 - k)), 20 * (1 - motion.ease(w, 0, .30))); b = float(np.sin(np.pi * w)); p += -34 * np.sin(np.pi * motion.ease(w, 0, .85)) + 5 * np.sin(np.pi * motion.ease(w, .7, 1)); A = np.asarray(rig.j[l["foot"]]["pos"], float)
        low = ((rig.hull[l["part"]] - A) @ euler((p, 0, 0)).T)[:, 1].min() + A[1] + o[1]; return o + [0, max(lift * .55 * b, .62 * b ** .8 - low if b > .02 else 0), 0], p
    def hip(t):
        h = []
        for l in rig.legs:
            u = (t / T - l["phase"]) % 1; o, _ = foot(l, t); reach = np.sqrt(max((LEG - .012) ** 2 - o[2] ** 2, 0)) + o[1]; out = 0 if u < duty else 2.2 * min(u - duty, 1 - u) / (1 - duty) * 2; h.append(reach - LEG + out)
        return min(h)
    H_ = np.array([hip(t) for t in np.linspace(0, T, 141)[:-1]]); k = np.hanning(15); k /= k.sum(); H_ = np.convolve(np.r_[H_, H_, H_], k, "same")[140:280]; top = lambda t: float(np.interp((t % T) / T * 140, np.arange(141), np.r_[H_, H_[0]])) - .06
    rot_ = lambda t: 3.0 * np.sin(4 * np.pi * t / T - .5) - 2
    def move(t):
        a = 2 * np.pi * t / T; nod = np.sin(2 * a + .4); d = dict(pos=(-.26 * np.sin(a - .35), top(t), 0), rot=(rot_(t), 3.0 * np.cos(a), 3.0 * np.sin(a - .35)), Neck=(-6 + 11 * nod, 3 * np.sin(a), 0), Head=(5 - 10 * nod, -4 * np.sin(a), -2 * np.sin(a)), Jaw=(-3 - 3 * np.sin(2 * a), 0, 0), RightWing=(0, 0, 4 + 3 * np.sin(2 * a)), LeftWing=(0, 0, -4 - 3 * np.sin(2 * a)))
        for i, n in enumerate(TAILS): d[n] = (3.2 * np.sin(2 * a - 1.2 - .5 * i), 2.0 * np.sin(a - .4 * i), 0)
        return d
    for _ in range(6):
        A, miss = bake(rig, "walk", T, np.linspace(0, T, 57), move, foot, True, guard="trunk", groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
        if miss < .015: break
        H_ -= .03
    return seat(rig, A, lambda t: 1.5 + 3 * np.sin(4 * np.pi * t / T + .8))


def stagger(rig):
    """Knocked back on the axle, it rocks like the toy it was; then it hangs tipped back with both wings up and the axle slots open."""
    T = 5.6; open_ = [1.9, 3.7]
    rot_ = lambda t: float(curve_(t, [(0, 0), (.30, 44, "out"), (.80, -26), (1.25, 34), (1.75, 14), (2.2, 27), (3.7, 24), (4.4, -12), (5.0, 5), (T, 0)])) + 1.4 * np.sin(t * 7) * float(ease(t, 1.9, 2.3) * (1 - ease(t, 3.3, 3.7)))
    leg = lambda t: float(curve_(t, [(0, 0), (.30, -7), (.8, -9), (1.4, -8), (3.7, -8), (4.5, 1), (T, 0)]))
    def feet(l, t):
        if l["side"] < 0: return np.zeros(3), 0
        g = float(curve_(t, [(.12, 0), (.62, 1), (4.0, 1), (4.55, 0)])); return np.array([0, .7 * (bump(t, .12, .62) + bump(t, 4.0, 4.55)), 1.5 * g]), -14 * (bump(t, .12, .62) + bump(t, 4.0, 4.55))
    wing = [(0, 0), (.30, 62), (.8, 20), (1.25, 48), (1.9, 74), (3.6, 70), (4.4, 6), (T, 0)]
    def move(t):
        d = tracks(t, Neck=[(0, 0), (.25, -20), (.8, 24), (1.25, -18), (2.1, 30), (2.9, 24), (3.7, 30), (4.4, 6), (T, 0)], Head=[(0, 0), (.25, -14), (.8, (10, 0, 14)), (2.1, (18, -12, -16)), (3.0, (12, 12, 10)), (3.7, (16, 0, 0)), (T, 0)], Jaw=[(0, 0), (.25, -38), (1.0, -14), (2.1, -30), (3.7, -24), (T, 0)])
        w = float(curve_(t, wing)); d.update(pos=lean(leg(t)) + [0, -.10 * float(ease(t, .1, .4) * (1 - ease(t, 4.2, 4.8))), 0], rot=(rot_(t), 0, float(curve_(t, [(0, 0), (.3, 4), (.9, -4), (1.8, 2), (3.7, 2), (T, 0)]))), RightWing=(0, 0, w), LeftWing=(0, 0, -w * .94), **feathers_shake(rot_, t, lambda t: float(ease(t, 1.5, 2.0) * (1 - ease(t, 3.6, 4.3))))); return d
    A, miss = bake(rig, "stagger", T, motion.grid(T, (0, .5), (.5, 1.4), (4.0, 4.6)), move, feet, guard="trunk", weakSpotOpen=open_, events=[dict(t=0.0, name="Hit"), dict(t=open_[0], name="WeakSpotOpen"), dict(t=open_[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])
    return seat(rig, A, lambda t: float(curve_(t, [(0, 0), (.45, 40), (.95, -20), (1.5, 30), (2.05, -4), (2.6, 12), (3.2, 2), (4.0, 6), (T, 0)])))


def keep_up(rig, A):
    """No tail blade goes under the floor: it is bent up just far enough."""
    for i, t in enumerate(A["times"]):
        pose, root = motion.sample(dict(A, loop=False), t)
        for n in TAILS:
            q0 = pose[n]; f = lambda q: -.01 - lowest(rig, [n], {**pose, n: (q, *q0[1:])}, root)
            if f(q0[0]) > 0: A["joints"][n][i] = [round(until(f, q0[0], q0[0] - 90) - .5, 2), *A["joints"][n][i][1:]]


def lowest(rig, parts, pose, root):
    W = rig.solve(pose, root); return min(float((rig.hull[p] @ W[p][1, :3]).min() + W[p][1, 3]) for p in parts)


def until(f, a, b, n=22):
    """Where f, positive at a, reaches zero on the way to b."""
    if f(b) > 0: return b
    for _ in range(n): m = (a + b) / 2; a, b = (m, b) if f(m) > 0 else (a, m)
    return a


def death(rig):
    """The spring runs down: three pecks at nothing, each smaller, then the knee pins go and it drops between its own legs and keels over on to the axle end.  The seat skids out in front, the beak comes down across it and the tail blades fall one by one."""
    T, f0, f1 = 5.8, 2.55, 3.15; rest = np.array([-7.0, 0, -17.0]); nil = np.zeros(3)
    hz = -lowest(rig, ["Body", "LeftThigh", "RightThigh", "Weight"], dict(LeftThigh=(80, 0, 0), RightThigh=(80, 0, 0), Weight=(120, 0, 0)), (nil, rest)); end = (np.array([.35, hz, -1.10]), rest)
    sag = {n: until(lambda q: lowest(rig, [n], {n: (q, 0, 0)}, end) - .02, 0, 78) for n in TAILS}
    nk = until(lambda q: lowest(rig, ["Head", "Neck", "Jaw"], dict(Neck=(-q, 0, 0), Head=(HD, 0, 8), Jaw=(-20, 0, 0)), end) - 1.55, 0, 55)
    rot_ = lambda t: float(curve_(t, [(0, 0), (.30, 26, "out"), (.75, -46), (1.10, 8), (1.45, -34), (1.75, 2), (2.05, -18), (2.3, -4), (f0, -8), (f1, rest[0] - 6, "in"), (f1 + .25, rest[0] + 5), (f1 + .55, rest[0], "in"), (T, rest[0])]))
    roll_ = lambda t: float(curve_(t, [(0, 0), (.3, 3), (.9, -3), (1.6, 2), (f0, 0), (f1, 3, "in"), (f1 + .22, 4), (f1 + .62, rest[2], "in"), (f1 + .78, rest[2] + 2.5), (f1 + .92, rest[2], "in"), (T, rest[2])]))
    drop = lambda t: float(curve_(t, [(f0, 0), (f1, 1, "in")]))
    def move(t):
        u = drop(t); d = tracks(t, Neck=[(0, 0), (.3, 20), (.75, -10), (1.1, 12), (1.45, -8), (2.3, -4), (f0, -10), (f1, 14, "in"), (f1 + .45, -nk + 4, "in"), (f1 + .62, -nk + 9), (f1 + .85, -nk, "in"), (T, -nk)], Head=[(0, 0), (.3, 14), (f0, -4), (f1, 10), (f1 + .45, 6), (f1 + .85, (HD, 0, 8)), (T, (HD, 0, 8))], Jaw=[(0, 0), (.3, -36), (.75, 0), (1.1, -20), (1.45, 0), (2.4, -8), (f1, -30), (f1 + .5, -4), (f1 + .9, -20), (T, -20)])
        for i, n in enumerate(TAILS): t0 = f1 + .10 + .20 * (4 - i); g = sag[n]; d[n] = (float(curve_(t, [(f0, 0), (f1, -8), (t0, -6), (t0 + .42, g, "in"), (t0 + .56, g - 5), (t0 + .70, g, "in"), (T, g)])) + float(np.clip((rot_(max(t - .1, 0)) - rot_(t)) * .3, -15, 15)) * (1 - u), 0, 0)
        w = float(curve_(t, [(0, 0), (.3, 40), (.9, 4), (f0, 2), (f1, 50, "in"), (f1 + .3, 58), (f1 + .8, 16), (T, 14)])); r = (rot_(t), 0, roll_(t)); p = lean(float(curve_(t, [(0, 0), (.3, -6), (.75, 8), (1.1, -2), (1.45, 5), (2.3, 0), (T, 0)]))) * (1 - u) + end[0] * [0, 1, 1] * u + [end[0][0] * float(ease(t, f1, f1 + .6)), 0, 0]
        if u > .6: g = np.array(p); g[1] = 0; low = -lowest(rig, ["Body", "LeftThigh", "RightThigh", "Weight"], dict(LeftThigh=(80, 0, 0), RightThigh=(80, 0, 0), Weight=(120, 0, 0)), (g, r)); p[1] = max(p[1], low) if u < 1 else low + .22 * float(bump(t, f1, f1 + .30))
        d.update(pos=p, rot=r, RightWing=(0, 0, w * .5), LeftWing=(0, 0, -w)); return d
    down_ = lambda l, t: ((0, 0, 0), 0, 0, -l["side"] * 26 * float(ease(t, f0, f1)))
    A, miss = bake(rig, "death", T, motion.grid(T, (0, .4), (f0, f1), (f1, f1 + 1.0), n=52), move, down_, guard="trunk", holds=True, legsGiveWay=f0, events=[dict(t=f0, name="LegsGiveWay"), dict(t=f1, name="BodyDown"), dict(t=round(f1 + 1.0, 3), name="FadeGlow"), dict(t=T, name="End")])
    keep_up(rig, A); out = lambda t: float(curve_(t, [(0, 0), (.4, 30), (.9, -30), (1.2, 14), (1.6, -30), (1.9, 6), (2.2, -10), (f0, -4)]))
    return seat(rig, A, out)


HD = 12
curve_ = lambda t, k: motion.curve(t, k)[0]


def make_clips(rig): return dict(walk=walk, slam=None, sweep=None, stagger=stagger, death=death, peck=peck, seat_swing=swing_seat)
