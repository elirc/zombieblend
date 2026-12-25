"""Clips of Drifthorn.  Roblox axes: -z forward, +y up, +x its right.  The sheet of ice is a seesaw on the hump: its angle is planned in the world, and while it lies on the floor it is worked out from where the hump is."""
import numpy as np
import motion
from motion import curve as key, ease, bump, bake, mark_hit, _step
from rig import euler, about, mat, to_euler

V = lambda *a: np.array(a, float)
K = lambda t, k: float(key(t, k)[0])
TILT = 8.0


class Body:
    """Trunk channels as keyframes, given as pitch of the trunk and the place of the hips, which stay over the hind feet."""
    def __init__(self, rig, pitch, hips, yaw=0, roll=0, spine=0, neck=0, head=0, jaw=-3, spine_y=0):
        self.rig, self.k = rig, dict(pitch=pitch, hips=hips, yaw=yaw, roll=roll, spine=spine, neck=neck, head=head, jaw=jaw, spine_y=spine_y); p = lambda j: V(*rig.j[j]["pos"]); self.R, self.S, self.H = p("Root"), p("Spine"), (p("LeftHindUpper") + p("RightHindUpper")) / 2

    def ch(self, n, t): k = self.k[n]; return key(t, k) if isinstance(k, list) else V(k, 0, 0) if np.isscalar(k) else V(*k)

    def rots(self, t): return V(self.ch("pitch", t)[0], self.ch("yaw", t)[0], self.ch("roll", t)[0]), V(self.ch("spine", t)[0], self.ch("spine_y", t)[0], 0)

    def pos(self, t): r, s = self.rots(t); return self.H + self.ch("hips", t) - (self.R + euler(r) @ (self.S - self.R + euler(s) @ (self.H - self.S)))

    def __call__(self, t): r, s = self.rots(t); return dict(pos=self.pos(t), rot=r, Spine=s, Neck=self.ch("neck", t), Head=self.ch("head", t), Jaw=self.ch("jaw", t))


def slab_low(rig, pos, rot, x, z=0.0):
    H = rig.hull["Slab"]; p = V(*rig.j["Slab"]["pos"]); M = mat(np.eye(3), pos) @ about(euler(rot), rig.j["Root"]["pos"]) @ about(euler((x, 0, z)), p); return float((H @ M[1, :3]).min() + M[1, 3])


def slab_down(rig, pos, rot, z=0.0, y=-.03):
    """Angle of the seesaw at which its front edge lies on the floor."""
    if not getattr(rig, "hull", None): return -34.0
    lo, hi = -60.0, 8.0
    for _ in range(26):
        m = (lo + hi) / 2
        if slab_low(rig, pos, rot, m, z) < y: lo = m
        else: hi = m
    return hi


class Seesaw:
    """Adds the sheet to a trunk.  tip: keys for how far its front is raised, seen from the floor (rest 8).  down: keys 0..1, 1 = the front edge lies on the floor."""
    def __init__(self, rig, body, tip, down=0, roll=0): self.rig, self.b, self.tip, self.down, self.roll = rig, body, tip, down, roll

    def __call__(self, t):
        q = self.b(t); g = lambda k: K(t, k) if isinstance(k, list) else float(k); z = g(self.roll); x = g(self.tip) - TILT - q["rot"][0]; d = g(self.down)
        if d: x = x * (1 - d) + slab_down(self.rig, q["pos"], q["rot"], z) * d
        q["Slab"] = V(x, 0, z); return q


FRONT = ("LeftFront", "RightFront")


def kneel(rig, left, right, back=.12, extra=None):
    """feet(): the front legs fold under the chest.  left, right: keys 0 (standing) .. 1 (on the knee)."""
    def feet(l, t):
        n = l["name"]
        if n not in FRONT: return extra(n, t) if extra else (V(0, 0, 0), 0)
        u = K(t, left if n[0] == "L" else right); lift = .72 * np.sin(np.pi * np.clip(u, 0, 1)) ** .6; return V(0, -.40 * u + lift, back * u), -158 * ease(u, .10, .96)
    return feet


def report(n, miss):
    if miss > .02: print("   note: %s: a leg is %.2f studs short" % (n, miss))


def walk(rig):
    """Tired and enormous: one foot at a time, the head nodding low, the sheet rocking a beat behind."""
    T, duty = 3.4, .72; L = motion.scale(rig); ph = {"LeftHind": 0.0, "LeftFront": .23, "RightHind": .5, "RightFront": .73}
    for l in rig.legs: l["phase"] = ph[l["name"]]

    def make(sink, reach):
        sw = 1.9 * L * reach

        def body(t):
            a = 2 * np.pi * t / T; thud = lambda at, w=.09: np.exp(-((((t / T - at + .5) % 1) - .5) / w) ** 2); f = thud(.26) + thud(.76); rot = V(1.1 * np.sin(2 * a + .4) - 1.0 * f, 2.6 * np.cos(a - .5), -2.6 * np.sin(a + .1))
            return dict(pos=(.20 * L * np.sin(a + .1), -(.13 * L + sink) - .07 * L * f, 0), rot=rot, Spine=(1.2 * np.sin(2 * a + 1.4), -4.2 * np.cos(a - .5), 3.2 * np.sin(a + .1)), Neck=(-3 - 6 * f + 3 * np.sin(2 * a), 3.5 * np.sin(a), 0), Head=(1 + 4 * thud(.36) + 4 * thud(.86), 3 * np.sin(a - .5), 3 * np.sin(a)), Jaw=(-3 - 3 * thud(.4), 0, 0),
                        Slab=(-rot[0] * .8 + 2.6 * np.sin(2 * a - 1.5), 0, -rot[2] * .7 + 2.0 * np.sin(a - .9)))
        return bake(rig, "walk", T, np.linspace(0, T, 49), body, lambda l, t: _step(rig, l, t, T, sw, duty, .42 * L, 16, (-.10 if "Front" in l["name"] else .06) * L), True, groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=[dict(t=round(ph[l["name"]] * T, 3), name="HoofDown", part=l["part"]) for l in rig.legs])
    return motion.fit(make, rig, "walk")


def slam(rig):
    """Down on its front knees, chin on the floor; the sheet creaks back, hangs for a moment, and tips over its head."""
    kn, up, hit, free, T = 1.45, 2.75, 3.25, 4.75, 7.0
    b = Body(rig, pitch=[(0, 0), (.45, 4), (.9, 1), (kn, -15, "in"), (1.7, -13), (up, -12), (hit, -14, "in"), (3.5, -13.5), (free, -13.5), (5.3, -11), (6.1, 3), (T, 0)],
             hips=[(0, (0, -.12, 0)), (.45, (0, -.35, .30)), (.9, (0, -.45, .1)), (kn, (0, -1.95, -.10), "in"), (1.7, (0, -1.7, -.05)), (up, (0, -1.5, .15)), (hit, (0, -1.82, -.15), "in"), (3.5, (0, -1.8, -.1)), (free, (0, -1.8, 0)), (5.3, (0, -1.7, .1)), (6.1, (0, -.35, .1)), (T, (0, -.12, 0))],
             roll=[(0, 0), (1.1, 2.0), (kn, -.5), (2.2, 1.2), (up, -1.0), (hit, 0), (free, 0), (5.6, -2), (T, 0)], spine=[(0, 0), (kn, 5), (up, 3), (hit, 6), (free, 4), (T, 0)],
             neck=[(0, -3), (.45, 10), (kn, -6), (2.0, (-14, 0, 0)), (hit, (-14, 0, 0)), (free, (-14, 0, 0)), (6.0, -2), (T, -3)], head=[(0, 1), (.45, 6), (kn, 26), (2.0, (52, 0, 6)), (hit, (52, 0, 6)), (free, (52, 0, 6)), (6.0, 4), (T, 1)], jaw=[(0, -3), (.5, -14), (kn, -3), (up, -3), (hit, -2), (4.0, -9), (4.8, -4), (5.4, -16), (T, -3)])
    s = Seesaw(rig, b, tip=[(0, 8), (.45, 5), (kn - .1, 13), (kn + .15, 7), (2.1, 17), (2.35, 15.5), (up, 18), (hit, 18), (free, 0), (5.35, 14), (5.8, 6), (6.3, 10), (T, 8)], down=[(up, 0), (hit, 1, "in"), (hit + .12, .965), (hit + .26, 1), (free, 1), (5.35, 0)], roll=[(0, 0), (1.8, 2), (2.4, -2), (up, 1), (hit, 0), (free, 0), (5.3, -3), (6.2, 1.5), (T, 0)])
    feet = kneel(rig, [(.85, 0), (kn - .05, 1), (5.45, 1), (6.0, 0)], [(.95, 0), (kn + .05, 1), (5.7, 1), (6.3, 0)])
    A, miss = bake(rig, "slam", T, motion.grid(T, (.8, 1.8), (up, hit + .3), (5.4, 6.4), hit, n=48), s, feet, windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .05, 3), round(hit + .16, 3)], weakSpotOpen=[round(hit - .15, 2), 5.0], events=[dict(t=kn, name="KneesDown"), dict(t=2.1, name="IceCreaks"), dict(t=up, name="IceTips"), dict(t=hit, name="IceDown"), dict(t=free, name="HeavesUp"), dict(t=T, name="Recovered")]); report("slam", miss)
    return mark_hit(rig, A, hit, ["Slab"])


def hook(rig):
    """Scrapes a hoof, swings its head low to the left, then drives forward and hooks the one long horn up and across."""
    up, hit, T = 2.35, 2.72, 5.0
    b = Body(rig, pitch=[(0, 0), (.5, -4), (1.9, -6), (up, -7), (hit, 2, "in"), (3.1, 3), (3.9, 0), (T, 0)], hips=[(0, (0, -.12, 0)), (.5, (0, -.35, .25)), (1.9, (0, -.55, .45)), (up, (0, -.65, .55)), (hit, (0, -.62, -.55), "in"), (3.1, (0, -.55, -.45)), (4.1, (0, -.35, .0)), (T, (0, -.12, 0))],
             yaw=[(0, 0), (1.9, 9), (up, 12), (hit, -7, "in"), (3.1, -9), (4.1, 0), (T, 0)], roll=[(0, 0), (1.9, 2), (up, 3), (hit, -3), (4.1, 0), (T, 0)], spine=[(0, 0), (up, 5), (hit, -3), (T, 0)], spine_y=[(0, 0), (up, 9), (hit, -8, "in"), (3.1, -8), (4.1, 0), (T, 0)],
             neck=[(0, -3), (.6, -12), (1.9, (-13, 11, 0)), (up, (-14, 13, 0)), (hit, (14, -14, 0), "in"), (3.1, (18, -22, 0)), (4.1, (0, 0, 0)), (T, -3)], head=[(0, 1), (.6, 8), (1.9, (14, 26, -16)), (up, (10, 32, -20)), (hit, (24, -6, 10), "in"), (3.1, (22, -14, 16)), (4.1, 3), (T, 1)], jaw=[(0, -3), (1.6, -6), (up, -15), (hit, -4), (3.2, -18), (T, -3)])
    s = Seesaw(rig, b, tip=[(0, 8), (.6, 10), (1.9, 6), (up, 5), (hit, 15), (3.0, 16), (3.4, 6), (3.9, 10.5), (4.4, 7), (T, 8)], roll=[(0, 0), (1.9, -3), (up, -4), (hit + .1, 5), (3.6, -3), (4.2, 1.5), (T, 0)])
    raked = [(.55, (0, 0, 0)), (.72, (0, .42, -.55)), (.90, (0, .20, -.62)), (1.22, (0, .30, .72)), (1.40, (0, .46, .5)), (1.58, (0, .20, -.62)), (1.90, (0, .30, .72)), (2.08, (0, .30, .35)), (2.24, (0, 0, 0)), (T, (0, 0, 0))]

    def feet(l, t):
        n = l["name"]
        if n == "RightFront": o = key(t, raked); return o, K(t, [(.55, 0), (.72, 8), (.90, 4), (1.22, -12), (1.42, 0), (1.58, 4), (1.90, -12), (2.10, -6), (2.24, 0), (T, 0)])
        return V(0, 0, 0), 0
    A, miss = bake(rig, "sweep", T, motion.grid(T, (.5, 2.3), (up, hit + .3), hit, n=44), s, feet, windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .10, 3), round(hit + .20, 3)], events=[dict(t=.9, name="HoofScrape"), dict(t=1.58, name="HoofScrape"), dict(t=up, name="Lunges"), dict(t=hit, name="HornHooks"), dict(t=T, name="Recovered")]); report("sweep", miss)
    return mark_hit(rig, A, hit, ["Head"])


def stagger(rig):
    """Knocked sideways: the sheet pitches forward and back like a boat and will not settle, and every time it dips the crack in the hump lies open."""
    T = 4.6
    b = Body(rig, pitch=[(0, 0), (.25, 5), (.9, -6), (1.6, 2), (2.3, -5), (3.2, 1), (T, 0)], hips=[(0, (0, -.12, 0)), (.25, (.2, -.65, .35)), (.9, (-.35, -.85, .25)), (1.6, (.25, -.65, .2)), (2.3, (-.15, -.70, .15)), (3.2, (.05, -.25, .05)), (T, (0, -.12, 0))],
             yaw=[(0, 0), (.3, -6), (1.1, 5), (1.9, -4), (2.9, 2), (T, 0)], roll=[(0, 0), (.3, -7), (.95, 6), (1.65, -5), (2.4, 3.5), (3.3, 0), (T, 0)], spine=[(0, 0), (.4, -5), (1.2, 5), (2.2, -2), (T, 0)],
             neck=[(0, -3), (.22, 24), (.9, (-14, 12, 0)), (1.7, (6, -12, 0)), (2.5, (-14, 5, 0)), (3.4, -1), (T, -3)], head=[(0, 1), (.22, 18), (.9, (6, 6, 12)), (1.7, (10, -8, -12)), (2.5, 8), (T, 1)], jaw=[(0, -3), (.2, -30), (1.0, -12), (1.7, -24), (2.6, -8), (T, -3)])
    s = Seesaw(rig, b, tip=[(0, 8), (.22, 14), (.95, -23), (1.65, 11), (2.4, -17), (3.1, 12), (3.6, 5), (4.1, 9.5), (T, 8)], roll=[(0, 0), (.3, 7), (1.0, -8), (1.7, 7), (2.4, -5), (3.2, 3), (T, 0)])
    step = {"LeftFront": [(.35, .70, (-.45, .45, .15)), (3.2, 3.6, (.45, .4, -.15))], "RightHind": [(.75, 1.1, (.35, .4, .25)), (3.55, 3.95, (-.35, .4, -.25))], "RightFront": [(1.2, 1.55, (.30, .45, -.1)), (2.75, 3.1, (-.30, .4, .1))]}

    def feet(l, t):
        o = V(0, 0, 0)
        for a, c, d in step.get(l["name"], ()): k = ease(t, a + .18 * (c - a), c - .18 * (c - a)); o = o + V(d[0] * k, d[1] * np.sin(np.pi * np.clip((t - a) / (c - a), 0, 1)) ** .7, d[2] * k)
        return o, 0
    A, miss = bake(rig, "stagger", T, motion.grid(T, (0, 1.6), n=46), s, feet, weakSpotOpen=[.55, 2.8], events=[dict(t=0.0, name="Hit"), dict(t=.55, name="WeakSpotOpen"), dict(t=2.8, name="WeakSpotClosed"), dict(t=T, name="Recovered")]); report("stagger", miss); return A


def death(rig):
    """The legs shake, the front knees go, then the hind legs; it rolls a little to its left and the sheet comes down over its head like a lid and stays there."""
    give, down_, T = 2.0, 3.05, 5.6
    g = lambda t: K(t, [(give, 0), (2.55, .55, "in"), (down_, 1, "in")])
    b = Body(rig, pitch=[(0, 0), (.35, 4), (1.0, -3), (give, -2), (2.5, -10, "in"), (down_, -3, "in"), (3.4, -2), (T, -2)], hips=[(0, (0, -.12, 0)), (.35, (0, -.6, .25)), (1.0, (.2, -.6, .1)), (1.5, (-.18, -.6, .1)), (give, (0, -.6, 0)), (2.5, (0, -1.2, -.15)), (down_, (-.1, -2.3, -.2), "in"), (T, (-.1, -2.3, -.2))],
             yaw=[(0, 0), (1.0, 3), (give, 0), (down_, 3), (T, 3)], roll=[(0, 0), (.35, -3), (1.0, 4), (1.5, -4), (give, 0), (2.6, 2), (down_, 5, "in"), (3.35, 7), (T, 6)], spine=[(0, 0), (1.0, 3), (2.5, 6), (down_, 0), (T, 0)],
             neck=[(0, -3), (.3, 20), (1.0, (-10, 5, 0)), (1.5, (0, -6, 0)), (give, -8), (2.6, (-24, 4, 0)), (down_, (-20, 8, 0)), (T, (-20, 8, 0))], head=[(0, 1), (.3, 16), (1.0, 4), (give, 6), (2.6, (28, 0, 12)), (down_, (34, 0, 26)), (T, (34, 0, 26))], jaw=[(0, -3), (.3, -30), (1.2, -10), (give, -16), (3.2, -8), (T, -10)])
    s = Seesaw(rig, b, tip=[(0, 8), (.35, 13), (1.0, 2), (1.5, 12), (give, 4), (2.6, 16), (3.1, 14), (3.8, 14), (T, 14)], down=[(3.05, 0), (3.75, 1, "in"), (3.86, .97), (4.0, 1), (T, 1)], roll=[(0, 0), (1.0, -4), (1.5, 4), (give, 0), (3.1, -2), (3.8, -5), (T, -5)])
    slip = {"LeftFront": (-.30, 0, 0), "RightFront": (.30, 0, 0), "LeftHind": (-.45, 0, .35), "RightHind": (.45, 0, .35)}; fold = kneel(rig, [(give, 0), (2.55, 1)], [(give + .12, 0), (2.7, 1)])

    def feet(l, t):
        n = l["name"]
        if n in FRONT: o, p = fold(l, t); return o + V(*slip[n]) * ease(t, give, 2.7), p
        u = ease(t, 2.45, down_); return V(*slip[n]) * u, 0, 0, 34 * u * l["side"]
    A, miss = bake(rig, "death", T, motion.grid(T, (0, 1.5), (give, 3.2), (3.0, 4.0), n=44), s, feet, down=g, holds=True, legsGiveWay=give, events=[dict(t=0.0, name="Hit"), dict(t=give, name="KneesGiveWay"), dict(t=down_, name="BodyDown"), dict(t=3.75, name="IceDown"), dict(t=4.3, name="FadeGlow"), dict(t=T, name="End")]); report("death", miss)
    return motion._within(rig, A, 0)[0]


def clips(): return dict(walk=walk, stomp=None, bite=None, slam=slam, sweep=hook, stagger=stagger, death=death)


HERO = dict(clip="slam", t=2.6, yaw=-52, pitch=3, attack="slam", size=(1040, 800))
