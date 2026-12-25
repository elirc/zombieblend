"""run-blender.sh 150 build_props.py <log> [names...]   build + validate + .blend + .glb + .json"""
import os, sys, json, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, '..', 'weapons', 'scripts'))
import bpy, numpy as np
import mm_bl, props, setpieces
DEFS = {**props.DEFS, **setpieces.DEFS}

def validate(p, obs):
    lo, hi = mm_bl.bounds(obs); size = hi - lo; tris = {o.name: mm_bl.check_mesh(o) for o in obs}
    def need(ok, msg):
        if not ok: raise AssertionError(f"{p['id']}: {msg}")
    for a in range(3): need(abs(size[a] - p['size'][a]) <= p.get('size_tol', .1), f"size {np.round(size, 3)} vs {p['size']}")
    need(abs(lo[2]) < .01, f'does not stand on the ground: {lo[2]}'); need(abs(lo[0] + hi[0]) / 2 < p.get('centre_tol', .06) and abs(lo[1] + hi[1]) / 2 < p.get('centre_tol', .06), f'origin is not the ground centre: {np.round((lo + hi) / 2, 3)}'); need(sum(tris.values()) <= p['budget'], f"{sum(tris.values())} triangles over {p['budget']}")
    if 'opening' in p:                          # nothing may poke into the clear opening
        w, h = p['opening']; n = 0
        for o in obs:
            for poly in o.data.polygons:
                q = np.array([tuple(o.data.vertices[i].co) for i in poly.vertices]); a, b = q.min(0), q.max(0)
                if a[0] < w/2 - .005 and b[0] > -w/2 + .005 and a[2] < h - .005: n += 1
        need(n == 0, f'{n} faces inside the {w} x {h} opening')
    return lo, hi, size, tris

def main(ids):
    for i in ids or DEFS:
        t = time.time(); p = DEFS[i](); mm_bl.reset(); root, obs, _ = mm_bl.build(p, os.path.join(ROOT, 'textures'), prefix=False); bpy.context.view_layer.update(); lo, hi, size, tris = validate(p, obs)
        parts = {o.name: (mm_bl.bounds([o])) for o in obs}
        for k, pv in p['pivots'].items():       # moving parts rotate about their node origin
            o = [x for x in obs if x.name == k][0]; d = np.array(pv['point']); 
            N = [tuple(c.vector) for c in o.data.corner_normals]
            for v in o.data.vertices: v.co = [float(c) for c in np.array(v.co) - d]
            o.data.update(); o.data.normals_split_custom_set(N); o.location = pv['point']
        bpy.context.view_layer.update(); glb = os.path.join(ROOT, 'glb', i + '.glb'); mm_bl.export(root, obs, glb); mm_bl.save_blend(os.path.join(ROOT, 'blend', i + '.blend'))
        atlas = next(iter(p['parts'].values())).atlas
        side = dict(id=i, name=p['name'], blender=bpy.app.version_string, axes='Roblox axes, studs, relative to the ground centre: (x, y, z) = Blender (x, z, -y); usable front = -Z (LookVector), up = +Y', size=dict(width=round(float(size[0]), 3), height=round(float(size[2]), 3), depth=round(float(size[1]), 3)),
                    bounds=dict(min=[round(float(v), 4) for v in (lo[0], lo[2], -hi[1])], max=[round(float(v), 4) for v in (hi[0], hi[2], -lo[1])]), triangles=dict(tris, total=sum(tris.values())),
                    parts={k: dict(centre=mm_bl.rbx((a + b) / 2), size=[round(float(v), 4) for v in ((b - a)[0], (b - a)[2], (b - a)[1])]) for k, (a, b) in parts.items()},
                    pivots={k: dict(point=mm_bl.rbx(v['point']), axis=mm_bl.rbx(v['axis']), note=v['note']) for k, v in p['pivots'].items()}, texture=dict(file=f'textures/{i}.png', size=[atlas.w, atlas.h], embedded=True), colours=atlas.hexcolors(), orientation_check=p['asym'])
        if 'notes' in p: side['notes'] = p['notes']
        for k in ('inside', 'doorway'):
            if k in p: side[k] = dict(p[k], centre=mm_bl.rbx(p[k]['centre']), size=[p[k]['size'][0], p[k]['size'][2], p[k]['size'][1]]) if 'centre' in p[k] else p[k]
        if 'opening' in p: side['clear_opening'] = dict(width=p['opening'][0], height=p['opening'][1], centred=True)
        if 'board' in p: side['writing_area'] = dict(centre=mm_bl.rbx(p['board']['centre']), size=list(p['board']['size']))
        json.dump(side, open(os.path.join(ROOT, 'glb', i + '.json'), 'w'), indent=1)
        print('OK', i, 'size', np.round(size, 3), 'tris', sum(tris.values()), tris, 'glb', os.path.getsize(glb), round(time.time() - t, 1), 's')
if __name__ == '__main__': main(sys.argv[2:])
