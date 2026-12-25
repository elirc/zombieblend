"""Runs inside Blender: loads only the exported GLB and JSON, plays the keyframes the way game code does, and renders the previews."""
import json, time
from kit import *
from motion import sample, view_axes, hero_pose, main_attack
import bpy
from mathutils import Matrix, Vector


def lamp(kind, loc, target, energy, color, size=1.0, **kw):
    l = bpy.data.lights.new(kind, kind); l.energy = energy; l.color = color
    if kind == "AREA": l.size = size
    else: l.shadow_soft_size = size
    for k, a in kw.items(): setattr(l, k, a)
    o = bpy.data.objects.new(kind, l); bpy.context.scene.collection.objects.link(o); aim(o, loc, target); return o


def aim(o, loc, target): o.location = Vector(loc); o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def stage(size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 3; s.cycles.use_adaptive_sampling = True; s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = *size, 100; s.render.image_settings.file_format = "PNG"
    try: s.view_settings.view_transform = "Khronos PBR Neutral"                          # keeps the colours of the texture; AgX and Filmic bleach bright yellows and oranges to pale pink
    except TypeError: s.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); s.world = w
    if w.node_tree is None: w.use_nodes = True
    b = w.node_tree.nodes.get("Background"); b.inputs[0].default_value = (.010, .013, .020, 1); return s


def flat_mat(name, col, checker=None):
    m = bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = .95
    if checker: c = nt.nodes.new("ShaderNodeTexChecker"); g = nt.nodes.new("ShaderNodeNewGeometry"); c.inputs["Scale"].default_value = 1; c.inputs["Color1"].default_value = (*col, 1); c.inputs["Color2"].default_value = (*checker, 1); o = nt.nodes.new("ShaderNodeVectorMath"); o.inputs[1].default_value = (.001, .001, .5); nt.links.new(g.outputs["Position"], o.inputs[0]); nt.links.new(o.outputs[0], c.inputs["Vector"]); nt.links.new(c.outputs["Color"], b.inputs["Base Color"])
    return m


def plane(size, loc, mat, up=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=[np.radians(a) for a in up]); o = bpy.context.object; o.data.materials.append(mat); return o


class Puppet:
    """The exported model, posed from its JSON.  glow: brightness of glowing meshes; 1 shows exactly the colours of the texture.  Less than .95 is raised: older scripts turned it down against a wash-out that is gone."""
    def __init__(self, folder, glow=1.0):
        n = os.path.basename(os.path.normpath(folder)); p = os.path.join(folder, "glb", n); self.js = json.load(open(p + ".json", encoding="utf-8")); old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p + ".glb"); new = [o for o in bpy.data.objects if o not in old]; root = [o for o in new if o.type == "EMPTY"][0]; bpy.context.view_layer.update()
        self.o = {o.name.split(".")[0]: o for o in new if o.type == "MESH"}; self.w = {n: o.matrix_world.copy() for n, o in self.o.items()}; self.rig = Rig("x", 1, [dict(name=q["name"], parent=q["parent"], part=q["part"], pos=q["position"], limits=q["limitsDegrees"]) for q in self.js["joints"]]); self.v = {}
        for n, o in self.o.items():
            o.parent = None; a = np.empty(len(o.data.vertices) * 3, F); o.data.vertices.foreach_get("co", a); M = np.array(self.w[n]); self.v[n] = a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            if self.js["meshes"][n]["glow"]:
                m = o.data.materials[0].copy(); b = m.node_tree.nodes["Principled BSDF"]; k = b.inputs["Base Color"].links[0].from_socket; m.node_tree.links.new(k, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = float(np.clip(glow, .95, 3)); m.node_tree.links.remove(b.inputs["Base Color"].links[0]); b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Specular IOR Level"].default_value = 0; o.data.materials[0] = m
        bpy.data.objects.remove(root)

    def place(self, pose=None, root=((0, 0, 0), (0, 0, 0)), at=(0, 0, 0), yaw=0):
        W = self.rig.solve(pose or {}, root); base = np.array(Matrix.Translation(Vector(at)) @ Matrix.Rotation(np.radians(yaw), 4, "Z")); P = []
        for n, o in self.o.items(): M = base @ C_BR.T @ W[self.js["meshes"][n]["ridesOn"]] @ C_BR; o.matrix_world = Matrix(M.tolist()) @ self.w[n]; P.append(self.v[n] @ M[:3, :3].T + M[:3, 3])
        return np.concatenate(P)


def shot(path): bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)


def portrait(folder, path, yaw, pitch, size, pose=None, root=((0, 0, 0), (0, 0, 0)), samples=24, lens=70, light=1.0, glow=1.0, warm=(1.0, .86, .66), cool=(.45, .68, 1.0), fill=.90):
    """Studio picture, framed automatically.  The creature turns; camera and lights stay put."""
    s = stage(size, samples); c = Puppet(folder, glow); P = c.place(pose, root, yaw=yaw); lo, hi = P.min(0), P.max(0); mid = (lo + hi) / 2; k = max(float(np.linalg.norm(hi - lo)) / 6.4, .5); m = flat_mat("floor", (.050, .056, .066)); plane(160 * k, (0, 0, 0), m); back = lo[1] - 7 * k; plane(160 * k, (0, back, 0), m, (90, 0, 0)); T = (mid[0], mid[1], mid[2]); e = k * k * light * 1.7
    q = lambda x, y, z: (mid[0] + x * k, mid[1] + y * k, z * k)
    lamp("AREA", q(-4.5, 6.0, 7.5), T, 620 * e, warm, 2.5 * k); lamp("AREA", q(5.0, -5.0, 6.0), T, 620 * e, cool, 2.0 * k); lamp("AREA", q(-5.5, -4.0, 4.0), T, 160 * e, cool, 2.0 * k); lamp("AREA", q(4.0, 7.0, 2.5), T, 120 * e, (.55, .70, .95), 4.0 * k); lamp("SPOT", (0, back + 6 * k, 7 * k), (0, back, 3.2 * k), 420 * k * k, (.40, .56, .80), 2.0 * k, spot_size=1.9, spot_blend=1.0)
    r, u, d = view_axes(0, pitch); f = lens / 36; w, h = size; ah = h / w if w >= h else 1; aw = 1 if w >= h else w / h; mid = np.array(mid, float); dist = 1.0
    for _ in range(4):                                                                  # move the camera back until everything fits, and centre what it sees
        Q = P - mid; z = Q @ d; dist = max(float((np.abs(Q @ ax) / (lim * .5 * fill / f) + z).max()) for ax, lim in ((r, aw), (u, ah)))
        for ax in (r, u): g = (Q @ ax) / (dist - z); mid = mid + ax * (g.max() + g.min()) / 2 * dist
    cd = bpy.data.cameras.new("c"); cd.lens = lens; cd.clip_end = 900; cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); aim(cam, mid + d * dist, mid); s.camera = cam; shot(path); return c


def strip(folder, path, tmp, size=(320, 240), n=6, yaw=-62, pitch=9, samples=8, light=1.0, glow=1.0, **_):
    """Walk and main attack over fixed 1-stud tiles, camera following."""
    s = stage(size, samples); c = Puppet(folder, glow); js = c.js; A = js["animations"]; plane(600, (0, 0, 0), flat_mat("tiles", (.040, .046, .055), (.085, .092, .105))); atk = main_attack(A, js.get("preview")); r, u, d = view_axes(yaw, pitch); cd = bpy.data.cameras.new("c"); cd.type = "ORTHO"; cd.clip_end = 900; cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); s.camera = cam; L = None; files = []
    for name in ("walk", atk):
        a = A[name]; sp = a.get("groundSpeed", 0); ts = np.linspace(0, a["length"], n, endpoint=False) if a["loop"] else np.r_[np.linspace(0, a.get("windUpEnds", a["length"] / 2), n - 3), a.get("hitTime", a["length"] * .6), np.linspace(a.get("hitTime", a["length"] * .6), a["length"], 3)[1:]]; pose = [sample(a, float(t) if not a["loop"] else min(float(t), a["length"] - 1e-6)) for t in ts]
        P = np.concatenate([c.place(*p) for p in pose]); X, Y = P @ r, P @ u; span = max(np.ptp(X), np.ptp(Y) * size[0] / size[1]) * 1.06; mid = r * (X.max() + X.min()) / 2 + u * (Y.max() + Y.min()) / 2; cd.ortho_scale = span; k = span / 7
        for o in L or []: bpy.data.objects.remove(o)
        side = -1 if yaw < 0 else 1; e = k * k * 2.2 * light; C = np.array([0, 0, k * 1.7]); spots = [((side * 6, 4.5, 7.5), 620, (1.0, .88, .70), 2.5), ((-side * 5, -4.0, 6.0), 520, (.45, .68, 1.0), 2.0), ((side * 6, -3.0, 3), 170, (.6, .75, 1.0), 4.0)]; L = [lamp("AREA", np.array(q) * k, C, p * e, col, z * k) for q, p, col, z in spots]; home = [o.location.copy() for o in L]
        for i, (t, p) in enumerate(zip(ts, pose)):
            y = np.array([0, sp * float(t), 0]); c.place(*p, at=y)
            for o, h in zip(L, home): o.location = h + Vector(y)
            aim(cam, mid + y + d * 60, mid + y); f = os.path.join(tmp, "m_%s_%d.png" % (name, i)); shot(f); files.append((f, "%s %.2f s" % (name, t)))
    json.dump(files, open(os.path.join(tmp, "strip.json"), "w")); return files


def render(folder, what, tmp):
    n = os.path.basename(os.path.normpath(folder)); js = json.load(open(os.path.join(folder, "glb", n + ".json"), encoding="utf-8")); A = js["animations"]; h = js.get("preview", {}); boss = js["kind"] == "boss"; O = lambda f: os.path.join(folder, "previews", f); os.makedirs(O(""), exist_ok=True); kw = {k: h[k] for k in ("light", "glow", "warm", "cool", "lens", "fill") if h.get(k) is not None}; size = tuple(h.get("size") or ((760, 760) if boss else (840, 600)))
    for w in what:
        t0 = time.time()
        if w == "hero": c, t = hero_pose(h, A); portrait(folder, O("hero.png"), h.get("yaw", -35), h.get("pitch", 6), size, *sample(A[c], t), **kw)
        elif w == "side": portrait(folder, O("side.png"), 90, 3, (640, 640) if boss else (760, 520), samples=16, **kw)
        elif w == "motion": strip(folder, O("motion.png"), tmp, **kw)
        else: portrait(folder, O(w + ".png"), {"front": 0, "back": 145, "left": -90}[w], 6, size, samples=16, **kw)
        print("RENDERED %s in %.0f s" % (w, time.time() - t0))
