"""The six footmen, modelled from the chest down: livery coat, breeches, stockings, buckled shoes.  They face +Y."""
from kit import *
from waxwork import *
from face import ROWS, CHEST

HIP, KNEE, ANKLE, HIPX = 2.02, 1.14, .30, .41


def torso(x, y, seed=0, belly=0.0):
    c = v(x, y, 0)
    def f(P):
        q = P - c; d = ellipsoid(q, (0, 0, 3.30), (.90, .68, .78)); d = smin(d, ellipsoid(q, (0, .06 + .1 * belly, 2.66), (.80 + .08 * belly, .64 + .16 * belly, .70)), .25); d = smin(d, capsule(q, (-.62, 0, 3.58), (.62, 0, 3.58), .42), .2)
        a = np.arctan2(q[:, 0], q[:, 1]); z = q[:, 2]; r = smooth_interp(z, (1.62, 1.95, 2.35, 2.75), (.98, .90, .76, .66)) * (1 + .045 * np.cos(7 * a + seed)); rr = np.hypot(q[:, 0] / 1.06, q[:, 1] / .94); sk = smax((rr - r) * .9, np.maximum(1.62 + .10 * np.cos(2 * a) - z, z - 2.8), .09)
        return smin(d, sk, .12)
    return f


def spill(P, c, seed):
    """> 0: under the wax that ran over the shoulders."""
    q = P - c; a = np.arctan2(q[:, 0], q[:, 1]); return q[:, 2] - 3.24 + .60 * (.5 + .5 * np.cos(4 * a + seed * 2.1 + .8 * np.sin(a))) ** 2.2 * (.8 + .3 * np.sin(2 * a + seed))


def livery(cloth_, front, trim, wax, c, seed):
    """Coat with a buff waistcoat in the opening, trimmed edges, two rows of buttons, and cold wax on the shoulders."""
    def paint(P, N, k):
        q = P - c; x, z = np.abs(q[:, 0]), q[:, 2]; f = q[:, 1] > .12; b = q[:, 1] < -.12; open_ = .17 + .15 * step(2.5, 3.4, z) + .16 * step(2.35, 1.7, z); col = cloth_(P, N, k); col = mix(col, front(P, N, k), step(.02, -.02, x - open_) * f)
        col = mix(col, H_(trim), step(.045, .025, np.abs(x - open_ - .03)) * f * .9); dz = (z - 2.0) % .27 - .135; btn = np.hypot(x - open_ - .13, dz); col = mix(col, H_("#e9bf62"), step(.062, .045, btn) * f * (z > 2.2)); col = mix(col, H_("#e9bf62"), step(.055, .040, np.hypot(q[:, 0], dz)) * f * (z > 2.3))
        col = mix(col, H_("#1c080b"), step(.035, .015, x) * b * (z < 2.45) * .8); col = mix(col, H_("#e9bf62"), step(.075, .055, np.hypot(x - .24, z - 2.52)) * b); col = mix(col, H_(trim), step(.055, .035, np.abs(z - 1.73 - .10 * np.cos(2 * np.arctan2(q[:, 0], q[:, 1])))) * .8)
        return mix(col, wax(P, N, k), step(-.02, .04, spill(P, c, seed)))
    return paint


def dress(cr, names):
    wine = waxy("#7b2c33", "#2c0d12", "#b76a62", soot=.08, under=.35, seed=11, k=1.0); buff = waxy("#d8b26a", "#7a4c20", "#f3dca4", soot=.05, seed=12, k=1.0); white = waxy("#efe4c6", "#a5814f", "#fffaea", soot=0, seed=13, k=1.0); black = waxy("#2c2220", "#0d0908", "#6f5c4e", soot=0, seed=14, k=1.0); tallow = waxy("#d9a550", "#8a4e18", "#f6d890", soot=0, under=.3, seed=5); brass = ("verdigris", dict(base="#c9933a", amount=.1, shine="#ffe9a6"))
    for i, (x, y) in enumerate(ROWS):
        n = "*" + names[i]; c0 = v(x, y, 0); body = torso(x, y, i, (.2, .8, .0)[i]); cr.pair(n + "Torso", lambda P, body=body, c0=c0, i=i: body(P) - .075 * step(-.05, .05, spill(P, c0, i)), livery(wine, white, "#cfa24e", tallow, c0, i), tris=430)
        for q, o in (("Outer", 1), ("Inner", -1)):
            X = x + o * HIPX; c = v(X, y, 0)
            cr.pair(n + q + "Thigh", lambda P, c=c: smin(curve(P - c, [v(0, 0, HIP), v(0, .05, 1.6), v(0, .03, KNEE)], [.42, .40, .31]), torus(P - c, (0, .03, KNEE + .03), .25, .09), .06), buff, tris=100)
            cr.pair(n + q + "Shin", lambda P, c=c: curve(P - c, [v(0, .02, KNEE), v(0, -.09, .78), v(0, -.02, ANKLE)], [.27, .29, .17]), white, tris=120)
            cr.pair(n + q + "Shoe", lambda P, c=c: smin(ellipsoid(P - c, (0, .30, .17), (.27, .56, .24)), smin(capsule(P - c, (0, -.05, .30), (0, -.12, .18), .21, .20), box(P - c, (0, -.18, .07), (.19, .15, .09), .04), .06), .12), black, tris=140)
            cr.pair(n + q + "Shoe", mesh.box(c + v(0, .40, .40), (.30, .24, .10), R=rot(-24, 0, 0)), brass)
