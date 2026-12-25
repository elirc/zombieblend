"""Measurements and hard parts of Penny Turnstile: her crooked iron post, the five rows of arms, and the pieces they are built from.  Blender axes, studs, x > 0 is her right."""
from kit import *
import mesh as M

PI = math.pi
A = lambda *q: np.array(q, float)
# row: height, turn of the row (degrees, + brings the right arm forward), extra turn of the left arm, reach of the right and of the left arm
ROWS = [(11.02, 20, 8, 3.10, 2.62), (9.72, -27, -8, 4.35, 5.00), (8.36, 36, 7, 5.35, 3.95), (7.00, -38, 10, 3.25, 4.65), (5.62, 22, -9, 2.85, 2.10)]
SOCK = .70                                                                                  # where an arm is hinged: studs from the middle of the post


def post_y(z): return float(smooth_interp(np.array([z]), [4.0, 5.6, 7.4, 9.2, 10.8, 12.0], [0, -.14, -.34, -.30, .06, .34])[0])      # she stands crooked, like a spine


def way(i, s):
    """Direction in which arm s (1 right, -1 left) of row i points at rest."""
    a = math.radians(ROWS[i][1] + (0 if s > 0 else ROWS[i][2])); return A(math.cos(a), math.sin(a), 0) * s


def drop(i, s): R = ROWS[i][3 if s > 0 else 4]; return .72 * R + (.12 if s > 0 else -.10)


def along(i, s, u):
    """Point on the middle line of an arm: u = 0 at the hinge, 1 at the tip.  It leaves the post nearly level and then hangs."""
    R, D, z = ROWS[i][3 if s > 0 else 4], drop(i, s), ROWS[i][0]; return A(0, post_y(z), z) + way(i, s) * (SOCK + (R - SOCK) * (1 - (1 - u) * abs(1 - u) ** .18)) + A(0, 0, -D * (.26 * u + .74 * u * abs(u) ** .75))


ELBOW = .50


def tube(pts, rs, n=7, cap=True):
    """Pipe with softly rounded ends."""
    P = [A(*p) for p in pts]; rs = [rs] * len(P) if np.isscalar(rs) else list(rs)
    if cap: a, b = unit(P[0] - P[1]), unit(P[-1] - P[-2]); P = [P[0] + a * rs[0] * .55] + P + [P[-1] + b * rs[-1] * .55]; rs = [rs[0] * .55] + rs + [rs[-1] * .55]
    return M.sweep(P, rs, n)


def band(a, d, r, w, n=8, k=.7):
    """Fitting round a pipe: a point on it, its direction, radius, width."""
    d = unit(np.asarray(d, float)); a = np.asarray(a, float); return M.lathe(a - d * w / 2, a + d * w / 2, [(0, r * k), (.30, r), (.70, r), (1, r * k)] if n > 7 else [(0, r * k), (.5, r), (1, r * k)], n)


def frond(p, L, w, lean=(0, 0), seed=0, n=4, face=0.0):
    """One hanging blade of kelp, wavy and narrow at the end."""
    q = np.random.default_rng(seed); p = A(*p); a = math.radians(face); sx = A(math.cos(a), math.sin(a), 0); sy = A(-math.sin(a), math.cos(a), 0); rows = []
    for i in range(n + 1):
        t = i / n; c = p + A(lean[0] * t, lean[1] * t, -L * t) + sy * .16 * L * .3 * math.sin(3.1 * t + q.uniform(0, 6)) * min(t * 2, 1); h = w / 2 * (.65 + .75 * math.sin(PI * min(t * .9 + .1, 1))) * (1 if i < n else .22); tw = sy * math.sin(4 * t + q.uniform(0, 2)) * h * .5
        rows.append([c - sx * h - tw, c + sx * h + tw])
    return M.sheet(rows, [.07] * n + [.04])


def shells(at, seed=0, k=5):
    """Barnacles: [(point, normal, radius), ...]"""
    q = np.random.default_rng(seed); return sum((M.barnacle(p, n, r, r * q.uniform(.95, 1.5), k, seed + i) for i, (p, n, r) in enumerate(at)), None)


def crust(f, lo, hi, n, seed, r=(.09, .2), where=None, gap=.28):
    """Barnacles scattered over a sculpted shape."""
    P, N = scatter(f, lo, hi, n, seed, where, gap); q = np.random.default_rng(seed + 5); return shells([(p, m, q.uniform(*r)) for p, m in zip(P, N)], seed)


def gearplate(c, n, r1, r2, th):
    """Ratchet wheel lying flat round the post, its teeth raked one way."""
    o = []
    for i in range(n):
        for u, r in ((0, r2), (.62, r1), (.74, r1 * .985), (.80, r2)): a = 2 * PI * (i + u) / n; o.append((r * math.cos(a), r * math.sin(a)))
    return M.plate(o, th, ch=0).at(c, rot(90, 0, 0))
