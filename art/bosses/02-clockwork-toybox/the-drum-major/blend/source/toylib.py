"""Old toy materials and hard-surface pieces shared by my two Clockwork Toybox bosses: chipped enamel over a printed pattern, turned wood, springs, jagged panels, bells."""
import math
from kit import *
from paint import H, stretched, lighten, fillcol

RED, BLUE, CREAM, DEEP, WOOD, BRASS = "#a8362b", "#2f5a75", "#d8c8a0", "#1f3d50", "#8a5a30", "#a87c30"


# ---------------------------------------------------------------- paint
def enamel(base=RED, pattern=None, under="#d9cba6", bare="#8b8d88", rust="#6d3f22", chip=.45, fade=.25, crackle=0.0, grime=.6, k=2.0, seed=0, gloss=.35):
    """Thick toy enamel.  pattern(P, N) -> colours prints on top of `base`.  Chips show the undercoat as a pale ring and bare metal or wood inside; crackle adds fine age cracks."""
    def paint(P, N, c):
        q = P / F(k); col = pattern(P, N).astype(F) if pattern else fillcol(P, base); col = col * (.90 + .20 * fbm(q, .8, seed, 2))[:, None]
        g = col.mean(1, keepdims=True); col = mix(col, g * np.array([1.10, 1.05, .95], F) + .05, fade * step(.45, .75, fbm(q, 1.2, seed + 2, 2)))
        col = mix(col, np.minimum(col * 1.35 + .07, 1), gloss * step(.62, .74, stretched(q, (.15, .2, 1), 5, .5, seed + 6, 1)) * .55)                                  # vertical shine streaks
        if crackle: d, gap, _ = cells(P, 1.9, seed + 31); a = step(.40, .60, fbm(q, 1.1, seed + 33, 2)); col = mix(col, H("#3a2a1c"), step(.055, .015, gap) * a * crackle)
        w = fbm(q, 1.9, seed + 4, 4) + .34 * c["edge"] + .07 * noise(q, 7, seed + 5); t = .86 - .24 * chip
        metal_ = fillcol(P, bare) * (.60 + .55 * noise(q, 5, seed + 7))[:, None]; metal_ = mix(metal_, H(rust), step(.42, .62, fbm(q, 2.6, seed + 8, 3)) * .85)
        col = mix(col, H(rust), step(.60, .76, fbm(q, (4, 4, .6), seed + 11, 2)) * .40); col = mix(col, H(under), step(t - .040, t - .020, w) * .85); col = mix(col, metal_, step(t + .000, t + .020, w))
        dirt = np.clip(.75 * c["cav"] + .55 * (1 - c["ao"]) * fbm(q, 2.0, seed + 15, 2) * 1.6, 0, 1); return mix(col, H("#20160f"), dirt * grime)
    return paint


def flat(P, h): return np.repeat(H(h), len(P), 0).astype(F)


def uvw(P, N):
    """Flat coordinates on a box: across and up, chosen by which way the face looks."""
    a = np.abs(N); side = a[:, 0] > np.maximum(a[:, 1], a[:, 2]); top = a[:, 2] > np.maximum(a[:, 0], a[:, 1])
    return np.where(side, P[:, 1], P[:, 0]), np.where(top, P[:, 1], P[:, 2])


def harlequin(a, b, line=None, w=.8, h=1.2, at=(0, 0), lw=.05, uv=None):
    """Diamonds of two colours with a thin line between them."""
    def pat(P, N):
        u, z = (uv or uvw)(P, N); p, q = (u - at[0]) / w + (z - at[1]) / h, (u - at[0]) / w - (z - at[1]) / h; col = np.where(((np.floor(p) + np.floor(q)) % 2 < 1)[:, None], H(a), H(b))
        if line: d = np.minimum(np.abs(p - np.round(p)), np.abs(q - np.round(q))); col = mix(col, H(line), step(lw * 1.5, lw, d))
        return col
    return pat


def bands(cols, width, axis=(0, 0, 1), c0=(0, 0, 0)):
    """Stripes across an axis."""
    ax = unit(np.asarray(axis, F)); C = np.concatenate([H(q) for q in cols])
    return lambda P, N: C[np.floor(((P - np.asarray(c0, F)) @ ax) / width).astype(int) % len(C)]


def segments(cols, n, c0, axis=(0, 0, 1), front=(0, 1, 0), phase=0.0, twist=0.0):
    """Stripes that run round an axis like the slices of a beach ball.  twist turns them into a barber pole."""
    M = frame(axis, front); C = np.concatenate([H(q) for q in cols])
    def pat(P, N): q = (P - np.asarray(c0, F)) @ M; a = np.arctan2(q[:, 1], q[:, 0]) / (2 * np.pi) + phase + twist * q[:, 2]; return C[np.floor((a % 1) * n).astype(int) % len(C)]
    return pat


def turned(base=WOOD, dark="#3f2412", light="#c08a50", k=2.0, seed=0, axis=(0, 0, 1)):
    """Bare turned wood under worn varnish."""
    p = RECIPES["wood"](base=base, dark=dark, light=light, axis=axis, seed=seed, k=k); return lambda P, N, c: mix(p(P, N, c), H("#1c120b"), .55 * c["cav"] + .2 * (1 - c["ao"]))


def steel(base="#777a78", seed=0, rusty=.45, k=2.0): return RECIPES["metal"](base=base, rust="#7a4422", dark="#23211f", shine="#d6d3c6", rusty=rusty, wear=.8, seed=seed, k=k)
def brass(seed=0, amount=.12, base=BRASS, k=2.0): return RECIPES["verdigris"](base=base, green="#4d7f72", dark="#332410", shine="#f0d590", amount=amount, seed=seed, k=k)


# ---------------------------------------------------------------- shapes
def coil(path, R, r, turns, per=11, m=5, ext=.10, start=0.0):
    """Coil round a centre line that lies in the YZ plane; it starts and ends at the creature's RIGHT side, so bending forwards or back does not open a gap between two coils.
    path: spline points.  R: (first, last) coil radius.  ext: extra turns at both ends, slightly thinner, to hide the joint."""
    s = spline(path, 8); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]; L = d[-1]; at = lambda q: np.array([np.interp(q, d, s[:, i]) for i in range(3)]); n = int(round((turns + 2 * ext) * per)); pts, rs = [], []
    x = np.array([1.0, 0, 0])
    for i in range(n + 1):
        a = -ext + (turns + 2 * ext) * i / n; q = L * a / turns; m0 = float(np.clip(q, .02, L - .02)); tg = at(m0 + .02) - at(m0 - .02); tg = tg / np.linalg.norm(tg); e = float(np.clip(q, 0, L)); c = at(e) + tg * (q - e)
        y = np.cross(tg, x); th = 2 * np.pi * (a + start); Rq = R[0] + (R[1] - R[0]) * e / L; pts.append(c + x * Rq * math.cos(th) + y * Rq * math.sin(th)); rs.append(r * (.86 if a < 0 or a > turns else 1))
    return mesh.sweep(pts, rs, m, ref=(0, 0, 1))


def jag(pts, n=3, amp=.12, seed=0):
    """Splintered line through the given points: n extra corners per span, alternately to both sides."""
    rnd = np.random.default_rng(seed); out = [tuple(pts[0])]; s = 1
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a, float), np.array(b, float); e = b - a; m = np.array([-e[1], e[0]]) / np.linalg.norm(e)
        for i in range(1, n + 1): out.append(tuple(a + e * (i + rnd.uniform(-.25, .25)) / (n + 1) + m * s * amp * rnd.uniform(.5, 1.2))); s = -s
        out.append(tuple(b))
    return out


def bell(c, r=.22, hang=None, n=8, m=5):
    """Jingle bell with a belt; a cap links it to `hang`."""
    c = np.asarray(c, float); M = mesh.ball(c, r, n, m) + mesh.ring(c, r * 1.02, r * .13, n=n, m=3)
    return M + mesh.rod(c, np.asarray(hang, float), r * .22, n=4) if hang is not None else M


def zigzag(z_top, z_long, z_short, r_top, r_hem, n=8, thick=.10, c=(0, 0, 0), M=None, squash=1.0, phase=.5):
    """Skirt, cuff or collar with a pointed hem (n points).  Local +Z is the axis."""
    k = 2 * n; ang = lambda i: 2 * np.pi * (i + phase) / k; ring_ = lambda r, zf: [(r * math.cos(ang(i)), r * squash * math.sin(ang(i)), zf(i)) for i in range(k)]; hem = lambda i: z_long if i % 2 == 0 else z_short; mid = lambda i: (z_top * .45 + z_short * .55)
    r_mid = r_top + (r_hem - r_top) * .55; R = [ring_(r_top - thick, lambda i: z_top - thick * .4), ring_(r_hem - thick * .9, hem), ring_(r_hem, hem), ring_(r_mid + thick * .35, mid), ring_(r_top, lambda i: z_top)]; return mesh.loft(R).at(c, M)


def ruff(r0, r1, amp, n=16, thick=.10, c=(0, 0, 0), M=None, squash=1.0):
    """Stiff pleated collar."""
    k = 2 * n; g = lambda r, h, a: [(r * math.cos(2 * np.pi * i / k), r * squash * math.sin(2 * np.pi * i / k), h + a * (1 if i % 2 else -1)) for i in range(k)]
    return mesh.loft([g(r0, -thick, amp * .25), g(r1, -thick * .4, amp), g(r1, thick * .4, amp), g(r0, thick, amp * .25)]).at(c, M)


def rivets(pts, n, r=.09): return sum((mesh.rivet(p, n, r) for p in pts), None)


def revolve(prof, n, at, change=None):
    """Closed ring-shaped solid: a closed outline prof [(along, radius) ...] turned round an axis.  at(angle, radius, along) -> point.  change(i, k, along, radius) -> (along, radius) can make an edge ragged."""
    V = []; m = len(prof)
    for i in range(n):
        for k, (h, r) in enumerate(prof): h, r = change(i, k, h, r) if change else (h, r); V.append(at(2 * np.pi * i / n, r, h))
    T = []
    for i in range(n):
        for k in range(m): a, b, c, d = i * m + k, ((i + 1) % n) * m + k, ((i + 1) % n) * m + (k + 1) % m, i * m + (k + 1) % m; T += [(a, b, c), (a, c, d)]
    return mesh.Mesh(V, T)


def tiers(a, b, r0, r1, n=4, points=7, thick=.07, open_=.55):
    """Bottle-brush plume: stacked pointed cones."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / n; M = frame(-(b - a)); out = None
    for i in range(n): L = np.linalg.norm(d); r = r0 + (r1 - r0) * i / max(n - 1, 1); out = zigzag(L * .75, -L * .75, -L * .15, r * open_, r, points, thick, a + d * (i + .55), frame(b - a), phase=.5 + i) + out
    return out
