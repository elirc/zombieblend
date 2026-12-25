"""run-blender.sh 150 reimport_check.py <log>   Imports every exported GLB back into an empty Blender scene and compares it with its sidecar JSON."""
import glob, json, os, sys
sys.dont_write_bytecode = True
import bpy, numpy as np
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); bad = 0
for kind in ('weapons', 'props'):
    for path in sorted(glob.glob(os.path.join(ART, kind, 'glb', '*.glb'))):
        i = os.path.basename(path)[:-4]; js = json.load(open(path[:-4] + '.json')); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path); bpy.context.view_layer.update()
        ms = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}; em = {o.name: o for o in bpy.data.objects if o.type == 'EMPTY'}; err = []
        tris = {k: len(o.data.loop_triangles) if o.data.calc_loop_triangles() is None else 0 for k, o in ms.items()}
        if {k: v for k, v in js['triangles'].items() if k != 'total'} != tris: err.append(f"triangles {tris} vs {js['triangles']}")
        V = np.concatenate([np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices]) for o in ms.values()]); lo, hi = V.min(0), V.max(0)
        r_lo, r_hi = np.array([lo[0], lo[2], -hi[1]]), np.array([hi[0], hi[2], -lo[1]])          # Blender (x, y, z) -> Roblox (x, z, -y)
        if not (np.allclose(r_lo, js['bounds']['min'], atol=2e-3) and np.allclose(r_hi, js['bounds']['max'], atol=2e-3)): err.append(f'bounds {r_lo} {r_hi}')
        for k, p in js.get('attachments', {}).items():
            w = em['ATT_' + k].matrix_world.translation
            if not np.allclose((w.x, w.z, -w.y), p, atol=2e-3): err.append(f'ATT_{k}')
        for k, pv in js.get('pivots', {}).items():
            w = ms[k].matrix_world.translation
            if not np.allclose((w.x, w.z, -w.y), pv['point'], atol=2e-3): err.append(f'pivot {k}')
        if any(len(o.data.materials) != 1 for o in ms.values()) or len([x for x in bpy.data.images if x.size[0]]) != 1: err.append('materials/images')
        bad += bool(err); print('BAD' if err else 'ok ', i, 'meshes', len(ms), 'size WxHxD', np.round(r_hi - r_lo, 3), tris, *err)
print('REIMPORT', 'FAILED' if bad else 'ALL OK')
if bad: sys.exit(1)
