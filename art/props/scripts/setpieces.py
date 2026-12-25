"""Boss-fight set pieces: cage wagon, drop gate, destructible cover (whole / wrecked), boss reward crate.
Origin = ground centre, usable front = +Y, 1 unit = 1 stud. Same dict format as props.py."""
from props import *
from props import _poly_mask, _shade
UPF = Rx(90) @ Ry(180)                      # lathe axis -> world +Z, lit side to the front

def along(p, q, front=(0, 1, 0)):
    p, q = np.array(p, float), np.array(q, float); d = q - p; L = np.linalg.norm(d); y = d / L; z = np.array(front, float); z = z - y * (z @ y)
    if np.linalg.norm(z) < 1e-6: z = np.array((0, 0, 1.0)); z = z - y * (z @ y)
    z /= np.linalg.norm(z); m = np.eye(4); m[:3, 0] = np.cross(y, z); m[:3, 1] = y; m[:3, 2] = z; m[:3, 3] = p; return m, L
def bar(g, p, q, r, mat='iron', n=5, **kw): M, L = along(p, q); g.cyl(0, L, r, mat, n, M=M, **kw)

# ================================================================= Cage wagon
def wheel_cell(r, h, w):
    X, Y = grid(h, w); x, y = (X - .5) * 2, (Y - .5) * 2; d = np.hypot(x, y); a = np.arctan2(y, x); n = 12; k = np.abs(((a / (2 * math.pi) * n) % 1) - .5) * 2
    img = base_cell('a3352b', r, h, w); img = over(img, base_cell('d1a548', r, h, w), smooth(.62, .70, k) * smooth(.80, .77, d)); img = over(img, C('e3d3a4'), smooth(.93, .97, k) * smooth(.76, .72, d))
    img = over(img, C('2a1712'), lines(d - .80, .035)); img = over(img, base_cell('8f2a26', r, h, w), smooth(.80, .83, d)); img = over(img, C('d1a548'), lines(d - .90, .03)); img = over(img, C('8f2a26'), smooth(.30, .27, d)); img = over(img, C('d1a548'), lines(d - .30, .035)); return weather(r, _shade(img, 1.08, .8), '4a3022', .30, .6, 6)
def skirt_cell(r, h, w):
    X, Y = grid(h, w); a = w / h; img = base_cell('7d2026', r, h, w); e = np.minimum(np.minimum(X, 1 - X) * a, np.minimum(Y, 1 - Y)); img = over(img, base_cell('235e60', r, h, w), smooth(.17, .15, e)); img = over(img, C('d1a548'), lines(e - .17, .035))
    u = (X * a) % 2.2 - 1.1; v = Y - .5                                   # running scrolls
    for s in (-1, 1): d = np.hypot(u - s * .52, v); img = over(img, C('d1a548'), lines(d - .20, .045) * (e > .2)); img = over(img, C('d1a548'), smooth(.075, .05, d) * (e > .2))
    img = over(img, C('d1a548'), lines(v - .16 * np.sin(u * 2.85), .045) * (e > .22)); return weather(r, _shade(img, 1.1, .75), '4a3022', .26, .6, 14)
def back_cell(r, h, w): return sunburst('7d2026', 'cbbb90', 'd1a548', '4a3022', 14)(r, h, w)
def warn_cell(r, h, w):
    X, Y = grid(h, w); a = w / h; img = base_cell('d8b04c', r, h, w); m = smooth(-.1, .1, np.sin((X * a + Y * .8) * 9)); img = over(img, C('17130f'), m); e = np.minimum(np.minimum(X, 1 - X) * a, np.minimum(Y, 1 - Y)); img = over(img, C('8f2a26'), smooth(.12, .10, e))
    # a snarling hound's jaw: two rows of teeth, no words needed
    c = smooth(.30, .28, np.abs(Y - .5)) * smooth(.95, .92, np.abs(X - .5) * a); img = over(img, C('17100e'), c)
    t = np.abs(((X * a / .19) % 1) - .5) * 2; img = over(img, C('e8dcb4'), c * ((Y - .24 < (1 - t) * .20) | (.76 - Y < (1 - t) * .20))); return weather(r, img, '4a3022', .22, .5, 4)

def cage_wagon():
    A = Atlas('cage_wagon', [('red', paint('7d2026', '4a3022', .28, .45, band=.08), 34, edge('c9a06a', '7d2026', .5)), ('cream', paint('c8ba92', '6a5238', .28, .5, band=.06), 28, edge('ecdfb8', 'b3a37c', .5)), ('teal', paint('235e60', '4a3a2c', .28, .45), 24, edge('9ab0a0', '235e60', .45)),
        ('iron', steel('3f434b', 30, rust=.46, band=.26), 34, edge('a2a8b0', '3f434b', .5)), ('brass', brass(amount=.6), 28, edge('ecd394', 'a67f38', .55)), ('wood', wood('23150c', '6a4527', 2.6, .3), 34, edge('a57c50', '3f2614', .5)), ('dark', flat('120e0b', .3), 8, None)],
        [('skirt', skirt_cell, 380, 56), ('warn', warn_cell, 130, 56), ('back', back_cell, 200, 224), ('wheel', wheel_cell, 176, 176), ('straw', straw, 120, 176)], size=512, seed=81)
    b, d = Geo(A, 'Body'), Geo(A, 'Door'); hw, y0, y1, zf, zt = 2.45, -5.7, 5.7, 1.62, 7.95
    # low-slung chassis: floor, painted skirts, axles and sunburst wheels
    b.box((0, 0, zf - .14), (4.84, 11.2, .28), 'wood', decal={'+z': 'straw'}); both(lambda s: b.box((s * 2.50, 0, 1.36), (.18, 11.2, .80), 'red', .03, decal={'+x': 'skirt', '-x': 'skirt'})); [b.box((0, y, 1.36), (4.9, .18, .80), 'red', decal={'+y': 'skirt', '-y': 'skirt'}) for y in (5.62, -5.62)]
    for y in (-3.55, 3.55):
        b.box((0, y, 1.0), (5.0, .30, .26), 'iron')
        for s in (-1, 1): M = T(s * 2.64, y, 1.36) @ (AX if s > 0 else Rz(90)); b.lathe([(0, 1.30), (.05, 1.36), (.31, 1.36), (.36, 1.30)], 'iron', 14, M, tags=['e', '', 'e'], decal={'+y': 'wheel'}); b.lathe([(.34, .30), (.48, .24), (.60, 0)], 'brass', 6, M, tags=['', ''])
    # corner posts: turned and gilded; back wall is a painted panel
    for sx in (-1, 1):
        for y in (y0 + .2, y1 - .2): b.lathe([(0, .26), (.44, .15), (3.0, .15), (3.12, .24), (3.36, .15), (5.95, .15), (6.04, .27), (6.28, .27)], 'brass', 6, T(sx * 2.32, y, zf) @ UPF, tags=['', 'red', '', '', 'red', 'e', ''], grain='y')
    b.box((0, y0 + .16, (zf + zt) / 2), (4.4, .16, zt - zf), 'red', decal={'-y': 'back', '+y': 'back'}); [b.box((0, y0 + .16, z), (4.5, .26, .18), 'iron') for z in (3.2, 6.2)]
    # side bars; three on its right have been bent outwards from the inside
    ys = np.linspace(y0 + .85, y1 - .85, 9)
    for s in (-1, 1):
        for k, y in enumerate(ys):
            if s > 0 and k in (4, 5, 6): bow = {4: -.34, 5: .10, 6: .42}[k]; b.sweep([(s * 2.32, y, zf), (s * 2.40, y + bow * .5, 3.3), (s * 2.70, y + bow, 4.5), (s * 2.42, y + bow * .5, 5.9), (s * 2.32, y, zt)], ngon(5, .085), 'iron', smooth=60)
            else: bar(b, (s * 2.32, y, zf), (s * 2.32, y, zt), .085)
        b.box((s * 2.32, 0, 2.35), (.20, 11.0, .16), 'iron'); b.box((s * 2.32, 0, 7.10), (.20, 11.0, .16), 'iron')
    # roof: cornice, arched deck, scalloped crest boards, finials
    b.box((0, 0, zt + .16), (5.3, 11.7, .34), 'cream', .05); R = []
    for y in (-5.7, 5.7): R.append([(-2.5, y, zt + .30), (2.5, y, zt + .30), (2.5, y, zt + .50), (1.5, y, zt + .92), (0, y, zt + 1.08), (-1.5, y, zt + .92), (-2.5, y, zt + .50)])
    b.loft(R, 'red', grain='y', smooth=20)
    for sg in (-1, 1): b.extrude([(-2.55, zt + .28), (2.55, zt + .28), (2.62, zt + .75), (2.1, zt + .80), (1.7, zt + 1.12), (.95, zt + 1.18), (.55, zt + 1.62), (0, zt + 1.72), (-.55, zt + 1.62), (-.95, zt + 1.18), (-1.7, zt + 1.12), (-2.1, zt + .80), (-2.62, zt + .75)], .20, 'teal', .04, M=T(0, sg * 5.78, 0) @ facing((0, 1, 0)) @ S(1, -1, 1)); b.extrude([(a, c + zt + .98) for a, c in star(5, .50, .21)], .14, 'brass', M=T(0, sg * 5.92, 0) @ facing((0, 1, 0)))
    for s in (-1, 1):
        n = 8; w = 11.2 / n; b.extrude([(-5.6, zt + .30), (5.6, zt + .30)] + [q for i in range(n) for q in ((5.6 - i * w - .02, zt + .52), (5.6 - (i + .5) * w, zt + .86))] + [(-5.6, zt + .52)], .12, 'red', x=s * 2.60)
        for y in (-5.55, 5.55): b.lathe([(0, .24), (.18, .12), (.34, .24), (.70, 0)], 'brass', 6, T(s * 2.45, y, zt + .33) @ UPF, tags=['', '', ''], grain='y')
    # tow bar at the back, hinge lugs and door frame at the front
    b.box((0, -6.05, 1.10), (.34, .84, .26), 'iron', .04); b.lathe([(-.05, .24), (.05, .24)], 'iron', 8, T(0, -6.44, 1.10) @ Rx(90)); b.box((0, y1 - .10, zt - .12), (4.4, .22, .26), 'iron'); [b.box((2.10, y1 + .02, z), (.24, .24, .30), 'brass') for z in (2.3, 4.8, 7.2)]
    # door: barred leaf hinged on its right, crossed straps, a plate that tells you what is inside, a snapped padlock hasp
    yd = y1 + .10; [d.box((x, yd, 4.70), (.20, .20, 5.90), 'iron') for x in (-1.98, 1.98)]; [d.box((0, yd, z), (4.10, .15, .20), 'iron') for z in (1.82, 5.4, 7.58)]
    for k in range(6): x = -1.42 + .568 * k; bar(d, (x, yd, 1.82), (x, yd, 7.58), .075)
    d.box((0, yd + .08, 3.42), (3.3, .14, 1.42), 'cream', .03, decal={'+y': 'warn'}); d.box((-1.98, yd + .16, 4.6), (.44, .22, .60), 'brass', .04); d.ring(.17, ngon(5, .045), 'iron', 8, M=T(-1.98, yd + .30, 4.18) @ Rz(-90), sz=1.3)
    return dict(id='cage_wagon', name='Circus cage wagon', size=(6.48, 12.82, 9.67), budget=2500, centre_tol=.3, parts=dict(Body=b, Door=d), asym='door hinges on its right (+X, Roblox +X); the bent-out bars are on the +X side; tow bar at the back',
        pivots={'Door': dict(point=(2.10, yd, 4.70), axis=(0, 0, 1), note='vertical hinge line; a NEGATIVE angle about Roblox +Y swings the free edge outwards (towards -Z), about 115 degrees to fully open')},
        inside=dict(centre=(0, .1, (zf + 7.4) / 2), size=(4.3, 10.9, 7.4 - zf)), doorway=dict(width=3.78, height=5.66, floor=zf), notes='Interior fits a hound 9 long, 5.5 tall, 3.5 wide, facing out of the door (-Z). The floor is 1.62 studs above the ground.')

# ================================================================= Arena drop gate
def shutter_cell(r, h, w):
    X, Y = grid(h, w); a = w / h; img = np.zeros((h, w, 3)); n = 12
    for i in range(n): xa, xb = w * i // n, w * (i + 1) // n; q = np.transpose(wood('22150c', '6b4728', 1.6, .3, top=1, bot=.9)(r, xb - xa, h), (1, 0, 2)); img[:, xa:xb] = q * (.82 + .3 * r.random()); img[:, xb-2:xb] *= .25
    d = np.hypot((X - .5) * a, Y - .48); red = base_cell('8f2a26', r, h, w); cr = base_cell('c8ba92', r, h, w); an = np.arctan2(Y - .48, (X - .5) * a); burst = smooth(-.1, .1, np.sin(an * 10)); img = over(img, red + (cr - red) * burst[..., None], smooth(.36, .35, d) * .88)
    img = over(img, C('d1a548'), lines(d - .355, .014)); img = over(img, C('1c120d'), smooth(.205, .20, d) * .9); img = over(img, C('d1a548'), _poly_mask(h, w, star_pts(.5, .485, .185, .078, 5, a))); return weather(r, _shade(img, 1.05, .75), '2c1b10', .30, .6, 26)
def arena_gate():
    A = Atlas('arena_gate', [('iron', steel('3f434b', 30, rust=.48, band=.26), 40, edge('a2a8b0', '3f434b', .5)), ('stripe', stripes('8f2a26', 'c8ba92', 46, 1.0, under='4a3022', chips=.28, band=.05), 40, edge('ecdfb8', '8f2a26', .5)), ('wood', wood('22150c', '6b4728', 2.6, .3), 34, edge('a57c50', '3f2614', .5)), ('brass', brass(amount=.6), 24, edge('ecd394', 'a67f38', .55)), ('dark', flat('120e0b', .3), 8, None)],
        [('shutter', shutter_cell, 500, 330)], size=512, seed=82)
    g = Geo(A, 'arena_gate'); W = 11.98
    g.box((0, 0, 4.55), (11.3, .46, 7.5), 'wood', decal={'+y': 'shutter', '-y': 'shutter'})
    both(lambda s: g.box((s * 5.74, 0, 4.62), (.50, .92, 8.6), 'iron', .08, full=True)); g.box((0, 0, 8.58), (11.4, .90, .74), 'stripe', .08); g.box((0, 0, .92), (11.4, .80, .44), 'iron', .07)
    for z in (2.9, 6.3): g.box((0, 0, z), (11.2, .66, .34), 'iron', .05)
    for x in (-3.0, 3.0): g.box((x, 0, 4.6), (.36, .72, 7.3), 'iron', .05)
    for x in np.linspace(-5.1, 5.1, 9): g.loft([[(x + a * k, c * k, z) for a, c in rrect(.62, .56, .12)] for z, k in ((.80, 1.0), (.42, .72), (0, .10))], 'iron', grain='z', smooth=20)      # teeth
    for z in (2.9, 6.3):
        for x in (-4.6, -1.5, 1.5, 4.6):
            for s in (-1, 1): g.lathe([(0, .17), (.08, .15), (.14, 0)], 'brass', 5, T(x, s * .32, z) @ (np.eye(4) if s > 0 else Rz(180)))
    for s in (-1, 1): g.box((s * 3.0, 0, 9.0), (.70, .40, .30), 'iron', .05); g.ring(.26, ngon(5, .09), 'iron', 8, M=T(s * 3.0, 0, 9.28))                                              # lifting eyes
    g.box((5.05, .42, 7.45), (.62, .24, .62), 'brass', .04)                                                                                                                      # latch box: only on the +X side of the front
    return dict(id='arena_gate', name='Arena drop gate', size=(W, 1.0, 9.63), budget=1200, parts=dict(arena_gate=g), asym='brass latch box high on the +X side of the front (+Y, Roblox -Z)', pivots={},
        notes='Drops straight down into a 12-wide opening. Rest pose = closed, teeth on the ground. Raise it at least 9.7 studs to clear a 9-tall opening. Fall fast (about 0.35 s), then a short bounce of 0.25 studs.')

# ================================================================= Destructible cover: a milk-bottle stall counter
def counter_cell(r, h, w):
    X, Y = grid(h, w); a = w / h; img = np.zeros((h, w, 3)); n = 14
    for i in range(n): xa, xb = w * i // n, w * (i + 1) // n; img[:, xa:xb] = base_cell(('8f2a26', 'c8ba92')[i % 2], r, h, xb - xa); img[:, xb-1:xb] *= .35
    img = over(img, base_cell('235e60', r, h, w), smooth(.80, .82, Y)); img = over(img, C('d1a548'), lines(Y - .81, .012)); d = np.hypot((X - .5) * a, Y - .42); img = over(img, C('d1a548'), smooth(.33, .32, d)); img = over(img, base_cell('235e60', r, h, w), smooth(.30, .29, d)); img = over(img, C('e6d7a8'), _poly_mask(h, w, star_pts(.5, .43, .24, .10, 5, a))); return weather(r, _shade(img, 1.08, .76), '4b3522', .30, .6, 20)
def sack_cell(r, h, w):
    X, Y = grid(h, w); img = base_cell('8f7d58', r, h, w, .16) * (1 + .10 * np.sin(X * w * 1.6) * np.sin(Y * h * 1.6))[..., None]; img = over(img, C('5c4c32'), smooth(.55, .9, fbm(r, h, w, 3, 5)) * .6); return _shade(img, 1.12, .62)
def _stall_atlas(name, seed):
    return Atlas(name, [('red', paint('8f2a26', '6d5237', .30, .45, band=.06), 32, edge('c9a97c', '7a2a24', .5)), ('cream', paint('c8ba92', '6d5237', .30, .5, band=.06), 32, edge('ecdfb8', 'b3a37c', .5)), ('teal', paint('235e60', '4a3a2c', .28, .45), 24, edge('9ab0a0', '235e60', .45)), ('wood', wood('2a1a0f', '7a522e', 2.6, .35), 38, edge('b58a5a', '4a2d18', .5)),
        ('raw', wood('6a4a28', 'c09a62', 2.2, .2, top=1.1, bot=.75), 24, edge('dcbc88', 'a07a48', .5)), ('iron', steel('454a52', 24, rust=.45), 24, edge('a2a8b0', '454a52', .5)), ('milk', paint('d9d0b4', '8a7a58', .14, .4, band=.22), 22, None), ('sack', sack_cell, 44, None), ('dark', flat('120e0b', .3), 8, None)], [('counter', counter_cell, 480, 200)], size=512, seed=seed)
def sack(g, c, s, yaw=0, tilt=0):
    """sandbag: a pinched pillow"""
    R = []; hx, hy, hz = s
    for x, k in ((-1, .45), (-.70, .98), (.70, .98), (1, .45)): R.append([(x * hx, a, b) for a, b in oval(hy * k, hz * (k ** .5) * .98, 6, 2.4, 0)])
    g.loft(R, 'sack', M=T(*c) @ Rz(yaw) @ Ry(tilt), grain='x', smooth=70)
def milk(g, p, q=(0, 0, 1), s=1.0): M, _ = along(p, np.array(p) + np.array(q, float), (0, 1, 0) if abs(q[2]) > .5 else (0, 0, 1)); g.lathe([(0, .19*s), (.36*s, .20*s), (.52*s, .10*s), (.62*s, .10*s), (.72*s, .12*s)], 'milk', 6, M, tags=['', '', '', 'red'], grain='y')

def cover_stall():
    A = _stall_atlas('cover_stall', 83); g = Geo(A, 'cover_stall')
    g.box((0, .55, 1.95), (7.6, .30, 3.3), 'cream', decal={'+y': 'counter', '-y': 'counter'}); both(lambda s: g.box((s * 3.72, -.12, 1.95), (.26, 1.60, 3.5), 'red', .04)); g.box((0, 0, 3.78), (8.0, 2.05, .26), 'wood', .05); g.box((0, .99, 3.60), (7.9, .12, .34), 'teal', .02); g.box((0, -.20, 1.75), (7.2, 1.2, .16), 'wood')
    both(lambda s: g.box((s * 1.9, -.62, 1.85), (.22, .22, 3.6), 'wood')); g.box((0, .74, .26), (7.7, .16, .34), 'teal', .03)
    for i, (x, z) in enumerate(((-.48, 0), (0, 0), (.48, 0), (-.24, .72), (.24, .72))): milk(g, (x + 2.0, -.15, 3.91 + z))                                                      # bottle pyramid off-centre, on +X
    for x, y, a in ((-2.75, 1.16, 3), (-.92, 1.20, -4), (.92, 1.16, 2), (2.75, 1.18, -2)): sack(g, (x, y - .12, .345), (.94, .46, .34), a)
    for x, y, a in ((-1.85, 1.06, -3), (0, 1.08, 3), (1.85, 1.06, 4)): sack(g, (x, y - .10, .94), (.94, .43, .32), a)
    return dict(id='cover_stall', name='Bottle stall (cover, whole)', size=(8.0, 2.55, 5.35), budget=800, parts=dict(cover_stall=g), centre_tol=.45, asym='milk-bottle pyramid stands right of centre (+X) on the counter; sandbags are on the +Y face (Roblox -Z)', pivots={}, notes='Counter top is 3.91 studs high: a standing 5-stud player shoots over it, a crouched one is hidden. Swap for cover_stall_wrecked at the same CFrame.')
def cover_stall_wrecked():
    A = _stall_atlas('cover_stall_wrecked', 83); g = Geo(A, 'cover_stall_wrecked')
    # stumps of the front panel, snapped at different heights
    for x0, x1, zz in ((-3.75, -2.2, (1.30, .72, 1.75, 1.05, 1.55)), (-1.5, .4, (.52, .95, .40, .80, .46)), (1.7, 3.75, (.70, 1.55, .98, 2.10, 1.62))):
        n = len(zz); g.extrude([(x0, .30), (x1, .30)] + [(x1 + (x0 - x1) * k / (n - 1), zz[n - 1 - k]) for k in range(n)], .28, 'cream', M=fr(0, .55, 0), decal={'+x': 'counter'})
    g.box((3.70, -.12, 1.0), (.26, 1.5, 1.7), 'red', .04); g.box((0, .74, .26), (7.7, .16, .34), 'teal', .03)
    # broken counter top: two slabs that fell across the wreck
    def slab(M, L, z): g.extrude([(-L/2, -.95), (L/2, -.98), (L/2 + .30, -.45), (L/2 - .10, -.10), (L/2 + .42, .30), (L/2 + .05, .98), (-L/2, .95)], .22, 'wood', M=M @ facing((0, 0, 1), up=(0, 1, 0)))
    slab(T(-1.75, .05, 1.0) @ Rx(-12) @ Ry(17) @ Rz(180), 3.4, 0); slab(T(2.05, -.15, .92) @ Rx(24) @ Ry(-9), 3.0, 0)
    for p, q, r_, m in (((-3.3, 1.35, .15), (-1.1, 1.50, .24), .13, 'raw'), ((-.6, 1.15, .22), (1.5, 1.40, .95), .12, 'red'), ((2.2, 1.30, .22), (3.7, .95, .60), .12, 'raw'), ((-.2, -.9, .20), (.50, -.2, 1.90), .13, 'raw'), ((-3.55, -.7, .20), (-2.9, -.9, 1.5), .13, 'red'), ((-1.9, -1.0, .14), (-.5, -.75, .16), .10, 'cream'), ((1.1, -1.0, .13), (3.1, -.85, .15), .10, 'raw')): M, L = along(p, q); g.extrude([(0, -r_), (L, -r_ * .5), (L + .22, r_ * .2), (L, r_), (0, r_)], .30, m, M=M)
    for x, y, z, a, t in ((-2.6, 1.02, .31, 14, 0), (1.05, 1.10, .31, -18, 0), (3.0, .98, .31, 9, 0), (.1, .42, .66, 40, -14)): sack(g, (x, y - .10, z), (.90, .46, .30), a, t)
    milk(g, (-.5, 1.42, .22), (1, .3, 0)); milk(g, (2.55, -1.05, .32), (-.6, 1, 0)); milk(g, (1.75, .15, .95), (.2, .1, 1))
    return dict(id='cover_stall_wrecked', name='Bottle stall (cover, wrecked)', size=(7.9, 2.9, 2.1), budget=800, size_tol=.3, centre_tol=.45, parts=dict(cover_stall_wrecked=g), asym='the tallest stump and the surviving red end panel are on +X', pivots={}, notes='Same origin and footprint as cover_stall. Tallest point about 2.1 studs, so it no longer hides a player.')

# ================================================================= Boss reward crate
def vault_cell(col='7e6a34', gem='191a20'):
    def f(r, h, w):
        X, Y = grid(h, w); a = w / h; img = steel(col, 40, rust=.20, top=1.05, bot=.8, band=.05, blotch=.25)(r, h, w); e = np.minimum(np.minimum(X, 1 - X) * a, np.minimum(Y, 1 - Y)); img = over(img, base_cell(gem, r, h, w), smooth(.10, .115, e) * .96); img = over(img, C('d9b04e'), lines(e - .10, .018) + lines(e - .15, .009))
        x, y = np.abs(X - .5) * a, np.abs(Y - .5); H = .5 * a                                                                                                          # gilded corner scrolls
        for cx, cy, q in ((H - .27, .23, .085), (H - .43, .28, .05), (H - .22, .10, .045)): dd = np.hypot(x - cx, y - cy); img = over(img, C('d9b04e'), lines(dd - q, .018)); img = over(img, C('d9b04e'), smooth(.03, .015, dd))
        return weather(r, _shade(img, 1.1, .78), '15161a', .16, .45, 6, rust='4a2a18')
    return f
def boss_crate():
    A = Atlas('boss_crate', [('black', steel('23252b', 26, rust=.16, band=.30), 40, edge('9298a2', '23252b', .5)), ('gold', brass('b88a34', 'ffe6a0', '5a4520', .40, band=.44), 40, edge('fff0bc', 'b88a34', .7)), ('velvet', paint('5e1420', '3a0c14', .10, .35, band=.10, scr=2), 30, edge('8a2a38', '5e1420', .4)), ('dark', flat('0f0c0b', .3), 8, None), ('glow', glow('fff4c4', 'ffc24a'), 30, None)],
        [('front', vault_cell(), 260, 160), ('side', vault_cell(), 200, 160), ('lid', vault_cell(), 260, 110)], size=512, seed=85)
    b, l, g = Geo(A, 'Body'), Geo(A, 'Lid'), Geo(A, 'Glow'); hw, hd, z0, H = 2.35, 1.72, .52, 2.95
    # strongbox: black iron tub on lion-heavy gold feet
    o = lambda k, z: [(x * (hw + k), y * (hd + k), z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; V = o(-.14, z0) + o(0, H) + o(-.24, H) + o(-.24, 1.3); f = [((3, 2, 1, 0), 'dark')]
    for k in range(4): j = (k + 1) % 4; f += [((k, j, 4 + j, 4 + k), ''), ((4 + k, 4 + j, 8 + j, 8 + k), 'e'), ((8 + k, 8 + j, 12 + j, 12 + k), 'velvet')]
    f.append(((12, 13, 14, 15), 'velvet')); b.shell(V, f, 'black', decal={'+y': 'front', '-y': 'front', '+x': 'side', '-x': 'side'})
    b.loft([[(x, y, z0 + .10 + dz) for x, y, _ in o(.06 - q, 0)] for dz, q in ((-.15, .06), (-.09, 0), (.09, 0), (.15, .06))], 'gold', etags=['e', '', 'e'], grain='x')
    R_ = [o(.10, H - .23), o(.10, H + .07), o(-.27, H + .07), o(-.27, H - .23)]; b.shell([R_[p][k] for k in range(4) for p in range(4)], [((4*k + p, 4*((k + 1) % 4) + p, 4*((k + 1) % 4) + (p + 1) % 4, 4*k + (p + 1) % 4), 'e' if p == 1 else '') for k in range(4) for p in range(4)], 'gold', grain='x')      # open rim: the prize shows when the lid is up
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.lathe([(0, .34), (.10, .44), (.34, .42), (.52, .26)], 'gold', 7, T(sx * 2.10, sy * 1.46, 0) @ UPF, tags=['e', '', ''], grain='y')                                              # ball feet
            b.lathe([(.50, .27), (.62, .22), (2.90, .22), (3.0, .32), (3.12, .32)], 'gold', 8, T(sx * 2.33, sy * 1.70, 0) @ UPF, tags=['', '', 'e', ''], grain='y')                         # organ-pipe corners
            b.lathe([(3.10, .20), (3.62, .20), (3.90, .30), (4.12, .46), (4.12, .38), (3.90, .20)], 'gold', 7, T(sx * 2.42, sy * 1.78, 0) @ UPF, tags=['', '', '', 'e', 'dark'], grain='y')      # horn finials
    b.extrude(ngon(8, .62, 22.5), .16, 'gold', .03, M=T(0, hd - .02, 1.86) @ facing((0, 1, 0))); g.extrude(star(5, .44, .19), .08, 'glow', M=T(0, hd + .09, 1.86) @ facing((0, 1, 0)))
    both(lambda s: b.sweep([(s * (hw - .02), -.60, 2.15), (s * (hw + .26), -.52, 1.92), (s * (hw + .26), .52, 1.92), (s * (hw - .02), .60, 2.15)], ngon(6, .08), 'gold'))
    # what is inside: a heap of prize gold that lights the lid
    n = 10; g.loft([[((hw - .30) * k * math.cos(2 * math.pi * (i + .5) / n) * 1.12 * (1 if abs(math.cos(2 * math.pi * (i + .5) / n)) < .9 else .97), (hd - .30) * k * math.sin(2 * math.pi * (i + .5) / n) * 1.05, z + (.09 if i % 2 else 0) * k) for i in range(n)] for z, k in ((1.36, .92), (2.05, .92), (2.52, .60), (2.80, .20))], 'glow', smooth=15)
    # hipped lid with gold ribs, crown finial and hasp
    zl = H + .10; L_ = [[(x * a, y * c, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, c, z in ((2.02, 1.42, zl + .02), (2.12, 1.52, zl), (2.12, 1.52, zl + .34), (1.42, .86, zl + 1.06), (1.22, .66, zl + 1.14))]
    l.loft(L_, 'black', decal={'+y': 'lid', '-y': 'lid', '+x': 'side', '-x': 'side'}, etags=['velvet', '', '', 'e'], caps=('velvet', ''), grain='x', smooth=15); l.loft([[(x * (2.17 - q), y * (1.57 - q), zl + z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, q in ((.03, .05), (.08, 0), (.26, 0), (.31, .05))], 'gold', etags=['e', '', 'e'], caps=('velvet', ''), grain='x')
    for sx in (-1, 1):
        for sy in (-1, 1): M, L = along((sx * 2.10, sy * 1.50, zl + .30), (sx * 1.36, sy * .80, zl + 1.10), (0, sy, .4)); l.cyl(0, L, .10, 'gold', 5, M=M)
    l.lathe([(1.10, .62), (1.24, .62), (1.34, .30), (1.42, .30)], 'gold', 8, T(0, 0, zl) @ UPF, tags=['e', 'e', ''], grain='y'); l.extrude([(a, c + zl + 1.88) for a, c in star(5, .62, .27)], .26, 'gold', .05, M=fr(0, 0, 0)); l.box((0, 1.74, zl + .015), (.62, .36, .74), 'gold', .04); l.cyl(-1.3, 1.3, .12, 'gold', 7, M=T(0, -1.62, zl) @ AX)
    return dict(id='boss_crate', name='Grand Prize strongbox', size=(5.71, 4.46, 5.55), budget=1500, parts=dict(Body=b, Lid=l, Glow=g), asym='star lock plate and hasp on the front (+Y, Roblox -Z); hinge barrel on the back',
        pivots={'Lid': dict(point=(0, -1.62, zl), axis=(1, 0, 0), note='hinge line along X on the back top edge; a positive angle opens it, about 100 degrees')}, notes='Glow = star lock and the heap of prize gold inside; it stays with the Body, not the Lid.')

def settle(fn):
    """stand the finished piece exactly on z = 0"""
    def f():
        p = fn(); z = min(g.bounds()[0][2] for g in p['parts'].values()); [shift(g, np.array((0, 0, -z))) for g in p['parts'].values()]
        for v in p['pivots'].values(): v['point'] = (v['point'][0], v['point'][1], v['point'][2] - z)
        return p
    return f
DEFS = {k: settle(v) for k, v in dict(cage_wagon=cage_wagon, arena_gate=arena_gate, cover_stall=cover_stall, cover_stall_wrecked=cover_stall_wrecked, boss_crate=boss_crate).items()}
