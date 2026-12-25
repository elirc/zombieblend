"""Carved and painted wood: bare timber with knife marks, worn milk paint over it, and glows for lamps behind a turned pin."""
from kit import *
from paint import H, stretched, lighten, fillcol
import mesh as M


def turned_back(paint, c, R):
    """A paint made for the resting shape, used on a part that was turned round c by R."""
    c, R = np.asarray(c, F), np.asarray(R, F)
    def q(P, N, k): return paint((P - c) @ R + c, N @ R, k)
    if getattr(paint, "lit", 0): q.lit = 1
    return q


def knife(P, axis, seed, size=.55):
    """Flat cuts of a carving knife: -> (shade of each cut -1..1, how close to the edge between two cuts)."""
    a = unit(np.asarray(axis, F)); t = P @ a; d, gap, i = cells((P - t[:, None] * a) / F(size) + (t * .45 / size)[:, None] * a, 1.0, seed); return i * 2 - 1, step(.09, .02, gap)


def timber(base="#8f5b2e", dark="#3d2412", light="#d2a468", axis=(0, 1, 0), seed=0, cut=1.0, dirt=1.0):
    """Bare oiled hickory: long grain, darker pores, knife cuts, pale rubbed edges."""
    def paint(P, N, c):
        g = stretched(P, axis, 5.5, .35, seed, 3); f = stretched(P, axis, 17, .9, seed + 3, 2); col = mix(fillcol(P, dark), H(base), step(.20, .58, g)); col = mix(col, H(light), step(.60, .80, g) * .45); col = col * (.84 + .30 * step(.36, .60, f))[:, None]
        k, e = knife(P, axis, seed + 5); col = col * (1 + .11 * cut * k)[:, None]; col = mix(col, H(light), e * .22 * cut); col = mix(col, H(light), .55 * c["edge"]); return mix(col, H("#160d07"), dirt * np.clip(.60 * c["cav"] + .45 * (1 - c["ao"]), 0, 1))
    return paint


def milk(base, pattern=None, axis=(0, 1, 0), wear=.45, seed=0, wood="#8f5b2e"):
    """Old milk paint on carved wood: brushed, faded, worn through on the edges and along the grain to bare timber with a pale rim."""
    tm = timber(wood, axis=axis, seed=seed + 40)
    def paint(P, N, c):
        q = P / F(2); col = pattern(P, N).astype(F) if pattern else fillcol(P, base); col = col * (.88 + .24 * stretched(P, axis, 6, .5, seed, 2))[:, None]; g = col.mean(1, keepdims=True); col = mix(col, g * np.array([1.10, 1.05, .95], F) + .05, .30 * step(.45, .75, fbm(q, 1.2, seed + 2, 2)))
        k, e = knife(P, axis, seed + 5); col = col * (1 + .07 * k)[:, None]; col = lighten(col, e * .25, 1.3, .03)
        w = fbm(q, 1.9, seed + 4, 4) + .36 * c["edge"] + .20 * (stretched(P, axis, 9, .5, seed + 9, 2) - .5); t = .88 - .28 * wear; col = mix(col, H("#cfae78"), step(t - .05, t - .02, w) * .85); col = mix(col, tm(P, N, c), step(t, t + .02, w))
        return mix(col, H("#1c120b"), np.clip(.62 * c["cav"] + .50 * (1 - c["ao"]) * (.5 + fbm(q, 2.0, seed + 15, 2)), 0, 1) * .8)
    return paint


def pin_glow(c, hot="#d4fff6", mid="#38dcca", cool="#0b7c84"):
    """The pin across the back of the mouth: hot in the middle, dark rings turned into it."""
    c = np.asarray(c, F)
    def paint(P, N, k): x = np.abs(P[:, 0] - c[0]); col = mix(np.repeat(H(hot), len(P), 0), H(mid), step(.05, .55, x)); col = mix(col, H(cool), step(.5, 1.1, x)); return mix(col, H("#0a4c54"), np.maximum(step(.05, .03, np.abs(x - .34)), step(.05, .03, np.abs(x - .72))))
    paint.lit = 1; return paint


def slit(e, f, r=.40):
    """Crocodile eye: teal, a dark ring, an upright slit."""
    M_ = np.asarray(frame(f, (0, 0, 1)), F); e = np.asarray(e, F)
    def paint(P, N, c): q = (P - e) @ M_; d = np.hypot(q[:, 0], q[:, 1]); col = mix(np.repeat(H("#c8fff4"), len(P), 0), H("#35dcca"), step(.05, .22, d)); col = mix(col, H("#0b7c84"), step(.28, .38, d)); return mix(col, H("#04181b"), step(1.05, .92, (q[:, 0] / .075) ** 2 + (q[:, 1] / .34) ** 2))
    paint.lit = 1; return paint


def both(m): return m + m.flip()
