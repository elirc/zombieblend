"""Clips of Old Two-Step.  Roblox axes: -z forward, +y up, +x its right.  The club is the right front paw, so every blow is planned as a path for that foot."""
import numpy as np
import motion
from motion import curve as key, ease, bump, bake, mark_hit, _step
from rig import euler, about, mat, to_euler

V = lambda *a: np.array(a, float)
HIND = ("LeftHind", "RightHind")


class Body:
    """Trunk channels as keyframes, given as pitch of the trunk and the place of the hips, which stay over the hind feet."""
    def __init__(self, rig, pitch, hips, yaw=0, roll=0, spine=0, neck=0, head=0, jaw=-8, spine_y=0):
        self.rig, self.k = rig, dict(pitch=pitch, hips=hips, yaw=yaw, roll=roll, spine=spine, neck=neck, head=head, jaw=jaw, spine_y=spine_y); p = lambda j: V(*rig.j[j]["pos"]); self.R, self.S, self.H = p("Root"), p("Spine"), (p("LeftHindUpper") + p("RightHindUpper")) / 2

    def ch(self, n, t):
        k = self.k[n]; return key(t, k) if isinstance(k, list) else V(k, 0, 0) if np.isscalar(k) else V(*k)

    def rots(self, t):
        a = self.ch("pitch", t)[0]; return V(a, self.ch("yaw", t)[0], self.ch("roll", t)[0]), V(self.ch("spine", t)[0], self.ch("spine_y", t)[0], 0)

    def pos(self, t):
        """hips: offset of the hip joints from rest, in studs."""
        r, s = self.rots(t); return self.H + self.ch("hips", t) - (self.R + euler(r) @ (self.S - self.R + euler(s) @ (self.H - self.S)))

    def __call__(self, t):
        r, s = self.rots(t); return dict(pos=self.pos(t), rot=r, Spine=s, Neck=self.ch("neck", t), Head=self.ch("head", t), Jaw=self.ch("jaw", t))

    def chest(self, t): r, _ = self.rots(t); return mat(np.eye(3), self.pos(t)) @ about(euler(r), self.R)


def paws(rig, body, front, hind=None):
    """feet() for clips in which the bear stands up.  front: {side: (air keys 0..1, ground offset keys, keys in the chest's own space, pitch keys)}: 0 stands on the floor, 1 is carried by the chest.  hind(name, t) -> offset, pitch"""
    def feet(l, t):
        n = l["name"]
        if n in HIND: return hind(n, t) if hind else (V(0, 0, 0), 0)
        air, gnd, loc, pit = front[n]; a = float(key(t, air)[0]); A = V(*rig.j[l["foot"]]["pos"]); g = A + key(t, gnd); M = body.chest(t); w = (M @ np.append(key(t, loc), 1))[:3]; p = key(t, pit); off = g * (1 - a) + w * a - A; off[1] = max(off[1], 0); return off, float(p[0]), float(p[1])
    return feet


def stepper(steps):
    """Little steps on the spot for the hind feet: {leg: [(from, to, (dx, height, dz)) ...]}"""
    def hind(n, t):
        o = V(0, 0, 0); x = 0.0
        for a, b, d in steps.get(n, ()): w = b - a; k = ease(t, a + .18 * w, b - .18 * w); o = o + V(d[0] * k, d[1] * np.sin(np.pi * np.clip((t - a) / w, 0, 1)) ** .7, d[2] * k)
        return o, x
    return hind


def walk(rig):
    """A limp with a beat to it: the club is heaved forward low over the ground and comes down hard, the whole bear sinks on to it and pushes itself up again."""
    T, duty = 2.9, {"LeftFront": .66, "RightFront": .74, "LeftHind": .68, "RightHind": .68}; L = motion.scale(rig); ph = {"LeftHind": 0.0, "LeftFront": .20, "RightHind": .48, "RightFront": .70}
    for l in rig.legs: l["phase"] = ph[l["name"]]

    def make(sink, reach):
        sp = 1.75 * reach

        def body(t):
            u = t / T; a = 2 * np.pi * u; thud = lambda at, w=.10: np.exp(-((((u - at + .5) % 1) - .5) / w) ** 2); club = thud(.76, .09); heave = thud(.56, .12); y = -(.12 * L + sink) - .16 * L * club + .12 * L * heave - .04 * L * np.cos(4 * np.pi * (u - .1))
            return dict(pos=(.16 * L * np.sin(a - .4) - .10 * L * heave + .06 * L * club, y, 0), rot=(2.0 * heave - 3.2 * club + .8 * np.sin(2 * a), 3.0 * np.cos(a - .3), 3.4 * heave - 3.6 * club - 1.5 * np.sin(a)), Spine=(-1.5 * heave + 2 * club, -5 * np.cos(a - .3), 3.5 * np.sin(a + .3)),
                        Neck=(-5 + 11 * heave - 10 * club, 5 * np.sin(a), -4 * club), Head=(2 + 5 * heave - 5 * thud(.82), 4 * np.sin(a - .5), 3 * np.sin(a)), Jaw=(-9 - 9 * thud(.84, .12), 0, 0))

        def feet(l, t):
            n = l["name"]; sw = sp * duty[n] * T; o, p = _step(rig, l, t, T, sw, duty[n], (.50 if n == "RightFront" else .46) * L, 5 if n == "RightFront" else 13, (-.34 if n == "LeftFront" else -.12 if "Front" in n else .26) * L)[:2]; return o, p
        return bake(rig, "walk", T, np.linspace(0, T, 49), body, feet, True, groundSpeed=round(sp, 3), stridePerCycle=round(sp * T, 3), events=[dict(t=round(ph[l["name"]] * T, 3), name="ClubDown" if l["name"] == "RightFront" else "PawDown", part=l["part"]) for l in rig.legs])
    return motion.fit(make, rig, "walk")


def two_step(rig):
    """Stands up on its hind legs, sways through the two steps it was taught, club high, and lets itself drop."""
    up, hit, T = 3.55, 4.0, 6.4
    b = Body(rig, pitch=[(0, 0), (.45, -4), (1.5, 58), (2.0, 63), (3.2, 62), (up, 68), (hit, -5, "in"), (hit + .18, -2), (4.7, 0), (5.1, 4), (5.6, 1), (T, 0)],
             hips=[(0, (0, -.25, 0)), (.45, (0, -.9, .25)), (1.5, (0, -.45, .15)), (1.95, (.55, -.62, .1)), (2.25, (.55, -.42, .1)), (2.75, (-.55, -.62, .1)), (3.05, (-.5, -.42, .1)), (up, (0, -.30, .25)), (hit, (0, -.95, -.55), "in"), (hit + .2, (0, -1.1, -.5)), (4.7, (0, -.55, -.35)), (5.1, (0, -.15, -.2)), (T, (0, -.25, 0))],
             yaw=[(0, 0), (1.5, 0), (2.0, -9), (2.75, 9), (up, -4), (hit, 0), (T, 0)], roll=[(0, 0), (1.5, 0), (1.95, -8), (2.25, -6), (2.75, 8), (3.05, 6), (up, 0), (hit, 0), (T, 0)],
             spine=[(0, 0), (.45, 6), (1.5, -8), (up, -14), (hit, 8, "in"), (5.0, 5), (T, 0)],
             neck=[(0, -5), (.45, -12), (1.5, -36), (2.0, (-34, 0, 10)), (2.75, (-34, 0, -10)), (up, -18), (hit, 4, "in"), (hit + .25, -8), (5.0, -4), (T, -5)], head=[(0, 2), (1.5, -20), (up, -4), (hit, -4, "in"), (T, 2)], jaw=[(0, -9), (1.6, -8), (3.0, -14), (up, -38), (hit, -20), (hit + .3, -34), (5.0, -10), (T, -9)])
    up_l = lambda n: V(*rig.j[n]["pos"])
    R0, L0 = up_l("RightFrontPaw"), up_l("LeftFrontPaw"); Rs = up_l("RightFrontUpper")
    front = {"RightFront": ([(0, 0), (.55, 0), (1.35, 1), (up + .05, 1), (hit, 0, "in"), (T, 0)], [(0, (0, 0, 0)), (.55, (0, 0, 0)), (1.35, (0, 1.5, -1.0)), (up, (0, 6, -2.0)), (hit, (-.35, 0, -1.5), "in"), (4.75, (-.35, 0, -1.5)), (5.15, (-.2, .55, -.8)), (5.55, (0, 0, 0), "in"), (T, (0, 0, 0))],
                            [(0, R0), (1.35, R0 + V(.2, .4, -.9)), (2.0, Rs + V(1.5, -.8, -2.9)), (2.75, Rs + V(2.0, .5, -2.8)), (up, Rs + V(1.7, 1.7, -2.5)), (hit, Rs + V(.6, -1.2, -3.2), "in")], [(0, 0), (.55, 0), (1.35, 34), (2.0, (112, -14, 0)), (2.75, (128, -20, 0)), (up, (134, -14, 0)), (hit - .12, 40, "in"), (hit, 0), (4.75, 0), (5.15, -8), (5.55, 0), (T, 0)]),
             "LeftFront": ([(0, 0), (.6, 0), (1.35, 1), (up + .05, 1), (hit + .04, 0, "in"), (T, 0)], [(0, (0, 0, 0)), (.6, (0, 0, 0)), (1.35, (0, 1.5, -1)), (up, (0, 5, -1)), (hit + .04, (0, 0, -.6), "in"), (4.4, (0, 0, -.6)), (4.65, (0, .5, -.3)), (4.9, (0, 0, 0)), (T, (0, 0, 0))],
                           [(0, L0), (1.35, L0 + V(0, .3, -.8)), (2.0, L0 + V(.35, .9, -1.6)), (2.75, L0 + V(0, 1.1, -1.9)), (up, L0 + V(-.2, 2.2, -2.6)), (hit, L0 + V(0, .8, -1.8), "in")], [(0, 0), (.6, 0), (1.35, 0), (2.0, -34), (2.75, -28), (up, -4), (hit + .04, 0, "in"), (T, 0)])}
    hind = stepper({"LeftHind": [(1.6, 2.0, (0, .55, 0))], "RightHind": [(2.35, 2.75, (0, .55, 0))]})
    A, miss = bake(rig, "slam", T, motion.grid(T, (up, hit + .2), (.45, 1.5), hit, n=46), b, paws(rig, b, front, hind), windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .06, 3), round(hit + .14, 3)],
                   weakSpotOpen=[1.3, 3.7], events=[dict(t=.5, name="StandsUp"), dict(t=2.0, name="StepLeft"), dict(t=2.75, name="StepRight"), dict(t=up, name="Drops"), dict(t=hit, name="ClubDown"), dict(t=T, name="Recovered")])
    if miss > .02: print("   note: two_step: a leg is %.2f studs short" % miss)
    return mark_hit(rig, A, hit, ["RightFrontPaw"])


def swat(rig):
    """Half up on its hind legs, the club drawn far out to its right, then one wide turn of the whole body that takes it low across the front."""
    up, hit, end, T = 1.75, 2.10, 2.45, 4.6
    b = Body(rig, pitch=[(0, 0), (.4, -3), (1.3, 30), (up, 34), (hit, 27), (end, 26), (3.0, 22), (3.8, 0, "in"), (T, 0)], hips=[(0, (0, -.25, 0)), (.4, (0, -.7, .2)), (1.3, (-.3, -.95, .3)), (up, (-.35, -1.0, .35)), (end, (.4, -1.0, 0)), (3.1, (.3, -.9, 0)), (3.8, (0, -.6, 0)), (T, (0, -.25, 0))],
             yaw=[(0, 0), (.5, 4), (1.3, -32), (up, -39), (end, 46, "in"), (2.9, 42), (3.8, 0), (T, 0)], roll=[(0, 0), (1.3, 7), (up, 8), (hit, -5), (end, -10), (3.1, -7), (3.8, 0), (T, 0)], spine=[(0, 0), (1.3, 3), (T, 0)], spine_y=[(0, 0), (1.3, 19), (up, 22), (end, -23, "in"), (2.9, -21), (3.8, 0), (T, 0)],
             neck=[(0, -5), (1.3, (-8, 22, 0)), (up, (-6, 26, 0)), (hit, (8, 20, 0)), (end, (12, 26, 8)), (3.0, (10, 24, 6)), (3.7, -4), (T, -5)], head=[(0, 2), (1.3, (-10, 10, 0)), (hit, (-4, 14, 0)), (end, (-6, 16, 0)), (3.7, 2), (T, 2)], jaw=[(0, -9), (1.2, -12), (up, -34), (end, -20), (3.1, -30), (T, -9)])
    P = lambda n: V(*rig.j[n]["pos"]); R0, L0, Rs = P("RightFrontPaw"), P("LeftFrontPaw"), P("RightFrontUpper")
    front = {"RightFront": ([(0, 0), (.45, 0), (1.1, 1), (3.25, 1), (3.8, 0, "in"), (T, 0)], [(0, (0, 0, 0)), (3.2, (0, 2, -1)), (3.8, (0, 0, 0), "in"), (T, (0, 0, 0))],
                            [(0, R0), (.6, R0 + V(.3, .5, 0)), (1.25, Rs + V(3.0, -1.9, .2)), (up, Rs + V(3.1, -1.7, .7)), (hit, Rs + V(2.4, -2.6, -1.0)), (end, Rs + V(1.6, -3.0, -1.5)), (2.9, Rs + V(1.4, -2.9, -1.4)), (3.3, R0 + V(.3, .4, -.8)), (3.8, R0)], [(0, 0), (.6, 10), (1.25, (18, -40, 0)), (up, (20, -48, 0)), (hit, (30, 0, 0)), (end, (30, 50, 0)), (2.9, (28, 46, 0)), (3.4, (14, 0, 0)), (3.8, 0), (T, 0)]),
             "LeftFront": ([(0, 0), (.5, 0), (1.15, 1), (3.1, 1), (3.7, 0), (T, 0)], [(0, (0, 0, 0)), (.5, (0, 0, 0)), (.9, (0, 1.3, -.3)), (3.1, (0, 1.5, -.6)), (3.66, (0, .5, 0)), (3.86, (0, 0, 0), "in"), (T, (0, 0, 0))], [(0, L0), (1.2, L0 + V(-.2, .8, -1.2)), (up, L0 + V(-.2, 1.0, -1.3)), (end, L0 + V(-.9, 1.3, .3)), (3.0, L0 + V(-.6, 1.0, -.3)), (3.86, L0)], [(0, 0), (1.2, -20), (up, -24), (end, -30), (3.4, 0), (T, 0)])}
    hind = stepper({"LeftHind": [(.75, 1.15, (-.35, .45, .1)), (3.0, 3.4, (.35, .4, -.1))]})
    A, miss = bake(rig, "sweep", T, motion.grid(T, (up, end + .1), (3.3, 3.9), hit, n=36), b, paws(rig, b, front, hind), windUpEnds=up, hitTime=hit, hitWindow=[round(up + .10, 3), round(end, 3)], events=[dict(t=.45, name="LiftsClub"), dict(t=up, name="Swing"), dict(t=hit, name="Hit"), dict(t=3.8, name="ClubDown"), dict(t=T, name="Recovered")])
    if miss > .02: print("   note: swat: a leg is %.2f studs short" % miss)
    return mark_hit(rig, A, hit, ["RightFrontPaw"], path=True)


def stagger(rig):
    """Knocked half upright: it totters backwards on its hind legs with the breast wide open, then falls back on to its paws."""
    T = 4.4; o0, o1 = .75, 3.0
    b = Body(rig, pitch=[(0, 0), (.25, 14), (.8, 46), (1.3, 55), (1.8, 47), (2.4, 53), (2.95, 46), (3.45, -4, "in"), (3.7, 0), (T, 0)], hips=[(0, (0, -.25, 0)), (.25, (0, -.5, .5)), (.8, (0, -.8, .55)), (1.3, (.45, -.7, .6)), (1.8, (-.45, -.85, .7)), (2.4, (.4, -.75, .6)), (2.95, (0, -.75, .4)), (3.45, (0, -.8, 0), "in"), (T, (0, -.25, 0))],
             yaw=[(0, 0), (.8, 8), (1.3, -10), (1.8, 10), (2.4, -8), (3.45, 0), (T, 0)], roll=[(0, 0), (.3, 6), (1.3, -9), (1.8, 9), (2.4, -7), (3.45, 0), (T, 0)], spine=[(0, 0), (.8, 10), (1.8, 4), (2.4, 9), (3.45, 4), (T, 0)],
             neck=[(0, -5), (.22, 24), (.8, (6, 16, 10)), (1.3, (-4, -18, -10)), (1.8, (4, 18, 10)), (2.4, (-6, -14, -8)), (3.0, -20), (3.45, -10), (T, -5)], head=[(0, 2), (.22, 20), (.8, 6), (1.8, -6), (3.0, -12), (T, 2)], jaw=[(0, -9), (.2, -40), (.8, -24), (1.4, -34), (2.2, -18), (3.0, -30), (3.5, -10), (T, -9)])
    P = lambda n: V(*rig.j[n]["pos"]); R0, L0 = P("RightFrontPaw"), P("LeftFrontPaw")
    front = {"RightFront": ([(0, 0), (.15, 0), (.6, 1), (2.95, 1), (3.45, 0, "in"), (T, 0)], [(0, (0, 0, 0)), (.6, (.6, 1, 0)), (2.9, (.6, 2, 0)), (3.45, (0, 0, 0), "in"), (T, (0, 0, 0))], [(0, R0), (.8, R0 + V(1.3, .7, -.3)), (1.3, R0 + V(1.5, .3, -.7)), (1.8, R0 + V(1.2, .9, -.2)), (2.4, R0 + V(1.5, .4, -.6)), (3.0, R0 + V(.8, .3, -.4)), (3.45, R0)], [(0, 0), (.8, (30, -14, 0)), (1.3, (22, -20, 0)), (1.8, (36, -12, 0)), (2.4, (24, -20, 0)), (3.1, (14, 0, 0)), (3.45, 0), (T, 0)]),
             "LeftFront": ([(0, 0), (.15, 0), (.6, 1), (2.95, 1), (3.52, 0, "in"), (T, 0)], [(0, (0, 0, 0)), (.6, (-.6, 1, 0)), (2.9, (-.6, 2, 0)), (3.52, (0, 0, 0), "in"), (T, (0, 0, 0))], [(0, L0), (.8, L0 + V(-1.4, 1.6, -.6)), (1.3, L0 + V(-1.0, .9, -1.3)), (1.8, L0 + V(-1.5, 1.7, -.5)), (2.4, L0 + V(-1.0, .9, -1.2)), (3.0, L0 + V(-.6, .8, -.8)), (3.5, L0)], [(0, 0), (.8, -20), (1.3, 20), (1.8, -20), (2.4, 20), (3.1, 0), (T, 0)])}
    hind = stepper({"RightHind": [(.35, .70, (0, .5, .75)), (1.45, 1.75, (0, .35, 0)), (3.55, 3.95, (0, .4, -.75))], "LeftHind": [(.85, 1.2, (0, .5, .75)), (2.0, 2.3, (0, .35, 0)), (3.95, 4.3, (0, .4, -.75))]})
    A, miss = bake(rig, "stagger", T, motion.grid(T, (0, .8), (2.95, 3.5), n=40), b, paws(rig, b, front, hind), weakSpotOpen=[o0, o1], events=[dict(t=0.0, name="Hit"), dict(t=o0, name="WeakSpotOpen"), dict(t=o1, name="WeakSpotClosed"), dict(t=3.45, name="PawsDown"), dict(t=T, name="Recovered")])
    if miss > .02: print("   note: stagger: a leg is %.2f studs short" % miss)
    return A


def last_bow(rig):
    """The end of the act: it sinks into a bow, holds it, then the haunches give way and it rolls over on to its left side, away from the club."""
    give, down_, T = 2.35, 3.15, 5.0; L = motion.scale(rig); g = lambda t: float(key(t, [(give, 0), (down_, 1, "in")])[0])
    b = Body(rig, pitch=[(0, 0), (.4, 8), (1.35, -15), (1.6, -13), (2.3, -14), (down_, -3, "in"), (3.5, 0), (T, 0)], hips=[(0, (0, -.25, 0)), (.4, (0, -.5, .2)), (1.35, (0, -.15, .15)), (2.3, (0, -.2, .15)), (down_, (0, -.3, .1)), (T, (0, -.3, .1))], yaw=[(0, 0), (.4, 5), (1.35, 0), (T, 0)],
             roll=[(0, 0), (.4, -3), (1.35, 2), (2.3, 3), (down_, 9, "in"), (3.45, 13), (3.7, 12), (T, 12)], spine=[(0, 0), (1.35, 5), (2.3, 6), (down_, 2), (T, 2)],
             neck=[(0, -5), (.4, 20), (1.35, (-14, 12, 0)), (1.7, (-11, 12, 0)), (2.3, (-14, 14, 0)), (down_, (-20, 14, 0)), (3.5, (-24, 16, 4)), (T, (-24, 16, 4))], head=[(0, 2), (.4, 18), (1.35, -14), (2.3, -10), (down_, (4, 6, 14)), (3.5, (4, 8, 26)), (T, (4, 8, 26))], jaw=[(0, -9), (.35, -38), (1.3, -8), (3.2, -22), (T, -15)])
    slip = {"LeftFront": (-.55, 0, -.5), "RightFront": (.35, 0, -.35), "LeftHind": (-.45, 0, .45), "RightHind": (.6, 0, .35)}; turn = dict(LeftFront=34, RightFront=0, LeftHind=38, RightHind=30)

    def feet(l, t):
        n, u = l["name"], g(t); s = l["side"]; k = turn[n] * u * s
        if n == "RightFront": e = ease(t, down_ - .1, down_ + .5); return V(*slip[n]) * u, -9 * e, 0
        return V(*slip[n]) * u, 0, -.4 * k, -k if "Front" in n else k
    A, _ = bake(rig, "death", T, motion.grid(T, (.4, 1.4), (give, down_ + .4), n=40), b, feet, down=g, holds=True, legsGiveWay=give, events=[dict(t=0.0, name="Hit"), dict(t=1.35, name="Bow"), dict(t=give, name="HaunchesGiveWay"), dict(t=down_, name="BodyDown"), dict(t=3.6, name="FadeGlow"), dict(t=T, name="End")])
    return motion._within(rig, A, 0)[0]
