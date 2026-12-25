"""Clips of Skiffbill.  Every clip says where the hinge of the bill is, which way the boat points and how wide the bill stands open; neck and head are worked out from that, so the boat stays level and never goes through the floor."""
from kit import *

cv = lambda t, k: motion.curve(t, k)
c1 = lambda t, k: float(motion.curve(t, k)[0])
REST = np.array([0, 5.30, 5.20])                                # the hinge at rest, Blender axes


class Bill:
    """Two-bone neck: puts the hinge of the bill at a point and turns the head.  All in Blender axes for the point, degrees for the rest."""
    def __init__(self, rig):
        self.rig = rig; p = lambda n: np.array(rig.j[n]["pos"], float); self.N, self.K, self.H, self.J = p("Nape"), p("Neck"), p("Head"), p("Jaw"); self.a, self.b = np.linalg.norm(self.K - self.N), np.linalg.norm(self.H - self.K); self.short = 0.0
        hull = getattr(rig, "hull", None); self.low = float(self.J[1] - hull["Jaw"][:, 1].min()) if hull and "Jaw" in hull else 2.6      # how far the keel hangs below the hinge

    def __call__(self, pos, rot, hinge, yaw=0.0, level=0.0, gape=0.0, roll=0.0, bend=None):
        W = self.rig.solve({}, (pos, rot))["Body"]; R0 = W[:3, :3]; RH = euler((0, yaw, 0)) @ euler((level, 0, 0)) @ euler((0, 0, roll)) @ euler((gape, 0, 0)); hw = b2r(np.asarray(hinge, float)); H = hw - RH @ (self.J - self.H); N = (W @ np.append(self.N, 1))[:3]
        d = H - N; L = np.linalg.norm(d); full = (self.a + self.b) * .998; self.short = max(self.short, L - full); L = np.clip(L, abs(self.a - self.b) + .05, full); d = d / np.linalg.norm(d); psi = (rot[1] + yaw) / 2 if bend is None else bend; s = euler((0, psi, 0)) @ np.array([1.0, 0, 0]); s = s - d * (s @ d); s /= np.linalg.norm(s); p = np.cross(s, d)
        c = np.clip((self.a ** 2 + L * L - self.b ** 2) / (2 * self.a * L), -1, 1); E = N + (d * c + p * np.sqrt(1 - c * c)) * self.a; H = N + d * L; X = np.array([1.0, 0, 0])
        def turn(u, w): u, w = u / np.linalg.norm(u), w / np.linalg.norm(w); return np.stack([s, w, np.cross(s, w)], 1) @ np.stack([X, u, np.cross(X, u)], 1).T
        R1, R2 = turn(self.K - self.N, E - N), turn(self.H - self.K, H - E); return dict(Nape=to_euler(R0.T @ R1), Neck=to_euler(R1.T @ R2), Head=to_euler(R2.T @ RH), Jaw=(-gape, 0, 0))


def lowest(rig, parts, pose, root): W = rig.solve(pose, root); return min(float((rig.hull[p] @ W[p][1, :3]).min() + W[p][1, 3]) for p in parts)


STAND = (0, -.12, 0)
WINGS = lambda r, l=None, sweep=0.0: dict(RightWing=(sweep, 0, r), LeftWing=(sweep, 0, -(r if l is None else l)))
STILL = lambda l, t: ((0, 0, 0), 0)


def slam_boat(rig):
    """Bows until the boat lies on the floor with the bill wide open, waits like a trap, and bites."""
    B = Bill(rig); T, down, up, hit, rel = 5.6, 1.35, 2.35, 2.62, 3.45; z = B.low + .01
    def move(t):
        q = float(ease(t, 1.3, 1.5) * (1 - ease(t, up - .12, up))); root = cv(t, [(0, STAND), (.35, (0, .02, .25)), (down, (0, -.98, -.10)), (up - .15, (0, -1.06, .10)), (up, (0, -1.02, .16)), (hit, (0, -.92, -.42), "in"), (rel, (0, -.90, -.38)), (4.5, (0, -.35, .1)), (T, STAND)]); tip = cv(t, [(0, 0), (.35, 5), (down, -27), (up, -25), (hit, -33, "in"), (rel, -31), (4.5, -8), (T, 0)])
        y = c1(t, [(0, 5.30), (.35, 5.15), (down, 7.15), (T - 2.1, 7.15), (4.6, 5.9), (T, 5.30)]); h = c1(t, [(0, 5.10), (.35, 5.45), (down - .1, z + .05, "in"), (down, z), (rel, z), (4.5, 4.9), (T, 5.10)]); g = c1(t, [(0, 0), (.35, 8), (down, 60), (up - .1, 66), (up, 68), (hit, 0, "in"), (hit + .10, 5), (hit + .2, 0), (T, 0)]) + 1.1 * q * np.sin(t * 23)
        lev = c1(t, [(0, 0), (.35, 6), (down - .15, 2), (down, 0), (rel, 0), (3.95, 7), (4.7, 2), (T, 0)]); wag = 5 * np.sin((t - hit) * 15) * float(ease(t, hit + .2, hit + .3) * (1 - ease(t, rel - .25, rel))); d = B(root, tip, (0, y, h), wag * .5, lev, g, 0)
        w = c1(t, [(0, 0), (down, 26), (up, 40), (hit, 8, "in"), (hit + .25, 14), (4.4, 10), (T, 0)]); s = c1(t, [(0, 0), (down, -14), (up, -20), (hit, 12, "in"), (T, 0)]); d.update(pos=root, rot=tip, Tail=(c1(t, [(0, 0), (down, 16), (up, 20), (hit, -16, "in"), (rel, -4), (T, 0)]), 0, 0), **WINGS(w, w * .9, s)); return d
    A, miss = bake(rig, "boat_slam", T, motion.grid(T, (0, .4), (down - .3, down + .15), (up - .1, hit + .3), (rel, rel + .5), hit, n=60), move, STILL, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .07, 3), round(hit + .10, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=down, name="BoatDown"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=T, name="Recovered")]); say("boat_slam", B, miss)
    return area(rig, A, A, hit, ["Head"], (0, 12.6), 4.9)


def area(rig, A, o, t, parts, at, r):
    """Hit area by hand: the bill is long and thin, and the kit would centre it on the hook."""
    if o is A: motion.mark_hit(rig, A, t, parts, path=False)
    else: motion.mark_hit(rig, A, t, parts, None, o["hitWindow"], o, path=False)
    o["hitPoint"] = [round(float(x), 2) for x in b2r((at[0], at[1], .6))]; o["hitRadius"] = r; return A


def say(name, B, miss):
    if B.short > .02 or miss > .02: print("   note: %s: the neck is %.2f studs too short, a leg %.2f" % (name, B.short, miss))


def sweep_bill(rig):
    """Swings bill and boat round at chest height, from its right to its left, with the wings out as a counterweight."""
    B = Bill(rig); T, up, end, side = 5.4, 1.75, 2.62, 74; mid = (up + end) / 2; z = B.low + 1.35; N = r2b(B.N)
    yaw_ = lambda t: c1(t, [(0, 0), (.5, 8), (up - .15, -side), (up, -side), (end, side), (end + .25, side + 6, "out"), (end + .7, side - 6), (T - .5, 4), (T, 0)])
    def move(t):
        a = yaw_(t); lag = yaw_(max(t - .06, 0)); body_ = c1(t, [(0, 0), (up, -21), (end, 21), (end + .7, 17), (T, 0)]); k = abs(a) / side; root = np.array([-.42 * np.sin(np.radians(a)), c1(t, [(0, -.12), (up, -.75), (end, -.80), (end + .7, -.62), (T, -.12)]), c1(t, [(0, 0), (up, .30), (mid, .05), (end, .30), (T, 0)])])
        rot = np.array([c1(t, [(0, 0), (up, -5), (mid, -12), (end, -5), (T, 0)]), body_, a / side * 7]); q = np.radians(.78 * lag + .22 * body_); r = 4.05 + .45 * k; hinge = N * [0, 1, 0] + np.array([-np.sin(q) * r - .55 * np.sin(np.radians(body_)), np.cos(q) * r, c1(t, [(0, 5.10), (.5, 5.45), (up, z + .5), (mid, z), (end, z + .35), (end + .7, z + .5), (T - .5, 5.0), (T, 5.10)])])
        d = B(root, rot, hinge, a, c1(t, [(0, 0), (up, 4), (mid, 0), (end, 3), (T, 0)]), c1(t, [(0, 0), (up, 26), (mid, 13), (end, 6), (end + .4, 0), (T, 0)]), c1(t, [(0, 0), (up, -7), (mid, 9), (end, 12), (end + .7, 0), (T, 0)]))
        R = c1(t, [(0, 0), (up, 10), (mid, 58), (end, 66), (end + .7, 40), (T, 0)]); L = c1(t, [(0, 0), (up, 64), (mid, 50), (end, 8), (end + .7, 8), (T, 0)]); d.update(pos=root, rot=rot, Tail=(-6 * k, -.25 * lag, 0), **WINGS(R, L, -8 * k)); return d
    A, miss = bake(rig, "bill_sweep", T, motion.grid(T, (0, .5), (up - .1, end + .3), mid, n=54), move, STILL, guard="trunk", windUpEnds=up, hitTime=round(up + .20, 3), hitWindow=[round(up + .08, 3), round(up + .32, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=end, name="SwingEnd"), dict(t=T, name="Recovered")]); say("bill_sweep", B, miss)
    def where(t): W = rig.solve(*motion.sample(A, t)); q = np.concatenate([rig.hull[p] @ W[p][:3, :3].T + W[p][:3, 3] for p in ("Jaw", "Head")]); return r2b(q)
    for i, (t, w) in enumerate(((up + .20, (up + .08, up + .32)), (mid, (mid - .11, mid + .11)), (end - .20, (end - .32, end - .06)))):
        c = where(t); m = (c[:, :2].max(0) + c[:, :2].min(0)) / 2; far = c[np.hypot(*(c[:, :2] - [0, 1.3]).T).argmax()][:2]; m = far * .66; o = A if i == 0 else dict(hitTime=round(float(t), 3), hitWindow=[round(float(x), 3) for x in w])
        area(rig, A, o, t, ["Head", "Jaw"], m, 5.6)
        if i == 1: A["secondHit"] = o
        elif i == 2: A.setdefault("moreHits", []).append(o)
    return A


def walk(rig):
    """A heavy waddle: the weight rolls over each short leg, the boat is carried level like a full tray and swings a little late."""
    B = Bill(rig); T, duty, sw = 2.30, .60, 2.35
    foot = lambda l, t: motion._step(rig, l, t, T, sw, duty, .62, 22, .08, .10)
    def make(sink):
        def move(t):
            a = 2 * np.pi * t / T; s = np.sin(a - .30); root = np.array([-.52 * s, -.20 - sink - .11 * np.cos(2 * (a - .55)), 0]); rot = np.array([-3 + 1.5 * np.cos(2 * a - 1), 6.5 * np.cos(a), 7.5 * s]); yaw = 5.5 * np.cos(a - .75); hinge = (-.42 * np.sin(a - .55) - .5 * np.sin(np.radians(yaw)), 5.35 + .10 * np.sin(2 * a), 5.00 + .13 * np.cos(2 * a - 2.0))
            d = B(root, rot, hinge, yaw, 1.4 * np.sin(2 * a - .6), 2.2 + 1.8 * np.sin(2 * a - 2.4), 3.0 * np.sin(a - .9)); d.update(pos=root, rot=rot, Tail=(4 * np.sin(2 * a), 8 * np.sin(a - .8), 0), **WINGS(1.5 + 2.5 * np.sin(a - .5), 1.5 - 2.5 * np.sin(a - .5), 3 * np.sin(2 * a - 1))); return d
        return move
    for i in range(7):
        A, miss = bake(rig, "walk", T, np.linspace(0, T, 49), make(.04 * i), foot, True, guard="trunk", groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
        if miss < .012: break
    say("walk", B, miss); return A


def stagger(rig):
    """Rocked back on its heels, the bill flies up; then it sags, the boat drops to the floor and gapes, and the floats lie open."""
    B = Bill(rig); T = 5.8; open_ = [1.7, 3.6]; z = B.low + .01
    def feet(l, t):
        if l["side"] < 0: return np.zeros(3), 0
        g = c1(t, [(.15, 0), (.70, 1), (4.3, 1), (4.95, 0)]); return np.array([.25 * g, .75 * (bump(t, .15, .70) + bump(t, 4.3, 4.95)), 1.35 * g]), 10 * bump(t, .15, .70)
    def move(t):
        root = cv(t, [(0, STAND), (.28, (-.2, -.10, .55)), (.75, (-.35, -.38, .95)), (1.3, (.1, -.75, .70)), (1.7, (.15, -1.0, .40)), (3.6, (.12, -.95, .36)), (4.5, (-.35, -.5, .35)), (T, STAND)]); rot = cv(t, [(0, 0), (.28, (17, 6, 3)), (.75, (13, 9, -4)), (1.3, (-14, -4, 4)), (1.7, (-25, -5, 4)), (3.6, (-23, -5, 3)), (4.5, (-4, 0, -3)), (T, 0)])
        hinge = cv(t, [(0, (0, 5.30, 5.10)), (.28, (.1, 3.95, 7.30)), (.75, (-.2, 3.6, 7.35)), (1.3, (.5, 5.7, 3.9)), (1.55, (.7, 6.35, z + .05), "in"), (1.7, (.7, 6.40, z + .16)), (1.85, (.7, 6.40, z)), (3.6, (.7, 6.40, z)), (4.4, (.2, 5.5, 5.0)), (T, (0, 5.30, 5.10))]); yaw = c1(t, [(0, 0), (.3, 7), (.75, 14), (1.4, -8), (3.6, -8), (4.5, 5), (T, 0)]); lev = c1(t, [(0, 0), (.3, 32), (.75, 26), (1.3, -3), (1.55, 0), (3.6, 0), (4.1, 6), (T, 0)])
        s = float(ease(t, 1.8, 2.1) * (1 - ease(t, 3.3, 3.6))); g = c1(t, [(0, 0), (.22, 34), (.75, 22), (1.3, 40), (1.7, 58), (2.0, 52), (3.6, 50), (4.3, 3), (4.5, 0), (T, 0)]) + 2.2 * s * np.sin(t * 5); d = B(root, rot, hinge, yaw, lev, g, c1(t, [(0, 0), (.3, -8), (.8, 7), (1.4, 0), (3.6, 0), (T, 0)]))
        w = c1(t, [(0, 0), (.28, 62), (.75, 34), (1.2, 52), (1.8, 20), (3.6, 16), (4.4, 12), (T, 0)]); d.update(pos=root, rot=rot, Tail=(c1(t, [(0, 0), (.3, -22), (1.0, 14), (1.8, -8), (T, 0)]), 0, 0), **WINGS(w, w * .8 + 4 * s, c1(t, [(0, 0), (.3, 18), (1.7, -10), (3.6, -8), (T, 0)]))); return d
    A, miss = bake(rig, "stagger", T, motion.grid(T, (0, .5), (.6, 1.1), (1.2, 2.0), (4.2, 5.0), n=56), move, feet, guard="trunk", weakSpotOpen=open_, events=[dict(t=0.0, name="Hit"), dict(t=1.55, name="BoatDown"), dict(t=open_[0], name="WeakSpotOpen"), dict(t=open_[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")]); say("stagger", B, miss); return A


def death(rig):
    """It throws up its bill for one last look at the sky, the boat comes down like a wreck on a beach, the short legs fold and the body settles behind it; the wings slide open and the bill falls shut askew."""
    B = Bill(rig); T, g0, g1 = 6.2, 1.95, 2.75; z = B.low + .01; end_rot = np.array([-14.0, 0, 0.0]); y0 = -lowest(rig, ["Body", "Tail"], {}, ((0, 0, 0), end_rot)); end = np.array([0, y0 + .30, -.75]); u_ = lambda t: c1(t, [(g0, 0), (g1, 1, "in")])
    def feet(l, t): k = float(ease(t, g0 + .05, g1)); return np.array([-.10 * l["side"] * k, 0, -.35 * k]), 0, -l["side"] * 40 * k, l["side"] * 90 * k
    def move(t):
        u = u_(t); root = cv(t, [(0, STAND), (.4, (.1, -.10, .40)), (.95, (-.4, -.30, .30)), (1.45, (.35, -.45, .15)), (g0, (0, -.55, -.10))]) * (1 - u) + end * u; root[1] += .16 * bump(t, g1, g1 + .32); rot = cv(t, [(0, 0), (.4, (12, 5, 3)), (.95, (6, -5, -6)), (1.45, (-6, 4, 6)), (g0, (-16, 0, 0))]) * (1 - u) + end_rot * u + np.array([0, 0, 2.0]) * bump(t, g1 + .1, g1 + .6)
        hinge = cv(t, [(0, (0, 5.3, 5.1)), (.4, (0, 4.75, 7.3)), (.95, (.3, 4.75, 7.7)), (1.45, (-.2, 5.5, 5.6)), (g0, (0, 6.5, z), "in"), (g0 + .15, (0, 6.6, z + .20)), (g0 + .3, (0, 6.7, z)), (g1, (0, 7.05, z)), (T, (0, 7.05, z))]); yaw = c1(t, [(0, 0), (.4, 5), (.95, -10), (1.45, 6), (g0, 2), (g1, 7), (T, 7)]); lev = c1(t, [(0, 0), (.4, 24), (.95, 24), (1.45, 8), (g0, 0, "in"), (T, 0)]); roll = c1(t, [(0, 0), (.95, 8), (1.45, -6), (g0, 0), (T, 0)])
        g = c1(t, [(0, 0), (.4, 30), (.95, 48), (1.45, 30), (g0, 44), (g1, 58), (g1 + .55, 60), (g1 + 1.0, 0, "in"), (g1 + 1.12, 7), (g1 + 1.26, 0, "in"), (T, 0)]); d = B(root, rot, hinge, yaw, lev, g, roll)
        r = c1(t, [(0, 0), (.4, 52), (.95, 20), (1.45, 44), (g0, 18), (g1, 60), (g1 + .7, 47, "in"), (T, 47)]); l = c1(t, [(0, 0), (.4, 44), (.95, 30), (1.45, 36), (g0, 22), (g1, 50), (g1 + 1.2, 58), (g1 + 1.7, 38, "in"), (T, 38)]); d.update(pos=root, rot=rot, Tail=(c1(t, [(0, 0), (.5, -14), (g0, 10), (g1, 18), (g1 + .5, 0), (T, 0)]), 0, 0), **WINGS(r, l, c1(t, [(0, 0), (.5, 12), (g0, -8), (g1, 0), (T, 0)]))); return d
    A, miss = bake(rig, "death", T, motion.grid(T, (0, .5), (1.4, g0 + .3), (g0, g1 + .1), (g1, g1 + 1.8), n=60), move, feet, guard="trunk", holds=True, legsGiveWay=round(g0 + .1, 3), events=[dict(t=g0, name="BoatDown"), dict(t=g1, name="BodyDown"), dict(t=round(g1 + 1.0, 3), name="BillShut"), dict(t=round(g1 + 1.6, 3), name="FadeGlow"), dict(t=T, name="End")]); say("death", B, miss); return A


def make_clips(rig): return dict(walk=walk, slam=None, sweep=None, stagger=stagger, death=death, boat_slam=slam_boat, bill_sweep=sweep_bill)
