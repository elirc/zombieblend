"""The Sleigh Engine: a fairground sleigh that somebody turned into a snow-clearing machine.  A tall curved plough blade of striped show boards, two huge curled runners driven by cranks,
a barred furnace burning violet, and a plume of smoke that froze solid while it was blowing back.  Nobody drives it.  No face, no legs."""
from kit import *
from icework import *
import moves

A3 = lambda *p: np.array(p, float)
RYZ = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])                                      # cut-outs drawn as (y, z) that stand along the machine
HIP, KNEE, ANK = (2.15, -1.7, 6.0), (2.72, -3.75, 5.35), (3.05, -2.7, 3.0)
BOOM, HINGE_ = (0, 3.5, 4.35), (0, 7.55, 1.75)
RX = 3.74                                                                                # middle of a runner


def skeleton():
    g = Rig("biped", 12.5)
    wide = dict(x=(-179, 179), y=(-60, 60), z=(-60, 60))
    g.add("Root", None, (0, -.6, 5.2), part="Chassis", limits=dict(x=(-40, 40), y=(-40, 40), z=(-40, 40)), r=1.2)
    g.add("Boom", "Root", BOOM, limits=dict(x=(-40, 82), y=(-34, 34), z=(-16, 16)), r=.7)
    g.add("Blade", "Boom", HINGE_, limits=dict(x=(-170, 60), y=(-20, 20), z=(-20, 20)), r=.7)
    g.add("Stack", "Root", (.15, 1.3, 8.35), limits=dict(x=(-60, 60), y=(-40, 40), z=(-60, 60)), r=.6)
    g.add("Sled", "Root", (0, -4.7, 4.35), limits=dict(x=(-24, 24), y=(-20, 20), z=(-16, 16)), r=.8)
    g.add("Flywheel", "Root", (-2.25, -4.35, 7.9), limits=dict(x=(-3600, 3600), y=(0, 0), z=(0, 0)), r=.3)
    for s, n in ((-1, "Left"), (1, "Right")):
        m = lambda p: (p[0] * s, p[1], p[2])
        add_leg(g, n, "Root", m(HIP), m(KNEE), m(ANK), r=(.55, .42, .42), toe=4.0, foot="Runner", up="Crank", low="Rod", phase=0 if s < 0 else .5, limits=(wide, wide, wide), hinge=(1, 0, 0))
    g.add("Lantern", "Sled", (1.55, -5.5, 9.0), limits=dict(x=(-70, 70), y=(-20, 20), z=(-70, 70)), r=.2, dangle=dict(stiff=1.1, damp=.3, hang=.85, max=50, clear=False))
    g.size.update(shoulder=12.5); return g


# ---------------------------------------------------------------- texture: less of it for the back of the blade, undersides and the inner faces of the runners
import geom
_project = geom.project


def _thrifty(V, T, ch):
    uv, boxes = _project(V, T, ch); cr = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); lo = V.min(0)
    for c in boxes:
        m = ch == c; n = cr[m].sum(0); n = n / max(np.linalg.norm(n), 1e-9); f = 1.0
        if lo[1] > 6.8 and n[1] < -.4: f = .74
        elif lo[0] > 2.5 and n[0] < -.6: f = .74
        elif n[2] < -.7: f = .6
        elif lo[1] < -10.3 and abs(n[0]) > .7 and n[0] * V[T[m]].mean((0, 1))[0] < 0: f = .55      # inside of the tub, behind the ice
        if f < 1: uv[m] *= F(f); boxes[c] = boxes[c] * f
    return uv, boxes


_charts = geom.charts


def _compact(V, T, limit=60.0):
    """Long bent strips (runner flanks, board edges) would lie in the texture like hoops, with nothing in the middle: cut them into pieces that pack closely."""
    ch, axes = _charts(V, T, 70.0); ch = ch.copy(); todo = list(np.unique(ch)); new = int(ch.max()) + 1
    while todo:
        c = todo.pop(); fs = np.nonzero(ch == c)[0]
        if len(fs) < 4: continue
        cr = np.cross(V[T[fs, 1]] - V[T[fs, 0]], V[T[fs, 2]] - V[T[fs, 0]]); ax = cr.sum(0); ax = ax / max(np.linalg.norm(ax), 1e-12); M = frame(ax).astype(float); p = V[T[fs]] @ M[:, :2]; best = None
        for d in range(0, 90, 10):
            a = np.radians(d); q = p @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); e = np.ptp(q.reshape(-1, 2), axis=0)
            if best is None or e.prod() < best[0].prod(): best = (e, q)
        e, q = best; fill = float((cr @ ax).sum() / 2 / max(e.prod(), 1e-9))
        if fill > .42 or e.prod() < 1.5: continue
        k = int(e[1] > e[0]); m = q.mean(1)[:, k]; far = m > (q[..., k].min() + q[..., k].max()) / 2
        if far.all() or not far.any(): continue
        ch[fs] = -1
        for part in (fs[far], fs[~far]):                                                 # each half may fall into loose strips: one patch for each
            used, t = np.unique(T[part], return_inverse=True); t = t.reshape(-1, 3); lab = geom.labels(t, len(used))[t[:, 0]]
            for l in np.unique(lab): ch[part[lab == l]] = new; todo.append(new); axes.append(None); new += 1
    return ch, axes


geom.charts, geom.project = _compact, _thrifty


# ---------------------------------------------------------------- helpers
def side(pts, thick, x, ch=0.0): return mesh.plate(pts, thick, ch=ch).at((x, 0, 0), RYZ)


def band(path, x, wx, inn, out, bevel=0.0):
    """A bar bent in the (y, z) plane.  path: [(y, z)].  inn, out: how thick it is on the left and on the right of the path (number, or one per point)."""
    P = np.array(path, float); m = len(P); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); N = np.stack([-d[:, 1], d[:, 0]], 1); inn, out = np.ones(m) * inn, np.ones(m) * out; R = []
    for i in range(m):
        a, b = P[i] + N[i] * inn[i], P[i] - N[i] * out[i]; q = [(x - wx, *b), (x + wx, *b)]
        if bevel: c = P[i] + N[i] * (inn[i] - bevel); q += [(x + wx, *c), (x + wx - bevel, *a), (x - wx + bevel, *a), (x - wx, *c)]
        else: q += [(x + wx, *a), (x - wx, *a)]
        R.append(q)
    return mesh.loft(R)


def tube(pts, r, n=5): return mesh.sweep(pts, r, n)


def runner_path():
    """Middle line of a runner: flat on the floor, sweeping up at the front and rolling over into a scroll like the head of a crozier.  -> points, half thickness"""
    z0 = .42; P = [(-9.9, 1.15), (-9.3, .66), (-8.6, z0), (-6.0, z0), (-3.0, z0), (-.6, z0)]; T = [.24, .30, .36, .42, .42, .42]
    for a in np.linspace(-78, 0, 8): P.append((.35 + 4.75 * np.cos(np.radians(a)), z0 + 5.0 + 5.0 * np.sin(np.radians(a)))); T.append(.42)
    c = np.array([2.72, 6.55]); n = 21
    for i, a in enumerate(np.linspace(6, 452, n)): u = i / (n - 1); r = 2.36 * (1 - u) ** .80 + .50 * u; P.append((c[0] + r * np.cos(np.radians(a)), c[1] + r * np.sin(np.radians(a)))); T.append(.42 - .17 * u)
    return P, np.array(T)


def blade_y(z, x):
    """Front face of the plough: hollow like a shaving, the top curling over forwards, both wings swept forward."""
    return float(np.interp(z, (0, .8, 2, 3.5, 5.2, 7, 8.6, 10, 11.2, 12.2, 13), (10.0, 9.45, 8.85, 8.42, 8.22, 8.30, 8.62, 9.15, 9.85, 10.7, 11.6))) + 1.0 * (x / 4.3) ** 2


CREAM, VIO, BLUE = "#d3cfc4", "#666d9f", "#86abc3"
IRON = dict(base="#3a404e", rust="#7d4a34", dark="#191c25", shine="#a3b6c8", rusty=.75)


def make():
    rig = skeleton(); st = style("frost")
    cr = Creature("The Sleigh Engine", rig, st, kind="boss", asym="the flywheel stands on the LEFT of the boiler, the lantern hangs on the RIGHT, and the board at the right end of the blade is broken off short",
                  hero=dict(clip="slam", t=2.7, yaw=-38, pitch=3, attack="slam", size=(1000, 860)), clips=dict(walk=moves.walk, slam=moves.fall, sweep=moves.scythe, stomp=moves.stamp, stagger=moves.stagger, death=moves.death))
    iron = lambda s=0, a=.45: rimed(cr.paint(("metal", dict(IRON, seed=s))), a, s); tin = lambda base, s=0, a=.45, chip=.45, **k: rimed(cr.paint(("tin", dict(base=base, metal="#8f9aa6", primer="#2b2a35", rust="#7d4a34", chip=chip, seed=s, **k))), a, s); brass = rimed(cr.paint(("verdigris", dict(amount=.45, green="#6f9aa8"))), .3, 3)
    ICE, PALE = ice_paint(seed=2), ice_paint("#b8dcee", "#4a7eae", seed=5); VIOLET = ("glow", dict(hot="#ecd9ff", mid="#a768ff", cool="#6a2fe0")); q = np.random.default_rng(4)

    # ---------------------------------------------------------------- chassis: frame, boiler, furnace
    for s in (-1, 1): cr.add("Chassis", mesh.box((s * 1.45, -.75, 4.2), (.5, 9.3, .62), .08), iron(1))
    cr.add("Chassis", sum(mesh.box((0, y, 4.15), (3.3, .5, .5), .06) for y in (-4.9, -1.7, 1.2)) + mesh.rod((-1.5, 3.5, 4.35), (1.5, 3.5, 4.35), .26, n=8) + mesh.box((0, 3.45, 4.35), (.9, .8, .8), .1) + mesh.box((0, -4.85, 4.35), (.8, .8, .8), .1), iron(2))
    by, bz, br = (-4.6, 3.3), 6.55, 1.85; L = by[1] - by[0]
    cr.add("Chassis", mesh.lathe((0, by[0], bz), (0, by[1], bz), [(0, .9), (.03, 1.5), (.09, br * .97), (.70, br * .97), (.72, br * 1.10), (.99, br * 1.10), (1, br * .98)], 14, front=(0, 0, 1)), blend(tin(VIO, 5, .55, .5), iron(3), lambda P, N, c: step(.98, 1.04, P[:, 1])), crease=30)
    cr.add("Chassis", sum(mesh.lathe((0, y - .14, bz), (0, y + .14, bz), [(0, br * .96), (.15, br * 1.045), (.85, br * 1.045), (1, br * .96)], 14, front=(0, 0, 1)) for y in (-3.95, -2.2, -.4)), brass, crease=30)
    cr.add("Chassis", sum(mesh.rivet((br * 1.10 * np.sin(a), 1.35, bz + br * 1.10 * np.cos(a)), (np.sin(a), 0, np.cos(a)), .11, 5) for a in np.radians(np.arange(-150, 151, 30))), iron(4), crease=60)
    # crank housings, with a step for the axle
    for s in (-1, 1): cr.add("Chassis", mesh.box((s * 1.85, -1.7, 5.95), (.62, 1.9, 1.7), .16) + mesh.rod((s * 1.9, -1.7, 6.0), (s * 2.72, -1.7, 6.0), .30, n=8), iron(6))
    # the furnace: a wide barred opening in the front of the boiler
    fz, fy = 6.35, by[1]; arch = [(-1.12, -.80), (1.12, -.80), (1.12, .30), (.72, .78), (0, .95), (-.72, .78), (-1.12, .30)]
    cr.add("Weak_Furnace", mesh.plate([(x * .97, z * .97) for x, z in arch], .5, ch=.04).at((0, fy - .05, fz)), VIOLET, on="Chassis", note="the furnace; the blade hides it, except while the blade is raised or lies on the floor")
    for a, b in zip(arch, arch[1:] + arch[:1]): cr.add("Chassis", mesh.rod((a[0], fy + .10, fz + a[1]), (b[0], fy + .10, fz + b[1]), .15, n=5), iron(7), crease=50)
    cr.add("Chassis", sum(mesh.rod((x, fy + .26, fz - .80), (x + d, fy + .26 + e, fz + h), .085, n=5) for x, d, e, h in ((-.75, 0, 0, .74), (-.36, .05, 0, .88), (.02, .22, .22, .86), (.40, .02, 0, .86), (.77, -.03, 0, .70))), iron(8), crease=50)
    # glowing vents along the upper flanks
    vent = lambda y, s, w, dx: mesh.box((0, 0, 0), (.34, w, .16)).at((s * (br * 1.0 * np.cos(np.radians(38)) + dx), y, bz + br * 1.0 * np.sin(np.radians(38))), rot(0, -s * 38, 0))
    cr.add("Glow_Vents", sum(vent(y, s, .85, .0) for y in (-3.1, -1.3) for s in (-1, 1)) + sum(mesh.box((s * 2.0, 2.1, bz + dz), (.24, .9, .14)) for s in (-1, 1) for dz in (-.45, 0, .45)), VIOLET, on="Chassis")
    # steam pipes from the chimney to the cranks, and a valve that glows
    for s in (-1, 1): cr.add("Chassis", tube([(s * .5, 1.0, 8.25), (s * 1.25, .72, 8.22), (s * 1.86, .35, 7.75), (s * 2.10, -.25, 7.15), (s * 2.10, -.95, 6.75), (s * 1.95, -1.35, 6.45)], .15, 6), brass, crease=50)
    cr.add("Chassis", mesh.lathe((.55, -3.65, 8.05), (.55, -3.65, 9.25), [(0, .30), (.35, .26), (.38, .40), (.55, .40), (.58, .20), (.80, .17), (.84, .30), (1, .22)], 8), brass, crease=35)
    # ice that grew over the boiler, and icicles under the frame
    slabs = [chunk((-.5, -2.9, 8.15), (1.2, 1.1, .62), 11, 21), chunk((.75, -1.5, 8.2), (1.0, 1.2, .60), 11, 22), chunk((-.55, -.4, 8.25), (.9, .9, .55), 10, 23), chunk((1.45, -3.2, 7.5), (.7, .9, .6), 9, 24)]
    cr.add("Chassis", join(slabs), ICE, crease=1)
    cr.add("Chassis", join(icicle((s * x, y, 3.98), l, .17, (0, -.12), 4, int(q.integers(999))) for s in (-1, 1) for x, y, l in ((1.45, 2.9, .60), (1.5, 1.9, .38), (1.4, .7, .52), (1.5, -.4, .34), (1.45, -3.3, .60), (1.4, -4.4, .42))), PALE, crease=1)

    snow = ("snow", dict(base="#dfeaf2", shade="#86a8c8")); cr.add("Chassis", join([chunk((.15, 2.35, 8.52), (1.15, .85, .34), 11, 81), chunk((.2, -1.9, 8.62), (1.1, 1.6, .36), 12, 82)]), snow, crease=25)

    # ---------------------------------------------------------------- chimney and frozen smoke
    sx, sy = .15, 1.3
    cr.add("Stack", mesh.lathe((sx, sy, 8.0), (sx - .12, sy - .28, 11.25), [(0, .95), (.10, .92), (.13, .62), (.72, .55), (.75, .72), (.80, .72), (.83, .60), (.90, .84), (1, 1.05)], 10), iron(9, .5), crease=30)
    cr.add("Stack", mesh.lathe((sx - .06, sy - .12, 9.55), (sx - .08, sy - .16, 9.95), [(0, .60), (.2, .70), (.8, .70), (1, .60)], 10), brass, crease=30)
    lump = [chunk((.03, .95, 11.62), (1.12, 1.05, .95), 16, 31), chunk((.12, -.65, 12.45), (1.3, 1.35, 1.10), 13, 32), chunk((-.10, -2.5, 12.60), (1.5, 1.6, 1.05), 14, 33)]; plume = join(lump)
    for a, b, r in (((.1, -1.6, 12.7), (.2, -9.4, 12.95), .74), ((-.6, -1.5, 12.8), (-1.35, -7.6, 13.75), .62), ((.7, -1.6, 12.6), (1.5, -7.9, 12.35), .60), ((-.5, -1.8, 12.2), (-.9, -6.9, 11.55), .55), ((.5, -.9, 13.0), (.8, -5.6, 13.9), .52), ((-.8, -1.3, 12.3), (-1.75, -5.4, 12.45), .48), ((.5, -1.0, 12.0), (.75, -5.0, 11.15), .46), ((-.2, .6, 12.3), (-.3, -2.4, 13.85), .40)): plume = crystal(a, b, r, 5, int(q.integers(999)), tip=.42) + plume
    cr.add("Armor_Plume", plume, ice_paint("#a9cfe6", "#3c6ca2", seed=8), on="Stack", crease=1)
    cr.add("Glow_Smoke", seams(lump[:2], .8, .09), VIOLET, on="Stack", tris=300, ball=False)

    # ---------------------------------------------------------------- sleigh body at the back, heaped with blocks of ice for the furnace
    out = [(-4.95, 3.85), (-8.3, 3.75), (-9.35, 4.35), (-9.85, 5.7), (-10.15, 7.4), (-10.6, 8.6), (-10.35, 9.55), (-9.6, 9.85), (-9.0, 9.35), (-9.15, 8.75), (-9.35, 8.2), (-9.0, 7.1), (-8.2, 6.35), (-7.0, 6.15), (-6.1, 6.6), (-5.6, 7.35), (-5.05, 7.5), (-4.8, 7.0), (-5.0, 5.6)]
    for s in (-1, 1): cr.add("Sled", side(out, .26, s * 1.78, .05), tin(BLUE, 11 + s, .5, .5), crease=30)
    back = [(-8.3, 3.95), (-9.2, 4.5), (-9.65, 5.8), (-9.95, 7.4), (-10.35, 8.6), (-10.1, 9.35), (-9.6, 9.6)]
    cr.add("Sled", mesh.sheet([[(x, y, z) for x in (-1.75, 0, 1.75)] for y, z in back], .2), tin(VIO, 14, .4), crease=40); cr.add("Sled", mesh.box((0, -6.7, 3.95), (3.5, 3.9, .3), .05) + mesh.box((0, -5.05, 4.9), (3.4, .25, 2.0), .05) + mesh.box((0, -4.7, 4.35), (.9, 1.1, .8), .1), iron(12))
    spiral = lambda c, r0, r1, a0, a1, n: [(c[0] + (r0 + (r1 - r0) * i / (n - 1)) * np.cos(np.radians(a0 + (a1 - a0) * i / (n - 1))), c[1] + (r0 + (r1 - r0) * i / (n - 1)) * np.sin(np.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]
    trim = [(-5.0, 4.15), (-8.15, 4.05), (-9.05, 4.6), (-9.5, 5.9), (-9.8, 7.5), (-10.2, 8.7), (-9.9, 9.35), (-9.5, 9.35), (-9.4, 9.0)]; curl = [(-5.25, 7.1), (-5.5, 6.9), (-6.0, 6.2), (-7.0, 5.7)] + spiral((-7.35, 5.05), .72, .14, 65, 470, 11)
    for s in (-1, 1): cr.add("Sled", tube([(s * 1.93, y, z) for y, z in trim], .12, 5) + tube([(s * 1.93, y, z) for y, z in curl], .12, 5), tin(CREAM, 15, .4, .35), crease=50)
    load = [chunk((-.6, -6.3, 6.1), (1.0, .95, 1.0), 11, 41), chunk((.75, -6.6, 6.3), (.95, 1.0, 1.15), 11, 42), chunk((-.35, -7.7, 6.7), (1.15, .95, 1.3), 12, 43), chunk((.85, -8.1, 6.2), (.8, .9, 1.0), 10, 44)]
    cr.add("Sled", crystal((-.2, -7.2, 6.4), (-.9, -7.0, 9.2), .55, 5, 45) + crystal((.6, -7.7, 6.6), (1.2, -8.4, 8.9), .50, 5, 46) + join(load) + mesh.box((0, -6.9, 5.0), (3.3, 3.6, 1.9), .2), ICE, crease=1); cr.add("Glow_Load", seams(load, .7, .10), VIOLET, on="Sled", tris=320, ball=False)
    cr.add("Sled", join(icicle((s * 1.75, y, 3.95), l, .16, (0, -.1), 4, int(q.integers(999))) for s in (-1, 1) for y, l in ((-5.6, .42), (-6.5, .62), (-7.3, .36), (-8.1, .55))), PALE, crease=1)
    cr.add("Sled", join([chunk((-.3, -9.75, 9.72), (1.55, .52, .34), 12, 83), chunk((.2, -5.6, 5.95), (1.45, .55, .42), 11, 84)]), ("snow", dict(base="#dfeaf2", shade="#86a8c8")), crease=25)
    # lantern on a crook, right side only
    cr.add("Sled", tube([(1.78, -5.2, 6.6), (1.80, -5.25, 8.2), (1.74, -5.3, 9.2), (1.62, -5.42, 9.5), (1.55, -5.55, 9.3), (1.55, -5.5, 8.95)], .10, 5), iron(16), crease=50)
    lx, ly, lz = 1.55, -5.5, 9.0; cr.add("Lantern", mesh.ring((lx, ly, lz - .1), .16, .05, (1, 0, 0), 7, 4) + mesh.lathe((lx, ly, lz - .22), (lx, ly, lz - .55), [(0, .05), (.4, .16), (1, .34)], 6) + mesh.lathe((lx, ly, lz - 1.35), (lx, ly, lz - 1.52), [(0, .2), (.4, .34), (1, .30)], 6) + sum(mesh.rod((lx + .27 * np.cos(a), ly + .27 * np.sin(a), lz - .5), (lx + .27 * np.cos(a), ly + .27 * np.sin(a), lz - 1.4), .04, n=4) for a in np.radians((30, 90, 150, 210, 270, 330))), iron(17, .3), crease=40)
    cr.add("Glow_Lantern", mesh.lathe((lx, ly, lz - 1.38), (lx, ly, lz - .52), [(0, .17), (.5, .22), (1, .14)], 6), VIOLET, on="Lantern")

    # ---------------------------------------------------------------- flywheel, left only
    fw = A3(-2.25, -4.35, 7.9); cr.add("Flywheel", mesh.wheel(fw - A3(.1, 0, 0), 1.65, .34, (1, 0, 0), 18, 6, .15, .24), iron(18, .35), crease=35); cr.add("Chassis", mesh.rod((-1.0, -4.35, 7.9), (-2.55, -4.35, 7.9), .17, n=7) + mesh.box((-1.35, -4.3, 7.4), (.5, .8, 1.3), .08), iron(19), crease=40)

    # ---------------------------------------------------------------- boom
    for s in (-1, 1):
        cr.add("Boom", mesh.loft([[A3(s * (x + a), y + b * .3, z + c) for a, c, b in ((-.24, -h, 0), (.24, -h, 0), (.24, h, 0), (-.24, h, 0))] for x, y, z, h in ((1.15, 3.35, 4.4, .36), (1.35, 5.2, 3.75, .50), (1.9, 7.6, 1.8, .34))]), tin(CREAM, 21, .45, .6), crease=30)
        cr.add("Boom", mesh.rod((s * .8, 3.5, 4.35), (s * 1.55, 3.5, 4.35), .52, n=10, ch=.08), iron(22), crease=35)
    cr.add("Boom", mesh.rod((-1.5, 3.5, 4.35), (1.5, 3.5, 4.35), .34, n=8) + mesh.rod((-2.3, 7.55, 1.75), (2.3, 7.55, 1.75), .30, n=8) + mesh.box((0, 5.3, 3.7), (2.8, .5, .34), .06) + mesh.rod((-1.25, 5.5, 3.6), (1.7, 7.4, 1.95), .12, n=5) + mesh.rod((1.25, 5.5, 3.6), (-1.7, 7.4, 1.95), .12, n=5), iron(23), crease=35)
    cr.add("Boom", join(icicle(p, l, .15, (0, 0), 4, i) for i, (p, l) in enumerate((((-1.33, 4.7, 3.55), 1.1), ((1.36, 5.4, 3.25), .8), ((-1.5, 6.0, 2.75), .7), ((.5, 5.3, 3.6), .9), ((-.6, 5.3, 3.6), .6)))), PALE, crease=1)

    # ---------------------------------------------------------------- blade: six show boards, curved, their tops snapped off at different heights
    xs = [-3.55, -2.13, -.71, .71, 2.13, 3.55]; tops = [(10.3, 11.0, 10.5), (12.1, 11.6, 12.4), (12.5, 13.0, 12.2), (11.3, 12.0, 12.7), (12.4, 11.7, 11.2), (8.4, 7.3, 7.9)]; zs = np.array([.12, .9, 2.0, 3.6, 5.4, 7.2, 9.0, 10.4])
    for i, (x, top) in enumerate(zip(xs, tops)):
        rows = []; f = np.array(top); w = .735
        for k in range(9):
            u = k / 8; z = .12 + (f - .12) * (u ** .95); off = (i % 2) * .10; rows.append([(x + dx, blade_y(zz, x + dx) - .16 - off, zz) for dx, zz in zip((-w, 0, w), z)])
        base = CREAM if i % 2 == 0 else VIO; worn = blend(tin(base, 30 + i, .35, .5), iron(36 + i, .5), lambda P, N, c, i=i: step(2.6, 1.0, P[:, 2] + 1.6 * (fbm(P, .9, 60 + i, 3) - .5)))
        cr.add("Blade", mesh.sheet(rows, .30), worn, crease=35)
    # cutting edge: a steel shoe with a saw of worn teeth
    edge = [mesh.sheet([[(x, blade_y(.25, x) + dy, z) for x in np.linspace(-4.38, 4.38, 9)] for z, dy in ((.10, .22), (.75, .02), (1.25, -.12))], .26)]
    edge += [mesh.loft([[(x - w, blade_y(.4, x) + .22, .72), (x + w, blade_y(.4, x) + .22, .72), (x + w, blade_y(.4, x) - .16, .62), (x - w, blade_y(.4, x) - .16, .62)], [(x - w * .35, blade_y(0, x) + r, .03), (x + w * .35, blade_y(0, x) + r, .03), (x + w * .35, blade_y(0, x) + r - .16, .03), (x - w * .35, blade_y(0, x) + r - .16, .03)]]) for x, w, r in ((-3.9, .40, .55), (-2.95, .36, .75), (-2.0, .42, .62), (-1.0, .38, .82), (0.05, .40, .6), (1.05, .42, .78), (2.0, .34, .55), (2.95, .40, .74), (3.9, .38, .5))]
    cr.add("Blade", sum(edge, None), iron(43, .35), crease=30)
    # straps in front with rivets, ribs behind
    strap = lambda z, h, dy, t, w=4.3: mesh.sheet([[(x, blade_y(zz, x) + dy, zz) for x in np.linspace(-w, w, 9)] for zz in (z - h, z + h)], t)
    cr.add("Blade", strap(3.1, .26, .04, .16) + strap(6.9, .24, .04, .16, 4.25), iron(44, .4), crease=30); cr.add("Blade", sum(mesh.rivet((x, blade_y(z, x) + .11, z), (0, 1, 0), .13, 5) for z in (3.1, 6.9) for x in np.array(xs) + .0), iron(45, .2), crease=60)
    for x in (-2.84, 0.0, 2.84):
        zz = np.linspace(.9, 9.6 if x < 2 else 7.4, 9); pf = [(blade_y(z, x) - .22, z) for z in zz]; depth = np.interp(np.linspace(0, 1, 9), (0, .18, .5, 1), (.45, .95, .70, .20)); cr.add("Blade", side(pf + [(y - d, z) for (y, z), d in reversed(list(zip(pf, depth)))], .26, x, .0), iron(46), crease=30)
    cr.add("Blade", mesh.rod((-.75, 7.55, 1.75), (.75, 7.55, 1.75), .52, n=10, ch=.08) + mesh.box((0, 8.15, 1.9), (1.2, 1.1, 1.0), .12) + sum(mesh.rod((s * 2.05, 7.55, 1.75), (s * 2.6, 7.55, 1.75), .48, n=10, ch=.08) + mesh.box((s * 2.35, 8.2, 1.85), (.5, 1.1, .9), .08) for s in (-1, 1)), iron(47), crease=35)
    # a length of cage it ran over, frozen to the boards on the right
    F0 = lambda x, z, d=.24: (x, blade_y(z, x) + d, z); cage = tube([F0(.9, 1.2, .5), F0(2.2, 1.9, .55), F0(3.6, 2.3, .75), F0(4.2, 2.9, 1.0)], .10, 5) + tube([F0(.6, 4.6, .42), F0(1.8, 5.1, .42), F0(3.2, 5.6, .5), F0(4.1, 5.7, .85)], .10, 5)
    for i, (a, b, c_) in enumerate((((1.2, 1.2), (.95, 3.0), (.75, 5.0)), ((1.9, 1.5), (1.65, 3.6), (1.5, 5.6)), ((2.6, 1.8), (2.45, 4.0), (2.55, 6.3)), ((3.35, 2.0), (3.2, 4.2), (3.05, 5.9)), ((4.0, 2.5), (3.95, 4.4), (4.15, 6.4)))): cage = tube([F0(*a, .52), F0(*b, .60 + .10 * (i % 2)), F0(*c_, .50 + (.5 if i == 4 else 0))], .085, 5) + cage
    cr.add("Blade", cage, rimed(cr.paint(("metal", dict(IRON, base="#5a4238", rust="#9a5a36", rusty=.95, seed=50))), .35, 50), crease=50)
    # ice packed into the hollow at the left, and a fringe of icicles under the curl
    heap = join([chunk((-3.1, 9.6, .95), (1.1, .85, .92), 12, 51, z0=.03), chunk((-1.75, 9.55, .8), (1.0, .8, .75), 11, 52, z0=.03), chunk((-3.55, 9.55, 2.3), (.75, .7, 1.05), 11, 53), chunk((-.55, 9.75, .55), (.8, .6, .5), 10, 54, z0=.03)])
    for a, b, r in (((-3.3, 9.3, 1.6), (-3.7, 10.6, 4.9), .55), ((-2.4, 9.2, 1.2), (-2.2, 10.9, 3.3), .5), ((-1.5, 9.3, .9), (-.9, 11.0, 1.9), .42), ((-3.7, 9.5, 1.2), (-4.1, 11.2, 2.4), .42)): heap = crystal(a, b, r, 5, int(q.integers(999)), tip=.6) + heap
    cr.add("Blade", heap, ICE, crease=1)
    fr = [(x, z) for x, z in ((-3.9, 10.2), (-3.2, 10.6), (-2.6, 11.6), (-1.9, 11.4), (-1.2, 12.0), (-.5, 12.4), (.3, 11.6), (1.0, 11.9), (1.7, 11.8), (2.5, 11.3))]
    cr.add("Blade", join(icicle((x, blade_y(z, x) - .1, z), l, .19, (0, .05), 4, i) for i, ((x, z), l) in enumerate(zip(fr, (1.6, .9, 2.3, 1.2, 1.7, 2.7, 1.0, 2.1, 1.3, 1.6)))), PALE, crease=1)

    # ---------------------------------------------------------------- runners, cranks and rods
    P, T = runner_path()
    cr.pair("*Runner", band(P, RX, .36, T * .95, T * .5, .10), tin(VIO, 61, .55, .4), crease=30); cr.pair("*Runner", band(P[1:], RX, .47, -T[1:] * .35, T[1:]), iron(62, .45), crease=30)
    bell = A3(RX, *P[-1]); slit = lambda P_, N, c: step(.09, .05, np.abs(P_[:, 1] - bell[1])) * step(-.02, -.12, P_[:, 2] - bell[2]) * step(.46, .40, np.abs(P_[:, 0] - RX))
    cr.pair("*Runner", mesh.ball(bell, (.58, .74, .74), 12, 6), blend(brass, cr.paint("#120f1c"), slit), crease=50)
    drift = [chunk((RX, y, .92), (.46, l, h), 12, 70 + i) for i, (y, l, h) in enumerate(((-7.3, 1.75, .30), (-4.6, 1.7, .42), (-1.6, 1.8, .34)))]; cr.pair("*Runner", join(drift), ("snow", dict(base="#dfeaf2", shade="#86a8c8")), crease=25)
    rail = [(-9.2, 2.35), (-7.6, 2.55), (-5.0, 2.5), (-2.0, 2.55), (.6, 2.75), (2.6, 3.3), (4.35, 4.0)]
    cr.pair("*Runner", tube([(RX, y, z) for y, z in rail], .17, 6) + sum(tube([(RX, y0, .7), (RX + .06, (y0 + y1) / 2 + .1, 1.6), (RX, y1, float(np.interp(y1, *np.array(rail).T)))], .13, 5) for y0, y1 in ((-8.6, -8.3), (-6.7, -6.2), (-4.7, -4.3), (-1.6, -1.0), (.7, 1.5))), iron(63, .4), crease=50)
    a = A3(*ANK); cr.pair("*Runner", mesh.rod(a - A3(.30, 0, 0), a + A3(.55, 0, 0), .42, n=10, ch=.07) + mesh.box((3.52, -2.7, 2.6), (.34, 1.5, .95), .08, taper=.55) + tube([(3.55, -4.9, 2.45), (3.35, -3.6, 3.0), (3.3, -2.9, 3.05)], .16, 5), iron(64, .3), crease=35)
    cr.pair("*Runner", join(icicle((RX + dx, y, z), l, .15, (0, 0), 4, i) for i, (dx, y, z, l) in enumerate(((.1, 1.3, 8.0, 1.2), (-.1, 2.1, 8.45, 1.9), (.12, 2.9, 8.45, 1.1), (0, 3.7, 8.2, 1.5), (.05, -7.4, 2.5, .8), (-.05, -5.6, 2.5, 1.1), (.05, -3.4, 2.5, .6)))), PALE, crease=1)
    h, k = A3(*HIP), A3(*KNEE); d = (k - h) / np.linalg.norm(k - h)
    cr.pair("*Crank", mesh.rod(h + A3(.02, 0, 0), h + A3(.42, 0, 0), 1.02, n=14, ch=.08) + mesh.rod(h + A3(-.25, 0, 0), h + A3(.62, 0, 0), .34, n=8, ch=.05), tin(CREAM, 65, .3, .6), crease=35)
    web = mesh.loft([[h + A3(x, *(w * np.array([-d[2], d[1]]) - .75 * d[1:])) for x, w in ((.30, -.62), (.30, .62), (.62, .62), (.62, -.62))], [h + A3(x, *(w * np.array([-d[2], d[1]]))) for x, w in ((.30, -.62), (.30, .62), (.62, .62), (.62, -.62))], [k + A3(x, *(w * np.array([-d[2], d[1]]) + .40 * d[1:])) for x, w in ((-.27, -.40), (-.27, .40), (.05, .40), (.05, -.40))]])
    cr.pair("*Crank", web + mesh.rod(k - A3(.30, 0, 0), k + A3(.42, 0, 0), .30, n=8, ch=.05), iron(66, .3), crease=35)
    e = (a - k) / np.linalg.norm(a - k); u = np.array([-e[2], e[1]]); sec = lambda c, w, t: [c + A3(x, *(y * u)) for x, y in ((-t, -w), (t, -w), (t, w), (-t, w))]
    cr.pair("*Rod", mesh.rod(k + A3(-.17, 0, 0), k + A3(.42, 0, 0), .56, n=10, ch=.07) + mesh.rod(a + A3(-.46, 0, 0), a + A3(.18, 0, 0), .60, n=10, ch=.07) + mesh.loft([sec(k + A3(.2, 0, 0), .34, .15), sec((k + a) / 2 + A3(-.02, 0, 0), .24, .13), sec(a - A3(.24, 0, 0), .36, .15)]), iron(67, .35), crease=35)
    for n, k_ in dict(Weak_Furnace=.6, Glow_Vents=.4, Glow_Smoke=.35, Glow_Load=.35, Glow_Lantern=.6, Armor_Plume=.9, Boom=.95).items(): cr.pieces[n].uv = k_
    return cr
