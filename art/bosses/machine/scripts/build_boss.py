"""run-blender.sh 150 build_boss.py <log>   geometry + rig + clips -> .blend, .glb, .json (validated)"""
import json, os, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import bpy, numpy as np
import boss_parts as bp, boss_anim as an
import mm_bl, mm_geo
from boss_paint import ID, NAME, RIG, GLOW

CLEARANCE = dict(entrance_width=12.0, entrance_height=13.5, ceiling_height=15.0, open_radius=12.0,      # studs; verify_boss.py measures the clips against these
                 note='Spawn it inside the arena or bring it in through its own entrance: it does not fit under a 9-tall gate. The entrance size is for the walk clip only. Attacks need open_radius clear all round the root and ceiling_height above the floor.')
ARMOUR = {'Armour_DoorR': 'Glow_Weak_Furnace', 'Armour_DoorL': 'Glow_Weak_Furnace', 'Armour_Back': 'Glow_Weak_Boiler', 'Armour_ShoulderR': 'Glow_Weak_ValveR', 'Armour_ShoulderL': 'Glow_Weak_ValveL'}
WEAK = {'Glow_Weak_Furnace': ('main', (0, 0, -1)), 'Glow_Weak_Boiler': ('main', (0, 0, 1)), 'Glow_Weak_ValveR': ('minor', (0, 1, 0)), 'Glow_Weak_ValveL': ('minor', (0, 1, 0))}
r4 = lambda v: [round(float(x), 4) + 0.0 for x in v]

def clips():
    out = {}
    for n, f in an.CLIPS.items():
        c = f(); assert c['miss'] < .02, (n, 'legs cannot reach', c['miss']); R, P = an.to_tracks(c)
        for k, K in R.items():
            for q in K:
                for a in range(3): lo, hi = an.LIMITS[k][a]; assert lo - .2 <= q[1 + a] <= hi + .2, (n, k, q, 'outside limits')
        d = dict(duration=c['duration'], loop=c['loop'], hold_last_pose=bool(c.get('hold')), events=[dict(time=round(t, 3), name=e, part=p) for t, e, p in c['events']], planted_feet={('Foot' + s): [[round(a, 3), round(b, 3)] for a, b in v] for s, v in c['planted'].items()}, rotations=R, positions=P)
        if 'stride' in c: d.update(studs_per_loop=c['stride'], speed_studs_per_second=c['speed'])
        if 'hit' in c: d['hit_window'] = list(c['hit'])
        if 'exposed' in c: d['weak_spots_exposed'] = list(c['exposed'])
        out[n] = d
    # measured attack reach, straight from the poses
    W = lambda n, t: an.fk(*an.sample(out[n], t)); hit = next(e['time'] for e in out['slam']['events'] if e['name'] == 'impact'); p = an.carry(W('slam', hit), 'Hammer', an.HAND['Hammer']); assert p[:, 1].min() < .06, ('mallet misses the ground', p[:, 1].min()); lowp = p[p[:, 1] < p[:, 1].min() + .3].mean(0); out['slam']['impact_point'] = r4((lowp[0], 0, lowp[2]))
    P = [np.concatenate([an.carry(W('sweep', t), k, an.HAND[k]) for k in ('ClawFingerA', 'ClawFingerB', 'ClawThumb')]) for t in np.arange(out['sweep']['hit_window'][0], out['sweep']['hit_window'][1] + .001, .04)]; b = [np.degrees(np.arctan2(-q.mean(0)[0], -q.mean(0)[2])) for q in P]
    out['sweep']['reach'] = dict(radius=round(max(float(np.hypot(q[:, 0], q[:, 2]).max()) for q in P), 2), lowest=round(min(float(q[:, 1].min()) for q in P), 2), highest=round(max(float(q[:, 1].max()) for q in P), 2), from_bearing=round(float(b[0]), 1), to_bearing=round(float(b[-1]), 1), note='bearing in degrees from straight ahead, + = towards its left (-X)')
    return out

def main():
    t = time.time(); A, P = bp.build(); mm_bl.reset(); coll = bpy.data.collections.new(ID); bpy.context.scene.collection.children.link(coll)
    root = mm_bl.empty(ID, (0, 0, 0), None, coll, 1.0, 'PLAIN_AXES'); mat = mm_bl.material(A, os.path.join(ROOT, 'textures')); obs = []; info = {}; tris = {}
    for k, g in P.items():
        assert mm_geo.closed_ok(g) and not mm_geo.degenerate(g), k; j = GLOW.get(k, k); piv = np.array(RIG[j][1], float); V = np.array(g.v); lo, hi = V.min(0), V.max(0)
        info[k] = dict(joint=j, centre=mm_bl.rbx((lo + hi) / 2), size=r4(((hi - lo)[0], (hi - lo)[2], (hi - lo)[1]))); info[k]['centre_from_joint'] = r4(np.array(mm_bl.rbx((lo + hi) / 2 - piv)))
        g.v = [tuple(p) for p in V - piv]; o = mm_bl.mesh_object(g, k, mat, root, coll); o.location = piv; obs.append(o); tris[k] = mm_bl.check_mesh(o); assert tris[k] <= 3000, (k, tris[k])
    bpy.context.view_layer.update(); lo = np.min([np.array(o.matrix_world @ v.co) for o in obs for v in o.data.vertices], 0); hi = np.max([np.array(o.matrix_world @ v.co) for o in obs for v in o.data.vertices], 0); size = hi - lo; tot = sum(tris.values())
    assert tot <= 15000, tot; assert 11 <= size[2] <= 13, size; assert abs(lo[2]) < .01, lo; assert size[0] <= 11, size
    cab = info['Torso']['size'][0]; assert cab <= 8, cab
    glb = os.path.join(ROOT, 'glb', ID + '.glb'); mm_bl.export(root, obs, glb); mm_bl.save_blend(os.path.join(ROOT, 'blend', ID + '.blend')); C = clips()
    js = dict(id=ID, name=NAME, blender=bpy.app.version_string, axes='Roblox axes, studs, relative to the ground point under the hips: (x, y, z) = Blender (x, z, -y); faces -Z (LookVector), up = +Y, its right = +X',
        size=dict(width=round(float(size[0]), 3), height=round(float(size[2]), 3), depth=round(float(size[1]), 3)), bounds=dict(min=r4((lo[0], lo[2], -hi[1])), max=r4((hi[0], hi[2], -lo[1]))), triangles=dict(tris, total=tot),
        orientation_check='mallet on its right (+X), three-fingered claw on its left (-X); round pressure gauge on +X of the belly, brass whistle on -X',
        how_to_play=['Rest pose = the file as exported. Every mesh turns about its joint; Glow_ meshes ride rigidly on the joint named in parts.<mesh>.joint.',
                     'world(joint) = world(parent) * CFrame.new(offset + position_track) * CFrame.Angles(rad(x), rad(y), rad(z)). A joint with no parent hangs off the model root (ground point, facing -Z).',
                     'mesh CFrame = world(joint) * CFrame.new(parts.<mesh>.centre_from_joint).', 'Tracks: rotations[joint] = [[time, x, y, z] ...] in degrees, positions[joint] = [[time, x, y, z] ...] in studs. Interpolate linearly between keys and hold the first and last. A joint with no track stays at 0.',
                     'walk: move the root forward studs_per_loop per loop. To change speed, scale playback and movement together, or the feet slide.', 'All clips except walk and death start and end in the same standing pose.'],
        joints=[dict(name=k, parent=an.PARENT[k], position=r4(an.POS[k]), offset=r4(an.OFF[k]), limits=dict(zip('xyz', [list(map(float, l)) for l in an.LIMITS[k]]))) for k in an.ORDER], parts=info,
        armour={k: dict(covers=v, joint=k, breakable=True) for k, v in ARMOUR.items()}, weak_spots={k: dict(kind=v[0], joint=GLOW[k], centre=info[k]['centre'], size=info[k]['size'], faces=list(v[1]), covered_by=[a for a, w in ARMOUR.items() if w == k]) for k, v in WEAK.items()},
        glow=[k for k in GLOW], clips=C, texture=dict(file=f'textures/{ID}.png', size=[A.w, A.h], embedded=True), colours=A.hexcolors())
    js.update(arenaOnly=True, clearance=CLEARANCE); s = json.dumps(js, indent=1, allow_nan=False); import re; s = re.sub(r'\[\s*(-?[\d.e-]+(?:,\s*-?[\d.e-]+)*)\s*\]', lambda m: '[' + re.sub(r'\s+', ' ', m[1]) + ']', s); assert json.loads(s) == json.loads(json.dumps(js)); open(os.path.join(ROOT, 'glb', ID + '.json'), 'w').write(s)
    print('OK', ID, 'size WxDxH', np.round(size, 3), 'tris', tot, 'max mesh', max(tris.values()), 'glb', os.path.getsize(glb), 'json', len(s), 'keys', {n: sum(len(K) for K in c['rotations'].values()) for n, c in C.items()}, round(time.time() - t, 1), 's'); print('slam', C['slam']['impact_point'], 'sweep', C['sweep']['reach'])
if __name__ == '__main__': main()
