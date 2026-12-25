"""Preview renders of creatures.  Loads only the exported GLB and JSON and plays the JSON keyframes the way game code would."""
from zstage import *
import crig


class Creature:
    def __init__(self, path, glow=2.2):
        self.js = json.load(open(os.path.splitext(path)[0] + ".json")); before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in before]; root = [o for o in new if o.type == "EMPTY"][0]; bpy.context.view_layer.update()
        self.o = {o.name.split(".")[0]: o for o in new if o.type == "MESH"}; self.w = {n: o.matrix_world.copy() for n, o in self.o.items()}
        for o in self.o.values(): o.parent = None
        bpy.data.objects.remove(root); self.at, self.yaw = (0, 0, 0), 0
        self.rig = crig.Rig([dict(name=q["name"], parent=q["parent"], part=q["part"], pos=q["position"], limits=q["limitsDegrees"]) for q in self.js["joints"]])
        for n, o in self.o.items():
            if self.js["meshes"][n]["glow"]:
                m = o.data.materials[0].copy(); b = m.node_tree.nodes["Principled BSDF"]; s = b.inputs["Base Color"].links[0].from_socket
                m.node_tree.links.new(s, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = glow; o.data.materials[0] = m
        self.place()

    def place(self, at=None, yaw=None, pose=None, root=((0, 0, 0), (0, 0, 0))):
        if at is not None: self.at = at
        if yaw is not None: self.yaw = yaw
        W = self.rig.solve(pose or {}, root); base = Matrix.Translation(Vector(self.at)) @ Matrix.Rotation(np.radians(self.yaw), 4, "Z")
        for n, o in self.o.items(): o.matrix_world = base @ Matrix((crig.C_BR.T @ W[self.js["meshes"][n]["ridesOn"]] @ crig.C_BR).tolist()) @ self.w[n]

    def play(self, anim, t, travel=0.0, **kw):
        A = self.js["animations"][anim]; pose, root = crig.sample(A, t); self.place(pose=pose, root=root, **kw)

    def hide(self, *names):
        for n in names: bpy.data.objects.remove(self.o.pop(n))


def tiles(z=0.0, a=(.040, .046, .055), b=(.085, .092, .105), scale=1.0):
    """Ground with fixed 1-stud tiles, so sliding feet show."""
    m = simple_mat("tiles", a); nt = m.node_tree; c = nt.nodes.new("ShaderNodeTexChecker"); g = nt.nodes.new("ShaderNodeNewGeometry")
    c.inputs["Scale"].default_value = scale; c.inputs["Color1"].default_value = (*a, 1); c.inputs["Color2"].default_value = (*b, 1); off = nt.nodes.new("ShaderNodeVectorMath"); off.inputs[1].default_value = (.001, .001, .5)
    nt.links.new(g.outputs["Position"], off.inputs[0]); nt.links.new(off.outputs[0], c.inputs["Vector"]); nt.links.new(c.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"]); plane(400, (0, 0, z), m)


def rig_lights(k, ctr=(0, 0, 0), warm=(1.0, .86, .66), cool=(.45, .68, 1.0), flip=1):
    """Same light plan as the zombie studio, scaled by k (creature size / zombie size)."""
    c = np.array(ctr, float); e = k * k; L = []; at = lambda *p: tuple(c + np.array(p) * np.array([flip, 1, 1]) * k)
    L.append(lamp("AREA", at(-4.5, 6.0, 7.5), at(0, 0, 2.2), 620 * e, warm, 2.5 * k)); L.append(lamp("AREA", at(5.0, -5.0, 6.0), at(0, 0, 2.6), 620 * e, cool, 2.0 * k))
    L.append(lamp("AREA", at(-5.5, -4.0, 4.0), at(0, 0, 2.4), 160 * e, cool, 2.0 * k)); L.append(lamp("AREA", at(4.0, 7.0, 2.5), at(0, 0, 2.0), 110 * e, (.55, .70, .95), 4.0 * k)); return L


def light(L, f):
    for o in L: o.data.energy *= f


def shot(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)


def pixels(path):
    i = bpy.data.images.load(path); w, h = i.size; a = np.empty(w * h * 4, F); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)[::-1]


def montage(files, cols, path):
    ims = [pixels(f) for f in files]; ims += [np.zeros_like(ims[0])] * (-len(ims) % cols); a = np.concatenate([np.concatenate(ims[i:i + cols], 1) for i in range(0, len(ims), cols)], 0)[::-1].copy(); a[..., 3] = 1
    i = bpy.data.images.new("m", a.shape[1], a.shape[0]); i.pixels.foreach_set(a.ravel()); i.filepath_raw = path; i.file_format = "PNG"; i.save()


def sheet(glb, anim, times, path, tmp, yaw=90, size=(320, 214), span=10.0, ctr=(0, .5, 2.4), cols=3, samples=14, k=1.35, pitch=8, hide=(), extra=None):
    """Contact sheet.  The creature really travels over fixed tiles at groundSpeed while the camera follows.  yaw 90 = seen from its right side."""
    s = scene(*size, samples); tiles(); c = Creature(glb); c.hide(*hide); A = c.js["animations"][anim]; L = rig_lights(k, flip=-1 if np.sin(np.radians(yaw)) > .2 else 1); light(L, 1.7); cam = camera((0, 0, 0), (0, 0, 1), ortho=span); files = []; home = [o.location.copy() for o in L]
    if extra: extra(c)
    a, p = np.radians(yaw), np.radians(pitch); d = Vector((np.sin(a) * np.cos(p), np.cos(a) * np.cos(p), np.sin(p)))
    for i, t in enumerate(times):
        y = A.get("groundSpeed", 0) * t; c.play(anim, t, at=(0, y, 0))
        for o, h in zip(L, home): o.location = h + Vector((0, y, 0))
        T = Vector((ctr[0], ctr[1] + y, ctr[2])); cam.location = T + d * 40; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        f = os.path.join(tmp, "%s_%s_%02d.png" % (c.js["asset"], anim, i)); shot(f); files.append(f)
    montage(files, cols, path)


def portrait(glb, path, yaw=-35, anim=None, t=0, size=(720, 540), dist=20, look=(0, .4, 2.2), lens=70, height=3.2, k=1.35, samples=24, hide=(), glow=2.0, backdrop=-11, light=1.5):
    s = scene(*size, samples); m = simple_mat("floor", (.050, .056, .066)); plane(120, (0, 0, 0), m); plane(120, (0, backdrop, 0), m, (90, 0, 0)); L = rig_lights(k)
    for o in L: o.data.energy *= light
    lamp("SPOT", (0, backdrop + 6 * k, 7 * k), (0, backdrop, 3.2 * k), 420 * k * k, (.40, .56, .80), 2.0, spot_size=1.9, spot_blend=1.0)
    c = Creature(glb, glow); c.hide(*hide); c.yaw = -yaw
    c.play(anim, t) if anim else c.place()
    camera((0, dist, height), look, lens); shot(path); return c
