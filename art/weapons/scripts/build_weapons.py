"""run-blender.sh 150 build_weapons.py <log> [ids...]   build + validate + .blend + .glb + .json, one weapon at a time"""
import os, sys, json, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.dirname(HERE)
import bpy, numpy as np
import mm_bl, weapons_a, weapons_b
DEFS = {f.__name__: f for f in (weapons_a.ticket_puncher, weapons_a.midway_carbine, weapons_a.rattler_smg, weapons_a.ringmaster_12, weapons_b.coaster_ar, weapons_b.high_striker, weapons_b.calliope_lmg)}

def validate(w, obs):
    lo, hi = mm_bl.bounds(obs); size = hi - lo; tris = {o.name: mm_bl.check_mesh(o) for o in obs}; at = {k: np.array(v) for k, v in w['att'].items()}
    def need(ok, msg):
        if not ok: raise AssertionError(f"{w['id']}: {msg}")
    need(abs(size[1] - w['length']) <= .1, f"length {size[1]:.3f} vs {w['length']}"); need(sum(tris.values()) <= 2500, f"{sum(tris.values())} triangles"); need(len(obs) <= 3, 'too many meshes')
    need(lo[1] < -.2 and hi[1] > .5 and hi[1] > -lo[1], 'muzzle must be the far end at +Y'); need(abs((lo[0] + hi[0]) / 2) < .2, 'not centred on X')
    need(abs(at['Muzzle'][1] - hi[1]) < .02 and abs(at['Muzzle'][2] - w['bore']) < 1e-6 and at['Muzzle'][0] == 0, 'muzzle is not the bore tip')
    need(at['Sight'][0] == 0 and at['Sight'][2] > w['bore'] and at['Sight'][1] < at['Muzzle'][1] - .5, 'sight'); need(at['Eject'][0] > .1, 'eject side'); need(at['LeftGrip'][2] < w['bore'], 'left grip')
    # aiming: nothing may cover the centre of the screen when the camera sits on ATT_Sight and looks down +Y
    for o in obs:
        ok, p, *_ = o.ray_cast(tuple(at['Sight']), (0, 1, 0)); need(not ok, f"{o.name} blocks the sight line at y={p.y:.2f}")
    # the grip point must sit inside solid geometry (something the hand closes on)
    body = obs[0]; hits = 0
    for d in ((1, 0, 0), (-1, 0, 0)):
        ok, *_ = body.ray_cast((0, 0, 0), d); hits += bool(ok)
    need(hits == 2, 'grip point is not inside the grip'); need(set(at) == {'Muzzle', 'Sight', 'LeftGrip', 'Eject'}, 'attachments')
    need(all(np.linalg.norm(p) < 5 for p in at.values()), 'attachment range'); return lo, hi, size, tris

def main(ids):
    for i in ids or DEFS:
        t = time.time(); w = DEFS[i](); mm_bl.reset(); root, obs, ats = mm_bl.build(w, os.path.join(ROOT, 'textures')); bpy.context.view_layer.update(); lo, hi, size, tris = validate(w, obs)
        glb = os.path.join(ROOT, 'glb', i + '.glb'); mm_bl.export(root, obs + ats, glb); mm_bl.save_blend(os.path.join(ROOT, 'blend', i + '.blend'))
        atlas = w['parts']['Body'].atlas
        side = dict(id=i, name=w['name'], blender=bpy.app.version_string, axes='Roblox axes, studs, relative to the grip point: (x, y, z) = Blender (x, z, -y); muzzle = -Z (LookVector), up = +Y, right = +X',
                    size=dict(length=round(float(size[1]), 3), width=round(float(size[0]), 3), height=round(float(size[2]), 3)), bounds=dict(min=[round(float(v), 4) for v in (lo[0], lo[2], -hi[1])], max=[round(float(v), 4) for v in (hi[0], hi[2], -lo[1])]),
                    triangles=dict(tris, total=sum(tris.values())), attachments={k: mm_bl.rbx(p) for k, p in w['att'].items()},
                    parts={o.name: dict(centre=mm_bl.rbx((mm_bl.bounds([o])[0] + mm_bl.bounds([o])[1]) / 2), size=[round(float(v), 4) for v in (lambda s: (s[0], s[2], s[1]))(mm_bl.bounds([o])[1] - mm_bl.bounds([o])[0])]) for o in obs},
                    texture=dict(file=f'textures/{i}.png', size=[atlas.w, atlas.h], embedded=True), colours=atlas.hexcolors(), orientation_check=w['asym'])
        if 'cyl' in w: side['cylinder_axis'] = dict(object=i + '_Mag', centre=mm_bl.rbx(w['cyl']), axis=[0, 0, -1])
        json.dump(side, open(os.path.join(ROOT, 'glb', i + '.json'), 'w'), indent=1)
        print('OK', i, 'size', np.round(size, 3), 'tris', sum(tris.values()), tris, 'glb', os.path.getsize(glb), round(time.time() - t, 1), 's')
if __name__ == '__main__': main(sys.argv[2:])
