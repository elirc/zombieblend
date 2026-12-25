"""Lights, cameras and posing for preview renders.  Always loads the exported GLBs, never the source scene."""
from zlib_common import *
import mathutils
from mathutils import Matrix, Vector

CHILD = {"UpperTorso": ("Waist", ["Head", "LeftUpperArm", "RightUpperArm"]), "Head": ("Neck", [])}
for _s in ("Left", "Right"):
    CHILD[_s + "UpperArm"] = ("Shoulder", [_s + "LowerArm"]); CHILD[_s + "LowerArm"] = ("Elbow", [_s + "Hand"]); CHILD[_s + "Hand"] = ("Wrist", [])
    CHILD[_s + "UpperLeg"] = ("Hip", [_s + "LowerLeg"]); CHILD[_s + "LowerLeg"] = ("Knee", [_s + "Foot"]); CHILD[_s + "Foot"] = ("Ankle", [])


def scene(w=720, h=540, samples=24):
    s = reset(); s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = samples
    s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 3; s.cycles.use_adaptive_sampling = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform = "AgX"
    try: s.view_settings.look = "AgX - Medium High Contrast"
    except Exception as e: print("look", e)
    s.render.image_settings.file_format = "PNG"
    wd = bpy.data.worlds.new("w"); s.world = wd
    bg = wd.node_tree.nodes.get("Background") if wd.node_tree else None
    if bg: bg.inputs[0].default_value = (.010, .013, .020, 1); bg.inputs[1].default_value = 1
    return s


def load(variant, at=(0, 0, 0), yaw=0, pose=None, ground=False):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=out("glb", "zombie_%s.glb" % variant))
    new = [o for o in bpy.data.objects if o not in before]
    root = [o for o in new if o.type == "EMPTY"][0]
    parts = {o.name.split(".")[0]: o for o in new if o.type == "MESH"}
    bpy.context.view_layer.update()
    base = Matrix.Translation(Vector(at)) @ Matrix.Rotation(np.radians(yaw), 4, "Z")
    mats = {n: Matrix.Identity(4) for n in parts}
    if pose:
        def apply(n, M):
            jn, kids = CHILD[n]
            c = Vector(JOINTS[jn]); c.x *= -1 if n.startswith("Left") else 1
            e = pose.get(n, (0, 0, 0))
            L = Matrix.Translation(c) @ mathutils.Euler([np.radians(a) for a in e], "XYZ").to_matrix().to_4x4() @ Matrix.Translation(-c)
            mats[n] = M @ L
            for k in kids: apply(k, mats[n])
        body = Matrix.Translation(Vector((0, 0, pose.get("drop", 0)))) @ (Matrix.Translation(Vector((0, 0, 2.1))) @ mathutils.Euler([np.radians(a) for a in pose.get("LowerTorso", (0, 0, 0))], "XYZ").to_matrix().to_4x4() @ Matrix.Translation(Vector((0, 0, -2.1))))
        mats["LowerTorso"] = body
        for n in ("UpperTorso", "LeftUpperLeg", "RightUpperLeg"): apply(n, body)
    for n, o in parts.items():
        w = o.matrix_world.copy(); o.parent = None; o.matrix_world = base @ mats[n] @ w
    bpy.data.objects.remove(root)
    if ground or pose:                                  # lowest foot touches the ground
        bpy.context.view_layer.update()
        z = min((o.matrix_world @ q.co).z for n, o in parts.items() if n.endswith("Foot") for q in o.data.vertices)
        for o in parts.values(): o.matrix_world = Matrix.Translation(Vector((0, 0, at[2] - z))) @ o.matrix_world
    return parts


def lamp(kind, loc, target, energy, color, size=1.0, **kw):
    l = bpy.data.lights.new(kind, kind); l.energy = energy; l.color = color
    if kind == "AREA": l.size = size
    elif kind in ("POINT", "SPOT"): l.shadow_soft_size = size
    for k, a in kw.items(): setattr(l, k, a)
    o = bpy.data.objects.new(kind, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def camera(loc, target, lens=50, ortho=None):
    c = bpy.data.cameras.new("cam"); c.lens = lens; c.clip_end = 400
    if ortho: c.type = "ORTHO"; c.ortho_scale = ortho
    o = bpy.data.objects.new("cam", c); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    return o


def simple_mat(name, col, rough=.95, emit=None, strength=0):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = strength
    return m


def plane(size, loc, mat, rot_=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=[np.radians(a) for a in rot_]); o = bpy.context.object
    o.data.materials.append(mat); return o


def studio(k=1.0):
    m = simple_mat("floor", (.050, .056, .066))
    plane(80, (0, 0, 0), m); plane(80, (0, -9, 0), m, (90, 0, 0))
    lamp("SPOT", (0, -3.0, 7.0), (0, -9, 3.2), 420 * k, (.40, .56, .80), 2.0, spot_size=1.9, spot_blend=1.0)   # glow on the backdrop
    lamp("AREA", (-4.5, 6.0, 7.5), (0, 0, 2.9), 620 * k, (1.0, .86, .66), 2.5)      # key
    lamp("AREA", (5.0, -5.0, 6.0), (0, 0, 3.2), 620 * k, (.45, .68, 1.0), 2.0)       # cool rim
    lamp("AREA", (-5.5, -4.0, 4.0), (0, 0, 3.0), 160 * k, (.45, .68, 1.0), 2.0)
    lamp("AREA", (4.0, 7.0, 2.5), (0, 0, 2.6), 90 * k, (.55, .70, .95), 4.0)          # fill


VIEW = {"front": 0, "side": 90, "back": 180, "threequarter": -35}


def single(variant, view, path):
    s = scene(480, 540, 20); studio(1.25)
    p = None
    if view.startswith("stress"):                       # joint check: hard bends at every joint
        p = {"UpperTorso": (-22, 0, 20), "Head": (12, 0, -28), "LeftUpperArm": (92, 0, 0), "RightUpperArm": (70, 0, 0), "LeftLowerArm": (55, 0, 0), "RightLowerArm": (20, 0, 0), "LeftHand": (-25, 0, 0),
             "RightHand": (25, 0, 0), "LeftUpperLeg": (45, 0, 0), "LeftLowerLeg": (-60, 0, 0), "RightUpperLeg": (-25, 0, 0), "RightLowerLeg": (-45, 0, 0), "RightFoot": (20, 0, 0)}
    if view == "posed":
        p = POSES[variant]
    load(variant, yaw=-VIEW.get(view, {"stress1": 70, "stress2": 205}.get(view, -28)), pose=p)
    camera((0, 15, 3.3), (0, 0, 2.62), 84)
    s.render.filepath = path; bpy.ops.render.render(write_still=True)


def lineup(path, names=None):
    names = names or VARIANTS
    s = scene(960, 540, 24); studio(1.6); k = len(names)
    for i, n in enumerate(names): load(n, ((i - (k - 1) / 2) * -4.4, 0, 0), yaw=-13.5 * (i - (k - 1) / 2))
    camera((0, 21, 3.4), (0, 0, 2.62), 56 if k == 3 else 42)
    s.render.filepath = path; bpy.ops.render.render(write_still=True)


def heads(path, names=None):
    names = names or VARIANTS
    s = scene(960, 480, 24); studio(.8)
    for i, n in enumerate(names):
        ps = load(n, ((i - (len(names) - 1) / 2) * -1.95, 0, 0), yaw=(16, 4, -16)[i % 3])
        for k, o in ps.items():
            if k not in ("Head", "UpperTorso"): bpy.data.objects.remove(o)
    camera((0, 11, 4.75), (0, 0, 4.45), 75)
    s.render.filepath = path; bpy.ops.render.render(write_still=True)


# shambling poses (degrees; +X rotation swings a hanging arm or leg towards +Y, the way it faces)
POSES = {
    "strongman": {"LowerTorso": (-4, 0, -8), "UpperTorso": (-16, 4, 12), "Head": (6, 6, -10), "RightUpperArm": (46, 0, -10), "RightLowerArm": (52, 0, 0), "RightHand": (-6, 0, 0),
                  "LeftUpperArm": (22, 0, 8), "LeftLowerArm": (48, 0, 0), "LeftHand": (0, 0, 0), "RightUpperLeg": (24, 0, 0), "RightLowerLeg": (-26, 0, 0), "RightFoot": (2, 0, 0),
                  "LeftUpperLeg": (-12, 0, 0), "LeftLowerLeg": (-16, 0, 0), "LeftFoot": (12, 0, 0)},
    "carny": {"LowerTorso": (-4, 0, 6), "UpperTorso": (-14, 5, -8), "Head": (-6, -9, 10), "RightUpperArm": (72, 0, -8), "RightLowerArm": (22, 0, 0), "RightHand": (-12, 0, 0),
              "LeftUpperArm": (38, 0, 6), "LeftLowerArm": (42, 0, 0), "LeftHand": (0, 0, 0), "LeftUpperLeg": (28, 0, 0), "LeftLowerLeg": (-24, 0, 0), "LeftFoot": (0, 0, 0),
              "RightUpperLeg": (-14, 0, 0), "RightLowerLeg": (-22, 0, 0), "RightFoot": (16, 0, 0), "drop": -.10},
    "clown": {"LowerTorso": (-3, 0, -6), "UpperTorso": (-12, -6, 10), "Head": (4, 14, -8), "RightUpperArm": (84, 0, -6), "RightLowerArm": (16, 0, 0), "RightHand": (-6, 0, 0),
              "LeftUpperArm": (92, 0, 8), "LeftLowerArm": (10, 0, 0), "LeftHand": (-10, 0, 0), "RightUpperLeg": (26, 0, 0), "RightLowerLeg": (-22, 0, 0),
              "LeftUpperLeg": (-12, 0, 0), "LeftLowerLeg": (-20, 0, 0), "LeftFoot": (14, 0, 0), "drop": -.09},
    "patron": {"LowerTorso": (-4, 0, 8), "UpperTorso": (-18, -8, -4), "Head": (10, -14, 6), "LeftUpperArm": (66, 0, 10), "LeftLowerArm": (34, 0, 0), "LeftHand": (-8, 0, 0),
               "RightUpperArm": (14, 0, -4), "RightLowerArm": (26, 0, 0), "RightHand": (0, 0, 0), "LeftUpperLeg": (24, 0, 0), "LeftLowerLeg": (-28, 0, 0), "LeftFoot": (6, 0, 0),
               "RightUpperLeg": (-10, 0, 0), "RightLowerLeg": (-14, 0, 0), "RightFoot": (12, 0, 0), "drop": -.07},
}
