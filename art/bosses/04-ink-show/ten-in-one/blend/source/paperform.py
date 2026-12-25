"""Torn paper as closed meshes: cuffs, peeling strips, sheets laid over a sculpted body, flat cut blades."""
from kit import *

A = lambda *p: np.array(p, float)
unit3 = lambda q: np.asarray(q, float) / max(float(np.linalg.norm(q)), 1e-9)


def torn_ring(c, axis, r0, r1, L, n=14, rag=.45, seed=0, thick=.09, squash=(1, 1), front=(0, 1, 0), sink=.25):
    """Ragged end of a rolled sheet: starts at radius r0 round c, flares to r1 after L studs along axis, and ends in uneven points.  8 * n triangles."""
    M = frame(axis, front).astype(float); rnd = np.random.default_rng(seed); c = A(*c); R = [[], [], [], []]
    for i in range(n):
        a = 2 * np.pi * (i + rnd.uniform(-.18, .18)) / n; d = M @ A(np.cos(a) * squash[0], np.sin(a) * squash[1], 0); z = M[:, 2]; l = L * (1 - rag * (i % 2) * rnd.uniform(.7, 1.3) - rag * .35 * rnd.uniform(0, 1)); k = l / L; r = r0 + (r1 - r0) * k
        R[0].append(c + d * (r0 - thick) - z * sink); R[1].append(c + d * r0 - z * sink * .6); R[2].append(c + d * r + z * l); R[3].append(c + d * (r - thick * 1.1) + z * (l - .02))
    V = [p for q in R for p in q]; T = []
    for k in range(4):
        for i in range(n): a, b = k * n + i, k * n + (i + 1) % n; e, f = ((k + 1) % 4) * n + (i + 1) % n, ((k + 1) % 4) * n + i; T += [(a, b, e), (a, e, f)]
    return mesh.Mesh(V, T)


def peel(f, p, along, L=1.6, w=.8, hug=.35, curl=150, seed=0, n=6, cols=4, thick=.07, rag=.35, taper=.1, lift=.05):
    """A strip that has come unstuck: hugs the surface of f from p for `hug` of its length, then curls away by `curl` degrees and ends torn."""
    rnd = np.random.default_rng(seed); p = np.asarray(snap(f, A(*p)), float); N = unit3(normal(f, p)); d = unit3(A(*along) - N * (A(*along) @ N)); s = unit3(np.cross(N, d)); st = L / n; P = [p - N * lift]; turn = 0
    for i in range(n):
        u = (i + 1) / n
        if u <= hug + 1e-6: q = np.asarray(snap(f, P[-1] + d * st), float); m = unit3(normal(f, q)); P.append(q + m * lift * (.4 + u)); d = unit3(P[-1] - P[-2])
        else: a = np.radians(curl / max(n * (1 - hug), 1)); nn = unit3(np.cross(d, s)) * -1; nn = nn if nn @ N > 0 or turn else -nn; d0 = d; d = unit3(d * np.cos(a) + nn * np.sin(a)); turn += 1; P.append(P[-1] + d * st)
    rows = []
    for i, q in enumerate(P):
        hw = w / 2 * (1 - taper * i / n); dd = unit3(P[min(i + 1, n)] - P[max(i - 1, 0)]); row = []
        for j in range(cols):
            x = -1 + 2 * j / (cols - 1); e = rnd.uniform(-.06, .06) * w * (abs(x) > .99); o = 0
            if i == n: o = rag * L * (rnd.uniform(-.5, .5) if cols > 2 else 0) * (1 if j % 2 else -1)
            row.append(q + s * (x * hw + e) + dd * o)
        rows.append(row)
    return mesh.sheet(rows, thick)


def drape(f, ys, zc, a0, a1, cols=11, off=.10, flare=.45, seed=0, thick=.08, rag=.35, lift=None, xc=0.0):
    """A sheet laid over a body along y: at every y a fan of rays from (xc, y, zc) finds the skin of f between the angles a0 and a1 (0 = straight up, + = right).  Its lower edges are torn and stand off by `flare`; lift(y) raises whole rows."""
    rnd = np.random.default_rng(seed); rows = []
    for k, y in enumerate(ys):
        row = []
        for j in range(cols):
            u = j / (cols - 1); a = np.radians(a0 + (a1 - a0) * u); e = abs(2 * u - 1); d = A(np.sin(a), 0, np.cos(a)); t = np.linspace(.2, 5, 160); P = (A(xc, y, zc) + d * t[:, None]).astype(F); g = f(P); i = np.nonzero(g < 0)[0]; r = float(t[i[-1]]) if len(i) else .5
            r += off + (flare * max(e - .55, 0) / .45 if flare else 0) + (lift(y) if lift else 0); yy = y
            if j in (0, cols - 1): a += np.radians((a1 - a0) / cols * rag * rnd.uniform(-1, .9)) * (1 if j else -1); d = A(np.sin(a), 0, np.cos(a))
            if k in (0, len(ys) - 1): yy += rag * rnd.uniform(-.9, .9) * (1 if j % 2 else -1)
            row.append(A(xc, yy, zc) + d * r)
        rows.append(row)
    return mesh.sheet(rows, thick)


def blade(a, b, side, w, t=.10, mid=.38, bend=(0, 0, 0)):
    """Flat pointed piece of card from a to b: w wide at `mid` of its length, t thick, bowed by `bend`.  28 triangles."""
    a, b = A(*a), A(*b); d = unit3(b - a); s = A(*side); s = unit3(s - d * (s @ d)); o = np.cross(d, s); R = []
    for u, k in ((0, .62), (mid, 1), (.74, .55)): c = a + (b - a) * u + A(*bend) * 4 * u * (1 - u); R.append([c - s * w * k / 2, c - o * t / 2, c + s * w * k / 2, c + o * t / 2])
    return mesh.loft(R + [[b]])


def mount(m, f, off=0.0):
    """Presses the vertices of a flat mesh on to the surface of f along y (keeps the outline as seen from the front)."""
    V = m.V.copy(); return mesh.Mesh(V, m.T, False)


def banner(f, ys, zc, a0, a1, cols=13, off=.12, flare=.4, seed=0, thick=.08, rag=.3, lift=None, ends=(1, 1), ragy=.3):
    """A stiff sheet across a back: spans the hollows (the convex outline of f at every y, seen from (0, y, zc)) between the angles a0 and a1 from straight up.  ends: which of the first and last row are torn."""
    rnd = np.random.default_rng(seed); an = np.radians(np.linspace(-100, 100, 81)); D = np.stack([np.sin(an), 0 * an, np.cos(an)], 1); t = np.linspace(.2, 4.5, 130); rows = []
    for k, y in enumerate(ys):
        P = (A(0, y, zc) + D[:, None] * t[None, :, None]).reshape(-1, 3).astype(F); g = f(P).reshape(len(an), -1) < 0; r = np.array([t[np.nonzero(q)[0][-1]] if q.any() else .3 for q in g]) + off; X = np.stack([D[:, 0] * r, D[:, 2] * r], 1)
        R = np.array([min(((n @ q) / max(n @ d, 1e-6) for n, q in _hull(X) if n @ d > .02), default=.5) for d in D[:, [0, 2]]]); row = []; e_ = k in (0, len(ys) - 1) and ends[0 if k == 0 else 1]
        for j in range(cols):
            u = j / (cols - 1); e = abs(2 * u - 1); a = np.radians(a0 + (a1 - a0) * u)
            if j in (0, cols - 1): a += np.radians((a1 - a0) / cols * rag * rnd.uniform(-1.3, .9)) * (1 if j else -1)
            q = float(np.interp(a, an, R)) + flare * np.clip((e - .5) / .5, 0, 1) ** 1.6 + (lift(y) if lift else 0); yy = y + (ragy * rnd.uniform(.3, 1.0) * (1 if j % 2 else -1) if e_ else 0); row.append(A(np.sin(a) * q, yy, zc + np.cos(a) * q))
        rows.append(row)
    return mesh.sheet(rows, thick)


def _hull(X):
    """Edges of the convex outline of 2D points -> [(outward normal, a point on it)]"""
    P = sorted(map(tuple, X)); cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); H = []
    for Q in (P, P[::-1]):
        h = []
        for p in Q:
            while len(h) > 1 and cr(h[-2], h[-1], p) <= 0: h.pop()
            h.append(p)
        H += h[:-1]
    out = []
    for a, b in zip(H, H[1:] + H[:1]):
        n = np.array([b[1] - a[1], a[0] - b[0]]); l = np.hypot(*n)
        if l > 1e-6: out.append((n / l, np.array(a)))
    return out


def flap(a, b, out, up, L, turn=(.5, 1.0), t=.07):
    """A three-cornered point of torn paper hinged on the line a-b: it leaves along `out`, then rolls towards `up`.  20 triangles."""
    a, b, o, u = A(*a), A(*b), unit3(out), unit3(up); m = (a + b) / 2; c1 = m + (o * .55 + u * turn[0] * .5) * L * .55; c2 = m + (o * .60 + u * turn[1]) * L; w = (b - a); n = unit3(np.cross(w, c1 - m)) * t / 2
    return mesh.loft([[a - n, a + n, b + n, b - n], [c1 - w * .27 - n, c1 - w * .27 + n, c1 + w * .27 + n, c1 + w * .27 - n], [c2]])


def curl_flap(a, b, out, up, L, curl=90, seed=0, cols=4, n=3, start=35, t=.08, rag=.30):
    """A broad piece torn loose on three sides: hinged on a-b, it leaves `start` degrees off straight out, rolls on by `curl` degrees towards `up` and ends in a ragged edge."""
    rnd = np.random.default_rng(seed); a, b = A(*a), A(*b); s = b - a; w = np.linalg.norm(s); s = s / w; o = unit3(out); o = unit3(o - s * (o @ s)); u = unit3(up); u = unit3(u - s * (u @ s) - o * (u @ o)); p = (a + b) / 2 - o * .06; rows = []
    for i in range(n + 1):
        k = i / n; g = np.radians(start + curl * k); d = o * np.cos(g) + u * np.sin(g); hw = w / 2 * (1 - .20 * k + .10 * np.sin(np.pi * k)); row = []
        for j in range(cols):
            x = -1 + 2 * j / (cols - 1); e = L * rag * rnd.uniform(.2, 1) * (1 if j % 2 else -1) if i == n else 0; row.append(p + s * x * hw * (1 + rnd.uniform(-.07, .07) * (i > 0)) + d * e)
        rows.append(row); p = p + d * L / n
    return mesh.sheet(rows, t)
