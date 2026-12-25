"""Clips of Penny Turnstile.  She has no arms to speak of but ten: every row is a wheel on her post (Row1 at her shoulders to Row5 at her hips), every arm a hinge on its wheel.
yaw > 0 swings an arm forward, lift > 0 raises it; both are written for the right arm and mirrored."""
from kit import *
from motion import bake, curve as key, ease, bump, grid, scale, roll, mark_hit, second_hit, fit, _step, _steps, _low, _tilt
from pipework import ROWS

R5 = range(1, 6)
STILL = lambda l, t: ((0, 0, 0), 0)
SQUARE = {i: -ROWS[i - 1][1] for i in R5}                                                 # turns a row so that its arms point straight out to the sides


def arms(ch, i, turn=0.0, yaw=0.0, lift=0.0, curl=0.0, hang=0.0, left=None):
    """One row.  turn: the wheel.  yaw, lift: both arms.  curl, hang: the outer lengths of pipe (inwards, upwards).  left: other values for the left arm."""
    ch["Row%d" % i] = (0, turn, 0); q = {**dict(yaw=yaw, lift=lift, curl=curl, hang=hang), **(left or {})}
    ch["RightArm%d" % i] = (0, yaw, lift); ch["RightPipe%d" % i] = (0, curl, hang); ch["LeftArm%d" % i] = (0, -q["yaw"], -q["lift"]); ch["LeftPipe%d" % i] = (0, -q["curl"], -q["hang"])


def val(t, keys): return float(key(t, keys)[0])


def walk(rig):
    """Totters on her heels with the post swinging above, and a wave runs down the rows as if she were still swimming."""
    L = scale(rig); T = 2.3; duty = .64

    def make(sink, reach):
        sw = 2.55 * L * reach

        def body(t):
            a = 2 * np.pi * t / T; c2 = np.cos(2 * (a - .63)); s = np.sin(a - .38)
            ch = dict(pos=(-.36 * L * s, -(.17 * L + sink) - .10 * L * c2, 0), rot=(-2 + 1.0 * c2, 6 * np.cos(a), 4.6 * s), Waist=(-4 - 2.0 * np.cos(2 * a - 2.2), -5 * np.cos(a), -7.6 * s), Neck=(3 + 3 * np.cos(2 * a - 2.8), 9 * np.cos(a - .5), 6 * np.sin(a - .7)))
            for i in R5: q = a - .85 * i; arms(ch, i, 13 * np.sin(q), 0, 3 + 3.5 * np.sin(2 * a - .7 * i), 7 * np.sin(q - 1.2), 5 * np.sin(2 * a - .7 * i - 1.1), left=dict(curl=-7 * np.sin(q - 1.2)))
            return ch
        return bake(rig, "walk", T, np.linspace(0, T, 37), body, lambda l, t: _step(rig, l, t, T, sw, duty, .50 * L, 24, .05 * L, .02 * L), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=_steps(rig, T))
    return fit(make, rig, "walk")


def spin(rig):
    """Three clicks back against the ratchets, a long shiver, and then all five wheels let go."""
    T, go, hit, end = 5.4, 2.05, 2.34, 3.62; clicks = (.40, .88, 1.36)

    def turn(t, i):
        d = .045 * (5 - i); back = -23 * sum(val(t, [(c + d * .5, 0), (c + d * .5 + .13, 1.22, "in"), (c + d * .5 + .24, 1)]) for c in clicks); shiver = 1.6 * np.sin(t * 46 + i) * ease(t, 1.6, 1.8) * (1 - ease(t, go - .02, go + .02))
        w = val(t, [(go + d, 0), (go + d + .30, .13, "in"), (3.10 + d, .86), (end + d + .30, 1, "out")]) if False else float(np.interp(t, *WHIRL(go + d, end + d + .35))); return back * (1 - w) + shiver + (720) * w

    def body(t):
        n = sum(ease(t, c, c + .14) for c in clicks) / 3; w = ease(t, go, go + .3) * (1 - ease(t, 3.35, 4.1)); p = 2 * np.pi * (t - go) / .82
        ch = dict(pos=key(t, [(0, 0), (.4, (0, -.10, 0)), (1.6, (0, -.42, .12)), (go, (0, -.46, .14)), (go + .25, (0, -.62, -.10)), (3.4, (0, -.55, -.05)), (4.3, (0, -.12, 0)), (T, 0)]), rot=(key(t, [(0, 0), (1.6, (4, 0, 0)), (go, (5, 0, 0)), (hit, (-6, 0, 0)), (3.4, (-4, 0, 0)), (4.4, 0)]) + A3(0, -20 * n * (1 - ease(t, go, go + .3)) + 12 * bump(t, go, 4.0), 0)),
                  Waist=key(t, [(0, (-4, 0, 0)), (1.6, (9, -16, 0)), (go, (10, -18, 0)), (hit, (-12, 10, 0)), (3.4, (-8, 4, 0)), (4.4, (3, 0, 0)), (T, (-4, 0, 0))]) + A3(4.5 * np.cos(p), 0, 4.5 * np.sin(p)) * w, Neck=key(t, [(0, (3, 0, 0)), (1.5, (-8, 34, 6)), (go, (-8, 36, 6)), (hit, (6, -8, 0)), (3.4, (4, 0, 0)), (4.3, (-10, 0, 0)), (T, (3, 0, 0))]))
        for i in R5:
            d = .045 * (5 - i); fly = ease(t, go + d, go + d + .35) * (1 - ease(t, 3.25 + d, 4.15 + d)); sag = ease(t, .3, 1.5) * (1 - ease(t, go, go + .2)) * (i < 5); after = bump(t, 3.9 + d, 4.7 + d); q = (17, 10, 9, 12, 20)[i - 1]
            arms(ch, i, turn(t, i), -10 * fly - 6 * sag, 3 * (1 - fly) + q * fly - 7 * sag - 6 * after, -9 * fly + 8 * sag, 13 * fly - 8 * sag - 9 * after, left=dict(yaw=10 * fly + 6 * sag, curl=9 * fly - 8 * sag))
        return ch
    A, miss = bake(rig, "spin", T, grid(T, *[(c, c + .3) for c in clicks], (2.0, 2.4), (2.4, 2.8), (2.8, 3.2), (3.2, 3.6), (3.6, 4.1), n=44), body, STILL, windUpEnds=go, hitTime=hit, hitWindow=[round(go + .15, 3), 3.45], events=[dict(t=round(c + .13, 3), name="RatchetClick") for c in clicks] + [dict(t=go, name="RowsLetGo"), dict(t=end, name="RowsSlow")])
    return mark_hit(rig, A, hit, ["%s%s%d" % (s, q, i) for s in ("Right", "Left") for q in ("Arm", "Pipe") for i in R5], path=True)


def A3(*q): return np.array(q, float)


def WHIRL(a, b, n=60):
    """Share of the whirl that is done at each time: a quick start, a steady middle, a long run-down."""
    t = np.linspace(a, b, n); u = np.linspace(0, 1, n); v_ = np.minimum(u / .16, 1) * np.where(u > .55, (1 - (u - .55) / .45) ** 1.3 + .02, 1); w = np.r_[0, np.cumsum((v_[1:] + v_[:-1]) / 2)]; return t, w / w[-1]


GATE = dict(T=5.6, shut=1.95, each=.15, take=.36)


def gate(rig):
    """Leans back and opens like a cage, row by row; then she bows and the rows shut from the top, the last one across your shins."""
    T, s0, e, d = (GATE[k] for k in ("T", "shut", "each", "take")); hit, last = s0 + e + d, s0 + 4 * e + d; free = 3.55
    wide_ = (-44, -50, -52, -50, -44); near = (78, 80, 79, 80, 74); up = (26, 20, 24, 30, 40); hang_ = (10, 8, 12, 16, 22)

    def body(t):
        ch = dict(pos=key(t, [(0, 0), (1.35, (0, -.16, .30)), (s0, (0, -.18, .34)), (hit, (0, -.55, .10), "in"), (last + .1, (0, -.62, .16)), (free, (0, -.58, .14)), (4.7, (0, -.10, 0)), (T, 0)]), rot=key(t, [(0, 0), (1.35, (5, 0, 0)), (s0, (6, 0, 0)), (hit, (-9, 0, 0), "in"), (last + .1, (-12, 0, 0)), (free, (-11, 0, 0)), (4.7, (1, 0, 0)), (T, 0)]),
                  Waist=key(t, [(0, (-4, 0, 0)), (1.35, (14, 0, 0)), (s0, (16, 0, 0)), (hit, (-19, 0, 0), "in"), (last + .1, (-24, 0, 0)), (free, (-22, 0, 0)), (4.7, (3, 0, 0)), (T, (-4, 0, 0))]), Neck=key(t, [(0, (3, 0, 0)), (1.2, (10, 0, 9)), (s0, (12, 0, 10)), (hit, (18, 0, 0)), (last, (22, 0, -8)), (free, (20, 0, -10)), (4.7, (-4, 0, 0)), (T, (3, 0, 0))]))
        for i in R5:
            a = s0 + e * (i - 1); o = .25 + .13 * (i - 1); b = free + .10 * (5 - i); j = i - 1; w = 1.8 * np.sin(t * 30 + 2 * i) * ease(t, last, last + .1) * (1 - ease(t, free - .3, free))
            yaw = val(t, [(0, 0), (o, 0), (o + .85, wide_[j]), (a, wide_[j] - 4), (a + d, near[j] + 4, "in"), (a + d + .14, near[j]), (b, near[j]), (b + .95, -8), (T, 0)]); lift = val(t, [(0, 0), (o, 0), (o + .85, 15), (a, 13), (a + d * .55, -4), (a + d, up[j]), (b, up[j]), (b + .95, 5), (T, 0)])
            curl = val(t, [(0, 0), (o + .2, 0), (o + 1.0, -10), (a + .10, -26), (a + d, 6, "in"), (a + d + .16, 15), (b, 14), (b + .9, -10), (T, 0)]); hang = val(t, [(0, 0), (o + 1.0, 10), (a + .1, 8), (a + d * .55, -8), (a + d, hang_[j] - 6), (a + d + .2, hang_[j]), (b, hang_[j]), (b + 1.0, -5), (T, 0)])
            turn = SQUARE[i] * val(t, [(0, 0), (o, 0), (o + .85, 1), (b, 1), (b + .95, 0)]); arms(ch, i, turn, yaw + w, lift + 1.5 * (i % 2), curl, hang, left=dict(yaw=yaw - ROWS[j][2] * val(t, [(0, 0), (a, 0), (a + d, 1), (b, 1), (b + .9, 0)]) - w, lift=lift - 1.5 * (i % 2)))
        return ch
    A, miss = bake(rig, "gate", T, grid(T, (s0, s0 + .5), (s0 + .4, last + .1), (last, last + .4), n=46), body, STILL, windUpEnds=s0, hitTime=round(hit, 3), hitWindow=[round(hit - .08, 3), round(hit + .14, 3)], events=[dict(t=.3, name="GateOpens")] + [dict(t=round(s0 + e * j + d, 3), name="RowShuts") for j in range(5)] + [dict(t=free, name="GateLetsGo")])
    P1, P2 = (["%sPipe%d" % (s, i) for s in ("Right", "Left") for i in q] for q in ((1, 2), (3, 4, 5)))
    mark_hit(rig, A, hit, P1); second_hit(rig, A, last, P2); middle(rig, A, A, hit, P1); middle(rig, A, A["secondHit"], last, P2); return A


def middle(rig, A, o, t, parts):
    """Hit area of a row that shuts: the arms are not equally long, so the lowest tip lies off to one side.  Takes the ground under all of them up to head height instead."""
    if not getattr(rig, "hull", None): return
    P = motion._strikes(rig, A, t, parts); P = P[P[:, 1] < max(6.0, P[:, 1].min() + 1)]; z = (P[:, 2].min() + P[:, 2].max()) / 2; r = np.percentile(np.hypot(P[:, 0], P[:, 2] - z), 92); o["hitPoint"] = [0.0, o["hitPoint"][1], round(float(z), 2)]; o["hitRadius"] = round(float(r) + motion.HALF_PLAYER, 2)


def stagger(rig):
    """The wheels lose their grip and run free, she doubles up and turns away, and the door of the coin box falls open."""
    T = 3.6; ex = [.55, 2.55]

    def body(t):
        r = lambda f, k, ph=0: np.exp(-k * t) * np.sin(f * t + ph)
        ch = dict(pos=key(t, [(0, 0), (.16, (0, -.05, .28)), (.62, (.10, -.42, .10)), (2.3, (.08, -.46, .08)), (3.1, (0, -.1, 0)), (T, 0)]), rot=key(t, [(0, 0), (.16, (9, -6, 0)), (.62, (-7, 34, -3)), (1.3, (-9, 38, 2)), (2.3, (-8, 36, -2)), (3.1, (1, 6, 0)), (T, 0)]), Waist=key(t, [(0, (-4, 0, 0)), (.16, (20, -8, 5)), (.62, (-24, 16, -6)), (1.3, (-30, 20, 4)), (2.3, (-28, 18, -3)), (3.1, (2, 2, 0)), (T, (-4, 0, 0))]),
                  Neck=key(t, [(0, (3, 0, 0)), (.14, (-34, 0, 0)), (.55, (12, -30, 14)), (1.3, (-12, -20, -12)), (2.2, (-8, -24, 8)), (3.0, (12, 6, 0)), (T, (3, 0, 0))]), CoinDoor=(val(t, [(0, 0), (.14, 0), (.50, 112, "in"), (.68, 88), (.86, 103), (1.0, 98), (2.35, 100), (2.72, -4, "in"), (2.82, 7), (2.95, 0)]), 0, 0))
        for i in R5: m = (1 - ease(t, 2.4, T - .1)) * ease(t, 0, .12); sg = 1 if i % 2 else -1; arms(ch, i, sg * (34 + 7 * i) * m * (1 - np.exp(-3.2 * t) * np.cos(7.5 * t + .4 * i)), 9 * r(13, 1.6, i) * m, (-9 + 13 * r(15, 1.5, .7 * i)) * m * (1 if i < 5 else -.6), 16 * r(12, 1.4, i + 1) * m, (-12 + 20 * r(14, 1.3, .7 * i - .8)) * m)
        return ch
    return bake(rig, "stagger", T, grid(T, (0, .7), (.7, 1.3), (2.3, 3.0), n=34), body, STILL, weakSpotOpen=ex, events=[dict(t=0.0, name="Hit"), dict(t=ex[0], name="WeakSpotOpen"), dict(t=ex[1], name="WeakSpotClosing"), dict(t=2.72, name="CoinDoorShuts"), dict(t=T, name="Recovered")])


def death(rig):
    """The wheels run down, she sways, and goes over her own toes like a felled post.  On the floor the arms lie out flat on both sides: a fish skeleton, picked clean."""
    T, g0, g1 = 5.6, 1.70, 2.95; L = scale(rig); J = np.array(rig.j["Root"]["pos"], float); toe = np.array([0, .02, np.mean([rig.j[l["foot"]]["pos"][2] - l["toe"] for l in rig.legs])]); hull = getattr(rig, "hull", None); END = dict(Waist=(-2, 0, 0)); core = ["Post"] + ["Row%d" % i for i in R5]
    flat = _tilt(rig, ["Hips"], core, {"Waist": END["Waist"]}, -108, -72) if hull else -90.0; fall = lambda t: val(t, [(g0, 0), (g0 + .32, .05), (g1, 1, "in")]); rest = {}

    def body(t):
        u = fall(t); w = ease(t, .2, 1.0); shut = ease(t, g0 + .2, g1 + .02)
        ch = dict(pos=key(t, [(0, 0), (.18, (0, -.05, .25)), (.8, (.24, -.28, 0)), (1.35, (-.20, -.30, .05)), (g0 + .3, (0, -.12, 0))]), rot=key(t, [(0, 0), (.18, (8, 5, 3)), (.8, (-2, -8, -6)), (1.35, (2, 6, 5)), (g0 + .3, 0)]), Waist=key(t, [(0, (-4, 0, 0)), (.18, (17, 8, 0)), (.8, (-10, -10, -5)), (1.35, (6, 6, 7)), (g1 - .15, (6, 0, 0)), (g1 + .08, END["Waist"], "in")]), Neck=key(t, [(0, (3, 0, 0)), (.16, (-30, 0, 0)), (.8, (14, 16, 14)), (1.35, (-6, -14, -14)), (g1 - .3, (30, 0, 0)), (g1 + .15, (-4, 64, 0), "in"), (T, (-4, 66, 0))]), CoinDoor=(val(t, [(0, 0), (.9, 0), (1.25, 26), (1.6, 8), (g1 - .1, 20), (g1 + .12, 74, "in"), (g1 + .5, 12, "in"), (g1 + .65, 18), (g1 + .8, 12)]), 0, 0))
        for i in R5:
            sg = 1 if i % 2 else -1; free = sg * (150 + 26 * i) * (1 - np.exp(-1.5 * t)); near = SQUARE[i] + 180 * round((free - SQUARE[i]) / 360) * 2; turn = free * (1 - shut) * (1 if t < g0 else 1) + near * shut if t > 0 else 0.0; j = bump(t, g1, g1 + .42)
            r, l = rest.get("Right%d" % i, 0.0), rest.get("Left%d" % i, 0.0); sag = -10 * w * (1 - shut) * (1 if i < 5 else -.6); lay = ease(t, g1 - .10, g1 + .14)
            arms(ch, i, turn, -26 * bump(t, g0 + .3, g1 + .02) + r * lay - 9 * j, sag + 16 * shut * (i > 1), 0, -7 * w * (1 - shut) + 6 * shut - 6 * j, left=dict(yaw=-26 * bump(t, g0 + .3, g1 + .02) + l * lay - 7 * j))
        if u > 0: th = flat * u; ch["pos"] = toe + euler((th, 0, 0)) @ (J + ch["pos"] * [1, 1, 1 - u] - toe) - J; ch["rot"] = ch["rot"] * (1 - u) + np.array([th + 2.5 * bump(t, g1, g1 + .4), 0, 0])
        return ch
    feet = lambda l, t: roll(rig, l, (0, 0, 0), min(-flat, 80) * fall(t)); down = lambda t: float(ease(t, g1 - .25, g1))
    if hull:                                                                             # how far each arm has to turn towards the floor until it lies on it
        (a, b, q), _ = bake(rig, "death", T, [T], body, feet, down=down, probe=T)
        for i in R5:
            for s, n in ((1, "Right"), (-1, "Left")):
                ps = ["%s%s%d" % (n, k, i) for k in ("Arm", "Pipe")]; base = np.array(q[ps[0]], float); lo, hi = 0.0, 40.0; g = lambda y: _low(rig, rig.solve({**q, ps[0]: base + [0, s * y, 0]}, (a, b)), ps)
                for _ in range(16):
                    m = (lo + hi) / 2
                    if g(m) > .015: lo = m
                    else: hi = m
                rest["%s%d" % (n, i)] = lo
    A = bake(rig, "death", T, grid(T, (0, .5), (.5, 1.7), (g0, g1), (g1 - .2, g1 + .7), n=36), body, feet, down=down, guard="trunk", holds=True, legsGiveWay=round(g0 + .12, 3), events=[dict(t=0.0, name="Hit"), dict(t=g0, name="Topples"), dict(t=g1, name="BodyDown"), dict(t=round(g1 + .5, 3), name="FadeGlow"), dict(t=T, name="End")]); return A


def make_clips(): return dict(slam=None, sweep=None, walk=walk, gate=gate, spin=spin, stagger=stagger, death=death)
