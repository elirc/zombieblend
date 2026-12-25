"""The pile: a crooked bundle of rolled posters on two short legs, bent over like a breaking wave, with ten masks rammed on to it from every side."""
from relief import *
from paperform import torn_ring, curl_flap, blade, unit3
import faces

HIP, KNE, ANK = A(1.18, -.62, 2.75), A(1.62, .02, 1.78), A(1.66, -.62, .98)
ROOT, LOW, MID, HIGH, BEND, NECK, HEAD = A(0, -.60, 3.05), A(-.10, -1.30, 5.15), A(.45, -1.95, 6.90), A(-.30, -2.05, 8.60), A(.10, -1.15, 10.10), A(.20, .55, 10.95), A(.80, 2.50, 10.50)
SPOTS = [("Base", ROOT), ("Low", LOW), ("Mid", MID), ("High", HIGH), ("Bend", BEND), ("Reach", NECK), ("Head", HEAD)]

# mask: part it rides on, centre, yaw, pitch, roll, size
SEAT = dict(Weeper=("Base", (-.35, .32, 4.42), -15, 20, 12, 1.0), Gaoler=("Base", (.10, -2.00, 4.45), 191, 6, -10, 1.0), Harlequin=("Low", (2.45, -.90, 6.85), 50, 10, -26, 1.28), Sun=("Mid", (-2.75, -1.60, 7.45), -62, 10, 8, 1.18),
            Turncoat=("Mid", (.80, -.60, 8.35), 32, 12, 164, 1.12), Lady=("High", (-.10, -3.05, 9.25), 172, 24, 14, 1.15), Snoop=("High", (-1.35, -1.00, 10.05), -56, 16, -14, 1.10), Baby=("Bend", (-.55, .05, 11.75), -46, 24, 16, 1.05), Domino=("Reach", (1.15, 1.00, 11.70), 66, 24, 32, 1.10),
            Biter=("Head", (1.00, 3.70, 9.00), 10, -8, -12, 1.0))
SEAT["BiterJaw"] = ("Jaw",) + SEAT["Biter"][1:]


def seat(n): q = SEAT[n]; return A(*q[1]), pose(*q[2:5]), q[5]


def place(n, p):
    """A point of mask space in the world."""
    c, R_, s = seat(n); return c + R_ @ (A(*p) * s)


LAMP, LR = (-.10, -.25, 3.95), (1.42, 1.02, 1.25)
JAW = place("Biter", (0, -.15, -.95)); RATTLE = dict(Sun=("Mid", .62), Lady=("High", .75), Snoop=("High", .42), Domino=("Reach", .10), Harlequin=("Low", .95))      # loose masks: what they ride on, and how high on the forehead the peg sits


def peg(n):
    """-> on the bundle, joint, inside of the mask: every loose mask sits on a rolled poster."""
    on, z = RATTLE[n]; h = faces.M[n]["fn"](None, None)["h"]; y = float(h(np.zeros(1), np.array([z]))[0]); j = place(n, (0, y * .15, z)); i = [k for k, _ in SPOTS].index(on); a, b = SPOTS[i][1], SPOTS[min(i + 1, len(SPOTS) - 1)][1]; t = np.clip((j - a) @ (b - a) / ((b - a) @ (b - a)), .15, .85); return a + (b - a) * t, j, place(n, (0, y - .10, z))


def skeleton():
    g = Rig("biped", 11.0); W = dict(x=(-70, 70), y=(-60, 60), z=(-60, 60)); g.size = dict(height=11.0, legs=.25, hip_z=2.75, head=1.2)
    g.add("Root", None, ROOT, "Base", dict(x=(-120, 95), y=(-180, 180), z=(-100, 100)), r=.7); up = "Root"
    for n, p in SPOTS[1:6]: g.add(n, up, p, limits=W, r=.6 if n != "Reach" else .5); up = n
    g.add("Head", "Reach", HEAD, limits=dict(x=(-75, 75), y=(-70, 70), z=(-60, 60)), r=.45); g.add("Jaw", "Head", JAW, limits=dict(x=(-55, 14), y=(-8, 8), z=(-8, 8)), r=.1); g.heads.append(dict(neck=None, head="Head", jaw="Jaw", lag=0.0, side=1))
    for n, (on, _) in RATTLE.items(): g.add(n + "Mask", on, peg(n)[1], limits=dict(x=(-20, 20), y=(-20, 20), z=(-20, 20)), r=.12, dangle=dict(stiff=2.6, damp=.16, hang=0, max=11, clear=False))
    for s, n in ((-1, "Left"), (1, "Right")):
        m = A(s, 1, 1); add_leg_(g, n, HIP * m, KNE * m, ANK * m, 0.0 if s < 0 else .5)
    return g


def add_leg_(g, n, h, k, a, ph):
    import rig as rigs
    wide = dict(x=(-150, 150), y=(-80, 80), z=(-150, 150)); rigs.add_leg(g, n, "Root", h, k, a, (.45, .42, .34), 1.90, "Boot", "Thigh", "Shin", ph, limits=(wide, wide, wide), hinge=(1, 0, 0))


# ================================================================ the bundle he is built on
def tilt(f, seed, lo=.80, hi=.95, n=16):
    """Pares a rounded form down to flat faces."""
    r = np.random.default_rng(seed); D = r.normal(size=(n, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; return D, r.uniform(lo, hi, n)


def bundle(a, b, ra, rb, seed, over=.42):
    """Rolled posters crushed together: a faceted, twisted post from a to b that runs on a little past both ends."""
    a, b = A(*a), A(*b); d = unit3(b - a); r = np.random.default_rng(seed); n = 9; prof = [(-over, .55), (-over * .4, .94), (0, 1.0), (.33, .93), (.66, 1.04), (1, 1.0), (1.4, .92), (2, .55)]; M_ = frame(d).astype(float); L = np.linalg.norm(b - a); rows = []
    for i, (u, k) in enumerate(prof):
        t = -over + (L + 2 * over) * i / (len(prof) - 1); R_ = (ra + (rb - ra) * np.clip(t / L, 0, 1)) * k; rows.append([a + d * t + M_ @ A(np.cos(q), np.sin(q), 0) * R_ * r.uniform(.90, 1.06) for q in 2 * np.pi * (np.arange(n) + .33 * i) / n])
    return mesh.loft(rows)


def ruff(c, axis, r0, r1, n=17, amp=.26, t=.10, seed=0, squash=(1, 1), front=(0, 1, 0)):
    """A pleated paper collar."""
    M_ = frame(axis, front).astype(float); c = A(*c); r = np.random.default_rng(seed); rows = []
    for k, (rad, h) in enumerate(((r0, .35), ((r0 + r1) / 2, .8), (r1, 1.0))):
        row = []
        for i in range(2 * n): a = np.pi * i / n; q = rad * (1 + .05 * r.uniform(-1, 1) * (k == 2)); row.append(c + M_ @ A(np.cos(a) * q * squash[0], np.sin(a) * q * squash[1], amp * h * (1 if i % 2 else -1)))
        rows.append(row)
    z = M_[:, 2] * t / 2; L = [[p + z for p in rows[0]], [p + z for p in rows[1]], [p + z for p in rows[2]], [p - z for p in rows[2]], [p - z for p in rows[1]], [p - z for p in rows[0]]]; m = 2 * n; T = []
    for k in range(6):
        for i in range(m): p, q = k * m + i, k * m + (i + 1) % m; e, f = ((k + 1) % 6) * m + (i + 1) % m, ((k + 1) % 6) * m + i; T += [(p, q, e), (p, e, f)] if i % 2 else [(p, q, f), (q, e, f)]
    return mesh.Mesh([p for l in L for p in l], T)


def fan(c, R_, r0, r1, a0=-78, a1=62, n=8, amp=.13, t=.09):
    """A folding fan, opened: c the pivot, R_ which way it faces."""
    rows = []
    for rad in (r0, (r0 + r1) / 2, r1): rows.append([c + R_ @ A(np.sin(a) * rad, (amp if i % 2 else -amp) * (.3 + .7 * rad / r1), np.cos(a) * rad) for i, a in enumerate(np.radians(np.linspace(a0, a1, 2 * n + 1)))])
    return mesh.sheet(rows, t)


def lady_fan():
    """She has let the fan drop: it opens sideways and down from under her chin."""
    c, R_, s = seat("Lady"); return c + R_ @ A(.55, .16, -1.55), R_ @ rot(8, 0, 0).astype(float) @ rot(0, 118, 0).astype(float)


def rolls():
    """The wig of the top mask: posters rolled into scrolls, close together round the forehead and splayed out behind it, no two of one length."""
    c, R_, s = seat("Biter"); out = []; r = np.random.default_rng(4); LEN = (1.25, 1.75, 1.35, 2.15, 1.55, 2.35, 1.45, 1.95, 1.30)
    for i, a in enumerate(np.linspace(-108, 108, 9)):
        q = np.radians(a); rad = (.46, .54, .44, .56, .50, .58, .45, .55, .47)[i]; f = unit3(A(-np.sin(q) * .62, 1, -np.cos(q) * .40)); fr = A(np.sin(q) * 1.94, r.uniform(-.10, .22), .16 + np.cos(q) * 2.02); out.append((fr - f * LEN[i], fr, rad))
    for x, z, rad, L in ((-.55, 2.62, .42, 1.5), (.48, 2.74, .48, 1.9)): f = unit3(A(-x * .3, 1, -.45)); out.append((A(x, -.12, z) - f * L, A(x, -.12, z), rad))
    return [(c + R_ @ a, c + R_ @ b, rad) for a, b, rad in out]


def horns():
    """The three points of the harlequin's cap, each with a ball of crumpled paper."""
    c, R_, s = seat("Harlequin"); m = None; out = []
    for pts, rad in ((((-.95, -.25, 1.25), (-1.75, -.55, 2.05), (-2.45, -.60, 1.80), (-2.75, -.50, 1.05)), .46), (((0, -.25, 1.45), (.10, -.75, 2.45), (-.25, -1.35, 3.0), (-.75, -1.75, 2.75)), .52), (((.95, -.25, 1.25), (1.85, -.55, 1.85), (2.55, -.60, 1.45), (2.80, -.45, .65)), .46)): out.append(([c + R_ @ (A(*p) * s) for p in pts], rad))
    return out


# ================================================================ legs
def cutter(f, lo, hi, seed, n=20, k=.90):
    """Flat faces on a rounded limb: every plane shaves a little off."""
    r = np.random.default_rng(seed); P = []; mid = (A(*lo) + A(*hi)) / 2
    for i in range(n): d = unit3(r.normal(size=3) * [1, 1, .55]); P.append((v(*d), r.uniform(.0, .05)))
    return f


def thigh(P):
    d = capsule(P, HIP + A(-.10, .05, .15), KNE + A(-.02, -.05, .05), .86, .60); return smin(d, ellipsoid(P, (HIP + KNE) / 2 + A(.22, .22, .05), (.72, .72, .78)), .10)


def shin(P): return smin(capsule(P, KNE, ANK + A(0, .02, .02), .58, .46), ellipsoid(P, KNE * .55 + ANK * .45 + A(.04, -.26, .02), (.50, .46, .56)), .08)


SOLE = [(-.42, -1.18), (.38, -1.20), (.60, -.70), (.58, -.05), (.82, .75), (.74, 1.45), (.34, 1.98), (-.18, 2.02), (-.56, 1.48), (-.66, .75), (-.50, -.05), (-.58, -.72)]


def boot(P):
    """A tragic actor's boot: the foot itself, the thick platform is a mesh."""
    c = ANK; q = P - v(ANK[0], ANK[1], 0); d = smin(capsule(P, ANK + A(0, 0, .28), ANK + A(0, -.04, -.10), .52, .50), ellipsoid(P, ANK + A(.02, -.12, -.16), (.55, .62, .46)), .08); d = smin(d, capsule(P, ANK + A(.02, .35, -.14), ANK + A(.06, 1.42, -.26), .50, .44), .12)
    return smax(smin(d, capsule(P, ANK + A(.06, 1.45, -.24), ANK + A(.02, 2.05, .06), .34, .15), .10), v(0, 0, 1) @ np.zeros(3) + (.50 - P[:, 2]), .02)


def platform():
    """Layers of card glued into a sole, none of them quite in line."""
    m = None; r = np.random.default_rng(2); z = 0.0
    for i, h in enumerate((.17, .16, .15, .14)):
        d = r.uniform(-.045, .045, 2); p = [(x * (1.04 - .03 * i) + ANK[0] + d[0], y * (1.03 - .02 * i) + ANK[1] + d[1]) for x, y in SOLE]; g = mesh.loft([[A(x, y, z) for x, y in p], [A(x, y, z + h + .012) for x, y in p]]); m = g if m is None else m + g; z += h
    return m


# ================================================================ struts, throat, ties
def struts():
    """Rolled posters that wedge the two big masks apart."""
    P = [((-1.0, -1.2, 3.1), (-2.15, .15, 2.75)), ((1.0, -1.2, 3.1), (2.15, .15, 2.75)), ((-.7, -1.4, 5.0), (-1.75, .15, 5.25)), ((.7, -1.4, 5.0), (1.75, .20, 5.2)), ((-.9, -1.0, 3.0), (-1.45, -2.05, 2.9)), ((.9, -1.0, 3.0), (1.55, -2.15, 3.2))]
    return sum((mesh.rod(a, b, .17, .15, 6) for a, b in P), None)


FAN = lady_fan()
