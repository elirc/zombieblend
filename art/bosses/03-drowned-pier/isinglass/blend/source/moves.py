"""Clips of Isinglass.  Its front fins are its anchor: every pose says where the shoulders are and which way they point, then how the rest of the body bends behind and before them."""
from kit import *

cv = lambda t, k: motion.curve(t, k)
c1 = lambda t, k: float(motion.curve(t, k)[0])
Z = np.zeros(3)


class Spine:
    """front: (x, y, z) angles of the shoulder section in the world; at: how far the shoulders have moved (Roblox axes); then the bend of every section against the one before it."""
    def __init__(self, rig): self.rig = rig; a, b = (np.array(rig.j[n + "FrontArm"]["pos"], float) for n in ("Left", "Right")); self.G = (a + b) / 2

    def __call__(self, front=Z, at=Z, Front=Z, Head=Z, Rear=Z, Stalk=Z, Blade=Z, gill=0.0, whisk=0.0, **more):
        Front = np.asarray(Front, float); R = euler(np.asarray(front, float)) @ euler(Front).T; rot = to_euler(R); W = self.rig.solve(dict(Front=Front), (Z, rot))["Front"]; pos = self.G + np.asarray(at, float) - (W @ np.append(self.G, 1))[:3]
        g = gill if np.ndim(gill) else (gill, gill); Head, Stalk = np.array(Head, float) * 1.0, np.array(Stalk, float) * 1.0
        if getattr(self.rig, "hull", None):                                              # snout and tail are turned up before they would go through the boards
            pose = dict(Front=Front, Head=Head, Rear=np.asarray(Rear, float), Stalk=Stalk, Blade=np.asarray(Blade, float))
            for parts, a, L in ((["Head"], Head, 4.6), (["Blade", "Stalk"], Stalk, -3.0)):
                for _ in range(10):
                    low = lowest(self.rig, parts, pose, (pos, rot))
                    if low > .005: break
                    a[0] += np.degrees((.012 - low) / L)
        W = self.rig.solve(dict(Front=Front, Head=Head), (pos, rot))["Head"]; pitch = to_euler(W[:3, :3])[0]; whisk = np.array([np.clip(-.65 * pitch, -45, 45) + whisk, 0, whisk * .5])
        if getattr(self.rig, "hull", None):                                              # the feelers hang down, and fold forward under the snout when it meets the boards
            for _ in range(24):
                if lowest(self.rig, ["Barbels"], dict(Front=Front, Head=Head, Barbels=whisk), (pos, rot)) > .005 or whisk[0] > 108: break
                whisk[0] += 5
        return dict(Barbels=whisk, pos=pos, rot=rot, Front=Front, Head=Head, Rear=Rear, Stalk=Stalk, Blade=Blade, RightGill=(0, 0, g[0]), LeftGill=(0, 0, -g[1]), **more)


def lowest(rig, parts, pose, root): W = rig.solve(pose, root); return min(float((rig.hull[p] @ W[p][1, :3]).min() + W[p][1, 3]) for p in parts)


SPIN = ("Front", "Head", "Rear", "Stalk", "Blade")
STILL = lambda l, t: (np.zeros(3), 0)


def place(rig, d): return rig.solve({k: d[k] for k in SPIN}, (d["pos"], d["rot"]))


def carried(rig, l, d, lift=0.0, tuck=0.0):
    """Where a fin is when it hangs in the air and goes along with its section.  -> offset, turn"""
    part = "Front" if "Front" in l["name"] else "Rear"; W = place(rig, d)[part]; f = W[:3, :3] @ [0, 0, -1.0]; yaw = np.degrees(np.arctan2(-f[0], -f[2])); A_ = np.array(rig.j[l["foot"]]["pos"], float); q = W @ np.append(A_, 1); o = q[:3] - A_; o[1] = max(o[1], 0) + lift; return o, yaw


def area(A, o, at, r, y=.6): o["hitPoint"] = [round(float(x), 2) for x in b2r((at[0], at[1], y))]; o["hitRadius"] = r


def say(name, miss):
    if miss > .02: print("   note: %s: a leg is %.2f studs short" % (name, miss))


def walk(rig):
    """Slow, like a newt: opposite fins step together, the body swings from side to side between them and the tail blade follows late, like a sail."""
    S = Spine(rig); T, duty, sw = 3.0, .66, 2.5; foot = lambda l, t: motion._step(rig, l, t, T, sw, duty, .55, 16, 0.0, .06)
    def make(sink):
        def move(t):
            a = 2 * np.pi * t / T; h = lambda amp, lag: -amp * np.cos(a - lag); f, m, r, s, b = h(7, .15), h(6, 1.5), h(9, 2.9), h(13, 3.9), h(19, 4.9); hd = h(3, -.6); q = 2 * a
            return S((1.2 * np.sin(q - .4), f, 3.0 * np.sin(a - .3)), (-.16 * np.sin(a - .3), -sink + .07 * np.sin(q + .5), 0), (0, f - m, 0), (1.5 * np.sin(q - 1.4), hd - f, -2.5 * np.sin(a - .3)), (0, r - m, 2.0 * np.sin(a - 1.2)), (1.5 * np.sin(q - 1.0), s - r, 2.5 * np.sin(a - 1.6)), (2.5 * np.sin(q - 1.6), b - s, 5 * np.sin(a - 2.2)), gill=7 + 7 * np.sin(q - 1), whisk=9 * np.sin(q - 1.4))
        return move
    for i in range(8):
        A, miss = bake(rig, "walk", T, np.linspace(0, T, 49), make(.05 + .05 * i), foot, True, guard="trunk", groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
        if miss < .012: break
    say("walk", miss); return A


def shuffle(rig, l, t, pose, stances, lift, follow=()):
    """A fin that takes several small steps.  stances: [(from, to)] when it stands; it stands where its section would carry it in the middle of that time.  follow: numbers of the steps in which it hangs in the air and simply goes along."""
    key = (l["name"], id(stances)); C = getattr(rig, "_holds", None) or {}; rig._holds = C
    if key not in C:
        H = [carried(rig, l, pose((a + b) / 2)) for a, b in stances]; C[key] = [(o * [1, 0, 1], y) for o, y in H]
        for i, (a, b) in enumerate(stances):
            if a <= 0 or b >= pose.T: C[key][i] = (np.zeros(3), 0.0)
    H = C[key]
    for i, (a, b) in enumerate(stances):
        if t <= b and t >= a: return H[i][0], 0, H[i][1]
        if t > b and t < stances[i + 1][0]:
            c = stances[i + 1][0]; u = (t - b) / (c - b); (p, y0), (q, y1) = H[i], H[i + 1]
            if i in follow: o, y = carried(rig, l, pose(t)); s0, s1 = 1 - float(ease(u, 0, .16)), float(ease(u, .72, 1)); g = float(ease(u, 0, .15) * (1 - ease(u, .68, 1))); o = o * (1 - s0 - s1) + p * s0 + q * s1; return np.array([o[0], lift * 1.2 * g, o[2]]), 0, y * (1 - s0 - s1) + y0 * s0 + y1 * s1
            k = u * u * (3 - 2 * u); return p * (1 - k) + q * k + np.array([0, lift * np.sin(np.pi * u) ** .8, 0]), 0, y0 * (1 - k) + y1 * k
    return H[-1][0], 0, H[-1][1]


def tail_whip(rig):
    """Plants its front fins and bows its whole body to the left like a drawn longbow, then lets go: the blade drops to the height of a man, flies round behind it and ends on its right side, in front."""
    S = Spine(rig); T, up, end, back = 6.8, 2.40, 3.25, 4.05
    def pose(t):
        a = lambda late=0.0, w=1.0, e=1.0: c1(t, [(0, 0), (.15, 0), (up - .25, -w), (up + late * .5, -w), (end + late, e, "in"), (end + late + .22, e * 1.03, "out"), (back, e * .96), (5.95, 0), (T, 0)])
        low = c1(t, [(0, 0), (up - .4, -.25), (up, -.25), (up + .42, 1), (end + .15, 1.05), (back - .1, .7), (T - 1.0, 0), (T, 0)]); f = 12 * a(); m = 48 * a(.0, .78, 1.05); lift = c1(t, [(0, 0), (up, 1), (up + .4, .35), (end, .7), (back, .5), (T - .4, 0)])
        return S((c1(t, [(0, 0), (up, -5), (end, -7), (back, -4), (T, 0)]), f, 4 * a(.05)), (-.30 * a(), -.28 * lift, .10 * lift), (0, f - m, 0), (6 * lift, -27 * a(.05), -7 * a(.05)), (low * 9, 36 * a(.03, .92), 0), (low * 36, 42 * a(.10, .95), 9 * a(.10)), (low * 30, 40 * a(.17, .95), c1(t, [(0, 0), (up, -10), (up + .5, 14), (end + .15, 22), (back, 12), (T, 0)])), gill=c1(t, [(0, 4), (up, 22), (end, 6), (T, 4)]), whisk=c1(t, [(0, 0), (up, 10), (up + .4, -22), (end + .2, 18), (end + .7, -8), (T, 0)]))
    pose.T = T; land = end + .36; first = [(0, .28), (.56, .88), (1.16, 1.48), (1.76, up), (land, 4.10), (4.38, 4.72), (5.00, 5.34), (5.62, T)]; other = [(0, .58), (.86, 1.18), (1.46, 1.78), (2.06, up), (land, 4.41), (4.69, 5.03), (5.31, 5.65), (5.93, T)]
    def feet(l, t): return (np.zeros(3), 0) if "Front" in l["name"] else shuffle(rig, l, t, pose, first if l["side"] < 0 else other, .75, follow=(3,))
    A, miss = bake(rig, "tail_whip", T, motion.grid(T, (up - .15, up + .2), (up, end + .4), *[(a[1], b[0]) for q in (first, other) for a, b in zip(q, q[1:])], n=60), pose, feet, guard="trunk", windUpEnds=up, hitTime=round(up + .50, 3), hitWindow=[round(up + .33, 3), round(up + .62, 3)], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=round(end + .12, 3), name="SwingEnd"), dict(t=T, name="Recovered")]); say("tail_whip", miss)
    def where(t): W = rig.solve(*motion.sample(A, t)); q = r2b(np.concatenate([rig.hull[p] @ W[p][:3, :3].T + W[p][:3, 3] for p in ("Blade", "Stalk")])); return (q[:, :2].max(0) + q[:, :2].min(0)) / 2, np.hypot(*(q[:, :2].max(0) - q[:, :2].min(0))) / 2
    for i, (t, a, b) in enumerate(((up + .50, up + .33, up + .62), (up + .72, up + .62, up + .82), (end + .10, up + .82, end + .22))):
        c, r = where(t); o = A if i == 0 else dict(hitTime=round(t, 3), hitWindow=[round(a, 3), round(b, 3)])
        motion.mark_hit(rig, A, t, ["Blade", "Stalk"], None, o["hitWindow"], None if i == 0 else o, path=False); area(A, o, c, round(min(max(r + .75, 4.2), 5.6), 2))
        if i == 1: A["secondHit"] = o
        elif i == 2: A.setdefault("moreHits", []).append(o)
    return A


def snout_drive(rig):
    """Pushes itself up on its front fins with the gill covers thrown open, hangs there, and drives the shovel snout into the boards; it needs a while to wrench it out again."""
    S = Spine(rig); T, up, hit, out = 5.8, 2.10, 2.42, 3.75
    def move(t):
        k = c1(t, [(0, 0), (.35, -.12), (1.45, .97), (up, 1.0), (hit, 0, "in"), (T, 0)]); d = c1(t, [(0, 0), (up, 0), (hit, 1, "in"), (out, 1), (out + .45, -.25), (T, 0)]); sh = float(ease(t, 1.3, 1.6) * (1 - ease(t, up - .15, up))) * np.sin(t * 21) * .8; tug = float(ease(t, hit + .35, hit + .55) * (1 - ease(t, out - .1, out + .1))) * np.sin((t - hit) * 9.5)
        g = c1(t, [(0, 4), (.5, 10), (1.35, 78), (up, 84), (hit, 30, "in"), (hit + .25, 46), (out, 34), (T, 4)]); jolt = 1.4 * np.sin((t - hit) * 26) * np.exp(-6 * max(t - hit, 0)) * (t > hit)
        return S((24 * k - 14 * d + jolt, 4 * tug, 3 * tug), (0, 1.00 * k + .20 * d, .16 * k - .42 * d), (15 * k - 12.5 * d, -2 * tug, 0), (32 * k - 13 * d + sh, 7 * tug, 2 * sh), (-7 * k + 2 * d, -9 * tug, 0), (-3 * k + 4 * d, -11 * tug, 0), (-8 * k + c1(t, [(0, 0), (up, 0), (hit, 6, "in"), (hit + .2, -12), (hit + .6, 0), (T, 0)]), -13 * tug, 4 * sh), gill=(g + 3 * sh, g - 3 * sh), whisk=c1(t, [(0, 0), (.9, -28), (1.5, 12), (up, 0), (up + .2, 30), (hit, 10), (out, 10), (out + .5, -24), (out + .9, 12), (T, 0)]) + 5 * sh)
    def feet(l, t):                                                                      # up on the tips of its rays
        return motion.roll(rig, l, (0, 0, 0), 17 * c1(t, [(.35, 0), (1.45, 1), (up, 1), (hit, 0)])) if "Front" in l["name"] else (np.zeros(3), 0)
    A, miss = bake(rig, "snout_drive", T, motion.grid(T, (0, .5), (1.2, 1.7), (up - .1, hit + .35), (hit - .04, hit + .16), (out - .1, out + .6), hit, n=60), move, feet, guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[round(hit - .07, 3), round(hit + .12, 3)], weakSpotOpen=[1.3, 2.3], events=[dict(t=0.0, name="WindUp"), dict(t=1.3, name="WeakSpotOpen"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=out, name="PulledFree"), dict(t=T, name="Recovered")]); say("snout_drive", miss)
    motion.mark_hit(rig, A, hit, ["Head"], path=False); area(A, A, (0, 9.6), 4.2); return A


def stagger(rig):
    """The blow throws its head up and to one side; then the front gives way, the chin drops on to the boards and both gill covers fall open."""
    S = Spine(rig); T = 5.6; op = [1.45, 3.45]
    def move(t):
        k = lambda *q: c1(t, [(0, 0), *q, (T, 0)]); s = float(ease(t, 1.6, 1.9) * (1 - ease(t, 3.2, 3.5))) * np.sin(t * 4.6); g = k((.25, 30), (.8, 18), (1.45, 82), (3.45, 76), (4.1, 10), (4.6, 4))
        return S((k((.26, 13), (.7, 8), (1.4, -9), (3.45, -8), (4.3, 2)), k((.26, 9), (.8, 14), (1.5, 6), (3.45, 5), (4.4, -3)), k((.26, -9), (.8, 7), (1.5, 5), (3.45, 4), (4.4, -2))), (k((.3, -.35), (.8, -.45), (1.5, -.2), (3.45, -.15)), k((.26, .30), (.7, .05), (1.4, -.90), (1.55, -.82), (1.7, -.90), (3.45, -.86), (4.3, -.1)), k((.26, .45), (.8, .55), (1.5, .30), (3.45, .28))), (k((.26, 8), (1.4, -5), (3.45, -4), (4.3, 0)), k((.3, 10), (.8, 15), (1.5, 8), (3.45, 7)), 0), (k((.26, 30), (.7, 22), (1.4, 3), (3.45, 3), (4.3, 5)) + 1.2 * s, k((.26, 18), (.75, 26), (1.4, 14), (3.45, 12), (4.3, -6)), k((.26, -12), (.8, 10), (1.5, 9), (3.45, 8))), (0, k((.3, -8), (.8, -14), (1.6, -8), (3.45, -6)), 0), (k((.3, -6), (.8, 8), (1.6, 4), (3.45, 3)), k((.35, -12), (.9, -18), (1.7, -10), (3.45, -8)), 0), (k((.35, -14), (.9, 12), (1.6, -6), (2.0, 4), (3.45, 3)), k((.4, -14), (1.0, -20), (1.8, -10), (3.45, -8)), k((.4, 14), (1.0, -16), (1.7, 9), (3.45, 7)) + 1.5 * s), gill=(g + 3 * s, .94 * g - 3 * s), whisk=k((.2, -30), (.6, 18), (1.0, -8), (1.5, 20), (3.4, 6), (4.0, -14)))
    A, miss = bake(rig, "stagger", T, motion.grid(T, (0, .5), (.6, 1.1), (1.2, 1.9), (3.4, 4.4), n=56), move, STILL, guard="trunk", weakSpotOpen=op, events=[dict(t=0.0, name="Hit"), dict(t=1.42, name="ChinDown"), dict(t=op[0], name="WeakSpotOpen"), dict(t=op[1], name="WeakSpotClosing"), dict(t=T, name="Recovered")]); say("stagger", miss); return A


def death(rig):
    """Rears once more and its gills flutter; then it goes down from front to back like a wave running out: chin, chest, hips, and last of all the tall blade leans over and falls flat."""
    S = Spine(rig); T, g0, g1 = 6.8, 1.75, 2.75
    end = dict(front=(3.0, 4, 0), Front=(-3, 8, 0), Head=(4, 13, 0), Rear=(13, -10, 0), Stalk=(14, -13, 0), Blade=(4, -8, 86)); flat = lambda at: S(end["front"], at, end["Front"], end["Head"], end["Rear"], end["Stalk"], end["Blade"]); d = flat((0, 0, .5)); y0 = -lowest(rig, ["Body", "Front", "Rear"], {k: d[k] for k in SPIN}, (d["pos"], d["rot"]))
    def move(t):
        a, b, c, e = c1(t, [(g0, 0), (g0 + .45, 1, "in"), (g0 + .62, .93), (g0 + .8, 1)]), c1(t, [(g0 + .25, 0), (g1, 1, "in"), (g1 + .16, .95), (g1 + .32, 1)]), c1(t, [(g0 + .5, 0), (g1 + .35, 1, "in")]), c1(t, [(3.05, 0), (3.6, .10), (4.55, 1, "in"), (4.72, .93), (4.9, 1)]); mixd = lambda q, w, z: np.asarray(q, float) * (1 - w) + np.asarray(z, float) * w; r = c1(t, [(0, 0), (.5, .35), (1.15, 1), (g0 - .1, .95), (g0 + .4, 0, "in"), (T, 0)]); w = float(ease(t, .4, .7) * (1 - ease(t, g0 - .1, g0 + .2))) * np.sin(t * 13)
        fl = float(ease(t, .4, .8) * (1 - ease(t, 3.4, 4.6))); g = c1(t, [(0, 4), (.5, 40), (1.1, 70), (g0 + .4, 46), (3.0, 60), (4.8, 34), (T, 30)])
        return S(mixd((17 * r + w, 5 * r, 3 * w), a, end["front"]), mixd((0, .72 * r, .25 * r), b, (0, y0 + .08, .5)), mixd((11 * r, 4 * r, 0), b, end["Front"]), mixd((24 * r + 2 * w, 8 * r, 4 * w), a, end["Head"]), mixd((-4 * r, -5 * r, 0), b, end["Rear"]), mixd((-3 * r, -7 * r, 0), c, end["Stalk"]), mixd((-6 * r + c1(t, [(g0, 0), (g1, 10), (g1 + .5, -8), (3.4, 0)]), -8 * r, 4 * w + c1(t, [(g1, 0), (g1 + .4, -7), (3.3, 0)])), e, end["Blade"]), whisk=c1(t, [(0, 0), (.6, -22), (1.2, 8), (g0 + .3, 26), (T, 0)]) + 5 * w, gill=(g + 14 * fl * np.sin(t * 17), g + 14 * fl * np.sin(t * 17 + .9)))
    def feet(l, t): fr = "Front" in l["name"]; k = float(ease(t, g0 + .05, g0 + .55) if fr else ease(t, g0 + .45, g1 + .05)); return np.array([l["side"] * (.36 if fr else .5) * k, 0, (-.15 if fr else .30) * k]), 0, -l["side"] * 14 * k
    A, miss = bake(rig, "death", T, motion.grid(T, (0, .5), (.4, 1.8), (g0, g1 + .4), (4.0, 5.0), n=64), move, feet, guard="trunk", holds=True, legsGiveWay=round(g0 + .05, 3), events=[dict(t=round(g0 + .45, 3), name="ChinDown"), dict(t=g1, name="BodyDown"), dict(t=4.55, name="TailDown"), dict(t=4.8, name="FadeGlow"), dict(t=T, name="End")]); say("death", miss); return A


def make_clips(rig): return dict(walk=walk, slam=None, sweep=None, stomp=None, bite=None, lunge=None, stagger=stagger, death=death, tail_whip=tail_whip, snout_drive=snout_drive)
