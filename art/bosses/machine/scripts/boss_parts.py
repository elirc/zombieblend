"""The Grand Cacophony: a fairground organ that got up and walked. All parts are modelled in place (rest pose)."""
from boss_paint import *

def pelvis(A):
    g = Geo(A, 'Pelvis')
    drum(g, -2.2, 2.2, HIP, .34, 'steel', 10, .04); [g.lathe([(0, .46), (.10, .46), (.16, .38), (.20, 0)], 'brass', 8, T(s * 2.18, 0, HIP[2]) @ (AX if s > 0 else Rz(90)), tags=['', 'e', '']) for s in (-1, 1)]
    g.loft(prism([(4.12, .42, -.55, .55), (4.36, .66, -.88, .88), (5.02, .70, -.98, .98), (5.16, .62, -.90, .90)], .16), 'iron', etags=['', '', 'e'], grain='z')
    g.lathe([(5.10, 1.05), (5.20, 1.32), (5.36, 1.32), (5.42, 1.20)], 'steel', 12, UPF, tags=['', 'e', ''], grain='y')
    g.lathe([(5.36, 1.12), (5.46, 1.34), (5.56, 1.10), (5.66, 1.34), (5.76, 1.10), (5.86, 1.0)], 'leather', 12, UPF, tags=['', 'e', 'e', '', ''], grain='y', smooth=20)      # leather bellows waist
    g.box((0, .98, 4.68), (1.12, .10, .84), 'teal', .03); g.extrude(star(5, .40, .17), .12, 'brass', .03, M=T(0, 1.06, 4.68) @ facing((0, 1, 0)))                               # buckle
    turned(g, (0, -1.10, 4.95), (0, -1.10, 4.05), [(0, .10), (.12, .34), (.75, .44), (.9, .40), (1, .22)], 'iron', 9, ['e', '', '', 'e'], (0, -1, 0)); g.box((0, -1.0, 4.96), (.30, .30, .16), 'steel', .03)
    return g

def torso(A):
    g = Geo(A, 'Torso')
    R = [(5.60, 1.98, -1.35, 1.52), (6.05, 2.20, -1.48, 1.74), (7.6, 2.46, -1.60, 1.86), (9.2, 2.56, -1.60, 1.86), (BZ1, 2.44, -1.52, 1.78)]
    g.loft(prism(R, .26), 'red', grain='z', decal={'+y': 'face', '+x': 'side', '-x': 'side'}, smooth=25)
    def band(z0, z1, o, mat, k=0):
        r = R[k]; g.loft(prism([(z, r[1] + d, r[2] - d, r[3] + d) for z, d in ((z0, o * .5), (z0 + .05, o), (z1 - .05, o), (z1, o * .5))], .30), mat, etags=['e', '', 'e'], grain='x')
    band(5.52, 5.76, .16, 'brass'); band(9.86, 10.06, .22, 'brass', 4); band(10.02, 10.22, .36, 'cream', 4)
    # scalloped valance under the cabinet
    n = 6; w = 3.8 / n
    for i in range(n): y, d = 1.62, 1; a = -1.9 + i * w; g.extrude([(a, 5.60), (a + w, 5.60), (a + w, 5.36), (a + w * .74, 5.16), (a + w * .26, 5.16), (a, 5.36)], .07, 'red' if i % 2 else 'cream', M=T(0, y, 0) @ facing((0, d, 0)) @ S(1, -d, 1))
    # pediment: marquee arch over the brow, inner panel, star
    ped = [(-2.72, 10.16), (2.72, 10.16), (2.72, 10.40), (2.30, 10.52), (1.72, 10.60), (1.20, 10.88), (.62, 11.10), (0, 11.18), (-.62, 11.10), (-1.20, 10.88), (-1.72, 10.60), (-2.30, 10.52), (-2.72, 10.40)]
    g.extrude(ped, .46, 'red', .06, M=fr(0, 1.58, 0)); g.extrude([(x * .84, 10.24 + (z - 10.16) * .70) for x, z in ped], .10, 'teal', M=fr(0, 1.84, 0)); g.extrude([(a, b + 10.58) for a, b in star(5, .34, .15)], .12, 'brass', M=fr(0, 1.92, 0))
    for s in (-1, 1):
        # eyes: brass bezels, dark pupils, heavy slanted brows
        g.lathe([(0, .58), (.14, .58), (.24, .51), (.24, .42), (.06, .40)], 'brass', 12, T(s * 1.0, 1.80, 9.16), tags=['', 'e', 'e', 'dark']); g.lathe([(0, .15), (.12, .13), (.17, 0)], 'dark', 6, T(s * .93, 2.02, 9.06))
        g.extrude([(s * a, b) for a, b in ((.14, 9.26), (.18, 8.98), (.55, 9.08), (1.16, 9.34), (1.82, 9.60), (2.10, 9.94), (1.36, 9.88), (.66, 9.62))], .52, 'iron', .07, M=fr(0, 2.04, 0))
        for q in ((.44, 9.30), (1.62, 9.72)): rivet(g, (s * q[0], 2.29, q[1]), (0, 1, 0), .07)
        # moustache: carved scroll gone to brass
        mo = [(.02, 8.92), (.36, 8.98), (.80, 8.86), (1.22, 8.70), (1.58, 8.70), (1.78, 8.88), (1.66, 9.02), (1.64, 9.18), (1.90, 9.16), (2.06, 8.92), (2.00, 8.66), (1.74, 8.46), (1.28, 8.40), (.74, 8.50), (.30, 8.66), (.02, 8.70)]
        g.extrude([(s * a, b) for a, b in mo], .34, 'brass', .05, M=fr(0, 2.10, 0)); g.box((s * 1.70, 1.96, 8.20), (.22, .30, .96), 'cream')
    g.lathe([(0, .20), (.08, .29), (.22, .33), (.36, .28), (.45, .14), (.47, 0)], 'red', 10, T(0, 2.10, 8.98), tags=['brass', '', '', '', ''])
    n = 9; w = 3.12 / n                                                  # upper teeth: organ keys
    for i in range(n):
        x = -1.56 + w * (i + .5); y = 2.10 - .05 * x * x; L = (.44, .26, .52, .38, .56, 0, .30, .54, .24)[i]; L and g.box((x, y, 8.62 - L / 2), (w - (.03, .06, .03, .05, .03, 0, .09, .03, .05)[i], .24, L), 'ivory', .04, M=T(0, 0, 0) @ T(x, 0, 8.62) @ Ry((2, -3, 0, 3, -1, 0, -5, 1, 4)[i]) @ T(-x, 0, -8.62))
    # furnace mouth: brass ring, grate bars, door hinges
    g.ring(.92, ngon(6, .14), 'brass', 14, M=T(0, FURN[1] + .04, FURN[2]) @ Rz(-90), smooth=40)
    [g.box((x, 2.02, FURN[2]), (.07, .07, 2 * math.sqrt(max(.78 ** 2 - x * x, 0))), 'iron') for x in (-.38, 0, .38)]; [g.box((s * .94, 1.98, FURN[2]), (.16, .24, .90), 'iron', .03) for s in (-1, 1)]
    # gauge on its right (+X), whistle on its left (-X)
    g.lathe([(0, .36), (.12, .36), (.16, .30), (.16, 0)], 'brass', 10, T(1.72, 1.74, 7.02), tags=['', 'e', 'cream']); g.extrude(ngon(12, .285), .02, 'cream', M=T(1.72, 1.915, 7.02) @ facing((0, 1, 0)), decal={'+x': 'gauge'})
    turned(g, (-1.74, 1.96, 6.62), (-1.74, 1.96, 7.40), [(0, .07), (.30, .07), (.34, .16), (.86, .16), (.94, .10), (1, 0)], 'brass', 8, ['', 'e', '', 'e', '']); g.box((-1.74, 1.84, 6.80), (.16, .26, .12), 'iron')
    for s in (-1, 1):                                                    # shoulder housings and valve seats
        g.lathe([(2.30, 1.02), (2.62, 1.02), (2.74, .90), (2.80, .60), (3.2, .52)], 'iron', 12, T(0, 0, SHOULDER[2]) @ (AX if s > 0 else Rz(90)), tags=['', 'e', '', ''])
        for i in (0, 1, 2, 3): a = math.radians(-20 + 73 * i); rivet(g, (s * 2.68, .92 * math.cos(a), SHOULDER[2] + .92 * math.sin(a)), (s, .3 * math.cos(a), .3 * math.sin(a)), .06)
        g.box((s * 3.04, 0, 9.505), (.86, .44, .05), 'brass')      # bracket that carries the valve over the arm drum, under the canopy
    # boiler on the back with two hoops, feed pipes, hinge block for the shield
    V = T(0, -1.62, 0) @ Rx(90)
    g.lathe([(5.95, .70), (6.20, 1.02), (8.90, 1.02), (9.20, .66)], 'iron', 12, V, tags=['', '', ''], grain='y')
    for z in (6.42, 8.72): g.lathe([(z - .09, 1.03), (z - .05, 1.12), (z + .05, 1.12), (z + .09, 1.03)], 'brass', 12, V, tags=['e', '', 'e'], grain='y')
    g.box((0, -2.30, 9.06), (1.4, .50, .16), 'steel', .04)
    for s in (-1, 1): g.sweep([(s * 1.60, -1.50, 9.5), (s * 1.62, -2.0, 9.2), (s * 1.62, -2.02, 7.2), (s * 1.50, -1.95, 6.5), (s * .92, -1.90, 6.2)], ngon(6, .15), 'brass', smooth=60)
    return g

def crown(A):
    g = Geo(A, 'Crown')
    g.loft(prism([(9.98, 2.10, -1.30, .95), (10.30, 2.10, -1.30, .95), (10.46, 1.92, -1.15, .80)], .2), 'wood', etags=['', 'e'], grain='x')
    base = np.array((0, .30, 10.40)); L = {0: 2.62, 1: 2.02, 2: 2.46, 3: 1.86, 4: 2.24}; R = {0: .29, 1: .235, 2: .265, 3: .225, 4: .245}
    for i in range(-4, 5):
        k = abs(i); a = math.radians(7.6 * i); d = np.array((math.sin(a), 0, math.cos(a))); p = base + np.array((.40 * i, 0, -.10)); r = R[k]
        turned(g, p, p + d * L[k], [(0, r * .42), (.20, r * .95), (.215, r), (.93, r), (.94, r * 1.22), (1, r * 1.22), (1, r * .9), (.95, r * .8)], 'steel' if k % 2 else 'brass', 10, ['', 'e', '', 'brass', 'brass', 'e', 'dark'])
        m = p + d * L[k] * .30; F, _ = along(m, m + d); g.box((0, .15, r - .015), (r * 1.1, .30, .07), 'dark', M=F); g.extrude([(.30, r - .05), (.30, r + .10), (.36, r + .10), (.46, r - .05)], r * 1.3, 'brass', M=F)
    for x, h in ((-1.35, 1.35), (-.45, 1.75), (.45, 1.75), (1.35, 1.35)): g.box((x, -.72, 10.40 + h / 2), (.42, .42, h), 'wood'); g.box((x, -.72, 10.44 + h), (.50, .50, .12), 'red', .04)     # wooden back row
    for s in (-1, 1):                                                    # flared horns sweep out and up
        P = [(s * 1.75, -.50, 10.20), (s * 2.10, -.58, 10.62), (s * 2.42, -.62, 11.00), (s * 2.72, -.62, 11.46), (s * 2.92, -.60, 11.98), (s * 3.04, -.56, 12.44), (s * 3.10, -.54, 12.68)]
        g.sweep(P, ngon(9, 1), 'brass', scale=[.17, .19, .22, .26, .31, .42, .62], ref=(0, 1, 0), smooth=60); d = np.array(P[6]) - np.array(P[5]); d /= np.linalg.norm(d); turned(g, np.array(P[6]) - d * .05, np.array(P[6]) + d * .02, [(0, .50), (1, .50)], 'dark', 9)
        turned(g, (s * 2.18, -.59, 10.71), (s * 2.32, -.61, 10.88), [(0, .26), (.25, .30), (.75, .30), (1, .26)], 'steel', 9, ['e', '', 'e'])
    return g

def jaw(A):
    g = Geo(A, 'Jaw'); n = 9; w = 3.02 / n
    def ring(z, k, o): return [(x * k, 2.40 + o - .07 * x * x, z) for x in (-1.72, -1.15, -.55, 0, .55, 1.15, 1.72)] + [(1.72 * k, 1.90, z), (-1.72 * k, 1.90, z)]
    g.loft([ring(7.42, .94, -.10), ring(7.50, 1, 0), ring(7.92, 1, 0), ring(7.98, .97, -.05)], 'cream', etags=['e', '', 'e'], grain='x', smooth=40)
    for i in range(n): x = -1.51 + w * (i + .5); L = (.28, .36, .18, .34, .10, .40, .30, .16, .34)[i]; g.box((x, 2.20 - .06 * x * x, 7.92 + L / 2), (w - .03, .22, L + .04), 'ivory', .03)
    g.extrude([(-.36, 7.62), (.36, 7.62), (.22, 7.44), (0, 7.36), (-.22, 7.44)], .20, 'brass', .04, M=fr(0, 2.34, 0))       # goatee
    for s in (-1, 1): g.box((s * 1.42, 1.80, 7.70), (.30, .60, .24), 'iron', .04); drum(g, s * 1.42 - .17, s * 1.42 + .17, (0, 1.55, 7.85), .20, 'iron', 8, .03)
    return g

def door(A, s):
    """half of the round furnace door, hinged on its outer edge"""
    g = Geo(A, 'Door'); c = FURN; r = .80; n = 9; p = [(.012, -r)] + [(r * math.sin(math.radians(180 * i / n)), -r * math.cos(math.radians(180 * i / n))) for i in range(1, n)] + [(.012, r)]
    g.extrude([(s * a, b + c[2]) for a, b in p], .14, 'iron', .03, M=fr(0, 2.17, 0), decal={'+x': 'doorR' if s > 0 else 'doorL'})
    for z in (-.32, .32): g.box((s * .80, 2.17, c[2] + z), (.24, .20, .16), 'steel', .03)
    g.sweep([(s * .16, 2.22, c[2] - .30), (s * .16, 2.36, c[2] - .22), (s * .16, 2.36, c[2] + .22), (s * .16, 2.22, c[2] + .30)], ngon(6, .05), 'brass', ref=(1, 0, 0))
    return g
def back_plate(A):
    """curved riveted shield over the boiler's fire port"""
    g = Geo(A, 'Armour_Back'); R0, R1 = 1.24, 1.38; N = 6; ang = [math.radians(-58 + 116 * i / N) for i in range(N + 1)]; cy = -1.72
    sec = [(R1 * math.sin(a), cy - R1 * math.cos(a)) for a in ang] + [(R0 * math.sin(a), cy - R0 * math.cos(a)) for a in ang][::-1]; m = N + 1
    g.loft([[(x * k, y, z) for x, y in sec] for z, k in ((6.66, .55), (6.80, .86), (7.1, 1.0), (8.5, 1.0), (8.84, .80))], 'iron', grain='x', decal={'-y': 'shield'}, ftag=lambda k, i: 'steel' if i in (m - 1, 2 * m - 1) else ('iron' if i >= m else None), smooth=40)
    for i in (0, 2, 4, 6):
        for z in (7.15, 8.45): a = ang[i] * .97; rivet(g, (R1 * math.sin(a), cy - R1 * math.cos(a), z), (math.sin(a), -math.cos(a), 0), .075)
    g.cyl(-.62, .62, .11, 'steel', 8, .02, M=T(0, -2.36, 8.95) @ AX); [g.box((x, -2.70, 8.84), (.24, .72, .14), 'steel', .03) for x in (-.42, .42)]
    return g
def pauldron(A, s):
    """striped tent canopy over the shoulder valve"""
    g = Geo(A, 'Armour_Shoulder'); n = 12; M = T(s * 3.78, 0, 9.40) @ Ry(s * 17); cs = [(math.cos(2 * math.pi * (i + .5) / n), math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)]
    inner = [[(r * .90 * c, r * .90 * q, z) for c, q in cs] for r, z in ((.56, .34), (1.12, -.04), (1.36, -.58))]
    outer = [[(r * c, r * q, z - (.14 if (j == 0 and i % 2) else 0)) for i, (c, q) in enumerate(cs)] for j, (r, z) in enumerate(((1.36, -.62), (1.42, -.30), (1.26, .06), (.82, .44), (.34, .72), (.20, .86)))]
    g.loft(inner + outer, 'iron', M=M, grain='z', ftag=lambda k, i: None if k < 3 else ('brass' if k == 3 else ('red' if i % 2 else 'cream')), smooth=30)
    g.lathe([(.80, .24), (.86, .26), (.92, .14), (1.02, .19), (1.20, 0)], 'brass', 8, M @ UPF, tags=['e', '', '', ''], grain='y'); [g.box((s * 4.10, d * .98, 9.02), (.22, .30, .60), 'steel') for d in (-1, 1)]
    return g

def arm_upper(A, s):
    g = Geo(A, 'UpperArm'); S0, E = np.array(mir(SHOULDER, s)), np.array(mir(ELBOW, s)); x0, x1 = sorted((s * 2.92, s * 4.0)); drum(g, x0, x1, SHOULDER, .72, 'iron', 14, .09, cap=s); q = lambda t: S0 + (E - S0) * t
    turned(g, q(.18), q(.74), [(0, .60), (.10, .70), (.80, .70), (.86, .78), (1, .78)], 'red', 12, ['e', '', 'brass', 'brass']); turned(g, q(.70), q(1.0), [(0, .46), (1, .46)], 'steel', 10)
    for y in (-1, 1): o = np.array((0, y * .74, 0)); rod(g, q(.24) + o, q(.60) + o, .17, 'iron', 7, ch=.03); rod(g, q(.56) + o, q(.98) + o * .62, .09, 'steel', 6)      # recoil pistons
    drum(g, E[0] - .40, E[0] + .40, E, .50, 'iron', 12, .06); return g
def forearm(A, s):
    g = Geo(A, 'Forearm'); E, W = np.array(mir(ELBOW, s)), np.array(mir(WRIST, s)); v = W - E; q = lambda t: E + v * t
    for d in (-1, 1): g.box((0, 0, 0), (.18, .80, .96), 'steel', .05, M=T(E[0] + d * .52, *(E[1:] + v[1:] / np.linalg.norm(v) * .14)))     # clevis cheeks
    [g.lathe([(0, .30), (.06, .26), (.09, 0)], 'brass', 8, T(E[0] + d * .60, E[1], E[2]) @ (AX if d > 0 else Rz(90)), tags=['e', '']) for d in (-1, 1)]
    if s > 0:
        turned(g, q(.22), q(.98), [(0, .54), (.05, .70), (.18, .72), (.22, .62), (.80, .52), (.84, .62), (.96, .62), (1, .48)], 'wood', 12, ['brass', 'brass', 'brass', '', 'iron', 'iron', 'e'])
        for y in (-1, 1): rod(g, q(.16) + np.array((0, .68 * y, 0)), q(.80) + np.array((0, .55 * y, 0)), .11, 'steel', 6)
        turned(g, q(.46), q(.56), [(0, .58), (.2, .65), (.8, .65), (1, .58)], 'brass', 12, ['e', '', 'e'])
    else:
        turned(g, q(.22), q(.98), [(0, .52), (.06, .68), (.20, .68), (.26, .58), (.44, .66), (.86, .78), (.94, .78), (1, .60)], 'teal', 12, ['brass', 'brass', 'brass', '', '', 'brass', 'e'])
        g.sweep([tuple(q(.16) + (-.24, .46, 0)), tuple(q(.32) + (-.40, .72, 0)), tuple(q(.62) + (-.30, .84, 0)), tuple(q(.90) + (-.10, .66, 0))], ngon(6, .11), 'brass', smooth=60)
    drum(g, W[0] - .28, W[0] + .28, W, .36, 'iron', 10, .04); return g
def hammer(A):
    """striker mallet, head axis fore-and-aft"""
    g = Geo(A, 'Hammer'); c = np.array((WRIST[0], WRIST[1], 2.86)); r = 1.12
    for d in (-1, 1): g.box((WRIST[0] + d * .38, WRIST[1], 3.74), (.18, .62, .92), 'steel', .04)
    g.lathe([(-1.80, .94), (-1.72, r * .93), (-1.42, r * .95), (-1.34, r), (-1.06, r), (-1.0, r * .92), (1.0, r * .92), (1.06, r), (1.34, r), (1.42, r * .95), (1.72, r * .93), (1.80, .94)], 'wood', 14, T(*c), tags=['e', 'red', 'e', 'brass', 'e', '', 'e', 'brass', 'e', 'red', 'e'])
    for d, f in ((1, '+y'), (-1, '-y')): g.lathe([(-.03, .90 if d > 0 else .88), (.03, .88 if d > 0 else .90)], 'wood', 14, T(c[0], c[1] + d * 1.805, c[2]), decal={f: 'mallet'})
    g.box((c[0], c[1], c[2] + 1.02), (1.10, 1.0, .36), 'iron', .06); [g.box((c[0], c[1] + d * .52, c[2]), (2.22, .24, .36), 'iron', .04) for d in (-1, 1)]
    return g
def claw(A):
    g = Geo(A, 'Claw'); W = np.array(mir(WRIST, -1)); c = np.array((W[0], .10, 3.35))
    for d in (-1, 1): g.box((W[0] + d * .38, W[1], 3.78), (.18, .62, .72), 'steel', .04)
    turned(g, c + (0, 0, .22), c - (0, 0, .42), [(0, .50), (.14, .72), (.62, .80), (.80, .74), (1, .40)], 'iron', 12, ['e', '', 'e', 'brass'])
    for f in ('ClawFingerA', 'ClawFingerB', 'ClawThumb'): p = RIG[f][1]; [g.box((p[0] + d * .25, p[1], p[2] + .04), (.12, .36, .46), 'steel', .03) for d in (-1, 1)]
    return g
def finger(A, name):
    g = Geo(A, name); p = np.array(RIG[name][1]); d = -1 if name == 'ClawThumb' else 1; k = 1.08
    prof = [(-.12, .14), (.10, .20), (.34, .06), (.60, -.34), (.68, -.80), (.54, -1.22), (.22, -1.62), (.16, -1.28), (.30, -.88), (.28, -.50), (.10, -.24), (-.14, -.14)]
    g.extrude([(p[1] + d * a * k, p[2] + b * k) for a, b in prof], .32, 'steel', .05, x=p[0], wf=lambda y, z: 1.0 if z > p[2] - .7 else .72); drum(g, p[0] - .20, p[0] + .20, p, .19, 'brass', 8, .03); return g

def thigh(A, s):
    g = Geo(A, 'Thigh'); H, K = np.array(mir(HIP, s)), np.array(mir(KNEE, s)); x0, x1 = sorted((s * .84, s * 2.12)); drum(g, x0, x1, HIP, .70, 'iron', 14, .07); v = K - H; R = []
    for t, hw, hd in ((.10, .54, .58), (.26, .70, .82), (.62, .63, .74), (.88, .50, .52)): c = H + v * t; R.append([(c[0] + a, c[1] + b, c[2]) for a, b in rrect(2 * hw, 2 * hd, .16)])
    g.loft(R, 'red', etags=['e', '', 'e'], grain='z', smooth=25); c = H + v * .70
    g.loft([[(c[0] + a, c[1] + b, z) for a, b in rrect(1.38 - o, 1.58 - o, .20)] for z, o in ((c[2] - .13, .08), (c[2] - .08, 0), (c[2] + .08, 0), (c[2] + .13, .08))], 'brass', etags=['e', '', 'e'], grain='x')
    drum(g, K[0] - .36, K[0] + .36, K, .58, 'iron', 12, .06); return g
def shin(A, s):
    g = Geo(A, 'Shin'); K, N = np.array(mir(KNEE, s)), np.array(mir(ANKLE, s)); q = lambda t: K + (N - K) * t
    for d in (-1, 1): drum(g, K[0] + d * .50 - .12, K[0] + d * .50 + .12, K, .56, 'steel', 10, .03, cap=d); g.box((K[0] + d * .50, K[1] - .04, K[2] - .44), (.22, .84, .74), 'steel', .04)
    turned(g, q(.26), q(.98), [(0, .54), (.08, .64), (.20, .62), (.40, .68), (.78, .90), (.84, .96), (.96, .96), (1, .82)], 'iron', 12, ['e', '', '', '', 'brass', 'brass', 'e'])
    R = []                                                               # striped shin guard, rounded like a drum
    for t, r in ((-.10, .36), (.08, .66), (.55, .72), (.84, .60)): c = q(t); R.append([(c[0] + r * 1.05 * math.sin(a), c[1] + .16 + .72 * math.cos(a) * (r / .66) ** .3, c[2]) for a in [math.radians(x) for x in (-75, -45, -15, 15, 45, 75)]] + [(c[0] + r * .8, c[1] + .08, c[2]), (c[0] - r * .8, c[1] + .08, c[2])])
    g.loft(R, 'cream', grain='z', ftag=lambda k, i: ('red' if i % 2 else 'cream') if i < 5 else 'iron', smooth=30); drum(g, N[0] - .42, N[0] + .42, N, .40, 'iron', 10, .05); return g
def foot(A, s):
    """iron clown shoe"""
    g = Geo(A, 'Foot'); x = s * ANKLE[0]; y0 = ANKLE[1]; out = [(-.42, -1.05), (.42, -1.05), (.74, -.70), (.70, .20), (.92, .90), (.98, 1.45), (.72, 1.98), (.26, 2.20)]; out += [(-.26, 2.20), (-.72, 1.98), (-.98, 1.45), (-.92, .90), (-.70, .20), (-.74, -.70)]
    def ring(z, k, ky=1.0, drop=0.0): return [(x + a * k, y0 + (b * k if b < .3 else .3 * k + (b - .3) * k * ky), z - max(b - .2, 0) * drop) for a, b in out]
    g.loft([ring(0, .95), ring(.07, 1.02), ring(.26, 1.02), ring(.30, .96)], 'iron', etags=['', '', 'e'], grain='y'); g.loft([ring(.28, .94), ring(.66, .93, .98), ring(1.02, .78, .90, .10), ring(1.22, .52, .74, .30)], 'red', etags=['', '', 'e'], grain='y', smooth=50)
    P = lambda z, k, y_: [(x + a * k, y0 + 1.22 + b * k * y_, z) for a, b in ((-1.0, 0), (-.94, .42), (-.66, .84), (-.24, 1.06), (.24, 1.06), (.66, .84), (.94, .42), (1.0, 0))]
    g.loft([P(.22, .98, 1.0), P(.60, .99, 1.0), P(.90, .82, .92), P(1.02, .46, .70)], 'brass', etags=['', '', 'e'], grain='x', smooth=50, decal={'+y': 'toe'})
    for d in (-1, 1): g.box((x + d * .56, y0, 1.0), (.20, .84, .86), 'steel', .05)
    for y, z in ((.62, 1.10), (.92, 1.02)): g.box((x, y0 + y, z), (.86, .14, .12), 'cream', .03)
    return g

def glows(A):
    out = {n: Geo(A, n) for n in GLOW}; e, m, b, f, k = (out[n] for n in ('Glow_Eyes', 'Glow_Mouth', 'Glow_Bulbs', 'Glow_Weak_Furnace', 'Glow_Weak_Boiler'))
    for s in (-1, 1): e.lathe([(0, .46), (.10, .45), (.20, .30), (.23, 0)], 'lamp', 12, T(s * 1.0, 1.84, 9.16), decal={'+y': 'eye'})
    m.box((0, 1.90, 8.22), (3.16, .06, .98), 'glow', grain='x')
    for x, z in ((-2.55, 10.30), (-2.1, 10.46), (-1.62, 10.56), (-1.18, 10.80), (-.62, 11.0), (0, 11.08), (.62, 11.0), (1.18, 10.80), (1.62, 10.56), (2.1, 10.46), (2.55, 10.30)): b.lathe([(0, .075), (.06, .10), (.15, .07), (.18, 0)], 'lamp', 6, T(x, 1.80, z))
    f.lathe([(0, .80), (.06, .78), (.13, .55), (.16, 0)], 'glow', 14, T(0, 1.82, FURN[2])); k.lathe([(0, .72), (.10, .70), (.24, .46), (.30, 0)], 'glow', 14, T(0, -2.50, 7.75) @ Rz(180))
    for n, s in (('R', 1), ('L', -1)): out['Glow_Weak_Valve' + n].lathe([(9.52, .19), (9.58, .29), (9.66, .29), (9.73, .15), (9.75, 0)], 'glow', 9, T(s * 3.20, 0, 0) @ UPF, grain='y')
    return out

def build():
    A = atlas(); P = {'Pelvis': pelvis(A), 'Torso': torso(A), 'Crown': crown(A), 'Jaw': jaw(A), 'Armour_Back': back_plate(A), 'Hammer': hammer(A), 'Claw': claw(A)}
    for n, s in (('R', 1), ('L', -1)): P.update({'Armour_Door' + n: door(A, s), 'Armour_Shoulder' + n: pauldron(A, s), 'UpperArm' + n: arm_upper(A, s), 'Forearm' + n: forearm(A, s), 'Thigh' + n: thigh(A, s), 'Shin' + n: shin(A, s), 'Foot' + n: foot(A, s)})
    for f in ('ClawFingerA', 'ClawFingerB', 'ClawThumb'): P[f] = finger(A, f)
    P.update(glows(A)); assert set(P) == set(RIG) | set(GLOW), set(P) ^ (set(RIG) | set(GLOW)); return A, P
