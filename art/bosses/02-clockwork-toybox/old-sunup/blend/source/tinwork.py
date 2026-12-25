"""Stamped tin for flat penny toys: pressed shells with a folded seam, cut-out blades, and printed feathers or scales.  Everything flat is drawn in the side plane: points are (y, z), x is the thickness."""
from kit import *
from paint import H, fillcol, lighten
import mesh as M

A_ = lambda *q: np.array(q, float)


def closed(pts, n=3):
    """Smooth closed outline through the points."""
    P = np.array(pts, float); m = len(P); out = []
    for i in range(m):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % m], P[(i + 2) % m]
        for k in range(n): t = k / n; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def ccw(p): return p if sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) > 0 else p[::-1]


def toward(p, spine, s):
    """The outline drawn in towards a centre line by the share s."""
    S = np.array(spine, float); out = []
    for q in np.array(p, float):
        best = None
        for a, b in zip(S, S[1:]) if len(S) > 1 else [(S[0], S[0] + 1e-6)]:
            t = np.clip((q - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1); c = a + (b - a) * t; d = np.linalg.norm(q - c)
            if best is None or d < best[0]: best = (d, c)
        out.append(tuple(q + (best[1] - q) * s))
    return out


def shell(out, spine, prof, x=0.0, one=0):
    """Two pressed halves of a tin toy.  prof: [(share drawn in, half thickness) ...] from the rim to the middle.  one=+1 or -1: only that half, flat behind."""
    out = ccw(list(out)); R = [[(x + h, *q) for q in toward(out, spine, s)] for s, h in prof]; L = [[(x - h, *q) for q in toward(out, spine, s)] for s, h in prof]
    if one: return M.loft([[(x, *q) for q in out]] + (R if one > 0 else L))
    return M.loft(L[::-1] + R)


def slab(out, x0, x1, ch=.03):
    """Cut-out between x0 and x1 with bevelled rims."""
    out = ccw(list(out)); a, b = min(x0, x1), max(x0, x1); q = M._inset(out, ch) if ch > 0 else out
    g = [[(a, *p) for p in q], [(a + ch, *p) for p in out], [(b - ch, *p) for p in out], [(b, *p) for p in q]] if ch > 0 else [[(a, *p) for p in out], [(b, *p) for p in out]]
    return M.loft(g)


def blade(path, width, thick, lean=(0, 0), n=3, lead=.5):
    """Curved tail blade with a raised rib: path [(y, z) ...], width and rib thickness along it [(t, w) ...].  lean: x at root and tip.  lead: where the rib runs across the width."""
    s = np.asarray(spline([(p[0], p[1], 0) for p in path], n), float)[:, :2]; d = np.gradient(s, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); nr = np.stack([-d[:, 1], d[:, 0]], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]; L /= L[-1]; R = []
    for p, q, t in zip(s, nr, L):
        w, h = np.interp(t, *zip(*width)), np.interp(t, *zip(*thick)); x = lean[0] + (lean[1] - lean[0]) * t ** 1.5; e = h * .30; a, b = p + q * w * lead, p - q * w * (1 - lead)
        R.append([(x + e, *a), (x + h, *p), (x + e, *b), (x - e, *b), (x - h, *p), (x - e, *a)])
    return M.loft(R)


# ---------------------------------------------------------------- print
def feathers(base, edge, tip=None, w=.6, h=.42, L=.95, flow=-90.0, sharp=2.2, line=.045, seed=0, at=(0, 0), var=.16, shaft=.5, bend=None):
    """Printed feathers or scales in the side plane: rows of overlapping tongues, the ones upstream on top.  flow: degrees the tips point (0 forward, 90 up, -90 down, 180 back).  w, h: size of one across, distance of rows.  L: length.
    sharp: 1 pointed, 2 round, 4 square.  bend(P) -> degrees added to flow, for feathers that follow a curve."""
    def pat(P, N):
        y, z = P[:, 1] - at[0], P[:, 2] - at[1]; f = np.radians(flow); a, b = y * np.cos(f) + z * np.sin(f), -y * np.sin(f) + z * np.cos(f)
        if bend is not None: g = np.radians(bend(P)); a, b = a * np.cos(g) + b * np.sin(g), -a * np.sin(g) + b * np.cos(g)
        col = fillcol(P, base) * .55; done = np.zeros(len(P), bool); k0 = np.floor((a - L) / h).astype(int)
        for i in range(int(np.ceil(L / h)) + 2):
            k = k0 + i; t = (a - k * h) / L; j = np.floor(b / w + .5 * (k % 2)); bc = (j + .5 - .5 * (k % 2)) * w; u = np.abs(b - bc) / (w * .52); half = np.clip(1 - np.clip((t - .35) / .65, 0, 1) ** sharp, 0, 1) ** (1 / sharp); ok = (t >= 0) & (t < 1) & (u <= half) & ~done
            if not ok.any(): continue
            rnd = np.sin(j * 127.1 + k * 311.7 + seed * 17.3) * 43758.5; rnd = rnd - np.floor(rnd); c = fillcol(P, base) * (1 - var + 2 * var * rnd)[:, None] * (.72 + .38 * np.clip(t * 1.3, 0, 1))[:, None]
            if tip is not None: c = mix(c, H(tip), step(.55, .86, t + .10 * (1 - u)))
            c = mix(c, H(edge), step(.028, .010, np.abs(b - bc)) * step(.80, .72, t) * shaft); rim_ = np.minimum((half - u) * w * .52, (1 - t) * L); c = mix(c, H(edge), step(line * 1.35, line * .75, rim_)); col[ok] = c[ok]; done |= ok
        return np.clip(col, 0, 1).astype(F)
    return pat


def side(pat, rim, x=.55):
    """The print only covers what faces sideways; edges and seams keep the plain colour `rim`."""
    return lambda P, N: mix(fillcol(P, rim), pat(P, N), step(x - .12, x + .12, np.abs(N[:, 0])))


def along_path(path, n=6):
    """-> f(P): (share along the path 0..1, signed distance across) in the side plane."""
    s = np.asarray(spline([(p[0], p[1], 0) for p in path], n), F)[:, :2]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]
    def f(P):
        q = P[:, 1:3]; best = np.full(len(q), 9e9, F); t_, w_ = np.zeros(len(q), F), np.zeros(len(q), F)
        for i in range(len(s) - 1):
            e = s[i + 1] - s[i]; w = q - s[i]; t = np.clip(w @ e / (e @ e), 0, 1); r = w - t[:, None] * e; d = np.hypot(r[:, 0], r[:, 1]); m = d < best; best[m] = d[m]; t_[m] = (L[i] + t * (L[i + 1] - L[i]))[m] / L[-1]; w_[m] = (np.sign(e[0] * w[:, 1] - e[1] * w[:, 0]) * d)[m]
        return t_, w_
    return f


# ---------------------------------------------------------------- cut feathers that follow the shell under them
def drape(*meshes, most=2.0):
    """-> f(points (y, z)): how far out the surface of these shells lies on the right side (0 beyond their outline)."""
    xs = np.linspace(0, most, 41, dtype=F)
    def f(Q):
        Q = np.atleast_2d(np.asarray(Q, F)); P = np.stack([np.repeat(xs[None], len(Q), 0), np.repeat(Q[:, :1], 41, 1), np.repeat(Q[:, 1:2], 41, 1)], -1).reshape(-1, 3); d = np.min([m(P) for m in meshes], 0).reshape(len(Q), 41); ins = d <= 0; i = np.where(ins.any(1), 40 - ins[:, ::-1].argmax(1), 0); return np.where(ins.any(1), xs[i], 0).astype(float)
    return f


PROF = [(0, .70), (.38, 1.0), (.76, .80), (1, 0)]


def plume(a, b, w, on, off=.05, rise=.08, s=1, bow=0.0, prof=PROF, n=3, thick=.07, far=None):
    """One tin feather from a to b (side plane), half width w, lying `off` above the shell.  bow: how far its middle line curves sideways.  far: extra distance at the tip."""
    a, b = A_(*a), A_(*b); d = b - a; L = np.linalg.norm(d); d = d / L; q = A_(-d[1], d[0]); R = []
    for t in np.linspace(0, 1, n + 1):
        c = a + d * L * t + q * bow * 4 * t * (1 - t); k = np.interp(t, *zip(*prof)) * w; x = off + (far or 0) * t
        if k < 1e-3: R.append([(s * (float(on([c])[0]) + x + thick * .5), *c)]); continue
        l, m, r = c + q * k, c, c - q * k; xl, xm, xr = on([l, m, r]); xl, xr = max(xl, xm - .8 * k), max(xr, xm - .8 * k); R.append([(s * (xl + x), *l), (s * (max(xm, (xl + xr) / 2) + x + rise), *m), (s * (xr + x), *r), (s * (min(xm, (xl + xr) / 2 + .1) + x - thick), *m)])
    return M.loft(R)


def feather_ink(a, b, w, base, edge, tip=None, bars=0, line=.05, bow=0.0):
    """Print for one cut feather: darker root, inked rim, quill, tip colour, cross bars."""
    a, b = A_(*a).astype(F), A_(*b).astype(F); d = b - a; L = float(np.linalg.norm(d)); d = d / L; q = np.array([-d[1], d[0]], F)
    def pat(P, N):
        r = P[:, 1:3] - a; t = r @ d / L; o = r @ q - bow * 4 * t * (1 - t); half = np.interp(t, *zip(*PROF)) * w; c = fillcol(P, base) * (.70 + .36 * np.clip(t * 1.6, 0, 1))[:, None]
        if tip: c = mix(c, H(tip), step(.60, .72, t + .04 * np.sin(o * 30)))
        if bars: c = mix(c, H(edge), step(.42, .36, np.abs((t * bars) % 1 - .5) + .0) * 0 + step(.30, .24, np.abs((t * bars + np.abs(o) / w * .25) % 1 - .5)) * .8 * step(.12, .2, t))
        c = mix(c, H(edge), step(line * .6, line * .25, np.abs(o)) * step(.85, .7, t)); return np.clip(mix(c, H(edge), step(line * 1.5, line * .8, half - np.abs(o)) * .9), 0, 1).astype(F)
    return pat


def lamp(hot="#c9fff4", mid="#35dcca", cool="#0a7f86", at=(0, 0), r=1.0, seed=0):
    """Teal light in the side plane: brightest at `at`, deeper towards r."""
    g = RECIPES["glow"](hot=hot, mid=mid, cool=cool, freq=1.3, seed=seed, k=2.0)
    def paint(P, N, c): d = np.hypot(P[:, 1] - at[0], P[:, 2] - at[1]) / r; return mix(mix(H(hot), H(mid), step(.10, .55, d)), H(cool), step(.55, 1.15, d) * .85) * .75 + g(P, N, c) * .25
    paint.lit = 1; return paint
