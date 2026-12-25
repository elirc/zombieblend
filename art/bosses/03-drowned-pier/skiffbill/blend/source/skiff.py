"""The wrecked rowing boat that Skiffbill wears as the lower half of its bill, and the long hooked upper half.  Everything is drawn where it hangs at rest: bow forward, keel 2.8 studs over the floor."""
from pierwork import *

HINGE = A(0, 5.30, 5.20)
Y0, LEN = 4.75, 10.0
BOW_RING = A(0, 14.98, 5.36)
_T = [0, .15, .35, .55, .75, .90, 1]
_W = [1.28, 1.66, 1.92, 1.88, 1.42, .74, .10]; _S = [4.72, 4.50, 4.34, 4.38, 4.72, 5.18, 5.62]; _K = [2.98, 2.86, 2.80, 2.80, 2.90, 3.22, 3.90]
_i = lambda y, t: float(smooth_interp(np.array([t], F), _T, y)[0])


def hull0(t, s):
    a = np.clip(s, 0, 1) * pi / 2; zs, zk = _i(_S, t), _i(_K, t); return A(_i(_W, t) * max(cs(a), 0) ** .58, Y0 + t * (LEN - 1.75 * s ** 1.3 * t ** 3), zs + (zk - zs) * sn(a) ** 1.25)


def hull(t, s, off=0.0, side=1):
    """Point on the planking.  t: 0 transom .. 1 bow, s: 0 gunwale .. 1 keel, off: studs outside it."""
    p = hull0(t, s)
    if off:
        e = .012; dt = hull0(min(t + e, 1), s) - hull0(max(t - e, 0), s); ds = hull0(t, min(s + e, 1)) - hull0(t, max(s - e, 0)); n = nrm(np.cross(ds, dt)); n = n if n @ (p - A(0, p[1], (_i(_S, t) + .3))) > 0 else -n; p = p + n * off
    return p * A(side, 1, 1)


NS = 5


def strake(side, i, t0=0.0, t1=1.0, seed=0, rows=9, thick=.15, lap=.10, rag=(0, 0), kick=0.0):
    """One plank of the hull; its lower edge lies over the next one.  rag: how torn the ends are.  kick: how far the front end has sprung out."""
    rnd = np.random.default_rng(seed); s0, s1 = i / NS, (i + 1) / NS + .035 * (i < NS - 1); G = []; r0, r1 = rnd.uniform(.2, 1, 3) * rag[0], rnd.uniform(.2, 1, 3) * rag[1]; r0[1] *= .2; r1[1] *= .2
    for k in range(rows):
        u = k / (rows - 1); G.append([hull(np.clip(t0 + (t1 - t0) * u + r0[j] * (1 - u) ** 3 - r1[j] * u ** 3, 0, 1), s0 + (s1 - s0) * f, lap * f + kick * u ** 2.5, side) for j, f in enumerate((0, .5, 1))])
    return M.sheet(G, thick)


FLOATS = [(A(.22, 6.75, 3.92), .86), (A(-.86, 7.80, 3.80), .68), (A(.82, 8.12, 3.86), .72), (A(-.12, 8.95, 3.98), .78), (A(-.80, 9.72, 3.72), .58), (A(.62, 9.98, 3.78), .62)]
GLOWS = [(tuple(A(0, 7.0, 4.2)), 4.2, .85), (tuple(A(0, 9.2, 4.2)), 3.6, .75)]

# upper half of the bill: y, z, half width, half height
BILL = [(5.10, 6.02, 1.00, .78), (6.00, 5.90, .92, .62), (7.30, 5.72, .78, .44), (9.00, 5.62, .68, .35), (10.8, 5.72, .66, .31), (12.4, 6.00, .74, .31), (13.7, 6.30, .82, .34), (14.7, 6.36, .70, .38), (15.40, 5.98, .52, .42), (15.72, 5.28, .34, .33), (15.66, 4.50, .17, .18), (15.46, 3.90, .03, .04)]


def bill():
    P = np.array(BILL); d = np.gradient(P[:, :2], axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); R = []
    for (y, z, w, h), (dy, dz) in zip(BILL, d):
        up = A(-dz, dy)                                                                  # across the bill, in the side plane
        R.append([A(x * w, y + up[0] * k * h, z + up[1] * k * h) for x, k in ((-1, -.25), (-.86, .22), (-.44, .52), (-.20, 1.0), (.20, 1.0), (.44, .52), (.86, .22), (1, -.25), (.70, -.52), (.18, -.30), (-.18, -.30), (-.70, -.52))])
    return M.loft(R)


def build_boat(cr, st, rope):
    """The hull on the part Jaw, the floats in it as the weak spot."""
    lit = lambda p, g=1.0: lit_by(p, GLOWS, gain=g)
    cream = lit(boatpaint(st, "#d8cba0", seed=1, chip=.52, slime=.20, under="#7d3a24"), .9); orange = lit(boatpaint(st, "#c0662c", seed=2, chip=.56, slime=.30, under="#d8cba0"), .9); orange2 = lit(boatpaint(st, "#ad5526", seed=5, chip=.62, slime=.40, under="#d8cba0"), .9); low = lit(boatpaint(st, "#5b2a20", seed=3, chip=.55, slime=.75), .9); wood = lit(st("wood", 4, base="#6d553b", axis=(0, 1, 0), wet=.35)); cross = lit(st("wood", 6, base="#75593b", axis=(1, 0, 0), wet=.35)); brass = st("plate", 3)
    col = [cream, orange, orange2, orange, low]
    for i in range(NS):
        cr.add("Jaw", strake(1, i, 0, 1, seed=i + 1), col[i], crease=38)
        if i == 2: cr.add("Jaw", strake(-1, i, 0, .36, seed=31, rows=5, rag=(0, .09)), col[i], crease=38); cr.add("Jaw", strake(-1, i, .66, 1, seed=32, rows=5, rag=(.10, 0)), col[i], crease=38)
        elif i == 1: cr.add("Jaw", strake(-1, i, 0, .50, seed=33, rows=6, rag=(0, .10), kick=.42), col[i], crease=38); cr.add("Jaw", strake(-1, i, .58, 1, seed=34, rows=5, rag=(.07, 0)), col[i], crease=38)
        else: cr.add("Jaw", strake(-1, i, 0, 1, seed=i + 11), col[i], crease=38)
    keel = [hull0(t, 1) + A(0, 0, -.02) for t in (.0, .2, .45, .7, .88)] + [hull0(1, s) + A(0, .10, 0) for s in (.92, .62, .30, 0)] + [A(0, Y0 + LEN + .10, 5.98)]
    cr.add("Jaw", M.sweep(keel, [.17] * 5 + [.18, .19, .20, .20, .17], 4, sec=[(-1, -1), (1, -1), (1, 1), (-1, 1)], ref=(1, 0, 0)), low, crease=30)
    for s in (1, -1): cr.add("Jaw", M.sweep([hull(t, 0, .03, s) + A(0, 0, .06) for t in (0, .15, .32, .5, .68, .84, 1)], .14, 4, sec=[(-1.1, -.9), (1.1, -.9), (1.1, .9), (-1.1, .9)], ref=(0, 0, 1)), wood, crease=30)
    # transom: three boards that stand on end
    for k, (a, b, z) in enumerate(((-1.20, -.42, 4.92), (-.44, .40, 5.02), (.38, 1.20, 4.86))): cr.add("Jaw", M.plate([(a, 3.05 + .28 * (k != 1)), (b, 3.05 + .28 * (k != 1)), (b, z), ((a + b) / 2, z + .10), (a, z - .06)], .17, (0, Y0 + .06, 0)), cream if k == 1 else orange, crease=30)
    for t in (.18, .42, .60, .79): cr.add("Jaw", M.sweep([hull(t, s, -.10, sd) for sd, ss in ((1, (.02, .3, .62, 1)), (-1, (.62, .3, .02))) for s in ss], .10, 4, ref=(0, 1, 0)), wood, crease=50)
    y = Y0 + .66 * LEN; cr.add("Jaw", M.plank((-1.66, y, 4.16), (1.66, y + .05, 4.22), .62, .15, up=(0, 0, 1)), cross, crease=30); y = Y0 + .845 * LEN; cr.add("Jaw", M.plank((-.95, y, 4.70), (.95, y, 4.70), .55, .14), cross, crease=30)
    cr.add("Weak_Floats", sum((M.ball(c, r, 12, 7, np.asarray(rot(20 * i, 35 * i, 0), float)) for i, (c, r) in enumerate(FLOATS)), None), glass(FLOATS), on="Jaw", crease=80)
    net = []                                                                             # cords that hold the floats down
    for k, (a, b) in enumerate((((-1.6, 6.2), (1.5, 8.6)), ((1.45, 6.1), (-1.72, 8.7)), ((-1.72, 7.6), (1.55, 10.3)), ((1.68, 7.5), (-1.5, 10.4)), ((-.9, 5.7), (-.75, 10.9)), ((.75, 5.6), (.65, 10.9)))):
        q = []
        for u in np.linspace(0, 1, 8):
            p = A(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, 3.55); h = [c[2] + np.sqrt(max((r + .05) ** 2 - np.hypot(*(p - c)[:2]) ** 2, 0)) for c, r in FLOATS if np.hypot(*(p - c)[:2]) < r + .04]; p[2] = max(h + [3.62 + .5 * abs(2 * u - 1) ** 2]); q.append(p)
        net.append(q)
    for q in net: cr.add("Jaw", ropemesh(q, .055, 4), lit(twisted(q, twist=4), .7), crease=60)
    # rowlocks, and a broken oar still jammed in the left one
    for s in (1, -1):
        b = hull(.40, 0, 0, s) + A(0, 0, .14); cr.add("Jaw", M.rod(b - A(0, 0, .25), b + A(0, 0, .15), .125, .09, n=6) + M.sweep([b + A(0, sn(q) * .24, .32 - cs(q) * .24) for q in np.radians((-125, -80, -30, 30, 80, 125))], [.05, .075, .08, .08, .075, .05], 5, ref=(1, 0, 0)), brass, crease=40)
    b = hull(.40, 0, 0, -1) + A(0, 0, .46); a, e = b + A(1.20, -1.30, -.48), b + A(-1.40, 1.52, .60); d = nrm(e - a); ow = boatpaint(st, "#cfc29a", seed=12, chip=.60, axis=tuple(d), slime=.2)
    cr.add("Jaw", M.rod(a, b + d * .9, .105, n=6), ow, crease=40); w = nrm(np.cross(d, (0, 0, 1))); R = [[b + d * t + w * x * k + np.cross(w, d) * y * .06 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for t, k in ((.62, .11), (1.05, .32), (1.75, .38))]
    cr.add("Jaw", M.loft(R + [[b + d * 2.10 + w * .10]]), ow, crease=30); cr.add("Jaw", M.spike(b + d * 1.70 - w * .24, b + d * 2.28 - w * .30, .09, 4), ow, crease=30)


def lashing(cr, rope):
    """Rope that ties the boat to the stumps of the bird's own lower bill."""
    for s in (1, -1):
        for k, t in enumerate((.10, .20)):
            c = hull(t, .06, .06, s) + A(-.02 * s, 0, .10); d = hull(t + .05, 0, 0, s) - hull(t - .05, 0, 0, s); q = coil(c, d, .40 - .03 * k, .38 - .03 * k, .085, 2, n=7, m=4, seed=k); cr.add("Jaw", ropemesh(q, .095, 4), twisted(q, seed=k), crease=60, shadow=False)


def painter(cr, st):
    """The frayed end of the mooring rope, which still hangs from the ring on the bow and swings."""
    b = BOW_RING; cr.add("Jaw", M.sweep([b + A(0, -.12 - .15 * cs(q), .16 * sn(q)) for q in np.radians((180, 120, 60, 0, -60, -120, -178))], .045, 4, ref=(1, 0, 0)), st("plate", 3), crease=40, shadow=False)
    q = [b + A(.05 * sn(t * 2.2), .02 * sn(t * 3), .06 - t) for t in (0, .28, .58, .90, 1.20)]; cr.add("Painter", ropemesh(q, .075, 5), twisted(q, seed=9), crease=60)
    c = q[-1] + A(0, 0, -.08); cr.add("Painter", M.ball(c, .20, 7, 5), twisted(coil(c, (.3, .2, 1), .16, .16, .08, 3, n=8), seed=4), crease=60)
    for k in range(4): a = k * 1.57 + .5; e = c + A(cs(a) * .20, sn(a) * .20, -.48 - .10 * (k % 2)); cr.add("Painter", M.spike(c + A(cs(a) * .07, sn(a) * .07, -.10), e, .075, 4), twisted([c, e], base="#b7a274", twist=6, seed=k), crease=50)
