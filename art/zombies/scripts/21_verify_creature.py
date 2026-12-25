"""Re-imports creature GLBs into an empty Blender scene and compares them with their JSON.  args: file.glb [...]"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zlib_common import *
bad = []
for path in sys.argv[2:]:
    path = os.path.abspath(path); js = json.load(open(path[:-4] + ".json")); reset(); bpy.ops.import_scene.gltf(filepath=path); bpy.context.view_layer.update()
    ms = {o.name: o for o in bpy.data.objects if o.type == "MESH"}; es = [o for o in bpy.data.objects if o.type == "EMPTY"]; other = [o.name for o in bpy.data.objects if o.type not in ("MESH", "EMPTY")]; b = []
    if sorted(ms) != sorted(js["meshes"]): b.append("mesh names")
    if len(es) != 1 or es[0].name != js["asset"] or other or any(o.parent != es[0] for o in ms.values()): b.append("hierarchy")
    for n, o in ms.items():
        V = np.array([o.matrix_world @ q.co for q in o.data.vertices]); q = js["meshes"][n]
        if len(o.data.polygons) != q["triangles"] or np.abs(V.min(0) - q["min"]).max() > .002 or np.abs(V.max(0) - q["max"]).max() > .002: b.append(n + " differs")
        if np.abs(np.array(o.matrix_world.translation)).max() > 1e-5: b.append(n + " origin is not the ground centre")
    t = sum(len(o.data.polygons) for o in ms.values()); print("%s: %d meshes under '%s', %d triangles, image %s -> %s" % (js["asset"], len(ms), es[0].name, t, [tuple(i.size) for i in bpy.data.images if i.size[0]], "FAIL " + str(b) if b else "PASS")); bad += b
if bad: sys.exit(3)
print("ALL PASS")
