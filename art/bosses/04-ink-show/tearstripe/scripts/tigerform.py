"""Tearstripe: skeleton and forms (Blender axes, studs).  Limbs are written for the RIGHT side.
The front half is thick papier-mache.  The back half is blank poster paper over black laths, and its stripes are tears that let the light out.  The hoop he is stuck in leans back round a rod through his waist."""
from kit import *
from paperform import *

C0 = A(0, 0, 5.4); RO, RI, HALF, LEAN, TURN = 4.4, 4.02, .34, 20.0, 13.0                      # the hoop: middle, outer and inner radius, half its width, how far it leans back and hangs askew at rest
SHO, ELB, WRI = A(1.50, 3.05, 5.10), A(2.02, 2.20, 3.10), A(1.92, 3.25, .98)                  # front leg
HIP, KNE, ANK = A(1.22, -3.70, 5.30), A(1.66, -2.50, 3.25), A(1.58, -4.45, 1.12)              # hind leg
NEC, HEA = A(0, 4.05, 5.70), A(0, 5.30, 5.50)
HC, HS = A(0, 6.30, 5.42), 1.16                                                                # middle and size of the head
JAW = HC + A(0, .22, -.62) * HS
TAIL = [A(0, -4.85, 6.15), A(0, -6.05, 5.25), A(0, -7.30, 4.75), A(0, -8.50, 5.30), A(0, -8.75, 6.60)]
BREAST = A(0, 4.62, 4.05)                                                                     # the rip in his chest


def skeleton():
    g = Rig("quad", 6.9); g.size = dict(shoulder=6.9, length=1.0, width=1.0, leg=.75, hip=1.0, belly=3.5, bulk=1.0, chest_y=2.6, hip_y=-3.4, head=1.3, paw=1.0, stance="cat")
    wide = dict(x=(-178, 178), y=(-90, 90), z=(-178, 178)); hinge = dict(x=(-160, 160), y=(-12, 12), z=(-12, 12))
    g.add("Root", None, C0, "Chest", dict(x=(-70, 70), y=(-180, 180), z=(-185, 185)), r=.8)
    g.add("Spine", "Root", (0, .45, 5.4), "Hips", dict(x=(-30, 30), y=(-22, 22), z=(-16, 16)), r=.8)
    g.add("Hoop", "Root", C0, limits=dict(x=(-40, 75), y=(-6, 6), z=(-6, 6)), r=.34)
    add_head(g, "Root", NEC, HEA, JAW, r=(.95, .85, .34)); g.limit("Neck", x=(-60, 60), y=(-60, 60), z=(-35, 35)); g.limit("Head", x=(-60, 60), y=(-60, 60), z=(-45, 45)); g.limit("Jaw", x=(-50, 12), y=(-8, 8), z=(-8, 8))
    for i, n in enumerate(("Tail", "Tail2", "Tail3")): g.add(n, ("Spine", "Tail", "Tail2")[i], TAIL[i], limits=dict(x=(-70, 70), y=(-60, 60), z=(-45, 45)), r=(.26, .22, .20)[i])
    for s, n in ((-1, "Left"), (1, "Right")):
        m = A(s, 1, 1); ph = 0.0 if s < 0 else .5
        add_leg(g, n + "Front", "Root", SHO * m, ELB * m, WRI * m, (.90, .56, .42), toe=1.75, foot="Paw", phase=(ph + .22) % 1, limits=(wide, hinge, wide), hinge=(1, 0, 0))
        add_leg(g, n + "Hind", "Spine", HIP * m, KNE * m, ANK * m, (.50, .36, .32), toe=1.65, foot="Paw", phase=ph, limits=(wide, hinge, wide), hinge=(1, 0, 0))
    return g


# ---------------------------------------------------------------- helpers
_DIR = {}
def _dirs(n, seed):
    if (n, seed) not in _DIR:
        r = np.random.default_rng(seed); N = r.normal(size=(n * 8, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); keep = [N[0]]
        while len(keep) < n: keep.append(N[np.argmin((N @ np.array(keep).T).max(1))])
        _DIR[n, seed] = np.array(keep, F), r.uniform(.86, .97, n)
    return _DIR[n, seed]


def cut(P, c, r, R=None, n=16, seed=0, k=.02):
    """An ellipsoid pared down to n flat faces, like a block shaped with a broad chisel."""
    q = local(P, c, R); r = np.asarray(r, F); N, h = _dirs(n, seed); d = None
    for m, s in zip(N, h): e = q @ m - float(np.linalg.norm(m * r)) * float(s); d = e if d is None else smax(d, e, k)
    return smax(d, ellipsoid(q, (0, 0, 0), r * 1.02), k)


def along(P, prof, e=2.3):
    """A body along y.  prof rows: (y, height of the middle, half width, half height)."""
    return tube(P[:, [0, 2, 1]], [(y, 0, z, a, b) for y, z, a, b in prof], e)


def at(prof, y, a, off=0.0, e=2.3):
    """A point on such a body: a degrees from straight up, + to the right."""
    q = np.array(sorted(prof), float); z, w, h = (float(smooth_interp(np.array([y], F), q[:, 0], q[:, i])[0]) for i in (1, 2, 3)); t = np.radians(a); s, c = np.sin(t), np.cos(t); k = (abs(s) ** e + abs(c) ** e) ** (-1 / e); return A(s * k * (w + off), y, z + c * k * (h + off))


def shoot(f, o, d, far=5.0, first=False):
    """Where a ray from o along d leaves the solid f."""
    t = np.linspace(0, far, 220); g = f((A(*o) + unit3(d) * t[:, None]).astype(F)); i = np.nonzero(g < 0)[0]; return A(*o) + unit3(d) * (t[i[0 if first else -1]] if len(i) else .1)


# ================================================================ front half
CHEST = [(-.70, 5.30, 1.36, 1.16), (.35, 5.28, 1.44, 1.24), (1.35, 5.24, 1.80, 1.52), (2.45, 5.18, 2.06, 1.74), (3.40, 5.14, 1.92, 1.70), (4.25, 5.16, 1.48, 1.42), (4.85, 5.24, .95, .95)]
RIP = [(-.62, .30), (-.40, .72), (-.18, .46), (.05, .98), (.26, .55), (.58, .62), (.50, .12), (.78, -.22), (.40, -.34), (.30, -.86), (.02, -.52), (-.30, -.92), (-.42, -.40), (-.80, -.30)]
RN = unit3(A(0, .80, -.52)); RU = unit3(A(0, .52, .80))                                       # which way the rip faces, and up along the chest


def body(P):
    """The painted trunk before anything is torn out of it."""
    q = sym(P); d = along(P, CHEST); d = smax(d, P[:, 1] - 4.8, .25)
    d = smin(d, cut(q, (0, 3.80, 4.50), (1.30, 1.20, 1.30), None, 18, 6), .10)                 # breast
    d = smin(d, cut(q, (.66, 2.80, 6.32), (.74, 1.30, .74), rot(-6, 16, 0), 13, 4), .10)        # withers, one on each side of the spine
    return smin(d, cut(q, (1.28, 1.25, 5.20), (.62, 1.25, 1.25), rot(0, 0, 10), 12, 8), .12)   # ribs


def rip_hole(P): q = P - v(*BREAST); return smax(poly2(np.stack([q[:, 0], q @ v(*RU)], 1), RIP), np.abs(q @ v(*RN)) - .75, .02)


def edge(P):
    """The ragged end of the painted half, just behind the hoop."""
    a = np.arctan2(P[:, 0], P[:, 2] - 5.30); z = lambda x, w: np.abs(((x / w) % 1) - .5) * 2; return -.52 + .34 * z(a + .4, .52) - .22 * z(a, .31) + .18 * np.sin(a * 2 + 1)


def chest(P):
    d = smax(body(P), edge(P) - P[:, 1], .02); d = sub(d, smax(along(P, [(y, z, w - .17, h - .17) for y, z, w, h in CHEST]), P[:, 1] + .18, .02), .02); return sub(d, rip_hole(P), .02)


def rip_flaps():
    """The paper round the hole in his chest, folded outwards."""
    X = A(1, 0, 0); q = [BREAST + X * x + RU * u for x, u in RIP]; c = BREAST + RU * .05; out = None
    for i, j, L in ((13, 1, .62), (3, 5, .66), (6, 8, .58), (9, 11, .72), (11, 13, .46)):
        a, b = (np.asarray(snap(body, p), float) - RN * .03 for p in (q[i], q[j])); m = (a + b) / 2; o = unit3(m - c); f = flap(a, b, RN, o, L, (.5, 1.1), .09); out = f if out is None else out + f
    return out


def neck(P): d = chain(P, [NEC + A(0, -.35, -.10), NEC + A(0, .5, .02), HEA + A(0, .35, .02)], [1.22, 1.20, 1.05], .1); return smin(d, cut(P, (0, 4.75, 6.05), (.70, 1.15, .72), rot(-10, 0, 0), 12, 9), .10)


def shoulder(P):
    L = ELB - SHO; d = cut(P, SHO + A(.30, -.05, .16), (.98, 1.30, 1.52), rot(-14, 0, 0), 17, 11); d = smin(d, capsule(P, SHO + L * .15, ELB, .92, .64), .10)
    d = smin(d, cut(P, SHO + L * .50 + A(.10, -.46, .10), (.72, .72, 1.20), frame(L), 13, 13), .06); return smin(d, cut(P, SHO + L * .42 + A(.10, .52, .02), (.68, .60, 1.10), frame(L), 13, 14), .06)


def forearm(P):
    L = WRI - ELB; d = capsule(P, ELB, WRI, .66, .54); d = smin(d, cut(P, ELB + L * .34 + A(.14, .16, 0), (.74, .78, 1.20), frame(L), 14, 15), .05); return smin(d, cut(P, ELB + L * .22 + A(-.02, -.30, 0), (.62, .56, .90), frame(L), 12, 16), .05)


TOES = [(-.72, 1.62, 13), (-.26, 1.92, 4), (.26, 1.90, -4), (.72, 1.56, -14)]                 # x from the middle of the paw, how far ahead of the ankle, splay


def paw(P):
    x = WRI[0]; d = chain(P, [WRI + A(0, 0, .15), WRI + A(0, .02, -.12)], [.58, .66], .05); d = smin(d, cut(P, (x, WRI[1] + .62, .56), (1.12, 1.20, .66), rot(-7, 0, 0), 17, 21), .16); d = smin(d, box(P, (x, WRI[1] + .95, .42), (.98, .50, .42), .22), .12); d = smin(d, ellipsoid(P, (x, WRI[1] - .28, .42), (.74, .60, .50)), .22)
    for o, y, s in TOES: d = smin(d, cut(P, (x + o * 1.06, WRI[1] + y - .32, .44), (.33, .62, .48), rot(-4, 0, s), 12, 31), .035)
    return d


def claws():
    m = None
    for o, y, s in TOES: a = np.radians(s); f = A(-np.sin(a), np.cos(a), 0); p = A(WRI[0] + o * 1.06, WRI[1] + y - .32, .40) + f * .46; r = A(f[1], -f[0], 0); q = mesh.loft([[p + r * .13 + (0, 0, .10), p - r * .13 + (0, 0, .10), p - r * .13 - (0, 0, .14), p + r * .13 - (0, 0, .14)], [p + f * .30 + r * .08 + (0, 0, .02), p + f * .30 - r * .08 + (0, 0, .02), p + f * .30 - r * .08 - (0, 0, .24), p + f * .30 + r * .08 - (0, 0, .24)], [A(*(p + f * .52)[:2], .03)]]); m = q if m is None else m + q
    return m


# ================================================================ head.  Local axes: y out of the face, z up; hd(P) takes points there
def hd(P): return (P - v(*HC)) / F(HS)
def fc(x, y, z): return HC + A(x, y, z) * HS


def skull(P):
    p = hd(P); q = sym(p); d = cut(p, (0, -.10, .20), (1.24, 1.22, 1.02), None, 20, 41)
    d = smin(d, cut(q, (.82, .28, -.28), (.62, .82, .72), rot(0, 0, 12), 14, 42), .07)                       # cheeks
    d = smin(d, box(q, (.50, .88, .52), (.52, .34, .17), .08, rot(-16, 20, -20)), .07)                       # brows, drawn together
    br = mesh.loft([[(-.42, .55, .62), (.42, .55, .62), (.66, .55, -.62), (-.66, .55, -.62)], [(-.30, 1.55, .30), (.30, 1.55, .30), (.62, 1.45, -.62), (-.62, 1.45, -.62)], [(-.27, 2.12, .06), (.27, 2.12, .06), (.52, 2.12, -.62), (-.52, 2.12, -.62)]]); d = smin(d, br(p), .06)          # bridge of the nose
    d = smin(d, cut(q, (.36, 1.78, -.38), (.44, .58, .40), rot(0, 0, -6), 14, 44), .035)                     # the two lips
    d = sub(d, ellipsoid(q, (.66, 1.18, .22), (.34, .36, .19), rot(0, 18, -24)), .05)                        # eye pits
    d = smax(d, -.72 - p[:, 2], .03); d = sub(d, box(p, (0, 1.10, -.74), (.50, .95, .22), .08), .04)          # flat below, hollow behind the teeth
    e = ellipsoid(q, (.98, -.30, 1.10), (.50, .24, .52), rot(8, 26, -14)); e = sub(e, ellipsoid(q, (1.02, -.08, 1.12), (.34, .24, .37), rot(8, 26, -14)), .03); d = smin(d, e, .05)
    e2 = sphere(p, (-1.46, -.18, 1.44), .20); return sub(d, e2, .02) * F(HS)                                  # a bite is missing from his left ear


def chin(P):
    p = hd(P); q = sym(p); d = box(p, (0, .98, -1.02), (.62, 1.06, .24), .12, rot(3, 0, 0)); d = smin(d, cut(p, (0, 1.88, -1.12), (.48, .36, .36), None, 13, 45), .06); d = smin(d, ellipsoid(q, (.70, .12, -.80), (.30, .52, .42)), .10); d = smin(d, cut(q, (.48, .75, -1.10), (.34, .90, .34), None, 12, 46), .05)
    d = smax(d, p[:, 2] + .78, .03); return sub(d, box(p, (0, 1.10, -.80), (.42, .88, .16), .06), .04) * F(HS)


def nose():
    q = lambda *r: [fc(*p) for p in r]; return mesh.loft([q((-.34, 2.02, .16), (.34, 2.02, .16), (.36, 2.05, .02), (.13, 2.08, -.30), (-.13, 2.08, -.30), (-.36, 2.05, .02)), q((-.29, 2.36, .10), (.29, 2.36, .10), (.31, 2.42, -.04), (.07, 2.34, -.30), (-.07, 2.34, -.30), (-.31, 2.42, -.04))])


def fangs(lower=False):
    """Card teeth: big square-cut fangs and a row of small points."""
    t = lambda x, y, z, h, w, f=0.0: mesh.tooth(fc(x, y, z), fc(x * .97, y + f, z + h), w * HS, w * .72 * HS); rows = [(.40, 2.02, -.62, -.62, .13, .05), (.17, 2.14, -.62, -.24, .075, 0), (.50, 1.55, -.64, -.24, .09, 0), (.52, 1.22, -.64, -.30, .10, 0), (.52, .86, -.64, -.22, .10, 0)] if not lower else [(.31, 1.90, -.86, .52, .12, .03), (.10, 1.98, -.86, .20, .07, 0), (.44, 1.42, -.86, .22, .09, 0), (.46, 1.05, -.86, .26, .10, 0)]
    m = sum((t(*r) for r in rows), None); return m + m.flip()


def tongue(): return mesh.sheet([[fc(x * w, y, -.80 + z + .05 * abs(x) * 2) for x in (-1, 0, 1)] for y, w, z in ((.35, .28, 0), (.95, .33, .08), (1.50, .30, .10), (1.85, .16, .02))], .09)


def ruff(kind):
    """Side whiskers of cut card in three layers, one behind the other.  Right side."""
    P = dict(cream=[((.95, .30, -.10), (1.66, -.55, -.62), .52, .13), ((.86, .42, -.48), (1.42, -.30, -1.16), .50, .13), ((.70, .55, -.72), (.98, .02, -1.58), .44, .13)], black=[((.98, .05, .12), (1.80, -.85, -.12), .56, .11), ((.92, .12, -.28), (1.62, -.72, -.92), .52, .11), ((.78, .28, -.62), (1.22, -.35, -1.46), .46, .11)], red=[((1.00, -.12, .42), (1.74, -1.05, .38), .56, .11), ((.70, .05, -.70), (.92, -.62, -1.70), .46, .11)])[kind]
    return sum((blade(fc(*a), fc(*b), (.15, .2, 1), w * HS, t, .36, (.05, 0, 0)) for a, b, w, t in P), None)


# ================================================================ the hoop
TILT = np.asarray(rot(0, 0, TURN) @ rot(LEAN, 0, 0), float); HX, HN, HU = TILT.T                  # across it, through it, and up in its plane


def hp(x, t, d=0.0): return C0 + HX * x + HU * t + HN * d


def hoop():
    n = 48; sec = [(RO, -HALF + .07), (RO, HALF - .07), (RO - .07, HALF), (RI, HALF), (RI, -HALF), (RO - .07, -HALF)]; k = len(sec)
    V = [hp(r * np.sin(2 * np.pi * i / n), r * np.cos(2 * np.pi * i / n), d) for i in range(n) for r, d in sec]; T = []
    for i in range(n):
        for j in range(k): a, b, c, e = i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j; T += [(a, b, c), (a, c, e)]
    return mesh.Mesh(V, T)


def rod(): return mesh.rod(hp(-4.16, 0), hp(4.16, 0), .15, n=6)


NOTCH = [(-97, 1.78), (-80, 1.60), (-62, 1.92), (-46, 1.62), (-30, 1.98), (-14, 1.66), (2, 1.86), (17, 1.62), (33, 2.02), (49, 1.70), (64, 1.94), (82, 1.60), (99, 1.82)]


def poster(R=RI + .05):
    """What is left of the paper in the hoop: only the lower half, in ragged ends round his waist.  Angles run from his left (-90) round the bottom (0) to his right (+90)."""
    n = 27; g = np.linspace(-1, 1, n); rnd = np.random.default_rng(8); rows = [[], [], [], []]; na, nr = np.array(NOTCH).T
    for i, u in enumerate(g):
        a = -84 + (u + 1) / 2 * (84 + 97); inner = float(np.interp(a, na, nr)) + (.16 if i % 2 else -.12) * rnd.uniform(.3, 1)
        for k, t in enumerate((0, .30, .66, 1)):
            r = inner + (R - inner) * t; b = np.radians(a); x, y = r * np.sin(b), -r * np.cos(b)
            if i in (0, n - 1): y += (-.62, .28, -.30, .10)[k] if i == 0 else (.30, -.34, .22, .0)[k]                # the torn upper edges
            rows[k].append(hp(x, y, (.16 * (1 if i % 2 else -1) * (1 - t) + rnd.uniform(-.05, .05)) if k < 3 else 0))
    return mesh.sheet(rows, .10)


def poster_flaps():
    """Pieces pushed forward when he jumped; they curl back over the sheet."""
    out = None
    for a0, a1, L, curl, sd in ((-74, -40, 1.05, 125, 1), (22, 52, .95, 135, 3), (60, 88, 1.10, 115, 4), (-24, 6, .70, 120, 5)):
        p = lambda a: hp(1.80 * np.sin(np.radians(a)), -1.80 * np.cos(np.radians(a)), .05); m = np.radians((a0 + a1) / 2); f = curl_flap(p(a0), p(a1), HN, hp(np.sin(m), -np.cos(m)) - C0, L, curl, sd, start=8, t=.09); out = f if out is None else out + f
    return out


# ================================================================ back half: laths and blank paper
REAR = [(.05, 5.30, 1.32, 1.12), (-1.0, 5.36, 1.28, 1.14), (-2.2, 5.46, 1.36, 1.22), (-3.4, 5.60, 1.50, 1.28), (-4.3, 5.56, 1.30, 1.14), (-4.95, 5.52, .82, .82)]
TEARS = [(-.88, .36, .26, 1, 104, 88), (-1.70, .44, .34, 2, 92, 112), (-2.52, .50, .30, 3, 116, 94), (-3.30, .46, .26, 4, 96, 108), (-4.04, .34, .16, 5, 90, 84)]      # where a stripe starts at the spine, how wide it gapes, how far it runs back on its way down, and how many degrees down it ends on the left and right


def tear(k, a, side):
    """Middle and width of tear k at angle a (degrees from the spine): it opens at once and runs out to a point, like a stripe."""
    y, w, back, sd, l, r = TEARS[k]; u = abs(a) / 180; e = l if side < 0 else r; n = lambda f, s: float(noise(np.array([[u * f, side * 3.1 + sd, s]], F), 1.0, 7)[0]) - .5; t = np.clip((abs(a) - 7) / (e - 7), 0, 1); g = w * min(t / .16, 1) * (1 - t) ** .75; return y - back * u * 1.8 + .34 * n(5, 1) * (abs(a) > 8), g * (1 + .7 * n(9, 2)) - .05 * (g < .02)


def hide():
    """Six bands of paper over his ribs.  They touch along the spine; between them gape the stripes."""
    out = None; ends = [(140, 128), (150, 142), (132, 152), (152, 136), (140, 148), (126, 118)]; rnd = np.random.default_rng(3)
    for k in range(6):
        l, r = ends[k]; an = np.r_[-l, -112, -92, -68, -44, -22, -7, 7, 22, 44, 68, 92, 112, r]; rows = []
        for i, a in enumerate(an):
            s = -1 if a < 0 else 1; f = (lambda q: tear(q, a, s)); y0 = .02 if k == 0 else f(k - 1)[0] - f(k - 1)[1] / 2; y1 = -4.98 + .10 * np.sin(a / 14) if k == 5 else f(k)[0] + f(k)[1] / 2; j = (rnd.uniform(4, 13) if i in (0, 13) else 0) * s
            if i in (0, 13): m = (y0 + y1) / 2; y0, y1 = m + (y0 - m) * .8, m + (y1 - m) * .8
            rows.append([at(REAR, y0, a - j, .02 + .03 * (k % 2)), at(REAR, (y0 + y1) / 2, a + j, .09 + .03 * (k % 2)), at(REAR, y1, a - j * .6, .02 + .03 * (k % 2))])
        m = mesh.sheet(rows, .10); out = m if out is None else out + m
    return out


def frame_():
    """Black laths: four rings, a spine, side rails and the block the legs hang on."""
    m = None; add = lambda q: q if m is None else m + q
    for y in (-.65, -2.05, -3.55, -4.55): m = add(mesh.sweep([at(REAR, y, a, -.12) for a in np.arange(0, 360, 30)], .085, 4, True, ref=(0, 1, 0)))
    for a, y1 in ((0, -5.05), (62, -4.75), (-62, -4.75), (128, -4.6), (-128, -4.6)): ys = np.linspace(-.25, y1, 5); m = add(mesh.sweep([at(REAR, y, a, -.10) for y in ys], .10, 4, ref=(1, 0, 0) if a == 0 else (0, 0, 1)))
    m = add(mesh.rod((0, .75, 5.4), (0, -1.0, 5.4), .30, .24, 7)); m = add(mesh.rod((-1.50, HIP[1], HIP[2]), (1.50, HIP[1], HIP[2]), .30, n=8, ch=.05))
    m = add(mesh.rod((0, -.95, 5.4), at(REAR, -.65, 180, -.1), .09, n=4)); m = add(mesh.rod((0, -.95, 5.4), at(REAR, -.65, 0, -.1), .09, n=4))
    return m


def lantern():
    """The light inside him: a long paper lantern on its side."""
    prof = [(0, .34), (.06, .60), (.28, .80), (.52, .86), (.78, .78), (.95, .52), (1, .30)]; return mesh.lathe((0, -1.05, 5.44), (0, -4.80, 5.50), prof, 12)


def wrap(P, Q, front, rows, bands, a0=-150, a1=150, thick=.09, seed=0, n=8):
    """Bands of paper round a lath from P to Q, open on the inside.  rows: (0..1 along, half width out, half width to front and back, offset of the middle); bands: (from, to, slant)."""
    M = frame(Q - P, front).astype(float); q = np.array(rows, float); I = lambda u, i: float(smooth_interp(np.array([u], F), q[:, 0], q[:, i])[0]); rnd = np.random.default_rng(seed); out = None; sx = np.sign((M[:, 0] @ A(1, 0, 0))) or 1

    def S(u, a, off=0.0): t = np.radians(a); f = M[:, 1]; o = M[:, 0] * sx; return P + (Q - P) * u + f * (np.sin(t) * (I(u, 2) + off) + I(u, 3)) + o * (np.cos(t) * (I(u, 1) + off) + I(u, 4))
    for k, (u0, u1, sl) in enumerate(bands):
        r = []
        for i, a in enumerate(np.linspace(a0, a1, n)):
            w = np.sin(np.pi * i / (n - 1)); j = rnd.uniform(4, 16) * (i in (0, n - 1)) * (1 if a < 0 else -1); e0, e1 = u0 + sl * (a / 150) + rnd.uniform(-.02, .02) + .03 * (1 - w), u1 + sl * (a / 150) + rnd.uniform(-.02, .02) - .05 * (1 - w); r.append([S(e0, a + j, .02), S((e0 + e1) / 2, a - j, .08), S(e1, a + j, .0)])
        m = mesh.sheet(r, thick); out = m if out is None else out + m
    return out


def thigh(): return wrap(HIP + A(.05, 0, .55), KNE + A(0, 0, .0), (0, 1, 0), [(0, .50, .78, -.05, .10), (.30, .66, 1.05, -.10, .10), (.62, .58, .84, -.06, .04), (1, .42, .50, 0, 0)], [(-.02, .26, .05), (.36, .58, .06), (.68, .98, .05)], seed=1)
def shin(): return wrap(KNE, ANK, (0, 1, .3), [(0, .40, .50, 0, 0), (.35, .44, .60, -.08, .02), (.75, .34, .40, 0, 0), (1, .34, .38, 0, 0)], [(.10, .40, .04), (.52, .90, .05)], a0=-170, a1=170, seed=2)
def thigh_lath(): return mesh.rod(HIP + A(0, 0, .30), KNE, .19, .16, 6) + mesh.ball(HIP + A(.12, 0, 0), .40, 8, 4) + mesh.ball(KNE, .33, 8, 4) + mesh.rod(HIP + A(.0, -.55, .0), KNE + A(0, -.05, .1), .10, n=4)
def shin_lath(): return mesh.rod(KNE, ANK, .16, .15, 6) + mesh.ball(KNE, .27, 8, 4) + mesh.ball(ANK, .28, 8, 4)


def hind_paw():
    """A paw folded from one sheet: a flat ridge, four toes."""
    x, y, z = ANK; s = lambda dy, w, h, lo=0.0, k=.62: [A(x - w, y + dy, lo), A(x + w, y + dy, lo), A(x + w * 1.02, y + dy, lo + h * .45), A(x + w * k, y + dy, h), A(x - w * k, y + dy, h), A(x - w * 1.02, y + dy, lo + h * .45)]
    m = mesh.loft([s(-.50, .30, .50), s(-.30, .46, .86), s(.10, .56, 1.16, 0, .56), s(.62, .80, .88, 0, .66), s(1.02, .88, .70, 0, .78)])
    for o, L in ((-.62, .58), (-.21, .78), (.21, .78), (.62, .58)):
        c = A(x + o, y + .95, 0); m = m + mesh.loft([[c + (-.19, 0, 0), c + (.19, 0, 0), c + (.20, 0, .36), c + (0, 0, .66), c + (-.20, 0, .36)], [c + (-.20, L * .55, 0), c + (.20, L * .55, 0), c + (.20, L * .55, .28), c + (0, L * .55, .52), c + (-.20, L * .55, .28)], [c + (-.10, L, 0), c + (.10, L, 0), c + (.10, L, .10), c + (0, L, .20), c + (-.10, L, .10)]])
    return m + mesh.ball(ANK, .30, 8, 4)


def tail(i):
    """One stretch of the tail: black wire, and paper rolled round it."""
    p, q = TAIL[i], TAIL[i + 1] if i < 2 else TAIL[3]; r0, r1 = (.34, .30, .27, .25)[i], (.31, .28, .25)[i]
    if i < 2: d = unit3(q - p); return mesh.lathe(p + d * .12, q - d * .10, [(0, r0 * .92), (.08, r0 * 1.10), (.5, (r0 + r1) / 2), (.92, r1 * 1.06), (1, r1 * .9)], 6)
    pts = [TAIL[2], (TAIL[2] + TAIL[3]) / 2 + A(0, -.22, -.18), TAIL[3], (TAIL[3] + TAIL[4]) / 2 + A(0, -.14, .05)]; return mesh.sweep(pts, [.27, .27, .26, .24], 6)


def tail_wire(i):
    P = [TAIL[i], TAIL[i + 1]]; d = unit3(P[1] - P[0]); m = mesh.ball(P[0], (.24, .21, .19)[i], 8, 4)
    return m + mesh.rod(P[0], P[0] + d * .3, .11, n=5) + (mesh.rod(P[1] - d * .3, P[1], .11, n=5) + mesh.ball(P[1], (.24, .21, .19)[i + 1] * .8, 6, 4) if i < 2 else mesh.Mesh(np.zeros((0, 3)), np.zeros((0, 3), int), False))


def tuft():
    """Torn paper at the tip."""
    b = (TAIL[3] + TAIL[4]) / 2 + A(0, -.14, .0); return sum((blade(b - A(0, 0, .15), b + A(x, y, z), (1, .3, 0), .50, .10, .4) for x, y, z in ((.02, .30, 1.45), (.26, -.22, 1.10), (-.28, .02, 1.18), (.10, .70, .98))), None)
