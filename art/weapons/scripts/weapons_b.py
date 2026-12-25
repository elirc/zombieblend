"""Weapon definitions part B: coaster_ar, high_striker, calliope_lmg."""
import math
import numpy as np
from mm_geo import *
from mm_tex import *
from mm_tex import _poly_mask, _shade
from weapons_a import AX, UP, DOWN, both, common, tail, trigger_guard, trigger, screw

def bar(g, p, q, w, th, mat, x=0.0, ch=0.0):
    """flat bar from p to q in the (y,z) plane, width w across X"""
    (y0, z0), (y1, z1) = p, q; L = math.hypot(y1 - y0, z1 - z0); a = math.degrees(math.atan2(z1 - z0, y1 - y0))
    g.box((0, 0, 0), (w, L, th), mat, ch, M=T(x, (y0 + y1) / 2, (z0 + z1) / 2) @ Rx(a), grain='y')

# ================================================================= Coaster AR
def loop_cell(r, h, w):
    """painted coaster silhouette: hill, loop and a three-car train"""
    img = paint('45708f', '6b6f73', .22, .4, band=.10, top=1.1, bot=.8)(r, h, w); a = w / h; y, x = np.mgrid[0:h, 0:w]; X = (x + .5) / h; Y = 1 - (y + .5) / h
    cr = paint('efe2ba', '6b6f73', .14, .3, band=0, top=1, bot=1)(r, h, w)
    def st(d, t): return np.clip((t - np.abs(d)) * h * .8 + .5, 0, 1)
    hill = .26 + .46 * np.exp(-((X - .55) / .30) ** 2) + .22 * np.exp(-((X - a + .35) / .22) ** 2); m = st(Y - hill, .062)
    lp = np.hypot((X - 1.42), (Y - .54)); m = np.maximum(m, st(lp - .28, .06)); post = (np.abs(((X / .16) % 1) - .5) < .12) & (Y < hill); m = np.maximum(m, post * .8)
    for k in range(3): m = np.maximum(m, ((np.abs(X - .42 - .16 * k) < .065) & (np.abs(Y - (.26 + .46 * math.exp(-((.42 + .16 * k - .55) / .30) ** 2)) - .10) < .06)) * 1.0)
    return img + (cr - img) * m[..., None]

def coaster_ar():
    A = Atlas('coaster_ar', common('4d535d', '42464f') + [
        ('blue', paint('44718f', '777b80', .30, .42, band=.16, top=1.18, bot=.62, primer='8a4a30'), 34, edge('a9b0b4', '3f6782', .45)),
        ('cream', paint('cdbf98', '6a5a48', .26, .45, band=.12, top=1.1, bot=.65, primer='7a4630'), 18, edge('efe4c4', 'b3a37c', .5)),
        ('hazard', stripes('c99a2b', '23221f', 24, 1.0, under='77706a', chips=.28, top=1.12, bot=.75), 26, None)] + tail()[1:],
        [('loop', loop_cell, 104, 44)], seed=15)
    b, a, m = Geo(A, 'Body'), Geo(A, 'Action'), Geo(A, 'Mag'); z0 = .47
    # receivers
    b.extrude([(-.17, .37), (.90, .37), (.90, .60), (.86, .635), (-.06, .635), (-.17, .57)], .26, 'blue', .035)
    b.extrude([(-.17, .37), (-.17, .24), (-.10, .165), (.30, .150), (.33, .05), (.74, .05), (.80, .17), (.80, .37)], .23, 'frame', .03)
    b.box((-.131, .32, .495), (.012, .56, .225), 'blue', decal={'-x': 'loop'})
    b.extrude([(.345, .175), (.345, -.03), (.735, -.03), (.735, .175)], .262, 'hazard', .025, grain='y', dens=150, emat='cream')
    b.box((.128, .40, .515), (.014, .34, .13), 'dark'); b.extrude([(.17, .57), (.17, .46), (.23, .50), (.23, .59)], .06, 'frame', .01, x=.14)      # brass deflector
    b.cyl(0, .045, .036, 'frame', 8, .008, M=T(.125, .06, .50) @ AX)
    # grip
    b.extrude([(.10, .19), (.105, .02), (.02, -.37), (-.03, -.42), (-.25, -.40), (-.27, -.34), (-.185, -.04), (-.20, .10), (-.27, .19)], .29, 'frame', .06, rnd=2)
    for i in range(4): b.box((0, -.095 - .018*i, -.07 - .08*i), (.300, .20, .02), 'dark')
    trigger_guard(b, [(.09, -.03), (.29, -.06), (.345, .0), (.35, .09)], w=.11); trigger(b, .22, .16, .95, 'bright')
    # stock: braced like a coaster support
    b.cyl(-.96, -.15, .072, 'frame', 10, M=T(0, 0, .48)); b.cyl(-.24, -.17, .098, 'bright', 10, .012, M=T(0, 0, .48))
    b.extrude([(-1.12, .565), (-.42, .565), (-.40, .53), (-.40, .43), (-.44, .40), (-.62, .38), (-1.12, .36)], .22, 'blue', .035)
    b.extrude([(-1.20, .58), (-1.09, .58), (-1.09, -.12), (-1.15, -.13), (-1.20, -.08)], .24, 'frame', .03)
    bar(b, (-1.12, -.05), (-.46, .37), .17, .085, 'cream', ch=.015); bar(b, (-1.10, .27), (-.90, .10), .13, .055, 'cream'); bar(b, (-.92, .37), (-.85, .15), .13, .05, 'cream')
    # truss handguard round a dark core
    y0, y1, zb_, zt_ = .90, 1.74, .315, .605
    b.box((0, (y0+y1)/2, .46), (.17, y1-y0-.02, .25), 'dark'); b.box((0, y0+.02, .46), (.275, .055, .325), 'frame', .02); b.box((0, y1-.02, .46), (.265, .055, .315), 'frame', .02)
    both(lambda s: (b.box((s*.115, (y0+y1)/2, zt_-.015), (.045, y1-y0, .05), 'blue', .008), b.box((s*.115, (y0+y1)/2, zb_+.015), (.045, y1-y0, .05), 'blue', .008)))
    n = 5; d = (y1 - y0 - .10) / n
    for i in range(n):
        ya = y0 + .05 + d*i; yb = ya + d; bar(b, (ya, zb_+.02) if i % 2 == 0 else (ya, zt_-.02), (yb, zt_-.02) if i % 2 == 0 else (yb, zb_+.02), .252, .036, 'cream')
        if i: b.box((0, ya, .46), (.246, .028, .25), 'cream')
    b.box((0, 1.32, .295), (.15, .62, .035), 'frame', .01)
    # coaster-track top rail: two running rails on cross ties
    both(lambda s: b.box((s*.060, .82, .690), (.034, 1.80, .034), 'bright'))
    for i in range(13): b.box((0, -.04 + .143*i, .662), (.165, .048, .036), 'frame')
    b.box((0, .82, .640), (.07, 1.74, .03), 'frame')
    # barrel, gas block, brake
    b.cyl(1.70, 2.14, .058, 'steel', 10, M=T(0, 0, z0))
    b.extrude([(1.86, .40), (2.00, .40), (2.00, .55), (1.97, .60), (1.89, .60), (1.86, .55)], .15, 'frame', .025); b.cyl(1.70, 1.90, .032, 'frame', 6, M=T(0, 0, .57))
    b.lathe([(2.10, .068), (2.115, .086), (2.17, .086), (2.18, .066), (2.205, .066), (2.215, .086), (2.25, .086), (2.26, .066), (2.285, .066), (2.295, .086), (2.385, .086), (2.40, .074), (2.40, .046), (2.29, .040), (2.29, 0)],
            'steel', 10, T(0, 0, z0), tags=['e', '', 'e', 'dark', 'e', '', 'e', 'dark', 'e', '', 'e', 'e', 'dark', 'dark'], smooth=40)
    # sights
    b.box((0, .06, .725), (.15, .12, .05), 'frame', .012); both(lambda s: b.extrude([(.01, .74), (.12, .74), (.10, .85), (.04, .85)], .030, 'frame', .006, x=s*.056)); b.ring(.032, ngon(4, .011, 45), 'bright', 8, T(0, .07, .80) @ Rz(90))
    b.box((0, 1.64, .725), (.14, .11, .05), 'frame', .012); both(lambda s: b.extrude([(1.59, .74), (1.70, .74), (1.68, .84), (1.62, .84)], .024, 'frame', .005, x=s*.055)); b.box((0, 1.645, .757), (.020, .025, .075), 'cream')
    both(lambda s: [screw(b, s*.112, y, z, .024, .012) for y, z in ((-.10, .28), (.25, .22))]); screw(b, -.112, .02, .285, .045, .018, 'cream', 8); b.box((-.135, .015, .30), (.02, .10, .028), 'bright')
    # action: bolt + charging handle
    a.box((.133, .40, .515), (.022, .20, .10), 'bright', .006); a.box((0, -.17, .60), (.10, .08, .04), 'frame', .01); a.box((0, -.205, .60), (.24, .045, .045), 'bright', .01)
    # curved magazine
    ang = [0, 9, 18, 27, 36]; R = 1.15; pth = [(0, .54, .12)] + [(0, .54 + R*(1 - math.cos(math.radians(t))), -.03 - R*math.sin(math.radians(t))) for t in ang]
    m.sweep(pth, rrect(.175, .30, .025), 'steel', smooth=40, grain='z')
    m.sweep([pth[-1], (0, pth[-1][1] + .032, pth[-1][2] - .045)], rrect(.215, .345, .02), 'frame', smooth=40)
    for k, (dy, w) in enumerate(((-.062, .186), (.062, .186))): m.sweep([(0, p[1] + dy * math.cos(math.radians(t)), p[2] + dy * math.sin(math.radians(t))) for p, t in zip(pth[1:], ang)], [(-w/2, -.013), (w/2, -.013), (w/2, .013), (-w/2, .013)], 'dark', smooth=40)
    return dict(id='coaster_ar', name='Coaster AR', length=3.6, parts=dict(Body=b, Mag=m, Action=a), bore=z0,
                att=dict(Muzzle=(0, 2.40, z0), Sight=(0, -.04, .80), LeftGrip=(0, 1.28, .30), Eject=(.15, .40, .52)),
                asym='ejection port, deflector and forward assist on +X (right); painted coaster loop on -X (left)')

# ================================================================= High Striker
def tower_cell(r, h, w):
    """high-striker scale: green to red blocks rising toward the muzzle, with ticks"""
    cols = ['4f7a45', '7d9a3f', 'c9a533', 'c8742c', 'b03326']; und = '5d5a55'; img = np.zeros((h, w, 3)); n = len(cols)
    for i, c in enumerate(cols): xa, xb = w*i//n, w*(i+1)//n; img[:, xa:xb] = paint(c, und, .24, .4, band=.12, top=1.12, bot=.78, scr=5)(r, h, xb - xa)
    y, x = np.mgrid[0:h, 0:w]; X = (x + .5) / w; Y = (y + .5) / h; k = (X * 10) % 1; big = ((X * 10).astype(int) % 2) == 0
    img = over(img, C('1d1a16'), ((k < .13) & (Y > np.where(big, .50, .72))) * .9); img = over(img, C('e4d8b2'), ((np.abs(Y - .07) < .06) | (np.abs(Y - .95) < .05)) * .9)
    return img

def high_striker():
    A = Atlas('high_striker', common('5a616c', '484d56') + [
        ('wood', wood('3a1c10', '8c4a28', 2.4, gloss=.22), 40, edge('b0744a', '5a2c18', .45)),
        ('red', paint('a52c22', 'c9b083', .22, .4, band=.2), 18, edge('d9b98a', '86261d', .4))] + tail(),
        [('tower', tower_cell, 112, 40)], seed=16)
    b, a, m = Geo(A, 'Body'), Geo(A, 'Action'), Geo(A, 'Mag'); zb, zc = .565, .40
    # frame round the cylinder window
    b.extrude([(-.215, .10), (-.03, .055), (.60, .055), (.64, .10), (.64, .172), (.10, .172), (.10, .665), (.04, .70), (-.03, .69), (-.13, .53), (-.215, .40)], .25, 'steel', .035)
    b.extrude([(-.03, .64), (.64, .64), (.64, .715), (-.03, .72)], .19, 'steel', .025)
    b.cyl(.06, .118, .222, 'steel', 16, .015, M=T(0, 0, zc)); b.extrude([(.525, .085), (.648, .072), (.648, .708), (.525, .685)], .264, 'steel', .035)
    b.cyl(.46, .55, .055, 'bright', 8, M=T(0, 0, zc))
    # long barrel with a full underlug that carries the tower scale
    b.extrude([(.62, .285), (1.13, .285), (1.235, .35), (1.235, .660), (1.17, .698), (.62, .706)], .225, 'steel', .045)
    b.box((0, .895, .465), (.240, .49, .185), 'steel', .003, decal={'+x': 'tower', '-x': 'tower'})
    b.cyl(.62, 1.09, .036, 'bright', 8, M=T(0, 0, .262)); b.box((0, 1.065, .275), (.09, .05, .09), 'frame', .015); [b.box((0, .68 + .12*i, .714), (.085, .06, .03), 'frame') for i in range(4)]
    # bell muzzle
    b.lathe([(1.20, .112), (1.235, .128), (1.255, .118), (1.30, .122), (1.345, .148), (1.375, .188), (1.40, .200), (1.415, .192), (1.405, .165), (1.36, .100), (1.33, .070), (1.27, .062), (1.27, 0)], 'brass', 14, T(0, 0, zb),
            tags=['e', 'e', 'dark', '', '', '', 'e', 'e', '', '', 'dark', 'dark'], smooth=60)
    b.extrude([(1.08, .70), (1.23, .70), (1.23, .80), (1.20, .845), (1.17, .845)], .045, 'frame', .008); b.box((0, 1.205, .825), (.05, .014, .032), 'red')
    b.box((0, .05, .735), (.15, .13, .05), 'frame', .01); both(lambda s: b.box((s*.050, .02, .79), (.045, .06, .11), 'frame', .008))
    # grip: fat bird's-head with a star medallion and a brass butt cap
    b.extrude([(.04, .10), (.035, -.03), (.005, -.14), (.015, -.27), (.055, -.38), (.02, -.45), (-.18, -.47), (-.29, -.41), (-.30, -.30), (-.245, -.13), (-.225, .0), (-.245, .115)], .32, 'wood', .085, rnd=2)
    b.extrude([(-.03, .085), (-.205, .125), (-.236, .175), (-.225, .30), (-.10, .30), (.02, .14)], .23, 'steel', .03)
    b.extrude([(.035, -.445), (-.17, -.462), (-.285, -.40), (-.27, -.455), (-.17, -.515), (.015, -.50)], .30, 'brass', .02)
    b.cyl(-.172, .172, .062, 'brass', 12, .012, M=T(0, -.105, .005) @ AX); b.extrude(star(5, .046, .020), .356, 'dark', M=T(0, -.105, .005))
    trigger_guard(b, [(.0, -.02), (.09, -.10), (.27, -.125), (.37, -.07), (.40, .08)], 'brass', w=.12, th=.055); trigger(b, .18, .07, .95, 'bright')
    b.ring(.05, ngon(4, .014, 45), 'brass', 8, T(0, -.13, -.55)); both(lambda s: screw(b, s*.122, .58, .13, .030, .014)); screw(b, .122, -.05, .20, .032, .014); b.box((-.135, -.03, .36), (.035, .10, .07), 'bright', .01)
    # hammer = a wooden mallet with brass bands, cocked over the frame
    a.box((0, -.165, .56), (.075, .07, .28), 'bright', .012); M = T(0, -.215, .665) @ Rx(12)
    a.lathe([(-.17, .066), (-.16, .078), (-.115, .080), (-.115, .072), (.055, .072), (.055, .080), (.10, .078), (.11, .066)], 'wood', 12, M, tags=['brass', 'brass', 'brass', '', 'brass', 'brass', 'brass'])
    a.sweep([(0, -.19, .60), (0, -.27, .565), (0, -.33, .59)], rrect(.075, .035, .008), 'bright', smooth=60)
    # fluted cylinder, a separate object that spins about its own axis
    def ring_(y, r, fl):
        out = []
        for i in range(24):
            q = i % 4; rr = r - (fl if q == 2 else fl * .80 if q in (1, 3) else 0); an = 2*math.pi*i/24 + math.pi/2; out.append((rr*math.cos(an), y, zc + rr*math.sin(an)))
        return out
    m.loft([ring_(.126, .205, 0), ring_(.140, .218, 0), ring_(.215, .218, 0), ring_(.250, .218, .046), ring_(.490, .218, .046), ring_(.505, .202, .036)], 'steel', etags=['e', '', 'e', '', 'e'],
           ftag=lambda k, i: 'frame' if k == 3 and i % 4 in (1, 2) else None, smooth=42, grain='y')
    for i in range(6):
        an = 2*math.pi*i/6 + math.pi/2; m.cyl(.46, .511, .044, 'dark', 6, M=T(.135*math.cos(an), 0, zc + .135*math.sin(an)))
    return dict(id='high_striker', name='High Striker', length=1.8, parts=dict(Body=b, Mag=m, Action=a), bore=zb,
                att=dict(Muzzle=(0, 1.415, zb), Sight=(0, -.12, .852), LeftGrip=(-.02, .06, -.36), Eject=(.23, .31, zc)),
                asym='single frame screw on +X (right); cylinder release latch on -X (left)', cyl=(0, .315, zc))

# ================================================================= Calliope
def crate_cell(r, h, w):
    img = paint('cdbd92', '6a4a30', .24, .5, band=.05, top=1.08, bot=.72, primer='7d3a26')(r, h, w); a = w / h; red = paint('a02b23', '6a4a30', .24, .4, band=0, top=1.08, bot=.75)(r, h, w)
    y, x = np.mgrid[0:h, 0:w]; X = (x + .5) / w; Y = (y + .5) / h; m = ((Y < .15) | (Y > .85)).astype(float); m = np.maximum(m, _poly_mask(h, w, star_pts(.5, .53, .29, .125, 5, a)))
    m = np.maximum(m, (np.abs(np.hypot((X - .5) * a, Y - .5) - .335) < .022) * 1.0 * 0); return img + (red - img) * m[..., None]

def calliope_lmg():
    A = Atlas('calliope_lmg', common('4e545f', '42464f') + [
        ('plum', paint('6e2430', '75706a', .30, .42, band=.16, top=1.18, bot=.60, primer='4a3a30'), 36, edge('a99a94', '5e2029', .45)),
        ('wood', wood('3f2412', '855528', 2.2), 24, edge('ab7a46', '5b371b', .45))] + [('brass', brass(amount=.5, band=.5), 26, edge('f0d898', 'a67f38', .6))] + tail()[1:],
        [('crate', crate_cell, 64, 52)], seed=17)
    b, a, m = Geo(A, 'Body'), Geo(A, 'Action'), Geo(A, 'Mag'); z0 = .50
    # receiver, feed cover, rear cap
    b.extrude([(-.28, .32), (-.20, .18), (1.02, .18), (1.06, .22), (1.06, .60), (1.02, .64), (-.22, .64), (-.28, .58)], .34, 'plum', .045)
    b.extrude([(.10, .62), (.98, .62), (.98, .72), (.90, .765), (.22, .765), (.10, .70)], .32, 'steel', .035); both(lambda s: b.box((s*.165, .54, .645), (.03, .66, .035), 'dark'))
    b.box((0, -.02, .655), (.24, .20, .05), 'steel'); b.box((0, .75, .764), (.23, .24, .012), 'plum', decal={'+z': 'crate'}); b.box((.175, .60, .47), (.02, .40, .13), 'dark'); [screw(b, x, y, z, .034, .014) for x, y, z in ((-.17, -.16, .54), (-.17, .98, .26), (.17, -.16, .54))]
    # barrel jacket + barrel + horn flash hider
    b.lathe([(1.03, .18), (1.12, .18), (1.14, .145), (2.26, .145), (2.27, .165), (2.35, .165)], 'steel', 10, T(0, 0, z0), tags=['', 'e', '', 'e', ''])
    b.lathe([(2.30, .080), (2.80, .072), (2.81, .092), (2.86, .092), (2.875, .078), (3.03, .118), (3.09, .138), (3.10, .125), (2.96, .055), (2.96, 0)], 'steel', 10, T(0, 0, z0), tags=['', 'e', '', 'e', '', '', 'e', 'dark', 'dark'])
    # pipe organ: wind chest plus eight brass pipes, tallest at the back
    b.box((0, 1.70, .655), (.17, 1.14, .075), 'plum', .015); np_ = 8
    for i in range(np_):
        y = 1.215 + .139*i; top = .985 - .027*i; r = .060 - .0022*i; zb_ = .69
        h_ = top - zb_; b.lathe([(0, r*.80), (.045, r*.80), (.060, r), (h_ - .028, r), (h_, r*1.16), (h_ - .014, r*.70)], 'brass', 7, T(0, y, zb_) @ UP, tags=['dark', '', '', 'e', 'e'], grain='y')
    # sights: tall tangent leaf and tall front post that clear the pipes
    b.extrude([(.20, .75), (.56, .75), (.44, .955), (.28, .955)], .075, 'frame', .015); b.box((0, .36, .965), (.15, .14, .035), 'frame', .01)
    both(lambda s: b.extrude([(.31, .975), (.41, .975), (.39, 1.075), (.33, 1.075)], .034, 'frame', .006, x=s*.053)); b.ring(.030, ngon(4, .010, 45), 'bright', 6, T(0, .36, 1.030) @ Rz(90))
    b.box((0, 2.305, .70), (.09, .09, .13), 'frame', .012); b.extrude([(2.27, .74), (2.34, .74), (2.32, 1.025), (2.29, 1.025)], .030, 'frame', .006); b.box((0, 2.29, 1.003), (.034, .016, .04), 'brass')
    # shoulder stock, pistol grip
    b.extrude([(-1.24, .46), (-.72, .52), (-.30, .56), (-.26, .54), (-.26, .24), (-.40, .22), (-.56, .10), (-.80, -.03), (-1.05, -.18), (-1.24, -.24)], .30, 'wood', .065, rnd=2)
    b.extrude([(-1.30, .47), (-1.21, .50), (-1.21, -.27), (-1.30, -.24)], .33, 'frame', .03)
    b.band(-.62, -.55, .055, .555, .325, .06, 'brass', z0b=.095)
    b.extrude([(.10, .20), (.105, .02), (.03, -.38), (-.02, -.43), (-.24, -.41), (-.26, -.35), (-.185, -.04), (-.20, .10), (-.25, .20)], .30, 'wood', .06, rnd=2); b.extrude([(.035, -.40), (-.255, -.38), (-.27, -.45), (.025, -.47)], .28, 'brass', .02)
    trigger_guard(b, [(.09, -.03), (.29, -.065), (.36, .0), (.37, .19)], w=.12, th=.05); trigger(b, .235, .185, .98)
    # support grip and folded bipod
    b.extrude([(1.14, .37), (1.42, .37), (1.39, .24), (1.38, -.12), (1.35, -.16), (1.20, -.16), (1.17, -.12), (1.175, .24)], .23, 'wood', .055, rnd=2); b.box((0, 1.28, .365), (.26, .36, .045), 'frame', .012)
    b.box((0, 2.30, .335), (.22, .12, .07), 'frame', .015)
    both(lambda s: (b.sweep([(s*.095, 2.30, .315), (s*.10, 1.95, .27), (s*.105, 1.56, .235)], ngon(5, .030), 'steel'), b.box((s*.105, 1.52, .235), (.07, .09, .09), 'frame')))
    # action: big charging handle on the right
    a.box((.183, .60, .47), (.03, .20, .11), 'bright', .008); a.box((.215, .52, .47), (.06, .06, .06), 'bright', .01); a.lathe([(0, .030), (.06, .028), (.07, .050), (.15, .054), (.17, .036)], 'plum', 7, T(.235, .52, .47) @ AX, tags=['', 'e', '', 'e'])
    # ammunition crate + belt climbing into the feed tray from the left
    m.box((-.02, .62, -.16), (.44, .66, .58), 'steel', .03, decal={'+x': 'crate', '-x': 'crate'}, emat='plum'); m.box((-.02, .62, .145), (.40, .60, .05), 'frame', .01)
    both(lambda s: m.box((-.02 + s*.0, .62 + s*.22, -.16), (.462, .045, .60), 'frame')); m.box((-.02, .27, -.02), (.16, .04, .10), 'bright')
    pts = [(-.225, .19), (-.262, .275), (-.272, .37), (-.262, .465), (-.238, .555), (-.195, .635)]
    for i, (x, z) in enumerate(pts):
        m.lathe([(.44, .034), (.70, .034), (.80, .010)], 'brass', 6, T(x, 0, z), tags=['', 'bright'])
    m.sweep([(x - .008, .58, z) for x, z in pts], [(-.05, -.010), (.05, -.010), (.05, .010), (-.05, .010)], 'dark', ref=(0, 1, 0), smooth=60)
    return dict(id='calliope_lmg', name='Calliope', length=4.4, parts=dict(Body=b, Mag=m, Action=a), bore=z0,
                att=dict(Muzzle=(0, 3.10, z0), Sight=(0, .25, 1.030), LeftGrip=(0, 1.28, .08), Eject=(.20, .60, .47)),
                asym='charging handle and ejection port on +X (right); ammunition belt feeds from -X (left)')
