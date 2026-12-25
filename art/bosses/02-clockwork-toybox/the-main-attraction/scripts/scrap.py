"""Things a giant magnet has pulled in: nails, screws, keys, forks, springs, gears, jacks, spanners.  Every piece starts at `a` and points along `d`."""
import math
from kit import *

STEEL, BRASS_, RUST_, RED_, BLUE_ = "steel", "brass", "rusty", "red", "blue"


def _end(a, d, L): a = np.asarray(a, float); d = np.asarray(d, float); return a, a + d / np.linalg.norm(d) * L


def nail(a, d, L=2.0, r=.10, head=False, n=5):
    """head=True: hangs on by its point and shows its flat head."""
    a, b = _end(a, d, L); h = .055 / L * 1.6
    return mesh.lathe(a, b, [(0, r), (1 - 3.2 * r / L, r), (1, 0)], n) if not head else mesh.lathe(a, b, [(0, r * .8), (1 - h, r), (1 - h, r * 2.5), (1, r * 2.3)], n)


def screw(a, d, L=2.0, r=.13, turns=5, n=6, head=False):
    a, b = _end(a, d, L); p = [(0, r * .7)] if head else [(0, r * .9), (.10, r * .9)]; s, e = (.02, .72) if head else (.12, .88)
    for i in range(turns): t = s + (e - s) * i / turns; w = (e - s) / turns; k = 1 if head else 1 - .45 * (i / turns); p += [(t + w * .25, r * .70 * k), (t + w * .65, r * 1.25 * k)]
    p += [(.80, r * .85), (.93, r * .85), (.93, r * 2.0), (1, r * 1.55)] if head else [(1, 0)]; return mesh.lathe(a, b, p, n)


def bolt(a, d, L=1.5, r=.17):
    """Hexagon head at the far end."""
    a, b = _end(a, d, L); return mesh.lathe(a, b, [(0, r), (.74, r), (.74, r * 1.95), (.94, r * 1.95), (1, r * 1.6)], 6)


def spring(a, d, L=1.8, R=.26, r=.055, turns=5): a, b = _end(a, d, L); return mesh.spring(a, b, R, r, turns, 7, 3)


def _flat(pts, thick, a, d, up, ch=0.0):
    """Cut-out whose +Z of the drawing runs along d and whose face looks along `up`."""
    return mesh.plate(pts, thick, ch=ch).at(a, frame(d, up))


def key(a, d, L=2.0, up=(0, 0, 1), r=.10):
    """Old door or clock key, bow outwards."""
    a, b = _end(a, d, L); u = (b - a) / L; M = frame(u, up); R = L * .17; bow = mesh.ring(b - u * R, R, r * .95, M[:, 1], 9, 4)
    bit = mesh.plate([(-.02, .06 * L), (.20 * L, .06 * L), (.20 * L, .13 * L), (.12 * L, .13 * L), (.12 * L, .18 * L), (.20 * L, .18 * L), (.20 * L, .26 * L), (-.02, .26 * L)], r * 1.3).at(a, M)
    return mesh.rod(a, b - u * R * 1.9, r, n=6) + bow + bit + mesh.rod(b - u * R * 2.35, b - u * R * 2.0, r * 1.7, n=6)


def fork(a, d, L=2.0, up=(0, 0, 1)):
    w = .13 * L; k = .055 * L; p = [(-.035 * L, 0), (.035 * L, 0), (.03 * L, .52 * L), (w, .62 * L), (w, L), (w - k, L * .985), (w - k, .74 * L), (k / 2, .74 * L), (k / 2, L), (-k / 2, L * .985), (-k / 2, .74 * L), (-w + k, .74 * L), (-w + k, L), (-w, L * .985), (-w, .62 * L), (-.03 * L, .52 * L)]
    return _flat(p, .09, a, d, up)


def spanner(a, d, L=2.0, up=(0, 0, 1)):
    h = .15 * L; p = [(-.05 * L, 0), (.05 * L, 0), (.05 * L, .66 * L), (h, .76 * L), (h, .93 * L), (.55 * h, L), (.42 * h, .84 * L), (-.42 * h, .84 * L), (-.55 * h, L), (-h, .93 * L), (-h, .76 * L), (-.05 * L, .66 * L)]
    return _flat(p, .16, a, d, up, .035)


def spoon(a, d, L=2.0, up=(0, 0, 1)):
    a, b = _end(a, d, L); M = frame(b - a, up); return mesh.rod(a, a + (b - a) * .72, .055, .075, 5) + mesh.ball(a + (b - a) * .84, (.155 * L, .035 * L, .185 * L), 8, 4, M)


def gear(c, axis, r=.6, w=.16, n=9, hole=True):
    M = frame(axis); g = mesh.plate(mesh.gear(n, r, r * .76, .46), w, ch=.025).at(c, M @ rot(90, 0, 0)); A = M[:, 2]
    return g + mesh.rod(np.asarray(c, float) - A * w * .85, np.asarray(c, float) + A * w * .95, r * .30, n=7, ch=.03) if hole else g


def jack(c, r=.42, R=None, k=.055):
    """Six-armed playing piece: four arms end in balls, two in points."""
    M = np.eye(3) if R is None else R; c = np.asarray(c, float); out = None
    for i in range(3):
        e = M[:, i]; out = mesh.rod(c - e * r, c + e * r, k, n=4) + out if i < 2 else mesh.lathe(c - e * r * 1.2, c + e * r * 1.2, [(0, 0), (.5, k * 1.5), (1, 0)], 4) + out
        if i < 2: out = out + mesh.ball(c - e * r, k * 2.1, 5, 3) + mesh.ball(c + e * r, k * 2.1, 5, 3)
    return out


def engine(c, R, k=1.0):
    """Tin steam engine, wheels on local z = 0, driving along local +Y.  -> {material: mesh}"""
    m = lambda q: q.at(c, R, k); B, X, S = mesh.box, mesh.rod, mesh.lathe
    blue = B((0, -.62, .92), (.86, .74, 1.02), .05) + X((0, -.30, .80), (0, .86, .80), .37, n=10, ch=.05)
    red = B((0, .06, .36), (.78, 1.90, .20), .04) + B((0, -.62, 1.49), (1.06, .98, .13), .05) + mesh.plate([(-.44, 0), (.44, 0), (.30, .42), (-.30, .42)], .10).at((0, 1.13, .10), rot(-32, 0, 0))
    brass_ = X((0, .84, .80), (0, .98, .80), .40, n=10, ch=.04) + S((0, .62, 1.05), (0, .62, 1.78), [(0, .13), (.55, .13), (.72, .25), (1, .22)], 8) + S((0, .12, 1.08), (0, .12, 1.42), [(0, .20), (.6, .18), (1, .05)], 7) + X((0, .97, .80), (0, 1.06, .80), .15, n=6)
    wheels = sum((X((s * .40, y, r), (s * .56, y, r), r, n=9, ch=.03) for s in (-1, 1) for y, r in ((-.56, .40), (.16, .28), (.74, .28))), None); rods = sum((B((s * .60, .02, .30), (.06, 1.30, .09)) for s in (-1, 1)), None)
    return dict(blue=m(blue), red=m(red), brass=m(brass_), steel=m(wheels + rods))


def cymbal(c, axis, r=1.05):
    """Tin cymbal with a leather loop's knob in the middle."""
    a = unit(np.asarray(axis, float)); c = np.asarray(c, float); return mesh.lathe(c - a * .02, c + a * .25, [(0, r * .97), (.20, r), (.45, r * .44), (.82, r * .28), (1, r * .12)], 14) + mesh.ball(c + a * .24, (.13, .13, .10), 6, 4, frame(a))


def horseshoe(c, axis, R=.55, r=.10, turn=0):
    M = frame(axis) @ rot(0, 0, turn); return mesh.sweep([np.asarray(c, float) + M @ np.array([R * math.sin(a) * (1.06 if abs(a) < 2 else .92), -R * math.cos(a) * 1.15, 0]) for a in np.linspace(-2.45, 2.45, 11)], [r] * 11, 4, sec=[(-1, -1.5), (1, -1.5), (1, 1.5), (-1, 1.5)], ref=M[:, 2])
