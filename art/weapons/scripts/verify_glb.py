"""python verify_glb.py            Independent check of every exported GLB (plain Python, no Blender): node names, sizes, pivots,
facing, triangle counts, closed meshes, embedded texture and agreement with the sidecar JSON. Exit code 1 on any failure."""
import json, os, struct, sys
import numpy as np
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
W = dict(ticket_puncher=1.4, midway_carbine=4.0, rattler_smg=2.6, ringmaster_12=3.8, coaster_ar=3.6, high_striker=1.8, calliope_lmg=4.4)
PK = ((4, 7.5, 3), 3000, ('Body', 'Glow'))
P = dict(perk_machine=PK, perk_second_act=PK, perk_strongman_tonic=PK, perk_jitter_fizz=PK, perk_barkers_brew=PK, lucky_dip=((6, 3, 3), 1500, ('Body', 'Lid')), board_a=((7.5, 1, .3), 100, ('board_a',)), board_b=((7.5, 1, .3), 100, ('board_b',)), board_c=((7.5, 1, .3), 100, ('board_c',)),
         barricade_frame=((16, 8, 1), 600, ('barricade_frame',)), power_switch=((2.5, 4, 1), 800, ('Body', 'Lever')), wallbuy_sign=((5, 3, .3), 300, ('wallbuy_sign',)), gate=((12, 9, 1), 800, ('gate',)),
         cage_wagon=((6.5, 9.65, 12.8), 2500, ('Body', 'Door')), arena_gate=((12, 9.6, 1), 1200, ('arena_gate',)), cover_stall=((8, 5.3, 2.6), 800, ('cover_stall',)), cover_stall_wrecked=((7.8, 2.2, 2.9), 800, ('cover_stall_wrecked',)), boss_crate=((5.7, 5.55, 4.45), 1500, ('Body', 'Lid', 'Glow')))
OFFC = dict(cage_wagon=.6, cover_stall=.6, cover_stall_wrecked=.6)      # origin is the footprint centre of the wagon box / the counter, not of the overhangs
CT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)

def read(path):
    d = open(path, 'rb').read(); magic, ver, ln = struct.unpack_from('<4sII', d); assert magic == b'glTF' and ln == len(d); n, _ = struct.unpack_from('<I4s', d, 12); g = json.loads(d[20:20+n]); b = d[20+n+8:]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); c = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', dt.itemsize * c)
        return np.stack([np.frombuffer(b, dt, c, o + k*st) for k in range(a['count'])]) if st != dt.itemsize * c else np.frombuffer(b, dt, a['count'] * c, o).reshape(a['count'], c)
    meshes, empties = {}, {}
    def walk(i, T):
        nd = g['nodes'][i]; assert not any(k in nd for k in ('rotation', 'scale', 'matrix')), f"{nd['name']} has rotation/scale"; T = T + np.array(nd.get('translation', (0, 0, 0)), float)
        if 'mesh' in nd:
            pr = g['meshes'][nd['mesh']]['primitives']; assert len(pr) == 1, 'more than one material'; pr = pr[0]; assert pr.get('mode', 4) == 4; at = pr['attributes']
            meshes[nd['name']] = dict(v=acc(at['POSITION']).astype(float) + T, n=acc(at['NORMAL']).astype(float), uv=acc(at['TEXCOORD_0']).astype(float), i=acc(pr['indices']).astype(int).reshape(-1, 3), origin=T, attrs=sorted(at), mat=pr['material'])
        else: empties[nd['name']] = T
        for c in nd.get('children', []): walk(c, T)
    roots = g['scenes'][g.get('scene', 0)]['nodes']; [walk(i, np.zeros(3)) for i in roots]; imgs = []
    for im in g.get('images', []): v = g['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0); assert b[o:o+8] == b'\x89PNG\r\n\x1a\n'; imgs.append(struct.unpack('>II', b[o+16:o+24]))
    return g, [g['nodes'][i]['name'] for i in roots], meshes, empties, imgs

def closed(m):
    """weld the split vertices, then every directed edge must be matched by exactly one reverse edge; volume must be positive"""
    key = np.round(m['v'], 5); _, w = np.unique(key, axis=0, return_inverse=True); w = w.reshape(-1); t = w[m['i']]; e = {}
    for a, b, c in t:
        for p, q in ((a, b), (b, c), (c, a)): e[(p, q)] = e.get((p, q), 0) + 1
    bad = sum(1 for (p, q), c in e.items() if e.get((q, p), 0) != c); v = m['v'][m['i']]; vol = np.einsum('ij,ij->i', v[:, 0], np.cross(v[:, 1], v[:, 2])).sum() / 6; return bad, vol

def boxhit(m, lo, hi):
    """how many triangles touch an axis-aligned box (separating axis test)"""
    lo, hi = np.array(lo, float), np.array(hi, float); c, h = (lo + hi) / 2, (hi - lo) / 2; T = m['v'][m['i']] - c; ok = np.all((T.min(1) <= h) & (T.max(1) >= -h), axis=1); T = T[ok]; n = 0
    for t in T:
        e = (t[1] - t[0], t[2] - t[1], t[0] - t[2]); ax = [np.cross(e[0], e[1])] + [np.cross(a, b) for a in np.eye(3) for b in e]; n += all(p.min() <= r and p.max() >= -r for p, r in ((t @ a, np.abs(a) @ h) for a in ax if a @ a > 1e-12))
    return n
fails = []
def check(i, kind):
    d = os.path.join(ART, kind, 'glb'); g, roots, ms, em, imgs = read(os.path.join(d, i + '.glb')); js = json.load(open(os.path.join(d, i + '.json')))
    def need(ok, msg):
        if not ok: fails.append(f'{i}: {msg}'); print('   FAIL', i, msg)
    V = np.concatenate([m['v'] for m in ms.values()]); lo, hi = V.min(0), V.max(0); s = hi - lo; tris = {k: len(m['i']) for k, m in ms.items()}; tot = sum(tris.values())
    for k, m in ms.items():
        bad, vol = closed(m); need(bad == 0, f'{k} open or inconsistent edges: {bad}'); need(vol > 0, f'{k} inside out'); need(m['uv'].min() >= 0 and m['uv'].max() <= 1, f'{k} UV outside 0..1'); need(abs(np.linalg.norm(m['n'], axis=1) - 1).max() < .01, f'{k} normals'); need(m['attrs'] == ['NORMAL', 'POSITION', 'TEXCOORD_0'], str(m['attrs']))
        f = m['v'][m['i']]; fn = np.cross(f[:, 1]-f[:, 0], f[:, 2]-f[:, 0]); fn /= np.linalg.norm(fn, axis=1, keepdims=True); need((np.einsum('ij,ij->i', fn, m['n'][m['i'][:, 0]]) > 0).mean() > .98, f'{k} normals point away from the faces')
    need(len(roots) == 1, f'roots {roots}'); need(len(imgs) == 1, f'images {imgs}'); need(js['triangles']['total'] == tot, 'JSON triangle total'); need(np.allclose(js['bounds']['min'], lo, atol=2e-3) and np.allclose(js['bounds']['max'], hi, atol=2e-3), 'JSON bounds')
    if kind == 'weapons':
        need(roots == [i], str(roots)); need(set(ms) <= {i + x for x in ('_Body', '_Mag', '_Action')} and i + '_Body' in ms, f'names {sorted(ms)}'); need(tot <= 2500, f'{tot} tris'); need(max(imgs[0]) <= 256, 'texture size'); need(abs(s[2] - W[i]) <= .1, f'length {s[2]:.3f}')
        need(set(em) == {i, 'ATT_Muzzle', 'ATT_Sight', 'ATT_LeftGrip', 'ATT_Eject'}, f'empties {sorted(em)}'); need(all(np.allclose(em['ATT_' + k], p, atol=1e-3) for k, p in js['attachments'].items()), 'attachments differ from JSON')
        mz = em['ATT_Muzzle']; need(abs(mz[2] - lo[2]) < .02 and lo[2] < -abs(hi[2]), 'muzzle not at the -Z (LookVector) end'); need(em['ATT_Eject'][0] > 0, 'ejection side'); need(all(np.allclose(m['origin'], 0) for m in ms.values()), 'object origins')
        need(em['ATT_Sight'][1] > mz[1], 'sight below bore')
    else:
        sz, bud, names = P[i]; need(tuple(sorted(ms)) == tuple(sorted(names)), f'names {sorted(ms)}'); need(tot <= bud, f'{tot} tris > {bud}'); need(max(imgs[0]) <= 512, 'texture size'); need(np.all(np.abs(s - np.array(sz)) <= .1), f'size {np.round(s, 3)} vs {sz}'); need(abs(lo[1]) < .01 and abs(lo[0]+hi[0]) < max(OFFC.get(i, 0), .12) and abs(lo[2]+hi[2]) < max(OFFC.get(i, 0), .12), 'origin')
        for k, pv in js['pivots'].items(): need(np.allclose(ms[k]['origin'], pv['point'], atol=1e-3), f'{k} pivot')
        if i == 'cage_wagon':                                # a 3.5 x 5.5 x 9 hound stands inside, and walks straight out of the open doorway
            c = np.array(js['inside']['centre']); y0 = js['doorway']['floor']; need(boxhit(ms['Body'], (-1.75, y0 + .02, c[2] - 4.5), (1.75, y0 + 5.52, c[2] + 4.5)) == 0, 'hound does not fit inside'); need(boxhit(ms['Body'], (-1.75, y0 + .12, -20), (1.75, y0 + 5.62, c[2])) == 0, 'doorway or path out is blocked')      # it steps over a 0.11 door sill
        if i == 'boss_crate':                                # lid swings through 100 degrees without going below its hinge into the box behind
            need(ms['Lid']['v'][:, 1].min() > js['pivots']['Lid']['point'][1] - .5, 'lid hangs too low')
        if i == 'barricade_frame': f = V[ms[i]['i']] if len(ms) == 1 else None; need(not ((f[:, :, 0].min(1) < 3.49) & (f[:, :, 0].max(1) > -3.49) & (f[:, :, 1].min(1) < 6.99)).any(), 'opening blocked')
    print(f"{'ok  ' if not any(x.startswith(i + ':') for x in fails) else 'BAD '}{i:21s} W {s[0]:6.3f}  H {s[1]:6.3f}  D {s[2]:6.3f}  tris {tot:5d}  tex {imgs[0][0]}x{imgs[0][1]}  {tris}")
for i in W: check(i, 'weapons')
for i in P: check(i, 'props')
print('ALL OK' if not fails else f'{len(fails)} FAILURES'); sys.exit(bool(fails))
