"""Keyframe data for the hounds: slow heavy walk, lunge bite, howl, death.
Paws are placed by solving the legs against ground targets, so planted paws stay planted."""
from hound_sculpt import *
from crig import *

FEET = [(n + e) for e in ("Front", "Hind") for n in ("Left", "Right")]
B = lambda p: b2r(np.array(p, float))
X0 = (0, 0, 0)
TOE = {"Front": .96, "Hind": 1.06}                          # claw tips ahead of the ankle: the paw rolls over these
M0 = dict(neck=-7, head=3, rear=17, rear_head=-8, howl_neck=34, howl_head=33, floor=-1.32, sink=.18, down=(-17, -2), lean=14, mid=-1, late=9)          # sink: how far the body settles in the walk; down: neck and head pitch when dead


HEADS = dict(walk=(0, .36), lungeBite=(0, .22), howl=(.30, 0), death=(0, .22))            # two-headed dogs: how many seconds each head (left, right) lags behind the body
SPREAD = dict(walk=(0, 0), lungeBite=(5, -5), howl=(7, -7), death=(4, -4))             # extra outward yaw at full effort, so the heads never swing into each other


def two_heads(name, length, body, loop, fall):
    """The body of a one-headed clip, with Neck/Head/Jaw played twice at slightly different times."""
    def late(t, d): return (t - d) % length if loop else float(np.clip(t - d * ease(t, 0, .6) * (1 - ease(t, length - .8, length)), 0, length))

    def f(t):
        p, r, q = body(t); q = dict(q); fk = float(ease(t, .45, 1.6)) if name == "death" else 0; k = 0 if loop else float(ease(t, .1, .7) * (1 - (ease(t, length - .7, length) if name != "death" else 0)))
        for n in ("Neck", "Head", "Jaw"): q.pop(n)
        for i, s in enumerate("LR"):
            e = body(late(t, HEADS[name][i]))[2]; x, y, z = e["Neck"]; yaw = SPREAD[name][i] * k
            if name == "death": y, z = y * (1 if s == "L" else -1) * .5, z * (1 if s == "L" else -1) * .5
            q["Neck" + s] = (x + fall[i][0] * fk, y + yaw, z); x, y, z = e["Head"]
            if name == "death": y, z = y * (1 if s == "L" else -1), z * (1 if s == "L" else -1) * .5
            q["Head" + s] = (x + fall[i][1] * fk, y, z); q["Jaw" + s] = e["Jaw"]
        return p, r, q
    return f


def build(rig, name, length, times, body, feet, loop, fall=((0, 0), (0, 0)), **meta):
    """body(t) -> (root pos, root rot, {joint: angles}) in Roblox axes; feet(foot, t) -> (offset of the ankle from rest, pitch degrees)"""
    if "NeckL" in rig.j: body = two_heads(name, length, body, loop, fall)
    J, R, guess, worst = {n: [] for n in rig.order}, [[], []], {f: (0, 0, 0) for f in FEET}, 0
    for t in times:
        rp, rr, pose = body(t); W = rig.solve(pose, (rp, rr))
        for f in FEET:
            up, low, paw = f + "Upper", f + "Lower", f + "Paw"; off, pitch = feet(f, t); rest = np.array(rig.j[paw]["pos"], float)
            par = W[rig.j[rig.j[up]["parent"]]["part"]] if rig.j[up]["parent"] else W["Chest"]
            a, guess[f], miss = solve_leg(rig, par, up, low, paw, rest + np.array(off, float), euler((pitch, 0, 0)), guess[f]); pose.update(a); worst = max(worst, miss)
        for n in rig.order: J[n].append([round(float(x), 2) for x in pose.get(n, X0)])
        R[0].append([round(float(x), 4) for x in rp]); R[1].append([round(float(x), 2) for x in rr])
    J["Root"] = [[0, 0, 0]] * len(times)
    if worst > .02: print("   %s: a leg is %.3f studs short of its target" % (name, worst))
    return dict(length=length, loop=loop, times=[round(float(t), 4) for t in times], root=dict(position=R[0], rotation=R[1]), joints=J, **meta)


def paw_roll(rig, f, off, heel):
    """Lift the heel by `heel` degrees while the toes stay put: ankle path for a rolling paw.  off = where the flat paw's ankle would be."""
    A = np.array(rig.j[f + "Paw"]["pos"], float); toe = A + np.array([0, -A[1] + .03, -TOE[f[-4:] if f.endswith("Hind") else "Front"]]); q = euler((-heel, 0, 0)) @ (A - toe)
    return tuple(np.array(off, float) + toe + q - A), -heel


def walk(rig, m=M0, T=1.3, sweep=2.25, duty=.63, bob=.09, roll=4.2, lift=.58, lead=.10):
    """Rolling amble, like a big bear: the front paw leaves just before the hind paw of the same side lands.  Each paw is on the ground for `duty` of the cycle and slides back exactly at ground speed."""
    phase = {"LeftHind": 0.0, "LeftFront": lead, "RightHind": .5, "RightFront": .5 + lead}; speed = sweep / (duty * T)
    centre = {"Front": -.36, "Hind": .48}

    def feet(f, t):
        u = (t / T - phase[f]) % 1; e = f[-4:] if f.endswith("Hind") else "Front"; z0 = -sweep / 2 - (-centre[e])
        if u < duty:                                       # planted: +z is backwards
            w = u / duty; heel = 24 * ease(w, .72, 1.0); return paw_roll(rig, f, (0, 0, z0 + sweep * w), heel)
        w = (u - duty) / (1 - duty); k = w * w * (3 - 2 * w); (o, p) = paw_roll(rig, f, (0, 0, z0 + sweep * (1 - k)), 24 * (1 - ease(w, 0, .35)))
        return (o[0], o[1] + lift * np.sin(np.pi * w) ** .9, o[2]), p - 16 * np.sin(np.pi * ease(w, .0, .75)) * (1 - w) + 6 * np.sin(np.pi * ease(w, .55, 1))

    def body(t):
        a = 2 * np.pi * t / T; fl = 2 * np.pi * (t / T - lead)
        # weight drops on to each front paw as it lands
        y = -m["sink"] - bob * np.cos(2 * (fl - .55)); rr = (1.6 * np.sin(2 * fl), 3.0 * np.cos(fl - .4), -roll * np.sin(fl + .2))
        return (.10 * np.sin(fl + .2), y, 0), rr, {
            "Spine": (1.8 * np.sin(2 * fl + 1.2), -5.5 * np.cos(fl - .4), 2 * roll * .55 * np.sin(fl + .2)), "Neck": (m["neck"] + 3.6 * np.sin(2 * fl - .8), -2.5 * np.cos(fl - .4), 1.5 * np.sin(fl)),
            "Head": (m["head"] + 3.2 * np.sin(2 * fl - 1.5), -2.5 * np.cos(fl - .9), 2.2 * np.sin(fl - .5)), "Jaw": (-5 - 4 * (1 + np.sin(2 * fl - 1.9)), 0, 0), "Tail": (4 * np.sin(2 * fl), 14 * np.sin(fl - 1.0), 0)}
    return build(rig, "walk", T, np.linspace(0, T, 33), body, feet, True, groundSpeed=round(speed, 3), stridePerCycle=round(speed * T, 3), dutyFactor=duty,
                 events=[dict(t=round(((phase[f]) % 1) * T, 3), name="PawDown", part=f + "Paw") for f in FEET])


def lunge(rig, m=M0):
    """2.6 s: 1.05 s wind-up (sinks back, jaw gapes), bite at 1.32 s, slow recovery with the head low."""
    L = 2.6; n0, h0 = m["neck"], m["head"]
    def feet(f, t):
        if f.endswith("Hind"): return paw_roll(rig, f, X0, float(curve(t, [(0, 0), (1.05, 0), (1.30, 26), (1.75, 22), (2.4, 0)])))
        d = .0 if f.startswith("Right") else .05
        go = float(curve(t, [(1.08 + d, 0), (1.30 + d, 1.25), (1.95 + d, 1.25), (2.35 + d, 0)])); up = .55 * np.sin(np.pi * np.clip((t - 1.08 - d) / .24, 0, 1)) + .30 * np.sin(np.pi * np.clip((t - 1.95 - d) / .40, 0, 1))
        return (0, up, -go), 14 * np.sin(np.pi * np.clip((t - 1.08 - d) / .24, 0, 1)) - 10 * np.sin(np.pi * np.clip((t - 1.95 - d) / .40, 0, 1))

    def body(t):
        p = curve(t, [(0, (0, -.10, 0)), (.75, (0, -.55, .66)), (1.05, (0, -.60, .74)), (1.32, (0, -.16, -1.30)), (1.60, (0, -.34, -1.22)), (1.95, (0, -.30, -1.0)), (2.6, (0, -.10, 0))])
        r = curve(t, [(0, X0), (.75, (-5, 0, 0)), (1.05, (-6, 0, 0)), (1.26, (7, 0, 0)), (1.36, (-4, 0, 0)), (1.75, (-5, 0, 0)), (2.6, X0)]); sh = 1.2 * np.sin(t * 43) * ease(t, .55, .8) * (1 - ease(t, 1.02, 1.08))
        return tuple(p), tuple(r + np.array([0, sh, 0])), {
            "Spine": tuple(curve(t, [(0, X0), (.8, (7, 0, 0)), (1.05, (8, 0, 0)), (1.30, (-9, 0, 0)), (1.8, (-3, 0, 0)), (2.6, X0)])),
            "Neck": tuple(curve(t, [(0, (n0, 0, 0)), (.8, (m["rear"], 0, 0)), (1.05, (m["rear"] + 2, 0, 0)), (1.28, (n0 + 5, 0, 0)), (1.40, (n0 - 6, 0, 0)), (1.95, (n0 - 8, 0, 0)), (2.6, (n0, 0, 0))])),
            "Head": tuple(curve(t, [(0, (h0, 0, 0)), (.8, (m["rear_head"], 0, 0)), (1.05, (m["rear_head"] + 2, 0, 0)), (1.26, (17, 0, 0)), (1.40, (h0 - 6, 0, 0)), (1.95, (h0 + 1, 0, 0)), (2.6, (h0, 0, 0))]) + np.array([0, 0, 7 * np.sin((t - 1.4) * 26) * ease(t, 1.36, 1.42) * (1 - ease(t, 1.65, 1.95))])),
            "Jaw": tuple(curve(t, [(0, (-6, 0, 0)), (.45, (-10, 0, 0)), (1.0, (-34, 0, 0)), (1.26, (-46, 0, 0)), (1.33, (2, 0, 0)), (1.75, (0, 0, 0)), (2.6, (-6, 0, 0))])),
            "Tail": tuple(curve(t, [(0, X0), (.9, (32, 0, 0)), (1.3, (-12, 0, 0)), (2.6, X0)]))}
    ts = np.unique(np.round(np.concatenate([np.linspace(0, 1.05, 12), np.linspace(1.05, 1.45, 11), np.linspace(1.45, 2.6, 13)]), 4))
    return build(rig, "lungeBite", L, ts, body, feet, False, windUpEnds=1.05, hitTime=1.32, hitWindow=[1.26, 1.42], events=[dict(t=.30, name="Growl"), dict(t=1.05, name="LungeStart"), dict(t=1.32, name="Bite"), dict(t=2.6, name="Recovered")])


def howl(rig, m=M0):
    """3.6 s: sinks on its haunches, throws the head back, throat blazing."""
    def feet(f, t): return X0, 0

    def body(t):
        k = float(curve(t, [(0, 0), (1.1, 1), (2.7, 1), (3.6, 0)])); sh = np.sin(t * 31) * ease(t, 1.0, 1.3) * (1 - ease(t, 2.4, 2.7))
        return (0, -.10 - .16 * k, .34 * k), (13 * k, 0, 0), {"Spine": (-13 * k, 0, 0), "Neck": (m["neck"] + m["howl_neck"] * k + .5 * sh, 0, 0), "Head": (m["head"] + m["howl_head"] * k + .8 * sh, 0, 0),
                                                            "Jaw": (float(curve(t, [(0, -6), (.8, -8), (1.25, -40), (2.5, -36), (2.9, -8), (3.6, -6)])), 0, 0), "Tail": (-26 * k, 0, 0)}
    return build(rig, "howl", 3.6, np.linspace(0, 3.6, 28), body, feet, False, events=[dict(t=1.2, name="HowlStart"), dict(t=2.6, name="HowlEnd")])


def death(rig, m=M0):
    """3.0 s: front legs give way, the chest hits the ground, then the hindquarters roll over and the embers can fade."""
    # m["fall"]: extra neck and head pitch for each head of a two-headed dog
    floor, n0, h0 = m["floor"], m["neck"], m["head"]; d0, d1 = m["down"]

    def feet(f, t):
        s = -1 if f.startswith("Left") else 1
        if f.endswith("Front"): k = float(curve(t, [(.25, 0), (1.0, 1)])); return (s * .30 * k, 0, -.75 * k), 0
        k = float(curve(t, [(.95, 0), (1.75, 1)])); return (s * .34 * k, 0, .45 * k), 0

    def body(t):
        p = curve(t, [(0, (0, -.10, 0)), (.30, (0, .06, .06)), (1.0, (0, -.95, -.12)), (1.12, (0, -.88, -.12)), (1.75, (0, floor, -.10)), (3.0, (.06, floor, -.10))])
        r = curve(t, [(0, X0), (.30, (6, 0, 0)), (1.0, (-13, 0, 2)), (1.75, (-2, 0, 5)), (2.15, (-1, 0, m["lean"])), (3.0, (-1, 0, m["lean"]))])
        return tuple(p), tuple(r), {"Spine": tuple(curve(t, [(0, X0), (1.0, (7, 0, 0)), (1.75, (0, 3, 3)), (3.0, (0, 4, 4))])),
                                    "Neck": tuple(curve(t, [(0, (n0, 0, 0)), (.35, (18, 0, 0)), (1.0, (m["mid"], 6, 0)), (1.75, (d0 + m["late"], 12, 2)), (2.2, (d0, 18, 6)), (3.0, (d0, 18, 6))])),
                                    "Head": tuple(curve(t, [(0, (h0, 0, 0)), (.35, (20, 0, 0)), (1.0, (2, 0, 6)), (1.75, (d1 + 5, 4, 8)), (2.25, (d1, 6, 20)), (3.0, (d1, 6, 21))])),
                                    "Jaw": tuple(curve(t, [(0, (-6, 0, 0)), (.40, (-34, 0, 0)), (1.2, (-12, 0, 0)), (2.1, (-7, 0, 0)), (3.0, (-9, 0, 0))])), "Tail": tuple(curve(t, [(0, X0), (.5, (28, 0, 0)), (1.9, (-30, 10, 0)), (3.0, (-34, 12, 0))]))}
    return build(rig, "death", 3.0, np.linspace(0, 3.0, 25), body, feet, False, fall=m.get("fall", ((0, 0), (0, 0))), events=[dict(t=1.0, name="ChestHitsGround"), dict(t=1.75, name="BodyDown"), dict(t=2.2, name="FadeGlow")])


def all_motion(rig, meta=None):
    m = {**M0, **((meta or {}).get("motion") or {})}; out = dict(walk=walk(rig, m), lungeBite=lunge(rig, m), howl=howl(rig, m), death=death(rig, m))
    if "NeckL" in rig.j:                                       # the right head bites a moment after the left one
        b = out["lungeBite"]; h2 = round(b["hitTime"] + HEADS["lungeBite"][1], 3); b["hitWindow"] = [1.26, round(h2 + .10, 3)]; b["events"].insert(3, dict(t=h2, name="Bite", part="JawR")); b["events"][2]["part"] = "JawL"
    return out
