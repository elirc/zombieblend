"""A creature = a rig + sculpted parts + a style + clips (plain numpy; the same file drives the preview and the Blender build)."""
import inspect, sys
import mesh, paint, shapes, motion
from paint import *
from rig import *

CLASS = dict(S=(2, 3), M=(3.5, 4.5), L=(5, 5.5), XL=(6.5, 9))
SIDE = {1: "Right", -1: "Left"}


class Group:
    """One closed piece of surface inside a part: either welded sculpted layers or a ready mesh."""
    def __init__(self, shape, layers, detail=1.0, tris=None, crease=55, flat=False, voxel=None, focus=None, join=0.0, shadow=True):
        self.shadow = shadow; self.mesh, self.layers, self.detail, self.tris, self.crease, self.flat, self.voxel, self.focus, self.join, self.extra = shape, list(layers), detail, tris, crease, flat, voxel, focus, join, None; self.lo = self.hi = None; self.soft = .012

    def raw(self, P):
        if self.mesh is not None: return self.mesh(P)
        d = self.layers[0][0](P)
        if self.extra: d = self.extra(P, d)
        for f, _ in self.layers[1:]: d = smin(d, f(P), self.join)
        return d

    def sdf(self, P):
        d = np.asarray(self.raw(P), F); return d if self.mesh is not None else smax(d, -P[:, 2], .03)              # feet are cut flat at the floor

    def which(self, P):
        if len(self.layers) == 1: return np.zeros(len(P), int)
        return np.stack([f(P) for f, _ in self.layers], 1).argmin(1)

    def shares(self, P, soft=.012):
        """How much each layer's paint counts at every point: 1 or 0, with a narrow ramp across the border so it does not come out as a saw blade."""
        if len(self.layers) == 1: return np.ones((len(P), 1), F)
        D = np.stack([f(P) for f, _ in self.layers], 1); w = np.clip(1 - (D - D.min(1, keepdims=True)) / (2 * soft), 0, 1); return (w / w.sum(1, keepdims=True)).astype(F)

    def colour(self, P, N, c):
        out = np.zeros((len(P), 3), F); lit = np.zeros(len(P), F); w = self.shares(P, self.soft)
        for i, (_, p) in enumerate(self.layers):
            m = w[:, i] > .004
            if not m.any(): continue
            L = float(getattr(p, "lit", 0)); d = {k: a[m] for k, a in c.items()}
            if L: d = dict(ao=d["ao"] * 0 + 1, cav=d["cav"] * 0, edge=d["edge"] * .3)
            out[m] += p(P[m], N[m], d) * w[m, i:i + 1]; lit[m] = np.where(w[m, i] > .5, L, lit[m])
        return out, lit

    def mirrored(self):
        fl = lambda f: (lambda P: f(P * np.array([-1, 1, 1], F))); pf = lambda p: _lit(lambda P, N, c: p(P * np.array([-1, 1, 1], F), N * np.array([-1, 1, 1], F), c), p); g = Group(self.mesh.flip() if self.mesh is not None else None, [(fl(f) if f else None, pf(p)) for f, p in self.layers], self.detail, self.tris, self.crease, self.flat, self.voxel, fl(self.focus) if self.focus else None, self.join, self.shadow)
        g.extra = (lambda e: lambda P, d: e(P * np.array([-1, 1, 1], F), d))(self.extra) if self.extra else None; return g


def _lit(f, p): f.lit = getattr(p, "lit", 0); return f


class Piece:
    def __init__(self, name, on, scale):
        self.name, self.on, self.scale, self.groups, self.uv, self.weak, self.note = name, on, scale, [], 1.0, name.startswith("Weak_"), ""

    @property
    def role(self): return {"Glow": "glow", "Armor": "armor", "Weapon": "weapon", "Weak": "weak"}.get(self.name.split("_")[0], "body") if "_" in self.name else "body"

    @property
    def glow(self): return self.role == "glow" or bool(self.groups) and all(getattr(p, "lit", 0) for g in self.groups for _, p in g.layers)

    def sdf(self, P):
        d = None
        for g in self.groups: e = g.sdf(P); d = e if d is None else np.minimum(d, e)
        return d

    @property
    def quiet(self): return any(g.shadow for g in self.groups) and not all(g.shadow for g in self.groups)

    def cast(self, P):
        """The shape without the pieces added with shadow=False: what darkens everything else."""
        return np.min([g.sdf(P) for g in self.groups if g.shadow], 0)

    @property
    def lo(self): return np.min([g.lo for g in self.groups], 0)
    @property
    def hi(self): return np.max([g.hi for g in self.groups], 0)

    def measure(self, P, N, field=None):
        """Occlusion, creases and edges at surface points."""
        f = field or self.sdf; k = self.scale; occ = 0
        for t, w in ((.03, 1.0), (.07, .9), (.14, .7), (.26, .5)): occ = occ + w * np.clip((t * k - f(P + N * F(t * k))) / (t * k), 0, 1)
        h = max(.022 * k, 1.2 * getattr(f, "step", 0)); lap = -6 * f(P)                    # never finer than the grid behind f, or its cells show as stair-steps
        for a in range(3): e = np.zeros(3, F); e[a] = h; lap = lap + f(P + e) + f(P - e)
        cur = lap / h * (.022 * k / h); return dict(ao=1 - np.clip(occ / 3.1 * 1.35, 0, 1), edge=np.clip(cur * 1.1 - .12, 0, 1), cav=np.clip(-cur * 1.6, 0, 1))

    def shade(self, P, N, gi, look, field=None):
        """Final baked colours for points on group gi."""
        g = self.groups[gi]; c = self.measure(P, N, field or (self.cast if self.quiet and g.shadow else None)); c["ao"] = np.maximum(c["ao"], .15); c["cav"] = np.minimum(c["cav"], .85); far = getattr(self, "far", None)
        if far is not None: c = dict(ao=c["ao"] * (1 - far) + .55 * far, cav=c["cav"] * (1 - far) + .1 * far, edge=c["edge"] * (1 - far))      # no sculpt here (see geom.on_sculpt): an even half shadow
        rgb, lit = g.colour(P, N, c); out = look(rgb, N, c); return np.where(lit[:, None] > 0, np.clip(rgb, 0, 1), out)


class Creature:
    """title: display name.  rig: from rig.py.  style: a wave name or a Style.  kind: "dog" or "boss".  size: "S", "M", "L", "XL" or "boss" (worked out from the rig when left out).
    asym: one sentence naming a feature that is only on one side (for checking orientation).  clips: see motion.clips.  hero: dict(clip="bite", t=1.0, yaw=-35, pitch=6) for the hero render (t in seconds).
    tex: texture size; without it 1024 for bosses and for L and XL dogs, 512 for S and M."""
    def __init__(self, title, rig, style="waxworks", kind=None, size=None, asym="", clips=None, hero=None, notes=(), k=None, seed=0, tris=None, tex=None):
        self.title, self.rig, self.kind = title, rig, kind or ("dog" if rig.base == "quad" else "boss"); S = rig.size.get("shoulder", rig.H)
        self.size = size or ("boss" if self.kind == "boss" else min(CLASS, key=lambda c: max(CLASS[c][0] - S, S - CLASS[c][1], 0) + abs(S - sum(CLASS[c]) / 2) * .01))
        H = rig.H if rig.base != "quad" else max([rig.H] + [q["pos"][1] + q["r"] for q in rig.j.values()])      # a boss on four legs is as tall as its rider, not as its back
        self.scale = 1.7 * S / 4.3 if self.kind == "dog" else 2.2 * H / 12; self.k = S / 4.3 if self.kind == "dog" else H / 11; self.style = STYLES[style] if isinstance(style, str) else style
        if self.style.k == 1.0: self.style = self.style.swap(); self.style.k = k or (max(S / 4.3, .6) if self.kind == "dog" else 2.0 * H / 11)
        self.asym, self.clip_change, self.hero, self.notes, self.seed = asym, dict(clips or {}), {**dict(clip=None, t=None, yaw=-35, pitch=6), **(hero or {})}, list(notes), seed
        self.budget = tris or (15000 if self.kind == "boss" else 6000 if self.size == "XL" else 4500); self.per_mesh = 3000; self.tex = tex or (1024 if self.kind == "boss" or self.size in ("L", "XL") else 512); self.pieces, self.mirror, self._last, self.touches, self.left_on, self._both = {}, {}, None, [], {}, False

    # ---- sculpting
    def paint(self, p, seed=None):
        """A paint from: a role name ("skin"), a hex colour, (role or recipe, {settings}), or a paint."""
        s = self.seed if seed is None else seed
        if callable(p): return p
        if isinstance(p, tuple): d = dict(p[1]); return self.style(p[0], d.pop("seed", s), **d)
        return RECIPES["plain"](p) if p.startswith("#") else self.style(p, s)

    def add(self, part, shape, paint="skin", on=None, detail=None, tris=None, crease=None, flat=False, uv=None, weak=None, note="", voxel=None, focus=None, ball=True, join=0.0, shadow=True):
        """Put a shape on a part.  part: a rig part, or a new name with on=<rig part>.  The prefix gives the role: Glow_ Armor_ Weapon_ Weak_ (anything else is body).
        shape: f(P), a Mesh, or a list [(shape, paint), ...] welded into one surface.  Calling add again on the same part adds a separate overlapping piece to the same mesh.  On one half of a pair it changes only that half (the two stop sharing texture); pair("*Name", ...) again changes both.
        detail: share of the triangle budget (1 normal, 2 fine, .5 coarse); tris: exact number instead.  crease: angle where shading turns hard; flat=True for faceted.
        uv: texture sharpness.  ball=False leaves out the automatic joint overlap.  Parts built only from meshes get small balls at joints they do not cover.  focus(P) -> 0..1 keeps triangles where it is 1.
        shadow=False: this piece does not darken what lies under it in the same mesh (moustaches, straps, stitches)."""
        rp = self.rig.parts
        if part not in self.pieces:
            if part in self.mirror: self._unmirror(part)
            else:
                assert part in rp or on, "%s is not a rig part (%s): pass on=<part>" % (part, ", ".join(rp)); o = on or part; o = self.left_on[o] if o in self.mirror and o not in rp else o; assert o in rp or o in self.pieces, "%s rides on unknown part %s" % (part, o); self.pieces[part] = Piece(part, o if o in rp else self.pieces[o].on, self.scale)
        for l in [l for l, r in self.mirror.items() if r == part and not self._both]: self._unmirror(l)       # a piece for the right half only: the left keeps what it has
        p = self.pieces[part]; p.uv = uv or p.uv; p.weak = p.weak if weak is None else weak; p.note = note or p.note; first = not any(g.mesh is None for g in p.groups)
        d = dict(detail=detail if detail is not None else _detail(part), tris=tris, flat=flat, voxel=voxel, focus=focus, join=join, shadow=shadow)
        if isinstance(shape, mesh.Mesh): g = Group(shape, [(None, self.paint(paint))], crease=38 if crease is None else crease, **d)
        else:
            ls = shape if isinstance(shape, list) else [(shape, paint)]; fs = [(f, self.paint(c)) for f, c in ls]; g = Group(None, fs, crease=55 if crease is None else crease, **d)
            if first and ball and part in rp: g.extra = _balls(self.rig, part)
        if not ball: p.bare = True
        p.groups.append(g); self._last = g; return self

    def layer(self, part, shape, paint):
        """Weld another material into the last sculpted surface of a part (no gap, no overlap, crisp colour border).  layer("*FrontPaw", ...) does both halves of a pair, layer("RightFrontPaw", ...) only the right one."""
        if "*" in part:
            r, l = part.replace("*", "Right"), part.replace("*", "Left"); assert self.mirror.get(l) == r, "%s is no longer a pair that shares its shape: use layer(\"%s\", ...) and layer(\"%s\", ...)" % (part, r, l); part = r
        else:
            for l in [l for l, r in self.mirror.items() if part in (l, r)]: self._unmirror(l)
        g = next(g for g in reversed(self.pieces[part].groups) if g.mesh is None); g.layers.append((shape, self.paint(paint))); return self

    def pair(self, part, shape, paint="skin", on=None, **kw):
        """The same shape on both sides: write it for the RIGHT (x > 0), use * for the side: pair("*FrontUpper", ...), pair("Armor_*Pad", ..., on="*UpperArm").  The left copy shares texture space."""
        assert "*" in part, 'pair needs a name with * for the side, such as "*FrontPaw"'; r, l = part.replace("*", "Right"), part.replace("*", "Left"); fresh = r not in self.pieces and l not in self.pieces
        if fresh or l in self.mirror: self._both = True; self.add(r, shape, paint, on and on.replace("*", "Right"), **kw); self._both = False; self.mirror[l] = r; self.left_on[l] = on.replace("*", "Left") if on else self.left_on.get(l, l)
        else: self.add(r, shape, paint, **kw); g = self._last.mirrored(); self.pieces[l].groups.append(g)
        return self

    def touch(self, *parts):
        """Parts that are meant to push into each other: the motion check stops reporting them."""
        self.touches += [(a, b) for a in parts for b in parts if a < b]; return self

    def _unmirror(self, l):
        r = self.pieces[self.mirror.pop(l)]; p = Piece(l, self.left_on[l], r.scale); p.uv, p.weak, p.note = r.uv, r.weak, r.note; p.groups = [g.mirrored() for g in r.groups]; self.pieces[l] = p

    def fill(self, skin="skin", claw="claw", bone="bone", eye="eye", skip=(), **kw):
        """Simple flesh for every rig part that has nothing on it yet, plus eyes, teeth and claws.  Good for a first look; replace the parts that matter."""
        _fill(self, skin, claw, bone, eye, set(skip), **kw)
        for n in self.rig.parts:                                                         # joints the starter shapes do not know: a plain limb or knob
            if n not in self.pieces and n not in self.mirror and n not in skip:
                j = self.rig.by_part[n]; r = self.rig.j[j]["r"]; ks = self.rig.kids(n); a = self.rig.at(j)
                self.add(n, shapes.add(*[(lambda b, r1, a=a, r=r: lambda P: capsule(P, a, b, r, r1))(self.rig.at(k), self.rig.j[k]["r"]) for k in ks], k=r) if ks else (lambda P, a=a, r=r: sphere(P, a, r * 1.4)), skin)
        return self

    # ---- preparing
    def names(self):
        o = [p for p in self.rig.parts if p in self.pieces or p in self.mirror]; return o + [n for n in list(self.pieces) + list(self.mirror) if n not in o]

    def on(self, n): return self.pieces[n].on if n in self.pieces else self.left_on[n]
    def piece(self, n): return self.pieces[n] if n in self.pieces else self.pieces[self.mirror[n]]

    def prepare(self, rough=True, only=None):
        """Bounding boxes, triangle budget and quick meshes."""
        miss = [p for p in self.rig.parts if p not in self.pieces and p not in self.mirror]; assert not miss, "no shape for: %s  (add them, call cr.fill(), or rig.drop the joint)" % ", ".join(miss)
        z = self.rig.size; R = max(self.rig.H, z.get("length", 1) * self.rig.H) * 1.15 + 2
        for l, r in self.mirror.items():
            for x, y in ((l, r), (self.left_on[l], self.pieces[r].on)):
                if x in self.rig.by_part and x.startswith("Left"):
                    a, b = (np.array(self.rig.j[self.rig.by_part[q]]["pos"]) for q in (x, y)); assert np.abs(a * [-1, 1, 1] - b).max() < 2e-3, "%s mirrors %s but their joints do not match: use add() for each side" % (l, r)
        self.rough = {}; self.cover()
        for n, p in self.pieces.items():
            if only and n not in only: continue
            V, T, G, k = [], [], [], 0
            for i, g in enumerate(p.groups):
                if g.mesh is not None: g.lo, g.hi = g.mesh.V.min(0) - .02, g.mesh.V.max(0) + .02; W, t = g.mesh.V, g.mesh.T
                else:
                    b = bounds(g.sdf, (-R, -R, -.6), (R, R, self.rig.H * 1.8 + 3), .05 * self.scale + .06); assert b is not None, "%s: the sculpted shape %d is empty (check its position)" % (n, i + 1); g.lo, g.hi = b; e = float((g.hi - g.lo).max()); g.voxel = g.voxel or float(np.clip(e / (72 if g.detail < 1.5 else 96), .013 * self.scale, .040 * self.scale))
                    if not rough: continue
                    vx = float(np.clip(e / 46, .018 * self.scale, .08 * self.scale)); W, t = surface_nets(*sample_grid(g.sdf, g.lo, g.hi, vx), vx)
                g.area = float(np.linalg.norm(np.cross(W[t[:, 1]] - W[t[:, 0]], W[t[:, 2]] - W[t[:, 0]]), axis=1).sum() / 2); V.append(W); T.append(t + k); G.append(np.full(len(t), i)); k += len(W)
            if V: self.rough[n] = (np.concatenate(V), np.concatenate(T), np.concatenate(G))
        fx = np.array([-1, 1, 1], F)
        for l, r in self.mirror.items():
            if r in self.rough: V, T, G = self.rough[r]; self.rough[l] = (V * fx, T[:, ::-1], G)
        if not only and rough: self.share_out(); set_hull(self.rig, {n: (self.on(n), self.rough[n][0]) for n in self.rough}, {n: self.rough[n][1] for n in self.rough})
        return self

    def rope(self, name, r=.1, paint="rope", n=5, **kw):
        """Round pieces for every joint of rig.rope(name, ...), rounded off and overlapping at the joints so that no gap opens when it bends.  About 7 * n triangles each."""
        q = next((q for q in self.rig.ropes if q["name"] == name), None); assert q, "there is no rope %s; make it first with rig.rope(\"%s\", parent, points)" % (name, name); P = [self.rig.at(j) for j in q["joints"]] + [r2b(np.array(q["end"]))]
        for j, a, b in zip(q["joints"], P, P[1:]): d = unit(b - a); L = float(np.linalg.norm(b - a)) + 1.6 * r; self.add(j, mesh.lathe(a - d * .8 * r, b + d * .8 * r, [(0, .55 * r), (.8 * r / L, r), (1 - .8 * r / L, r), (1, .55 * r)], n), paint, **{"ball": False, **kw})
        return self

    def cover(self):
        """Parts made only of meshes get a joint ball wherever they would not cover their own joints.  Asks the same as the motion check: is a ball of min(.30 * r, .12 * k) round the joint inside the part?  Everything that rides on the part counts, except armour, which breaks off."""
        self.gaps = []
        for n, p in self.pieces.items():
            if n not in self.rig.parts or getattr(p, "bare", False) or any(g.extra for g in p.groups) or getattr(p, "covered", False): continue
            p.covered = True; ride = [([q], 1) for m, q in self.pieces.items() if q.on == n and q.role != "armor"] + [([self.pieces[r]], -1) for l, r in self.mirror.items() if self.left_on[l] == n and self.pieces[r].role != "armor"]; new = []
            for c, r, j in self.rig.balls(n, 1.0, True):
                need = 1.2 * min(.30 * r, .12 * self.k); d = max(_reach(lambda P: q.sdf(P * np.array([s, 1, 1], F)), c, need) for (q,), s in ride)
                if d >= need: continue
                if -d > max(r, .15 * self.k) * 1.5: self.gaps.append("%s: the joint %s is %.2f studs outside its meshes, too far for a joint ball.  Move the joint to the surface, give %s something that reaches it, or use rig.add(..., open=True) if a gap is meant to be there" % (n, j, -d, n)); continue
                shape = mesh.ball(c, min(r, max(2 * need, need - d)), 8, 4)
                if -d > .5 * r:                                                          # a ball would hang in the air: a peg from the surface to the joint
                    E = np.eye(3, dtype=F) * F(.02); f = lambda P: min((q.sdf(P * np.array([s, 1, 1], F)) for (q,), s in ride), key=lambda v: float(v[0])); g = unit(np.array([float(f((c + e)[None].astype(F))[0] - f((c - e)[None].astype(F))[0]) for e in E])); shape = mesh.rod(c + g * (d - 1.5 * need), c + g * 1.5 * need, 1.7 * need, n=8, ch=.4 * need)
                b = Group(shape, [(None, p.groups[0].layers[0][1])], crease=60); new.append(b); p.added = getattr(p, "added", []) + [(j, c, max(d, 0), need)]
            p.groups += new

    def share_out(self):
        """Hand out the triangle budget: meshes and fixed counts first, the rest by area and detail."""
        N = lambda n: 2 if n in self.mirror.values() else 1; G = [(n, g, N(n)) for n, p in self.pieces.items() for g in p.groups]; fixed = sum(k * (len(g.mesh.T) if g.mesh is not None else g.tris or 0) for _, g, k in G); self.warn = []; want = self.budget * .975
        free = [(n, g, k, g.detail * g.area ** .6) for n, g, k in G if g.mesh is None and not g.tris]; low = 60 * sum(k for *_, k, _ in free)
        self.warn += self.gaps + ["note: %s: %d joint ball(s) of 48 triangles were added: %s.  To save them, let the mesh reach that far round the joint, or pass ball=False" % (n, len(p.added), "; ".join("%s at (%.2f, %.2f, %.2f) has %.2f studs of mesh round it, needs %.2f" % (j, *c, d, need) for j, c, d, need in p.added)) for n, p in self.pieces.items() if getattr(p, "added", None)]
        if fixed + low > self.budget:
            top = sorted(((sum(len(g.mesh.T) if g.mesh is not None else g.tris or 0 for g in p.groups) * N(n), n) for n, p in self.pieces.items()), reverse=True)[:5]; self.warn.append("fixed meshes use %d of %d triangles; heaviest: %s" % (fixed, self.budget, ", ".join("%s %d" % (n, t) for t, n in top)))
        left = max(want - fixed, low); wt = sum(k * w for *_, k, w in free) or 1
        for n, g, k, w in free: g.auto = int(max(60, left * w / wt))
        for n, p in self.pieces.items():                                                 # nothing over the per-mesh limit
            s = [g for g in p.groups if g.mesh is None and not g.tris]; hard = sum(len(g.mesh.T) if g.mesh is not None else g.tris or 0 for g in p.groups); room = self.per_mesh * .97 - hard; a = sum(g.auto for g in s)
            if a > room > 0:
                for g in s: g.auto = int(g.auto * room / a)
            if room <= 0: self.warn.append("%s has %d triangles in fixed meshes, limit %d" % (n, hard, self.per_mesh))
        for g in (g for p in self.pieces.values() for g in p.groups): g.want = len(g.mesh.T) if g.mesh is not None else g.tris or g.auto

    def clips(self):
        self.rig.held = {self.on(n) for n in self.names() if n.startswith("Weapon_")}; return motion.clips(self.rig, self.kind, self.clip_change)

    def final_clips(self):
        """What goes into the JSON: clips() (which a script may have replaced), then swinging parts taken out of the floor and missing hit data filled in."""
        self.rig.notes = {}; A = motion.tidy(self.rig, self.clips()); self.hit_notes = motion.fill_hits(self.rig, A) + list(getattr(self.rig, "toe_notes", [])) + list(self.rig.notes.values())
        if getattr(self.rig, "hull", None): [a.update(room=motion.room(self.rig, a)) for a in A.values()]
        return A


def _detail(n):
    for k, d in (("Head", 2.0), ("Jaw", 1.3), ("Hand", 1.5), ("Glow_", .5), ("Tail", .8), ("Foot", 1.1), ("Paw", 1.2)):
        if k in n: return d
    return 1.0


def _reach(f, c, need):
    """How far the solid f reaches round the point c in every direction (negative: how far c is outside).  Pieces that only cover it together count together."""
    c = np.asarray(c, F); d = -float(f(c[None])[0])
    if d >= need or d < 0: return d
    i = np.arange(48) + .5; a = np.arccos(1 - 2 * i / 48); b = np.pi * (1 + 5 ** .5) * i; D = np.stack([np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)], 1).astype(F)
    for q in np.linspace(max(d, .1 * need), need, 6):
        if (f(c + D * F(q)) > 0).any(): return d
        d = float(q)
    return need


def _balls(rig, part):
    B = rig.balls(part, .92)

    def f(P, d):
        for c, r in B: d = smin(d, sphere(P, c, r), r * .6)
        return d
    return f if B else None


def set_hull(rig, parts, faces=None):
    """rig.hull: the outermost points of everything a part carries, in Roblox axes.  parts: {mesh: (part, vertices in Blender axes)}.  faces: {mesh: triangles}, needed to keep swinging parts out of the body."""
    i = np.arange(220) + .5; a = np.arccos(1 - 2 * i / 220); b = np.pi * (1 + 5 ** .5) * i; D = np.stack([np.cos(b) * np.sin(a), np.cos(a), np.sin(b) * np.sin(a)], 1); D = np.concatenate([D, np.eye(3), -np.eye(3)]); acc = {}
    for n, (o, V) in parts.items(): acc.setdefault(o, []).append(b2r(V))
    rig.mesh_hull = {n: (o, (lambda P: P[np.unique((P @ D.T).argmax(0))])(b2r(V))) for n, (o, V) in parts.items()}      # the same for every single mesh, so a weapon can be asked for by name
    rig.hull = {}; rig.skin = {}; rng = np.random.default_rng(1); swing_ = {rig.j[j]["part"] for j in rig.order if rig.j[j].get("dangle")}
    for o, vs in acc.items():
        P = np.concatenate(vs); rig.hull[o] = P[np.unique((P @ D.T).argmax(0))]
        if o in swing_: rig.skin[o] = P if len(P) <= 260 else np.concatenate([rig.hull[o], P[rng.choice(len(P), 200, False)]])
    rig.solid = {}
    if swing_ and faces:                                                                 # coarse inside/outside grids, so swinging parts can keep out of the body
        for n, (o, V) in parts.items():
            if o in swing_ or n not in faces: continue
            Q = b2r(V).astype(F); T = np.asarray(faces[n]); lo = Q.min(0); size = np.ptp(Q, axis=0); vox = max(float(size.max()) / 40, .05); shape = tuple(np.ceil(size / vox).astype(int) + 2); g = mesh.inside_grid(Q, T, lo - vox * .5, vox, shape)
            if o in rig.solid: rig.solid[o].append((lo - vox * .5, vox, g))
            else: rig.solid[o] = [(lo - vox * .5, vox, g)]
        rig.solid = {o: max(gs, key=lambda q: q[2].sum() * q[1] ** 3) for o, gs in rig.solid.items()}


# ---------------------------------------------------------------- starter flesh
def _fill(cr, skin, claw, bone, eye, skip, muzzle=1.0, ears="prick", tail="whip", hands="fist", teeth=True, eyes=True, thick=1.0):
    r = cr.rig; S = shapes; ups = [q[:-5] for q in r.order if q.endswith("Waist")]; has = lambda p: p in cr.pieces or p in cr.mirror or p in skip or p not in r.parts; quad = r.base == "quad"

    def both(name, make, paint=skin, pre="", **k):
        a, b = pre + "Right" + name, pre + "Left" + name
        if has(a) and has(b): return
        if not has(a) and not has(b) and np.abs(np.array(r.j[r.by_part[a]]["pos"]) * [-1, 1, 1] - r.j[r.by_part[b]]["pos"]).max() < 2e-3: return cr.pair(pre + "*" + name, make(a), paint, **k)
        for s in (a, b):
            if not has(s): cr.add(s, make(s), paint, **k)
    if quad:
        if not has("Chest"): cr.add("Chest", S.dog_chest(r, ribs=.02 * r.H / 4), skin)
        if not has("Hips"): cr.add("Hips", S.dog_hips(r), skin)
        for h in (h for h in r.heads if not h["head"].startswith(tuple(q for q in ups if q) or "-")):
            pre = h["head"][:-4]; fresh = not has(h["head"])
            if h["neck"] and not has(h["neck"]): cr.add(h["neck"], S.dog_neck(r, pre), skin)
            if fresh:
                cr.add(h["head"], S.add(S.dog_head(r, pre, muzzle), S.ears(r, pre, ears)) if ears else S.dog_head(r, pre, muzzle), skin)
                if teeth and h["jaw"]: cr.add(h["head"], S.dog_teeth(r, pre, muzzle=muzzle), bone)
            if h["jaw"] and not has(h["jaw"]):
                cr.add(h["jaw"], S.dog_jaw(r, pre, muzzle), skin)
                if teeth: cr.add(h["jaw"], S.dog_teeth(r, pre, True, muzzle=muzzle), bone)
            if eyes and fresh and "Glow_%sEyes" % pre not in cr.pieces: cr.add("Glow_%sEyes" % pre, S.eyes(r, pre), eye, on=h["head"])
        if not has("Tail"): cr.add("Tail", S.dog_tail(r, tail), skin)
        for e in ("Front", "Hind"):
            for q in ("Upper", "Lower"): both(e + q, lambda p: S.dog_leg(r, p, thick))
            if not has("Right" + e + "Paw"): both(e + "Paw", lambda p: S.paw(r, p)); cr.pair("*" + e + "Paw", S.claws(r, "Right" + e + "Paw"), claw)
            both(e + "Leg", lambda p: S.limb(r, p, r.j[r.by_part[p]]["r"], r.j[r.by_part[p]]["r"] * .8)); both(e + "Wheel", lambda p: mesh.wheel(r.at(r.by_part[p]), next(w["radius"] for w in r.wheels if w["part"] == p), .30 * r.H * .17, n=16), "wood")
    if not has("LowerTorso"): cr.add("LowerTorso", S.pelvis(r), skin)
    if not has("Body"): cr.add("Body", S.pod(r), skin)
    if not has("Skirt"): cr.add("Skirt", S.dress(r), "cloth")
    if not has("Hem"): cr.add("Hem", S.hem(r), "cloth")
    for pre in ups:
        if not has(pre + "UpperTorso"): cr.add(pre + "UpperTorso", S.torso(r, pre=pre), skin)
        h = next((h for h in r.heads if h["head"].startswith(pre) and (pre or not quad)), None)
        if h:
            hp = r.j[h["head"]]["part"]; fresh = not has(hp)
            if h["neck"] and not has(r.j[h["neck"]]["part"]): q = r.j[h["neck"]]["part"]; cr.add(q, S.limb(r, q, r.j[h["neck"]]["r"], r.j[h["head"]]["r"]), skin)
            if fresh: cr.add(hp, S.man_head(r, pre=pre), skin)
            if h["jaw"] and not has(r.j[h["jaw"]]["part"]): cr.add(r.j[h["jaw"]]["part"], S.man_jaw(r, pre=pre), skin)
            if eyes and fresh and "Glow_%sEyes" % pre not in cr.pieces: cr.add("Glow_%sEyes" % pre, S.man_eyes(r, pre=pre), eye, on=hp)
        for t in ("", "2", "3"):
            for q in ("UpperArm", "LowerArm"): both(q + t, lambda p: S.arm(r, p, thick), pre=pre)
            both("Hand" + t, lambda p: S.hand(r, p, hands), pre=pre)
    for q in ("UpperLeg", "LowerLeg"): both(q, lambda p: S.leg(r, p, thick))
    both("Foot", lambda p: S.boot(r, p))
    for l in r.legs:
        if l["name"].startswith("Leg"):
            for q in ("up", "low", "foot"):
                p = r.j[l[q]]["part"]
                if not has(p): cr.add(p, S.spider_leg(r, p, thick), skin)
