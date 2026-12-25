"""The Brass Rider: a pressed-tin carousel horse and its rider, stamped as one toy.  The rider has no legs of his own (his boots are only embossed on the horse),
one seam and one red crest run from the horse's brow over his helmet to the tail, his face is an empty keyhole, and his lance is the carousel pole he tore out."""
from kit import *
from toylib import *
import mesh as M
from clips import make_clips

RED, BLUE, CREAM, BRASS = "#a83427", "#2d5a75", "#d6caa6", "#a87a38"

# ---------------------------------------------------------------- key places (Blender axes, studs)
POLL = A(0, 3.80, 9.85); TILT = 45; HS = 1.25                                              # horse's head: top of the skull, and how far the nose points down
HM = np.stack([A(1, 0, 0), A(0, np.cos(np.radians(TILT)), -np.sin(np.radians(TILT))), A(0, np.sin(np.radians(TILT)), np.cos(np.radians(TILT)))], 1)
hp = lambda x, y, z: POLL + HM @ A(x, y, z) * HS                                     # head space: y along the nose, z out of the forehead
SH, EL, WR = A(2.28, .05, 10.0), A(3.12, -.80, 8.30), A(3.20, .80, 7.35)       # shoulder, elbow, wrist (right)
GRIP = A(3.20, 1.36, 7.18); LANCE = unit(A(-.02, 1, .045)); Y0 = .10


def build_rig():
    r = quadruped(shoulder=7.0, stance="column", width=1, length=1, tail=True)
    r.move("Root", (0, .55, 5.2)).move("Spine", (0, -.55, 5.2))
    for s, n in ((-1, "Left"), (1, "Right")):
        for q, p in (("FrontUpper", (1.42, 1.62, 4.55)), ("FrontLower", (1.46, 1.86, 2.55)), ("FrontPaw", (1.46, 1.66, .98)), ("HindUpper", (1.45, -2.35, 4.75)), ("HindLower", (1.52, -3.10, 2.62)), ("HindPaw", (1.52, -2.72, 1.0))): r.move(n + q, (s * p[0], p[1], p[2]))
        for e in ("Front", "Hind"): r.j[n + e + "Upper"]["r"], r.j[n + e + "Lower"]["r"], r.j[n + e + "Paw"]["r"] = .40, .34, .30; r.limit(n + e + "Upper", x=(-130, 130)).limit(n + e + "Lower", x=(-150, 150))
    for l in r.legs: l["toe"] = .62
    r.move("Neck", (0, 1.95, 6.45)).move("Head", hp(0, .10, -.35)).move("Jaw", hp(0, .78, -.62)); r.j["Neck"]["r"], r.j["Head"]["r"], r.j["Jaw"]["r"] = .80, .50, .32
    r.move("Tail", (0, -3.45, 6.1)); r.j["Tail"]["r"] = .24; r.j["Tail"]["dangle"] = dict(stiff=1.1, damp=.3, hang=.15, max=24); r.limit("Tail", x=(-85, 40))
    r.add("RiderWaist", "Root", (0, Y0, 6.92), part="RiderTorso", limits=dict(x=(-60, 45), y=(-50, 50), z=(-30, 30)), r=.72)
    r.add("RiderHead", "RiderWaist", (0, Y0 + .12, 10.62), limits=dict(x=(-45, 40), y=(-80, 80), z=(-35, 35)), r=.40)
    r.heads.append(dict(neck=None, head="RiderHead", jaw=None, lag=0.0, side=1))
    for s, n in ((-1, "Left"), (1, "Right")):
        m = A(s, 1, 1); wide = dict(x=(-120, 200), y=(-110, 110), z=(-140, 140))
        r.add(n + "UpperArm", "RiderWaist", SH * m, limits=wide, r=.46).add(n + "LowerArm", n + "UpperArm", EL * m, limits=dict(x=(-95, 95), y=(-95, 95), z=(-95, 95)), r=.36).add(n + "Hand", n + "LowerArm", WR * m, limits=dict(x=(-90, 90), y=(-90, 90), z=(-90, 90)), r=.27)
        r.arms.append(dict(side=s, sh=n + "UpperArm", el=n + "LowerArm", wr=n + "Hand", hand=n + "Hand", lag=0.0, gain=1.0, splay=0.0))
    r.size.update(chest_y=1.6, hip_y=-2.3, head=.9); return r


# ---------------------------------------------------------------- paints
def paints():
    st = style("toybox", k=1.45, pal=dict(red=RED, blue=BLUE, cream=CREAM, brass=BRASS, hot="#b4fbef", mid="#2fe0cd", cool="#0a7a83"), look=Look(ao=.58, cav=.45, edge=.55, top=.16, cool=(.92, .98, 1.06), relief=.35))
    p = dict(cream=st("tin", 3, base=CREAM, chip=.52, fade=.15), red=st("tin", 5, base=RED, chip=.42, fade=.25), blue=st("tin", 7, base=BLUE, chip=.42, fade=.2), brass=st("verdigris", 4, base=BRASS, amount=.24, green="#4c7f70", dark="#33240f", shine="#e6c785"),
             iron=st("metal", 6, base="#4b4a4c", rusty=.45, shine="#b9b6ae"), dark=st("plain", 1, base="#15171a"), glow=st("glow", 2, freq=1.1), eye=st("glow", 2, hot="#c4fbf1", mid="#46ead7", cool="#14a5a2", freq=.8), bone=st("tin", 9, base="#e4dcc3", chip=.25, fade=.1))
    return st, p


def seam(base, tabs=.62, w=.045, along=None, phase=0.0):
    """The long seam where the two tin halves meet, held by bent tabs."""
    def fn(P, N, c, col):
        x = np.abs(P[:, 0]); s = along(P) if along else P[:, 1]; t = (s / tabs + phase) % 1; box_ = np.maximum(x - .15, np.abs(t - .5) * tabs - .11)
        col = mix(col, H("#8c8a80") * (.85 + .3 * noise(P, 5, 3))[:, None], step(.012, -.012, box_)); col = line(col, box_, .022, amt=.8); return line(col, x, w * .8, lite="#efe6cc")
    return over(base, fn)


# ---------------------------------------------------------------- the horse
def horse(cr, p):
    # front half of the barrel, slid over the rear half
    front = rings([(-.72, 0, 5.22, 1.52, 1.52), (-.62, 0, 5.22, 1.60, 1.60), (.4, 0, 5.22, 1.64, 1.68), (1.5, 0, 5.28, 1.60, 1.78), (2.25, 0, 5.30, 1.38, 1.62), (2.72, 0, 5.22, 1.08, 1.22)], 20, 2.2, "y")
    body = bands(seam(p["cream"]), p["brass"], lambda P: P[:, 1], [(-.75, -.36)])
    cr.add("Chest", front, body, ball=False)
    rump = rings([(-.05, 0, 5.22, 1.36, 1.36), (-1.0, 0, 5.24, 1.44, 1.46), (-2.2, 0, 5.32, 1.62, 1.64), (-3.05, 0, 5.38, 1.42, 1.46), (-3.6, 0, 5.46, .92, 1.0), (-3.82, 0, 5.52, .42, .5)], 20, 2.2, "y")
    cr.add("Hips", rump, bands(seam(p["cream"], phase=.3), p["brass"], lambda P: P[:, 1], [(-2.98, -2.80)]), ball=False)
    cr.add("Glow_Barrel", rings([(-1.02, 0, 5.22, 1.49, 1.49), (-.66, 0, 5.22, 1.49, 1.49)], 20, 2.2, "y"), p["glow"], on="Chest")

    # saddle cloth: a scalloped sheet over the back, blue with a red and brass border
    def cloth_():
        G = []
        for i, a in enumerate(np.linspace(-1, 1, 13)):
            t = np.radians(118 * a); row = []
            for y in (-.98, .1, 1.12): k = 1.0 + (.05 * np.cos(i * np.pi) if abs(a) > .99 else 0); row.append((1.74 * np.sin(t) * k, y - .28 * abs(a) ** 2, 5.24 + 1.80 * np.cos(t)))
            G.append(row)
        return sheet(G, .10)
    edge = lambda P: np.minimum(np.minimum(P[:, 1] + .28 * (np.arctan2(np.abs(P[:, 0]), P[:, 2] - 5.24) / np.radians(118)) ** 2 + .98, 1.12 - P[:, 1] - .28 * (np.arctan2(np.abs(P[:, 0]), P[:, 2] - 5.24) / np.radians(118)) ** 2), (np.radians(118) - np.arctan2(np.abs(P[:, 0]), P[:, 2] - 5.24)) * 1.75)
    cr.add("Chest", cloth_(), bands(p["blue"], p["red"], edge, [(-.2, .13), (.22, .30)]), crease=50)

    # embossed legs of the rider: thigh, boot and stirrup, half sunk into the horse
    leg = skin([((1.05, -.45, 6.95), .32, .50), ((1.52, -.15, 6.35), .36, .54), ((1.84, .28, 5.55), .32, .46), ((1.84, .34, 5.22), .22, .34)], 10, 2.4, side=(1, .0, .6))
    boot = skin([((1.84, .30, 5.50), .35, .46), ((1.84, .18, 5.22), .30, .38), ((1.86, -.16, 4.35), .25, .30), ((1.86, -.30, 3.98), .23, .28), ((1.86, -.26, 3.68), .23, .32)], 10, 2.6, side=(1, 0, 0)) + rings([(-.58, 1.86, 3.70, .21, .18), (.10, 1.88, 3.68, .23, .19), (.46, 1.88, 3.64, .15, .11)], 8, 2.6, "y")
    stirrup = M.sweep([(1.88, -.08, 4.34), (1.98, -.40, 3.84), (1.98, -.36, 3.42), (1.98, .14, 3.42), (1.98, .16, 3.84)], .06, 4, True, ref=(1, 0, 0))
    for m, q in ((leg, p["cream"]), (boot, cr.style("tin", 8, base="#262a33", chip=.40, fade=.1)), (stirrup, p["brass"])): cr.add("Chest", m + m.flip(), q)
    cr.add("Chest", M.rivet((1.86 + .18, .28, 5.44), (1, 0, 0), .10, 6) + M.rivet((1.86 + .18, .28, 5.44), (1, 0, 0), .10, 6).flip(), p["brass"])

    # the horse's back climbs up into the rider: cream tin, torn open round a glowing gap
    neckline = rings([(5.9, 0, .20, 1.50, 1.95), (6.45, 0, .16, 1.46, 1.62), (6.95, 0, Y0, 1.30, 1.24), (7.30, 0, Y0, 1.22, 1.10), (7.36, 0, Y0, 1.12, 1.0), (7.14, 0, Y0, 1.02, .92)], 16, 2.3)
    cr.add("Chest", neckline, bands(seam(p["cream"]), p["brass"], lambda P: P[:, 2], [(7.12, 8)]), ball=False)
    plates(cr, "Hips", [((0, y, z), (0, 1, f), (0, .1, 1), k) for y, z, f, k in ((-1.35, 6.62, .1, .95), (-2.25, 6.88, .0, 1.05), (-3.05, 6.72, -.35, .85))], p)

    # breast: ring with the mainspring behind a breakable rosette
    c = A(0, 2.66, 5.0); ax = A(0, 1, -.10)
    cr.add("Chest", M.lathe(c, c + unit(ax) * .34, [(0, 1.12), (.55, 1.14), (1, 1.0), (.95, .80), (.35, .76)], 16), p["brass"])
    R = frame(ax, (0, 0, 1)); cc = c + unit(ax) * .16
    spiral = [cc + R @ A((.10 + .56 * t) * np.cos(2 * np.pi * 2.4 * t), (.10 + .56 * t) * np.sin(2 * np.pi * 2.4 * t), .05) for t in np.linspace(0, 1, 22)]
    cr.add("Weak_Mainspring", M.sweep(spiral, .085, 4, ref=ax, flat=1.0) + M.rod(cc, cc + unit(ax) * .20, .15, n=8, ch=.03), p["eye"], on="Chest", note="the mainspring in the horse's breast, behind the rosette; the stagger clip lifts it into view")
    cr.add("Chest", M.rod(cc - unit(ax) * .20, cc - unit(ax) * .02, .78, n=16), p["dark"], ball=False)
    f = c + unit(ax) * .34; petals = M.plate(M.star(8, 1.20, .84), .16, ch=.05).at(f + unit(ax) * .05, np.stack([A(1, 0, 0), unit(ax), np.cross(A(1, 0, 0), unit(ax))], 1))
    cr.add("Armor_Rosette", petals, p["brass"], on="Chest"); cr.add("Armor_Rosette", disc(f + unit(ax) * .10, ax, .74, .14, 16, .05), p["red"]); cr.add("Armor_Rosette", disc(f + unit(ax) * .20, ax, .46, .14, 12, .05, .14), p["brass"])

    # harness strap round the breast and rump, studs
    for s in (1, -1): cr.add("Chest", sum((M.rivet((s * x, y, z), (s * .8, .45, .1), .085, 5) for x, y, z in ((1.60, 1.55, 6.02), (1.52, 2.0, 5.85), (1.36, 2.35, 5.65))), None), p["brass"])

    # where the pole used to go through the belly: a wide riveted flange with the pole sheared off flush in the middle.  It stays within .15 studs of the belly
    q = A(0, .12, 3.95); cr.add("Chest", M.lathe(q, q * A(1, 1, 0) + A(0, 0, 3.47), [(0, .68), (.84, .68), (1, .60)], 14), p["brass"]); cr.add("Chest", M.rod(q, q * A(1, 1, 0) + A(0, 0, 3.445), .30, n=6), p["iron"])
    cr.add("Chest", sum((M.rivet((q[0] + .47 * np.cos(t), q[1] + .47 * np.sin(t), 3.47), (0, 0, -1), .075, 5) for t in np.radians((45, 135, 225, 315))), None), p["iron"])


def plates(cr, part, spots, p, first=0):
    """The crest: swept tin locks, alternately leaning left and right.  spots: (place, forward direction, outward direction, size)."""
    lock = [(-.36, -.30), (.42, -.30), (.46, .22), (.22, .62), (-.18, .92), (-.66, 1.12), (-.50, .72), (-.46, .30)]
    for i, (c, t, n, k) in enumerate(spots):
        t = unit(np.asarray(t, float)); n = np.asarray(n, float); n = unit(n - t * (n @ t)); y = np.cross(n, t); R = np.stack([t, y, n], 1) @ rot(0, 0, 0); lean = rot(0, 0, 0)
        a = np.radians(9 * (-1) ** (i + first)); Q = np.stack([t, y * np.cos(a) + n * np.sin(a), n * np.cos(a) - y * np.sin(a)], 1); m = M.plate(lock, .17 / k).at(c, Q, k)
        inv = lambda P, c=c, Q=Q, k=k: (P - np.asarray(c, F)) @ Q.astype(F) / k
        cr.add(part, m, bands(p["red"], p["cream"], lambda P, inv=inv: (lambda q: q[:, 2] + .55 * q[:, 0])(inv(P)), [(.50, 2.0)]), crease=30)


def torn_panel(cr, p, f):
    """Right side of the neck: the tin has burst open; a gear turns in the teal light behind it and a spring hangs out."""
    c = snap(f, (2.0, 2.85, 8.35)).astype(float); n = normal(f, c).astype(float); a = unit(A(0, .55, 1) - n * (A(0, .55, 1) @ n)); b = np.cross(n, a); pt = lambda u, w, h: np.array(snap(f, c + a * u + b * w), float) + n * h
    rag = [(1.0, 0), (.66, 30), (.92, 62), (.60, 95), (.88, 128), (.62, 160), (.98, 195), (.66, 230), (.90, 262), (.64, 295), (.86, 330)]; ring_ = [(1.0 * r * np.cos(np.radians(t)), .72 * r * np.sin(np.radians(t))) for r, t in rag]
    V = [pt(0, 0, .05)] + [pt(u, w, .045) for u, w in ring_] + [pt(0, 0, -.12)] + [pt(u, w, -.12) for u, w in ring_]; m = len(ring_); T = []
    for i in range(m): j = (i + 1) % m; T += [(0, 1 + i, 1 + j), (m + 1, m + 2 + j, m + 2 + i), (1 + i, m + 2 + i, m + 2 + j), (1 + i, m + 2 + j, 1 + j)]
    th = np.radians([t for _, t in rag] + [360]); rr = np.array([.98 * q[0] for q in rag] + [.98 * rag[0][0]])
    def rim_(P, N, cc, col):
        q = P - c.astype(F); u, w = q @ a.astype(F), (q @ b.astype(F)) / .72; an = np.arctan2(w, u) % (2 * np.pi); d = np.where(q @ n.astype(F) > -.5, np.hypot(u, w) - np.interp(an, th, rr), 9); return mix(mix(col, H("#a9a79d"), step(.30, .24, d)), H("#101516"), step(.17, .10, d))
    g0 = cr.pieces["Neck"].groups[0]; g0.layers[0] = (None, over(g0.layers[0][1], rim_))
    cr.add("Glow_NeckWound", M.Mesh(V, T), p["glow"], on="Neck")
    for i in (3, 5, 7, 9):                                                      # tin petals bent outwards
        u, w = ring_[i]; k = 1 / np.hypot(u, w); l, r_ = ring_[i - 1], ring_[(i + 1) % m]; e = lambda q, s: pt(q[0] * s, q[1] * s, -.02); tip = pt(u * .82, w * .82, .50)
        P0, P1, P2 = e(l, 1.18), e(r_, 1.18), e((u, w), 1.28); mid1, mid2 = (P0 + P2) / 2 + n * .30, (P1 + P2) / 2 + n * .30; cr.add("Neck", M.loft([[P0, P2 + n * .02, P1, (P0 + P1) / 2 + n * .07], [mid1 * .5 + mid2 * .5 + (mid1 - mid2) * .8, P2 * .4 + (mid1 + mid2) * .3 + n * .1, mid1 * .5 + mid2 * .5 - (mid1 - mid2) * .8, (mid1 + mid2) / 2 + n * .07], [tip]]), p["cream"], crease=30)
    e_ = pt(-.28, -.10, .05); d_ = unit(n * 1.0 - a * .55 - b * .25); cr.add("Neck", M.spring(e_ - n * .15, e_ + d_ * 1.05, .23, .062, 3.3, 7, 4), p["iron"], crease=50)
    R = np.stack([a, n, b], 1); R = R if np.linalg.det(R) > 0 else np.stack([b, n, a], 1); cr.add("Neck", M.plate(M.gear(7, .36, .25), .10).at(pt(.42, .10, .10), R), p["brass"], crease=30)


def stare(face):
    """Teal glass eye with the flat bar of a horse's pupil."""
    def paint(P, N, c):
        q = face(P) - np.stack([np.sign(P[:, 0]) * .58, P[:, 0] * 0 + 1.12, P[:, 0] * 0 + .19], 1).astype(F); n = q / .30; ax = unit(np.stack([np.sign(P[:, 0]) * .62, P[:, 0] * 0 + .42, P[:, 0] * 0 + .55], 1)); d = n - (n * ax).sum(1)[:, None] * ax; r_ = length(d)
        w = unit(np.array([0, .8, -.6], F)); across = np.abs(d @ w); along_ = np.sqrt(np.maximum(r_ ** 2 - across ** 2, 0)); col = mix(fillcol(P, "#a8f7ec"), H("#22c9b8"), step(.30, .62, r_)); col = mix(col, H("#0a5f63"), step(.72, .95, r_)); return mix(col, H("#04191b"), step(.05, -.02, np.maximum(across - .17, along_ - .50)))
    paint.lit = 1.0; return paint


def neck_head(cr, p):
    sp = [(0, 1.15, 5.55), (0, 2.02, 6.75), (0, 2.78, 7.95), (0, 3.30, 9.0), (0, 3.62, 9.62)]; w = [1.22, 1.06, .88, .74, .62]; h = [1.45, 1.34, 1.14, .94, .74]; path = spline(sp, 2); t = np.linspace(0, 1, len(path)); W = np.interp(t, np.linspace(0, 1, 5), w); D = np.interp(t, np.linspace(0, 1, 5), h); rows = []
    for i, c in enumerate(path):                                                # telescoping tin bands: each ring sits a little proud of the next
        rows.append((c, W[i], D[i], 2.3))
        if i in (2, 4, 6): d = unit(path[i + 1] - path[i]); rows[-1] = (c - d * .03, W[i] + .05, D[i] + .05, 2.3); rows.append((c + d * .03, W[i] - .03, D[i] - .03, 2.3))
    cr.add("Neck", skin(rows, 14), seam(p["cream"], along=lambda P: P[:, 2]), ball=False)
    cr.add("Neck", M.ball(cr.rig.at("Head"), .60, 10, 5), p["brass"])
    S = []; 
    for i, u in enumerate(np.linspace(.24, .96, 6)):
        k = u * (len(path) - 1); j = min(int(k), len(path) - 2); c = path[j] + (path[j + 1] - path[j]) * (k - j); d = unit(path[j + 1] - path[j]); n = np.cross(A(1, 0, 0), d); S.append((c + n * (np.interp(u, t, D) - .02), d, n, 1.42 - .12 * u))
    plates(cr, "Neck", S, p)

    torn_panel(cr, p, cr.pieces["Neck"].groups[0].mesh)

    # head: a long wedge of pressed tin, in its own space (y along the nose); h_ sizes are multiplied by HS
    k = HS; HB = lambda part, m, q, **kw: cr.add(part, m, q, **kw)
    cr.add("Head", M.ball(cr.rig.at("Head"), .52, 8, 5), p["brass"]); top = [hp(0, y, z) for y, z in ((-.30, -.22), (.10, -.10), (.75, -.02), (1.45, -.08), (2.10, -.15), (2.62, -.16), (2.86, -.20))]
    up = skin([(top[0], .34 * k, .30 * k), (top[1], .60 * k, .56 * k), (top[2], .74 * k, .60 * k), (top[3], .54 * k, .46 * k), (top[4], .44 * k, .36 * k), (top[5], .52 * k, .36 * k), (top[6], .36 * k, .24 * k)], 14, 2.8)
    face = lambda P: (P - POLL.astype(F)) @ HM.astype(F) / F(HS)
    def nose(P, N, c, col):
        q = face(P); col = mix(col, H("#b5604c"), step(.30, .10, np.hypot((q[:, 1] - 1.42) * .8, (q[:, 2] + .26))) * .6)            # faded rouge on the cheek
        d = np.abs(q[:, 1] - 1.90); col = mix(col, H(BLUE), step(.13, .11, d)); return line(col, d - .12, .02)
    cr.add("Head", up, over(seam(p["cream"], along=lambda P: face(P)[:, 1], tabs=.5), nose), crease=42, uv=1.3)
    for s in (1, -1):
        cr.add("Head", disc(hp(s * .56, .62, -.42), HM @ A(s, 0, 0), .56 * k, .20 * k, 12, .07, .10 * k), p["brass"])                       # cheek plate over the jaw hinge
        cr.add("Head", M.ring(hp(s * .60, 1.12, .20), .32 * k, .085 * k, HM @ A(s, .45, .55), 10, 4), p["brass"])                          # eye ring
        cr.add("Head", sheet([[hp(s * x, y, z) for x, y, z in ((.16, 1.46, .36), (.50, .92, .50), (.74, .34, .34))], [hp(s * x, y, z) for x, y, z in ((.30, 1.56, .62), (.78, 1.02, .82), (1.16, .30, .66))]], .17), bands(p["red"], p["brass"], lambda P, s=s: face(P)[:, 2] + .25 * np.abs(face(P)[:, 0]), [(.80, 2)]))      # angry brow
        cr.add("Head", M.ring(hp(s * .40, 2.62, .06), .17 * k, .07 * k, HM @ A(s, .35, .45), 8, 3), p["red"])                              # nostril
        ear = [(-.20, 0), (.20, 0), (.25, .36), (.02, .95), (-.23, .40)]; R = np.stack([HM @ unit(A(s * .25, 1, .2)), HM @ unit(A(s, -.25, 0)), HM @ unit(A(s * .30, -.72, .70))], 1); u_, _, w_ = np.linalg.svd(R); w_[2] *= np.sign(np.linalg.det(u_ @ w_)); cr.add("Head", M.plate(ear, .20, ch=.06).at(hp(s * .38, .02, .34), u_ @ w_, k), bands(p["cream"], p["red"], lambda P: .17 - np.abs(face(P)[:, 1] + .35 * (face(P)[:, 2] - .4)), [(.05, 1)]), crease=30)
    cr.add("Glow_HorseEyes", M.ball(hp(.58, 1.12, .19), .30 * k, 10, 5) + M.ball(hp(-.58, 1.12, .19), .30 * k, 10, 5), stare(face), on="Head")
    slab = lambda c, w, d, h, R: M.box(c, (w * k, d * k, h * k), 0, R @ rot(180, 0, 0), .80)                                                   # flat, worn horse's teeth
    cr.add("Head", sum((slab(hp(s * x, y, -.30 - h_ / 2), w, d, h_, HM) for s in (1, -1) for x, y, w, d, h_ in ((.125, 2.74, .22, .16, .50), (.36, 2.62, .20, .18, .46), (.43, 2.32, .13, .24, .38), (.43, 2.02, .13, .24, .32))), None), p["bone"], crease=30)
    cr.add("Head", M.rod(hp(-.80, 1.62, -.62), hp(.80, 1.62, -.62), .085, n=6), p["iron"]); cr.add("Head", M.ring(hp(.76, 1.62, -.66), .30, .075, HM @ A(1, 0, 0), 8, 3) + M.ring(hp(-.76, 1.62, -.66), .30, .075, HM @ A(1, 0, 0), 8, 3), p["brass"])
    F_ = [(hp(0, y, z), HM @ A(0, 1, -.1), HM @ A(0, .15, 1), q) for y, z, q in ((.70, .52, .62), (.10, .36, .86))]; plates(cr, "Head", F_, p, 1)

    # lower jaw, hanging open
    J = cr.rig.at("Jaw"); a = np.radians(20); jm = HM @ np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]]); jp = lambda x, y, z: J + jm @ A(x, y, z) * k
    cr.add("Jaw", skin([(jp(0, -.26, -.10), .36 * k, .24 * k), (jp(0, .10, -.12), .52 * k, .34 * k), (jp(0, .80, -.14), .40 * k, .24 * k), (jp(0, 1.40, -.12), .38 * k, .19 * k), (jp(0, 1.78, -.08), .38 * k, .20 * k), (jp(0, 1.96, -.06), .24 * k, .12 * k)], 12, 3), over(p["cream"], lambda P, N, c, col: mix(col, H("#5d2320"), step(.35, .75, N @ jm[:, 2].astype(F)) * .9)))
    up_ = lambda c, w, d, h: M.box(c, (w * k, d * k, h * k), 0, jm, .80)
    cr.add("Jaw", sum((up_(jp(s * x, y, .02 + h_ / 2), w, d, h_) for s in (1, -1) for x, y, w, d, h_ in ((.12, 1.84, .21, .15, .36), (.33, 1.70, .18, .17, .33), (.34, 1.38, .12, .24, .28))), None), p["bone"], crease=30)


def legs(cr, p):
    for e in ("Front", "Hind"):
        h, k, a = (cr.rig.at("Right" + e + q) for q in ("Upper", "Lower", "Paw")); big = e == "Hind"; out = A(1, 0, 0)
        cr.pair("*" + e + "Upper", disc(h - out * .34, out, 1.16 if big else 1.0, .70, 16, .10, .12), bands(p["cream"], p["brass"], lambda P, h=h, r=(1.16 if big else 1.0): r - np.hypot(P[:, 1] - h[1], P[:, 2] - h[2]), [(-.2, .10)]))
        cr.pair("*" + e + "Upper", M.rivet(h + out * .42, out, .22, 8), p["brass"])
        d = unit(k - h); cr.pair("*" + e + "Upper", skin([(h + d * .15 + out * .08, .36, .92 if big else .78), (h + d * .9 + out * .10, .48, .74 if big else .64), (k - d * .42, .42, .46), (k + d * .24, .33, .35)], 10, 2.4), bands(p["cream"], p["red"], lambda P, k=k, d=d: (P - k.astype(F)) @ -d.astype(F), [(.42, .66)]))
        cr.pair("*" + e + "Lower", M.rod(k - out * .50, k + out * .50, .45, n=10, ch=.07), p["brass"])                                      # knee pin
        d2 = unit(a - k); cr.pair("*" + e + "Lower", skin([(k + d2 * .02, .36, .40), (k + d2 * .45, .36, .39), (k + d2 * 1.0, .31, .33), (a - d2 * .16, .35, .38), (a + d2 * .20, .33, .35)], 10, 2.4), bands(p["cream"], p["blue"], lambda P, k=k, d2=d2: (P - k.astype(F)) @ d2.astype(F), [(.52, .74), (.86, 1.08)]))
        # hoof: brass bell on a collar of fetlock plates
        c = A(a[0], a[1] + .10, 0); cr.pair("*" + e + "Paw", rings([(0, c[0], c[1] + .08, .72, .86), (.12, c[0], c[1] + .08, .74, .88), (.66, c[0], c[1] - .02, .53, .60), (.74, c[0], c[1] - .04, .46, .50), (1.04, a[0], a[1], .37, .39), (1.22, a[0], a[1], .28, .28)], 14, 2.5), bands(p["cream"], p["brass"], lambda P: .68 - P[:, 2], [(0, 2)]))
        cr.pair("*" + e + "Paw", M.ball(a, .42, 8, 5), p["brass"])
        fl = M.plate([(-.24, .30), (.24, .30), (.34, -.05), (.12, -.34), (0, -.20), (-.12, -.34), (-.34, -.05)], .14)
        cr.pair("*" + e + "Paw", sum((fl.at(A(a[0], a[1], .92) + rot(0, 0, w).astype(float) @ A(0, .50, 0), rot(0, 0, w) @ rot(24, 0, 0), 1.3) for w in (90, 180, 270)), None), p["red"])


def tail(cr, p):
    T = cr.rig.at("Tail"); cr.add("Tail", M.ball(T, .32, 8, 5) + M.rod(T, T + A(0, -.62, .42), .25, .32, n=8), p["brass"], ball=False)
    b = T + A(0, -.50, .34)
    for i, (x, pts, w) in enumerate(((0, ((0, 0, 0), (0, -.75, .55), (0, -1.55, .30), (0, -1.95, -.75), (0, -1.75, -1.95), (0, -2.35, -2.95)), .40), (.24, ((.05, .1, -.1), (.24, -.55, .25), (.34, -1.10, -.05), (.40, -1.35, -1.0), (.36, -1.15, -1.95), (.50, -1.65, -2.60)), .30), (-.24, ((-.05, .1, -.1), (-.24, -.55, .25), (-.34, -1.10, -.05), (-.38, -1.30, -.9), (-.30, -1.05, -1.65), (-.46, -1.45, -2.25)), .30))):
        q = [b + A(*u) * 1.22 for u in pts]; w = w * 1.25; s_ = spline(q, 2); m = len(s_); rs = w * np.interp(np.linspace(0, 1, m), (0, .15, .6, .9, 1), (.55, .9, 1, .62, .06)); cr.add("Tail", M.sweep(list(s_), rs, sec=[(1, 0), (.55, .55), (-.55, .55), (-1, 0), (-.55, -.55), (.55, -.55)], ref=(0, .3, 1), flat=.75), p["red"] if i == 0 else p["cream"], crease=35)


# ---------------------------------------------------------------- the rider
def rider(cr, p):
    y0 = Y0
    torso = rings([(7.62, 0, y0, 1.02, .92), (7.72, 0, y0, 1.18, 1.05), (8.02, 0, y0, 1.22, 1.08), (8.05, 0, y0, 1.14, 1.0), (8.12, 0, y0, 1.24, 1.10), (8.42, 0, y0 + .02, 1.36, 1.17), (8.46, 0, y0 + .02, 1.26, 1.08), (8.60, 0, y0 + .03, 1.48, 1.20), (9.50, 0, y0 + .05, 1.90, 1.36), (10.05, 0, y0 + .02, 1.80, 1.22), (10.42, 0, y0, 1.22, .90), (10.58, 0, y0, .74, .66), (10.86, 0, y0, .62, .58)], 16, 2.5)
    keel = lambda P: P[:, 2] - 8.86 - .45 * np.abs(P[:, 0])
    cuirass = seam(bands(bands(p["brass"], p["cream"], lambda P: P[:, 2], [(6, 8.035), (8.08, 8.44)]), p["red"], lambda P: P[:, 2], [(7.68, 7.80), (8.10, 8.20)]), along=lambda P: P[:, 2], tabs=.58, phase=.2)
    sash = lambda P: ((P[:, 2] - 9.22) - .50 * (P[:, 0] - .20)) * .894
    cuirass = blend(cuirass, bands(p["red"], p["brass"], lambda P: np.abs(sash(P)), [(.17, .25)]), lambda P, N, c: step(.27, .25, np.abs(sash(P))) * (P[:, 1] > y0) * (P[:, 2] > 8.5))
    cr.add("RiderTorso", torso, over(cuirass, lambda P, N, c, col: line(line(col, np.where(P[:, 2] > 8.5, keel(P), 9), .035, lite="#f3d995"), np.where(P[:, 2] > 8.5, keel(P) - .85, 9), .035, lite="#f3d995")), ball=False)
    cr.add("RiderTorso", M.ball((0, y0, 7.36), .90, 12, 6), p["iron"]); cr.add("RiderTorso", M.rod((-2.62, SH[1], SH[2]), (2.62, SH[1], SH[2]), .36, n=8), p["iron"]); cr.add("Glow_Waist", rings([(7.18, 0, y0, .98, .88), (7.70, 0, y0, .98, .88)], 18, 2.3), p["glow"], on="RiderTorso")
    cr.add("RiderTorso", M.spring((0, y0, 7.16), (0, y0, 7.74), 1.03, .075, 2, 12, 4), p["brass"])
    # crossed bandolier with studs, back crest, shoulder roll
    cr.add("RiderTorso", disc((.20, y0 + 1.38, 9.22), (.1, 1, -.12), .42, .14, 10, .05, .12), p["brass"])
    cr.add("RiderTorso", M.ring((0, y0, 10.50), .80, .17, (0, 0, 1), 14, 4), p["blue"])
    plates(cr, "RiderTorso", [((0, y0 - b, z), (0, f, 1), (0, -1, g), k) for b, z, f, g, k in ((1.0, 10.02, .30, .25, 1.05), (1.26, 9.15, 0, .15, 1.12), (1.10, 8.25, -.15, .1, 1.0))], p)
    # riveted seam band down both sides of the chest
    cr.add("RiderTorso", sum((M.rivet((s * x, y0 + y, z), (s * .55, .9, 0), .085, 5) for s in (1, -1) for x, y, z in ((1.32, 1.02, 9.72), (1.36, .92, 9.15), (1.20, .84, 8.72))), None), p["brass"])

    # head: bell-shaped brass helmet with a keyhole where the face should be
    c = A(0, y0 + .10, 0); helm = rings([(10.62, 0, c[1] - .05, .55, .55), (10.84, 0, c[1] - .02, .92, .92), (10.98, 0, c[1], .97, .98), (11.10, 0, c[1], .90, .92), (11.75, 0, c[1], .97, 1.00), (12.35, 0, c[1] - .02, .90, .93), (12.80, 0, c[1] - .05, .62, .66), (12.98, 0, c[1] - .07, .28, .30)], 16, 2.15)
    cr.add("RiderHead", helm, seam(p["brass"], along=lambda P: P[:, 2], tabs=.5), ball=False)
    kh = [(.36 * np.cos(a), 11.98 + .36 * np.sin(a)) for a in np.radians(np.linspace(-62, 242, 13))]; kh = [(.33, 11.12)] + kh + [(-.33, 11.12)]
    fc = c[1] + .93; face = M.plate([(-.60, 10.98), (.60, 10.98), (.80, 11.45), (.78, 12.15), (.46, 12.58), (0, 12.70), (-.46, 12.58), (-.78, 12.15), (-.80, 11.45)], .26, (0, fc - .02, 0), ch=.07)
    hole = lambda P: poly2(P[:, [0, 2]], kh)
    cr.add("RiderHead", face, over(p["brass"], lambda P, N, c, col: mix(col, H("#0c1214"), step(.16, .02, hole(P)) * .92)), crease=30, uv=1.3)
    cr.add("RiderHead", poly_ring(kh, .075, fc + .13, 4), p["brass"], crease=30); cr.add("Glow_Keyhole", M.plate(kh, .16, (0, fc + .06, 0)), p["eye"], on="RiderHead")
    for s in (1, -1): cr.add("RiderHead", disc((s * .82, c[1] - .02, 11.62), (s, 0, 0), .42, .22, 10, .05, .12), p["blue"])
    crest = [(A(0, c[1] - .05 + .98 * np.cos(a) * .98, 11.92 + 1.06 * np.sin(a)), A(0, np.sin(a), -np.cos(a)), A(0, np.cos(a), np.sin(a)), k) for a, k in ((np.radians(66), .74), (np.radians(97), .92), (np.radians(130), .98), (np.radians(163), .92))]; plates(cr, "RiderHead", crest, p, 1)

    # arms: tin tubes on ball joints, flared gauntlets
    d1, d2 = unit(EL - SH), unit(WR - EL)
    cr.pair("*UpperArm", M.ball(SH, .56, 10, 5), p["brass"], ball=False); cr.pair("*UpperArm", skin([(SH + d1 * .25, .44, .44), (SH + d1 * .5, .46, .46), (EL - d1 * .45, .36, .36), (EL - d1 * .22, .38, .38)], 12, 2.2), bands(p["red"], p["cream"], lambda P: (P - SH.astype(F)) @ d1.astype(F), [(.95, 1.12), (1.24, 1.41)]))
    cr.pair("*UpperArm", M.ball(EL, .36, 8, 5), p["iron"])
    cr.pair("*LowerArm", M.rod(EL - A(.42, 0, 0), EL + A(.42, 0, 0), .37, n=12, ch=.07), p["brass"], ball=False); cr.pair("*LowerArm", skin([(EL + d2 * .10, .30, .30), (EL + d2 * .42, .34, .34), (EL + d2 * .60, .62, .62), (EL + d2 * .72, .60, .60), (WR - d2 * .20, .40, .40), (WR + d2 * .05, .34, .34)], 12, 2.3), bands(p["blue"], p["brass"], lambda P: (P - EL.astype(F)) @ d2.astype(F), [(.50, .78), (1.52, 1.72)]))
    cr.pair("*Hand", M.ball(WR, .33, 8, 5), p["iron"], ball=False); fist(cr, p)
    for s in (1, -1):                                                           # shoulder shells: three overlapping plates
        n = "Right" if s > 0 else "Left"
        for i, (r, z, o) in enumerate(((.98, .28, .0), (.90, -.02, .10), (.80, -.32, .16))):
            G = [[(s * (SH[0] - .28 + o + (r * np.sin(b)) * np.cos(a)), SH[1] + r * .95 * np.sin(a), SH[2] - .18 + z + r * .78 * np.cos(b)) for b in np.radians((8, 34, 60, 80) if i == 0 else (46, 66, 82))] for a in np.radians(np.linspace(-100, 100, 9))]
            cr.add("Armor_%sPauldron" % n, sheet(G, .11), bands(p["red"], p["brass"], lambda P, z0=float(np.array(G)[:, -1, 2].min()): P[:, 2] - z0, [(-.3, .15)]) if i != 1 else bands(p["cream"], p["brass"], lambda P, z0=float(np.array(G)[:, -1, 2].min()): P[:, 2] - z0, [(-.3, .13)]), on=n + "UpperArm", crease=40)
        cr.add("Armor_%sPauldron" % n, M.rivet((s * (SH[0] - .05), SH[1], SH[2] + .88), (s * .2, 0, 1), .20, 8), p["brass"])


def fist(cr, p):
    """Block-fingered tin hands closed round a bar through GRIP."""
    x, u = LANCE, unit(np.cross(A(1, 0, 0), LANCE)); s = np.cross(LANCE, u); R = np.stack([s, x, u], 1)
    B = lambda c, size, ch=.05: M.box((0, 0, 0), size, ch).at(GRIP + R @ A(*c), R)
    m = B((.02, -.10, .36), (.72, .74, .26)) + B((.40, -.05, .06), (.20, .70, .62))
    for i in range(4): m = m + B((.06, -.33 + .205 * i, -.38), (.72, .175, .24), 0) + B((-.36, -.33 + .205 * i, -.12), (.22, .175, .56), 0)
    cr.pair("*Hand", m, p["brass"], crease=30); cr.pair("*Hand", M.rod(WR, GRIP + u * .30 - x * .40, .27, .30, n=8), p["iron"])


def gear_up(cr, p):
    # lance: the torn-out pole, a striped cone from the carousel's roof, a brass spike
    a, b = GRIP - LANCE * 3.3, GRIP + LANCE * 5.6; lt = lambda P: (P - GRIP.astype(F)) @ LANCE.astype(F)
    cr.add("Weapon_PoleLance", twist(a, b, .235, pitch=2.0, per=7), p["brass"], on="RightHand", crease=34)
    cone = M.lathe(GRIP + LANCE * .62, GRIP + LANCE * 2.55, [(.10, .20), (0, .86), (.05, .95), (.11, .90), (.80, .34), (.92, .36), (1, .22)], 16)
    ang = lambda P: (lambda q: np.arctan2(q[:, 1], q[:, 0]))((P - GRIP.astype(F)) @ frame(LANCE)); cr.add("Weapon_PoleLance", cone, bands(blend(p["red"], p["cream"], lambda P, N, c: step(-.12, .12, np.sin(ang(P) * 8))), p["brass"], lt, [(.3, .86), (2.1, 3)]), crease=34)
    cr.add("Weapon_PoleLance", M.ball(b, .40, 10, 5) + M.lathe(b + LANCE * .25, b + LANCE * .55, [(0, .30), (.4, .46), (1, .40)], 10), p["brass"])
    cr.add("Weapon_PoleLance", M.lathe(b + LANCE * .45, b + LANCE * 2.1, [(0, .20), (.18, .40), (1, 0)], 4), p["iron"], crease=20)
    cr.add("Weapon_PoleLance", M.ball(a, .36, 8, 5), p["red"])

    # left arm: a cracked mirror from the middle of the carousel, used as a shield
    n = unit(A(-.90, .42, .06)); u = unit(np.cross(n, A(0, 0, 1))); w_ = np.cross(u, n); c = A(-3.20, .95, 7.35) + n * .62; R = np.stack([u, n, w_], 1) if np.linalg.det(np.stack([u, n, w_], 1)) > 0 else np.stack([-u, n, w_], 1)
    out = []
    for i in range(24):                                                         # cartouche: scalloped sides, pointed foot, crown at the top
        t = 2 * np.pi * i / 24; r = 1 + .055 * np.cos(8 * t); out.append((1.18 * r * np.cos(t) * (1 - .10 * np.sin(t)), 1.72 * r * np.sin(t) * (1.12 if np.sin(t) < 0 else 1)))
    q = lambda P: (P - c.astype(F)) @ R.astype(F); rr = lambda P: (lambda k: np.hypot(k[:, 0] / 1.18, k[:, 2] / 1.80))(q(P))
    cr.add("Armor_MirrorShield", M.plate(out, .24, c, R, ch=.07), bands(p["blue"], p["red"], rr, [(.70, .82)]), on="LeftHand", crease=30)
    inner = [(.78 * np.cos(t), 1.22 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
    def mirror(P, N, cc):
        k = q(P); g = fillcol(P, "#8fa9b0") * (.75 + .30 * step(-1, 1, k[:, 2] + .6 * k[:, 0]))[:, None]; s = np.sin((k[:, 0] * .8 + k[:, 2]) * 3.1); g = mix(g, H("#e8f2ee"), step(.72, .92, s) * .7); g = mix(g, H("#3d4d55"), step(.5, .72, fbm(P, 1.7, 5, 3)) * .6)
        x, z = k[:, 0] + .16, k[:, 2] - .30; an = np.arctan2(z, x) % (2 * np.pi); rad = np.hypot(x, z); rays = np.array([.15, .95, 1.9, 2.55, 3.5, 4.35, 5.2]); d = np.full(len(P), 9., F)
        for i, a_ in enumerate(rays):
            b_ = rays[(i + 1) % 7] + (2 * np.pi if i == 6 else 0); d = np.minimum(d, np.where(np.cos(an - a_) > 0, rad * np.abs(np.sin(an - a_)), 9)); m_ = (a_ + b_) / 2; inn = ((an - a_) % (2 * np.pi)) < b_ - a_
            for q_ in ((.30, .34, .27, .36, .30, .35, .28)[i], (.74, .62, .80, .66, .78, .60, .72)[i]): d = np.where(inn, np.minimum(d, np.abs(rad * np.cos(an - m_ - (.25 if i % 2 else -.2)) - q_)), d)
        return mix(mix(g, H("#0e3b40"), step(.075, .03, d)), H("#46f0dc"), step(.034, .015, d))
    cr.add("Armor_MirrorShield", M.plate(inner, .16, c + n * .10, R, ch=.03), mirror, crease=30, uv=1.25)
    cr.add("Armor_MirrorShield", M.sweep([c + n * .17 + R @ A(x * 1.06, 0, z * 1.04) for x, z in inner], .08, 4, True, ref=n), p["brass"])
    cr.add("Armor_MirrorShield", sum((M.rivet(c + n * .11 + R @ A(1.02 * np.cos(t), 0, 1.62 * np.sin(t)), n, .11, 5) for t in np.radians((0, 60, 120, 180, 240, 300))), None), p["brass"])
    cr.add("LeftHand", M.rod(GRIP * A(-1, 1, 1) + LANCE * A(-1, 1, 1) * .55, GRIP * A(-1, 1, 1) - LANCE * A(-1, 1, 1) * .55, .16, n=8) + M.rod(GRIP * A(-1, 1, 1), c, .20, n=8), p["iron"])


def make():
    rig = build_rig(); st, p = paints(); np.random.seed(1)
    cr = Creature("The Brass Rider", rig, st, kind="boss", asym="the pole lance is in its RIGHT hand, the mirror shield on its LEFT arm", clips=make_clips(rig), k=1.45, hero=dict(clip="trample", t=2.2, yaw=38, pitch=2, attack="lance", fill=.97))
    cr.scale = 2.2 * 13.5 / 12
    horse(cr, p); neck_head(cr, p); legs(cr, p); tail(cr, p); rider(cr, p); gear_up(cr, p); return cr
