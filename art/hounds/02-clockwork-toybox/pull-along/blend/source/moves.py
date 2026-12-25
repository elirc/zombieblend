"""Pull-Along's clips.  The cart is the root.  The hind legs are one mechanism, bolted to the cart, that carries the body; the front paws are planted on the ground and haul.
The rope is simulated for every clip: it hangs from the rump, clears the cart and is dragged over the floor."""
import math
from kit import *

m_ = motion
Z = np.zeros(3)


# ---------------------------------------------------------------- the hind-leg mechanism
class Stand:
    """Hip position and pitch wanted, relative to the cart -> angles of the pivots at the ankle, the hock and the hip (both hind legs move as one)."""
    def __init__(self, rig):
        q = lambda n: np.array(rig.j[n]["pos"], float)[1:]; self.A, self.K, self.H = q("LeftHindLower"), q("LeftHindUpper"), q("Hips"); self.v1, self.v2 = self.K - self.A, self.H - self.K; self.L1, self.L2 = np.linalg.norm(self.v1), np.linalg.norm(self.v2)
        f = lambda v: math.atan2(v[1], v[0]); self.f = f; d = self.H - self.A; self.sg = 1 if (f(self.v1) - f(d) + math.pi) % (2 * math.pi) - math.pi > 0 else -1

    def __call__(self, fwd=0.0, up=0.0, pitch=0.0, yaw=0.0, roll=0.0):
        f, w = self.f, lambda x: (x + math.pi) % (2 * math.pi) - math.pi; d = self.H + np.array([up, -fwd]) - self.A; D = float(np.clip(np.linalg.norm(d), abs(self.L1 - self.L2) * 1.05 + .05, (self.L1 + self.L2) * .999)); d = d / np.linalg.norm(d) * D
        a = math.acos(np.clip((self.L1 ** 2 + D * D - self.L2 ** 2) / (2 * self.L1 * D), -1, 1)); p1 = f(d) + self.sg * a; a1 = w(p1 - f(self.v1)); K = np.array([math.cos(p1), math.sin(p1)]) * self.L1; a2 = w(f(d - K) - f(self.v2) - a1); a1, a2 = math.degrees(a1), math.degrees(a2)
        return dict(LeftHindLower=(a1, 0, 0), RightHindLower=(a1, 0, 0), LeftHindUpper=(a2, 0, 0), RightHindUpper=(a2, 0, 0), Hips=(pitch - a1 - a2, yaw, roll))


def go(rig, travel, splay=None):
    """Wheel channels for a cart that has moved `travel` studs forward."""
    return {w["joint"]: (-math.degrees(travel / w["radius"]), 0, (splay or {}).get(w["joint"], 0) * w["side"]) for w in rig.wheels}


# ---------------------------------------------------------------- the rope
def rope(rig, A, cycles=3, hz=90, tight=14):
    """Verlet rope in the creature's own space over a floor that slides back at the walking speed.  Writes the angles of Rope1..4 and Handle into the clip."""
    N = ["Rope1", "Rope2", "Rope3", "Rope4"]; P0 = np.array([rig.j[n]["pos"] for n in N] + [rig.rope_end], float); R0 = np.diff(P0, axis=0); L = np.linalg.norm(R0, axis=1); T = A["length"]; dt = 1 / hz; n = int(round(T / dt)); dt = T / n; sp = A.get("groundSpeed", 0.0); loop = A["loop"]
    keys = np.array(A["times"]); back, top = rig.cart_back, rig.cart_top; W = [rig.solve(*m_.sample(A, min(i * dt, T - 1e-6) if loop else i * dt)) for i in range(n + 1)]; anchor = [(w["Hips"] @ np.append(P0[0], 1))[:3] for w in W]; cart = [w["Cart"] for w in W]; p = P0 + (anchor[0] - P0[0]) * np.linspace(1, 0, 5)[:, None]; q = p.copy(); rec = {}
    low = np.array([.2, .2, .2, .2, .30])
    for c, i in [(-1, 0)] * (0 if loop else hz) + [(c, i) for c in range(cycles if loop else 1) for i in range(n + 1)]:
            if loop and c and i == 0: rec[0] = p.copy(); continue
            vel = (p - q); vel = np.clip(vel, -.10, .10) * [.90, .97, .955]; vel[1:, 0] += (P0[1:, 0] - p[1:, 0]) * .004; ground = p[:, 1] <= low + .015; vel[ground] = vel[ground] * [.10, 1, .10] + np.array([0, 0, sp * dt]) * .90; q = p.copy(); p = p + vel + np.array([0, -32 * dt * dt, 0]) * (1 if c >= 0 else 1)
            Ci = np.linalg.inv(cart[i])
            for _ in range(tight):
                p[0] = anchor[i]
                for k in range(4):
                    d = p[k + 1] - p[k]; e = np.linalg.norm(d); g = (e - L[k]) / max(e, 1e-9); w0 = 0 if k == 0 else .5; p[k] += d * g * w0; p[k + 1] -= d * g * (1 - w0)
                u = p @ Ci[:3, :3].T + Ci[:3, 3]; b = (u[:, 1] < top + .3) & (u[:, 2] < back) & (np.arange(5) > 1)
                slope = 5.72 + (7.4 - u[:, 1]) * .42; b2 = (u[:, 1] >= top + .3) & (u[:, 1] < 7.3) & (u[:, 2] < slope) & (np.arange(5) > 0); u[b2, 2] = slope[b2]; b2 |= b
                if b2.any(): u[b, 2] = back; b = b2; C = cart[i]; p[b] = (u @ C[:3, :3].T + C[:3, 3])[b]
                p[:, 1] = np.maximum(p[:, 1], low)
            rec[i] = p.copy()
    if loop: rec[0] = rec[n].copy()
    flat = lambda d: (lambda f: np.stack([np.cross([0, 1.0, 0], -f), np.cross(-f, np.cross([0, 1.0, 0], -f)), -f], 1))(d / np.linalg.norm(d))

    def basis(d):
        d = d / np.linalg.norm(d); x = np.cross(d, [0, 1.0, 0]); x = x / max(np.linalg.norm(x), 1e-6); x = x if x[0] >= 0 else -x; return np.stack([x, np.cross(x, d) * -1, d], 1)
    out = {k: [] for k in N}
    for t in keys:
        f = min(t / dt, n); i = min(int(f), n - 1); u = f - i; q = rec[i] * (1 - u) + rec[i + 1] * u; par = rig.solve(*m_.sample(A, min(t, T - 1e-6)))["Hips"][:3, :3]
        for k, name in enumerate(N):
            d = q[k + 1] - q[k]; d = d / np.linalg.norm(d); r = R0[k] / L[k]
            if k >= 3: R = basis(d) @ basis(r).T
            else: a = par @ r; x = np.cross(a, d); s = np.linalg.norm(x); R = (axis_rot(x / s, math.degrees(math.atan2(s, a @ d))) if s > 1e-7 else np.eye(3)) @ par
            e = to_euler(par.T @ R); last = np.array(out[name][-1] if out[name] else Z); out[name].append(min((c - 360 * np.round((c - last) / 360) for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180]))), key=lambda c: float(np.abs(c - last).sum()))); par = R
    for k in N:
        A["joints"][k] = [[round(float(z), 2) + 0.0 for z in row] for row in out[k]]
    if loop:
        for k in N: A["joints"][k][-1] = list(A["joints"][k][0])
    return A


# ---------------------------------------------------------------- clips
def walk(rig, speed=2.0):
    """Reaches out, digs in and drags the cart after itself.  One turn of the wheels is two pairs of steps; the cart lurches with every haul."""
    st = Stand(rig); r = rig.wheels[0]["radius"]; D = 2 * math.pi * r; T = D / speed; G = T / 2; duty = .57; sw = speed * G * duty; amp = .20

    def make(sink, reach):
        def body(t):
            a = 2 * math.pi * t / G; surge = amp * (math.sin(2 * a - .9) + math.sin(.9)); d = dict(pos=(.05 * math.sin(a), 0, -surge), rot=(.7 * math.sin(2 * a + .4), .8 * math.sin(a), .8 * math.sin(a + .5)), **go(rig, speed * t + surge))
            d.update(st(.16 * math.sin(2 * a - .1), -.20 - sink + .13 * math.cos(2 * a - 2.4), -1.5 + 2.2 * math.sin(2 * a - .3), -1.6 * math.cos(a), 1.6 * math.sin(a + .3)))
            d.update(Spine=(-1.5 + 2.4 * math.sin(2 * a - .9), -5.5 * math.cos(a + .1), -2.8 * math.sin(a + .2)), Neck=(-9 + 6.0 * math.sin(2 * a - 1.3), 3.0 * math.cos(a), 1.5 * math.sin(a)), Head=(5 - 6.0 * math.sin(2 * a - 1.8), 3.5 * math.cos(a - .5), 4.0 * math.sin(a - .3)), Jaw=(-6 - 6 * (1 + math.sin(2 * a - 2.6)), 0, 0), Tail=(4 * math.sin(2 * a - 1), 9 * math.sin(a - .8), 0), FrontAxle=(0, 0, .8 * math.sin(3 * a)), RearAxle=(0, 0, 1.2 * math.sin(3 * a + 2)))
            return d
        return bake(rig, "walk", T, np.linspace(0, T, 57), body, lambda l, t: m_._step(rig, l, t, G, sw, duty, 1.15, 16, -.10), True, groundSpeed=round(speed, 3), stridePerCycle=round(D, 3), dutyFactor=duty, events=[dict(t=round(((l["phase"] + k) % 2) * G, 3), name="PawDown", part=l["part"]) for k in (0, 1) for l in rig.legs])
    return rope(rig, m_.fit(make, rig, "walk"))


def two(rig, l, a, b, d=.10): return (a, b) if l["side"] > 0 else (a + d, b + d)


def bite(rig, p=1.0):
    """Rolls back, rears up on the cart with both paws in the air and the mouth splitting open, then the whole toy comes down: paws, chest and jaws together."""
    st = Stand(rig); T = 5.2 * p; up, hit = 2.15 * p, 2.52 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        def move(t):
            q = tracks(t, x=k([(0, 0), (.95, -1.15), (2.15, -1.35), (2.52, 1.75 * rc, "in"), (2.75, 1.60 * rc), (3.5, 1.55 * rc), (5.0, 0), (5.2, 0)]), hip=k([(0, (0, -.15 - sink, 0)), (.95, (-.35, -.95, 5)), (1.75, (-.55, -.40, 21)), (2.15, (-.60, -.30, 24)), (2.50, (.45, -.70 - sink, -7), "in"), (2.75, (.35, -.95 - sink, -5)), (3.5, (.25, -.80 - sink, -4)), (5.2, (0, -.15 - sink, 0))]),
                       Spine=k([(0, 0), (.95, 3), (1.75, 9), (2.15, 11), (2.50, -9, "in"), (3.5, -7), (5.2, 0)]), Neck=k([(0, -7), (.95, 6), (1.75, 5), (2.15, 4), (2.40, 0), (2.54, -18), (3.5, -15), (5.2, -7)]), Head=k([(0, 4), (.95, 5), (1.75, -16), (2.15, -25), (2.36, 10), (2.54, 2), (2.9, -2), (3.5, 1), (5.2, 4)]), Jaw=k([(0, -8), (.6, -14), (1.6, -32), (2.15, -40), (2.42, -50), (2.54, -1), (3.4, -1), (4.2, -12), (5.2, -8)]), Tail=k([(0, 0), (1.2, 16), (2.15, 24), (2.55, -26, "in"), (2.8, 6), (3.1, -5), (5.2, 0)]))
            x = q.pop("x")[0]; h = q.pop("hip"); shake = 1.1 * math.sin(t * 38) * ease(t, 1.2 * p, 1.6 * p) * (1 - ease(t, 2.10 * p, 2.16 * p)); w = 6.5 * math.sin((t - 2.6 * p) * 15) * ease(t, 2.58 * p, 2.66 * p) * (1 - ease(t, 3.0 * p, 3.5 * p)); jolt = bump(t, 2.52 * p, 2.72 * p)
            q.update(st(h[0], h[1], h[2] + shake)); q["Head"] = q["Head"] + [0, .5 * w, w]; q["Neck"] = q["Neck"] + [0, .4 * w, 0]; q.update(pos=np.array([0, 0, -x]), rot=np.array([1.2 * jolt, 0, 0]), **go(rig, x)); return q

        def feet(l, t):
            d = 0 if l["side"] > 0 else .06; q = curve_(t / p, [(0, (0, 0, 0)), (1.25 + d, (0, 0, 0)), (1.75 + d, (.10, 0, .45)), (2.12, (.14, 0, .95)), (2.35, (.05, 0, -1.45 * rc)), (3.45 + 4 * d, (.05, 0, -1.45 * rc)), (4.15 + 4 * d, (0, 0, 0))]); q = q + [0, .6 * bump(t / p, 3.45 + 4 * d, 4.15 + 4 * d) + curve_(t / p, [(1.0 + d, 0), (1.75 + d, 2.6), (2.15, 3.3), (2.50, 0, "in")])[0], 0]; q[0] *= l["side"]
            return q, float(curve_(t / p, [(1.2 + d, 0), (1.65 + d, -24), (2.12, -34), (2.40, 0)])[0])
        return bake(rig, "walk", T, m_.grid(T, (up, 2.75 * p), (3.45 * p, 4.4 * p), hit), move, feet, windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(2.44 * p, 3), round(2.68 * p, 3)], events=[dict(t=round(.2 * p, 3), name="Creak"), dict(t=round(1.0 * p, 3), name="RearUp"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = rope(rig, m_.fit(make, rig, "bite")); return m_.mark_hit(rig, A, hit, ["Head", "Jaw"])


curve_ = m_.curve


def howl(rig, p=1.0):
    """Sinks back on to the cart, throws its head up and rattles its jaw; the cart rocks under it."""
    st = Stand(rig); T = 5.4 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        def move(t):
            u = t / p; on = ease(u, 1.25, 1.6) * (1 - ease(u, 3.6, 4.0)); x = float(curve_(u, [(0, 0), (1.3, -.35), (3.8, -.35), (5.2, 0)])[0]) + .10 * math.sin(u * 5.2) * on; rat = 7 * math.sin(t * 27) * on
            q = tracks(t, hip=k([(0, (0, -.15 - sink, 0)), (.5, (.1, -.40, -4)), (1.4, (-.30, -1.45, 10)), (3.8, (-.30, -1.40, 10)), (5.4, (0, -.15 - sink, 0))]), Spine=k([(0, 0), (.5, -3), (1.4, 5), (3.8, 5), (5.4, 0)]), Neck=k([(0, -7), (.5, -15), (1.45, 30), (3.8, 28), (5.4, -7)]), Head=k([(0, 4), (.5, -4), (1.5, 29), (3.8, 27), (5.4, 4)]), Jaw=k([(0, -8), (.5, -4), (1.5, -36), (3.6, -33), (4.2, -8), (5.4, -8)]), Tail=k([(0, 0), (.5, 8), (1.5, -20), (3.8, -18), (5.4, 0)]))
            h = q.pop("hip"); q.update(st(*h)); q["Jaw"] = q["Jaw"] + [rat, 0, 0]; q["Head"] = q["Head"] + [0, 0, 2.2 * math.sin(u * 2.6) * on]; q.update(pos=np.array([0, 0, -x]), rot=Z, **go(rig, x)); return q
        return bake(rig, "walk", T, m_.grid(T, (1.2 * p, 4.0 * p), n=44), move, lambda l, t: (Z, 0), events=[dict(t=round(1.4 * p, 3), name="HowlStart"), dict(t=round(3.8 * p, 3), name="HowlEnd")])
    return rope(rig, m_.fit(make, rig, "howl"))


def _touch(rig, pose, root, joint, parts, lo, hi):
    """Angle of `joint` about x at which its parts just rest on the floor."""
    a0 = np.array(pose.get(joint, Z), float); f = lambda x: (pose.__setitem__(joint, a0 + [x, 0, 0]), m_._low(rig, rig.solve(pose, root), parts))[1]
    for _ in range(16):
        mid = (lo + hi) / 2
        if f(mid) > 0: hi = mid
        else: lo = mid
    pose[joint] = a0; return (lo + hi) / 2


def death(rig, p=1.0):
    """The front wheels fold out flat, then the back ones; the cart drops, the hind legs fold on to it, the front half slumps to the floor and the head follows."""
    st = Stand(rig); T = 5.6 * p; r = rig.wheels[0]["radius"]; th = .34; base = abs(rig.at("FrontAxle")[1] - rig.at("RearAxle")[1]); k = lambda q: [(a * p, *b) for a, *b in q]; give = .85
    high = lambda s: r * math.cos(math.radians(s)) + th * math.sin(math.radians(s)) if s > .5 else r
    F1, F2, B1, B2 = (lambda t: float(curve_(t / p, [(.85, 0), (1.35, 90, "in"), (1.50, 84), (1.65, 90)])[0])), (lambda t: float(curve_(t / p, [(1.0, 0), (1.45, 90, "in"), (1.58, 85), (1.7, 90)])[0])), (lambda t: float(curve_(t / p, [(1.55, 0), (2.0, 90, "in"), (2.12, 85), (2.25, 90)])[0])), (lambda t: float(curve_(t / p, [(1.65, 0), (2.10, 90, "in")])[0]))
    fall = lambda t: float(curve_(t / p, [(1.05, 0), (2.25, 1, "in"), (2.42, .955), (2.6, 1)])[0]); nod = lambda t: float(curve_(t / p, [(1.9, 0), (2.75, 1, "in"), (2.92, .93), (3.1, 1)])[0]); end = {}

    def cart(t):
        a, b, c, d = F1(t), F2(t), B1(t), B2(t); hf, hb = max(high(a), high(b)), max(high(c), high(d)); s = dict(RightFrontWheel=a, LeftFrontWheel=b, RightRearWheel=c, LeftRearWheel=d); x = float(curve_(t / p, [(0, 0), (.45, -.45), (1.3, -.30), (2.2, -.10), (5.6, -.10)])[0]); tilt = math.degrees(math.atan2(hf - hb, base)); y = -m_._low(rig, rig.solve(go(rig, x, s), ((0, 0, -x), (tilt, 0, 0))), [w["part"] for w in rig.wheels]) if getattr(rig, "hull", None) else 0; return s, tilt, x, y

    def move(t):
        s, tilt, x, y = cart(t); u, n = fall(t), nod(t); q = tracks(t, hip=k([(0, (0, -.15, 0)), (.4, (-.4, -.35, 9)), (.85, (.0, -.45, 2)), (5.6, (.0, -.45, 2))]), Neck=k([(0, -7), (.35, 14), (.9, 4), (1.4, 12), (5.6, 12)]), Head=k([(0, 4), (.35, 20), (.9, 8), (1.4, (8, 0, 6)), (5.6, (8, 0, 6))]), Jaw=k([(0, -8), (.35, -44), (.9, -20), (1.4, -34), (2.7, -16, "in"), (2.95, -26), (3.2, -20), (5.6, -20)]), Tail=k([(0, 0), (.35, 22), (1.3, -8), (1.5, 12), (2.25, 18), (3.0, (52, 0, 0), "in"), (3.2, (45, 0, 0)), (3.45, (50, 0, 0)), (5.6, (50, 0, 0))]), Spine=k([(0, 0), (.35, 5), (.85, -2), (5.6, -2)]))
        h = q.pop("hip"); h = h * (1 - u) + np.array(end.get("hip", (.25, -1.55, -9))) * u; q.update(st(h[0], h[1], h[2] - tilt * (1 - u) * .5, 0, 2.5 * u)); q["Spine"] = q["Spine"] * (1 - u) + np.array([end.get("Spine", -10), 2.0, 2.0]) * u; q["Neck"] = q["Neck"] * (1 - n) + np.array([end.get("Neck", -20), 7.0, 0]) * n; q["Head"] = q["Head"] * (1 - n) + np.array([end.get("Head", 0), 8.0, 23.0]) * n
        q.update(pos=np.array([0, y, -x]), rot=np.array([tilt, 0, 0]), **go(rig, x, s)); return q

    def feet(l, t):
        u = fall(t); return np.array([l["side"] * .30, 0, -.80]) * u, 0, -14 * l["side"] * u, end.get("swivel", 30) * l["side"] * u
    if getattr(rig, "hull", None):                                                       # find the angles at which chest and chin come to rest on the floor
        rp, rr, pose = m_.spread(rig, move, T, T, False); a = _touch(rig, pose, (rp, rr), "Spine", ["Chest"], -30, 25); end["Spine"] = float(np.clip(-10 + a, -31, 20)); pose["Spine"] = np.array([end["Spine"], 2.0, 2.0])
        a = _touch(rig, pose, (rp, rr), "Neck", ["Head", "Jaw", "Neck"], -45, 40); end["Neck"] = float(np.clip(-20 + a, -60, 40))
    ev = [dict(t=round(1.35 * p, 3), name="FrontWheelsBreak"), dict(t=round(2.05 * p, 3), name="CartHitsGround"), dict(t=round(2.25 * p, 3), name="BodyDown"), dict(t=round(2.75 * p, 3), name="HeadDown"), dict(t=round(3.4 * p, 3), name="FadeGlow")]
    A, miss = bake(rig, "walk", T, m_.grid(T, (.8 * p, 3.1 * p), n=44), move, feet, holds=True, legsGiveWay=round(give * p, 3), events=ev); return rope(rig, A)
