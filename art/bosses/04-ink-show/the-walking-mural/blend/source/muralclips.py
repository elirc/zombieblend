"""How the Mural moves: a crawl on hands and feet, right hand with left foot; he rears up as high as his sheet allows and falls on both hands; he sweeps the floor with one arm."""
from kit import *
from motion import _step, fit, leg_len, grid, mark_hit, sample, roll

Z = np.zeros(3)
hand = lambda l: "Front" in l["name"]


def fingers(rig, A):
    """Second pass: while the heel of a hand comes off the floor its fingers stay flat, in the air they hang a little."""
    for s in ("Left", "Right"):
        h, f = s + "FrontHand", s + "FrontFingers"; J = np.array(rig.j[f]["pos"], float); out = []
        for i in range(len(A["times"])):
            W = rig.solve({j: k[i] for j, k in A["joints"].items()}, (A["root"]["position"][i], A["root"]["rotation"][i])); M = W[h]; fwd = M[:3, :3] @ [0, 0, -1.0]; p = np.degrees(np.arcsin(np.clip(fwd[1], -1, 1))); y = float((M @ np.append(J, 1))[1]) - J[1]; near = 1 - ease(y, .30, 1.3)
            out.append([round(float(np.clip(-p, -4, 62) * near + (-16 + .10 * max(p, 0)) * (1 - near)), 2), 0.0, 0.0])
        A["joints"][f] = out
    return A


def walk(rig):
    T, duty, sw = 3.0, .66, 3.8

    def make(sink, reach):
        w = sw * reach
        def body(t):
            a = 2 * np.pi * t / T; b2 = np.cos(2 * (a - .95))
            return dict(pos=(-.34 * np.sin(a - .30), -.38 - sink - .17 * b2, .10 * np.sin(2 * a)), rot=(1.5 * np.sin(2 * a - .4), 4.5 * np.cos(a - .5), 4.2 * np.sin(a - .30)), Spine=(1.5 * np.sin(2 * a + .8), -9.0 * np.cos(a - .5), -5.0 * np.sin(a - .30)), Neck=(2 + 3.4 * np.sin(2 * a - 1.0), -5 * np.cos(a - .9), -2.0 * np.sin(a - .3)), Head=(-1 + 3.2 * np.sin(2 * a - 1.9), 2.5 * np.sin(a - .6), -3.0 * np.sin(a - .8)), Jaw=(-7 - 4 * np.sin(2 * a - 2.2), 0, 0))
        def feet(l, t):
            o, p = _step(rig, l, t, T, w, duty, 1.35 if hand(l) else 1.05, 34 if hand(l) else 30, -.50 * reach if hand(l) else .45 * reach, .10); u = ((t / T - l["phase"]) % 1 - duty) / (1 - duty)
            return o + np.array([0, (.18 if hand(l) else .36) * np.sin(np.pi * np.clip(u / .5, 0, 1)), 0]), p      # the tip comes off the floor at once, instead of scraping along it for the first tenth of a second
        return bake(rig, "walk", T, np.linspace(0, T, 41), body, feet, True, groundSpeed=round(w / (duty * T), 3), stridePerCycle=round(w / duty, 3), dutyFactor=duty, events=[dict(t=round((l["phase"] % 1) * T, 3), name="HandDown" if hand(l) else "FootDown", part=l["part"]) for l in rig.legs])
    return fingers(rig, fit(make, rig, "walk"))


def slam(rig):
    up, hit, rel, T = 2.05, 2.42, 3.25, 5.3

    def make(sink, rc):
        def feet(l, t):
            s = l["side"]
            if not hand(l): return roll(rig, l, Z, float(key(t, [(0, 0), (up, 0), (hit, 24, "in"), (rel, 22), (4.4, 0)])[0]))
            d = .05 if s < 0 else 0
            r0 = rel + .15 + 6 * d; g = key(t, [(0, 0), (.80 + d, 0), (1.40 + d, (s * 1.0, 0, -.8)), (up, (s * .55, 0, .6)), (hit - .05, (s * -.55, 0, -2.7), "in"), (r0 + .16, (s * -.55, 0, -2.7)), (r0 + .82, 0), (T, 0)])
            o = g + np.array([0, float(key(t, [(0, 0), (.76 + d, 0), (1.40 + d, 7.2), (up, 13.2), (hit, 0, "in"), (T, 0)])[0]) + 1.1 * bump(t, r0 + .10, r0 + .9), 0])
            o, p = roll(rig, l, o, float(key(t, [(0, 0), (.50 + d, 0), (.80 + d, 34), (1.25 + d, 0), (r0, 0), (r0 + .18, 24), (r0 + .85, 0), (T, 0)])[0]))
            return o, p + float(key(t, [(0, 0), (.95 + d, 0), (1.40 + d, 20), (up, 72), (hit - .10, 30), (hit, 0), (T, 0)])[0]), s * float(key(t, [(0, 0), (.9, 0), (up, 10), (hit - .06, 0), (T, 0)])[0])

        def body(t):
            tr = .8 * np.sin(t * 34) * ease(t, 1.6, 1.9) * (1 - ease(t, up, up + .05)); y = -.38 - sink
            q = tracks(t, pos=[(0, (0, y, 0)), (.60, (0, y - .85, .9)), (1.40, (0, y + .5, 1.7)), (up, (0, y + 1.75, 1.75)), (hit, (0, y - 1.1, -1.35), "in"), (hit + .22, (0, y - .75, -1.3)), (rel, (0, y - .9, -1.25)), (4.45, (0, y - .2, .1)), (T, (0, y, 0))], rot=[(0, 0), (.60, -4), (1.40, 26), (up, 45), (hit, -9, "in"), (hit + .22, -5), (rel, -6), (T, 0)], Spine=[(0, 0), (.60, 7), (1.40, -12), (up, -19), (hit, 5, "in"), (rel, 4), (T, 0)],
                       Neck=[(0, 3), (.60, -10), (1.40, 10), (up, 14), (hit - .08, -6), (hit + .06, 24, "in"), (rel, 20), (T, 3)], Head=[(0, -2), (1.40, 6), (up, -20), (hit, 6), (rel, 8), (T, -2)], Jaw=[(0, -7), (1.2, -12), (up, -42), (hit, -34), (hit + .12, -3), (rel, -6), (T, -7)])
            q["Head"] = q["Head"] + [tr, 0, 0]; return q
        return bake(rig, "slam", T, grid(T, (up, hit + .1), (.5, 1.4), (hit, hit + .3), hit), body, feet, windUpEnds=up, hitTime=hit, hitWindow=[hit - .05, hit + .13], events=[dict(t=0.0, name="WindUp"), dict(t=1.4, name="Roar"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=rel, name="Release"), dict(t=T, name="Recovered")])
    A = fingers(rig, fit(make, rig, "slam")); return mark_hit(rig, A, hit, ["LeftFrontHand", "RightFrontHand"])


def sweep(rig):
    up, end, T = 1.65, 2.35, 4.4; mid = 2.02

    def make(sink, rc):
        def feet(l, t):
            if not hand(l): return Z, 0
            if l["side"] < 0: return Z, 0, float(key(t, [(0, 0), (up, 0), (end, 16), (3.2, 16), (3.9, 0), (T, 0)])[0]) * 0
            g = key(t, [(0, 0), (.58, 0), (1.0, (1.4, 0, 1.4)), (up, (2.5, 0, 2.3)), (up + .20, (2.2, 0, -1.8)), (mid, (.1, 0, -4.3)), (end, (-3.8, 0, -4.4)), (end + .35, (-3.9, 0, -3.9)), (3.35, (-.6, 0, -1.6)), (3.80, 0), (T, 0)])
            o = g + np.array([0, float(key(t, [(0, 0), (.54, 0), (1.0, 2.6), (up, 4.3), (up + .20, 1.9), (mid, .9), (end, 1.5), (end + .35, 2.3), (3.35, 2.4), (3.95, 0, "in"), (T, 0)])[0]), 0])
            o, p = roll(rig, l, o, float(key(t, [(0, 0), (.25, 0), (.56, 32), (1.2, 12), (up, 0), (T, 0)])[0]))
            return o, p + float(key(t, [(0, 0), (1.1, 0), (up, -6), (mid, 6), (end, 8), (3.3, 14), (3.78, 0), (T, 0)])[0]), float(key(t, [(0, 0), (.6, 0), (up, -48), (mid, 26), (end, 72), (end + .4, 60), (3.4, 10), (3.72, 0), (T, 0)])[0])

        def body(t):
            y = -.38 - sink
            q = tracks(t, pos=[(0, (0, y, 0)), (.75, (-.75, y - .25, .3)), (up, (-.85, y + .05, .75)), (mid, (-.55, y - .15, -.5)), (end, (-.25, y - .25, -.6)), (3.0, (-.45, y - .2, -.4)), (T, (0, y, 0))], rot=[(0, 0), (up, (11, -17, 9)), (mid, (8, 5, 2)), (end, (8, 19, -3)), (3.0, (7, 16, -2)), (T, 0)], Spine=[(0, 0), (up, (-6, 13, -7)), (end, (-2, -14, 2)), (T, 0)],
                       Neck=[(0, 3), (up, (12, 20, 0)), (mid, (27, 2, 0)), (end, (28, -6, 0)), (3.0, (26, -6, 0)), (T, 3)], Head=[(0, -2), (up, (-8, 8, 0)), (mid, (-6, 0, 0)), (end, (-4, -10, 0)), (T, -2)], Jaw=[(0, -7), (up, -34), (end, -14), (T, -7)]); return q
        return bake(rig, "sweep", T, grid(T, (up, end), (.3, .9), (3.3, 4.0), mid), body, feet, windUpEnds=up, hitTime=mid, hitWindow=[up + .10, end], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=end, name="SwingEnd"), dict(t=T, name="Recovered")])
    A = fingers(rig, fit(make, rig, "sweep")); return mark_hit(rig, A, mid, ["RightFrontHand"], path=True)


def stagger(rig):
    T = 4.6; ex = [1.75, 3.3]

    def make(sink, rc):
        def feet(l, t):
            if hand(l) and l["side"] < 0: return key(t, [(0, 0), (.10, 0), (.55, (-.5, 0, 1.3)), (3.6, (-.5, 0, 1.3)), (4.1, 0), (T, 0)]) * 1.0 + np.array([0, 1.0 * bump(t, .10, .55) + .9 * bump(t, 3.6, 4.1), 0]), 0
            return Z, 0
        def body(t):
            y = -.38 - sink; br = 1.4 * np.sin(t * 5) * ease(t, 1.6, 1.9) * (1 - ease(t, 3.0, 3.3))
            q = tracks(t, pos=[(0, (0, y, 0)), (.22, (.1, y + .25, .7)), (.70, (.5, y - .5, 1.0)), (1.25, (.9, y - 2.1, .7)), (1.75, (.95, y - 2.35, .6)), (3.3, (.9, y - 2.2, .6)), (4.1, (.2, y - .3, .1)), (T, (0, y, 0))], rot=[(0, 0), (.22, (13, 7, -4)), (.70, (6, 10, -9)), (1.25, (-8, 6, -17)), (1.75, (-6, 5, -16)), (3.3, (-6, 5, -15)), (T, 0)], Spine=[(0, 0), (.25, (-8, -6, 3)), (1.25, (8, -8, 11)), (3.3, (7, -7, 10)), (T, 0)],
                       Neck=[(0, 3), (.16, -14), (.50, (30, 14, -8)), (1.25, (-24, -12, 6)), (1.75, (-14, -18, 8)), (3.2, (-12, -14, 6)), (3.9, (14, 0, 0)), (T, 3)], Head=[(0, -2), (.5, (18, 6, 0)), (1.25, (-12, 0, 8)), (3.2, (-6, 0, 8)), (T, -2)], Jaw=[(0, -7), (.35, -38), (1.4, -16), (3.2, -14), (T, -7)])
            q["Neck"] = q["Neck"] + [br, 0, 0]; return q
        return bake(rig, "stagger", T, grid(T, (0, .7), (.7, 1.5)), body, feet, weakSpotOpen=ex, events=[dict(t=0.0, name="Hit"), dict(t=ex[0], name="WeakSpotOpen"), dict(t=ex[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")])
    return fingers(rig, fit(make, rig, "stagger"))


def bite(rig): return fingers(rig, motion.bite(rig, pace=.95, reach=.62, neck=3, rear=20, gape=46))


def death(rig, th=42, tf=50, out=.45, back=.5, lean=5):
    """Knocked back, sways, and comes down flat like a sheet that has lost its paste: elbows and knees fall outwards, the chin hits the floor last."""
    f0, f1, T = 1.05, 2.15, 4.8; g = lambda t: float(key(t, [(f0, 0), (f1, 1, "in")])[0]); y = -.38

    def feet(l, t):
        s, k = l["side"], g(t)
        return (np.array([s * out, 0, -back]) * k, 0, -.35 * th * s * k, -th * s * k) if hand(l) else (np.array([s * out * .8, 0, back]) * k, 0, -.3 * tf * s * k, tf * s * k)

    def body(t):
        return tracks(t, pos=[(0, (0, y, 0)), (.25, (0, y + .3, .6)), (.70, (.35, y - .1, .3)), (1.05, (-.3, y - .1, .1)), (T, (0, y, 0))], rot=[(0, 0), (.25, (10, 5, 2)), (.70, (2, -6, -5)), (1.05, (4, 4, 5)), (f1 - .1, (-5, 0, 2), "in"), (f1 + .12, (2, 0, 3)), (f1 + .5, (0, 0, lean)), (T, (0, 0, lean))], Spine=[(0, 0), (.3, -8), (1.05, (4, -5, -3)), (f1, 3), (T, (0, 3, 2))],
                      Neck=[(0, 3), (.25, 30), (.75, (12, 14, 6)), (1.05, (16, -10, 0)), (f1 - .1, 24), (f1 + .35, (-20, 10, 0), "in"), (f1 + .55, (-15, 10, 0)), (f1 + .8, (-20, 12, 0), "in"), (T, (-20, 12, 0))], Head=[(0, -2), (.25, 18), (1.05, (0, 0, 6)), (f1, 14), (f1 + .35, (4, 6, 10), "in"), (T, (4, 8, 14))], Jaw=[(0, -7), (.3, -42), (1.0, -20), (f1 + .30, -30), (f1 + .4, -8), (T, -12)])
    A, m = bake(rig, "death", T, grid(T, (f0, f1), (1.55, f1 + .05), (1.6, f1 + .02), (f1, f1 + .9), n=32), body, feet, down=g, holds=True, legsGiveWay=f0, events=[dict(t=0.0, name="Hit"), dict(t=f1, name="BodyDown"), dict(t=round(f1 + .35, 2), name="HeadDown"), dict(t=f1 + .7, name="FadeGlow"), dict(t=T, name="End")])
    return fingers(rig, A)


CLIPS = dict(walk=walk, stomp=None, slam=slam, sweep=sweep, bite=bite, stagger=stagger, death=death)
