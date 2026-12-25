"""run-blender.sh 150 render_props.py <log> <mode> [names...]   mode: views | lineup | perks.  Renders the exported GLBs."""
import glob, os, sys, json, math, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(ROOT, '..', 'weapons', 'scripts'))
import bpy, numpy as np
from mathutils import Vector
import mm_bl
P = os.path.join(ROOT, 'previews'); WARM, COOL = (1, .90, .76), (.50, .68, 1)

def load(i, loc=(0, 0, 0), rot=0.0, lit=True):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'glb', i + '.glb')); new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]; assert len(roots) == 1; r = roots[0]; r.rotation_mode = 'XYZ'; r.rotation_euler = (0, 0, rot); r.location = loc; ms = [o for o in new if o.type == 'MESH']
    js = json.load(open(os.path.join(ROOT, 'glb', i + '.json'))); n = sum(len(o.data.polygons) for o in ms); assert n == js['triangles']['total'], (i, n)
    for o in ms:
        if o.name.startswith('Glow') and lit:            # preview only: what the powered sign looks like in game (Neon)
            m = o.data.materials[0].copy(); o.data.materials[0] = m; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); s = b.inputs['Base Color'].links[0].from_socket; m.node_tree.links.new(s, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .85
    bpy.context.view_layer.update(); print('reimport', i, [(o.name, len(o.data.polygons)) for o in ms]); return r, ms

def views(ids):
    t0 = time.time(); ids = ids or [os.path.basename(p)[:-4] for p in sorted(glob.glob(os.path.join(ROOT, 'glb', '*.glb')))]
    for i in ids:                                            # only what is out of date, and never more than about 100 s per run
        png = os.path.join(P, i + '.png'); last = dict(lucky_dip='_open', power_switch='_swung', cage_wagon='_open', boss_crate='_open').get(i, '')
        if all(os.path.exists(q) and os.path.getmtime(q) > os.path.getmtime(os.path.join(ROOT, 'glb', i + '.glb')) for q in (png, os.path.join(P, i + last + '.png'))): print('fresh', i); continue
        if time.time() - t0 > 85: print('LATER', i); continue
        sc = mm_bl.reset(); mm_bl.stage(sc, 720, 540, samples=24, world=(.012, .014, .021)); _, ms = load(i); mm_bl.plane(0); pts = np.array([tuple(o.matrix_world @ Vector(c)) for o in ms for c in o.bound_box]); lo, hi = pts.min(0), pts.max(0); c = (lo + hi) / 2; r = float(np.linalg.norm(hi - lo)); k = r / 8
        if i == 'lucky_dip': [setattr(o, 'rotation_euler', (0, 0, 0)) for o in ms]
        mm_bl.light('key', (-5*k, 7*k, c[2] + 6*k), c, 620*k*k, 3*k, WARM); mm_bl.light('rim', (6*k, -5*k, c[2] + 5*k), c, 700*k*k, 2.5*k, COOL); mm_bl.light('fill', (7*k, 7*k, c[2]), c, 140*k*k, 5*k, (.8, .86, 1))
        d = np.array([.52, .82, .26]); d = d / np.linalg.norm(d); fit = max(r * .60, 1) / math.tan(math.radians(17)) * dict(cage_wagon=.80, boss_crate=.80, arena_gate=.74, cover_stall=.78, cover_stall_wrecked=.70).get(i, .86 if hi[0] - lo[0] > 6.5 else 1.0); e_ = 1.7 if i in ('cage_wagon', 'boss_crate', 'arena_gate', 'cover_stall', 'cover_stall_wrecked') else 1.0; [setattr(o.data, 'energy', o.data.energy * e_) for o in bpy.data.objects if o.type == 'LIGHT']
        mm_bl.camera(tuple(c + d * fit), tuple(c), fov=42); mm_bl.shot(os.path.join(P, i + '.png'))
        if i == 'lucky_dip':                                 # hinge check: lid swung open about the pivot in the JSON
            l = [o for o in ms if o.name.startswith('Lid')][0]; l.rotation_mode = 'XYZ'; l.rotation_euler = (math.radians(75), 0, 0); mm_bl.shot(os.path.join(P, i + '_open.png'))
        if i in ('cage_wagon', 'boss_crate'):                # hinge check about the JSON pivot, plus a look from behind
            k_, a_ = dict(cage_wagon=('Door', (0, 0, -115)), boss_crate=('Lid', (100, 0, 0)))[i]; l = [o for o in ms if o.name.startswith(k_)][0]; l.rotation_mode = 'XYZ'; l.rotation_euler = [math.radians(x) for x in a_]; bpy.context.view_layer.update(); mm_bl.camera(tuple(c + d * fit * 1.08), tuple(c), fov=42); mm_bl.shot(os.path.join(P, i + '_open.png'))
        if i == 'power_switch':
            l = [o for o in ms if o.name.startswith('Lever')][0]; l.rotation_mode = 'XYZ'; l.rotation_euler = (math.radians(-55), 0, 0); mm_bl.shot(os.path.join(P, i + '_swung.png'))

def row(name, items, w, h, cam, tgt, fov, key=2600):
    sc = mm_bl.reset(); mm_bl.stage(sc, w, h, samples=28, world=(.012, .014, .021)); mm_bl.plane(0)
    for i, x, y, z, rot in items:
        if i == 'figure': mm_bl.figure(x, y)
        else: load(i, (x, y, z), rot)
    cx = tgt[0]; mm_bl.light('key', (cx + 10, 17, 17), (cx, 0, 3), key, 7, WARM); mm_bl.light('key2', (cx - 13, 16, 10), (cx, 0, 3), key * .45, 7, (.85, .88, 1)); mm_bl.light('rim', (cx - 8, -14, 14), (cx, 0, 4), key * .9, 7, COOL)
    mm_bl.camera(cam, tgt, fov=fov); mm_bl.shot(os.path.join(P, name))
def perks():
    ids = ['perk_second_act', 'perk_strongman_tonic', 'perk_jitter_fizz', 'perk_barkers_brew', 'perk_machine']; row('perk_machines.png', [(n, 10 - 5*k, 0, 0, 0) for k, n in enumerate(ids)], 960, 480, (0, 27, 6.4), (0, 0, 3.7), 54)
def setpieces():
    it = [('cage_wagon', 11.0, -2.5, 0, .55), ('boss_crate', 3.4, 2.6, 0, .1), ('arena_gate', .4, -8.5, 0, 0), ('cover_stall', -9.6, -1.6, 0, 0), ('cover_stall_wrecked', -8.6, 5.6, 0, 0), ('figure', -1.6, 3.4, 0, 0)]
    row('setpieces_lineup.png', it, 960, 540, (-.4, 41, 14.0), (-.4, -1, 3.0), 45, key=6200)
def lineup():
    it = [('barricade_frame', -17.5, -5.5, 0, 0), ('figure', -17.5, -5.2, 0, 0), ('gate', 15.5, -5.5, 0, 0), ('perk_second_act', 7.4, -5.5, 0, 0), ('perk_strongman_tonic', 2.7, -5.5, 0, 0), ('perk_jitter_fizz', -2.0, -5.5, 0, 0), ('perk_barkers_brew', -6.7, -5.5, 0, 0),
          ('lucky_dip', 12.0, 4.5, 0, .12), ('power_switch', 6.2, 4.5, 0, -.1), ('wallbuy_sign', 1.0, 4.5, .4, 0), ('board_a', -6.6, 4.5, .1, 0), ('board_b', -6.6, 4.5, 1.45, 0), ('board_c', -6.6, 4.5, 2.8, 0)]
    row('props_lineup.png', it, 960, 540, (-1.6, 45, 15.0), (-1.7, -2, 2.9), 50, key=7600)
if __name__ == '__main__':
    mode, ids = sys.argv[2], sys.argv[3:]
    dict(views=lambda: views(ids), lineup=lineup, perks=perks, setpieces=setpieces)[mode]()
