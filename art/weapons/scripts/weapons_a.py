"""Weapon definitions part A: ticket_puncher, midway_carbine, rattler_smg, ringmaster_12."""
import math
import numpy as np
from mm_geo import *
from mm_tex import *
from mm_tex import _poly_mask, _shade

AX = Rz(-90)                       # lathe axis Y -> +X
UP = Rx(90)                        # lathe axis Y -> +Z
DOWN = Rx(-90)
GUNMETAL, WORN = '4d545f', 'a3aab3'

def both(fn):
    for s in (-1, 1): fn(s)

def common(gun='4d545f', frame='3a3e46'):
    return [('steel', steel(gun, 24, rust=.34), 34, edge('c3cad2', gun, 0.55)),
            ('frame', steel(frame, 14, band=0.12, rust=.22), 26, edge('9aa1ab', frame, 0.5))]
def tail():
    return [('brass', brass(), 20, edge('f0d898', 'a67f38', 0.6)),
            ('bright', steel('8b9199', 18, worn='d5dade'), 14, edge('e2e6ea', '8b9199', 0.7)),
            ('dark', flat('0d0e11', 0.2), 6, None)]

def trigger_guard(g, pts, mat='frame', w=0.10, th=0.045, **kw):
    g.sweep([(0, y, z) for y, z in pts], [(-w/2, -th/2), (w/2, -th/2), (w/2, th/2), (-w/2, th/2)], mat, smooth=60, **kw)
def trigger(g, y, z, s=1.0, mat='brass', w=0.07):
    g.extrude([(y-.035*s, z), (y+.04*s, z), (y+.015*s, z-.09*s), (y+.05*s, z-.19*s), (y+.01*s, z-.20*s), (y-.035*s, z-.10*s)], w, mat, 0.012)
def screw(g, x, y, z, r=0.03, d=0.02, mat='bright', n=6):
    s = 1 if x > 0 else -1
    g.cyl(-0.01, d, r, mat, n, M=T(x, y, z) @ Rz(-90 * s))

# ================================================================= Ticket Puncher
def ticket_cell(r, h, w):
    img = brass('b98d38', amount=0.3, band=0.18, top=1.12, bot=0.8)(r, h, w); a = w / h
    y, x = np.mgrid[0:h, 0:w]; x = (x + .5) / w; y = (y + .5) / h
    ln = lambda d, t: np.clip(1 - np.abs(d) / t, 0, 1)
    box = np.maximum(np.abs(x - .5) * a, np.abs(y - .5) + (a - 1) / 2)
    img = over(img, C('5a3f14'), 0.85 * ln(box - (a / 2 - .15), .06))
    st = _poly_mask(h, w, star_pts(.5, .52, .34, .15, 5, a)); img = over(img, C('17120b'), st)
    for cx in (.24, .76): img = over(img, C('2a1e0d'), _poly_mask(h, w, circ_pts(cx, .5, .10, a, 14)))
    return img
def paper_cell(r, h, w):
    img = paint('d9a24a', 'f0dcae', 0.12, 0.35, scr=4, top=1.1, bot=.85, band=0)(r, h, w); a = w / h
    y = ((np.mgrid[0:h, 0:w][0] + .5) / h * 3) % 1.0; x = (np.mgrid[0:h, 0:w][1] + .5) / w
    img = over(img, C('8e2f22'), ((np.abs(y - .5) < .30) & (np.abs(np.abs(x - .5) - .33) < .035)) * .8)
    for k in range(3): img = over(img, C('8e2f22'), _poly_mask(h, w, star_pts(.5, (k + .53) / 3, .11, .045, 5, a)) * .9)
    img = over(img, C('4b3514'), ((y < .05) & ((x * 7) % 1 < .5)) * .9)
    return img

def ticket_puncher():
    A = Atlas('ticket_puncher', common('565d69', '464b55') + [('grip', paint('8a2a22', '2b1712', 0.10, 0.4, band=0.22), 30, edge('c96a4e', '7a241d', 0.5))] + tail(),
              [('ticket', ticket_cell, 72, 40), ('paper', paper_cell, 28, 64)], seed=11)
    b, a, m = Geo(A, 'Body'), Geo(A, 'Action'), Geo(A, 'Mag')
    # --- slide
    a.extrude([(-.31, .36), (.20, .36), (.20, .66), (-.25, .665), (-.31, .61)], .31, 'steel', .035)
    a.extrude([(.50, .36), (.93, .36), (.965, .40), (.965, .60), (.92, .655), (.50, .66)], .31, 'steel', .035)
    a.box((-.105, .35, .51), (.10, .32, .30), 'steel', .03)
    a.box((.118, .35, .40), (.074, .32, .08), 'steel', .015)
    for i in range(5): a.box((0, -.235 + .058 * i, .50), (.318, .024, .215), 'dark')
    a.extrude([(.545, .44), (.60, .415), (.86, .415), (.915, .44), (.915, .475), (.895, .51), (.915, .545), (.915, .58), (.86, .605), (.60, .605), (.545, .58), (.545, .545), (.565, .51), (.545, .475)],
              .335, 'brass', .008, decal={'+x': 'ticket', '-x': 'ticket'})
    a.box((0, -.215, .675), (.17, .10, .03), 'frame', .008)
    both(lambda s: a.box((s * .055, -.215, .705), (.05, .09, .075), 'frame', .01))
    a.extrude([(.80, .65), (.93, .65), (.925, .725), (.875, .74)], .045, 'frame', .008); a.box((0, .872, .722), (.05, .016, .032), 'brass')
    a.box((0, -.03, .668), (.085, .32, .022), 'frame'); a.box((0, .72, .662), (.085, .16, .022), 'frame'); both(lambda s: a.box((s * .055, -.262, .715), (.022, .012, .026), 'brass'))
    a.box((0, -.312, .575), (.20, .012, .05), 'dark')
    # --- barrel, chamber
    b.tube(.10, 1.02, .078, .048, 'bright', 12, M=T(0, 0, .52))
    b.lathe([(.90, .10), (.985, .10), (.995, .09), (.995, .075)], 'brass', 12, T(0, 0, .52), tags=['', 'e', 'e'])
    b.box((.03, .35, .535), (.17, .305, .19), 'bright', .025)
    b.box((.12, .30, .56), (.012, .09, .05), 'dark')
    # --- frame
    b.extrude([(-.29, .25), (.12, .22), (.55, .22), (.80, .255), (.90, .28), (.90, .365), (-.29, .365)], .26, 'frame', .028)
    b.box((0, .70, .245), (.17, .30, .06), 'frame', .015)
    b.extrude([(-.36, .30), (-.30, .345), (.18, .30), (.17, .20), (.145, 0), (.07, -.405), (-.265, -.405), (-.235, -.16), (-.215, .06), (-.27, .175), (-.36, .235)], .25, 'frame', .04)
    b.extrude([(.115, .185), (-.17, .185), (-.165, .05), (-.215, -.345), (.045, -.345), (.10, -.02)], .345, 'grip', .045, rnd=2)
    for i in range(4): b.box((0, -.095 - .012 * i, -.13 - .058 * i), (.352, .20, .016), 'dark', M=None)
    b.cyl(-.183, .183, .062, 'brass', 12, .012, M=T(0, -.045, .075) @ AX)
    b.extrude(star(5, .045, .020), .375, 'dark', M=T(0, -.045, .075))
    trigger_guard(b, [(.13, -.03), (.36, -.055), (.455, -.02), (.50, .09), (.505, .25)], w=.12, th=.05)
    trigger(b, .285, .235, 1.05)
    # hammer: a brass punch ring
    b.ring(.052, rrect(.075, .036, .01), 'brass', 10, T(0, -.328, .47))
    b.box((0, -.30, .39), (.07, .07, .14), 'frame', .01)
    # controls
    b.box((-.142, .10, .315), (.03, .20, .045), 'bright', .008); b.box((-.150, .19, .315), (.035, .05, .065), 'bright', .01)
    screw(b, -.128, .195, .20, .036, .03, 'brass', 8); both(lambda s: screw(b, s * .128, .43, .30, .028, .012))
    screw(b, .128, .02, .30, .028, .012)
    # lanyard loop with a strip of tickets
    b.ring(.05, ngon(4, .014, 45), 'brass', 8, T(0, -.29, -.36))
    tk = [(0, 0, 0), (.018, .005, -.145), (-.004, -.005, -.285), (.022, -.02, -.415)]
    b.loft([[(-.004 + dx, -.350 + dy, -.385 + dz + .01), (.004 + dx, -.350 + dy, -.385 + dz + .01), (.004 + dx + .01 * k, -.24 + dy, -.385 + dz - .012 * k), (-.004 + dx + .01 * k, -.24 + dy, -.385 + dz - .012 * k)] for k, (dx, dy, dz) in enumerate(tk)],
           'brass', decal={'+x': 'paper', '-x': 'paper'}, grain='z')
    # --- magazine
    m.extrude([(.10, .19), (-.14, .19), (-.215, -.42), (.03, -.42)], .17, 'bright', .02)
    m.extrude([(.095, -.40), (-.285, -.40), (-.30, -.475), (.085, -.475)], .29, 'brass', .025)
    return dict(id='ticket_puncher', name='Ticket Puncher', length=1.4, parts=dict(Body=b, Mag=m, Action=a), bore=.52,
                att=dict(Muzzle=(0, 1.02, .52), Sight=(0, -.40, .750), LeftGrip=(-.02, .06, -.40), Eject=(.16, .35, .56)),
                asym='ejection port opening on +X (right); slide stop and magazine button on -X (left)')

# ================================================================= Midway Carbine
def target_cell(r, h, w):
    img = paint('d8ccac', '6b4a2c', 0.22, 0.4, scr=8, top=1.05, bot=.85, band=0)(r, h, w); red = paint('ab2f25', '6b4a2c', 0.22, 0.4, scr=8, top=1.05, bot=.85, band=0)(r, h, w)
    y, x = np.mgrid[0:h, 0:w]; d = np.hypot((x + .5) / w - .5, (y + .5) / h - .5) * 2
    m = ((d > .80) | ((d > .42) & (d < .62)) | (d < .23)).astype(float); img = img + (red - img) * m[..., None]
    for cx, cy in ((.57, .44), (.36, .63), (.66, .69), (.42, .30)):
        q = np.hypot((x + .5) / w - cx, (y + .5) / h - cy); img = over(img, C('b9a987'), smooth(.075, .055, q)); img = over(img, C('140d08'), smooth(.05, .035, q))
    return img

def chain(g, y, z, n, mat='bright', r=.055, x=0, th=.016, lean=0.0):
    for i in range(n):
        g.ring(r, ngon(4, th, 45), mat, 8, T(x, y + lean * i, z - i * (2 * r - th * 1.2) * 1.18) @ Rz(90 * (i % 2) + 14 * i) , sy=.72, sz=1.25, smooth=60)

def midway_carbine():
    A = Atlas('midway_carbine', common('525963', '464a53') + [
        ('wood', wood('452713', '91602f', 2.2), 44, edge('b07c48', '633d1e', 0.45)),
        ('stripe', stripes('a83227', 'd9ccab', 18, 0.7, under='5a4030', chips=.30, top=1.1, bot=.7), 20, edge('d9ccab', '7a4a35', 0.5))] + tail(),
        [('target', target_cell, 44, 44), ('tin', paint('d9a521', '5d5a55', .34, .3, scr=6), 32, 20)], seed=12)
    b, a, m = Geo(A, 'Body'), Geo(A, 'Action'), Geo(A, 'Mag')
    wid = lambda y, z: float(np.interp(y, [-1.35, -.9, -.4, -.1, .2, .5, 1.0, 1.7], [.86, .98, .92, .84, 1.0, 1.10, 1.06, .86]))
    b.extrude([(-1.295, .15), (-.47, .25), (-.37, .175), (-.16, .165), (.04, .26), (.12, .36), (1.60, .42), (1.665, .39), (1.665, .30), (1.55, .245), (1.0, .175), (.76, .10), (.34, .06),
               (.16, .035), (.075, -.05), (-.02, -.235), (-.11, -.30), (-.22, -.285), (-.265, -.20), (-.27, -.10), (-.36, -.055), (-.52, -.075), (-1.295, -.44)], .31, 'wood', .065, wf=wid, rnd=2)
    # butt plate, bullseye, stripes
    b.extrude([(-1.35, .13), (-1.32, .185), (-1.27, .175), (-1.27, -.455), (-1.32, -.47), (-1.35, -.42)], .275, 'brass', .02)
    b.cyl(-.150, .150, .165, 'wood', 18, M=T(0, -.93, -.075) @ AX, decal={'+y': 'target', '-y': 'target'})
    b.extrude([(1.02, .165), (1.30, .20), (1.30, .425), (1.02, .415)], .35, 'stripe', .06, grain='y', dens=215)
    # receiver
    b.extrude([(-.02, .30), (.10, .27), (.98, .30), (.98, .585), (.90, .625), (.16, .635), (.03, .59), (-.02, .50)], .26, 'steel', .055, rnd=2)
    b.box((.128, .52, .515), (.014, .40, .115), 'dark')
    b.cyl(-.075, .0, .078, 'brass', 10, .02, M=T(0, 0, .46)); b.box((0, .62, .636), (.030, .52, .012), 'dark'); b.box((0, .015, .575), (.12, .06, .05), 'frame', M=None)
    both(lambda s: [screw(b, s * .13, y, .36, .028, .012) for y in (.10, .88)])
    # tin duck on the receiver flats
    duck = [(-.10, .0), (-.06, -.045), (.05, -.045), (.085, .0), (.07, .035), (.10, .055), (.145, .06), (.10, .085), (.085, .115), (.045, .12), (.02, .09), (.02, .045), (-.05, .04), (-.115, .065)]
    b.extrude([(y * 1.35, z * 1.35) for y, z in duck], .012, 'stripe', M=T(-.133, .50, .44), decal={'-x': 'tin'})
    # barrel group
    b.lathe([(.95, .10), (1.62, .092), (1.62, .068), (2.52, .058), (2.52, .075), (2.635, .075), (2.65, .062), (2.65, .038), (2.52, .034), (2.52, 0)], 'steel', 12, T(0, 0, .50), tags=['', '', '', 'e', '', 'e', 'e', 'dark', 'dark'])
    b.lathe([(1.0, .115), (1.04, .125), (1.56, .118), (1.60, .105)], 'wood', 12, T(0, 0, .495), tags=['e', '', 'e'])
    b.cyl(1.62, 2.12, .042, 'frame', 8, M=T(0, 0, .365)); b.box((0, 2.13, .43), (.11, .09, .20), 'frame', .02)
    b.band(1.555, 1.63, .235, .625, .295, .075, 'brass')
    # sights
    b.box((0, 2.40, .565), (.09, .14, .08), 'frame', .015); b.extrude([(2.375, .59), (2.43, .59), (2.415, .73), (2.395, .73)], .028, 'bright')
    both(lambda s: b.extrude([(2.33, .57), (2.47, .57), (2.45, .755), (2.36, .755)], .022, 'frame', .005, x=s * .068))
    b.extrude([(.08, .62), (.32, .62), (.29, .675), (.11, .675)], .15, 'frame', .015)
    both(lambda s: b.extrude([(.12, .66), (.27, .66), (.24, .765), (.15, .765)], .026, 'frame', .005, x=s * .062))
    b.ring(.034, ngon(4, .012, 45), 'bright', 8, T(0, .195, .725) @ Rz(90))
    # trigger, guard, swivel, broken counter chain
    trigger_guard(b, [(.06, -.035), (.12, -.155), (.35, -.165), (.41, -.11), (.42, .08)], w=.11)
    trigger(b, .24, .07, .95)
    b.ring(.05, ngon(4, .015, 45), 'bright', 8, T(0, 1.42, .20) @ Rz(90)); chain(b, 1.42, .115, 3)
    # action: bolt + side handle
    a.box((.105, .50, .515), (.055, .30, .085), 'bright', .012)
    a.box((.155, .60, .515), (.05, .10, .07), 'bright', .015); a.lathe([(0, .026), (.10, .024), (.105, .040), (.155, .046), (.175, .030)], 'brass', 8, T(.165, .60, .515) @ AX, tags=['', 'e', '', 'e'])
    # magazine
    m.extrude([(.44, .16), (.72, .16), (.755, -.235), (.475, -.255)], .185, 'steel', .025)
    m.extrude([(.455, -.235), (.775, -.215), (.78, -.275), (.46, -.30)], .215, 'brass', .02)
    both(lambda s: m.box((s * .092, .60, -.06), (.012, .035, .26), 'frame'))
    return dict(id='midway_carbine', name='Midway Carbine', length=4.0, parts=dict(Body=b, Mag=m, Action=a), bore=.50,
                att=dict(Muzzle=(0, 2.65, .50), Sight=(0, .03, .735), LeftGrip=(0, 1.15, .20), Eject=(.15, .50, .52)),
                asym='bolt handle and ejection port on +X (right); painted tin duck on -X (left)')

# ================================================================= Rattler
def perforated(g, y0, y1, r, n, rows, mat, zc, pit=.045, hole=(.30, .34)):
    """n-sided jacket with a staggered field of six-sided pits. One closed shell."""
    V = [((0, y0, zc)), ((0, y1, zc))]; f = []; ph = .5
    def ringpt(i, y, rr=r): a = 2 * math.pi * (i + ph) / n; return (rr * math.cos(a), y, zc + rr * math.sin(a))
    ys = [y0 + (y1 - y0) * k / rows for k in range(rows + 1)]; R = []
    for y in ys: R.append([len(V) + i for i in range(n)]); V += [ringpt(i, y) for i in range(n)]
    for i in range(n): f.append(((0, R[0][(i+1) % n], R[0][i]), '')); f.append(((1, R[-1][i], R[-1][(i+1) % n]), ''))
    for k in range(rows):
        for i in range(n):
            q = [R[k][i], R[k][(i+1) % n], R[k+1][(i+1) % n], R[k+1][i]]; P = np.array([V[j] for j in q])
            c = P.mean(0); ex = (P[1] - P[0]) * hole[0]; ey = (P[3] - P[0]) * hole[1]; nn = np.array([c[0], 0, c[2] - zc]); nn /= np.linalg.norm(nn)
            hx = [-ex - ey*.55, -ey, ex - ey*.55, ex + ey*.55, ey, -ex + ey*.55]; h0 = len(V); V += [tuple(c + d) for d in hx]; V += [tuple(c + d * .9 - nn * pit) for d in hx]
            for t in ((q[0], q[1], h0+1), (q[0], h0+1, h0), (q[1], h0+2, h0+1), (q[1], q[2], h0+3, h0+2), (q[2], q[3], h0+4), (q[2], h0+4, h0+3), (q[3], h0+5, h0+4), (q[3], q[0], h0, h0+5)): f.append((t, ''))
            for j in range(6): f.append(((h0+j, h0+(j+1) % 6, h0+6+(j+1) % 6, h0+6+j), 'dark'))
            f.append((tuple(h0+6+j for j in range(6)), 'dark'))
    g.shell(V, f, mat, grain='y')

def rattler_smg():
    A = Atlas('rattler_smg', common('525960', '454a4e') + [
        ('skin', diamonds('6c6f38', '25271a', 'b9ad84', 32, under='5b5a50', chips=.26, top=1.15, bot=.62, band=.14), 40, edge('cfc89a', '5d6430', 0.5)),
        ('grip', rubber('3a3b33', speck=.4), 26, None), ('bone', paint('cbbd97', '6d5a3c', .16, .5, band=.10, top=1.1, bot=.62), 22, edge('f6ecc9', 'b7a77e', .6))] + tail(), seed=13)
    b, a, m = Geo(A, 'Body'), Geo(A, 'Action'), Geo(A, 'Mag'); z0 = .42
    # tube receiver, painted like a diamondback
    b.lathe([(-.36, .12), (-.335, .150), (-.30, .150), (-.28, .170), (.92, .170), (.94, .158)], 'skin', 14, T(0, 0, z0), tags=['e', '', 'e', '', 'e'])
    b.lathe([(-.395, .07), (-.385, .085), (-.34, .10)], 'brass', 10, T(0, 0, z0), tags=['e', ''])
    b.lathe([(.88, .183), (.90, .19), (.97, .19), (.99, .175)], 'frame', 14, T(0, 0, z0), tags=['e', '', 'e'])
    perforated(b, .97, 1.52, .152, 8, 3, 'steel', z0, hole=(.33, .37))
    # rattle: stacked bone segments shrinking to the muzzle
    pr = [(1.50, .10)]
    for i, r in enumerate((.158, .146, .133, .119)):
        y = 1.505 + i * .078; pr += [(y + .012, r * .86), (y + .036, r), (y + .058, r * .90)]
    pr += [(1.83, .078), (1.85, .068), (1.85, .042), (1.73, .038), (1.73, 0)]
    b.lathe(pr, 'bone', 9, T(0, 0, z0), tags=['dark'] + ['', '', 'dark'] * 3 + ['', '', '', 'e', 'e', 'dark', 'dark'], smooth=70)
    # port and slot
    b.box((.150, .42, z0 + .03), (.05, .30, .12), 'dark'); b.box((.0, .30, z0 + .155), (.045, .78, .036), 'dark')
    # lower housing + magazine well
    b.extrude([(-.27, .265), (-.24, .20), (-.16, .17), (.32, .16), (.36, .08), (.70, .08), (.74, .17), (.80, .24), (.80, .33), (-.27, .33)], .235, 'frame', .03)
    b.extrude([(.345, .15), (.345, -.055), (.72, -.055), (.72, .15)], .255, 'steel', .03)
    # fangs either side of the well
    both(lambda s: b.sweep([(s*.085, .735, .20), (s*.088, .80, .13), (s*.085, .815, .04), (s*.080, .795, -.05)], ngon(5, .038), 'bone', scale=[1, .95, .62, .10], smooth=80))
    # grip
    b.extrude([(.10, .20), (.115, .02), (.035, -.40), (.0, -.44), (-.25, -.44), (-.275, -.39), (-.20, -.05), (-.205, .10), (-.25, .20)], .29, 'grip', .06, rnd=2)
    b.box((0, -.115, -.435), (.25, .28, .05), 'bright', .012); [b.box((0, -.10 - .015*i, -.09 - .075*i), (.296, .235, .018), 'dark') for i in range(4)]
    trigger_guard(b, [(.10, -.03), (.30, -.065), (.365, -.03), (.37, .10)], w=.11); trigger(b, .245, .175, .95)
    # strut stock
    both(lambda s: b.sweep([(s*.135, -.10, z0-.10), (s*.135, -.60, z0-.13), (s*.115, -.70, z0-.16)], ngon(6, .026), 'steel'))
    b.extrude([(-.75, .43), (-.71, .47), (-.67, .44), (-.655, .30), (-.655, .10), (-.67, -.05), (-.71, -.08), (-.75, -.04), (-.735, .20)], .30, 'frame', .025)
    b.box((0, -.752 + .0065, .20), (.24, .013, .36), 'grip')
    # sights
    b.extrude([(-.22, .56), (.0, .56), (-.03, .615), (-.19, .615)], .13, 'frame', .012); both(lambda s: b.box((s*.043, -.11, .655), (.030, .075, .10), 'frame', .006))
    b.extrude([(1.33, .555), (1.50, .555), (1.47, .60), (1.36, .60)], .10, 'frame', .012); b.box((0, 1.415, .645), (.026, .035, .10), 'bright')
    b.ring(.075, [(-.025, -.010), (.025, -.010), (.025, .010), (-.025, .010)], 'frame', 8, T(0, 1.415, .655) @ Rz(90))
    both(lambda s: [screw(b, s*.117, y, .24, .026, .012) for y in (-.06, .62)])
    # bolt and cocking knob
    a.box((.153, .36, z0 + .03), (.058, .16, .10), 'bright', .015)
    a.lathe([(0, .024), (.085, .022), (.09, .042), (.15, .046), (.17, .030)], 'bone', 8, T(.165, .36, z0 + .04) @ AX, tags=['', 'e', '', 'e'])
    a.box((0, .62, z0 + .185), (.036, .07, .05), 'bright', .008)
    # stick magazine, taped
    m.sweep([(0, .535, .12), (0, .54, -.25), (0, .575, -.58), (0, .635, -.90)], rrect(.165, .235, .025), 'steel', smooth=40)
    m.extrude([(.505, -.885), (.755, -.835), (.77, -.89), (.515, -.95)], .20, 'frame', .02)
    m.sweep([(0, .548, -.30), (0, .566, -.50)], rrect(.185, .255, .03), 'bone', smooth=40)
    both(lambda s: m.box((s*.083, .60, -.70), (.010, .035, .20), 'dark', M=None))
    return dict(id='rattler_smg', name='Rattler', length=2.6, parts=dict(Body=b, Mag=m, Action=a), bore=z0,
                att=dict(Muzzle=(0, 1.85, z0), Sight=(0, -.27, .703), LeftGrip=(0, 1.20, .27), Eject=(.18, .42, .46)),
                asym='ejection port and cocking knob on +X (right)')

# ================================================================= Ringmaster 12
def scroll_cell(r, h, w):
    img = steel('4a4d55', 18, band=.1, top=1.1, bot=.8)(r, h, w); a = w / h; gold = brass('c79a3a', amount=.35, band=.1, top=1.1, bot=.85)(r, h, w)
    y, x = np.mgrid[0:h, 0:w]; X = (x + .5) / h; Y = (y + .5) / h; m = np.zeros((h, w))
    def stroke(d, t): return np.clip((t - np.abs(d)) / .02 + .5, 0, 1)
    b_ = np.maximum(np.abs(X - a/2) - (a/2 - .09), np.abs(Y - .5) - .41); m = np.maximum(m, stroke(b_, .022))
    m = np.maximum(m, stroke(np.hypot(X - a/2, Y - .5) - .30, .03)); m = np.maximum(m, _poly_mask(h, w, star_pts(.5, .51, .23, .10, 5, a)))
    for s in (-1, 1):
        for k, (cx, cy, R) in enumerate(((.62, .5, .17), (.95, .42, .11), (1.18, .58, .08))):
            dx = (X - a/2) * s - cx; dy = (Y - cy) * (1 if k % 2 else -1); ang = np.arctan2(dy, dx); rr = np.hypot(dx, dy)
            m = np.maximum(m, stroke(rr - R * (.45 + .55 * (ang + np.pi) / (2 * np.pi)), .022) * (rr < R * 1.2))
    wear = smooth(.62, .82, fbm(r, h, w, 4, 14)); return img + (gold - img) * (m * (1 - .8 * wear))[..., None]

def ringmaster_12():
    A = Atlas('ringmaster_12', common('535862', '464a53') + [
        ('red', paint('b02a22', '4a2a17', .24, .42, band=.24, top=1.2, bot=.55, primer='6e3a22'), 40, edge('b98058', '8a2a20', .36)),
        ('gold', paint('bd8f38', '5b4326', .26, .45, band=.32, top=1.2, bot=.55), 20, edge('efd48c', 'a87b30', .55)), ('shell', paint('b53426', 'e0c9a0', .08, .3, scr=4), 14, None)] + tail(),
        [('scroll', scroll_cell, 128, 48)], seed=14)
    b, a = Geo(A, 'Body'), Geo(A, 'Action'); zb, zt = .50, .285
    # stock
    wid = lambda y, z: float(np.interp(y, [-1.25, -.8, -.3, -.08, .0, .1], [1.0, 1.0, .88, .86, .78, .70]))
    b.extrude([(-1.185, .15), (-.50, .20), (-.34, .175), (-.12, .20), (.03, .33), (.10, .36), (.10, .12), (.02, .02), (-.06, -.13), (-.14, -.20), (-.235, -.17), (-.29, -.085), (-.40, -.065), (-1.185, -.42)], .31, 'red', .065, wf=wid, rnd=2)
    b.extrude([(-1.25, .10), (-1.225, .165), (-1.165, .165), (-1.165, -.44), (-1.225, -.44), (-1.25, -.38), (-1.232, -.14)], .30, 'gold', .025)
    # gold bands on the stock, braid at the wrist, star studs
    b.band(-1.10, -1.045, -.395, .168, .330, .06, 'gold', z0b=-.371); b.band(-.60, -.545, -.175, .207, .325, .06, 'gold', z0b=-.150, z1b=.212)
    b.extrude(star(5, .125, .052), .33, 'gold', .008, M=T(0, -.83, -.03))
    # receiver
    b.extrude([(-.02, .20), (.06, .12), (.16, .09), (.84, .13), (.92, .20), (.92, .60), (.88, .635), (.26, .635), (.08, .575), (-.02, .42)], .29, 'steel', .05, rnd=2)
    b.box((0, .49, .295), (.300, .66, .245), 'steel', .004, decal={'-x': 'scroll', '+x': 'scroll'})
    b.box((.142, .60, .50), (.016, .34, .115), 'dark'); b.extrude([(.30, .07), (.72, .092), (.72, .14), (.30, .14)], .17, 'dark')
    both(lambda s: [screw(b, s*.143, y, z, .026, .012, 'gold') for y, z in ((.08, .32), (.20, .54))])
    b.extrude(star(5, .085, .036), .028, 'gold', M=facing((0, -.84, .54), at=(0, .030, .4975))); b.box((0, .60, .638), (.034, .40, .012), 'gold')
    # barrel, rib, bead, magazine tube
    b.lathe([(.88, .125), (1.02, .118), (1.02, .100), (2.36, .094), (2.36, .115), (2.40, .122), (2.50, .122), (2.55, .110), (2.55, .076), (2.38, .070), (2.38, 0)], 'steel', 14, T(0, 0, zb), tags=['', 'e', '', 'gold', 'gold', 'gold', 'e', 'e', 'dark', 'dark'])
    b.box((0, 1.66, .617), (.05, 1.44, .022), 'frame'); [b.box((0, 1.0 + .33*i, .60), (.036, .05, .03), 'frame') for i in range(5)]
    b.lathe([(2.42, 0), (2.42, .022), (2.45, .030), (2.478, .022), (2.488, 0)], 'gold', 8, T(0, 0, .655)); b.box((0, 2.45, .63), (.03, .04, .03), 'gold')
    b.box((0, .33, .645), (.13, .10, .035), 'frame', .01); both(lambda s: b.box((s*.043, .33, .672), (.032, .07, .045), 'frame', .006))
    b.lathe([(.88, .078), (2.10, .078), (2.10, .092), (2.17, .092), (2.20, .070), (2.23, .04), (2.23, 0)], 'steel', 12, T(0, 0, zt), tags=['', 'gold', 'gold', 'gold', 'gold', 'gold'])
    b.band(2.01, 2.075, .19, .61, .215, .07, 'gold')
    trigger_guard(b, [(.05, .06), (.12, -.075), (.36, -.085), (.42, -.03), (.44, .12)], 'gold', w=.11); trigger(b, .27, .115, .95, 'gold')
    # shells carried on the left flank
    b.box((-.155, .46, .545), (.03, .60, .06), 'frame', .008)
    for i in range(5):
        M = T(-.198, .24 + .11 * i, .53) @ UP
        b.lathe([(-.105, .046), (-.050, .046), (-.050, .040), (.12, .040), (.13, .028)], 'shell', 7, M, tags=['brass', 'brass', '', ''])
    # pump: ribbed, lacquered, gold-collared like a ringmaster's cuff
    pr = [(1.10, .10), (1.115, .140), (1.17, .140), (1.185, .155)]; tg = ['gold', 'gold', 'gold']
    for i in range(5): y = 1.21 + .102 * i; pr += [(y, .168), (y + .062, .168), (y + .080, .148)]; tg += ['', '', '']
    pr += [(1.725, .150), (1.735, .162), (1.80, .162), (1.815, .10)]; tg += ['', 'gold', 'gold', 'gold']
    a.lathe(pr, 'red', 12, T(0, 0, zt), tags=tg, sx=1.02, sz=.88, smooth=60)
    both(lambda s: a.box((s*.095, 1.0, zt + .02), (.022, .46, .05), 'bright')); a.box((.143, .60, .50), (.026, .24, .092), 'bright', .006)
    return dict(id='ringmaster_12', name='Ringmaster 12', length=3.8, parts=dict(Body=b, Action=a), bore=zb,
                att=dict(Muzzle=(0, 2.55, zb), Sight=(0, .16, .695), LeftGrip=(0, 1.46, .16), Eject=(.16, .60, .50)),
                asym='ejection port on +X (right); shell carrier with five red shells on -X (left)')
