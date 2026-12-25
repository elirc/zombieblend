"""Wire, pipe and tool pieces for the bare side of the figure."""
from kit import *


def ray(f, c, d, far=4.5):
    """Last point where the ray c + t d leaves the shape f."""
    c, d = np.asarray(c, float), unit(np.asarray(d, float)); t = np.linspace(0, far, 180); s = f((c + t[:, None] * d).astype(F)); i = np.nonzero(s < 0)[0]
    return c + d * (t[i[-1]] if len(i) else 0)


def wire(pts, r=.09, n=5, sm=3): return mesh.sweep(spline(pts, sm) if sm > 1 else pts, r, n)


def hoop(f, c, a0, a1, k=8, out=.0, rise=lambda u: 0.0):
    """Points on the surface of f round the vertical axis through c, from angle a0 to a1 (degrees; 0 = its right, 90 = front, 180 = its left)."""
    P = []
    for u in np.linspace(0, 1, k): a = np.radians(a0 + (a1 - a0) * u); d = v(np.cos(a), np.sin(a), 0); P.append(ray(f, np.asarray(c, float) + (0, 0, rise(u)), d) + d * out)
    return P


def coil(a, b, R, r, turns, per=7, m=3, R2=None):
    a, b = np.asarray(a, float), np.asarray(b, float); M = frame(b - a); N = int(turns * per); R2 = R if R2 is None else R2; w = lambda i: R + (R2 - R) * i / N
    return mesh.sweep([a + (b - a) * i / N + M @ (w(i) * np.cos(2 * np.pi * i / per), w(i) * np.sin(2 * np.pi * i / per), 0) for i in range(N + 1)], r, m, ref=b - a)


def bowed(a, b, R, r=.085, ang=0, front=(0, 1, 0), at=.42, n=5, pinch=.10):
    """A wire that leaves the bone at a, bulges out to R and comes back at b: the outline of a muscle that is not there yet."""
    a, b = np.asarray(a, float), np.asarray(b, float); M = frame(b - a, front); d = M @ (np.cos(np.radians(ang)), np.sin(np.radians(ang)), 0); L = b - a
    return wire([a + d * pinch, a + L * at * .35 + d * R * .72, a + L * at + d * R, a + L * (at + (1 - at) * .55) + d * R * .74, b + d * pinch], r, n, 3)


def pipe(a, b, r=.2, n=8, ends=True):
    """Iron pipe with a coupling at each end."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = unit(b - a); m = mesh.rod(a, b, r, n=n)
    return m + mesh.rod(a + u * .02, a + u * .30, r * 1.42, n=n, ch=.03) + mesh.rod(b - u * .30, b - u * .02, r * 1.42, n=n, ch=.03) if ends else m


def nut(c, axis, r=.2, h=.16): c, u = np.asarray(c, float), unit(np.asarray(axis, float)); return mesh.rod(c - u * h / 2, c + u * h / 2, r, n=6)


def wingnut(c, axis, up, s=.3):
    c, u, w = np.asarray(c, float), unit(np.asarray(axis, float)), np.asarray(up, float); w = unit(w - u * (w @ u)); return nut(c, u, s * .55, s * .7) + mesh.plate([(-.12, 0), (-.9, .45), (-.75, 1.05), (-.1, .45), (.1, .45), (.75, 1.05), (.9, .45), (.12, 0)], .28).at(c + u * s * .25, np.stack([np.cross(u, w), u, w], 1), s)


def pellets(pts, rs, k=.10):
    """Blobs of raw wax pressed on by thumb."""
    P0 = np.asarray(pts, F); rs = np.broadcast_to(np.asarray(rs, F), (len(P0),)); lo, hi = P0.min(0) - rs.max() - .05, P0.max(0) + rs.max() + .05
    def f(P):
        far = length(P - np.clip(P, lo, hi)); out = far + .05; m = far < .8
        if m.any():
            d = None; q = P[m]
            for c, r in zip(P0, rs): e = sphere(q, c, r); d = e if d is None else smin(d, e, k)
            out[m] = d
        return out.astype(F)
    return f


def loop_tool(a, d, L, r=.17, head=1.0, front=(0, 1, 0)):
    """Modelling tool: wooden handle from a along d, ferrule, steel ribbon loop.  -> handle, ferrule, loop"""
    a = np.asarray(a, float); d = unit(np.asarray(d, float)); M = frame(d, front); b = a + d * L; h = mesh.lathe(a, b, [(0, r * .75), (.06, r * 1.05), (.35, r * 1.25), (.75, r * .85), (1, r)], 7); fe = mesh.rod(b - d * .10, b + d * .32, r * 1.18, r * .95, 7)
    pr = [(0.05, .0), (.34, .62), (.66, 1.18), (.56, 1.42), (0, 1.50), (-.56, 1.42), (-.66, 1.18), (-.34, .62), (-.05, .0)]; path = [b + d * .22 + M @ v(x, 0, y) * head for x, y in pr]
    return h, fe, mesh.sweep(path, .13 * head ** .5, 4, True, sec=[(-.42, -1), (.42, -1), (.42, 1), (-.42, 1)], ref=M @ v(0, 0, 1))
