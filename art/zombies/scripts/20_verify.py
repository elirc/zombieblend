"""Independent read-back of every exported GLB: raw bytes first, then a Blender re-import."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zlib_common import *
import zglb
bad = []
for v_ in [a for a in sys.argv[2:]] or VARIANTS:
    path = out("glb", "zombie_%s.glb" % v_)
    b, total, size = zglb.check(path); bad += b
    reset(); bpy.ops.import_scene.gltf(filepath=path); bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o.type == "MESH"]; es = [o for o in bpy.data.objects if o.type == "EMPTY"]; other = [o.name for o in bpy.data.objects if o.type not in ("MESH", "EMPTY")]
    P = np.concatenate([np.array([o.matrix_world @ v3.co for v3 in o.data.vertices]) for o in ms]); t = sum(len(o.data.polygons) for o in ms); s = np.ptp(P, axis=0)
    ok = sorted(o.name for o in ms) == sorted(PARTS) and len(es) == 1 and es[0].name == "zombie_" + v_ and not other and t == total and abs(s - size).max() < .002 and all(o.parent == es[0] for o in ms)
    print("  re-import in Blender: %d meshes under '%s', %d triangles, size %.3f x %.3f x %.3f, image %s -> %s" % (len(ms), es[0].name, t, *s, [tuple(i.size) for i in bpy.data.images if i.size[0]], "PASS" if ok else "FAIL"))
    if not ok: bad.append(v_ + " re-import mismatch")
if bad: sys.exit(3)
print("ALL PASS")
