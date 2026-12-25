"""run-blender.sh 170 render_boss.py <log> <mode> [...]   Renders and motion checks from the EXPORTED .glb and .json only.
modes: stills [front tq back face] | sheet <clip> <view> <first> <count> <of> | scale | gaps [clips]"""
import json, math, os, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); ART = os.path.abspath(os.path.join(ROOT, '..', '..')); sys.path.insert(0, HERE)
import bpy, numpy as np
from mathutils import Matrix, Vector
import boss_anim as an, mm_bl
ID = 'grand_cacophony'; P = os.path.join(ROOT, 'previews'); WARM, COOL = (1, .90, .76), (.50, .68, 1); JS = json.load(open(os.path.join(ROOT, 'glb', ID + '.json')))
M = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float)      # Blender -> Roblox
BRIGHT = {'Glow_Eyes': 1.5, 'Glow_Mouth': 1.8, 'Glow_Bulbs': 1.6, 'Glow_Weak_Furnace': 2.2, 'Glow_Weak_Boiler': 2.2, 'Glow_Weak_ValveR': 2.0, 'Glow_Weak_ValveL': 2.0}

def load(lit=True):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'glb', ID + '.glb')); new = [o for o in bpy.data.objects if o not in before]; ms = {o.name: o for o in new if o.type == 'MESH'}
    assert set(ms) == set(JS['parts']), set(ms) ^ set(JS['parts'])
    for k, o in ms.items():
        assert len(o.data.polygons) == JS['triangles'][k]; w = o.matrix_world.translation; j = next(q for q in JS['joints'] if q['name'] == JS['parts'][k]['joint']); assert np.allclose((w.x, w.z, -w.y), j['position'], atol=2e-3), k; o.rotation_mode = 'QUATERNION'
        if k.startswith('Glow') and lit:
            m = o.data.materials[0].copy(); o.data.materials[0] = m; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); s = b.inputs['Base Color'].links[0].from_socket; m.node_tree.links.new(s, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = BRIGHT[k]
    return ms
def fk(clip, t):
    """poses straight from the JSON: joints table + clip tracks"""
    rot, pos = an.sample(JS['clips'][clip], t); W = {}
    for j in JS['joints']:
        R = an.Rm(rot.get(j['name'], (0, 0, 0))); o = np.array(j['offset']) + np.array(pos.get(j['name'], (0, 0, 0)))
        if j['parent']: Rp, tp = W[j['parent']]; W[j['name']] = (Rp @ R, tp + Rp @ o)
        else: W[j['name']] = (R, o)
    return W
def pose(ms, clip, t, move=(0, 0, 0)):
    W = fk(clip, t)
    for k, o in ms.items(): R, p = W[JS['parts'][k]['joint']]; Rb = M.T @ R @ M; pb = M.T @ p + np.array(move); o.location = pb; o.rotation_quaternion = Matrix(Rb.tolist()).to_quaternion()
    bpy.context.view_layer.update()
def lights(k=1.0):
    mm_bl.light('key', (-11, 17, 17), (0, 0, 6.5), 4600 * k, 6, WARM); mm_bl.light('fill', (14, 17, 6), (0, 0, 6), 1100 * k, 9, (.8, .86, 1)); mm_bl.light('rim', (11, -15, 17), (0, 0, 8), 5200 * k, 5, COOL); mm_bl.light('rim2', (-15, -11, 9), (0, 0, 7), 1900 * k, 5, COOL)
def scene(w, h, s=24): sc = mm_bl.reset(); mm_bl.stage(sc, w, h, samples=s, world=(.010, .012, .019)); mm_bl.plane(0, (.030, .032, .040)); return sc
EYES = dict(front=((0, 32, 5.5), (0, 0, 6.3), 26), tq=((-15.5, 26, 4.2), (0, 0, 6.4), 27), back=((16, -27, 7.5), (0, 0, 6.3), 27), side=((32, 0, 6), (0, 0, 6.3), 27), face=((-4.2, 13.5, 6.4), (0, .8, 8.6), 34), hero=((7.5, 19.5, 1.7), (.9, 0, 7.9), 50))

def stills(names):
    scene(720, 720); ms = load(); lights(); t0 = time.time()
    for n in names or list(EYES):
        if time.time() - t0 > 95: print('LATER', n); continue
        e, c, f = EYES[n]; pose(ms, 'slam' if n == 'hero' else 'idle', 1.6 if n == 'hero' else 0.0); mm_bl.camera(e, c, fov=f); mm_bl.shot(os.path.join(P, f'{ID}_{n}.png'))
def moments(clip, of):
    """the times on a contact sheet: evenly spaced, or chosen so the wind-up, the blow and the recovery are all there"""
    c = JS['clips'][clip]; d = c['duration']; hit = next((e['time'] for e in c['events'] if e['name'] == 'impact'), 0); special = dict(slam=[0, .7, 1.3, 1.7, 1.87, hit, 2.55, 3.1], sweep=[0, .7, 1.25, 1.6, 1.85, 2.05, 2.3, 3.2], stagger=[0, .22, .55, 1.0, 2.4, 3.35, 3.6, 4.6], death=[0, .3, .9, 1.55, 2.0, 2.4, 3.05, 5.2])
    return special[clip] if of == 8 and clip in special else [(d * (of - 1) / of if c['loop'] else d) * i / (of - 1) for i in range(of)]
def marks():
    """chalk lines across the floor, one per stud, a bright one every 5: a sliding foot shows against them"""
    a, b = mm_bl.flat_mat('chalk', (.16, .17, .20)), mm_bl.flat_mat('chalk5', (.62, .50, .24))
    for y in range(-14, 21):
        w = .05 if y % 5 else .09; me = bpy.data.meshes.new('mark'); me.from_pydata([(-9, y - w, .012), (9, y - w, .012), (9, y + w, .012), (-9, y + w, .012)], [], [(0, 1, 2, 3)]); me.materials.append(a if y % 5 else b); bpy.context.scene.collection.objects.link(bpy.data.objects.new('mark', me))
def sheet(clip, view, first, count, of):
    """frames first..first+count-1 of an evenly spaced set of `of`, as small tiles joined later by join.py"""
    d = JS['clips'][clip]['duration']; scene(384, 400, 14); marks(); ms = load(); lights(); T_ = moments(clip, of)
    open(os.path.join(P, 'tiles', f'{clip}_{view}.json'), 'w').write(json.dumps(T_))
    for i in range(first, min(first + count, of)):
        t = T_[i]; mv = (0, JS['clips'][clip].get('speed_studs_per_second', 0) * t, 0); pose(ms, clip, t, mv); c = np.array((0, mv[1] * (1 if view not in ('side', 'left') else 0), 5.4)); y = d * JS['clips'][clip].get('speed_studs_per_second', 0) / 2 if view in ('side', 'left') else 0
        e = dict(side=(37, y, 5.6), left=(-37, y, 5.6), tq=(-22 + 0, 24 + c[1], 7), front=(0, 33 + c[1], 6.5), back=(16, -28 + c[1], 8))[view]; mm_bl.camera(e, (0, y if view in ('side', 'left') else c[1] + (1.0 if clip == 'slam' else 0), 5.4), fov=27 if clip == 'walk' else 43 if clip == 'sweep' else 33); mm_bl.shot(os.path.join(P, 'tiles', f'{clip}_{view}_{i:02d}.png'))
def gaps(names):
    """every joint must stay closed (parent and child meshes overlap) and parts that are not neighbours must not cut into each other"""
    from mathutils.bvhtree import BVHTree
    ms = load(False); T = {}
    for k, o in ms.items(): T[k] = (np.array([tuple(v.co) for v in o.data.vertices]), [tuple(p.vertices) for p in o.data.polygons])
    par = {j['name']: j['parent'] for j in JS['joints']}; body = [k for k in ms if not k.startswith('Glow')]; near = {frozenset((k, par[k])) for k in par if par[k]}; grand = {frozenset((k, par.get(par[k]))) for k in par if par[k] and par.get(par[k])}
    def trees(W): return {k: BVHTree.FromPolygons([tuple(p) for p in T[k][0] @ (M.T @ W[JS['parts'][k]['joint']][0] @ M).T + M.T @ W[JS['parts'][k]['joint']][1]], T[k][1]) for k in body}
    rest = {j['name']: (np.eye(3), np.array(j['position'])) for j in JS['joints']}; B = trees(rest); base = {}
    for i, a in enumerate(body):
        for b in body[i+1:]: base[frozenset((a, b))] = len(B[a].overlap(B[b]))
    print('rest pose, touching parts that are not neighbours:', sorted((tuple(sorted(k)), n) for k, n in base.items() if n and k not in near)); t0 = time.time(); worst = {}; opened = {}
    for c in names or JS['clips']:
        d = JS['clips'][c]['duration']; n = int(d / .1) + 1; low = (9, '', 0)
        for i in range(n):
            t = min(i * .1, d); W = fk(c, t); B = trees(W)
            for k in body:
                z = (T[k][0] @ (M.T @ W[JS['parts'][k]['joint']][0] @ M).T + M.T @ W[JS['parts'][k]['joint']][1])[:, 2].min()
                if z < low[0]: low = (round(float(z), 3), k, round(t, 2))
            for i_, a in enumerate(body):
                for b in body[i_+1:]:
                    f = frozenset((a, b)); q = B[a].overlap(B[b])
                    if f in near:
                        if not q and base[f]: opened.setdefault((c, tuple(sorted(f))), []).append(round(t, 2))
                    elif len(q) > base[f] + 1:
                        w = worst.setdefault((c, tuple(sorted(f)), 'grandparent' if f in grand else ''), [0, 0, []]); w[2].append(round(t, 2))
                        if len(q) > w[0]: w[0], w[1] = len(q), round(t, 2)
        print(c, 'frames', n, 'lowest point', low, round(time.time() - t0, 1), 's')
    print('JOINT GAPS:', opened or 'none'); print('CROSSING PARTS (clip, parts): triangle pairs at worst, time of worst, first..last time'); [print('  ', k, v[0], v[1], f'{v[2][0]}..{v[2][-1]}') for k, v in sorted(worst.items(), key=lambda x: -x[1][0])]
def scale():
    scene(960, 540, 28); ms = load(); lights(1.15); pose(ms, 'idle', 0); before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ART, 'zombies', 'glb', 'zombie_clown.glb')); r = [o for o in bpy.data.objects if o not in before and o.parent is None]; bpy.context.view_layer.update()
    for o in r: o.location.x += -8.6; o.location.y += 1.0
    f = mm_bl.figure(8.8, 1.0, (.16, .19, .24)); [setattr(o, 'scale', (5 / 5.175,) * 3) for o in f]; mm_bl.camera((0, 34, 4.6), (0, 0, 6.0), fov=42); mm_bl.shot(os.path.join(P, f'{ID}_scale.png'))
if __name__ == '__main__':
    m, a = sys.argv[2], sys.argv[3:]
    if m == 'stills': stills(a)
    elif m == 'sheet': os.makedirs(os.path.join(P, 'tiles'), exist_ok=True); sheet(a[0], a[1], int(a[2]), int(a[3]), int(a[4]))
    elif m == 'gaps': gaps(a)
    else: scale()
