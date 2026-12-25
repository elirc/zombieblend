"""Clips of Miss Coldcatch.  She walks as she would on the high wire, one foot exactly in front of the other, and the blades scrape along behind.
Both attacks are the two halves of her act: arms up, and catch.
Places are written in Blender axes for the RIGHT arm (x to her right, y forward, z up) and mirrored for the left; body angles as everywhere in the kit."""
from kit import *
from coldlib import *
from motion import bump, tracks


class Arms:
    """rows: [(t, wrist, where the blade points, where its edge looks, where the elbow points[, "in"|"out"|"lin"]) ...]; None is the place at rest.
    wrist: (x, y, z), or ("S", x, y, z) to count x and y from the shoulder, wherever that is just now."""
    def __init__(self, rig, g):
        self.rig = rig; S, E, W, T, D, N = (g[k] for k in ("SH", "EL", "WR", "TIP", "D0", "E0")); self.reach, self.rest, self.S = {}, {}, {s: np.append(b2r(S[s]), 1) for s in (1, -1)}; self.L = float(np.linalg.norm(T[1] - W[1])); self.short = 0.0
        ln = unit(W[1] - S[1]); pole = unit((E[1] - S[1]) - ln * ((E[1] - S[1]) @ ln)); self.rest = (W[1], D[1], N[1], pole)
        for s in (1, -1): self.reach[s] = Reach(rig, s, W[s] + D[s], N[s])

    def __call__(self, q, t, right, left=None):
        W = self.rig.solve({"Waist": q["Waist"]} if "Waist" in q else {}, (np.asarray(q.get("pos", np.zeros(3)), float), np.asarray(q.get("rot", np.zeros(3)) if np.ndim(q.get("rot", 0)) else A(q["rot"], 0, 0), float)))["UpperTorso"]
        for s, rows in ((1, right), (-1, left or right)):
            f = A(s, 1, 1); sh = r2b((W @ self.S[s])[:3]) * f; m = lambda r: r[5:6]
            place = lambda w: self.rest[0] if w is None else A(sh[0] + w[1], sh[1] + w[2], w[3]) if w[0] == "S" else A(*w)
            w = key(t, [(r[0], place(r[1]), *(() if m(r) == ("lin",) else m(r))) for r in rows]); d, n, e = (dirs([(r[0], self.rest[i] if r[i + 1] is None else r[i + 1], *m(r)) for r in rows])(t) for i in (1, 2, 3)); n = unit(n - d * (n @ d)); low = (w + d * self.L)[2]
            if low < .08: w = w + A(0, 0, .08 - low)                                      # the point scrapes over the floor, never through it
            self.short = max(self.short, np.linalg.norm(w - sh) - 5.36); q.update(self.reach[s](W, *(b2r(x * f) for x in (w, e, d, n))))
        return q


def aim(w, y, z=.08, L=7.05):
    """Direction from the wrist w to a point on the floor straight ahead of it (y only says which side of her)."""
    dz = (z - w[2]) / L; return (0.0, float(np.sign(y) * np.sqrt(1 - dz * dz)), dz)


def ticks(must, *runs):
    must = sorted(round(float(m), 4) for m in must); out = list(must)
    for t in np.concatenate(runs):
        if min(abs(t - o) for o in out) > .021: out.append(round(float(t), 4))
    return np.array(sorted(out))


def late(rows, by, dz=0.0, a=9e9, b=-9e9):
    """The other arm: a little later, and higher or lower while both are in front of her."""
    T = rows[-1][0]; out = []
    for i, r in enumerate(rows): k = 0 < i < len(rows) - 1; w = r[1]; w = (w[0], w[1], w[2] + dz) if k and dz and a <= r[0] <= b else w; out.append((min(r[0] + by, T - .05) if k else r[0], w, *r[2:]))
    return out


def make_clips(rig, g):
    arm = Arms(rig, g); P0, Z = (0, -.12, 0), (0, 0, 0); U, Dn = (0, 0, 1), (0, 0, -1)

    def step(side, dz, t0, t1, t2, t3, up=.40):
        def feet(l, t):
            if l["side"] != side: return np.zeros(3), 0
            k = float(key(t, [(t0, 0), (t1, 1), (t2, 1), (t3, 0)])[0]); return A(0, up * (bump(t, t0, t1) + bump(t, t2, t3)), dz * k), -8 * bump(t, t0, t1) + 8 * bump(t, t2, t3)
        return feet
    still = lambda l, t: (np.zeros(3), 0)

    def done(name, A_, miss):
        if miss > .02 or arm.short > .02: print("   note: %s: a leg is %.2f short, an arm %.2f" % (name, miss, arm.short))
        arm.short = 0.0; return unwind(A_)

    def walk(rig):
        T, sw, duty = 3.6, 2.5, .62

        def drag(u):
            """The points catch in the boards, her arms are pulled out long behind her, then they jump free and swing in."""
            w, d, n, e = arm.rest; hold, jump = (w + A(.05, -.12, .06), d + A(.035, -.02, 0), n, e), (w + A(-.10, .16, .02), d + A(-.075, .03, 0), n + A(-.10, 0, .06), e); return [((u + k / 2 - 1) * T, *(hold if k % 2 else jump)) for k in range(6)]

        def make(sink, rc):
            s = sw * rc

            def body(t):
                a = 2 * pi * t / T; two = lambda lag: cs(2 * (a - lag)); side = lambda lag, k: k * sn(a + .55 - lag)
                q = dict(pos=A(side(0, -.20), -.16 - sink - .10 * two(.35), .14 * two(1.2)), rot=A(-1.5 - 1.6 * two(1.0), side(.1, -7), side(0, 3.6)), Waist=A(-1.0 - 2.4 * two(1.4), side(.35, 9), side(.4, -5.5)), Neck=A(2.0 + 2.6 * two(1.9), side(.8, -7), side(.9, 4.5)))
                return arm(q, t, drag(.20), drag(.70))

            def feet(l, t):
                u = (t / T - l["phase"]) % 1; x = -l["side"] * .44                          # on the wire
                if u < duty: w = u / duty; return motion.roll(rig, l, (x, 0, -s / 2 + s * w), 16 * ease(w, .72, 1))
                w = (u - duty) / (1 - duty); k = ease(w, .08, .90); o1, p1 = motion.roll(rig, l, (x, 0, -s / 2 + s * (1 - k)), 16 * (1 - ease(w, 0, .35))); return o1 + [l["side"] * .46 * sn(pi * w), .62 * sn(pi * w) ** .8, 0], p1 - 16 * sn(pi * ease(w, .05, .85))
            return bake(rig, "walk", T, np.linspace(0, T, 55), body, feet, True, guard="trunk", groundSpeed=round(s / (duty * T), 3), stridePerCycle=round(s / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
        A_, miss = motion.fit(make, rig, "walk"), 0; return done("walk", A_, miss)

    def guillotine(rig):
        """Arms up: both blades leave the floor, stand over her for a long moment, and come down together.  They stick, and she has to pull twice, bent double, with the crack in her back open to everybody."""
        lift, hit, free, T = 2.85, 3.40, 5.45, 7.6; wh = (1.30, 5.0, 4.55); dh = aim(wh, 1)
        R = [(0, None, None, None, None), (.6, (3.30, -2.70, 5.25), (.10, -.72, -.68), None, None), (1.55, (3.25, -3.10, 8.70), (.14, -.96, .24), (.25, .22, .94), (.8, -.2, -.55)), (2.20, (1.95, -1.20, 12.60), (.03, -.48, .88), (.05, .88, .48), (1, -.25, -.1)), (lift, (1.65, -1.85, 12.55), (-.04, -.66, .75), (0, .75, .66), (1, -.3, 0)),
             (3.04, (1.60, .50, 12.95), (0, .02, 1), (0, 1, 0), (1, 0, 0), "lin"), (3.22, (1.45, 3.90, 10.20), (0, .78, .63), (0, .63, -.78), (1, 0, .2), "lin"), (hit, wh, dh, (0, dh[2], -dh[1]), (.9, -.2, .4), "lin"), (3.55, wh, dh, (0, dh[2], -dh[1]), (.9, -.2, .4)), (5.12, wh, dh, (0, dh[2], -dh[1]), (.9, -.2, .4)),
             (free, (1.60, 3.90, 7.00), (.05, .97, -.24), (0, -.24, -.97), (.9, -.3, .1)), (6.10, (3.55, 2.10, 6.70), (.70, .55, -.46), (.50, -.80, .1), (.8, -.4, .1)), (6.70, (3.80, -1.00, 6.20), (.62, -.50, -.60), (.75, -.1, .65), (.8, -.3, .1)), (T, None, None, None, None)]

        def body(t):
            q = tracks(t, pos=[(0, P0), (.6, (0, -.32, -.20)), (1.55, (0, -.02, .30)), (2.20, (0, -.03, .42)), (lift, (0, -.12, .55)), (3.04, (0, -.08, .05)), (hit, (0, -.95, -1.20), "in"), (3.6, (0, -1.02, -1.20)), (4.35, (0, -.92, -1.10)), (4.62, (0, -.78, -.72), "in"), (4.80, (0, -.92, -.95)), (5.12, (0, -.76, -.62), "in"), (free, (0, -.38, .15), "out"), (6.2, (0, -.22, .10)), (T, P0)],
                       rot=[(0, Z), (.6, (-5, 0, 0)), (1.55, (9, 0, 0)), (2.20, (14, 0, 0)), (lift, (17, 0, 0)), (3.04, (8, 0, 0)), (hit, (-20, 0, 0), "in"), (3.6, (-21, 0, 0)), (4.35, (-19, 0, 0)), (4.62, (-13, 0, 2), "in"), (4.80, (-17, 0, 0)), (5.12, (-11, 0, -2), "in"), (free, (7, 0, 0), "out"), (6.2, (3, 0, 0)), (T, Z)],
                       Waist=[(0, Z), (.6, (-7, 0, 0)), (1.55, (16, 0, 0)), (2.20, (25, 0, 0)), (lift, (30, 0, 0)), (3.04, (14, 0, 0)), (hit, (-46, 0, 0), "in"), (3.6, (-50, 0, 0)), (4.35, (-47, 0, 0)), (4.62, (-38, 4, 3), "in"), (4.80, (-45, 0, 0)), (5.12, (-36, -4, -3), "in"), (free, (0, 0, 0), "out"), (6.2, (5, 0, 0)), (T, Z)],
                       Neck=[(0, Z), (.6, (8, 0, 0)), (1.55, (2, 0, 0)), (2.20, (-16, 0, 0)), (lift, (-28, 0, 0)), (hit, (30, 0, 0)), (3.6, (26, 0, 0)), (4.35, (34, 0, 0)), (4.62, (22, -10, 6)), (4.80, (32, 0, 0)), (5.12, (20, 10, -6)), (free, (-6, 0, 0)), (6.2, (-4, 0, 0)), (T, Z)])
            return arm(q, t, R)
        A_, miss = bake(rig, "guillotine", T, ticks((0, lift, hit, free, T), np.arange(0, .9, .08), np.arange(.9, lift, .055), np.arange(lift, 3.6, .03), np.arange(3.6, 5.1, .07), np.arange(5.1, 6.9, .045), np.arange(6.9, T, .08)), body, step(1, -1.45, 2.90, 3.30, 5.60, 6.25), guard="trunk", windUpEnds=lift, hitTime=hit, hitWindow=[hit - .08, hit + .15], weakSpotOpen=[3.55, 5.3], events=[dict(t=0.0, name="WindUp"), dict(t=.95, name="BladesLeaveFloor"), dict(t=lift, name="Swing"), dict(t=3.30, name="FootDown", part="RightFoot"), dict(t=hit, name="Slam"), dict(t=3.55, name="WeakSpotOpen"), dict(t=4.62, name="Tug"), dict(t=5.12, name="Tug"), dict(t=5.3, name="WeakSpotClosing"), dict(t=free, name="BladesFree"), dict(t=T, name="Recovered")])
        return motion.mark_hit(rig, done("guillotine", A_, miss), hit, ["RightHand", "LeftHand"])

    def catch(rig):
        """And catch: she opens her arms as wide as they go, waits for somebody to let go of the other bar, and closes them.  Then she holds what she thinks she has caught."""
        lift, hit, end, T = 2.70, 3.38, 3.68, 7.6
        R = [(0, None, None, None, None), (.7, (3.50, -2.35, 5.75), (.22, -.73, -.64), None, None), (1.75, (5.00, -1.90, 8.60), (.90, -.42, .02), (.34, .70, -.62), (0, -.5, -.85)), (lift, (4.75, -2.50, 9.30), (.84, -.53, .12), (.42, .62, -.66), (0, -.4, -.9)),
             (3.02, (4.90, 1.60, 7.10), (.80, .59, -.10), (-.59, .80, 0), (.6, -.3, -.6), "in"), (hit, (2.60, 5.00, 5.00), (-.22, .97, -.10), (-.97, -.22, 0), (.9, -.3, .1), "lin"), (end, (.75, 5.10, 4.55), (-.86, .50, -.06), (-.50, -.86, 0), (.9, -.2, .3), "out"), (4.0, (.55, 4.70, 4.60), (-.93, .36, -.05), (-.36, -.93, 0), (.9, -.2, .3)), (4.9, (.60, 4.20, 5.00), (-.92, .38, .02), (-.38, -.92, 0), (.9, -.2, .3)),
             (5.35, (2.40, 4.70, 5.40), (-.10, .99, -.06), (-.99, -.10, 0), (.9, -.2, .1)), (5.90, (4.60, 1.90, 6.20), (.82, .54, -.20), (.50, -.80, .2), (.7, -.4, .1)), (6.70, (4.05, -1.20, 6.20), (.62, -.50, -.60), (.75, -.1, .65), (.8, -.3, .1)), (T, None, None, None, None)]

        def body(t):
            q = tracks(t, pos=[(0, P0), (.7, (0, -.26, -.12)), (1.75, (0, -.05, .36)), (lift, (0, -.12, .52)), (hit, (0, -.42, -.85), "in"), (end, (0, -.48, -.95)), (4.9, (0, -.36, -.62)), (5.9, (0, -.22, 0)), (T, P0)], rot=[(0, Z), (.7, (-4, 0, 0)), (1.75, (8, 0, 0)), (lift, (11, 0, 0)), (hit, (-9, 0, 0), "in"), (end, (-11, 0, 0)), (4.9, (-6, 0, 0)), (5.9, (1, 0, 0)), (T, Z)],
                       Waist=[(0, Z), (.7, (-6, 0, 0)), (1.75, (14, 0, 0)), (lift, (20, 0, 0)), (hit, (-14, 0, 0), "in"), (end, (-19, 0, 0)), (4.0, (-14, 4, 3)), (4.9, (-9, -4, -3)), (5.9, (3, 0, 0)), (T, Z)], Neck=[(0, Z), (.7, (6, 0, 0)), (1.75, (-10, 0, 0)), (lift, (-18, 0, 0)), (hit, (12, 0, 0)), (end, (10, 0, 0)), (4.1, (-10, 16, 20)), (4.9, (-12, 18, 22)), (5.9, (0, 0, 0)), (T, Z)])
            return arm(q, t, R, late(R, .04, -1.15, 3.2, 5.5))
        A_, miss = bake(rig, "catch", T, ticks((0, lift, hit, end, T), np.arange(0, .7, .08), np.arange(.7, lift, .06), np.arange(lift, 4.0, .03), np.arange(4.0, 4.9, .08), np.arange(4.9, 6.9, .045), np.arange(6.9, T, .08)), body, step(-1, -1.0, 2.75, 3.20, 5.45, 6.05), guard="trunk", windUpEnds=lift, hitTime=hit, hitWindow=[3.05, end], events=[dict(t=0.0, name="WindUp"), dict(t=lift, name="Swing"), dict(t=3.20, name="FootDown", part="LeftFoot"), dict(t=end, name="BladesCross"), dict(t=4.9, name="LetGo"), dict(t=T, name="Recovered")])
        return motion.mark_hit(rig, done("catch", A_, miss), hit, ["RightHand", "LeftHand"], path=True)

    def stagger(rig):
        """She fights for her balance as if there were sixty feet of air under her, and then simply hangs, from the hips, as she did up there."""
        T, a, b = 5.8, 1.85, 3.75; hang = ((1.95, 4.15, 2.95), (.34, .85, -.40), (.92, -.36, .1), (.9, -.2, .4))
        R = [(0, None, None, None, None), (.20, (4.10, .30, 7.90), (.86, .20, -.20), (.30, -.60, .70), (.4, -.6, -.5)), (.55, (5.00, -.60, 9.30), (.92, -.18, .34), (.2, .95, 0), (0, -.5, -.8)), (.95, (5.05, -.10, 8.60), (.97, .05, .10), (0, .95, .1), (0, -.5, -.8)), (1.40, (3.80, 2.60, 6.60), (.66, .62, -.42), (.60, -.70, 0), (.8, -.3, 0)), (a, *hang), (2.2, (1.95, 4.15, 3.10), *hang[1:]), (b, *hang),
             (4.45, (3.10, 3.00, 4.80), (.62, .55, -.56), (.70, -.50, .2), (.9, -.3, .2)), (5.15, (3.75, -.80, 5.90), (.58, -.52, -.62), (.75, -.1, .65), (.8, -.3, .1)), (T, None, None, None, None)]
        L = [(r[0], *((r[1][0] - .3, r[1][1] + .35, r[1][2] - 1.5 * bump(r[0], .3, 1.2)),), *r[2:]) if 0 < i < 4 else r for i, r in enumerate(R)]

        def body(t):
            sway = float(ease(t, a, a + .3) * (1 - ease(t, b - .3, b))); q = tracks(t, pos=[(0, P0), (.20, (0, -.08, .30)), (.55, (.22, -.36, .72)), (.95, (-.28, -.28, .55)), (1.40, (.05, -.42, .20)), (a, (0, -.80, .05)), (b, (0, -.80, .05)), (4.7, (0, -.32, .10)), (T, P0)], rot=[(0, Z), (.20, (11, -6, 2)), (.55, (8, 6, -8)), (.95, (2, -5, 8)), (1.40, (-5, 0, -3)), (a, (-17, 0, 0)), (b, (-17, 0, 0)), (4.7, (-3, 0, 0)), (T, Z)],
                       Waist=[(0, Z), (.22, (24, -8, 0)), (.55, (12, 10, -9)), (.95, (6, -8, 12)), (1.40, (-18, 0, -5)), (a, (-52, 0, 0), "in"), (2.10, (-43, 0, 0)), (2.45, (-50, 0, 0)), (b, (-48, 0, 0)), (4.7, (-8, 0, 0)), (T, Z)], Neck=[(0, Z), (.15, (-18, 0, 0)), (.50, (18, 6, -8)), (.95, (6, -8, 10)), (1.40, (-8, 0, 0)), (a, (-30, 0, 0)), (2.1, (-42, 0, 0)), (b, (-38, 0, 0)), (4.7, (10, 0, 0)), (T, Z)])
            q["Waist"] = q["Waist"] + A(0, 3.0 * sn(t * 2.3), 2.0 * sn(t * 2.3 + .5)) * sway; q["Neck"] = q["Neck"] + A(0, 6 * sn(t * 2.3 - .7), 5 * sn(t * 2.3 - .5)) * sway; return arm(q, t, R, L)
        A_, miss = bake(rig, "stagger", T, ticks((0, a, b, T), np.arange(0, 2.2, .05), np.arange(2.2, b, .10), np.arange(b, T, .06)), body, step(1, 1.05, .20, .55, 4.05, 4.65), guard="trunk", weakSpotOpen=[a, b], events=[dict(t=0.0, name="Hit"), dict(t=.55, name="FootDown", part="RightFoot"), dict(t=a, name="WeakSpotOpen"), dict(t=b, name="WeakSpotClosing"), dict(t=T, name="Recovered")])
        return done("stagger", A_, miss)

    def death(rig):
        """She holds up her arms one last time.  Nobody comes; her knees go, and she falls after them, still reaching."""
        T, give, kneel_, fall, down_ = 7.2, 2.75, 3.55, 3.75, 4.65; J = np.array(rig.j["Root"]["pos"], float); j = lambda l, k: np.array(rig.j[l[k]]["pos"], float); mean = lambda f: np.mean([f(l) for l in rig.legs], 0); kn, heel = -4.0, 62.0
        hip = mean(lambda l: j(l, "up")); a = float(mean(lambda l: np.linalg.norm((j(l, "low") - j(l, "up"))[1:]))); b = float(mean(lambda l: np.linalg.norm((j(l, "foot") - j(l, "low"))[1:]))); rk = .46; ank = mean(lambda l: j(l, "foot") + motion.roll(rig, l, np.zeros(3), heel)[0]); knee = np.array([0, rk, ank[2] - np.sqrt(max(b * b - (ank[1] - rk) ** 2, .1))])
        top = motion.trunk(rig); up_ = [q for q in top if q in motion._under(rig, "Waist")]; lo_ = [q for q in top if q not in up_]; wa = -13.0; hull = bool(getattr(rig, "hull", None)); flat = motion._tilt(rig, lo_, up_, {"Waist": (wa, 0, 0)}, -100, -20) if hull else -60.0; rest = -motion._low(rig, rig.solve({"Waist": (wa, 0, 0)}, ((0, 0, 0), (flat, 0, 0))), top) if hull else 1.0
        at = lambda x: J + euler((x, 0, 0)) @ (hip - J); kneel = knee + np.array([0, a * .98, a * .14]) - at(kn); d = at(flat)[1] + rest - knee[1]; prone = np.array([0, rest, knee[2] - np.sqrt(max(a * a * .98 - d * d, .1)) - at(flat)[2]]); th = lambda t: float(key(t, [(fall, 0), (down_, 1, "in")])[0])
        up1 = ((1.75, .20, 13.45), (.10, .22, .97), (-.96, .1, .1), (1, -.2, 0)); up2 = ((1.60, .30, 13.65), (.05, .30, .95), (-.96, .1, .1), (1, -.2, 0)); lie = (("S", .45, 4.55, .80), (.10, .985, -.085), (.98, -.10, .12), (.9, -.1, .5))
        R = [(0, None, None, None, None), (.35, (3.70, -1.30, 6.60), (.50, -.70, -.45), None, None), (1.25, (3.90, 1.90, 9.00), (.62, .60, .50), (-.5, .2, .8), (.7, -.4, -.5)), (2.05, *up1), (give, *up2), (kneel_, (2.10, 2.60, 7.60), (.25, .60, .74), (-.9, .2, .1), (1, -.2, 0), "in"), (fall, ("S", .60, 3.70, 5.20), (.20, .85, .30), (.3, -.3, .9), (1, -.2, 0)), (down_, *lie, "in"), (T, *lie)]

        def low_head(x): return motion._low(rig, rig.solve({"Waist": (wa, 0, 0), "Neck": (x, 30, 12)}, ((0, prone[1], prone[2]), (flat, 0, 0))), ["Head"])
        nx = next((float(x) for x in np.arange(-30, 58, 1.5) if low_head(x) > .02), 55.0) if hull else 20.0                     # her cheek on the floor
        if hull: print('   note: death: neck %.1f, head at %.2f' % (nx, low_head(nx)))

        def body(t):
            u = th(t); q = tracks(t, pos=[(0, P0), (.35, (0, -.10, .40)), (.9, (0, -.40, .30)), (2.05, (0, -.02, .05)), (give, (0, 0, 0)), (kneel_, kneel, "in"), (fall, kneel)], rot=[(0, Z), (.35, (9, -5, 3)), (.9, (-4, 4, -2)), (2.05, (7, 0, 0)), (give, (8, 0, 0)), (kneel_, (kn, 0, 0), "in"), (fall, (kn - 3, 0, 0))], Waist=[(0, Z), (.35, (18, -8, 0)), (.9, (-14, 6, 0)), (2.05, (20, 0, 0)), (give, (24, 0, 0)), (kneel_, (-6, 0, 0), "in"), (fall, (-14, 0, 0)), (down_, (wa, 0, 0)), (T, (wa, 0, 0))], Neck=[(0, Z), (.35, (-16, 0, 0)), (.9, (-14, 0, 6)), (2.05, (18, 0, 0)), (give, (22, 6, 6)), (kneel_, (-24, 0, 0), "in"), (fall, (-20, 0, 0)), (4.3, (6, 0, 0)), (down_, (min(nx + 4, 58), 24, 9), "in"), (5.05, (nx, 30, 12)), (T, (nx, 30, 12))])
            if u > 0: w = u * pi / 2; q["pos"] = A(0, prone[1] + (kneel[1] - prone[1]) * cs(w), kneel[2] + (prone[2] - kneel[2]) * sn(w)); q["rot"] = A(kn - 3 + (flat - kn + 3) * u, 0, 0)
            return arm(q, t, R, late(R, .06))
        feet = lambda l, t: motion.roll(rig, l, np.zeros(3), heel * float(key(t, [(give, 0), (kneel_, 1, "in")])[0]))
        A_, miss = bake(rig, "death", T, ticks((0, give, kneel_, fall, down_, T), np.arange(0, give, .07), np.arange(give, 5.1, .04), np.arange(5.1, T, .2)), body, feet, guard="trunk", down=lambda t: float(ease(t, 4.3, down_)), holds=True, legsGiveWay=give, events=[dict(t=2.05, name="Reaches"), dict(t=give, name="LegsGiveWay"), dict(t=kneel_, name="KneesDown"), dict(t=down_, name="BodyDown"), dict(t=5.4, name="FadeGlow"), dict(t=T, name="End")])
        return done("death", A_, miss)
    return dict(walk=walk, slam=None, sweep=None, guillotine=guillotine, catch=catch, stagger=stagger, death=death)
