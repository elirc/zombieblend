"""The four cut-outs that ride on sticks at Handshadow's fingertips: a leaping horse, a raven with a jointed wing, a wolf with a jointed jaw and a moth with two wings.
Every outline is drawn flat (u forward, v up, studs) round the point where its stick holds it, and is then set into space."""
from kit import *
from paperlib import *

HORSE = [(1.52, .50), (1.46, .74), (1.16, 1.16), (1.14, 1.48), (.94, 1.20), (.84, 1.34), (.72, 1.10), (.56, 1.16), (.50, .90), (.32, .92), (.22, .66), (-.10, .52), (-.50, .54), (-.86, .62), (-1.12, .88), (-1.52, .86), (-1.80, .52), (-1.74, .10), (-1.52, .42), (-1.22, .46), (-1.06, .26), (-1.02, -.06), (-1.32, -.40), (-1.74, -.50), (-1.92, -.84), (-1.64, -.78), (-1.14, -.62), (-.84, -.34), (-1.02, -.86), (-1.36, -1.10), (-1.34, -1.32), (-1.02, -1.18), (-.70, -.78), (-.52, -.24), (-.10, -.16), (.34, -.16), (.44, -.52), (.30, -.92), (.50, -1.24), (.66, -1.02), (.68, -.62), (.76, -.34), (1.14, -.16), (1.30, -.52), (1.58, -.62), (1.46, -.30), (1.34, .10), (.96, .10), (.90, .34), (1.04, .58), (1.24, .42)]
MANE = [(1.14, 1.48), (.94, 1.20), (.84, 1.34), (.72, 1.10), (.56, 1.16), (.50, .90), (.32, .92), (.22, .66), (.42, .60), (.62, .84), (.86, .98), (1.10, 1.18)]
SADDLE = [(-.42, .60), (.16, .62), (.30, .18), (.02, -.02), (-.34, .00), (-.56, .22)]
RAVEN = [(1.78, -.02), (1.18, .28), (.92, .44), (.58, .42), (.30, .24), (-.44, .20), (-1.10, .16), (-1.62, .40), (-1.60, .14), (-1.96, .12), (-1.68, -.06), (-1.88, -.26), (-1.20, -.20), (-.60, -.38), (-.44, -.66), (-.30, -.42), (.20, -.46), (.64, -.26), (.96, -.02), (1.24, .04)]
WING = [(.42, -.06), (.62, .62), (.50, 1.24), (.16, 1.92), (.06, 1.40), (-.24, 1.72), (-.28, 1.22), (-.62, 1.42), (-.60, .94), (-.98, 1.02), (-.86, .56), (-1.10, .42), (-.60, .06), (-.10, -.20)]
WOLF = [(1.76, .22), (1.66, .48), (1.06, .60), (.80, .90), (.58, .92), (.46, 1.52), (.18, 1.02), (-.08, 1.42), (-.24, .92), (-.66, .92), (-.62, .62), (-1.12, .60), (-.96, .26), (-1.44, .10), (-1.12, -.16), (-1.56, -.46), (-1.10, -.58), (-1.22, -1.06), (-.72, -.90), (-.40, -1.10), (-.18, -.62), (.10, -.40), (.36, -.14), (.56, -.20), (.66, -.44), (.80, -.14), (.92, -.12), (1.04, -.36), (1.16, -.06), (1.26, -.04), (1.36, -.28), (1.48, .02), (1.62, .04)]
JAW = [(-.10, .16), (.30, .04), (.44, .10), (.56, .30), (.68, .06), (.82, .06), (.92, .26), (1.02, .02), (1.16, .02), (1.28, .22), (1.36, -.06), (1.20, -.24), (.62, -.36), (.16, -.34), (-.16, -.14)]
BODY_M = [(0, .98), (.10, .72), (.24, .56), (.22, .22), (.17, -.30), (.06, -.92), (0, -1.02), (-.06, -.92), (-.17, -.30), (-.22, .22), (-.24, .56), (-.10, .72)]
WING_M = [(-.08, .42), (.22, .86), (.80, 1.22), (1.34, 1.18), (1.26, .82), (1.40, .56), (1.12, .28), (.94, .10), (1.10, -.16), (.98, -.48), (1.10, -.86), (.80, -.80), (.66, -1.18), (.46, -.82), (.26, -.62), (.06, -.42), (-.08, -.10)]


class Frame:
    """A flat drawing board in space: o is its origin, U and V its axes, k the scale of the drawing."""
    def __init__(self, o, V, u0, k=1.0): self.o = np.asarray(o, float); self.V = unit(np.asarray(V, float)); u = np.asarray(u0, float); self.U = unit(u - self.V * (u @ self.V)); self.N = np.cross(self.U, self.V); self.k = k
    def at(self, u, v, off=0.0): return self.o + (self.U * u + self.V * v) * self.k + self.N * off
    def cut(self, poly, t=.10, off=0.0, by=(0, 0)): return card([self.at(u + by[0], v + by[1], off) for u, v in poly], t)
    def uv(self, P): x, y = uv_(P, self.o, self.U, self.V); return np.stack([x, y], 1).astype(F) / F(self.k)
    def shape(self, poly, col, by=(0, 0), soft=.012, grow=0.0):
        """Op: a printed flat shape."""
        q = np.array(poly, float) + by
        def op(P, N, c): return step(soft + grow, -soft + grow, poly2(self.uv(P), q)), col
        return op
    def line(self, pts, w, col, by=(0, 0)):
        """Op: a printed line through the points, thick in the middle and thin at both ends."""
        q = np.array(pts, float) + by
        def op(P, N, c):
            x = self.uv(P); d = np.full(len(x), 9, F); n = len(q) - 1
            for i in range(n): a, b = q[i], q[i + 1]; e = b - a; t = np.clip((x - a) @ e / (e @ e), 0, 1); s = (i + t) / n; d = np.minimum(d, np.linalg.norm(x - a - t[:, None] * e, axis=1) - w * .5 * np.sqrt(np.clip(4 * s * (1 - s), .05, 1)))
            return step(.012, -.012, d), col
        return op
    def dot(self, u, v, r, col, w=0.0):
        def op(P, N, c): x = self.uv(P) - np.array([u, v], F); d = np.hypot(x[:, 0], x[:, 1]) - r; return step(.012, -.012, np.abs(d) - w / 2 if w else d), col
        return op


def stick(put, part, a, b, seed=0, r=.085, over=.0):
    """A straight rod in striped paper from the fingertip a to b."""
    d = unit(b - a); put(part, mesh.rod(a - d * .42, b + d * over, r, r * .92, n=5), printed(CREAM, bands(a, d + A(.12, .1, 0), .44, RED, .5), seed=seed, worn=.2), w=.0)


def horse(put, part, f, a):
    base = printed(CREAM, f.shape(MANE, BLACK), *[f.shape([(-1.95, y), (-1.0, y), (-1.0, y - .30), (-1.95, y - .30)], BLACK) for y in ()], f.line([(-1.14, .84), (-1.5, .72), (-1.72, .40)], .10, BLACK), f.line([(-1.1, .66), (-1.42, .60), (-1.58, .42)], .07, BLACK), f.line([(1.44, .62), (1.12, .62), (.92, .92)], .06, RED), f.line([(1.10, .62), (1.06, .98)], .05, RED), f.dot(1.18, .84, .065, BLACK), f.dot(1.42, .58, .03, BLACK), f.line([(.92, .10), (.52, .20), (.26, .24)], .09, RED), f.line([(-.56, .16), (-.98, .10)], .08, RED), *[f.line([(x, .02), (x + .10, -.24), (x + .05, -.46)], .05, BLACK) for x in (-.72, -.88)], f.line([(.56, -.18), (.52, -.55), (.44, -.90)], .05, BLACK), f.shape([(-2.0, -.70), (-1.55, -.60), (-1.62, -.95), (-2.0, -.95)], BLACK), f.shape([(-1.45, -1.05), (-1.15, -1.0), (-1.1, -1.4), (-1.45, -1.4)], BLACK), f.shape([(.24, -.98), (.70, -1.06), (.6, -1.4), (.3, -1.4)], BLACK), f.shape([(1.34, -.46), (1.7, -.44), (1.7, -.75), (1.25, -.7)], BLACK), seed=80, worn=.25)
    put(part, f.cut(HORSE, .11), base, w=.05)
    for s in (1, -1): put(part, f.cut(SADDLE, .05, s * .085), printed(RED, f.line([(-.44, .22), (-.12, .10), (.22, .24)], .07, CREAM), f.dot(-.12, .36, .11, CREAM), seed=81), w=.04)
    stick(put, part, a, f.at(-.12, .5), 82, over=2.15 * f.k)


def raven(put, part, wing, f, hub, a):
    put(part, f.cut(RAVEN, .10), printed(BLACK, f.shape([(1.9, .3), (1.12, .34), (1.10, -.02), (1.9, -.2)], CREAM), f.dot(.84, .20, .10, CREAM), f.dot(.86, .20, .045, BLACK), *[f.line([(-.9 - .26 * i, .12 - .02 * i), (-1.3 - .22 * i, .02 + (.14 - .14 * i))], .07, RED) for i in range(3)], *[f.line([(.42 - .36 * i, -.02), (.26 - .36 * i, -.16), (.10 - .36 * i, -.04)], .06, RED) for i in range(4)], *[f.line([(.24 - .36 * i, -.18), (.08 - .36 * i, -.32), (-.08 - .36 * i, -.2)], .06, RED) for i in range(2)], seed=83, worn=.25), w=.045)
    for s in (1, -1): put(wing, f.cut(WING, .07, s * .10, (-.02, .10)), printed(RED, *[f.line([(.20 - .20 * i, .30 + .06 * i), (.26 - .30 * i, .86), (.10 - .34 * i, 1.62 - .26 * i)], .085, BLACK) for i in range(4)], f.line([(.36, .10), (-.1, .16), (-.62, .30)], .10, BLACK), seed=84, worn=.2), w=.045)
    put(wing, mesh.rod(hub - f.N * .20, hub + f.N * .20, .12, n=6), stock(CREAM, 85), w=.03); stick(put, part, a, f.at(0, 0), 86, over=.10)


def wolf(put, part, jaw, f, hub, a):
    put(part, f.cut(WOLF, .11), printed(CREAM, *[f.line(q, .10, BLACK) for q in ([(-.60, .78), (-.1, .62), (.30, .70)], [(-1.0, .48), (-.5, .34), (-.05, .42)], [(-1.28, .06), (-.70, .06), (-.20, .16)], [(-1.36, -.42), (-.82, -.24), (-.30, -.10)], [(-1.06, -.90), (-.70, -.52), (-.32, -.36)], [(-.5, -.96), (-.38, -.64), (-.16, -.46)])], f.shape([(.44, 1.40), (.24, 1.02), (.50, .98)], RED), f.shape([(.62, .56), (.96, .42), (.86, .62), (.72, .70)], RED), f.line([(.50, .62), (.80, .76), (1.06, .58)], .09, BLACK), f.dot(1.62, .32, .13, BLACK), f.line([(1.62, .08), (1.1, .06), (.50, -.02), (.12, -.26)], .10, RED), f.line([(1.2, .30), (1.45, .24)], .05, BLACK), seed=87, worn=.25), w=.05)
    for s in (1, -1): put(jaw, f.cut(JAW, .06, s * .095, (.08, -.34)), printed(CREAM, f.line([(.10, -.06), (.62, -.08), (1.3, -.04)], .10, RED, (.08, -.34)), *[f.line([(.05 + .3 * i, -.14), (.24 + .3 * i, -.28)], .06, BLACK, (.08, -.34)) for i in range(3)], seed=88, worn=.25), w=.045)
    put(jaw, mesh.rod(hub - f.N * .19, hub + f.N * .19, .13, n=6), stock(RED, 89), w=.03); stick(put, part, a, f.at(-.25, .35), 90, over=.9 * f.k)


def moth(put, part, wings, f, a):
    put(part, f.cut(BODY_M, .20), printed(BLACK, *[f.line([(-.2, .18 - .24 * i), (.2, .18 - .24 * i)], .07, CREAM) for i in range(5)], seed=91), w=.035)
    for s in (1, -1): put(part, mesh.sheet([[f.at(s * .05, .80, .02), f.at(s * .12, .78, .02)], [f.at(s * .26, 1.22, .10), f.at(s * .35, 1.16, .10)], [f.at(s * .62, 1.42, .20), f.at(s * .64, 1.38, .20)]], .05), stock(BLACK, 92), w=.02)
    for s, w in zip((1, -1), wings):
        m = lambda q, s=s: [(s * x, y) for x, y in q]; dot = lambda u, v, r, col, w=0, s=s: f.dot(s * u, v, r, col, w)
        put(w, f.cut(m(WING_M), .08, .05), printed(RED, *[f.line(m([(.16, .30), (.60 + .12 * i, .92 - .20 * i), (1.30 - .02 * i, 1.12 - .32 * i)]), .06, DEEP) for i in range(3)], dot(.84, .76, .30, CREAM), dot(.84, .76, .20, BLACK), dot(.88, .80, .07, CREAM), dot(.68, -.50, .22, CREAM), dot(.68, -.50, .13, BLACK), f.line(m([(1.30, 1.12), (1.22, .82), (1.32, .56), (1.08, .30)]), .10, BLACK), f.line(m([(1.04, -.18), (.92, -.48), (1.02, -.80), (.72, -.92)]), .09, BLACK), seed=93 + s, worn=.2), w=.045)
    stick(put, part, a, f.at(0, 0, -.05), 95, over=.0)
