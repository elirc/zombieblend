"""Paper cut with pinking shears: pleated capes with a zigzag hem, zigzag blades, striped straws, and the paints that follow those cuts (plain numpy).
Blender axes, studs."""
from kit import *
from mesh import Mesh
from cutlib import *

X = np.array([1.0, 0, 0])


class Cape:
    """Half a paper cone laid over the back, open below.  c: middle of its front edge (y, z).  d: the way it runs (y, z).  r0, r1: half width and half height at the front edge and at the hem.
    n teeth of depth amp; pleat: how far the folds stand out at the hem; half: degrees it reaches down each side."""
    def __init__(self, c, d, r0, r1, L, n=9, amp=.22, half=118, pleat=.05, thick=.055, roll=0.0):
        self.c = E([0, *c], float); self.d = unit(E([0, *d], float)).astype(float); self.up = np.cross(self.d, X); self.up = self.up if self.up[2] > 0 else -self.up
        self.r0, self.r1, self.L, self.n, self.amp, self.half, self.pleat, self.thick, self.roll = E(r0, float), E(r1, float), L, n, amp, half, pleat, thick, roll

    def mesh(self):
        rows = []
        for k in range(2):
            row = []
            for j in range(2 * self.n + 1):
                th = math.radians(self.roll - self.half + self.half * j / self.n); tip = 1 if j % 2 else -1; r = (self.r0 if k == 0 else self.r1) + tip * self.pleat * (1 if k else .35); a = k * self.L + (tip * self.amp / 2 if k else 0)
                row.append(self.c + self.d * a + X * r[0] * math.sin(th) + self.up * r[1] * math.cos(th))
            rows.append(row)
        return mesh.sheet(rows, self.thick)

    def seen(self, P):
        """-> studs along it, studs left to the cut hem, angle in teeth, how far out from the axis"""
        q = P - self.c.astype(F); a = q @ self.d.astype(F); z = q @ self.up.astype(F); t = np.clip(a / self.L, 0, 1.3); r = self.r0[None] + (self.r1 - self.r0)[None] * t[:, None]; th = np.degrees(np.arctan2(q[:, 0] / r[:, 0], z / r[:, 1])) - self.roll
        k = (th + self.half) / self.half * self.n; tri = 1 - np.abs(k % 2 - 1) * 2; return a, self.L + tri * self.amp / 2 - a, k, r


def print_(a, b, seed, size=.085):
    """Lines of small type that nobody can read: True where there is ink.  a runs along the line, b across the lines."""
    row = np.floor(b / size); word = noise(np.stack([np.floor(a / (size * .62)) * .83, row * 1.7, np.full(len(a), seed * 3.1, F)], 1), 1.0, seed); return (np.abs(b / size - row - .5) < .24) & (word > .40)


def pulp(P, base, seed=0, freq=2.6, tone=.16):
    """Papier-mache: small torn strips pasted over one another, each a shade lighter or darker, with a soft torn edge."""
    wob = np.stack([noise(P, 5.0, seed + 40 + i) for i in range(3)], 1) - .5; d, gap, cid = cells(P * [1, .62, 1] + wob * .10, freq, seed); col = tint(P, base) * (1 - tone / 2 + tone * ((cid * 7.13) % 1))[:, None]
    col = mix(col, hx(PALE), step(.10, .05, gap) * .35); return mix(col, hx("#2a1d14"), step(.045, .0, gap) * .40), cid


def coat(cape, base=BLACK, line=CREAM, lining=DEEP, seed=0, text=None, fleck=.6):
    """Paint of a cape: folded paper, darker on every other pleat, a pale cut edge along the zigzag and two fine lines that follow it.  text: colour of small type on it."""
    def paint(P, N, c):
        a, e, k, r = cape.seen(P); q = P - cape.c.astype(F); out = q - np.outer(q @ cape.d.astype(F), cape.d); inner = (N * unit(out)).sum(1) < -.10
        fold = (np.floor(k) % 2); col = tint(P, base) * (.86 + .30 * fold + .22 * (fbm(P, 2.2, seed, 2) - .5))[:, None]
        if text: arc_ = (k / cape.n - 1) * math.radians(cape.half) * r[:, 0]; col = mix(col, hx(text), print_(arc_, a, seed) * step(.16, .22, e) * .80)
        s = stretched(P, cape.d, 14, .8, seed + 5); col = mix(col, hx(line), step(.60, .70, s) * step(.40, .62, fbm(P, 1.3, seed + 6, 2)) * fleck * .55)          # dry brush
        col = mix(col, hx(line), on(np.abs(e - .125) - .022) * .95); col = mix(col, hx(PALE), on(e - .035 - .02 * noise(P, 8, seed + 7), .012))
        inn = tint(P, lining) * (.80 + .4 * fold)[:, None]; inn = mix(inn, hx(PALE), on(e - .03, .012)); col = np.where(inner[:, None], inn, col)
        rim_ = np.abs((N * unit(out)).sum(1)) < .30; return np.where((rim_ & (e < .06))[:, None], hx(PALE) * .95, col)
    return paint


def straw(p, q, dark=BLACK, light=CREAM, pitch=.26, duty=.46, seed=0, turn=1):
    """Paper drinking straw: a stripe wound round it."""
    p, q = E(p, float), E(q, float); d = unit(q - p).astype(F); M = frame(q - p).astype(F)

    def paint(P, N, c):
        w = P - p.astype(F); a = w @ d; th = np.arctan2(w @ M[:, 0], w @ M[:, 1]) / (2 * np.pi); s = (a / pitch + turn * th) % 1; col = tint(P, light) * (.88 + .2 * noise(P, 4, seed))[:, None]; e = np.minimum(np.abs(s - .5 + duty / 2), np.abs(s - .5 - duty / 2)) * pitch
        col = mix(col, hx(dark), np.where(np.abs(s - .5) < duty / 2, 1 - on(e, .008) * .5, on(e, .008) * .5)); return col
    return paint


def zig(u0, u1, n, v0, depth, lean=.0, grow=None):
    """Teeth of a pinking blade between u0 and u1: [(u, v) ...] with n tips at v0 + depth.  grow: list of (index, factor) for longer ones."""
    out = []; g = dict(grow or ()); w = (u1 - u0) / n
    for i in range(n): out += [(u0 + w * i, v0), (u0 + w * (i + .5 + lean), v0 + depth * g.get(i, 1))]
    return out + [(u1, v0)]


def dry(P, axis, seed=0, across=16, along=.7):
    """Streaks of a nearly empty brush pulled along `axis`: 0..1."""
    return stretched(P, axis, across, along, seed)


def shear(card, spine, edge_v, seed=0, hub=(0, 0), loop_v=None, up=1):
    """A blade: bare cream card with a ground bevel along the teeth, a black back, black lacquer brushed out from the pivot, and a red loop below loop_v.  spine: [(u, v) ...] of its back."""
    su, sv = np.array(spine, float).T; k = np.argsort(su); su, sv = su[k], sv[k]

    def paint(P, N, c):
        a, b = card.ab(P); d = card.rim(a, b); s = dry(P, card.u, seed + 2); col = tint(P, "#dccb9f") * (.86 + .22 * fbm(P, 2.0, seed, 2))[:, None]; back = np.abs(np.interp(a, su, sv).astype(F) - b); cutting = (b - edge_v) * up
        col = mix(col, hx("#f3e9cd"), on(cutting - .055) * .9); col = mix(col, hx(BLACK), on(np.abs(cutting - .062) - .008) * .85)                 # the ground bevel and the line behind it
        col = mix(col, hx("#8a7650"), step(.50, .68, s) * .45 * (cutting > .07)); lac = step(-.10, .12, s - .45 + (.95 - a) * .95) * (cutting > .075); col = mix(col, hx(BLACK) * 1.1, lac * (a > -.6) * .96)
        col = mix(col, hx(BLACK), on(back - .035 - .03 * s) * (a > .3) * .95); col = mix(col, hx(RED), on(np.abs(back - .10) - .010) * (a > .75) * (a < 2.3) * (1 - lac) * .95)
        if loop_v is not None:
            t = on(b - loop_v, .012); red = tint(P, RED) * (.78 + .4 * fbm(P, 2.4, seed + 4, 2))[:, None]; red = mix(red, hx(PALE), on(np.abs(d - .045) - .011, .010) * .7); col = mix(col, red, t)
        col = mix(col, hx(PALE), on(d - .012 - .012 * noise(P, 7, seed + 8), .010) * .7); return np.where((np.abs(N @ card.n.astype(F)) < .6)[:, None], hx(PALE) * (.84 + .2 * noise(P, 9, seed))[:, None], col)
    return paint


def lacquer(card, seed=0):
    """Red lacquered loop, worn through to the pale card along its edges, with a fine line round it."""
    def paint(P, N, c):
        a, b = card.ab(P); d = card.rim(a, b); col = tint(P, "#a8241b") * (.74 + .5 * fbm(P, 1.8, seed, 3))[:, None]; s = dry(P, card.u, seed + 1); col = mix(col, hx(BLACK), step(.45, .9, s + (.55 - a) * 1.1) * .92)
        col = mix(col, hx(CREAM), on(np.abs(d - .055) - .013, .010) * .85); col = mix(col, hx(PALE), on(d - .010 - .022 * step(.5, .75, noise(P, 5, seed + 3)), .010) * .8)
        return np.where((np.abs(N @ card.n.astype(F)) < .6)[:, None], mix(hx(PALE) * .92, hx("#7d1b14"), step(.42, .52, noise(P, 3.2, seed + 5))[:, None] * .85), col)
    return paint


def screw(p, turn, r=.22):
    """Slotted head of the pivot screw, seen from the side."""
    y, z = F(p[1]), F(p[2]); c_, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def paint(P, N, c): q = P[:, 1] - y, P[:, 2] - z; r_ = np.hypot(*q); col = tint(P, "#e6d9b3") * (.86 + .2 * noise(P, 5, 3))[:, None]; col = mix(col, hx("#b59d6c"), on(np.abs(r_ - r * .62) - .010, .010)); return mix(col, hx("#1c120c"), on(np.abs(q[1] * c_ - q[0] * s_) - .026) * on(r_ - r * .60))
    return paint


class Bib:
    """One tier of a shirt front: a strip of pleated paper across the breast with a pinked hem that hangs down.  a, b: middle of its upper edge and of its hem (y, z); w0, w1: half widths; bow: how far the sides are drawn back."""
    def __init__(self, a, b, w0, w1, n=3, amp=.12, bow=.5, pleat=.03, thick=.04): self.a, self.b, self.w0, self.w1, self.n, self.amp, self.bow, self.pleat, self.thick = E(a, float), E(b, float), w0, w1, n, amp, bow, pleat, thick

    def mesh(self):
        d = unit(self.b - self.a).astype(float); rows = []
        for k, (p, w) in enumerate(((self.a, self.w0), (self.b, self.w1))):
            row = []
            for j in range(2 * self.n + 1): tip = 1 if j % 2 else -1; x = w * (j / self.n - 1); q = p + d * (tip * self.amp / 2 if k else 0); row.append((x, q[0] - self.bow * x * x + tip * self.pleat * (1 if k else .4), q[1]))
            rows.append(row)
        return mesh.sheet(rows, self.thick)

    def paint(self, base, line, seed=0, text=None):
        d = unit(self.b - self.a).astype(F); L = float(np.linalg.norm(self.b - self.a))

        def paint(P, N, c):
            q = P[:, 1:] - self.a.astype(F); a = q @ d; t = np.clip(a / L, 0, 1.2); k = (P[:, 0] / (self.w0 + (self.w1 - self.w0) * t) + 1) * self.n; e = L + (1 - np.abs(k % 2 - 1) * 2) * self.amp / 2 - a; col = tint(P, base) * (.86 + .28 * (np.floor(k) % 2) + .2 * (fbm(P, 2.5, seed, 2) - .5))[:, None]
            if text: col = mix(col, hx(text), print_(P[:, 0], a, seed, .07) * step(.10, .13, e) * .8)
            col = mix(col, hx(line), on(np.abs(e - .085) - .017, .010) * .95); return mix(col, hx(PALE), on(e - .022, .010))
        return paint
