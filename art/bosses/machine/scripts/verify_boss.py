"""python verify_boss.py     Independent check of the exported boss (plain Python, no Blender): reads grand_cacophony.glb and .json only.
Mesh names, sizes, budgets, closed shells, joints, limits, clip ends, planted feet, ground contact. Exit code 1 on any failure."""
import json, os, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(HERE, '..', 'glb', 'grand_cacophony'); W = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'weapons', 'scripts'))
src = open(os.path.join(W, 'verify_glb.py'), encoding='utf-8').read().split('fails = []')[0]; ns = {'__file__': os.path.join(W, 'verify_glb.py')}; exec(src, ns); read, closed = ns['read'], ns['closed']      # same GLB reader as the weapons
g, roots, ms, em, imgs = read(G + '.glb'); js = json.load(open(G + '.json')); fails = []
def need(ok, msg):
    if not ok: fails.append(msg); print('FAIL', msg)
V = np.concatenate([m['v'] for m in ms.values()]); lo, hi = V.min(0), V.max(0); s = hi - lo; tris = {k: len(m['i']) for k, m in ms.items()}; tot = sum(tris.values()); J = {j['name']: j for j in js['joints']}
need(roots == [js['id']], f'roots {roots}'); need(set(ms) == set(js['parts']), 'mesh names differ from JSON'); need(imgs == [(1024, 1024)], f'images {imgs}'); need(tot <= 15000 and max(tris.values()) <= 3000, f'budget {tot} {max(tris.values())}'); need({k: v for k, v in js['triangles'].items() if k != 'total'} == tris and js['triangles']['total'] == tot, 'triangle counts differ from JSON')
need(11 <= s[1] <= 13, f'height {s[1]}'); need(abs(lo[1]) < .01, 'does not stand on the ground'); need(s[0] < 11, f'width {s[0]}'); need(js['parts']['Torso']['size'][0] <= 8, 'body width'); need(np.allclose(js['bounds']['min'], lo, atol=2e-3) and np.allclose(js['bounds']['max'], hi, atol=2e-3), 'bounds')
for k, m in ms.items():
    bad, vol = closed(m); need(bad == 0 and vol > 0, f'{k}: open edges {bad}, volume {vol:.3f}'); need(m['uv'].min() >= 0 and m['uv'].max() <= 1, f'{k}: UV'); need(np.allclose(m['origin'], J[js['parts'][k]['joint']]['position'], atol=2e-3), f'{k}: origin is not on its joint')
    a, b = m['v'].min(0), m['v'].max(0); need(np.allclose((a + b) / 2, js['parts'][k]['centre'], atol=2e-3) and np.allclose(b - a, js['parts'][k]['size'], atol=2e-3), f'{k}: centre/size'); need(np.allclose((a + b) / 2 - J[js['parts'][k]['joint']]['position'], js['parts'][k]['centre_from_joint'], atol=3e-3), f'{k}: centre_from_joint')
need(ms['Hammer']['v'][:, 0].min() > 0 and ms['Claw']['v'][:, 0].max() < 0, 'mallet not on +X / claw not on -X'); need(ms['Glow_Eyes']['v'][:, 2].max() < -1.5, 'does not face -Z'); need(len([k for k in ms if k.startswith('Armour_')]) == 5 and len(js['weak_spots']) >= 2, 'armour / weak spots')
seen = set()
for j in js['joints']: need(j['parent'] is None or j['parent'] in seen, f"{j['name']} listed before its parent"); seen.add(j['name']); need(np.allclose(np.array(j['position']) - (J[j['parent']]['position'] if j['parent'] else 0), j['offset'], atol=1e-3), f"{j['name']} offset")
# is each weak spot really covered at rest? look straight at it from where a player would
def rays(k):
    w = js['weak_spots'][k]; n = np.array(w['faces'], float); c = np.array(w['centre']); P = ms[k]['v']; pts = P[(P - c) @ n > ((P - c) @ n).max() - .12]; pts = np.concatenate([pts * .9 + c * .1, [c + n * ((P - c) @ n).max()]]) + n * .02; hit = 0
    T = np.concatenate([ms[a]['v'][ms[a]['i']] for a in w['covered_by']])
    for p in pts:
        e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; h = np.cross(n, e2); d = np.einsum('ij,ij->i', e1, h); d = np.where(abs(d) < 1e-9, 1e-9, d); q = p - T[:, 0]; u = np.einsum('ij,ij->i', q, h) / d; r = np.cross(q, e1); v = r @ n / d; t = np.einsum('ij,ij->i', e2, r) / d; hit += bool(((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)).any())
    return hit / len(pts)
cover = {k: round(rays(k), 2) for k in js['weak_spots']}; need(min(cover.values()) > .9, f'weak spots not covered: {cover}')

# ---------------------------------------------------------------- motion, straight from the JSON
def Rm(a):
    x, y, z = np.radians(a); X = np.array(((1, 0, 0), (0, np.cos(x), -np.sin(x)), (0, np.sin(x), np.cos(x)))); Y = np.array(((np.cos(y), 0, np.sin(y)), (0, 1, 0), (-np.sin(y), 0, np.cos(y)))); Z = np.array(((np.cos(z), -np.sin(z), 0), (np.sin(z), np.cos(z), 0), (0, 0, 1))); return X @ Y @ Z
def at(K, t):
    if not K: return np.zeros(3)
    T = [k[0] for k in K]; return np.array([np.interp(t, T, [k[i] for k in K]) for i in (1, 2, 3)])
def fk(c, t):
    o = {}
    for j in js['joints']:
        k = j['name']; R = Rm(at(c['rotations'].get(k), t)); p = np.array(j['offset']) + at(c['positions'].get(k), t); o[k] = (R, p) if not j['parent'] else (o[j['parent']][0] @ R, o[j['parent']][1] + o[j['parent']][0] @ p)
    return o
def posed(o, k): R, p = o[js['parts'][k]['joint']]; return (ms[k]['v'] - ms[k]['origin']) @ R.T + p
stand = None; need(js.get('arenaOnly') is True, 'arenaOnly flag'); CL = js['clearance']
for n, c in js['clips'].items():
    D = c['duration']; over = 0
    for k, K in c['rotations'].items():
        need(k in J, f'{n}: unknown joint {k}'); a = np.array(K); need((np.diff(a[:, 0]) > 0).all() and a[0, 0] == 0 and abs(a[-1, 0] - D) < 1e-3, f'{n}/{k}: key times'); L = np.array([J[k]['limits'][x] for x in 'xyz']); over = max(over, float((L[:, 0] - a[:, 1:]).max()), float((a[:, 1:] - L[:, 1]).max()))
    need(over < .21, f'{n}: {over:.2f} degrees past a limit'); v = c.get('speed_studs_per_second', 0); low = (9, ''); slide = 0; lift = 0; T = np.arange(0, D + 1e-6, 1 / 60)
    F = [fk(c, t) for t in T]
    for i, o in enumerate(F):
        if i % 2 == 0:
            for k in ms:
                y = posed(o, k)[:, 1].min()
                if y < low[0]: low = (round(float(y), 3), k, round(float(T[i]), 2))
    need(low[0] > -.05, f'{n}: {low} below ground')
    for f, spans in c['planted_feet'].items():               # the toe end of the sole must stay where it was put, in world space
        P = ms[f]['v']; patch = P[(P[:, 1] < .08) & (P[:, 2] < P[:, 2].min() + .6)] - ms[f]['origin']; toe = patch.mean(0)      # contact is the lowest point of the patch: a lifting heel rolls over the tip
        for a, b in spans:
            I = [i for i, t in enumerate(T) if a + 1 / 30 <= t <= b - 1 / 30]; q = np.array([F[i][f][0] @ toe + F[i][f][1] + (0, 0, -v * T[i]) for i in I]); slide = max(slide, float(np.ptp(q[:, [0, 2]], axis=0).max())); lift = max(lift, max(abs(float((patch @ F[i][f][0].T + F[i][f][1])[:, 1].min())) for i in I))
    need(slide < .08, f'{n}: planted foot slides {slide:.3f}'); need(lift < .05, f'{n}: planted toe leaves the ground by {lift:.3f}')
    E = [np.concatenate([posed(o, k) for k in ms]) for o in F[::3]]; box = np.min([e.min(0) for e in E], 0), np.max([e.max(0) for e in E], 0)
    if n == 'walk': need(max(-box[0][0], box[1][0]) < CL['entrance_width'] / 2 - .2, f'walk: swings {max(-box[0][0], box[1][0]):.2f} studs to one side, a 12-wide gate leaves 6'); need(max(box[1][1], hi[1]) < CL['entrance_height'] - .3, 'walk: too tall for its entrance')
    far = max(float(np.linalg.norm(e[:, [0, 2]], axis=1).max()) for e in E); need(far < CL['open_radius'] and box[1][1] < CL['ceiling_height'], f'{n}: reaches {far:.2f} out and {box[1][1]:.2f} up, more than the clearance in the JSON')
    ends = max(float(np.abs(posed(F[0], k) - posed(F[-1], k)).max()) for k in ms)
    if c['loop']: need(ends < .03, f'{n}: loop does not close, {ends:.3f}')
    if n in ('slam', 'sweep', 'stagger'): need(ends < .03, f'{n}: does not return to its start pose, {ends:.3f}')
    if n in ('idle', 'slam', 'sweep', 'stagger', 'death'):
        if stand is None: stand = F[0]
        d = max(float(np.abs(posed(F[0], k) - posed(stand, k)).max()) for k in ms); need(d < .12, f'{n}: starts {d:.3f} studs away from the standing pose')
    ex = ''
    if n == 'slam': P = posed(fk(c, next(e['time'] for e in c['events'] if e['name'] == 'impact')), 'Hammer'); need(-.03 < P[:, 1].min() < .06, 'mallet does not touch the ground on impact'); ex = f"  impact at {c['impact_point']}, wind-up {c['events'][1]['time']} s"
    if n == 'stagger':
        for k in ('Glow_Weak_Furnace', 'Glow_Weak_Boiler'):
            for t in np.arange(*c['weak_spots_exposed'], .1):    # plates swung clear of the line of sight
                o = fk(c, t); w = js['weak_spots'][k]; R, p = o[w['joint']]; q = R @ (np.array(w['centre']) - J[w['joint']]['position']) + p; nn = R @ np.array(w['faces'], float)
                for a in w['covered_by']: X = posed(o, a) - q; X = X[(X @ nn) > .05]; rad = np.linalg.norm(X - np.outer(X @ nn, nn), axis=1); need(len(rad) == 0 or rad.min() > .55, f'{a} still covers {k} at {t:.1f} s ({rad.min():.2f})')
        ex = f"  weak spots open {c['weak_spots_exposed'][0]}-{c['weak_spots_exposed'][1]} s"
    print(f'{n:8s} {D:4.1f} s  keys {sum(len(K) for K in c["rotations"].values()):5d}  worst foot slide {slide:.3f}  planted toe off ground {lift:.3f}  lowest point {low}  ends match {ends:.3f}{ex}  sweeps x {box[0][0]:.1f}..{box[1][0]:.1f}  reach {far:.1f}  top {box[1][1]:.1f}  z {box[0][2]:.1f}..{box[1][2]:.1f}')
print(f"{js['name']}: W {s[0]:.2f} H {s[1]:.2f} D {s[2]:.2f}  body width {js['parts']['Torso']['size'][0]}  tris {tot}  largest mesh {max(tris, key=tris.get)} {max(tris.values())}  meshes {len(ms)}  joints {len(J)}  weak spot cover {cover}")
print('ALL OK' if not fails else f'{len(fails)} FAILURES'); sys.exit(bool(fails))
