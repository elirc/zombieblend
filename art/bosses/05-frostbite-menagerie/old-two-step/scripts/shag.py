"""Carved fur: rows of pointed locks that overlap like shingles.  The same pattern drives the shape and the paint, so every painted lock sits on a modelled one."""
import numpy as np
from sdf import F, hexrgb, mix, step, fbm, noise

_H = np.random.default_rng(77).random(4096).astype(F)


def _hash(i, j, s): return _H[(i * 73 + j * 179 + s * 911) & 4095]


def _row(u, v, n, seed):
    i = np.floor(u).astype(np.int64); a = np.abs(u - i - .5) * 2; k = i % n if n else i; w = v * (.86 + .28 * _hash(k, 0, seed + 3)) + _hash(k, 1, seed) * 7; j = np.floor(w).astype(np.int64); t = (w - j).astype(F)
    lean = (_hash(k, j, seed + 5) - .5) * .5; a = np.abs((u - i - .5) * 2 - lean * t); wide = 1.08 - .95 * t ** 1.7; inn = np.clip((wide - a) / .42, 0, 1); rise = np.clip(t / .16, 0, 1); return (.30 + .70 * t) * inn ** .7 * rise, t, inn


def locks(u, v, n=0, seed=0):
    """u: across the locks, v: along the hair, one unit per lock.  n: number of columns round the body, so that the pattern closes.  -> height 0..1, position along the lock 0..1, how far inside it"""
    h, t, q = _row(u, v, n, seed); h2, t2, q2 = _row(u + .5, v + .5, n, seed + 1); m = h2 > h; return np.where(m, h2, h).astype(F), np.where(m, t2, t).astype(F), np.where(m, q2, q).astype(F)


def body_uv(P, axis_z, R, n, long, fall=.62, cx=0.0, y0=0.0, turn=0.0):
    """Hair on a trunk that lies along y: it runs backwards and down the flanks."""
    th = np.arctan2(P[:, 0] - cx, P[:, 2] - axis_z); return (th / (2 * np.pi) + .5) * n, (-(P[:, 1] - y0) * (1 - fall * .45) + np.abs(th) * R * fall) / long


def rump_uv(P, axis_z, R, n, long, fall=.62, y1=-3.0, bend=1.7):
    """Like body_uv, but behind y1 the hair turns down over the rump instead of running together at the tail."""
    b = np.maximum(y1 - P[:, 1], 0) * bend; th = np.arctan2(P[:, 0], P[:, 2] - axis_z + b); return (th / (2 * np.pi) + .5) * n, (-P[:, 1] * (1 - fall * .45) + np.abs(th) * R * fall + np.clip(b / 3.5, 0, 1) * .8 * (axis_z + 2.5 - P[:, 2])) / long


def limb_uv(P, a, b, n, long):
    """Hair on a limb from a to b: it runs down the limb."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a); x = np.cross(d, [0, 1, 0]); x = x / np.linalg.norm(x); y = np.cross(d, x); q = P - a; return (np.arctan2(q @ x, q @ y) / (2 * np.pi) + .5) * n, (q @ d) / long


def furry(f, uv, n, amp, seed=0, mask=None):
    """f with the locks raised on it.  mask(P) -> 0..1 fades them out (faces, soles)."""
    def g(P):
        d = f(P); near = d < amp * 3 + .5
        if near.any(): q = P[near]; h = locks(*uv(q), n, seed)[0] * amp; d = d.copy(); d[near] -= (h * mask(q) if mask else h).astype(F)
        return d
    return g


def strands(u, v, t, seed=0):
    """Single hairs: thin streaks along the lock.  -> 0..1"""
    z = np.full(len(u), 3.7 + seed, F)
    return .62 * noise(np.stack([u * 5.6, v * .8, z], 1).astype(F), 1.0, seed + 21) + .38 * noise(np.stack([u * 11.0, v * 1.1, z], 1).astype(F), 1.0, seed + 22)


def fur_paint(uv, n, seed=0, base="#574751", dark="#211a27", mid="#7f6e7d", tip="#bdd2e8", frost=.64, top=.46, mask=None, face=None):
    """Colour for furry(): dark at the roots, frosted at the tips, most frost on what faces up."""
    B, D, M, T = (hexrgb(x)[None] for x in (base, dark, mid, tip))

    def paint(P, N, c):
        h, t, q = locks(*uv(P), n, seed); k = mask(P) if mask else np.ones(len(P), F); big = fbm(P, .42, seed + 4, 3); f = np.clip(frost * (.45 + 1.1 * big) + top * np.clip(N[:, 2], -.3, 1), 0, 1)
        col = mix(np.repeat(D, len(P), 0), B, step(.12, .55, h * k + (1 - k) * .5)); col = mix(col, M, step(.45, .85, h) * k * .75); col = col * (.84 + .32 * noise(P, 1.3, seed + 2))[:, None]
        col = mix(col, T * (.80 + .28 * noise(P, 2.2, seed + 6))[:, None], step(1.02 - .62 * f, 1.22 - .50 * f, t * (.82 + .18 * q) + .10 * (noise(P, 4.0, seed + 11) - .5)) * k * .92); col = mix(col, T, step(.62, .92, f + .25 * (noise(P, 2.0, seed + 8) - .5)) * .60 * step(.1, .7, N[:, 2]))
        s = strands(*uv(P), t, seed); col = col * (1 + .42 * (s - .5) * (.35 + .65 * k))[:, None]; col = mix(col, T, step(.66, .86, s) * step(.22, .75, t) * (.18 + .5 * f) * k * .75)
        slit = step(.46, .30, s) * step(.18, .70, t) * k; col = mix(col, D, slit * .80)                              # the tip splits into strands, so that a lock reads as hair and not as a scale
        col = mix(col, D, .5 * c["cav"]); return mix(col, T, .22 * c["edge"] * (1 - slit))
    return paint
