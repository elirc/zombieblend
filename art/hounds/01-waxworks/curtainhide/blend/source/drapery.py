"""Hanging wax drapery as exact low-poly meshes: a curtain is a row of vertical cords that starts on a body, falls over its widest point and then hangs free."""
from kit import *


def section(f, p0, ang, zt, zb, flare=.10, reach=5.5, st=.05):
    """Outline a cloth takes when it is laid over f: from the crest at p0 outwards in plan direction `ang` (degrees, 0 = right side, 90 = front), then straight down.
    -> polyline [(distance out, z)], never moving back in towards the body."""
    d = np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang))]); rs = np.arange(0, reach, st, dtype=F); zs = np.arange(zt, zb, -st, dtype=F); R, Z = np.meshgrid(rs, zs)
    P = np.stack([p0[0] + R.ravel() * d[0], p0[1] + R.ravel() * d[1], Z.ravel()], 1).astype(F); ins = (f(P) < 0).reshape(R.shape); r = np.where(ins.any(1), (ins * R).max(1), -1.0)
    k = int(np.argmax(r >= 0)); r = np.maximum.accumulate(np.maximum(r[k:], 0)); z = zs[k:]; wide = z[int(np.argmax(r >= r.max() - .04))]; r = r + flare * np.maximum(wide - z, 0)
    w = np.hanning(9); w /= w.sum(); r = np.convolve(np.r_[[r[0]] * 4, r, [r[-1]] * 4], w, "valid"); r[0] = 0; q = np.stack([r, z], 1); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; return q, s, d


def along(sec, s):
    """Point and outward normal (in the section plane) at arc length s."""
    q, S = sec[:2]; r, z = np.interp(s, S, q[:, 0]), np.interp(s, S, q[:, 1]); h = .10; a = np.array([np.interp(s - h, S, q[:, 0]), np.interp(s - h, S, q[:, 1])]); b = np.array([np.interp(s + h, S, q[:, 0]), np.interp(s + h, S, q[:, 1])]); t = b - a; t = t / max(np.linalg.norm(t), 1e-6); return r, z, np.array([-t[1], t[0]])


def of_z(sec, z):
    """Arc length at which the cloth first reaches height z."""
    return float(np.interp(-z, -sec[0][:, 1], sec[1]))


def secs_of(f, line, zt, zb, flare=.1, turn=None):
    """Sections along `line`: [(u, (x, y), plan angle), ...] -> function of u."""
    L = sorted(line); g = lambda u, k: float(np.interp(u, [q[0] for q in L], [k(q) for q in L])); cache = {}

    def at(u):
        k = round(float(u), 3)
        if k not in cache: p = (g(u, lambda q: q[1][0]), g(u, lambda q: q[1][1])); cache[k] = (*section(f, p, g(u, lambda q: q[2]), zt, zb, flare), p)
        return cache[k]
    return at


def slab(O, In, uo, ui):
    """Closed slab.  O[col][row]: outer grid at positions uo; In[col][row]: inner grid at positions ui (fewer columns and rows are fine, the rims are stitched)."""
    O, In = np.asarray(O, float), np.asarray(In, float); V = np.concatenate([O.reshape(-1, 3), In.reshape(-1, 3)]); (c, r), (c2, r2) = O.shape[:2], In.shape[:2]; o = lambda i, j: i * r + j; n = lambda i, j: c * r + i * r2 + j; T = []

    def quad(a, b, e, f): T.extend([(a, b, e), (a, e, f)] if np.linalg.norm(V[a] - V[e]) <= np.linalg.norm(V[b] - V[f]) else [(a, b, f), (b, e, f)])

    def stitch(a, ta, b, tb, flip):
        x = y = 0
        while x < len(a) - 1 or y < len(b) - 1:
            if y == len(b) - 1 or (x < len(a) - 1 and ta[x + 1] + ta[x] <= tb[y + 1] + tb[y] + 1e-6): t = (a[x], b[y], a[x + 1]); x += 1
            else: t = (a[x], b[y], b[y + 1]); y += 1
            T.append(t[::-1] if flip else t)
    for i in range(c - 1):
        for j in range(r - 1): quad(o(i, j), o(i, j + 1), o(i + 1, j + 1), o(i + 1, j))
    for i in range(c2 - 1):
        for j in range(r2 - 1): quad(n(i, j), n(i + 1, j), n(i + 1, j + 1), n(i, j + 1))
    vo, vi = np.linspace(0, 1, r), np.linspace(0, 1, r2)
    stitch([o(i, 0) for i in range(c)], uo, [n(i, 0) for i in range(c2)], ui, True); stitch([o(i, r - 1) for i in range(c)], uo, [n(i, r2 - 1) for i in range(c2)], ui, False)
    stitch([o(0, j) for j in range(r)], vo, [n(0, j) for j in range(r2)], vi, False); stitch([o(c - 1, j) for j in range(r)], vo, [n(c2 - 1, j) for j in range(r2)], vi, True); return mesh.Mesh(V, T)


def bead(p, L, r, n=3, turn=0.0):
    """Drip that ends in a bead (10 triangles with n=3, 14 with 4)."""
    p = np.asarray(p, float); return mesh.lathe(p, p + (0, 0, -L), [(0, r * .55), (.62, r), (1, 0)], n, phase=turn)


def ribs_of(O, st, m):
    """Middle line and width of every cord, for the paint."""
    out = []
    for i in range(m): a, b = np.array(O[st * i]), np.array(O[st * i + st]); k = max(len(a) - 2, len(a) // 2); out.append((np.mean([O[st * i + 1 + j] for j in range(st - 1)], 0), float(np.linalg.norm(a[k] - b[k]))))
    return out


def cordwax(ribs, crest=False, cream="#f4e6bf", honey="#dda650", tip="#f3ab3e", vale="#a5642a", deep="#5f2c10", seed=0, warm=(.30, .95)):
    """Wax cords: a pale glossy ridge, amber in the valleys, honey-coloured and lit through towards the tips.  crest: the cords run from hem to hem over the back."""
    L = [(np.array(p, F), w, np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]) for p, w in ribs]

    def paint(P, N, c):
        x = np.full(len(P), 9, F); h = np.zeros(len(P), F); who = np.zeros(len(P), F)
        for i, (p, w, s) in enumerate(L):
            for j in range(len(p) - 1):
                a, e = p[j], p[j + 1] - p[j]; t = np.clip((P - a) @ e / max(float(e @ e), 1e-9), 0, 1); r = length(P - a - t[:, None] * e) / (w / 2); f = (s[j] + t * (s[j + 1] - s[j])) / s[-1]; f = np.abs(2 * f - 1) if crest else f; m = r < x; x = np.where(m, r, x); h = np.where(m, f, h); who = np.where(m, i, who)
        z = np.array([min(p[0][2], p[-1][2]) for p, *_ in L], F)[who.astype(int)] - P[:, 2]; drop = step(-.02, .10, z) * (h > .97); x = x * (1 - drop) + .30 * drop      # beads: lit through, pale on the shoulder
        k = h + .30 * (noise(P, (1.5, 1.5, .5), seed) - .5); run = stretched(P, (0, 0, 1), 5.5, .40, seed + 3); tint = ((who * .618 + seed * .37) % 1 - .5)[:, None]
        col = mix(fillcol(P, cream), H_(honey), step(*warm, k)); col = mix(col, H_(tip), step(.72, 1.02, h) * .55); col = mix(col, H_(vale), step(.46, .28, run) * .35); col = mix(col, mix(fillcol(P, vale), H_(deep), step(.2, 1, h)), step(.42, 1.02, x) * .92) * (1 + .16 * tint)
        return mix(col, H_("#fffbee"), step(.24, .05, np.abs(x - .10)) * step(.44, .60, noise(P, (1.1, 1.1, .9), seed + 7)) * .62)
    return paint


def H_(h): return hexrgb(h)[None]


def columns(cords, round_=True, fat=.27, notch=.55):
    """cords [(u, width, z top, z hem, drip length)] -> columns (u, on a rib?, z top, z hem, centre of the rib).  round_: two columns on each rib instead of one."""
    cols = []
    for i, (u, w, z0, z1, dl) in enumerate(cords):
        l = cords[i - 1] if i else None; cols.append((u - w / 2 if l is None else (u - w / 2 + l[0] + l[1] / 2) / 2, 0, z0 if l is None else (z0 + l[2]) / 2, (z1 if l is None else max(z1, l[3])) + notch, None)); cols += [(u - w * fat, 1, z0, z1, u), (u + w * fat, 1, z0, z1, u)] if round_ else [(u, 1, z0, z1, u)]
    u, w, z0, z1, _ = cords[-1]; return cols + [(u + w / 2, 0, z0, z1 + notch, None)]


def hang(place, cords, rows, inner, round_, notch, taper, thick, bead_r=.20, turn=0.0, bn=3, bead_w=None):
    """place(u, on rib, z0, z1, v, off) -> point.  Builds the slab and hangs drips from the ribs.  -> Mesh, tips"""
    cols = columns(cords, round_, notch=notch); O = []; tips = []
    for u, k, z0, z1, um in cols: O.append([place(u if um is None or v <= .5 else u + (um - u) * (v - .5) / .5 * taper, k, z0, z1, v, 0) for v in rows])
    wid = ribs_of(O, 3 if round_ else 2, len(cords)); val = [c for c in cols if not c[1]]; M = slab(O, [[place(u, k, z0, z1 + .04, v, thick) for v in inner] for u, k, z0, z1, um in val], [c[0] for c in cols], [c[0] for c in val]); st = 3 if round_ else 2
    for i, c in enumerate(cords):
        e = [np.array(O[st * i + 1 + j][-1]) for j in range(st - 1)]; p = np.mean(e, 0); q = np.array(place(c[0], 0, c[2], c[3] + .04, 1, thick)); p = p * .7 + q * .3; tips.append(p)
        if c[4]: M = M + bead(p + (0, 0, .15), c[4] + .15, bead_r * (wid[i][1] if bead_w is None else bead_w), bn, turn)
    return M, ribs_of(O, st, len(cords))


def curtain(secs, cords, rows=(0, .4, 1), thick=.22, amp=.16, notch=.55, taper=.45, warp=None, inner=(0, 1), top=1.0, bead_r=.20, round_=True, bn=3):
    """A curtain over a body.  secs(u) from secs_of.  cords: [(u centre, width in u, z top, z hem, drip length), ...] left to right.  warp(p, u, v) -> p moves points (tie-backs, swags)."""
    def place(u, k, z0, z1, v, off):
        sc = secs(u); a, b = of_z(sc, z0), of_z(sc, z1); r, z, n = along(sc, a + (b - a) * v); g = amp * (.35 + .65 * v ** .7) * (top if v == 0 else 1); g = (g if k else -g * .55) - off; r += n[0] * g; z += n[1] * g
        p = np.array([sc[3][0] + sc[2][0] * r, sc[3][1] + sc[2][1] * r, z]); return p if warp is None else warp(p, u, v)
    return hang(place, cords, rows, inner, round_, notch, taper, thick, bead_r, bn=bn)


def shawl(f, cords, rows=(0, .45, .75, 1), thick=.25, amp=.16, notch=.5, taper=.45, zt=9.0, zb=.8, flare=.04, inner=(0, .6, 1), round_=True, bead_r=.20):
    """One slab laid over the back, hem to hem.  cords: [(y, width, z hem on the right, z hem on the left, drip length), ...] from front to back."""
    cs = [(-y, w, a, b, d) for y, w, a, b, d in cords]; cols = []
    for i, (u, w, a, b, d) in enumerate(cs):
        l = cs[i - 1] if i else None; cols.append((u - w / 2, 0, (a if l is None else max(a, l[2])) + notch, (b if l is None else max(b, l[3])) + notch, None)); cols += [(u - w * .27, 1, a, b, u), (u + w * .27, 1, a, b, u)] if round_ else [(u, 1, a, b, u)]
    u, w, a, b, d = cs[-1]; cols.append((u + w / 2, 0, a + notch, b + notch, None)); sec = {}

    def put(u, k, z1, s, v, um, off):
        u = u if um is None or v <= .5 else u + (um - u) * (v - .5) / .5 * taper; q = (round(u, 3), s)
        if q not in sec: sec[q] = section(f, (0, -u), 0 if s > 0 else 180, zt, zb, flare)
        sc = sec[q]; r, z, n = along(sc, of_z(sc, z1) * v); n = n if v else np.array([0, 1.0]); g = amp * (.25 + .75 * v); g = (g if k else -.55 * g) - off; return np.array([s * (r + n[0] * g), -u, z + n[1] * g])
    line = lambda c, rw, off: [put(c[0], c[1], c[3], -1, v, c[4] if not off else None, off) for v in rw[:0:-1]] + [put(c[0], c[1], c[2], 1, v, c[4] if not off else None, off) for v in rw]
    O = [line(c, rows, 0) for c in cols]; val = [c for c in cols if not c[1]]; M = slab(O, [line(c, inner, thick) for c in val], [c[0] for c in cols], [c[0] for c in val]); st = 3 if round_ else 2
    for i, c in enumerate(cs):
        if c[4]:
            for e in (0, -1): q = [O[st * i + 1 + j][e] for j in range(st - 1)]; M = M + bead(np.mean(q, 0) * (.96, 1, 1) + (0, 0, .15), c[4] + .15, bead_r * c[1])
    return M, ribs_of(O, st, len(cs))
