"""Hard-surface helpers for tin and wooden toys: lofted shells, bent sheets, twisted poles, and paints with seams, stripes and rivets.  Used by The Brass Rider and Old Crossbar."""
from kit import *
import mesh as M

TAU = 2 * math.pi if "math" in globals() else 2 * np.pi
A = lambda *q: np.array(q, float)


def sec(n=14, e=2.0, flat=0.0, phase=.5):
    """Unit section: n points of a superellipse (e=2 round, 4 boxy).  flat > 0 cuts the lower side off straight."""
    out = []
    for i in range(n):
        a = 2 * np.pi * (i + phase) / n; c, s = np.cos(a), np.sin(a); k = (abs(c) ** e + abs(s) ** e) ** (-1 / e); x, y = c * k, s * k
        out.append((x, max(y, -1 + flat)))
    return out


def skin(rows, n=14, e=2.0, side=(1, 0, 0), s=None, caps=True):
    """Shell along a bent path.  rows: (centre, half width along `side`, half depth across it[, exponent])."""
    C = [np.asarray(r[0], float) for r in rows]; m = len(C); out = []
    for i, r in enumerate(rows):
        d = C[min(i + 1, m - 1)] - C[max(i - 1, 0)]
        if np.linalg.norm(d) < 1e-9: d = C[-1] - C[0]
        d = d / np.linalg.norm(d); u = np.asarray(side, float); u = u - d * (u @ d); u /= np.linalg.norm(u); w = np.cross(d, u)
        q = s or sec(n, r[3] if len(r) > 3 else e); out.append([C[i] + u * x * r[1] + w * y * r[2] for x, y in q] if r[1] > 1e-6 else [C[i]])
    return M.loft(out, caps)


def rings(rows, n=14, e=2.0, axis="z", s=None, caps=True):
    """Shell of parallel sections.  axis "z": rows (z, x, y, half x, half y[, e]);  axis "y": rows (y, x, z, half x, half z[, e])."""
    out = []
    for r in rows:
        q = s or sec(n, r[5] if len(r) > 5 else e)
        out.append([A(r[1] + a * r[3], r[2] + b * r[4], r[0]) if axis == "z" else A(r[1] + a * r[3], r[0], r[2] + b * r[4]) for a, b in q])
    return M.loft(out, caps)


def sheet(G, t, normal=None):
    """Bent plate of thickness t from a grid of points G[i][j]."""
    G = np.asarray(G, float); m, n, _ = G.shape; du = np.gradient(G, axis=0) if m > 1 else None; dv = np.gradient(G, axis=1); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    if normal is not None: N = np.broadcast_to(np.asarray(normal, float), G.shape)
    V = np.concatenate([(G + N * t / 2).reshape(-1, 3), (G - N * t / 2).reshape(-1, 3)]); T = []; o = m * n; I = lambda i, j: i * n + j
    for i in range(m - 1):
        for j in range(n - 1): a, b, c, d = I(i, j), I(i, j + 1), I(i + 1, j + 1), I(i + 1, j); T += [(a, d, c), (a, c, b), (a + o, c + o, d + o), (a + o, b + o, c + o)]
    edge = [I(0, j) for j in range(n)] + [I(i, n - 1) for i in range(1, m)] + [I(m - 1, j) for j in range(n - 2, -1, -1)] + [I(i, 0) for i in range(m - 2, 0, -1)]
    for a, b in zip(edge, edge[1:] + edge[:1]): T += [(a, b, b + o), (a, b + o, a + o)]
    return M.Mesh(V, T)


def twist(a, b, r, lobes=3, depth=.28, pitch=2.2, per=10, ends=True):
    """Barley-twist pole.  pitch: studs per full turn; per: rings per turn."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); F_ = frame(b - a); k = max(int(np.ceil(L / pitch * per)), 2); R = []
    for i in range(k + 1):
        w = 2 * np.pi * L * i / k / pitch; R.append([a + (b - a) * i / k + F_ @ A(q * np.cos(2 * np.pi * j / (2 * lobes) + w), q * np.sin(2 * np.pi * j / (2 * lobes) + w), 0) for j in range(2 * lobes) for q in [r * (1 if j % 2 == 0 else 1 - depth)]])
    return M.loft(R)


def tube(pts, r, n=8, closed=False, steps=3, **k):
    p = spline(pts, steps) if not closed else pts; rs = r if np.isscalar(r) else np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(r)), r); return M.sweep(list(p), rs, n, closed, **k)


def disc(c, axis, r, w, n=14, ch=.06, dome=0.0):
    """Round cover plate standing out from c along axis; dome adds a raised middle."""
    c, x = np.asarray(c, float), unit(np.asarray(axis, float)); pr = [(0, r), (1 - ch / w, r), (1, r - ch)]
    if dome: pr = [(0, r), ((w - ch) / (w + dome), r), (w / (w + dome), r - ch), ((w + dome * .75) / (w + dome), r * .55), (1, r * .22)]
    return M.lathe(c, c + x * (w + dome), pr, n)


def poly_ring(pts, r, y, n=4, R=None, c=(0, 0, 0)):
    """Raised rim along a closed outline [(x, z) ...] at depth y."""
    P = [A(x, y, z) for x, z in pts]; R = np.eye(3) if R is None else R; return M.sweep([np.asarray(c, float) + R @ p for p in P], r, n, True, ref=R @ A(0, 1, 0))


# ---------------------------------------------------------------- paint
def line(col, d, w, dark="#1a1410", lite=None, amt=.85):
    """Pressed groove where |d| < w, with a pale worn edge beside it."""
    d = np.abs(d); col = mix(col, H(dark), step(w * 1.25, w * .6, d) * amt)
    return col if lite is None else mix(col, H(lite), step(w * 1.2, w * 1.7, d) * step(w * 3.0, w * 2.0, d) * .45)


def dots(col, q, spacing, r, on, tone="#d8c48c", dark="#1d1712"):
    """Row of painted rivets: q = (n, 2) coordinates along and across a line."""
    a = (q[:, 0] / spacing - np.round(q[:, 0] / spacing)) * spacing; d = np.hypot(a, q[:, 1]); col = mix(col, H(dark), step(r * 1.7, r * 1.15, d) * .75 * on); return mix(col, H(tone), step(r * 1.05, r * .75, d) * on)


def bands(base, other, f, edges, line_col="#1a1410", w=.03):
    """Paint `other` wherever f(P) lies between pairs of edges, with a thin dark outline."""
    def paint(P, N, c):
        d = f(P); a = base(P, N, c); b = None
        for lo, hi in edges:
            m = step(-.012, .012, np.minimum(d - lo, hi - d))
            if m.max() > 0: b = other(P, N, c) if b is None else b; a = mix(a, b, m)
            if line_col: a = mix(a, H(line_col), step(w, w * .4, np.minimum(np.abs(d - lo), np.abs(d - hi))) * .7)
        return a
    return paint
