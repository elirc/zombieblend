"""Clips for The Main Attraction.  Roblox axes: x right, y up, z back (forward is negative).
The magnet is one rigid piece, so every clip moves the whole body, and the feet are told where to be: planted on the floor, carried through the air by the body, or somewhere in between."""
from kit import *

TRIPOD = dict(RightFront=0, LeftMid=0, RightHind=0, LeftFront=1, RightMid=1, LeftHind=1)       # two groups of three legs that move together
EDGE = b2r((0, 6.02, 2.50)).astype(float)                                                    # front lower edge of the lower pole: what it tips over
SCRAP = ("LeftUpperScrap", "RightUpperScrap", "LeftLowerScrap", "RightLowerScrap", "TopScrap")
root_ = lambda rig: np.array(rig.j["Root"]["pos"], float)
ang = lambda t, keys: float(key(t, keys)[0])


def place(rig, rot, p, w):
    """Root position that brings the point p of the body to the place w in the world."""
    J = root_(rig); p, w = np.asarray(p, float), np.asarray(w, float); return w - J - euler(rot) @ (p - J)


def low_at(rig, pos, rot): return motion._low(rig, rig.solve({}, (pos, rot)), ["Body"])


def rest_on_floor(rig, pos, rot, k=1.0, height=0.0):
    """Lowers or lifts the magnet until its lowest point is `height` above the floor; k: how much of the way."""
    pos = np.array(pos, float); pos[1] -= (low_at(rig, pos, rot) - height) * k; return pos


def above(rig, pos, rot):
    """Never lower than the floor."""
    low = low_at(rig, pos, rot); return pos - [0, min(low, 0), 0]


def bristle(t, lower=0.0, upper=0.0, top=None, shake=0.0, droop=0.0, seed=0, rise=.16):
    """Scrap round the poles.  lower, upper: degrees it is swept back from pointing ahead to pointing sideways.  shake: rattling, in degrees."""
    j = lambda i, f: shake * math.sin(t * f + i * 2.1 + seed); top = upper * 1.10 if top is None else top
    return dict(RightUpperScrap=(j(0, 41) * .5, -upper + j(1, 37), -droop), LeftUpperScrap=(j(2, 39) * .5, upper + j(3, 43), droop), RightLowerScrap=(j(4, 38) * .5, -lower + j(5, 40), max(lower, 0) * rise - droop), LeftLowerScrap=(j(6, 42) * .5, lower + j(7, 36), droop - max(lower, 0) * rise), TopScrap=(top - droop + j(8, 40), 0, 0))


def carried(rig, l, body, hang=(0, 0, 0)):
    """Where a foot goes when it only hangs on the body: offset from its resting place, and pitch."""
    A = np.array(rig.j[l["foot"]]["pos"], float); pos, rot = body; J = root_(rig); return pos + J + euler(rot) @ (A + np.asarray(hang, float) - J) - A


def feet_with(rig, body, plant, k, hang, lift=.55, tuck=lambda l, t: 0):
    """feet() from three functions: plant(l, t) -> where the foot stands, k(l, t) -> 0 planted .. 1 carried by the body, hang(l, t) -> offset while carried, tuck(l, t) -> degrees the toes are pulled up while carried."""
    def feet(l, t):
        p = np.asarray(plant(l, t), float); u = k(l, t)
        if u <= 0: return p, 0
        b = body(t); c = carried(rig, l, b, hang(l, t)); m = float(ease(u, .22, 1)); y = max(c[1], 0) * u ** 1.3 + lift * np.sin(np.pi * u) ** .7; q = p * (1 - m) + c * m; return np.array([q[0], y + p[1] * (1 - u), q[2]]), (b[1][0] + tuck(l, t)) * m
    return feet


# ------------------------------------------------------------------ walk: two tripods, a heavy waddle, the load nodding behind each step
def walk(rig, T=2.7, duty=.63, sweep=1.95):
    def feet(l, t): return motion._step(rig, l, t, T, sweep, duty, .62, 11, .05)
    def tr(t):
        a = 2 * np.pi * t / T; q = a - .55; thud = np.exp(-6 * ((t / T * 2) % 1))
        d = dict(pos=(.16 * np.sin(q), -.26 + .10 * np.cos(2 * a - .5), .05 * np.sin(2 * a)), rot=(1.5 * np.sin(2 * a - .2), 3.0 * np.cos(a - .3), 2.9 * np.sin(q)))
        s = lambda i: 5.5 * np.sin(2 * a - 1.2 + .5 * i) + 2.4 * thud * np.sin(t * 34 + i)
        d.update(RightUpperScrap=(3 * np.sin(2 * a - 1.4), s(0), 0), LeftUpperScrap=(3 * np.sin(2 * a - 1.8), -s(1), 0), RightLowerScrap=(3 * np.sin(2 * a - 1), s(2), 0), LeftLowerScrap=(3 * np.sin(2 * a - 1.3), -s(3), 0), TopScrap=(5 * np.sin(2 * a - 1.5) + 2 * thud * np.sin(t * 31), 0, 3 * np.sin(q - .8))); return d
    ts = np.linspace(0, T, 45); A, miss = bake(rig, "walk", T, ts, tr, feet, loop=True, groundSpeed=round(sweep / (duty * T), 3), stridePerCycle=round(sweep / duty, 3), dutyFactor=duty, events=sorted(motion._steps(rig, T), key=lambda e: e["t"]))
    if miss > .02: print("   note: walk: a leg is %.2f studs short" % miss)
    for j in rig.order: A["joints"][j][-1] = list(A["joints"][j][0])
    return A


# ------------------------------------------------------------------ slam: puts its lower pole on the floor, heaves its back end up over it and comes down with the upper pole
def slam(rig):
    T, nose, up, hit, pull, land = 7.0, 1.25, 2.75, 3.16, 4.05, 5.70
    th = lambda t: ang(t, [(0, 0), (.62, 6.5), (.80, 6.5), (nose, -13.5, "in"), (1.50, -13), (2.35, -36), (up, -47), (hit, -90, "in"), (hit + .13, -86.5, "out"), (hit + .27, -90, "in"), (pull, -90), (4.95, -47), (5.10, -44), (land, 1.5, "in"), (6.15, -1.5), (T, 0)])
    down = lambda t: ang(t, [(0, 0), (.80, 0), (nose, 1, "in"), (5.18, 1), (land - .05, 0, "in"), (T, 0)])      # how far the lower pole carries the weight
    def body(t):
        rot = (th(t) + .8 * math.sin(t * 26) * (ease(t, 1.7, 2.0) * (1 - ease(t, up - .05, up)) + .7 * ease(t, pull - .3, pull) * (1 - ease(t, 4.7, 4.9))), 0, .7 * math.sin(t * 19) * ease(t, 1.7, 2.1) * (1 - ease(t, up, hit)))
        stand = np.array(key(t, [(0, (0, -.18, 0)), (.62, (0, -.52, .62)), (.80, (0, -.55, .66)), (land - .02, (0, -.55, 0)), (land + .12, (0, -.95, .05)), (6.3, (0, -.30, 0)), (T, (0, -.18, 0))])); g = down(t)
        if g <= 0: return stand, rot
        lean = place(rig, rot, EDGE, EDGE * [1, 0, 1] + [0, 0, ang(t, [(nose, .25), (up, 0), (5.2, 0)])]); lean = rest_on_floor(rig, lean, rot); return above(rig, stand * (1 - g) + lean * g, rot), rot
    off = dict(Hind=(13, 24), Mid=(21, 33), Front=(27, 42))
    home = dict(Hind=(5.30, 5.62), Mid=(5.20, 5.52), Front=(4.62, 5.10))                      # and when they reach for the floor again
    def k(l, t): e = next(n for n in off if n in l["name"]); return 0.0 if t < .9 else float(ease(-th(t), *off[e])) if t < hit else 1 - float(ease(t, *home[e]))
    def hang(l, t):                                                                          # legs dangle, kick after the blow and reach for the floor again
        i = rig.legs.index(l); w = ease(t, hit, hit + .15) * (1 - ease(t, 4.6, 5.0)); q = 1.15 if "Front" in l["name"] else .30; return np.array([l["side"] * (.45 if q > 1 else .10), q + .28 * math.sin(t * 13 + i * 1.9) * w, (.60 if q > 1 else 0) + .42 * math.sin(t * 13 + i * 1.9 + 1.2) * w])
    def tr(t):
        p, r = body(t); s = ang(t, [(.2, 0), (1.05, 76), (5.35, 76), (6.1, 0)]); u = ang(t, [(.2, 0), (.75, 24), (1.7, 34), (up, 72), (4.6, 72), (6.2, 0)])
        d = dict(pos=p, rot=r); d.update(bristle(t, s, u, None, 1.2 + 2.6 * float(ease(t, .4, 1.0) - ease(t, up, hit)) + 5 * float(ease(t, hit, hit + .04) * (1 - ease(t, hit + .1, hit + .6))) + 3 * float(ease(t, land, land + .05) * (1 - ease(t, land + .1, 6.6))) - 1.2 * float(ease(t, 6.3, T)) - 1.2 * float(1 - ease(t, 0, .2)))); return d
    A, miss = bake(rig, "slam", T, motion.grid(T, (.75, 1.30), (up, hit + .3), hit, (4.6, 5.2), (5.0, 5.4), (5.3, 5.8), n=58), tr, feet_with(rig, body, lambda l, t: (0, 0, 0), k, hang, tuck=lambda l, t: 42 if "Front" in l["name"] else 14 * math.sin(t * 13 + rig.legs.index(l))), guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[hit - .06, hit + .14],
                   events=[dict(t=0.0, name="WindUp"), dict(t=nose, name="PoleDown"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=pull, name="Release"), dict(t=land, name="FeetDown"), dict(t=T, name="Recovered")])
    if miss > .03: print("   note: slam: a leg is %.2f studs short" % miss)
    return motion.mark_hit(rig, A, hit, ["UpperPole", "LeftUpperScrap", "RightUpperScrap", "TopScrap"])


# ------------------------------------------------------------------ ram: paws the floor like a bull, lurches three heavy steps and butts with both poles
def ram(rig):
    T, up, hit = 7.1, 1.75, 3.24
    D = lambda t: ang(t, [(0, 0), (.55, -.75), (up, -.95), (2.18, 1.25, "in"), (2.30, 1.35), (2.70, 2.75, "in"), (2.82, 2.85), (hit, 4.55, "in"), (hit + .12, 4.25, "out"), (4.10, 4.15), (6.45, 0), (T, 0)])
    st = {0: [(up + .02, 2.16, 2.15), (2.84, 3.20, 4.50), (4.25, 4.62, 2.95), (5.15, 5.52, .95), (6.02, 6.40, 0)], 1: [(2.30, 2.68, 3.40), (hit + .16, hit + .46, 4.30), (4.70, 5.07, 1.95), (5.57, 5.95, 0)]}      # when a group of legs steps, and where to
    def plant(l, t):
        g = TRIPOD[l["name"]]; z = 0.0; y = 0.0; late = .035 * (rig.legs.index(l) // 2)
        for a, b, to in st[g]:
            u = float(ease(t, a + late, b + late)); z += (to - z) * u
            if 0 < u < 1: y = .62 * math.sin(math.pi * u)
        if l["name"] == "RightFront" and t < up:                                             # the soldier's boot scrapes the floor twice
            for a in (.42, 1.04): up_ = float(ease(t, a, a + .10)); f = float(ease(t, a + .06, a + .26)); b = float(ease(t, a + .30, a + .50)); y += .13 * up_ * (1 - float(ease(t, a + .52, a + .60))) + .5 * math.sin(math.pi * f); z += .72 * (f - b)
            return np.array([0, y, -z]), 0
        w = min(y / .62, 1.0); return np.array([0, y + 1.25 * math.sin(math.radians(9 * w)), -z]), -9 * w
    def tr(t):
        hop = sum(math.sin(math.pi * float(np.clip((t - a) / (b - a), 0, 1))) for a, b in ((up, 2.20), (2.30, 2.72), (2.82, hit))); jolt = float(ease(t, hit, hit + .05) * (1 - ease(t, hit + .1, hit + .7)))
        y = ang(t, [(0, -.18), (.6, -.55), (up, -.72), (2.2, -.50), (hit, -.45), (hit + .3, -.62), (4.4, -.34), (6.3, -.34), (T, -.18)]) + .20 * hop; back = float(ease(t, 4.2, 4.5) * (1 - ease(t, 6.1, 6.5)))
        rot = np.array([ang(t, [(0, 0), (.6, 4), (up, 5.5), (2.0, -3), (2.2, 2.5), (2.5, -4), (2.72, 2.0), (3.0, -2), (hit, -6.5, "in"), (hit + .14, 3.0, "out"), (hit + .5, -1.5), (4.2, 0), (T, 0)]), ang(t, [(0, 0), (up, 0), (2.18, 5), (2.70, -5), (hit, 0), (T, 0)]) + 2.2 * back * math.sin((t - 4.2) * 7), ang(t, [(0, 0), (.6, -1.5), (up, -2.0), (1.95, 3.5), (2.18, -2), (2.5, -3.5), (2.70, 2), (hit, 0), (T, 0)]) + 2.0 * back * math.sin((t - 4.0) * 7)]) + [0, 0, .5 * math.sin(t * 24) * float(ease(t, 1.1, 1.4) * (1 - ease(t, up, up + .1)))]
        d = dict(pos=(0, y, -D(t)), rot=rot); f = ang(t, [(0, 0), (.9, 34), (up, 38), (2.0, -4), (hit, -10), (hit + .10, 30, "out"), (hit + .7, 4), (T, 0)]); d.update(bristle(t, f, f, f * .8, 3.0 * float(ease(t, .5, 1.2) * (1 - ease(t, up, up + .2))) + 2.2 * hop + 7 * jolt)); return d
    A, miss = bake(rig, "ram", T, motion.grid(T, (up, 2.3), (2.25, 2.80), (2.75, hit), (hit, hit + .4), n=66), tr, plant, windUpEnds=up, hitTime=hit, hitWindow=[hit - .10, hit + .10],
                   events=[dict(t=0.0, name="WindUp"), dict(t=.71, name="Scrape"), dict(t=1.31, name="Scrape"), dict(t=up, name="Charge"), dict(t=2.18, name="FootDown"), dict(t=2.70, name="FootDown"), dict(t=hit, name="Ram"), dict(t=T, name="Recovered")])
    if miss > .03: print("   note: ram: a leg is %.2f studs short" % miss)
    return motion.mark_hit(rig, A, hit, ["UpperPole", "LowerPole", "LeftUpperScrap", "RightUpperScrap", "LeftLowerScrap", "RightLowerScrap"], path=False)


# ------------------------------------------------------------------ stagger: knocked back, loses its grip on the scrap, sinks on its lower pole with the crack turned to the players
def stagger(rig):
    T, open_ = 5.0, [1.55, 3.45]
    th = lambda t: ang(t, [(0, 0), (.20, 9), (.55, 5), (.85, 6), (1.35, -14.5, "in"), (1.52, -12.6), (1.70, -13.8), (3.45, -13.8), (4.2, 3), (T, 0)])
    down = lambda t: ang(t, [(.85, 0), (1.35, 1, "in"), (3.45, 1), (4.0, 0), (T, 0)])
    def body(t):
        rot = (th(t), ang(t, [(0, 0), (.25, 5), (.8, -4), (1.4, 0), (T, 0)]), ang(t, [(0, 0), (.22, 5), (.70, -5), (1.35, 4.5), (3.45, 4.0), (4.2, -1.5), (T, 0)]) + .9 * math.sin(t * 5.2) * float(ease(t, 1.6, 1.9) * (1 - ease(t, 3.2, 3.5))))
        stand = np.array(key(t, [(0, (0, -.18, 0)), (.20, (.05, -.50, .75)), (.60, (.15, -.55, 1.05)), (.85, (.05, -.40, .95)), (1.35, (0, -.7, .4)), (3.45, (0, -.8, .4)), (4.0, (0, -.55, .2)), (T, (0, -.18, 0))])); g = down(t)
        if g <= 0: return stand, rot
        return above(rig, stand * (1 - g) + rest_on_floor(rig, place(rig, rot, EDGE, EDGE * [1, 0, 1] + [0, 0, .45]), rot) * g, rot), rot
    steps = dict(LeftHind=(.12, .42, .75), RightMid=(.20, .50, .55), LeftFront=(.46, .78, .62), RightHind=(.40, .72, .60), LeftMid=(.62, .92, .40), RightFront=(.70, 1.0, .40)); back = dict(LeftHind=3.55, RightMid=3.70, LeftFront=3.85, RightHind=3.95, LeftMid=4.10, RightFront=4.25)
    def feet(l, t):
        a, b, z = steps[l["name"]]; c = back[l["name"]]; u, w = float(ease(t, a, b)), float(ease(t, c, c + .34)); return np.array([l["side"] * .22 * (u - w), .5 * (math.sin(math.pi * u) + math.sin(math.pi * w)), z * (u - w)]), 0
    def tr(t):
        p, r = body(t); lo = ang(t, [(0, 0), (.15, 30, "out"), (.5, 12), (1.15, 62), (3.6, 62), (4.5, 0)]); u = ang(t, [(0, 0), (.12, 48, "out"), (.5, 18), (.95, 30), (1.5, 6), (3.4, 6), (3.7, 24), (T, 0)]); limp = float(ease(t, 1.2, 1.5) * (1 - ease(t, 3.3, 3.55)))
        d = dict(pos=p, rot=r); d.update(bristle(t, lo, u, u * .6 - 16 * limp, 5 * float(1 - ease(t, .4, 1.0)) * float(ease(t, 0, .05)) + 6 * float(ease(t, 3.45, 3.55) * (1 - ease(t, 3.6, 4.2))) + .8 * limp)); d["RightUpperScrap"] = np.array(d["RightUpperScrap"]) + [-13 * limp, 0, 0]; d["LeftUpperScrap"] = np.array(d["LeftUpperScrap"]) + [-13 * limp, 0, 0]; return d
    A, miss = bake(rig, "stagger", T, motion.grid(T, (0, .6), (.8, 1.75), n=52), tr, feet, guard="trunk", weakSpotOpen=open_, events=[dict(t=0.0, name="Hit"), dict(t=1.35, name="PoleDown"), dict(t=open_[0], name="WeakSpotOpen"), dict(t=open_[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])
    if miss > .03: print("   note: stagger: a leg is %.2f studs short" % miss)
    return A


def lie(rig, l, W):
    """Where a limp foot comes to lie on the floor when the body has fallen to W, so that no part of the leg is in the floor and no joint is overstretched.  -> offset, yaw, swivel, cost"""
    js = [l["up"], l["low"], l["foot"]]; at = [np.array(rig.j[j]["pos"], float) for j in js]; hip = (W @ np.append(at[0], 1))[:3]; A = at[2]; L = l["side"] < 0; best = None; e = next(n for n in ("Front", "Mid", "Hind") if n in l["name"]); want = dict(Front=(-.9, .7), Mid=(-.8, .9), Hind=(-.4, 1.3))[e][0 if L else 1]
    for d in np.arange(.8, 3.3, .3):
        for dz in np.arange(-1.8, 1.9, .45):
            for yaw, pitch in ((0, 0), (40, 0), (-40, 0), (80, 0), (-80, 0), (0, -40), (0, -70), (-50, -55), (50, -55)):
                goal = np.array([hip[0] + d, A[1], hip[2] + dz]); h = rig.hull[l["part"]]; R = euler((0, yaw, 0)) @ euler((pitch, 0, 0)); goal[1] += max(0.0, -((h - A) @ R.T)[:, 1].min() - goal[1] + .0)
                for sw in range(-180, 180, 24):
                    q, m = motion.solve_leg(rig, l, W, goal, R, None, sw)
                    if m > .02: continue
                    M = W; low = 9.0; over = 0.0
                    for j, c in zip(js, at): M = M @ about(euler(q[j]), c); low = min(low, float((rig.hull[j] @ M[1, :3]).min() + M[1, 3])); over += sum(max(abs(x) - (128, 70, 128)[i], 0) for i, x in enumerate(q[j]))
                    knee = (W @ about(euler(q[js[0]]), at[0]) @ np.append(at[1], 1))[:3]; into = max(hip[0] + .62 - knee[0], 0)      # the knee stays clear of the iron
                    c = 9 * max(-.03 - low, 0) + .04 * over + 2.0 * into + .30 * abs(dz - want) + .10 * abs(d - (2.3 if L else 1.7)) + .0012 * abs(sw) + .002 * abs(yaw) + .004 * abs(pitch) + (.25 * knee[1] if L else 0)
                    if best is None or c < best[3]: best = (goal - A, yaw, sw, c, pitch)
    return best


# ------------------------------------------------------------------ death: every nail stands on end, the left legs slip away under it and it crashes down flat on its left side
def death(rig):
    T, g0, g1 = 6.2, 1.70, 2.95; J = root_(rig); side = b2r((-2.05, 0, 2.62)).astype(float)
    ro = lambda t: ang(t, [(g0, 0), (g0 + .45, 14), (g1, 90, "in"), (g1 + .16, 84.5, "out"), (g1 + .34, 90, "in")])
    end = np.array([0, 3.0, 90.0])
    def body(t):
        r0 = np.array(key(t, [(0, (0, 0, 0)), (.22, (7, 5, 3)), (.75, (-4, -5, -5)), (1.25, (2, 4, 4)), (g0, (-2, 0, 1.5)), (g1, (0, 0, 0))])); u = ro(t); rot = r0 + [0, end[1] * min(u / 90, 1), u]; p0 = np.array(key(t, [(0, (0, -.18, 0)), (.22, (0, -.5, .5)), (.75, (.2, -.55, .3)), (1.25, (-.2, -.45, 0)), (g0, (0, -.5, 0))]))
        if u <= 0: return p0, rot
        x = side[0] + ang(t, [(g0, 0), (g1, .75)]); W = place(rig, rot, side, (x, 0, side[2])); h0 = low_at(rig, p0, r0); q = rest_on_floor(rig, W, rot, 1, ang(t, [(g0, h0), (g1, 0, "in")])); s = float(ease(t, g0, g0 + .25)); return p0 * (1 - s) + q * s, rot
    W1 = rig.solve({}, body(T))["Body"]; goal = {}
    for l in rig.legs: goal[l["name"]] = lie(rig, l, W1); print("   %s at rest: cost %.2f, %s" % (l["name"], goal[l["name"]][3], np.round(goal[l["name"]][0], 2)))
    slip = dict(LeftFront=(g0 + .02, g1 - .10), LeftMid=(g0 + .10, g1 - .05), LeftHind=(g0 + .06, g1 - .12), RightFront=(g0 + .30, g1 + .24), RightMid=(g0 + .36, g1 + .16), RightHind=(g0 + .33, g1 + .30))
    def feet(l, t):
        o, yaw, sw, _, pt = goal[l["name"]]; a, b = slip[l["name"]]; u = float(np.clip((t - a) / (b - a), 0, 1)); s = u * u * (3 - 2 * u); hi = (.55 if l["side"] < 0 else 2.1) * math.sin(math.pi * u) ** .8; st = .45 * bump(t, .25, .62) if l["name"] in ("LeftFront", "RightHind", "RightMid") else .45 * bump(t, .72, 1.10) if l["name"] in ("RightFront", "LeftHind", "LeftMid") else 0
        return o * s + [0, hi + st, 0], (-24 if l["side"] > 0 else 10) * math.sin(math.pi * u) + pt * s, yaw * s, sw * s
    def tr(t):
        p, r = body(t); f = ang(t, [(0, 0), (.18, 40, "out"), (.6, 14), (1.2, 58), (1.62, 62), (g0 + .2, 20, "out"), (T, 20)]); dead = float(ease(t, g0, g0 + .5)); q = float(ease(t, g0 + .3, g1 - .1)); jolt = float(ease(t, g1, g1 + .04) * (1 - ease(t, g1 + .1, g1 + .6)))
        d = dict(pos=p, rot=r); d.update(bristle(t, f, f, None, 4.5 * float(ease(t, 0, .08)) * (1 - dead) + 5 * jolt)); fold = lambda a, b: np.asarray(a, float) * (1 - q) + np.asarray(b, float) * q
        d.update(LeftUpperScrap=fold(d["LeftUpperScrap"], (0, -62 + 4 * jolt, 0)), LeftLowerScrap=fold(d["LeftLowerScrap"], (0, -62 + 4 * jolt, 0)), RightUpperScrap=fold(d["RightUpperScrap"], (0, 34 - 16 * jolt, 0)), RightLowerScrap=fold(d["RightLowerScrap"], (0, 38 - 14 * jolt, 0)), TopScrap=fold(d["TopScrap"], (-6, 0, 22 - 10 * jolt))); return d
    A, miss = bake(rig, "death", T, motion.grid(T, (0, .5), (g0, g1), (g1, g1 + .6), n=52), tr, feet, guard="trunk", holds=True, legsGiveWay=g0, events=[dict(t=0.0, name="Hit"), dict(t=g0, name="Topples"), dict(t=g1, name="BodyDown"), dict(t=round(g1 + .7, 3), name="FadeGlow"), dict(t=T, name="End")])
    if miss > .03: print("   note: death: a leg is %.2f studs short" % miss)
    return A


CLIPS = dict(walk=walk, slam=slam, sweep=None, ram=ram, stagger=stagger, death=death)
