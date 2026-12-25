"""The half of a menagerie wagon's cage that Cagebreaker still wears: flat iron hoops, square bars, a torn door, ice frozen into the corners.
Built upright round the origin (floor of the cage at z = 0, open torn end towards +y), then put on the hound's back in one move."""
import math
from kit import *
from icelib import slab, poly, nrm, E

HW, Z1, TOP = 1.41, 2.80, 3.78                              # half width, height of the straight sides, height of the arched roof
Y0, Y1, Y2 = -1.62, -.18, 1.12                              # rear, middle and front hoop


def flat(path, across, w=.17, t=.085):
    """Flat iron bar bent along a path.  across: the direction of its width."""
    P = [E(p) for p in path]; A = nrm(across); R = []
    for i, p in enumerate(P):
        d = nrm(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); a = nrm(A - d * (A @ d)); n = np.cross(d, a); k = 1.0
        if 0 < i < len(P) - 1: k = 1 / max(.6, float(nrm(P[i + 1] - p) @ d))                     # keeps its thickness round a corner
        R.append([p - a * w / 2 - n * t / 2 * k, p + a * w / 2 - n * t / 2 * k, p + a * w / 2 + n * t / 2 * k, p - a * w / 2 + n * t / 2 * k])
    return mesh.loft(R)


def bar(a, b, r=.062, r2=None): return mesh.rod(a, b, r, r2, 4)


def bent(path, r=.066, tip=.035): R = [r] * (len(path) - 1) + [tip]; return mesh.sweep([E(p) for p in path], R, 4, ref=(0, 1, .2))


def arch(x):
    """Height of the roof at x."""
    return Z1 + (TOP - Z1) * math.sqrt(max(0.0, 1 - (abs(x) / HW) ** 2.2))


def hoop(y, a=-1.0, b=1.0, legs=(0.0, 0.0)):
    """Arched frame at y from x = a to x = b (shares of the half width); legs: how low each side reaches, None for no leg."""
    P = []
    if legs[0] is not None and a <= -1: P.append((-HW, y, legs[0]))
    for u in np.linspace(a, b, 9 if b - a > 1.5 else 5): P.append((HW * u, y, arch(HW * u)))
    if legs[1] is not None and b >= 1: P.append((HW, y, legs[1]))
    return flat(P, (0, 1, 0))


def peel(x, y, z, L, out, up, r=.062, sx=1):
    """A bar torn loose at one end: it leaves (x, y, z), runs on forwards for L and curls outwards and up or down, always in the same smooth bow."""
    return bent([(x, y, z), (x + sx * out * .10, y + L * .34, z + up * .10), (x + sx * out * .42, y + L * .70, z + up * .42), (x + sx * out, y + L, z + up)], r, .04)


def rib(s, y, top, length, reach, out):
    """A side bar that still hangs from the eaves rail but was pushed out and forwards by the hound's shoulders: one of a row of iron ribs."""
    x = s * HW; return bent([(x, y, top), (x + s * out * .35, y + reach * .10, top - length * .34), (x + s * out * .85, y + reach * .42, top - length * .70), (x + s * out, y + reach, top - length)], .066, .036)


def iron():
    """-> the iron, everything that turns with the cage"""
    m = hoop(Y0) + hoop(Y1, legs=(-.02, .30)) + hoop(Y2, -1.0, 1.0, (1.62, 2.05))
    q = lambda x, y, z: (x, y, z)
    # rails that run along it: sills, eaves, two in the roof and the ridge; every one is torn off at the front
    m += flat([q(-HW, Y0, .06), q(-HW, .50, .06), q(-HW - .05, .86, .10), q(-HW - .17, 1.16, .28)], (0, 0, 1), .19) + flat([q(HW, Y0, .06), q(HW, Y1 + .1, .06), q(HW + .04, .24, .08), q(HW + .14, .50, .22)], (0, 0, 1), .19)
    m += flat([q(-HW, Y0, Z1), q(-HW, 1.2, Z1), q(-HW - .06, 1.52, Z1 + .05), q(-HW - .20, 1.84, Z1 + .22)], (0, 0, 1), .16) + flat([q(HW, Y0, Z1), q(HW, 1.18, Z1), q(HW + .05, 1.42, Z1 + .03)], (0, 0, 1), .16)
    m += flat([q(-HW, Y0, 1.45), q(-HW, .22, 1.45)], (0, 0, 1), .12, .07) + flat([q(HW, Y0, 1.45), q(HW, Y1, 1.45)], (0, 0, 1), .12, .07)
    x = .78; m += bar(q(-x, Y0, arch(x)), q(-x, Y2 + .02, arch(x)), .055) + bar(q(x, Y0, arch(x)), q(x, Y2 + .02, arch(x)), .055)
    m += peel(-x, Y2 - .02, arch(x), .62, .14, .44, .055, -1) + peel(x, Y2 - .02, arch(x), .40, .10, .20, .055, 1)
    m += flat([q(0, Y0 - .10, TOP + .02), q(0, 1.12, TOP + .02), q(.02, 1.44, TOP + .09), q(.05, 1.70, TOP + .30)], (1, 0, 0), .20, .09)
    # sides: straight at the back, pushed open like ribs at the front
    for y in (-1.26, -.90, -.54): m += bar(q(-HW, y, .02), q(-HW, y, Z1 + .05)) + bar(q(HW, y, .02), q(HW, y, Z1 + .05))
    m += bar(q(-HW, .20, .02), q(-HW, .20, Z1 + .05))
    m += rib(-1, .52, Z1 + .04, 2.10, .66, .17) + rib(-1, .84, Z1 + .04, 1.62, .78, .23) + rib(1, .16, Z1 + .04, 2.02, .58, .15) + rib(1, .50, Z1 + .04, 1.70, .74, .21) + rib(1, .84, Z1 + .04, 1.18, .70, .23)
    m += bar(q(-HW, .54, .02), q(-HW - .05, .72, .46), .06, .034) + bar(q(HW, .16, .02), q(HW + .06, .30, .40), .06, .034)
    # back wall: bars on the right half, the doorway on the left
    for x in (.24, .64, 1.02): m += bar(q(x, Y0, .02), q(x, Y0, arch(x) + .03))
    for x in (-.42, -.95): m += bar(q(x, Y0, Z1 - .02), q(x, Y0, arch(x) + .03), .055)
    m += flat([q(-HW, Y0, .06), q(HW, Y0, .06)], (0, 0, 1), .19) + flat([q(-HW, Y0, Z1), q(HW, Y0, Z1)], (0, 0, 1), .15)
    m += mesh.box((-HW, Y0 - .01, 1.35), (.19, .19, .24), .02)                                # the knuckle of the door's last hinge
    # what it lies on: two cross bars over loin and rump
    for y, z in ((-.52, 1.06), (.34, 1.24)): m += bar(q(-HW - .06, y, z), q(HW + .06, y, z), .085)
    return m


DOOR = (-HW, Y0 - .02, 1.35)                                # its last hinge


def door():
    """Shut position: in the doorway, hanging from the upper hinge.  -> iron, padlock"""
    x0, x1, z0, z1, y = -HW + .05, .15, .16, Z1 - .16, Y0 - .06; q = lambda x, z: (x, y, z)
    m = flat([q(x0, z0), q(x0, z1)], (0, 1, 0), .13, .10) + flat([q(x1, z0), q(x1, z1)], (0, 1, 0), .13, .10) + flat([q(x0 - .05, z0 + .04), q(x1 + .05, z0 + .04)], (0, 1, 0), .12, .10) + flat([q(x0 - .05, z1 - .04), q(x1 + .05, z1 - .04)], (0, 1, 0), .12, .10) + flat([q(x0, 1.34), q(x1, 1.34)], (0, 1, 0), .11, .09)
    for k in (.27, .5, .73): m += bar(q(x0 + (x1 - x0) * k, z0), q(x0 + (x1 - x0) * k, z1), .05)
    m += mesh.box((-HW, Y0 - .045, 1.35), (.22, .21, .36), .03)
    c = (x1 + .04, y - .13, 1.18); lock = mesh.box(c, (.36, .17, .34), .05) + mesh.sweep([(c[0] - .11, c[1], c[2] + .12), (c[0] - .10, c[1], c[2] + .34), (c[0] + .10, c[1], c[2] + .34), (c[0] + .11, c[1], c[2] + .12)], .035, 4)
    return m, lock


def pane(c, n, pts, t=.12): return slab(pts, t, c, n, (0, 0, 1), .05)


def panes():
    """Plates of ice frozen between the bars, highest in the back corners.  Points are (across, up) on a wall."""
    s = 1.0; o = []
    o.append(slab([(-.02, -.05), (.92, -.05), (1.0, .32), (.62, .52), (.55, 1.02), (.26, .88), (.10, 1.66), (-.02, 1.72)], .13, (HW, Y0 + .02, .10), (1, 0, 0), (0, 0, 1), .05))            # right wall, back corner
    o.append(slab([(.02, -.05), (.02, 2.05), (-.16, 1.90), (-.30, 1.22), (-.62, .98), (-.70, .40), (-1.12, .26), (-1.16, -.05)], .13, (-HW, Y0 + .02, .10), (-1, 0, 0), (0, 0, 1), .05))         # left wall, back corner
    return o


def roof_ice():
    """Slabs that slid off nothing: snow that froze over the back of the roof, with a broken front edge."""
    o = []
    for s, x, y, tip, pts in ((-1, .46, .62, .20, [(-.52, -.78), (.40, -.86), (.52, -.10), (.38, .46), (.10, .98), (-.20, .62), (-.52, .80)]), (-1, 1.10, .40, .92, [(-.40, -.62), (.34, -.56), (.44, .10), (.16, .34), (.02, .74), (-.40, .52)]), (1, .44, .30, .20, [(-.50, -.50), (.36, -.46), (.44, .04), (.20, .52), (-.12, .30), (-.50, .58)])):
        o.append(slab([(q[0] * s, q[1]) for q in pts][::s], .17, (s * x, Y0 + y, arch(x) + .09), (s * math.sin(tip), 0, math.cos(tip)), (0, 1, 0), .07))
    return o


def icicles():
    """Under the eaves, the sills and the ridge."""
    m = None; g = np.random.default_rng(4)
    for x, y, z, L, r in ((HW, -1.42, Z1, .92, .095), (HW, -1.08, Z1, .50, .075), (HW, -.72, Z1, .72, .085), (HW, -.02, Z1, .42, .07), (-HW, -1.44, Z1, .70, .09), (-HW, -.72, Z1, .96, .095), (-HW, -.36, Z1, .46, .07), (-HW, .36, Z1, .60, .08), (HW, -.24, .05, .26, .07), (-HW, .10, .05, .30, .07), (-HW, .42, .05, .20, .06), (.34, Y0, Z1, .62, .08), (.80, Y0, Z1, .40, .07), (-.70, Y0, Z1, .34, .07), (0, .10, TOP, .52, .08), (0, .52, TOP, .34, .065)):
        a = (x, y, z + .02); m = mesh.shard(a, (x + float(g.uniform(-.03, .03)), y + float(g.uniform(-.03, .03)), z - L), r, 4, int(g.integers(99))) + m
    return m
