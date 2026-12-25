"""What is printed on the boards: the last street parade of the show, cut in black, cream and blood red.  All coordinates are the flat ones of each board (see foldout.py): v to the right, a up."""
import hashlib, os, tempfile
from kit import *
from pressroom import Canvas, K, C, R, W, PPU, bill, small_print
import foldout as G
from foldout import A_, mirror

OX, OY = 5.1, 4.4                                                                             # where v = 0, a = 0 lies on every sheet
WD, HG = 10.2, 16.6
DR = hexrgb("#6d120e"); SO = hexrgb("#2d2521")


def new(ground=C): c = Canvas(WD, HG, ground); return c, c.at(OX, OY)


def cut_(d, p, q, w, col, bow=0.0, tip=.06, n=5, clip=None):
    """One gouge of the woodcutter: fat at p, running out thin at q, bowed to the left."""
    p, q = A_(*p), A_(*q); e = q - p; s = A_(-e[1], e[0]); L, H = [], []
    for i in range(n + 1): t = i / n; m = p + e * t + s * bow * 4 * t * (1 - t); h = (w * (1 - t) ** .75 + tip * t) / 2 * (1 if i else .75); k = s / max(np.hypot(*s), 1e-9); L.append(tuple(m + k * h)); H.append(tuple(m - k * h))
    d.poly(L + H[::-1], col, clip)


def comb(d, P, Q, n, w, col, bow=0.0, seed=0, jit=.18, clip=None, skip=()):
    """Rows of gouges from the line P to the line Q: the shading of a woodcut."""
    r = np.random.default_rng(seed); P, Q = [np.array(x, float) for x in (P, Q)]; f = lambda X, t: A_(*[np.interp(t, np.linspace(0, 1, len(X)), X[:, k]) for k in (0, 1)])
    for i in range(n):
        if i in skip: continue
        t = (i + .5) / n; p, q = f(P, t), f(Q, t); q = p + (q - p) * r.uniform(1 - 2 * jit, 1 + jit); cut_(d, p, q, w * r.uniform(.75, 1.25), col, bow, clip=clip)


def star(d, v_, a, r, col, tilt=0): d.star((v_, a), r, col, a=tilt)
def pair(f):
    for s in (1, -1): f(lambda *q: [(s * x, y) for x, y in q], s)


# ================================================================== the printed sides
def lead_horse():
    c, d = new(K); r = np.random.default_rng(4)
    # mane: light catches the locks
    for tip, root in (((3.15, .36), (2.0, 1.0)), ((3.45, 1.65), (1.9, 2.5)), ((3.60, 3.15), (1.9, 4.0)), ((3.48, 4.95), (2.3, 5.5)), ((3.28, 6.70), (2.3, 7.0)), ((-2.95, 8.25), (-1.8, 8.2)), ((-3.90, 6.98), (-2.2, 7.3)), ((-4.25, 5.22), (-2.4, 6.0)), ((-4.12, 3.50), (-2.2, 4.6)), ((-3.60, 2.05), (-1.8, 3.2)), ((-2.92, .95), (-1.8, 1.7))):
        t, o = A_(*tip), A_(*root); n = A_(-(t - o)[1], (t - o)[0]); n /= np.hypot(*n)
        for k, w, l in ((.16, .13, .86), (-.10, .10, .72), (-.32, .08, .58)): cut_(d, o + n * k, o + n * k * .4 + (t - o) * l, w, C if k > -.3 else R, -.05)
    h = d.mask_of(G.HORSE); d.poly(G.HORSE, C)
    pair(lambda f, s: d.poly(f((2.6, 6.9), (1.55, 7.6), (1.60, 6.6), (1.92, 5.9), (2.6, 5.7)), K, h))
    pair(lambda f, s: comb(d, f((2.42, 4.35), (1.80, 3.55), (1.55, 2.55), (1.72, 1.45), (2.05, .5)), f((1.55, 3.55), (1.12, 2.75), (1.02, 1.85), (1.12, .85), (1.42, .05)), 13, .19, K, -.03 * s, 5 + s, clip=h))      # cheeks
    pair(lambda f, s: (cut_(d, *f((.60, 4.35), (.82, .25)), .24, K, -.03 * s, .10), cut_(d, *f((.36, 3.1), (.50, .9)), .07, K, 0, .03)))
    pair(lambda f, s: d.poly(f((.34, 4.60), (.95, 4.12), (1.75, 4.36), (2.35, 5.05), (2.44, 5.95), (1.80, 5.98), (1.05, 5.72), (.50, 5.22)), K, h))      # the sockets
    pair(lambda f, s: [cut_(d, *f((.92 + .34 * i, 4.02 - .02 * i), (1.02 + .30 * i, 3.45 + .10 * i)), .10, K, .05 * s, .03) for i in range(4)])
    # painted chanfron: a long red lozenge down the forehead, ringed in black
    d.poly([(0, 7.35), (.74, 5.62), (0, 1.55), (-.74, 5.62)], K); d.poly([(0, 7.05), (.58, 5.60), (0, 2.05), (-.58, 5.60)], R); d.poly([(0, 6.35), (.30, 5.58), (0, 3.6), (-.30, 5.58)], C); d.poly([(0, 6.0), (.15, 5.58), (0, 4.6), (-.15, 5.58)], K)
    for i in range(3): star(d, 0, 1.18 - .42 * i, .15 - .02 * i, K)
    return c


def muzzle():
    c, d = new(C); m = d.mask_of(G.SNOUT)
    pair(lambda f, s: comb(d, f((2.5, -.2), (2.5, -1.6), (1.9, -3.0)), f((1.5, -.1), (1.62, -1.3), (1.42, -2.35)), 10, .19, K, .04 * s, 11 + s, clip=m))
    pair(lambda f, s: (d.poly(f((.42, -1.75), (.98, -1.42), (1.52, -1.78), (1.44, -2.55), (.98, -2.86), (.60, -2.42)), K), cut_(d, *f((.55, -1.35), (.80, -.05)), .16, K, .05 * s, .05), cut_(d, *f((.24, -2.9), (.30, -1.9)), .09, K, 0, .03)))
    cut_(d, (0, -3.55), (0, -2.45), .12, K, 0, .03); d.line([(-1.4, -3.18), (-.5, -3.02), (.5, -3.02), (1.4, -3.10)], .07, K); comb(d, [(-1.5, -3.6), (1.5, -3.6)], [(-1.3, -3.14), (1.3, -3.12)], 12, .10, K, 0, 9); return c


def palate(tongue=False):
    """Inside of the jaws: dark red ribs."""
    c, d = new(DR)
    for i in range(7): a = -.55 - .44 * i; w = 1.75 - .02 * i * i; d.line([(-w, a - .10), (-.9, a + .06), (0, a - .08), (.9, a + .06), (w, a - .10)], .17, K if not tongue else hexrgb("#3a0b09"), .17)
    d.line([(0, 0), (0, -3.4)], .10, K); d.poly([(-3, 0), (3, 0), (3, -.40), (-3, -.40)], K); return c


def brass():
    c, d = new(R)
    for i in range(-3, 4): d.poly([(i * .78 - .14, -.4), (i * .78 + .20, -.4), (i * .66 + .16, 9.8), (i * .66 - .10, 9.8)], K)                          # striped cloth behind the band
    for x, a, k in ((-1.25, 6.62, 1.0), (.05, 6.95, 1.06), (1.30, 6.55, .98)):                      # three tall hats going past
        e = d.at(x, a, k); e.poly([(-.55, 0), (.55, 0), (.66, 1.45), (-.66, 1.45)], K); e.poly([(-.60, 1.20), (.60, 1.20), (.62, 1.42), (-.62, 1.42)], C); e.poly([(-.62, -.02), (.62, -.02), (.70, -.22), (0, -.34), (-.70, -.22)], C); e.star((0, .70), .30, C); e.poly([(-.12, 1.42), (.12, 1.42), (.34, 1.95), (.16, 2.42), (-.20, 2.48), (-.30, 1.95)], C); cut_(e, (0, 1.5), (0, 2.3), .08, K, .06, .03)
    d.poly([(-3, -.45), (3, -.45), (3, 1.62), (-3, 1.62)], K); d.poly([(-3, 1.62), (3, 1.62), (3, 1.80), (-3, 1.80)], C); d.text("BRASS", -1.72, .42, .98, C, fit=3.44, t=.42); [d.disc((-2.25 + i * .5, .10), .10, R) for i in range(10)]
    comb(d, [(-2.7, 5.9), (-2.4, 3.2), (-2.6, 1.9)], [(-1.4, 5.7), (-1.3, 3.0), (-1.5, 1.7)], 14, .13, K, .03, 3); comb(d, [(2.7, 5.2), (2.4, 3.2), (2.6, 1.9)], [(1.5, 5.0), (1.4, 3.0), (1.5, 1.7)], 12, .13, K, -.03, 6); return c


def bone(o, h):
    """Paint for a trombone: cream metal with a black underside."""
    return None


def great_drum():
    c, d = new(K); r = np.random.default_rng(2)
    # the curtain at the foot
    for i in range(-5, 6): d.poly([(i * .56 - .28, -.5), (i * .56 + .28, -.5), (i * .54 + .26, 1.70), (i * .54 - .26, 1.70)], R if i % 2 else C)
    for i in range(-5, 6): d.poly([(i * .56 - .28, 1.78), (i * .56 + .28, 1.78), (i * .56 + .20, 1.22), (i * .56, 1.02), (i * .56 - .20, 1.22)], K); d.disc((i * .56, .98), .09, K)
    d.poly([(-3.2, 1.70), (3.2, 1.70), (3.2, 1.92), (-3.2, 1.92)], C)
    # stars over the drum, and a string of flags
    for x, a, q, col in ((0, 8.75, .34, C), (-.72, 8.05, .20, R), (.70, 8.10, .22, R), (0, 7.62, .16, C), (-.55, 7.25, .13, C), (.62, 7.20, .12, C)): star(d, x, a, q, col, x * 30)
    # the two horses
    H = [(1.35, 2.2), (2.2, 2.0), (2.95, 2.10), (2.45, 2.75), (2.62, 3.95), (3.02, 4.85), (3.12, 5.60), (3.55, 5.32), (4.02, 4.62), (4.40, 4.72), (4.46, 5.25), (4.10, 6.10), (3.78, 7.15), (3.46, 7.75), (3.52, 8.65), (3.05, 8.12), (2.55, 8.05), (1.95, 7.45), (1.62, 6.55), (1.72, 5.45), (2.02, 4.50), (1.95, 3.6)]
    def horse(f, s):
        m = d.mask_of(f(*H)); d.poly(f(*H), C)
        for i in range(7): t = i / 6; p = (2.62 + .10 * t - .75 * math.sin(t * 2.6), 8.45 - 5.4 * t); cut_(d, *f((p[0] + .62, p[1] - .12), (p[0] - .55 - .25 * math.sin(t * 3), p[1] - .72)), .34, K, .10 * s, .05); cut_(d, *f((p[0] + .22, p[1] - .30), (p[0] - .42, p[1] - .80)), .08, C, .10 * s, .03)      # the mane blows inwards
        d.poly(f((3.32, 6.95), (3.62, 7.10), (3.78, 6.80), (3.46, 6.62)), K); d.disc(f((3.56, 6.88))[0], .07, R); cut_(d, *f((3.10, 6.35), (3.95, 5.25)), .13, K, -.06 * s, .03); d.poly(f((4.12, 5.35), (4.30, 5.30), (4.34, 5.05), (4.16, 5.02)), K); d.line(f((3.92, 4.86), (4.18, 4.98)), .08, K, clip=m)
        d.line(f((3.05, 7.90), (3.18, 7.0), (3.46, 6.25), (4.12, 6.02)), .19, R, clip=m); d.line(f((3.46, 6.25), (3.22, 5.60)), .19, R, clip=m); d.disc(f((3.46, 6.25))[0], .16, K); d.disc(f((3.46, 6.25))[0], .08, C)      # bridle
        comb(d, f((3.15, 5.55), (3.0, 4.85), (2.60, 3.95), (2.45, 2.75)), f((2.35, 5.7), (2.25, 4.9), (2.05, 3.9), (1.75, 2.75)), 11, .17, K, .03 * s, 21 + s, clip=m); d.line(f((2.95, 2.55), (2.2, 2.75), (1.5, 2.3)), .24, R, clip=m)
    pair(horse)
    v_, a, q = G.DRUM; d.disc((v_, a), q + .46, K); d.disc((v_, a), q + .36, R); d.disc((v_, a), q + .10, K); return c


def elephant():
    c, d = new(K)
    pair(lambda f, s: (d.poly(f((1.55, 7.35), (2.35, 7.70), (3.05, 7.45), (3.28, 6.85), (3.72, 6.50), (3.62, 5.75), (3.82, 5.10), (3.42, 4.60), (3.32, 4.05), (2.75, 3.80), (2.10, 3.72), (1.75, 5.0)), R), d.poly(f((1.55, 7.05), (2.30, 7.32), (2.85, 7.05), (3.05, 6.6), (3.38, 6.22), (3.30, 5.62), (3.46, 5.18), (3.08, 4.72), (2.95, 4.32), (2.45, 4.18), (1.90, 4.6)), DR)))
    pair(lambda f, s: comb(d, f((3.95, 6.9), (4.1, 5.2), (3.5, 3.9)), f((1.9, 6.3), (1.9, 5.4), (1.9, 4.5)), 11, .20, K, .06 * s, 31 + s))
    pair(lambda f, s: comb(d, f((2.0, 7.95), (3.0, 7.75), (3.5, 7.05), (4.0, 6.7), (3.9, 5.8), (4.1, 5.0), (3.65, 4.4), (3.55, 3.75)), f((1.95, 7.62), (2.85, 7.5), (3.2, 6.85), (3.7, 6.55), (3.62, 5.75), (3.8, 5.05), (3.4, 4.55), (3.3, 4.05)), 22, .09, C, 0, 41 + s))
    t = d.mask_of(G.TRUNK); d.poly(G.TRUNK, C)
    for i in range(15): a = 1.75 + .34 * i; w = .78 + .055 * i; k = (.20 - .006 * i); d.poly([(-w - .1, a + .16), (-w * .45, a - .02), (0, a - .07), (w * .45, a - .02), (w + .1, a + .16), (w * .5, a - .02 - k), (0, a - .06 - k), (-w * .5, a - .02 - k)], K, t) if i < 11 else None
    comb(d, [(-1.6, 7.4), (-1.6, 5.9)], [(-.9, 7.1), (-.9, 5.75)], 5, .15, K, 0, 51, clip=t); comb(d, [(1.6, 7.4), (1.6, 5.9)], [(.9, 7.1), (.9, 5.75)], 5, .15, K, 0, 52, clip=t)
    pair(lambda f, s: (d.poly(f((.72, 5.92), (1.05, 6.32), (1.46, 6.18), (1.30, 5.82), (.98, 5.72)), K, t), d.disc(f((1.08, 6.02))[0], .11, R)))
    # cloth on the brow
    d.poly([(-1.15, 8.7), (1.15, 8.7), (.86, 7.35), (0, 6.62), (-.86, 7.35)], K); d.poly([(-1.0, 8.7), (1.0, 8.7), (.74, 7.42), (0, 6.82), (-.74, 7.42)], R); d.star((0, 7.82), .42, C); d.poly([(-1.15, 8.62), (1.15, 8.62), (1.15, 8.42), (-1.15, 8.42)], C)
    d.poly([(-2.6, -.5), (2.6, -.5), (2.6, .22), (-2.6, .22)], R); [d.poly([(-2.45 + .7 * i, .22), (-1.95 + .7 * i, .22), (-2.2 + .7 * i, .62)], R) for i in range(7)]; d.line([(-2.6, .10), (2.6, .10)], .07, C); return c


def tuba():
    c, d = new(C)
    for i in range(-5, 6): d.poly([(i * .72 - .17, -.5), (i * .72 + .17, -.5), (i * .72 + .17, 10), (i * .72 - .17, 10)], hexrgb("#c9b98d") if i % 2 else C)
    # a pair of marching legs under the horn
    d.poly([(-1.75, 3.5), (-.35, 3.6), (-.75, 2.3), (-1.35, 1.15), (-2.35, 1.35), (-2.05, 2.4)], K); d.poly([(.25, 3.6), (1.95, 3.5), (2.05, 2.3), (1.75, 1.10), (.85, 1.10), (.55, 2.3)], K); d.line([(-1.62, 3.4), (-1.78, 2.4), (-2.12, 1.38)], .16, R); d.line([(1.78, 3.4), (1.85, 2.3), (1.60, 1.14)], .16, R)
    d.poly([(-2.42, 1.42), (-1.28, 1.20), (-1.42, .55), (-1.75, .18), (-3.3, .10), (-3.25, .62), (-2.72, .92)], K); d.poly([(.80, 1.18), (1.82, 1.18), (2.10, .92), (3.35, .66), (3.35, .16), (.78, .12)], K); d.line([(-3.2, .22), (-1.7, .24)], .10, C); d.line([(.85, .24), (3.25, .27)], .10, C); cut_(d, (1.1, .95), (1.5, .60), .12, C); cut_(d, (-2.2, 1.0), (-2.0, .62), .12, C)
    comb(d, [(-.45, 3.3), (-.85, 2.2), (-1.4, 1.3)], [(-1.2, 3.4), (-1.5, 2.3), (-2.0, 1.4)], 7, .10, C, 0, 61); comb(d, [(.4, 3.3), (.65, 2.2), (.95, 1.3)], [(1.2, 3.35), (1.3, 2.2), (1.45, 1.3)], 7, .10, C, 0, 62)
    d.poly([(-3.4, -.5), (3.6, -.5), (3.6, .10), (-3.4, .10)], R)
    # coat and tall hat behind the bell
    d.poly([(.1, 3.5), (2.5, 2.7), (3.1, 3.2), (3.4, 5.4), (2.9, 6.2), (.8, 6.6)], R); comb(d, [(3.35, 3.4), (3.4, 5.4), (2.9, 6.1)], [(2.0, 3.6), (2.0, 5.0), (1.9, 5.8)], 10, .17, K, .03, 63); [d.disc((1.55 + .05 * i, 3.55 + .52 * i), .11, C) for i in range(5)]; d.line([(2.45, 2.85), (2.75, 5.95)], .13, C)
    e = d.at(1.95, 6.55, 1.0, -7); e.poly([(-.72, 0), (.80, 0), (.98, 1.75), (-.70, 1.75)], K); e.poly([(-.85, -.02), (1.0, -.02), (.9, -.30), (-.7, -.32)], K); e.poly([(-.70, .08), (.80, .08), (.82, .32), (-.70, .32)], C); e.star((.10, 1.0), .36, C); e.line([(-.7, 1.70), (.98, 1.70)], .12, C)
    v_, a, q = G.BELL; o = A_(v_, a); d.disc(o, q + .2, K); d.disc(o, q - .02, C); d.disc(o, q - .24, K); d.disc(o, q - .34, R); r = np.random.default_rng(12)
    for i in range(30):                                                                      # shine on the inside of the horn: cuts of uneven length, thick on the shaded side only
        t = math.radians(12 * i + r.uniform(-3, 3)); sh = .5 + .5 * math.cos(t - math.radians(-50)); e_ = A_(math.cos(t), math.sin(t)); cut_(d, o + e_ * 1.02, o + e_ * (1.25 + .95 * sh * r.uniform(.8, 1.1)), .05 + .25 * sh, K, 0, .03)
    d.disc(o, 1.16, K); d.disc(o, 1.02, DR); d.disc(o + (.06, -.05), .80, K); cut_(d, o + (-1.75, .75), o + (-.95, 1.55), .20, C, -.16, .05); cut_(d, o + (-1.62, .30), o + (-1.35, .78), .12, C, -.08, .04); return c


def last_wagon():
    c, d = new(K)
    d.poly([(-2.62, 3.20), (2.62, 3.20), (2.62, 6.30), (-2.62, 6.30)], R); d.poly([(-2.35, 3.45), (2.35, 3.45), (2.35, 6.05), (-2.35, 6.05)], K); d.poly([(-2.20, 3.60), (2.20, 3.60), (2.20, 5.90), (-2.20, 5.90)], C)
    d.text("THE", -1.18, 4.92, .78, R, fit=2.36, t=.42); d.text("END", -1.92, 3.78, .98, K, fit=3.84, t=.44); [star(d, x, 5.30, .24, K) for x in (-1.70, 1.70)]
    for i in range(10): d.poly([(-2.55 + .52 * i, 3.22), (-2.13 + .52 * i, 3.22), (-2.34 + .52 * i, 3.42)], C)
    d.poly([(-3.2, 6.35), (3.2, 6.35), (3.2, 6.95), (-3.2, 6.95)], C); [d.disc((-2.75 + i * .55, 6.65), .16, K) for i in range(11)]
    pair(lambda f, s: (cut_(d, *f((.15, 7.25), (2.2, 7.35)), .34, C, .10 * s, .06), cut_(d, *f((2.25, 7.6), (.9, 8.6)), .30, C, -.12 * s, .06), cut_(d, *f((1.9, 8.2), (1.2, 7.72)), .18, R, .2 * s, .05)))
    d.disc((0, 8.05), .46, C); d.disc((0, 8.05), .34, R); d.star((0, 8.05), .28, C)
    d.poly([(-1.05, .35), (1.05, .35), (1.30, 2.95), (-1.30, 2.95)], DR); [d.poly([(x - .09, .35), (x + .09, .35), (x * 1.22 + .10, 2.95), (x * 1.22 - .10, 2.95)], K) for x in (-.8, -.4, 0, .4, .8)]; d.poly([(-1.4, 2.80), (1.4, 2.80), (1.4, 3.08), (-1.4, 3.08)], C)
    pair(lambda f, s: d.disc(f(G.WHEEL[:2])[0], G.WHEEL[2] - .12, DR)); d.poly([(-1.3, -.5), (1.3, -.5), (1.3, .30), (-1.3, .30)], K); [cut_(d, (x, .22), (x + .3, .05), .09, C) for x in (-.9, -.2, .5)]; return c


# ================================================================== the red backs
def back(n, word=None, up=True):
    """Rough back of a board: blood red, black where the brush was dragged over it, a few old bills, sometimes a word.  up=False: drawn head down, to be read when the board swings up."""
    c, d = new(R); r = np.random.default_rng(70 + n); L = G.BOARDS["Board%d" % n].L; e = d if up else c.at(OX, OY + L, 1, 180)
    for i in range(46): x, a = r.uniform(-4.4, 4.4), r.uniform(-.6, L + .5); l = r.uniform(1.2, 3.8) * (1 if r.random() < .6 else -1); cut_(d, (x, a), (x + r.uniform(-.25, .25), a + l), r.uniform(.05, .24), DR if r.random() < .55 else K, r.uniform(-.04, .04), .04)
    for s in (-1, 1): comb(d, [(s * 4.6, -.4), (s * 4.6, L + .4)], [(s * 1.7, .2), (s * 1.7, L)], 26, .30, K, .02 * s, 80 + n)
    if word: f = 3.3; e.poly([(-f / 2 - .35, word[1] - .30), (f / 2 + .30, word[1] - .22), (f / 2 + .38, word[1] + word[2] + .32), (-f / 2 - .28, word[1] + word[2] + .24)], K); e.text(word[0], -f / 2, word[1], word[2], C, fit=f, t=.42)
    if len(word or ()) > 3: w = word[3]; e.poly([(-1.5, w[1] - .22), (1.55, w[1] - .28), (1.5, w[1] + w[2] + .22), (-1.55, w[1] + w[2] + .28)], K); e.text(w[0], -1.2, w[1], w[2], C, fit=2.4, t=.42)
    if not word:
        for i in range(3): x, a = r.uniform(-1.6, .2), 1.0 + 2.7 * i + r.uniform(-.3, .3); q = d.at(x, a, 1, r.uniform(-12, 12)); w, h = r.uniform(1.3, 1.9), r.uniform(1.5, 2.1); bill(q, 0, 0, w, h, C, 400 + 9 * n + i, .10); small_print(q, .15, .15, w - .15, h * .5, n * 7 + i); q.text(["SHOW", "GATE", "TENT", "MARCH", "FAIR", "ACT"][(n * 3 + i) % 6].replace("MARCH", "BAND"), .16, h * .58, h * .28, K if i % 2 else R, fit=w - .34)
    return c


def sheets(): return dict(horse=lead_horse(), muzzle=muzzle(), palate=palate(), gums=palate(True), brass=brass(), drum=great_drum(), elephant=elephant(), tuba=tuba(), wagon=last_wagon(), back1=back(1, ("TAKE A", 2.15, 1.15), False), back2=back(2, ("BOW", 3.6, 2.4)), **{"back%d" % n: back(n) for n in (3, 4, 5, 6)})


def press():
    """The sheets are kept in the temp folder until this file, the outlines or the canvas change."""
    h = hashlib.sha1(b"".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), n), "rb").read() for n in ("parade.py", "foldout.py", "pressroom.py"))).hexdigest()[:12]; p = os.path.join(tempfile.gettempdir(), "gatefold_%s.npz" % h)
    try:
        with np.load(p) as z: d = {k: z[k] for k in z.files}
    except Exception:
        d = {k: q.im for k, q in sheets().items()}
        try: q = "%s.%d.npz" % (p, os.getpid()); np.savez(q, **d); os.replace(q, p)
        except OSError: pass
    out = {}
    for k, im in d.items(): c = Canvas.__new__(Canvas); c.im = im.astype(F); c.ny, c.nx = im.shape[:2]; c.w, c.h = c.nx / PPU, c.ny / PPU; c.M = [(0, 0, 1, 0)]; out[k] = c
    return out


if __name__ == "__main__":
    import sys
    from PIL import Image
    S = sheets() if len(sys.argv) < 3 else {k: q for k, q in sheets().items() if k in sys.argv[2].split(",")}; ims = [(np.clip(q.im[::-1], 0, 1) * 255).astype(np.uint8) for q in S.values()]; n = 5; h, w = ims[0].shape[:2]; ims += [np.zeros_like(ims[0])] * (-len(ims) % n); Image.fromarray(np.concatenate([np.concatenate(ims[i:i + n], 1) for i in range(0, len(ims), n)])).save(sys.argv[1])
