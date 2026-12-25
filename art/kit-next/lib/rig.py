"""Rigs: named joints, sizes and ready-made skeletons (plain numpy).

You place joints in BLENDER axes (+Z up, faces +Y, left = -X, studs).  Internally and in the JSON everything is in ROBLOX axes
(x right, y up, z back; the creature faces -Z).  Angles are degrees in CFrame.Angles order: R = Rx * Ry * Rz.
Signs: +x swings a hanging limb forward and tips a body back; +y turns to its left; +z lifts the RIGHT arm out sideways.
World matrix of a part = world(parent part) * T(joint) * R(angles) * T(-joint); every part is at identity in the rest pose.
"""
from sdf import *


def b2r(p): p = np.asarray(p, float); return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)
def r2b(p): p = np.asarray(p, float); return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


C_BR = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])          # Blender -> Roblox, 4x4


def euler(a):
    x, y, z = np.radians(a); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return np.array([[cy * cz, -cy * sz, sy], [cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy], [sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy]])


def to_euler(R):
    return np.degrees([np.arctan2(-R[1, 2], R[2, 2]), np.arcsin(np.clip(R[0, 2], -1, 1)), np.arctan2(-R[0, 1], R[0, 0])])


def mat(R, t=(0, 0, 0)):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M


def about(R, p):
    """Rotation R about the point p, as a 4x4."""
    p = np.asarray(p, float); return mat(R, p - R @ p)


def axis_rot(u, deg):
    u = np.asarray(u, float); a = np.radians(deg); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


FREE = dict(x=(-60, 60), y=(-45, 45), z=(-45, 45))


class Rig:
    """joints: list of dict(name, parent, part, pos (Roblox axes), limits, r, dangle, open).
    legs, arms, heads, wheels: the lists the clips work from.  size: the numbers the skeleton was built with.
    clips: clips it brings along.  stands: parts besides the feet that hold it up in the walk."""
    def __init__(self, base, H, joints=()):
        self.base, self.H = base, float(H); self.j, self.order, self.legs, self.arms, self.heads, self.wheels, self.ropes, self.size = {}, [], [], [], [], [], [], {}
        self.clips, self.stands = {}, []                                                 # clips the rig brings along, as in Creature(clips=...); parts besides the feet that it stands on in the walk (fists, a cane): the check looks whether they slide
        for q in joints: self.j[q["name"]] = dict(q); self.order.append(q["name"])

    # ---- editing (Blender axes)
    def add(self, name, parent, at, part=None, limits=None, r=.3, dangle=None, open=False, level=False):
        """Add or replace a joint.  part: the mesh it moves (same name by default).  r: radius of the overlap ball that keeps the joint closed.
        dangle: dict(stiff=1..8 swings per second, damp=.1..1, hang=0..1, max=degrees) makes it swing by itself in every clip.  hang=1 keeps the direction you sculpted however the body tips (plumb=True: always straight down).
        Swinging parts are turned out of the trunk and the legs; dangle=dict(clear=False) lets them pass through.
        level=True keeps it upright however the body tilts (skirt hems, trays, lanterns).
        open=True skips the "joint must be covered" check (wheels on axles, puppets on strings, floating things)."""
        assert parent is None or parent in self.j, self._no_joint(parent)
        self.j[name] = dict(name=name, parent=parent, part=part or name, pos=[round(float(x), 4) for x in b2r(at)], limits={**FREE, **(limits or {})}, r=float(r), dangle=dangle, open=open, level=level)
        if name not in self.order: self.order.append(name)
        return self

    def rope(self, name, parent, pts, r=.15, open=False, load=None, hold=None, flat=False, thick=None, top=11, guide=None, home=True):
        """A rope, chain or net train that is dragged along: one joint per point of pts except the last, which is its free end.  Joints and parts are called <name>1, <name>2 ...  The clips simulate it: it hangs, slides over the floor and follows (motion.drag).
        cr.rope(name, r) models it as a plain rope; for anything else (chain, net, planks) add each part between its two points yourself.  Leave some slack, and let the last pieces lie on the floor.  r: joint radius.  open=True: loose links that do not have to cover their joints.
        load: something heavy at the free end (a ball, a buoy, a bell), as a weight compared with one link (10 is an anchor) or dict(weight=10, r=.6), r being its size, which keeps it on the floor and not in it.  Model it on the last joint.
        hold: the far end is held as well: a part ("RightHand", at the last point of pts), or (part, point).  The rope hangs between the two and needs some slack.
        flat: a net, a carpet, a strip: the side that faces up in the sculpt stays up on the floor.  thick: half its thickness, when the measured one is wrong.  top: the fastest any link may move, studs per second; a whip needs 60 or more.
        guide: function(clip, t) -> None or {link number (0 = the hook, len(pts) - 1 = the end): point}, in Blender axes: takes the rope through those points at that moment (a whip that is thrown, a rope that is grabbed).
        home: every clip begins in the first pose of the walk and brings the rope back to it at the end (not in a death).  home=.8: within that many seconds."""
        P = [np.asarray(p, float) for p in pts]; N = ["%s%d" % (name, i + 1) for i in range(len(P) - 1)]
        for i, n in enumerate(N): self.add(n, N[i - 1] if i else parent, P[i], limits=dict(x=(-360, 360), y=(-360, 360), z=(-360, 360)), r=r, dangle=dict(rope=True, clear=False), open=open)
        assert hold is None or (hold if isinstance(hold, str) else hold[0]) in self.parts, "rope %s: there is no part %s to hold its end" % (name, hold); hold = None if hold is None else (hold, P[-1]) if isinstance(hold, str) else hold
        self.ropes.append(dict(name=name, joints=N, end=[float(x) for x in b2r(P[-1])], load=None if load is None else dict(dict(weight=10.0, r=None), **(load if isinstance(load, dict) else dict(weight=float(load)))), hold=None if hold is None else (hold[0], [float(x) for x in b2r(hold[1])]), flat=flat, thick=thick, top=float(top), guide=guide, home=home)); return self

    def wheel(self, name, parent, at, radius, r=.2):
        """A wheel that rolls with the body in every clip.  at: its hub; it turns about x and stands on the floor when at[2] = radius."""
        self.add(name, parent, at, limits=dict(x=(-3600, 3600), y=(0, 0), z=(0, 0)), r=r, open=True); self.wheels.append(dict(joint=name, part=name, radius=float(radius))); return self

    def drop(self, name):
        """Remove a joint and everything below it."""
        for k in [q for q in self.order if self.j[q]["parent"] == name]: self.drop(k)
        self.order.remove(name); del self.j[name]
        self.legs = [q for q in self.legs if name not in (q["up"], q["low"], q["foot"])]; self.arms = [q for q in self.arms if name not in (q["sh"], q["el"], q["wr"])]; self.wheels = [q for q in self.wheels if q["joint"] != name]; self.ropes = [q for q in self.ropes if name not in q["joints"]]
        for h in self.heads:
            for k in list(h):
                if h[k] == name: h[k] = None
        self.heads = [h for h in self.heads if h.get("head") or h.get("neck")]; return self

    def at(self, name):
        """Joint position in Blender axes, ready to sculpt around."""
        assert name in self.j, self._no_joint(name)
        return r2b(self.j[name]["pos"]).astype(F)

    def _no_joint(self, name):
        on = next((j for j in self.order if self.j[j]["part"] == name), None); return "there is no joint %s.  %s" % (name, "The part %s hangs on the joint %s" % (name, on) if on else "The joints are " + " ".join(self.order))

    def move(self, name, at=None, by=(0, 0, 0), children=False):
        """Put a joint somewhere else (Blender axes), at a point or by a distance.  children=True takes everything below it along.  The hinge of a leg is worked out again, unless you gave it yourself."""
        p = (self.at(name) if at is None else np.asarray(at, float)) + np.asarray(by, float); d = p - self.at(name); self.j[name]["pos"] = [round(float(x), 4) for x in b2r(p)]
        if children:
            for k in self.order:
                if self.j[k]["parent"] == name: self.move(k, by=d, children=True)
        for l in self.legs:
            if name not in (l["up"], l["low"], l["foot"]) or not l.get("found") or l["hinge"] != l["found"]: continue      # a hinge that was given, or set by hand since, stays
            h, plain = _hinge(self.H, *(np.array(self.j[l[k]]["pos"], float) for k in ("up", "low", "foot"))); l["hinge"] = l["found"] = [float(x) for x in h]
            for k, a, b in zip(("up", "low", "foot"), PLAIN, WIDE) if l["kit_limits"] else ():
                if self.j[l[k]]["limits"] == {**FREE, **(b if plain else a)}: self.j[l[k]]["limits"] = {**FREE, **(a if plain else b)}
        return self

    def limit(self, name, **ax): self.j[name]["limits"] = {**self.j[name]["limits"], **ax}; return self

    def kids(self, part):
        """Joints whose parent is the joint of this part."""
        n = self.by_part[part]; return [k for k in self.order if self.j[k]["parent"] == n]

    @property
    def by_part(self): return {self.j[n]["part"]: n for n in self.order}

    @property
    def parts(self): return [self.j[n]["part"] for n in self.order]

    def balls(self, part, k=1.0, names=False):
        """Spheres at the part's own joint and at its children's joints: union these in and the joint cannot open.  -> [(centre, radius)], with names=True [(centre, radius, joint)]"""
        js = [self.by_part[part]] + self.kids(part); js = [j for j in js if not self.j[j]["open"] and (self.j[j]["parent"] is not None)]
        out = []
        for c, r, j in ((self.at(j), self.j[j]["r"] * k, j) for j in js):                          # two children at one point with one size need one ball, not two that coincide
            if not any(np.abs(c - d).max() < .004 and abs(r - e) < .004 for d, e, _ in out): out.append((c, r, j))
        return out if names else [q[:2] for q in out]

    # ---- maths
    def solve(self, pose, root=((0, 0, 0), (0, 0, 0))):
        """pose {joint: (rx, ry, rz)} -> {part: 4x4 world matrix in Roblox axes}"""
        W = {}
        for n in self.order:
            q = self.j[n]; a = pose.get(n, (0, 0, 0))
            if q["parent"] is None: M = mat(np.eye(3), root[0]) @ about(euler(np.asarray(root[1], float) + np.asarray(a, float)), q["pos"])
            else: M = W[self.j[q["parent"]]["part"]] @ about(euler(a), q["pos"])
            W[q["part"]] = M
        return W

    def check_limits(self, anims):
        bad = []
        for an, A in anims.items():
            for n, ks in A["joints"].items():
                k = np.array(ks); L = self.j[n]["limits"]; more = A.get("askedFor", {}).get(n, {})
                for i, ax in enumerate("xyz"):
                    lo, hi = L[ax]
                    if k[:, i].min() < lo - .06 or k[:, i].max() > hi + .06: bad.append("%s: %s %s reaches %.0f..%.0f, limit %g..%g%s" % (an, n, ax, k[:, i].min(), k[:, i].max(), lo, hi, "; the pose asks for %d..%d, and the clip was cut off there" % tuple(more[ax]) if ax in more else ""))
        return bad


# ---------------------------------------------------------------- building blocks
BIG = dict(x=(-88, 88), y=(-40, 40), z=(-74, 74)); HINGE = dict(x=(-130, 130), y=(-6, 6), z=(-6, 6)); FOOT = dict(x=(-125, 125), y=(-60, 60), z=(-74, 74))      # wide enough to fold up under a body that lies on the floor
PLAIN = (BIG, HINGE, FOOT); WIDE = (dict(x=(-140, 140), y=(-75, 75), z=(-140, 140)),) * 3      # limits of a leg that bends straight ahead, and of one whose knee points to the side


def _hinge(H, a, b, c):
    """The axis a knee bends round, from hip, knee and ankle (Roblox axes).  -> axis, True if it is simply the sideways one"""
    h = np.cross(b - a, c - b); h[1] = 0; n = np.linalg.norm(h); out = a + b + c; out = np.array([out[0], 0, out[2]]); h = h / n if n > .02 * H else np.array([1.0, 0, 0]); h = h * (np.sign(h[0]) if abs(h[0]) > .2 else np.sign(h @ np.cross([0, 1, 0], out)) or 1); plain = abs(h[0]) > .95; return (np.array([1.0, 0, 0]) if plain else h), plain


def add_leg(rig, name, parent, hip, knee, ankle, r=(.4, .33, .28), toe=None, foot="Foot", up="Upper", low="Lower", phase=0.0, limits=None, hinge=None, guess=False):
    """Three-piece leg.  phase: where in the walk cycle (0..1) it lands.
    toe: how far ahead of the ankle the foot rolls, which is the front edge of what touches the floor.  Leave it out and it is measured from the sculpted foot (motion.measure_toes); too short a value makes a planted foot slide.  guess=True: toe is only for the time before there is a foot.
    hinge: the axis the knee bends round, in Blender axes; worked out from the three joints when left out, and again when rig.move changes them.  Nearly straight legs should pass hinge=(1, 0, 0), or a small sideways offset turns the knee."""
    H, K, A = (np.asarray(p, float) for p in (hip, knee, ankle)); h, plain = _hinge(rig.H, b2r(H), b2r(K), b2r(A))
    if hinge is not None: h = unit(b2r(hinge)).astype(float); plain = abs(h[0]) > .95; h = np.array([1.0, 0, 0]) if plain else h
    L = limits or (PLAIN if plain else WIDE)
    rig.add(name + up, parent, H, limits=L[0], r=r[0]); rig.add(name + low, name + up, K, limits=L[1], r=r[1]); rig.add(name + foot, name + low, A, limits=L[2], r=r[2]); h = [float(x) for x in h]; toe, guess = (1.0, True) if toe is None else (float(toe), guess)
    rig.legs.append(dict(name=name, up=name + up, low=name + low, foot=name + foot, part=name + foot, toe=toe, hinge=h, phase=phase, side=-1 if hip[0] < -.01 else 1 if hip[0] > .01 else 0, front=float(hip[1]), guess=toe if guess else None, found=h if hinge is None else None, kit_limits=limits is None)); return rig


def _top(H, head, hunch, neck):
    """Shoulder height that puts the top of the head exactly at H."""
    return H * (.95 - .148 * head + .075 * hunch - (.09 - .05 * hunch) * neck)


def add_arm(rig, side, parent, shoulder, elbow, wrist, r=(.55, .45, .38), names=None, lag=0.0, gain=1.0, splay=0.0):
    """Three-piece arm that hangs at rest.  side: -1 left, 1 right."""
    n = "Left" if side < 0 else "Right"; q = names or (n + "UpperArm", n + "LowerArm", n + "Hand"); z = (-30, 130) if side > 0 else (-130, 30)
    rig.add(q[0], parent, shoulder, limits=dict(x=(-80, 215), y=(-95, 95), z=z), r=r[0]); rig.add(q[1], q[0], elbow, limits=dict(x=(-8, 135), y=(-35, 35), z=(-12, 12)), r=r[1]); rig.add(q[2], q[1], wrist, limits=dict(x=(-75, 85), y=(-60, 60), z=(-50, 50)), r=r[2])
    rig.arms.append(dict(side=side, sh=q[0], el=q[1], wr=q[2], hand=q[2], lag=lag, gain=gain, splay=splay)); return rig


def add_head(rig, parent, neck, head, jaw=None, r=(.6, .5, .2), prefix="", lag=0.0, side=1, neck_part=True):
    """Neck, head and jaw.  neck=None gives a head straight on the parent.  prefix ("Left", "Right") allows several heads."""
    N = prefix + "Neck"; H = prefix + "Head"; J = prefix + "Jaw"
    if neck is not None: rig.add(N, parent, neck, limits=dict(x=(-65, 80), y=(-60, 60), z=(-35, 35)), r=r[0]); parent = N
    rig.add(H, parent, head, limits=dict(x=(-60, 65), y=(-60, 60), z=(-45, 45)), r=r[1])
    if jaw is not None: rig.add(J, H, jaw, limits=dict(x=(-55, 14), y=(-8, 8), z=(-8, 8)), r=r[2])
    rig.heads.append(dict(neck=N if neck is not None else None, head=H, jaw=J if jaw is not None else None, lag=lag, side=side)); return rig


# ---------------------------------------------------------------- 1, 2: four-legged
def quadruped(shoulder=4.3, length=1.0, width=1.0, leg=.72, hip=.95, neck=1.0, neck_up=0, head=1.0, heads=1, spread=1.0, stance="dog", tail=True, jaw=True, bulk=1.0, paw=1.0):
    """Dog skeleton.  All numbers are proportions except shoulder (height of the withers in studs).
    length, width: body multipliers.  leg: height of the shoulder joint / withers (.45 dachshund, .72 mastiff, .84 borzoi).  hip: hip height / shoulder-joint height (.7 hyena slope, 1.1 rump high).
    neck: neck length; neck_up: degrees raised (30 proud, -20 low slung).  head: head size.  heads=2 splits the neck, spread sets how far apart.
    stance: "dog" (hocks up), "bear" (flat hind feet), "column" (straight legs), "sprawl" (elbows out), "wheels" (stiff legs on wheels).
    Parts: Chest Hips Neck Head Jaw Tail, Left/Right + Front/Hind + Upper/Lower/Paw (wheels: + Leg/Wheel).  Two heads: LeftNeck LeftHead LeftJaw, RightNeck ..."""
    S = float(shoulder); X, Y = S * width, S * length; bl = leg * .50 * S; mid = (S + bl) / 2; g = Rig("quad", S); fz = leg * S; hz = fz * hip
    g.size = dict(shoulder=S, length=length, width=width, leg=leg, hip=hip, belly=bl, bulk=bulk, chest_y=.20 * Y, hip_y=-.34 * Y, head=.325 * S * head, paw=paw, stance=stance)
    g.add("Root", None, (0, .08 * Y, mid * .96), "Chest", dict(x=(-60, 60), y=(-180, 180), z=(-95, 95)), r=.2 * S); g.add("Spine", "Root", (0, -.09 * Y, mid * (.985 if hip > .85 else .93)), "Hips", dict(x=(-28, 28), y=(-20, 20), z=(-18, 18)), r=.17 * S * min(bulk, 1.2))
    nz = mid + .06 * S; a = np.radians(neck_up); n0 = .25 * S * neck; d = np.array([0, np.cos(a) * n0, np.sin(a) * n0 - .02 * S]); hs = S * head; jr = dict(r=(.15 * S * bulk, .115 * S * min(bulk, head ** .5), .046 * hs))
    for sx, pre, lag in ([(0, "", 0.0)] if heads == 1 else [(-1, "Left", 0.0), (1, "Right", .14)]):
        p = np.array([sx * .15 * S * spread * width, .345 * Y, nz]); q = p + d + [sx * .13 * S * spread, 0, 0]; add_head(g, "Root", p, q, q + np.array([0, .101, -.084]) * hs if jaw else None, prefix=pre, lag=lag, side=sx or 1, **jr)
    if tail: g.add("Tail", "Spine", (0, -.58 * Y, .985 * hz + .02 * S), limits=dict(x=(-60, 70), y=(-60, 60), z=(-30, 30)), r=.045 * S * bulk, dangle=dict(stiff=1.6, damp=.35, hang=0, max=35))
    if stance == "wheels":
        w = .17 * S
        for s, n in ((-1, "Left"), (1, "Right")):
            for e, y, par, z in (("Front", .25 * Y, "Root", fz), ("Hind", -.36 * Y, "Spine", hz)):
                g.add(n + e + "Leg", par, (s * .20 * X, y, z), limits=BIG, r=.1 * S * bulk); g.add(n + e + "Wheel", n + e + "Leg", (s * .30 * X, y, w * paw), limits=dict(x=(-400, 400), y=(0, 0), z=(0, 0)), open=True); g.wheels.append(dict(joint=n + e + "Wheel", part=n + e + "Wheel", radius=w * paw))
        return g
    an = .20 * fz; T = dict(dog=((.25, .115, .25), (-.34, -.21, -.45), .295), bear=((.25, .15, .24), (-.33, -.20, -.40), .20), column=((.24, .215, .235), (-.35, -.325, -.36), .20), sprawl=((.24, .17, .25), (-.33, -.25, -.42), .24))[stance]
    sw = dict(sprawl=(.20, .335, .345, .18, .325, .32)).get(stance, (.205, .235, .24, .175, .20, .19))
    for s, n in ((-1, "Left"), (1, "Right")):
        f, h = T[0], T[1]; ph = 0.0 if s < 0 else .5
        add_leg(g, n + "Front", "Root", (s * sw[0] * X, f[0] * Y, fz), (s * sw[1] * X, f[1] * Y, fz * .60), (s * sw[2] * X, f[2] * Y, an), (.105 * S * bulk, .08 * S * bulk, .068 * S * bulk), .22 * S * paw, "Paw", phase=(ph + .10) % 1, hinge=(1, 0, 0) if stance == "column" else None, guess=True)
        add_leg(g, n + "Hind", "Spine", (s * sw[3] * X, h[0] * Y, hz), (s * sw[4] * X, h[1] * Y, hz * (.60 if stance != "column" else .56)), (s * sw[5] * X, h[2] * Y, hz * T[2]), (.105 * S * bulk, .072 * S * bulk, .056 * S * bulk), (.245 if stance == "dog" else .21) * S * paw, "Paw", phase=ph, hinge=(1, 0, 0) if stance == "column" else None, guess=True)
    return g


# ---------------------------------------------------------------- upper body shared by every boss
def upper_body(g, parent, waist, top, shoulders, arm, arms=1, head=1.0, hunch=.5, jaw=False, bulk=1.0, neck_len=.5, prefix="", H=None):
    """Torso, head and arms on top of any base.  waist: joint position.  top: shoulder height.  shoulders: half width.  arm: arm length.  arms: pairs.
    To seat a rider on a quadruped: upper_body(rig, "Root", (0, .8, 6.5), 9.5, 1.6, 4, prefix="Rider", H=9).  H: the height a whole figure of that size would have; prefix goes in front of every part name."""
    H = H or g.H; w = np.asarray(waist, float); g.add(prefix + "Waist", parent, w, prefix + "UpperTorso", dict(x=(-65, 50), y=(-60, 60), z=(-30, 30)), r=.11 * H * bulk); hh = .074 * H * head
    nk = np.array([w[0], w[1] + (.02 + .12 * hunch) * H, top + (.050 - .075 * hunch) * H]); hd = nk + np.array([0, (.02 + .05 * hunch) * H, (.09 - .05 * hunch) * H * neck_len * 2 * .5]); g.size.update({prefix + k: q for k, q in dict(head=hh * 1.15, torso=(float(w[2]), float(top)), shoulders=shoulders, bulk=bulk, hunch=hunch, H=H).items()})
    add_head(g, prefix + "Waist", None if neck_len <= 0 else nk, hd if neck_len > 0 else nk, (hd if neck_len > 0 else nk) + np.array([0, .32, .34]) * hh * 1.15 if jaw else None, (.055 * H * bulk, .046 * H * max(head, .7), .017 * H * head), prefix=prefix)
    for i in range(arms):
        z = top - i * .42 * (top - w[2]); x = shoulders * (1 - .10 * i); L = arm * (1 - .12 * i)
        for s, n in ((-1, "Left"), (1, "Right")):
            t = "" if i == 0 else str(i + 1); o = s * L; sh = (s * x, w[1] - .04 * i, z); el = (s * x + o * .13, w[1] - .012 * L - .04 * i, z - L * .55); wr = (s * x + o * .15, w[1] + .03 * L - .04 * i, z - L)
            add_arm(g, s, prefix + "Waist", sh, el, wr, tuple(q * H * bulk * (1 - .15 * i) for q in (.052, .045, .036)), tuple(prefix + n + q + t for q in ("UpperArm", "LowerArm", "Hand")), .14 * i, .8 if i else 1.0, 15 * i)
    return g


# ---------------------------------------------------------------- 3: humanoid
def humanoid(height=11.0, shoulders=1.0, legs=.36, arms=1.0, hunch=.5, head=1.0, stance=1.0, jaw=False, bulk=1.0, pairs=1, foot=1.0):
    """Two-legged boss on the 15 R15 part names.  height: top of the head in studs.  legs: hip height / height (.28 squat, .45 stilts).
    shoulders, arms, head, stance (hip width), bulk (joint thickness), foot (foot length): multipliers.  hunch: 0 upright, 1 bent low.
    Parts: LowerTorso UpperTorso Neck? Head (Jaw), Left/Right UpperArm LowerArm Hand UpperLeg LowerLeg Foot.  The neck is part of the torso: joint "Neck" moves "Head"."""
    H = float(height); g = Rig("biped", H); hz = legs * H; top = _top(H, head, hunch, 0); w = hz + .076 * H; an = .19 * hz
    g.size = dict(height=H, legs=legs, foot=foot, stance=stance, hip_z=hz)
    g.add("Root", None, (0, 0, hz + .027 * H), "LowerTorso", dict(x=(-100, 95), y=(-180, 180), z=(-60, 60)), r=.12 * H)
    upper_body(g, "Root", (0, 0, w), top, .19 * H * shoulders, .46 * H * arms, pairs, head, hunch, jaw, bulk, 0)
    g.add("Neck", "Waist", g.at("Head"), "Head", g.j["Head"]["limits"], g.j["Head"]["r"])                       # same joint names as the first giant
    if jaw: g.j["Jaw"]["parent"] = "Neck"
    del g.j["Head"]; g.order.remove("Head"); g.order.remove("Neck"); g.order.insert(2, "Neck"); g.heads = [dict(neck=None, head="Neck", jaw="Jaw" if jaw else None, lag=0.0, side=1)]
    for s, n in ((-1, "Left"), (1, "Right")):
        x = s * .089 * H * stance; add_leg(g, n, "Root", (x, 0, hz), (x * 1.12, .010 * H, hz * .57), (x * 1.14, -.005 * H, an), (.062 * H * bulk, .056 * H * bulk, .045 * H * bulk), .127 * H * foot, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5, guess=True)
        g.limit(n + "UpperLeg", x=(-70, 110)).limit(n + "LowerLeg", x=(-138, 14))
    return g


# ---------------------------------------------------------------- 4: gliding skirt
def skirt(height=11.0, skirt=.45, radius=.30, arms=2, shoulders=1.0, arm=1.0, hunch=.35, head=1.0, hem=True, jaw=False, bulk=1.0, neck=.5):
    """Glides on a rigid skirt.  skirt: waist height / height.  radius: hem radius / height (keep 2 * radius * height under 9 studs).  arms: pairs.
    hem=True adds a separate swinging lower tier.  Parts: Skirt (Hem) UpperTorso Neck Head (Jaw), arms as humanoid, second pair ends in 2."""
    H = float(height); g = Rig("skirt", H); wz = skirt * H; g.size = dict(height=H, skirt=wz, radius=radius * H, waist=.115 * H * bulk)
    g.add("Root", None, (0, 0, wz * .55), "Skirt", dict(x=(-125, 60), y=(-180, 180), z=(-40, 40)), r=.2 * H)
    if hem: g.add("Hem", "Root", (0, 0, wz * .50), limits=dict(x=(-22, 22), y=(-14, 14), z=(-22, 22)), r=.13 * H, level=True)
    return upper_body(g, "Root", (0, 0, wz + .01 * H), _top(H, head, hunch, neck), .155 * H * shoulders, .43 * H * arm, arms, head, hunch, jaw, bulk, neck)


# ---------------------------------------------------------------- 5: many limbs
def multileg(height=11.0, legs=6, body=.40, reach=.32, knee=.55, arms=1, gap=96, hips=.13, upper=True, shoulders=1.0, arm=1.0, hunch=.3, head=1.0, jaw=False, bulk=1.0, thin=1.0, neck=.5):
    """Walks on a ring of legs.  legs: how many (3 to 8).  body: hip-ring height / height.  reach: foot circle radius / height (keep 2 * reach * height under 9).  knee: knee height / height.
    gap: degrees left open in front between the first and last leg, so the body can lean forward.  thin: leg thickness.  upper=False leaves out the torso, head and arms.
    Parts: Body, Leg1Upper Leg1Lower Leg1Foot ... counted from front right round to the back, then the upper body."""
    H = float(height); g = Rig("multi", H); bz = body * H; g.size = dict(height=H, body=bz, reach=reach * H, hips=hips * H, knee=knee * H, thin=thin)
    g.add("Root", None, (0, 0, bz), "Body", dict(x=(-60, 60), y=(-180, 180), z=(-60, 60)), r=.14 * H)
    for i in range(legs):
        a = np.radians(90 - gap / 2 - (360 - gap) * i / max(legs - 1, 1)); d = np.array([np.cos(a), np.sin(a)]); r = .034 * H * thin; ph = (i * (.5 + (1 / legs if legs % 2 else 0)) + (.08 * (i // 2))) % 1
        add_leg(g, "Leg%d" % (i + 1), "Root", (*(d * hips * H), bz), (*(d * (hips + (reach - hips) * .66) * H), knee * H), (*(d * reach * H), .07 * H), (r * 1.25, r, r * .85), .012 * H, phase=ph, guess=True)
    if upper: upper_body(g, "Root", (0, 0, bz + .07 * H), _top(H, head, hunch, neck), .16 * H * shoulders, .39 * H * arm, arms, head, hunch, jaw, bulk, neck)
    return g


RIGS = dict(dog=quadruped, twohead=lambda **k: quadruped(**{"heads": 2, "head": .80, "spread": .92, **k}), humanoid=humanoid, skirt=skirt, multileg=multileg)
