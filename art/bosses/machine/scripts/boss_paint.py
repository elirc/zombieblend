"""The Grand Cacophony: rig table, texture atlas and small helpers (no bpy).
Blender axes: +Z up, +Y the way it faces, +X its right. Origin = ground under the hips. 1 unit = 1 stud."""
import math, os, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ART, 'weapons', 'scripts')); sys.path.insert(0, os.path.join(ART, 'props', 'scripts'))
from mm_geo import *
from mm_tex import *
from mm_tex import _poly_mask, _shade
from props import weather, base_cell, grid, lines, fr, harlequin

ID, NAME = 'grand_cacophony', 'The Grand Cacophony'
UPF = Rx(90) @ Ry(180)                      # lathe axis -> world +Z, lit side to the front
AX = Rz(-90)                                # lathe axis -> world +X

# ------------------------------------------------------------------ rig: name -> (parent, joint point in Blender axes)
HIP, KNEE, ANKLE = (1.50, 0.0, 4.65), (1.60, .28, 2.74), (1.66, -.12, 1.0)
SHOULDER, ELBOW, WRIST = (3.45, 0.0, 8.75), (3.95, -.15, 6.30), (4.02, .15, 3.95)
FURN = (0, 1.86, 6.40)                      # furnace centre on the cabinet's front skin
def mir(p, s): return (p[0] * s, p[1], p[2])
RIG = {
    'Pelvis': (None, (0, 0, 4.65)), 'Torso': ('Pelvis', (0, 0, 5.55)), 'Crown': ('Torso', (0, -.25, 9.95)), 'Jaw': ('Torso', (0, 1.55, 7.85)),
    'Armour_DoorR': ('Torso', (.84, 2.03, FURN[2])), 'Armour_DoorL': ('Torso', (-.84, 2.03, FURN[2])), 'Armour_Back': ('Torso', (0, -2.36, 8.95)),
}
for n_, s_ in (('R', 1), ('L', -1)):
    RIG.update({'UpperArm' + n_: ('Torso', mir(SHOULDER, s_)), 'Forearm' + n_: ('UpperArm' + n_, mir(ELBOW, s_)), 'Armour_Shoulder' + n_: ('Torso', mir(SHOULDER, s_)),
                'Thigh' + n_: ('Pelvis', mir(HIP, s_)), 'Shin' + n_: ('Thigh' + n_, mir(KNEE, s_)), 'Foot' + n_: ('Shin' + n_, mir(ANKLE, s_))})
RIG['Hammer'] = ('ForearmR', WRIST); RIG['Claw'] = ('ForearmL', mir(WRIST, -1))
RIG['ClawFingerA'] = ('Claw', (-4.45, .62, 3.12)); RIG['ClawFingerB'] = ('Claw', (-3.59, .62, 3.12)); RIG['ClawThumb'] = ('Claw', (-4.02, -.42, 3.12))
# glowing meshes ride rigidly on a part
GLOW = {k: 'Torso' for k in ('Glow_Eyes', 'Glow_Mouth', 'Glow_Bulbs', 'Glow_Weak_Furnace', 'Glow_Weak_Boiler', 'Glow_Weak_ValveR', 'Glow_Weak_ValveL')}

# ------------------------------------------------------------------ painted cells
BX, BZ0, BZ1 = 2.56, 5.60, 9.95             # cabinet half width and height range: the face is painted in these units
def face_cell(r, h, w):
    X, Y = grid(h, w); x = (X - .5) * 2 * BX; z = BZ1 - Y * (BZ1 - BZ0); a = np.abs(x)
    img = base_cell('7d2026', r, h, w, .14); img = img * (1 - .16 * (((x + 9) / .43) % 1 < .07))[..., None]
    ang = np.arctan2(z - FURN[2], x); d = np.hypot(x, z - FURN[2])
    img = over(img, C('b99a5c'), smooth(-.1, .1, np.sin(ang * 12)) * smooth(7.62, 7.50, z) * .62)                # sunburst behind the furnace
    img = over(img, C('d0a349'), lines(d - 1.10, .05)); img = over(img, C('120d0b'), smooth(1.06, .85, d) * .8)
    P = [(-2.30, 9.72), (-1.1, 9.78), (0, 9.45), (1.1, 9.78), (2.30, 9.72), (2.36, 8.7), (2.10, 7.9), (1.72, 7.55), (-1.72, 7.55), (-2.10, 7.9), (-2.36, 8.7)]
    W = _poly_mask(h, w, [(.5 + a_ / (2 * BX), (BZ1 - b_) / (BZ1 - BZ0)) for a_, b_ in P])                      # whiteface mask
    img = over(img, C('d3a44a'), np.clip(np.roll(W, 3, 0) + np.roll(W, -3, 0) + np.roll(W, 4, 1) + np.roll(W, -4, 1), 0, 1) * .95)
    cr = rgb(C('b9ab86'), h, w) * (1 + .22 * (fbm(r, h, w, 6, 8) - .5))[..., None]; img = over(img, cr, W)
    for s in (-1, 1):
        dx, dz = np.abs(x - s * 1.0), z - 9.16; img = over(img, C('1f6a6c'), smooth(0, .05, 1 - dx / .52 - np.abs(dz) / 1.02) * W)
        img = over(img, C('0e0f12'), smooth(0, .12, 1 - dx / .62 - np.abs(dz) / .72) * W * .95); img = over(img, C('b3382e'), smooth(.36, .33, np.hypot(x - s * 1.95, z - 8.42)) * .92)
    img = over(img, C('090706'), smooth(1.62, 1.55, a) * smooth(7.72, 7.80, z) * smooth(8.92, 8.84, z))
    for s in (-1, 1):                                                                                          # oily tears
        for x0, z1_, t in ((1.62, 7.70, .10), (1.84, 8.0, .06), (1.42, 8.2, .05), (2.05, 8.55, .035)): u = np.clip((9.25 - z) / (9.25 - z1_), 0, 1); img = over(img, C('0c0a09'), smooth(t, t * .4, np.abs(x - s * x0 - .03 * np.sin(z * 9))) * (1 - u) ** .5 * (z < 9.25) * .9)
    crz = np.abs(fbm(r, h, w, 9, 11, 3) - .5); img = over(img, C('5d4a35'), smooth(.012, .004, crz) * W * .75)   # craze lines
    img = over(img, C('0d0a09'), smooth(1.05, .1, a) * smooth(9.0, 7.2, z) * smooth(6.6, 7.3, z) * (.35 + .5 * fbm(r, h, w, 5, 5)))   # soot off the furnace
    return weather(r, _shade(img, 1.10, .70), '3c281c', .26, .7, 34)
def side_cell(r, h, w):
    img = harlequin('7d2026', '4c1216', 'c39a4c', '4a3022', 4, 6)(r, h, w); X, Y = grid(h, w); e = np.minimum(np.minimum(X, 1 - X) * w / h, np.minimum(Y, 1 - Y))
    img = over(img, base_cell('235e60', r, h, w), smooth(.085, .075, e)); img = over(img, C('c39a4c'), lines(e - .085, .012)); return weather(r, _shade(img, 1.05, .7), '4a3022', .24, .6, 14)
def shield_cell(r, h, w):
    X, Y = grid(h, w); x = (X - .5) * w / h; y = Y - .5; d = np.hypot(x, y); n = np.arctan2(y, x)
    img = base_cell('c8ba92', r, h, w); img = over(img, base_cell('8c2a28', r, h, w), smooth(-.12, .12, np.sin(n * 8)) * smooth(.24, .26, d)); img = over(img, C('8c2a28'), lines(d - .25, .022) * 1.2)
    img = over(img, C('23595c'), _poly_mask(h, w, star_pts(.5, .51, .21, .09, 5, w / h))); return weather(r, _shade(img, 1.05, .78), '56504c', .38, .55, 10)
def door_cell(r, h, w):
    X, Y = grid(h, w); x = (X - .5) * 2; y = (Y - .5) * 2; d = np.hypot(x, y); img = steel('454a52', 60, rust=.5, top=1.05, bot=.8, band=.05)(r, h, w)
    img = over(img, C('8f2a26'), smooth(.80, .78, d) * smooth(.52, .54, d) * .92); img = over(img, C('cda047'), lines(d - .80, .03) + lines(d - .53, .03))
    for k in range(16):
        a = 2 * math.pi * (k + .5) / 16; img = over(img, C('d9bf7a'), smooth(.055, .04, np.hypot(x - .66 * math.cos(a), y - .66 * math.sin(a)))); img = over(img, C('2a1a14'), lines(np.hypot(x - .665 * math.cos(a), y - .68 * math.sin(a)) - .065, .02) * .6)
    img = over(img, C('e0c078'), _poly_mask(h, w, star_pts(.5, .5, .24, .10))); img = over(img, C('120d0b'), smooth(.02, .0, np.abs(x)) * .8); return weather(r, img, '2b2624', .14, .3, 8)
def mallet_cell(r, h, w):
    X, Y = grid(h, w); d = np.hypot(X - .5, Y - .5) * 2; img = wood('2f1c10', '7a5230', 2, .3, top=1, bot=.9)(r, h, w); img = over(img, C('150e0a'), smooth(.93, .99, d))
    for hi, lo, c in ((.74, .71, '8f2a26'), (.49, .46, 'd2c196'), (.24, .21, '8f2a26')): img = over(img, C(c), smooth(hi, lo, d) * .87)
    return weather(r, over(img, C('1c130d'), .8 * scratches(r, h, w, 40, 6, 30, 1.5)), '3a2716', .34, .5, 0)
def toe_cell(r, h, w):
    img = brass(amount=.5, band=.1, top=1.05, bot=.75)(r, h, w); X, Y = grid(h, w)
    for k in range(5): img = over(img, C('2a1f10'), smooth(.075, .06, np.hypot((X - (.14 + .18 * k)) * w / h, Y - .22))); img = over(img, C('ecd394'), smooth(.05, .035, np.hypot((X - (.137 + .18 * k)) * w / h, Y - .21)))
    return weather(r, img, '3a2f22', .3, .7, 8)
def gauge_cell(r, h, w):
    X, Y = grid(h, w); x = (X - .5) * 2; y = (Y - .5) * 2; d = np.hypot(x, y); a = np.degrees(np.arctan2(-y, x)); img = rgb(C('cdbf98'), h, w); img = over(img, C('a42d2a'), lines(d - .70, .12) * ((a > -50) & (a < 40)))
    for k in range(11): t = math.radians(230 - 28 * k); img = over(img, C('1c1510'), smooth(.05, .02, np.abs(x * math.sin(t) + y * math.cos(t))) * (np.abs(d - .72) < .12) * ((x * math.cos(t) - y * math.sin(t)) > 0))
    t = math.radians(8); img = over(img, C('8f1f1c'), smooth(.07, .03, np.abs(x * math.sin(t) + y * math.cos(t))) * (d < .62) * ((x * math.cos(t) - y * math.sin(t)) > -.1)); return weather(r, over(img, C('1c1510'), smooth(.14, .1, d)), '6a5a48', .1, .4, 2)
def ember(r, h, w):
    n = fbm(r, h, w, 5, 40, 4); y = np.abs(np.linspace(-1, 1, h))[:, None]; img = C('fff0b0') + (C('ff8a1e') - C('fff0b0')) * np.clip(n * 1.2 + y * .4 - .25, 0, 1)[..., None]; return over(img, C('b8300c'), smooth(.62, .85, n) * .8)

def verdigris(p):
    def f(r, h, w): img = p(r, h, w); return over(img, C('4f7a66'), .55 * smooth(.66, .84, fbm(r, h, w, 4, 34)))
    return f
def eye_cell(r, h, w):
    X, Y = grid(h, w); x = (X - .5) * 2; y = (Y - .5) * 2; d = np.hypot(x, y); a = np.arctan2(y, x); img = rgb(C('ffe9a0'), h, w); img = over(img, C('ff9a1c'), smooth(.25, .62, d)); img = over(img, C('b32408'), smooth(.60, .98, d)); return over(img, C('7a1204'), smooth(.55, .95, d) * smooth(.62, .74, noise(r, h, w, 3, 3)) * .5 + .5 * smooth(.5, .9, d) * (np.abs(np.sin(a * 7 + d * 3)) < .10))
def atlas():
    A = Atlas(ID, [
        ('red', paint('741c22', '453026', .36, .75, band=.10, primer='2e1210'), 44, edge('b98a62', '7d2026', .45)), ('deep', paint('43131a', '56504c', .22, .4), 28, edge('8a7364', '43131a', .4)),
        ('cream', paint('b9aa80', '5a4430', .34, .8, band=.08, primer='6a3e28'), 34, edge('ecdfb8', 'b3a37c', .5)), ('teal', paint('215557', '44362a', .34, .7, band=.10), 34, edge('9ab0a0', '235e60', .45)),
        ('iron', steel('3a3e46', 44, rust=.40, band=.26), 50, edge('9aa1aa', '3a3e46', .5)), ('steel', steel('5c636d', 40, rust=.26, band=.34, top=1.3), 40, edge('c4cad0', '5c636d', .55)),
        ('brass', verdigris(brass('8c6a2c', 'dcbc74', '35290f', .78, top=1.16, bot=.46)), 44, edge('e6cb86', '8f6c30', .55)), ('wood', wood('2b190e', '7a4f2a', 3.0, .4), 36, edge('b58a5a', '4a2d18', .5)), ('ivory', paint('cdbd8c', '6e5632', .32, .9, band=.0, top=1.0, bot=.55, scr=30), 22, edge('f4ecd2', 'c0b088', .6)),
        ('leather', rubber('3d2a22', 1.3, .55), 30, edge('80604c', '3d2a22', .5)), ('dark', flat('0f0c0b', .3), 10, None), ('glow', ember, 34, None), ('lamp', glow('fff2c0', 'ffb347'), 18, None)],
        [('face', face_cell, 420, 356), ('side', side_cell, 280, 356), ('shield', shield_cell, 200, 220), ('gauge', gauge_cell, 96, 96), ('door', door_cell, 164, 164), ('mallet', mallet_cell, 164, 164), ('toe', toe_cell, 200, 90), ('eye', eye_cell, 120, 120)], size=1024, seed=71)
    x0, y0, x1, y1 = A.cells['door']; m = (x0 + x1) // 2; A.cells['doorR'] = (m, y0, x1, y1); A.cells['doorL'] = (x0, y0, m, y1); return A

# ------------------------------------------------------------------ helpers
def along(p, q, front=(0, 1, 0)):
    """lathe frame: axis from p to q, lit side towards `front`. Returns (matrix, length)."""
    p, q = np.array(p, float), np.array(q, float); d = q - p; L = np.linalg.norm(d); y = d / L; z = np.array(front, float); z = z - y * (z @ y)
    if np.linalg.norm(z) < 1e-6: z = np.array((0, 0, 1.0)); z = z - y * (z @ y)
    if np.linalg.norm(z) < 1e-6: z = np.array((1.0, 0, 0)); z = z - y * (z @ y)
    z /= np.linalg.norm(z); m = np.eye(4); m[:3, 0] = np.cross(y, z); m[:3, 1] = y; m[:3, 2] = z; m[:3, 3] = p; return m, L
def rod(g, p, q, r, mat, n=8, r2=None, ch=0.0, **kw): M, L = along(p, q); g.cyl(0, L, r, mat, n, ch, M=M, r2=r2, **kw)
def turned(g, p, q, prof, mat, n=10, tags=None, front=(0, 1, 0), **kw):
    """lathe between two points; prof heights are 0..1 of the length"""
    M, L = along(p, q, front); g.lathe([(t * L, r) for t, r in prof], mat, n, M, tags=tags, grain='y', **kw)
def rivet(g, p, n, r=.06, mat='brass'): M, _ = along(p, np.array(p) + np.array(n, float), (0, 0, 1)); g.lathe([(-.02, r), (r * .45, r * .8), (r * .8, 0)], mat, 5, M, grain='y')
def drum(g, x0, x1, c, r, mat, n=12, ch=.07, cap=None):
    """big pin drum, axis X; cap = 1, -1 or 'both' adds a brass hub"""
    g.lathe([(x0, r - ch), (x0 + ch, r), (x1 - ch, r), (x1, r - ch)], mat, n, T(0, c[1], c[2]) @ AX, tags=['e', '', 'e'])
    for x, d in ((x0, -1), (x1, 1)):
        if cap in ('both', d): g.lathe([(0, r * .52), (.07, r * .46), (.10, r * .22), (.16, r * .20), (.18, 0)], 'brass', 7, T(x - .02 * d, c[1], c[2]) @ (AX if d > 0 else Rz(90)), tags=['', 'e', '', 'e'])
def prism(rings, c=.18):
    """rings of a chamfered box along Z: (z, half width, y back, y front)"""
    return [[(px, (yb + yf) / 2 + py, z) for px, py in rrect(2 * hw, yf - yb, min(c, hw * .5))] for z, hw, yb, yf in rings]
