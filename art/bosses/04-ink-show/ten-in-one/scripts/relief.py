"""Papier-mache masks as thin closed shells: an outline with cut-out eyes and mouth, a height for every point of it, and facets that follow the drawn ridges.
Mask space: x to the wearer's right, y out of the face, z up; the rim lies near y = 0."""
from kit import *

A = lambda *p: np.array(p, float)


# ================================================================ heights
def seg(x, z, a, b):
    """Distance to the segment a-b and the place along it (0..1)."""
    ax, az = a; dx, dz = b[0] - ax, b[1] - az; t = np.clip(((x - ax) * dx + (z - az) * dz) / max(dx * dx + dz * dz, 1e-9), 0, 1); return np.hypot(x - ax - t * dx, z - az - t * dz), t


def tent(a, b, h0, h1, w0, w1, p=1.0):
    """A ridge folded along a-b: h high in the middle, falling to nothing w away."""
    def f(x, z): d, t = seg(x, z, a, b); return (h0 + (h1 - h0) * t) * np.clip(1 - d / (w0 + (w1 - w0) * t), 0, 1) ** p
    return f


def pit(c, rx, rz, h, a=0.0):
    """A hollow (h < 0) or a swelling (h > 0) with round edges."""
    ca, sa = np.cos(np.radians(a)), np.sin(np.radians(a))
    def f(x, z): u, w = (x - c[0]), (z - c[1]); q = np.clip(1 - ((u * ca + w * sa) / rx) ** 2 - ((-u * sa + w * ca) / rz) ** 2, 0, 1); return h * q * q * (3 - 2 * q)
    return f


def dome(a, b, D, p=1.0): return lambda x, z: D * np.clip(1 - (x / a) ** 2 - (z / b) ** 2, -.25, 1) ** 1 * p


def lip(poly, w, h):
    """A raised edge all round a hole."""
    P = np.array(list(poly) + [poly[0]], float)
    def f(x, z): d = np.min([seg(x, z, P[i], P[i + 1])[0] for i in range(len(P) - 1)], 0); return h * np.clip(1 - d / w, 0, 1)
    return f


def both(f): return lambda x, z: f(x, z) + f(-x, z)
def total(*fs): return lambda x, z: sum(f(x, z) for f in fs)
def mirror(p): return [(-x, z) for x, z in p]


def closed(half):
    """Right half of an outline from top to bottom -> the whole outline."""
    l = [(-x, z) for x, z in half[::-1] if abs(x) > 1e-6]; return list(half) + l


# ================================================================ triangles
def delaunay(P):
    """Bowyer-Watson; P: (n, 2)."""
    P = np.asarray(P, float); n = len(P); m, s = P.mean(0), np.ptp(P, 0).max() * 40; Q = np.concatenate([P, m + s * A((0, 2), (-1.8, -1), (1.8, -1))]); T = np.array([[n, n + 1, n + 2]])

    def circ(T):
        a, b, c = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]; d = 2 * ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])); u, w = ((b - a) ** 2).sum(1), ((c - a) ** 2).sum(1)
        x = ((c[:, 1] - a[:, 1]) * u - (b[:, 1] - a[:, 1]) * w) / d; y = ((b[:, 0] - a[:, 0]) * w - (c[:, 0] - a[:, 0]) * u) / d; return np.stack([a[:, 0] + x, a[:, 1] + y], 1), x * x + y * y
    C, R2 = circ(T)
    for i in np.random.default_rng(1).permutation(n):
        bad = ((C - Q[i]) ** 2).sum(1) < R2 * (1 - 1e-12); B = T[bad]; E = np.concatenate([B[:, [0, 1]], B[:, [1, 2]], B[:, [2, 0]]]); key_ = np.sort(E, 1); _, ix, ct = np.unique(key_, axis=0, return_index=True, return_counts=True); E = E[ix[ct == 1]]; N = np.column_stack([E, np.full(len(E), i)]); c, r = circ(N)
        T = np.concatenate([T[~bad], N]); C = np.concatenate([C[~bad], c]); R2 = np.concatenate([R2[~bad], r])
    return T[(T < n).all(1)]


def _resample(poly, st):
    P = [np.array(p, float) for p in poly]; out = []
    for a, b in zip(P, P[1:] + P[:1]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / st))); out += [a + (b - a) * i / n for i in range(n)]
    return out


def _mesh2(loops, extra, inside):
    """Triangles between the loops through the extra points; an edge of a loop that is missing is halved until it is there.  -> points, triangles, how many of them lie on loops"""
    for _ in range(6):
        P = np.array([p for l in loops for p in l] + list(extra)); T = delaunay(P); e = {tuple(sorted(q)) for t in T for q in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}; o = 0; new = []; miss = 0
        for l in loops:
            q = []
            for i in range(len(l)):
                a, b = o + i, o + (i + 1) % len(l); q.append(l[i])
                if tuple(sorted((a, b))) not in e: q.append((P[a] + P[b]) / 2); miss += 1
            o += len(l); new.append(q)
        if not miss: break
        loops = new
    c = P[T].mean(1); T = T[inside(c)]; return P, T, sum(len(l) for l in loops), loops


def relief(outline, holes, h, lines=(), step=.40, t=.14, edge=.45, hole_edge=.35, seed=0, back=1.9):
    """The shell.  h(x, z): height of the face.  lines: folds, given as point lists that get their own points.  t: thickness.  back: how much coarser the hollow side is."""
    rnd = np.random.default_rng(seed); outline = [tuple(p) for p in outline]; loops = [_resample(outline, edge)] + [_resample(q, hole_edge) for q in holes]
    dist = lambda q: np.max([poly2(q.astype(F), np.array(outline, F))] + [-poly2(q.astype(F), np.array(k, F)) for k in holes], 0); inside = lambda q: dist(q) < 0
    ridge_ = []
    for l in lines:
        for a, b in zip(l, l[1:]): n = max(1, int(np.ceil(np.hypot(b[0] - a[0], b[1] - a[1]) / (step * .8)))); ridge_ += [np.array(a, float) + (np.array(b, float) - a) * i / n for i in range(n)]
        ridge_.append(np.array(l[-1], float))

    def fill(st, base):
        P = np.array([p for l in loops for p in l]); keep = []; lo, hi = P.min(0), P.max(0)
        for p in base:
            if inside(p[None])[0] and -dist(p[None])[0] > .10 * st + .03 and all(np.hypot(*(p - q)) > .30 * st for q in keep): keep.append(p)
        zs = np.arange(lo[1] + st * .4, hi[1], st * .87)
        for j, z in enumerate(zs):
            for x in np.arange(-np.ceil(max(-lo[0], hi[0]) / st) * st + (j % 2) * st / 2, hi[0], st):
                p = np.array([x, z]) + rnd.uniform(-.10, .10, 2) * st
                if inside(p[None])[0] and -dist(p[None])[0] > .42 * st and all(np.hypot(*(p - q)) > .66 * st for q in keep): keep.append(p)
        return keep
    P, T, k, loops = _mesh2(loops, fill(step, ridge_), inside); P2, T2, k2, loops2 = _mesh2(loops, fill(step * back, []), inside); assert k == k2, "the hollow side needs other points on the edge than the face"
    H = h(P[:, 0], P[:, 1]); H2 = h(P2[:, 0], P2[:, 1]) - t; H2[:k] = H[:k] - t
    for _ in range(12):                                                                      # nowhere may the hollow side come through the face
        a, b, c = P2[T2[:, 0]], P2[T2[:, 1]], P2[T2[:, 2]]; d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); moved = False
        S = np.concatenate([P[k:], P[T].mean(1)]); HS = np.concatenate([H[k:], H[T].mean(1)])
        for p, y in zip(S, HS):
            u = ((p[0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (p[1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / d; w = ((b[:, 0] - a[:, 0]) * (p[1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (p[0] - a[:, 0])) / d; i = int(np.argmax(np.minimum(np.minimum(u, w), 1 - u - w))); q = T2[i]; W_ = np.array([1 - u[i] - w[i], u[i], w[i]]); over = W_ @ H2[q] - (y - .6 * t)
            if over > 0:
                fr = q >= k
                if fr.any(): H2[q[fr]] -= over / max(W_[fr].sum(), .25) * 1.02; moved = True
        if not moved: break
    o = len(P); V = np.concatenate([np.stack([P[:, 0], H, P[:, 1]], 1), np.stack([P2[:, 0], H2, P2[:, 1]], 1)])
    area = lambda P, T: (P[T[:, 1], 0] - P[T[:, 0], 0]) * (P[T[:, 2], 1] - P[T[:, 0], 1]) - (P[T[:, 1], 1] - P[T[:, 0], 1]) * (P[T[:, 2], 0] - P[T[:, 0], 0])
    T = np.where((area(P, T) > 0)[:, None], T[:, ::-1], T); T2 = np.where((area(P2, T2) > 0)[:, None], T2, T2[:, ::-1]) + o                    # the face looks along +y
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); s = {tuple(e) for e in E.tolist()}; rim_ = [e for e in s if (e[1], e[0]) not in s]; assert all(max(e) < k for e in rim_), "the face has a stray hole"
    walls = [q for a, b in rim_ for q in ((b, a, a + o), (b, a + o, b + o))]; return mesh.Mesh(V, np.concatenate([T, T2, np.array(walls)]))


def pose(yaw=0, pitch=0, roll=0):
    """Which way a mask looks: yaw 0 forward, 90 to his right; pitch up; roll tips its head to its right."""
    return (rot(0, 0, -yaw) @ rot(pitch, 0, 0) @ rot(0, roll, 0)).astype(float)
