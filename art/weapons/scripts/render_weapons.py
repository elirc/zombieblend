"""run-blender.sh 150 render_weapons.py <log> <mode> [ids...]   mode: views | lineup.  Renders the exported GLBs, not the source scene."""
import os, sys, json, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.dirname(HERE)
import bpy, numpy as np
from mathutils import Vector
import mm_bl
IDS = ['ticket_puncher', 'midway_carbine', 'rattler_smg', 'ringmaster_12', 'coaster_ar', 'high_striker', 'calliope_lmg']
P = os.path.join(ROOT, 'previews')

def load(i, loc=(0, 0, 0), rot=0.0):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'glb', i + '.glb')); new = [o for o in bpy.data.objects if o not in before]
    root = [o for o in new if o.name.split('.')[0] == i and o.parent is None][0]; root.rotation_mode = 'XYZ'; root.rotation_euler = (0, 0, rot); root.location = loc; bpy.context.view_layer.update()
    return root, [o for o in new if o.type == 'MESH']
def bb(ms):
    pts = np.array([tuple(o.matrix_world @ Vector(c)) for o in ms for c in o.bound_box]); return pts.min(0), pts.max(0)

def views(ids):
    for i in ids:
        sc = mm_bl.reset(); mm_bl.stage(sc, samples=24, world=(.010, .012, .018)); _, ms = load(i); lo, hi = bb(ms); c = (lo + hi) / 2; s = json.load(open(os.path.join(ROOT, 'glb', i + '.json')))['attachments']['Sight']; s = Vector((s[0], -s[2], s[1])); L = max(hi[1] - lo[1], (hi[2] - lo[2]) * 16 / 9) * 1.08; k = L / 4.2
        a = [mm_bl.light('key', (4*k, c[1] - 2*k, c[2] + 5*k), c, 260*k*k, 2.5*k, (1, .93, .82)), mm_bl.light('rim', (-1.5*k, c[1] + 2.0*k, c[2] + 4*k), c, 200*k*k, 1.5*k, (.55, .72, 1)), mm_bl.light('fill', (5*k, c[1] + 3*k, c[2] - 2*k), c, 60*k*k, 4*k, (.7, .8, 1))]
        mm_bl.camera((12, c[1], c[2]), c, ortho=L); mm_bl.shot(os.path.join(P, i + '_side.png'))
        for l in a: bpy.data.objects.remove(l)
        mm_bl.light('key', (-2.2, s.y - 1.5, s.z + 3.2), (0, s.y + 1, s.z - .3), 95, 1.6, (1, .93, .82)); mm_bl.light('rim', (2.6, s.y + 3.5, s.z + 2.2), (0, s.y + 1.2, s.z - .2), 110, 1.2, (.55, .72, 1)); mm_bl.light('fill', (2.5, s.y - 2.2, s.z + .8), (0, s.y + .6, s.z - .2), 30, 2.0, (.8, .85, 1))
        mm_bl.camera((.86, s.y - 1.30, s.z + .72), (.10, s.y + 1.0, s.z - .50), fov=56); mm_bl.shot(os.path.join(P, i + '_fp.png'))                     # behind and right of the grip
        mm_bl.camera((-.50, s.y - .95, s.z + .36), (-.30, s.y + 1.8, s.z - .30), fov=64); mm_bl.shot(os.path.join(P, i + '_viewmodel.png'))        # as a player sees it: gun low right
def lineup():
    sc = mm_bl.reset(); mm_bl.stage(sc, samples=28, world=(.012, .014, .021)); mm_bl.plane(0); mm_bl.figure(-8.2, 0)
    spots = {'ticket_puncher': (-4.55, 5.0), 'high_striker': (-2.0, 5.0), 'rattler_smg': (.95, 5.05), 'midway_carbine': (-3.7, 2.95), 'coaster_ar': (1.0, 2.95), 'ringmaster_12': (-3.8, .85), 'calliope_lmg': (.95, .85)}
    for i, (x, z) in spots.items(): load(i, (x, 0, z), -math.pi / 2)        # muzzle to +X, camera sees the right-hand side
    mm_bl.light('key', (-6, -10, 9), (-1.5, 0, 2.6), 1500, 5, (1, .93, .82)); mm_bl.light('rim', (3, 7, 9), (-1.5, 0, 2.8), 1500, 5, (.55, .72, 1)); mm_bl.light('fill', (7, -10, 2.5), (0, 0, 2.6), 650, 6, (.8, .86, 1))
    mm_bl.camera((-3.2, -26, 3.7), (-3.2, 0, 2.85), fov=33.5); mm_bl.shot(os.path.join(P, 'weapons_lineup.png'))
if __name__ == '__main__':
    mode, ids = sys.argv[2], sys.argv[3:] or IDS
    lineup() if mode == 'lineup' else views(ids)
