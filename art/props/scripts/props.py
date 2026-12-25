"""Prop definitions: perk machines, lucky dip, boards, barricade frame, power switch, wall-buy sign, gate.
Origin = ground centre, usable front = +Y, 1 unit = 1 stud."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'weapons', 'scripts'))
from mm_geo import *
from mm_tex import *
from mm_tex import _poly_mask, _shade

UP = Rx(90)
AX = Rz(-90)
def both(fn):
    for s in (-1, 1): fn(s)
def fr(x=0, y=0, z=0):
    """extrude() frame facing +Y: profile a -> -X... mirrored so that profile +a is world +X"""
    return T(x, y, z) @ facing((0, 1, 0)) @ S(1, -1, 1)
def lines(d, t): return np.clip(1 - np.abs(d) / t, 0, 1)
def grid(h, w): y, x = np.mgrid[0:h, 0:w]; return (x + .5) / w, (y + .5) / h

# ---------------------------------------------------------------- shared cell painters
def weather(r, img, under, chips=.25, grime=.5, streaks=10, rim=.18, rust='6b3a1e'):
    """edge chips, dirt climbing from the floor, rust runs"""
    h, w = img.shape[:2]; X, Y = grid(h, w); e = np.minimum(np.minimum(X, 1 - X) * w, np.minimum(Y, 1 - Y) * h) / 14.0
    c = fbm(r, h, w, 9, max(3, 9 * w // h), 5) + rim * np.clip(1 - e, 0, 1); t = 1 - chips * .55
    img = over(img, C(rust), .55 * smooth(t - .10, t - .02, c)); img = over(img, C(under) * 1.0, smooth(t, t + .03, c)); img = over(img, C('1a1511'), grime * .75 * smooth(.45, 1.15, Y + .45 * (fbm(r, h, w, 4, 6) - .5)))
    img = over(img, C('17120e'), grime * .55 * smooth(.5, .95, fbm(r, h, w, 3, 4)))
    for _ in range(streaks):
        x0 = r.integers(1, w - 2); y0 = r.integers(0, max(int(h * .6), 1)); L = int(r.uniform(.12, .4) * h); a = np.linspace(.55, 0, L)[:, None]; seg = img[y0:y0+L, x0:x0+2]; img[y0:y0+L, x0:x0+2] = seg + (C(rust) - seg) * a[:seg.shape[0], :, None]
    return img + 5 * (r.random((h, w)) - .5)[..., None]
def base_cell(col, r, h, w, var=.10): return rgb(C(col), h, w) * (1 + 2 * var * (fbm(r, h, w, 3, 4) - .5))[..., None]
def panel(col, under, line=None, chips=.25, top=1.10, bot=.78, inset_=.07, **kw):
    def f(r, h, w):
        img = base_cell(col, r, h, w); X, Y = grid(h, w); a = w / h
        if line:
            d = np.minimum(np.minimum(X, 1 - X) * a, np.minimum(Y, 1 - Y)); img = over(img, C(line), lines(d - inset_, .013) * 1.0 + lines(d - inset_ - .035, .008))
        img = _shade(img, top, bot); return weather(r, img, under, chips, **kw)
    return f
def sunburst(a, b, c, under, rays=16):
    def f(r, h, w):
        X, Y = grid(h, w); x = (X - .5) * w / h; y = Y - .62; ang = np.arctan2(y, x); m = smooth(-.12, .12, np.sin(ang * rays / 1.0)); A = base_cell(a, r, h, w); B = base_cell(b, r, h, w); img = A + (B - A) * m[..., None]
        d = np.hypot(x, y); img = over(img, C(c), smooth(.27, .25, d)); img = over(img, C(b), smooth(.225, .21, d)); img = over(img, C(a), _poly_mask(h, w, star_pts(.5, .63, .20, .085, 5, w / h)))
        e = np.minimum(np.minimum(X, 1 - X) * w / h, np.minimum(Y, 1 - Y)); img = over(img, C(c), smooth(.055, .045, e)); return weather(r, _shade(img, 1.1, .8), under, .24)
    return f
def harlequin(a, b, c, under, nx=3, ny=7):
    def f(r, h, w):
        X, Y = grid(h, w); u = X * nx; v = Y * ny; d = np.abs((u % 1) - .5) + np.abs((v % 1) - .5); A = base_cell(a, r, h, w); img = over(A, C(b), smooth(.47, .44, d)); img = over(img, C(c), lines(d - .5, .035) * .7)
        e = np.minimum(np.minimum(X, 1 - X) * w / h, np.minimum(Y, 1 - Y)); img = over(img, C(c), smooth(.045, .038, e)); return weather(r, _shade(img, 1.08, .74), under, .30, .6)
    return f

# ================================================================= Perk machine
def heart(): return [(0, -.42), (.24, -.17), (.44, .06), (.44, .25), (.33, .37), (.17, .37), (0, .22), (-.17, .37), (-.33, .37), (-.44, .25), (-.44, .06), (-.24, -.17)]
def bolt(): return [(.10, .48), (-.26, .02), (-.05, .02), (-.18, -.48), (.28, .10), (.06, .10), (.30, .48)]
def barbell(): return [(-.52, -.13), (-.44, -.13), (-.44, -.30), (-.26, -.30), (-.26, -.07), (.26, -.07), (.26, -.30), (.44, -.30), (.44, -.13), (.52, -.13), (.52, .13), (.44, .13), (.44, .30), (.26, .30), (.26, .07), (-.26, .07), (-.26, .30), (-.44, .30), (-.44, .13), (-.52, .13)]
def horn(): return [(-.44, -.09), (-.22, -.12), (-.20, -.34), (-.05, -.34), (-.04, -.15), (.30, -.36), (.40, -.36), (.40, .36), (.30, .36), (-.04, .15), (-.44, .11)]
SIGNS = {   # marquee outlines, x half-width <= 2, z from 0 to 2.05
    'arch':   [(-1.70, 0), (1.70, 0), (1.86, .18), (1.86, .62)] + arc(0, .62, 1.0, 18, 162, 8) + [(-1.86, .62), (-1.86, .18)],
    'crown':  [(-1.62, 0), (1.62, 0), (1.90, .42), (1.78, 1.32), (1.20, 1.12), (.72, 1.72), (.36, 1.62), (0, 2.05), (-.36, 1.62), (-.72, 1.72), (-1.20, 1.12), (-1.78, 1.32), (-1.90, .42)],
    'burst':  None, 'fan': [(-1.05, 0), (1.05, 0), (1.95, 1.05), (1.80, 1.52), (1.22, 1.62), (.92, 1.98), (.34, 1.84), (0, 2.05), (-.34, 1.84), (-.92, 1.98), (-1.22, 1.62), (-1.80, 1.52), (-1.95, 1.05)]}
SIGNS['arch'] = [(-1.62, 0), (1.62, 0), (1.90, .30), (1.90, .74)] + [(1.90 * math.cos(math.radians(a)), .74 + 1.31 * math.sin(math.radians(a))) for a in (22, 42, 62, 80, 100, 118, 138, 158)] + [(-1.90, .74), (-1.90, .30)]
SIGNS['burst'] = [(-1.25, 0), (1.25, 0)] + [((1.93 if i % 2 == 0 else 1.42) * math.cos(math.radians(a)), .86 + (1.19 if i % 2 == 0 else .80) * math.sin(math.radians(a))) for i, a in enumerate(range(-18, 199, 18))]

PERKS = dict(
    perk_machine=dict(col='7c2a35', dark='4a1a22', accent='c9a24a', sign='arch', emblem=lambda: star(5, .50, .21), glow=('ffedb8', 'ffb14a'), drink='b4552e', seed=30),
    perk_second_act=dict(col='2f8f88', dark='1b524f', accent='d9b45c', sign='arch', emblem=heart, glow=('d8fff6', '4fe0cf'), drink='3fb8aa', seed=31),
    perk_strongman_tonic=dict(col='a42d2a', dark='581817', accent='d9b45c', sign='crown', emblem=barbell, glow=('ffe3d0', 'ff5a48'), drink='c23a30', seed=32),
    perk_jitter_fizz=dict(col='93a02c', dark='4f5719', accent='e0c25a', sign='burst', emblem=bolt, glow=('fbffd2', 'cfe840'), drink='b9cf38', seed=33),
    perk_barkers_brew=dict(col='bd6a24', dark='653510', accent='e6cf95', sign='fan', emblem=horn, glow=('fff0d0', 'ff9c38'), drink='c97a28', seed=34))

def bottle(g, x, y, z, s=1.0, mat='drink', n=9, M=None):
    MM = T(x, y, z) @ UP if M is None else M
    g.lathe([(0, .11*s), (.03*s, .125*s), (.30*s, .125*s), (.42*s, .055*s), (.54*s, .045*s), (.54*s, .062*s), (.60*s, .055*s)], mat, n, MM, tags=['', 'label', '', '', 'brass', 'brass'], grain='y')

def perk_machine(id='perk_machine'):
    p = PERKS[id]; col, dk, ac = p['col'], p['dark'], p['accent']
    A = Atlas(id, [('paint', paint(col, '7a6d5e', .26, .45, band=.10, primer='5b3a28'), 40, edge('cdb79a', col, .45)), ('deep', paint(dk, '6a5c50', .22, .4), 28, edge('9a8a78', dk, .4)),
        ('cream', paint('cdbf98', '6a5a48', .24, .5, band=.10, primer='7a4a30'), 26, edge('efe4c4', 'b3a37c', .5)), ('brass', brass(amount=.6), 24, edge('ecd394', 'a67f38', .55)), ('steel', steel('535962', 20, rust=.36), 24, edge('aab0b8', '535962', .5)),
        ('pole', stripes(col, 'd2c49c', 34, .8, under='6a5a48', chips=.22, top=1.1, bot=.7), 28, None), ('awning', stripes(col, 'd2c49c', 52, 0, under='8d7d62', chips=.14, top=1.08, bot=.72, band=0), 40, None),
        ('drink', _bottleglass(p['drink']), 16, None), ('label', paint('d8cda6', '8a7a5a', .15, .4, band=.25), 10, None), ('dark', flat('14110f', .3), 12, None), ('glow', glow(*p['glow']), 24, None)],
        [('front', panel(col, '8b7a66', ac, .28), 150, 150), ('side', harlequin(col, dk, ac, '8b7a66'), 96, 150), ('sun', sunburst(dk, 'cbbb90', ac, '7a6a55'), 150, 92), ('plate', panel('b08a42', '4a3a1e', '3a2a12', .18, inset_=.09, streaks=3), 50, 92)], size=512, seed=p['seed'])
    b, g = Geo(A, 'Body'), Geo(A, 'Glow')
    # plinth, cabinet, cornice
    b.box((0, 0, .17), (4.0, 2.98, .34), 'deep', .06, full=True); b.box((0, -.03, .42), (3.72, 2.74, .20), 'brass', .04)
    b.box((0, -.10, 2.86), (3.40, 2.46, 4.72), 'paint', .07, decal={'+x': 'side', '-x': 'side'}); b.box((0, -.10, 5.30), (3.74, 2.72, .24), 'cream', .05, full=True)
    # corner columns: barber poles with turned caps
    for sx in (-1, 1):
        M = T(sx * 1.70, 1.10, .50) @ UP; b.lathe([(0, .20), (.16, .20), (.22, .13), (4.44, .13), (4.50, .20), (4.68, .20)], 'pole', 10, M, tags=['brass', 'brass', '', 'brass', 'brass'], dens=100, grain='y')
    # display window: dark recess, shelf, three bottles, brass frame
    b.box((-.30, 1.135, 3.98), (2.20, .02, 1.52), 'dark'); b.box((-.30, 1.24, 3.24), (2.30, .30, .08), 'brass', .02)
    for i, (dx, s) in enumerate(((-.72, 1.55), (0, 1.75), (.72, 1.55))): bottle(b, -.30 + dx, 1.25, 3.28, s)
    both(lambda s: b.box((-.30 + s*1.13, 1.21, 3.98), (.12, .18, 1.60), 'brass', .025)); b.box((-.30, 1.215, 4.76), (2.38, .20, .12), 'brass', .025)
    # coin plate, slot, crank on the right-hand column of the front
    b.box((1.22, 1.17, 3.92), (.60, .10, 1.30), 'brass', .02, decal={'+y': 'plate'}); b.box((1.22, 1.225, 4.26), (.07, .03, .30), 'dark'); b.cyl(0, .10, .15, 'steel', 10, .02, M=T(1.22, 1.20, 3.68))
    b.sweep([(1.22, 1.28, 3.68), (1.22, 1.32, 3.68), (1.40, 1.34, 3.40)], ngon(5, .035), 'steel', ref=(0, .3, 1)); b.lathe([(0, .05), (.05, .085), (.12, .085), (.16, .05)], 'pole', 7, T(1.40, 1.32, 3.40))
    # delivery hatch with a bottle waiting in it
    b.box((0, 1.14, 2.64), (2.90, .03, .78), 'dark'); b.box((0, 1.24, 2.28), (3.0, .26, .10), 'steel', .02); b.extrude([(1.12, 3.10), (1.12, 2.92), (1.36, 2.72), (1.38, 2.76), (1.18, 3.10)], 2.96, 'steel', .02)
    bottle(b, 0, 0, 0, 1.25, M=T(-.72, 1.26, 2.46) @ Rz(-90)); [b.box((-.9 + .6*i, 1.17, 2.66), (.04, .05, .70), 'steel') for i in range(4)]
    # lower panel
    b.box((0, 1.15, 1.38), (2.96, .10, 1.56), 'cream', .03, decal={'+y': 'sun'})
    # roof furniture: scroll brackets hugging the sign and corner finials; back vent
    for s in (-1, 1):
        b.lathe([(0, .13), (.05, .16), (.10, .16), (.14, .07), (.20, .13), (.30, .16), (.40, .10), (.47, 0)], 'brass', 8, T(s*1.62, .95, 5.42) @ UP, tags=['e', '', 'e', '', '', '', ''], grain='y')
        b.sweep([(s*1.10, -.45, 5.42), (s*1.10, -.62, 5.75), (s*1.10, -.50, 6.15), (s*1.10, -.26, 6.45)], rrect(.14, .10, .02), 'steel', smooth=60)
    b.box((0, -1.36, 3.2), (2.4, .08, 2.6), 'steel', .02); [b.box((0, -1.405, 2.3 + .30*i), (2.0, .05, .10), 'dark') for i in range(7)]
    # striped awning with scalloped valance
    b.loft([[(-1.86, 1.05, 5.42), (1.86, 1.05, 5.42), (1.86, 1.05, 5.20), (-1.86, 1.05, 5.20)], [(-1.95, 1.47, 5.08), (1.95, 1.47, 5.08), (1.95, 1.47, 5.00), (-1.95, 1.47, 5.00)]], 'awning', grain='x', dens=130)
    n = 7; w_ = 3.9 / n
    pr = [(-1.95, 5.06)]
    for i in range(n): x0 = -1.95 + w_*i; pr += [(x0, 4.92), (x0 + w_*.28, 4.75), (x0 + w_*.72, 4.75)]
    pr += [(1.95, 4.92), (1.95, 5.06)]
    b.extrude(pr, .05, 'awning', M=fr(0, 1.475, 0), dens=130)
    # marquee
    sg = SIGNS[p['sign']]; z0 = 5.44; b.extrude([(x, z + z0) for x, z in sg], .42, 'paint', .06, M=fr(0, -.05, 0)); inner = inset(ccw(sg), .17); g.extrude([(x, z + z0) for x, z in inner], .08, 'glow', .02, M=fr(0, .19, 0))
    rim = ccw(sg); q = inset(rim, .085); b.box((0, -.05, 5.46), (2.9, .60, .12), 'brass', .03)
    pts = []; per = []; L = 0
    for i in range(len(q)):
        a_, b_ = np.array(q[i]), np.array(q[(i+1) % len(q)]); L += np.linalg.norm(b_ - a_); per.append((a_, b_, L))
    nb = 15
    for k in range(nb):
        d = L * (k + .5) / nb; prev = 0
        for a_, b_, acc in per:
            if d <= acc: c = a_ + (b_ - a_) * (d - prev) / max(acc - prev, 1e-9); break
            prev = acc
        if c[1] > .12: g.lathe([(0, .062), (.05, .070), (.11, .035), (.12, 0)], 'glow', 6, T(float(c[0]), .16, float(c[1]) + z0))
    sc = {'arch': 1.28, 'crown': 1.25, 'burst': 1.20, 'fan': 1.22}[p['sign']]; cz = z0 + {'arch': 1.02, 'crown': .76, 'burst': .90, 'fan': 1.02}[p['sign']]
    b.extrude([(x * sc, z * sc + cz) for x, z in p['emblem']()], .10, 'deep', .02, M=fr(0, .25, 0))
    names = dict(perk_machine='Perk machine (neutral base)', perk_second_act='Second Act Soda', perk_strongman_tonic='Strongman Tonic', perk_jitter_fizz='Jitter Fizz', perk_barkers_brew="Barker's Brew")
    return dict(id=id, name=names[id], size=(4, 3, 7.5), budget=3000, parts=dict(Body=b, Glow=g), asym='coin plate and crank on the +X side of the front (Roblox +X)', pivots={}, notes='Glow = lit sign panel and rim bulbs')
def _bottleglass(c):
    b = C(c)
    def f(r, h, w):
        img = rgb(b * .72, h, w) * (.9 + .25 * noise(r, h, w, 3, 30))[..., None]; t = np.linspace(0, 1, h)[:, None]; img = img + (np.array([235, 240, 225.]) - img) * (np.exp(-((t - .22) / .08) ** 2) * .55)[..., None]; return _shade(img, 1.15, .6)
    return f

# ================================================================= Lucky Dip
def question(r, h, w, img, cx, cy, s, col, sh='1c120c'):
    X, Y = grid(h, w); a = w / h; x = (X - cx) * a / s; y = (Y - cy) / s
    def mask(x, y, t):
        ang = np.degrees(np.arctan2(-(y + .20), x)); arc_ = (np.abs(np.hypot(x, y + .20) - .22) < t) & ((ang > -50) | (ang < -178)) & ((ang < 175) | (ang > 179)); st = (np.abs(x - .0) < t) & (y > .05) & (y < .24)
        dg = np.abs((x - .07) * .77 + (y - .01) * .64) ; link = (np.hypot(x - .07, y - .02) < t * 1.25); dot = np.hypot(x, y - .40) < t * 1.25; return (arc_ | st | link | dot).astype(float)
    def soft(m): return (m + np.roll(m, 1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 0) + np.roll(m, -1, 1)) / 5
    img = over(img, C(sh), soft(mask(x - .03, y - .035, .095))); return over(img, C(col), soft(mask(x, y, .085)))
def dip_front(r, h, w):
    X, Y = grid(h, w); a = w / h; cols = ['8f2f2a', 'c9b98c', '2f5f74', 'c9b98c', '8f2f2a']; n = len(cols); img = np.zeros((h, w, 3))
    for i, c in enumerate(cols): ya, yb = h*i//n, h*(i+1)//n; img[ya:yb] = _shade(wood('2a1a10', '6a4a2c', 1.4, .2)(r, yb - ya, w), 1, .8) * .35 + paint(c, '6d5237', .34, .4, band=.05, top=1.08, bot=.78, scr=20)(r, yb - ya, w) * .65; img[yb-1:yb] *= .3
    d = np.hypot((X - .5) * a, Y - .5); img = over(img, C('d2a544'), smooth(.47, .455, d)); img = over(img, C('6e1f22'), smooth(.425, .41, d)); img = question(r, h, w, img, .5, .50, .78, 'ecd9a4')
    for s in (-1, 1):
        for cx, cy, R in ((.36, .50, .30), (.195, .30, .13), (.215, .74, .15)): img = over(img, C('1c120c'), _poly_mask(h, w, star_pts(.5 + s*cx + .006, cy + .02, R, R*.42, 5, a)) * .8); img = over(img, C('d9ae4c'), _poly_mask(h, w, star_pts(.5 + s*cx, cy, R, R*.42, 5, a)))
    return weather(r, img, '4b3522', .20, .5, 14)
def dip_side(r, h, w):
    X, Y = grid(h, w); a = w / h; img = dip_planks(r, h, w); img = over(img, C('1c120c'), _poly_mask(h, w, star_pts(.51, .53, .36, .15, 5, a)) * .8); img = over(img, C('d9ae4c'), _poly_mask(h, w, star_pts(.5, .51, .36, .15, 5, a))); return weather(r, img, '4b3522', .22, .5, 8)
def dip_planks(r, h, w):
    cols = ['8f2f2a', 'c9b98c', '2f5f74', 'c9b98c', '8f2f2a']; img = np.zeros((h, w, 3)); n = 5
    for i, c in enumerate(cols): ya, yb = h*i//n, h*(i+1)//n; img[ya:yb] = paint(c, '6d5237', .34, .4, band=.05, top=1.08, bot=.78)(r, yb - ya, w); img[yb-1:yb] *= .3
    return img
def straw(r, h, w):
    img = rgb(C('8a6f35'), h, w) * (.5 + .7 * noise(r, h, w, 10, 14))[..., None]; m = scratches(r, h, w, 160, 5, 16, 1.4); img = over(img, C('d9bf72'), m); m2 = np.rot90(scratches(r, w, h, 120, 5, 16, 1.4))[:h, :w]; return over(img, C('c7a552'), m2)

def lucky_dip():
    A = Atlas('lucky_dip', [('red', paint('8f2f2a', '6d5237', .32, .4, band=.06), 34, edge('c9a97c', '7a2a24', .5)), ('blue', paint('2f5f74', '6d5237', .32, .4, band=.06), 34, edge('b3a98c', '2a5264', .5)), ('cream', paint('c9b98c', '6d5237', .32, .45, band=.06), 34, edge('ecdfb8', 'ab9a6e', .5)),
        ('iron', steel('4d525b', 20, rust=.42), 26, edge('a2a8b0', '4d525b', .5)), ('brass', brass(amount=.6), 22, edge('ecd394', 'a67f38', .55)), ('dark', flat('16110d', .3), 10, None), ('inside', wood('1c120b', '4a3320', 1.4, .1, top=1, bot=.5), 24, None)],
        [('front', dip_front, 300, 112), ('side', dip_side, 140, 112), ('straw', straw, 72, 72)], size=512, seed=41)
    b, l = Geo(A, 'Body'), Geo(A, 'Lid'); W, D, H = 5.56, 2.72, 2.05
    # open tub: outer walls, rim, inner walls and a straw floor in one closed shell
    o = [(-W/2, -D/2), (W/2, -D/2), (W/2, D/2), (-W/2, D/2)]; i_ = [(-W/2+.22, -D/2+.22), (W/2-.22, -D/2+.22), (W/2-.22, D/2-.22), (-W/2+.22, D/2-.22)]; z0 = .16
    V = [(*p, z0) for p in o] + [(*p, H) for p in o] + [(*p, H) for p in i_] + [(*p, 1.45) for p in i_]; f = [((3, 2, 1, 0), 'dark')]
    for k in range(4): j = (k+1) % 4; f += [((k, j, 4+j, 4+k), ''), ((4+k, 4+j, 8+j, 8+k), 'e'), ((8+k, 8+j, 12+j, 12+k), 'inside')]
    f.append(((12, 13, 14, 15), 'inside')); b.shell(V, f, 'red')
    b.box((0, 0, 1.45), (W - .46, D - .46, .10), 'inside', decal={'+z': 'straw'})
    b.box((0, D/2 + .02, (z0 + H)/2), (W - .5, .08, H - z0 - .30), 'cream', .0, decal={'+y': 'front'}); both(lambda s: b.box((s*(W/2 + .02), 0, (z0+H)/2), (.08, D - .5, H - z0 - .30), 'cream', decal={'+x': 'side', '-x': 'side'}))
    # skids, corner posts, iron straps
    both(lambda s: b.box((s*1.9, 0, .09), (.42, 2.84, .18), 'iron', .03))
    for sx in (-1, 1):
        for sy in (-1, 1): b.box((sx*(W/2 - .04), sy*(D/2 - .04), 1.11), (.34, .34, 1.94), 'brass', .06)
    b.box((0, D/2 + .03, z0 + .10), (W - .3, .12, .16), 'iron', .02); b.box((0, D/2 + .03, H - .10), (W - .3, .12, .16), 'iron', .02); b.box((0, -D/2 - .0, 1.1), (W - .3, .10, .30), 'iron', .02)
    # rope/iron carry handles set the full width; hasp in front
    both(lambda s: b.sweep([(s*(W/2+.04), -.50, 1.52), (s*(W/2+.17), -.42, 1.38), (s*(W/2+.17), .42, 1.38), (s*(W/2+.04), .50, 1.52)], ngon(5, .05), 'iron', ref=(1, 0, 0)))
    b.box((0, D/2 + .11, H - .16), (.40, .07, .34), 'brass', .03)
    # lid: barrel vault of painted staves with iron hoops, hinge on the back top edge
    n = 7; R = [(-D/2 - .06 + (D + .12) * k / n, 0) for k in range(n+1)]; ys = lambda t: -(D/2 + .06) * math.cos(math.pi * t); zs = lambda t: H + .14 + .74 * math.sin(math.pi * t) ** .8
    col = ['red', 'cream', 'blue', 'cream', 'red', 'cream', 'blue']
    prof = [(ys(k/n), zs(k/n)) for k in range(n+1)]
    V = []; f = []; hw = W/2 + .06
    pts = [(ys(1), H + .02)] + [(ys(1 - k/n), zs(1 - k/n)) for k in range(n+1)] + [(ys(0), H + .02)]; m = len(pts); V = [(-hw, *q) for q in pts] + [(hw, *q) for q in pts]
    for k in range(m):
        j = (k+1) % m; t = 'inside' if k == m-1 else ('iron' if k in (0, m-2) else col[k-1]); f.append(((k, j, m+j, m+k), t))
    f.append((tuple(range(m))[::-1], 'cream')); f.append((tuple(m+k for k in range(m)), 'cream')); l.shell(V, f, 'red', grain='x', smooth=20, facev=True)
    for x in (-2.0, 0, 2.0):
        l.extrude([(y*1.03, H + .06 + (z - H - .06) * 1.055) for y, z in pts[1:-1]], .26, 'iron' if x else 'brass', .02, x=x)
    k_ = 5; p0 = np.array((0, ys(k_/n), zs(k_/n))); p1 = np.array((0, ys((k_+1)/n), zs((k_+1)/n))); d_ = p1 - p0; n_ = (0, -d_[2], d_[1])
    for x in (-1.0, 1.0): l.extrude(star(5, .40, .17), .09, 'brass', .02, M=facing(n_, at=tuple((p0 + p1)/2 + np.array((x, 0, 0)))))
    l.extrude(star(5, .62, .26), .03, 'red', M=facing((0, 0, -1), up=(0, 1, 0), at=(0, 0, H + .015)))
    # corner caps and studs, padlock on the hasp
    for sx in (-1, 1):
        for z in (.45, 1.75): b.lathe([(0, .06), (.03, .06), (.06, .02)], 'iron', 6, T(sx*(W/2 - .04), D/2 + .12, z))
        for x in (sx*2.0,): [b.box((x, D/2 + .10, z), (.10, .05, .10), 'brass') for z in (.27, 1.95)]
    b.box((0, D/2 + .125, H - .42), (.30, .06, .26), 'iron', .02); b.box((0, D/2 + .158, H - .42), (.05, .008, .11), 'dark')
    l.box((0, D/2 + .10, H + .10), (.34, .06, .30), 'brass', .02)
    piv = (0, -(D/2 + .06), H + .02)
    return dict(id='lucky_dip', name='Lucky Dip', size=(6, 3, 3), budget=1500, parts=dict(Body=b, Lid=l), pivots=dict(Lid=dict(point=piv, axis=(1, 0, 0), note='hinge line along X on the back top edge; open by turning the front of the lid up about 100 degrees')), asym='brass hasp on the front (+Y, Roblox -Z); hinge on the back')

# ================================================================= Boards
def plank_cell(kind):
    def f(r, h, w):
        img = wood('33281f', '8a7862', 1.6, .3, top=1.08, bot=.80, gloss=.04)(r, h, w); X, Y = grid(h, w)
        if kind: m = smooth(.42, .56, fbm(r, h, w, 5, 22) + .10); c = {'b': C('8f332b'), 'c': None}.get(kind); c = c if c is not None else np.where((((X * 11 + Y * .5) % 1) < .5)[..., None], C('8f332b'), C('c7b88c')); g = img.mean(-1, keepdims=True) / 95; img = img + (np.clip(c * (.55 + .5*g), 0, 255) - img) * (m * .82)[..., None]
        for _ in range(4):
            y0 = r.uniform(.2, .8); x0 = r.uniform(0, .8); d = np.abs(Y - y0 - .06 * np.sin((X - x0) * 14)) * h; img = over(img, C('120c08'), (np.clip(1.4 - d, 0, 1) * (X > x0) * (X < x0 + r.uniform(.12, .35))) * .85)
        for cx in (.04, .065, .935, .96): d = np.hypot((X - cx) * w, (Y - .5) * h * .55); img = over(img, C('4a2a17'), .75 * smooth(11, 2, d))
        for s in (0, 1): img = over(img, C('b59f7c'), smooth(.030, .004, np.abs(X - s) + .02 * (fbm(r, h, w, 8, 60) - .5)) * .7)
        return img
    return f
def board(k):
    out = {'a': [(-3.75, .10), (-3.52, .0), (3.40, .03), (3.75, .22), (3.55, .46), (3.72, .70), (3.60, .97), (-3.30, 1.0), (-3.68, .93), (-3.48, .62), (-3.74, .44)],
           'b': [(-3.62, .02), (1.1, .0), (1.35, .07), (1.7, .02), (3.62, .04), (3.75, .52), (3.58, .60), (3.70, .98), (-3.40, .96), (-3.75, .72), (-3.50, .50)],
           'c': [(-3.75, .06), (3.30, .0), (3.75, .30), (3.42, .50), (3.75, .84), (3.50, 1.0), (-.7, .97), (-1.0, .87), (-1.35, .98), (-3.64, .95), (-3.44, .40)]}[k]
    A = Atlas('board_' + k, [('wood', plank_cell({'a': '', 'b': 'b', 'c': 'c'}[k]), 52, edge('b8a586', '6b5842', .55)), ('nail', steel('4a4542', 8, rust=.7), 7, None)], size=(512, 64), seed=50 + ord(k))
    g = Geo(A, 'board_' + k); p = ccw(out); n = len(p); q = inset(p, .045); bow = lambda x: .0
    V = [(x, -.15, z) for x, z in p] + [(x, .085, z) for x, z in p] + [(x, .125, z) for x, z in q]; f = [((i, (i+1) % n, n+(i+1) % n, n+i), '') for i in range(n)] + [((n+i, n+(i+1) % n, 2*n+(i+1) % n, 2*n+i), 'e') for i in range(n)] + [(tuple(range(n))[::-1], ''), (tuple(2*n+i for i in range(n)), '')]
    g.shell(V, f, 'wood', grain='x', dens=68)
    for x, z in ((-3.28, .26), (-3.18, .74), (3.20, .24), (3.12, .76)):
        c = .055; V = [(x-c, .115, z-c), (x+c, .115, z-c), (x+c, .115, z+c), (x-c, .115, z+c), (x, .15, z)]; g.shell(V, [((0, 1, 2, 3), ''), ((0, 4, 1), ''), ((1, 4, 2), ''), ((2, 4, 3), ''), ((3, 4, 0), '')], 'nail', smooth=20)
    return dict(id='board_' + k, name='Barricade board ' + k.upper(), size=(7.5, .3, 1.0), budget=100, parts={'board_' + k: g}, pivots={}, asym={'a': 'notch in the +X end is deeper than in the -X end; nail heads on +Y', 'b': 'chip in the lower edge right of centre (+X); nail heads on +Y', 'c': 'chip in the upper edge left of centre (-X); nail heads on +Y'}[k])

# ================================================================= Barricade frame
def timber(seed_l='6e5638', d='2c2018'): return wood(d, seed_l, 1.8, .3, top=1.12, bot=.66, gloss=.04)
def barricade_frame():
    A = Atlas('barricade_frame', [('beam', timber('77603f'), 46, edge('b39a72', '5b4730', .5)), ('plank', timber('8a7c68', '3a3028'), 40, edge('b8aa90', '6b5e4c', .45)), ('red', paint('8b2f28', '7a6448', .42, .45, band=.03), 30, edge('b89a72', '7a2a24', .5)),
        ('cream', paint('b9ab84', '7a6448', .42, .5, band=.03), 28, edge('d6c9a2', '93845f', .5)), ('iron', steel('4d525b', 20, rust=.5), 22, edge('9aa0a8', '4d525b', .5)), ('flag', paint('a5372e', '5a2a22', .10, .5, band=0), 18, None), ('flag2', paint('c9b05a', '6a5a2a', .10, .5, band=0), 18, None)], seed=61)
    b = Geo(A, 'barricade_frame'); r = np.random.default_rng(6)
    # heavy inner posts and header give the clear 7 x 7 opening
    both(lambda s: b.box((s*3.875, 0, 3.98), (.71, .92, 7.96), 'beam', .07)); b.box((0, -.04, 7.40), (9.3, .92, .76), 'beam', .07); both(lambda s: b.box((s*7.72, 0, 3.55), (.52, .70, 7.10), 'beam', .06))
    # knee braces outside the opening, rails, iron straps
    for s in (-1, 1):
        for z in (1.25, 5.75): b.box((s*5.85, -.12, z), (3.5, .22, .46), 'beam')
        hs = [6.35, 6.85, 6.55, 7.05, 6.45]; ms = ['plank', 'red', 'plank', 'cream', 'plank'] if s < 0 else ['cream', 'plank', 'red', 'plank', 'plank']
        for i in range(5):
            x = 4.52 + .66*i; hh = hs[(i + (2 if s > 0 else 0)) % 5]; a = [(-.30, .06 + .1*r.random()), (.30, .06), (.30, hh - .22*r.random()), (.10, hh), (-.12, hh - .25*r.random()), (-.30, hh - .06)]
            b.extrude(a, .15, ms[i], M=fr(s*x, .07 + .025*(i % 2), 0) @ Rx(r.uniform(-1.2, 1.2)), smooth=30)
        M = T(s*5.86, .24, 3.5) @ Ry(s*37); b.box((0, 0, 0), (.44, .16, 5.6), 'beam', M=M)
        for z in (.55, 6.6): b.box((s*3.89, 0, z), (.78, .98, .20), 'iron')
    both(lambda s: [b.box((s*x, .44, 7.40), (.16, .07, .16), 'iron') for x in (3.68, 4.18)])
    # tattered bunting nailed to the header, kept above the 7.0 opening
    for i in range(7):
        x = -3.9 + 1.3*i; w_ = .56; y0, y1 = .455, .50; V = [(x - w_, y1, 7.99), (x + w_, y1, 7.99), (x + .06*(i % 3 - 1), y1, 7.12 + .14*(i % 2)), (x - w_, y0, 7.99), (x + w_, y0, 7.99), (x + .06*(i % 3 - 1), y0, 7.12 + .14*(i % 2))]
        b.shell(V, [((0, 1, 2), ''), ((5, 4, 3), ''), ((0, 3, 4, 1), ''), ((1, 4, 5, 2), ''), ((2, 5, 3, 0), '')], 'flag' if i % 2 == 0 else 'flag2', smooth=20)
    return dict(id='barricade_frame', name='Barricade frame', size=(16, 1, 8), budget=600, parts=dict(barricade_frame=b), pivots={}, opening=(7, 7), asym='planks, diagonal braces and bunting are on the +Y face (Roblox -Z); painted plank order differs left and right')

# ================================================================= Power switch
def gauge(r, h, w):
    X, Y = grid(h, w); d = np.hypot(X - .5, Y - .5); img = rgb(C('cfc39c'), h, w); ang = np.degrees(np.arctan2(.5 - Y, X - .5)); img = over(img, C('a8322a'), ((ang < 40) & (ang > -35) & (d > .30) & (d < .42)) * 1.0)
    img = over(img, C('1d1814'), ((np.abs((ang + 360) % 22.5 - 11.25) < 2.2) & (d > .30) & (d < .43) & (Y < .72)) * 1.0); nx, ny = -.62, -.78; t = (X - .5) * nx + (Y - .5) * ny; e = np.abs((X - .5) * -ny + (Y - .5) * nx); img = over(img, C('17120e'), ((t > -.05) & (t < .34) & (e < .022)) * 1.0); img = over(img, C('17120e'), smooth(.075, .055, d))
    return weather(r, img, '6a5a3a', .10, .5, 3)
def power_switch():
    A = Atlas('power_switch', [('green', paint('4f6b5c', '7a7468', .34, .45, band=.10, primer='7a4228'), 40, edge('a9ada4', '465f52', .5)), ('steel', steel('565c66', 20, rust=.36), 28, edge('aab0b8', '565c66', .5)), ('hazard', stripes('c9992a', '1f1d1a', 28, 1.0, under='77706a', chips=.30, top=1.1, bot=.75, band=.05), 26, edge('e6c873', '6a5a30', .5)),
        ('red', paint('a82a22', '3a1a14', .18, .4, band=.30), 26, edge('d98a6a', '8a231c', .5)), ('copper', brass('a8663a', 'f0b487', '4a2a1a', .5), 18, edge('f2bf96', '9a5c34', .6)), ('dark', flat('151312', .3), 10, None), ('slate', flat('34363a', .3, 1.1, .8), 18, None)], [('gauge', gauge, 54, 54), ('door', panel('4f6b5c', '7a7468', '2f3f36', .30, inset_=.05), 100, 54)], seed=71)
    b, l = Geo(A, 'Body'), Geo(A, 'Lever')
    b.box((0, -.26, 1.95), (2.44, .48, 3.50), 'green', .07, full=True); b.extrude([(-.50, 3.62), (.06, 3.62), (.12, 3.70), (-.16, 3.96), (-.50, 3.96)], 2.5, 'green', .04)
    b.box((0, -.24, .10), (2.1, .44, .20), 'steel', .03); F = -.10
    # hazard-striped surround and slate switch plate
    both(lambda s: b.box((s*1.0, .09+F, 1.95), (.28, .08, 3.20), 'hazard', dens=70)); both(lambda s: b.box((0, .09+F, 1.95 + s*1.48), (1.71, .08, .24), 'hazard', dens=70)); b.box((-.10, .075+F, 1.62), (1.46, .08, 2.20), 'slate')
    # clips: lower hinge, upper jaw
    for x in (-.44, .24):
        for z, h_ in ((1.02, .24), (2.32, .34)): both(lambda s: b.box((x + s*.085, .21+F, z), (.05, .24, h_), 'copper')); b.box((x, .15+F, z), (.26, .06, .30), 'copper')
        b.cyl(-.15, .15, .045, 'steel', 5, M=T(x, .15, 1.02) @ AX)
    # gauge and pilot lamp
    b.cyl(.08+F, .19+F, .30, 'steel', 13, .025, M=T(-.42, 0, 3.02)); b.cyl(.15+F, .20+F, .25, 'slate', 13, M=T(-.42, 0, 3.02), decal={'+y': 'gauge'}); b.lathe([(.10+F, .17), (.17+F, .17), (.17+F, .12), (.27+F, .11), (.34+F, 0)], 'red', 8, T(.42, 0, 3.02), tags=['steel', 'steel', '', ''])
    # conduit out of the top on the right-hand side
    b.cyl(0, .56, .11, 'steel', 7, M=T(.80, -.30, 3.44) @ UP)
    # lever: two knife blades, cross bar, red grip. Rest pose = OFF, leaning out of the jaws
    P = (-.10, .15, 1.02); M = T(*P) @ Rx(-7)
    for x in (-.34, .34): l.box((x, 0, .66), (.055, .11, 1.36), 'copper', M=M)
    l.box((0, .0, 1.36), (.94, .13, .20), 'slate', .03, M=M); l.box((0, .04, 1.52), (.12, .08, .24), 'steel', M=M)
    l.lathe([(-.42, .05), (-.40, .085), (0, .095), (.40, .085), (.42, .05)], 'red', 8, M @ T(0, .06, 1.68) @ AX, tags=['e', '', '', 'e'])
    return dict(id='power_switch', name='Power switch', size=(2.5, 1, 4), budget=800, parts=dict(Body=b, Lever=l), pivots=dict(Lever=dict(point=P, axis=(1, 0, 0), note='hinge line along X; rest pose is OFF (blades lean 7 degrees out of the jaws); turn the top toward the box by 7 degrees to close = ON, or swing it further out for a bigger OFF pose')), asym='pressure gauge at -X, red pilot lamp and roof conduit at +X')

# ================================================================= Wall-buy sign
def chalk(r, h, w):
    img = rgb(C('2f3a36'), h, w) * (.9 + .25 * fbm(r, h, w, 4, 6))[..., None]; sm = smooth(.45, .95, fbm(r, h, w, 3, 5)) * .28; img = over(img, C('b9beb4'), sm); img = over(img, C('d0d4c8'), .10 * scratches(r, h, w, 60, 20, 90, .35)); X, Y = grid(h, w); e = np.minimum(np.minimum(X, 1-X) * w / h, np.minimum(Y, 1-Y)); return img * (.62 + .38 * smooth(0, .12, e))[..., None]
def wallbuy_sign():
    A = Atlas('wallbuy_sign', [('frame', wood('3a2213', '8a5d34', 1.8, .4, top=1.12, bot=.68), 34, edge('c19a66', '5f3f24', .5)), ('red', paint('9a2f28', '5b3a24', .30, .4), 22, edge('d0a878', '82281f', .45)), ('brass', brass(amount=.5), 20, edge('ecd394', 'a67f38', .55)), ('dark', flat('1a1512', .3), 10, None), ('chalk', flat('d8d8cc', .1), 8, None)], [('board', chalk, 236, 130)], seed=81)
    b = Geo(A, 'wallbuy_sign'); b.box((0, -.05, 1.5), (4.6, .16, 2.6), 'dark', decal={'+y': 'board'})
    both(lambda s: b.box((0, -.03, 1.5 + s*1.36), (5.0, .24, .28), 'frame', .035, grain='x')); both(lambda s: b.box((s*2.36, -.035, 1.5), (.28, .22, 2.46), 'frame', .035, grain='z'))
    b.box((-.9, .10, .325), (1.5, .09, .06), 'frame'); b.box((-1.2, .10, .375), (.30, .045, .045), 'chalk')
    for sx in (-1, 1):
        for sz in (-1, 1): b.extrude(star(5, .135, .058), .07, 'brass', M=fr(sx*2.35, .115, 1.5 + sz*1.35), smooth=20)
    return dict(id='wallbuy_sign', name='Wall-buy sign', size=(5, .3, 3), budget=300, parts=dict(wallbuy_sign=b), pivots={}, asym='chalk ledge with a chalk stick below the board on the -X side', board=dict(centre=(0, .03, 1.5), size=(4.44, 2.44)))

# ================================================================= Gate
def sheet(r, h, w):
    X, Y = grid(h, w); img = steel('5a6068', 26, rust=.5, band=0, top=1.05, bot=.8)(r, h, w); k = np.sin(X * 2 * np.pi * 9); img = img * (1 + .20 * k)[..., None]; return weather(r, img, '4a3020', .26, .5, 18, rust='7a4222')
def poster(r, h, w):
    """torn show poster: sunburst, star and stripes, no words"""
    X, Y = grid(h, w); a = w / h; y = Y - .42; x = (X - .5) * a; m = smooth(-.12, .12, np.sin(np.arctan2(y, x) * 11)); img = base_cell('c9b27a', r, h, w); img = over(img, C('a3372c'), m * .9); img = over(img, C('d8c896'), smooth(.27, .25, np.hypot(x, y))); img = over(img, C('2c4c5c'), _poly_mask(h, w, star_pts(.5, .42, .22, .092, 5, a)))
    img = over(img, C('2c4c5c'), (Y > .80) * 1.0); img = over(img, C('d8c896'), ((Y > .84) & (Y < .89)) * 1.0); t = fbm(r, h, w, 5, 4) + .35 * (np.minimum(np.minimum(X, 1-X), np.minimum(Y, 1-Y)) < .05); return over(img, C('4b3d2e'), smooth(.76, .80, t))
def gate():
    A = Atlas('gate', [('beam', timber('77603f'), 44, edge('b39a72', '5b4730', .5)), ('plank', timber('8a7c68', '3a3028'), 40, edge('b8aa90', '6b5e4c', .45)), ('red', paint('8b2f28', '7a6448', .42, .45, band=.03), 34, edge('b89a72', '7a2a24', .5)), ('cream', paint('b9ab84', '7a6448', .42, .5, band=.03), 30, edge('d6c9a2', '93845f', .5)), ('blue', paint('3d6270', '7a6448', .42, .5, band=.03), 30, edge('a9a690', '35545f', .5)),
        ('iron', steel('4d525b', 20, rust=.5), 24, edge('9aa0a8', '4d525b', .5)), ('chain', steel('6d737c', 20, rust=.4), 18, edge('b5bbc2', '6d737c', .5)), ('brass', brass(amount=.6), 18, edge('ecd394', 'a67f38', .55)), ('dark', flat('16120f', .3), 10, None)], [('sheet', sheet, 200, 130), ('poster', poster, 92, 130)], size=512, seed=91)
    b = Geo(A, 'gate'); r = np.random.default_rng(9)
    for s in (-1, 1):
        # timber frame of each leaf
        b.box((s*5.74, -.04, 4.48), (.50, .90, 8.96), 'beam', .06); b.box((s*.30, 0, 4.20), (.44, .56, 8.3), 'beam', .05)
        for z in (.95, 7.55): b.box((s*3.02, -.12, z), (5.1, .34, .50), 'beam', grain='x')
        cs = ['plank', 'red', 'cream', 'plank', 'blue', 'plank', 'red'] if s < 0 else ['cream', 'plank', 'blue', 'plank', 'red', 'cream', 'plank']; w_ = 5.0 / 7
        for i in range(7):
            x = .52 + w_*(i + .5); h_ = 8.55 + .42*r.uniform(-1, 1); lo = .18 + .18*r.random(); hw = w_/2 - .02; a = [(-hw, lo), (hw, lo + .08*r.uniform(-1, 1)), (hw, h_ - .30*r.random())] + ([(hw*.2, h_)] if i % 2 else []) + [(-hw, h_ - .22*r.random())]
            b.extrude(a, .16, cs[i], M=fr(s*x, .13 + .015*(i % 2), 0) @ Rx(r.uniform(-.7, .7)), smooth=30)
        L = math.hypot(4.6, 6.1); b.box((0, 0, 0), (.42, .16, L), 'beam', M=T(s*3.02, .29, 4.25) @ Ry(s*37.0))
        for z in (1.7, 6.9): b.box((s*4.9, .24, z), (1.9, .10, .26), 'iron', grain='x'); b.box((s*5.80, .40, z), (.22, .16, .50), 'iron')
    # scrap nailed over the middle: corrugated sheet, a torn poster, a crooked plank
    b.box((-3.25, .355, 2.65), (3.2, .07, 2.1), 'iron', decal={'+y': 'sheet'}); b.box((0, 0, 0), (1.55, .05, 2.15), 'cream', M=T(2.55, .40, 5.65) @ Ry(-5), decal={'+y': 'poster'}); b.box((0, 0, 0), (3.6, .12, .52), 'plank', M=T(-2.6, .36, 5.9) @ Ry(8), grain='x')
    # chain and padlock across the meeting stiles
    pts = [(-.96, 4.62), (-.66, 4.40), (-.34, 4.25), (0, 4.20), (.34, 4.25), (.66, 4.40), (.96, 4.62)]; m = len(pts)
    for i, (x, z) in enumerate(pts):
        a = math.degrees(math.atan2(pts[min(i+1, m-1)][1] - pts[max(i-1, 0)][1], pts[min(i+1, m-1)][0] - pts[max(i-1, 0)][0])); M = T(x, .385, z) @ Ry(-a) @ Rx(90 if i % 2 == 0 else 25)
        b.sweep([(.24 * math.cos(2*math.pi*k/5), .13 * math.sin(2*math.pi*k/5), 0) for k in range(5)], ngon(3, .062), 'chain', M=M, closed=True, ref=(0, 0, 1), smooth=70, grain='x')
    b.box((0, .41, 3.66), (.56, .18, .56), 'brass', .04); b.sweep([(-.17, .41, 3.88), (-.17, .41, 4.10), (0, .41, 4.24), (.17, .41, 4.10), (.17, .41, 3.88)], ngon(4, .045, 45), 'chain', ref=(0, 1, 0)); b.box((0, .502, 3.64), (.08, .012, .18), 'dark')
    return dict(id='gate', name='Chained gate', size=(12, 1, 9), budget=800, parts=dict(gate=b), pivots={}, asym='corrugated sheet low on the -X leaf, torn poster high on the +X leaf, both on +Y')

DEFS = {**{k: (lambda k=k: perk_machine(k)) for k in PERKS}, 'lucky_dip': lucky_dip, **{'board_' + k: (lambda k=k: board(k)) for k in 'abc'}, 'barricade_frame': barricade_frame, 'power_switch': power_switch, 'wallbuy_sign': wallbuy_sign, 'gate': gate}
