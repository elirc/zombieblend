"""Drifthorn: a low, shaggy musk ox that broke up through a frozen pond and still carries the ice, one long jagged sheet frozen to the top of its hump and hinged there like a seesaw."""
from kit import *
from oxlib import *
from icework import icicle, chunk
import moves

HG, TILT = (0, -.3, 10.0), 8.0                                                           # the hinge of the sheet
NK, HJ = (0, 1.6, 6.35), (0, 3.0, 5.35)
HD, HP = 1.27, -36.0                                                                     # head: size, how far the face hangs
HM = np.asarray(rot(HP, 0, 0), float)
head_pt = lambda x, y, z: E(HJ) + HM @ E(x, y, z) * HD                                    # from the head's own space (muzzle along +y, crown +z)
JJ = head_pt(0, .45, -.52)


def skeleton():
    import rig as R
    g = quadruped(shoulder=9.3, stance="column", tail=False)
    for n in ["Neck"] + [q for q in list(g.order) if q.endswith("Upper")]: g.drop(n)
    g.legs, g.heads, X = [], [], (1, 0, 0)
    g.move("Root", at=(0, .2, 6.4)); g.move("Spine", at=(0, -3.0, 6.0)); g.j["Root"]["r"] = 1.5; g.j["Spine"]["r"] = 1.7
    g.limit("Root", x=(-60, 60)).limit("Spine", x=(-28, 28), y=(-20, 20), z=(-18, 18))
    g.add("Slab", "Root", HG, limits=dict(x=(-60, 24), y=(-14, 14), z=(-24, 24)), r=.55)
    R.add_head(g, "Root", NK, HJ, JJ, r=(1.2, 1.0, .42)); g.limit("Neck", x=(-65, 50), y=(-50, 50), z=(-40, 40)).limit("Head", x=(-60, 65), y=(-50, 50), z=(-55, 55)).limit("Jaw", x=(-40, 10))
    for s, n in ((-1, "Left"), (1, "Right")):
        R.add_leg(g, n + "Front", "Root", (s * 1.42, .70, 5.9), (s * 1.60, 1.15, 3.05), (s * 1.62, .72, 1.0), (.85, .58, .46), .85, "Hoof", phase=.12 if s < 0 else .62, hinge=X)
        R.add_leg(g, n + "Hind", "Spine", (s * 1.40, -5.5, 5.6), (s * 1.58, -6.65, 2.95), (s * 1.60, -6.05, 1.0), (.90, .58, .46), .85, "Hoof", phase=0 if s < 0 else .5, hinge=X)
    for n in [l["foot"] for l in g.legs]: g.limit(n, x=(-150, 150))
    for n in [l["low"] for l in g.legs]: g.limit(n, x=(-145, 145))
    sw = dict(stiff=.85, damp=.24, hang=.75, max=22, clear=False)
    for s, n in ((-1, "Left"), (1, "Right")): z = (-8, 88) if s > 0 else (-88, 8); g.add(n + "Skirt", "Root", (s * 2.2, .1, 5.75), limits=dict(x=(-28, 28), y=(-20, 20), z=z), r=.4, dangle=dict(sw)); g.add(n + "HindSkirt", "Spine", (s * 2.1, -5.1, 5.45), limits=dict(x=(-28, 28), y=(-20, 20), z=z), r=.4, dangle=dict(sw))
    g.add("Bib", "Root", (0, 2.25, 4.95), limits=dict(x=(-60, 85), y=(-20, 20), z=(-25, 25)), r=.4, dangle=dict(stiff=.9, damp=.22, hang=.8, max=24, clear=False))
    g.size.update(shoulder=9.3, head=1.6); return g


def chest(P):
    d = ellipsoid(P, (0, .1, 6.0), (2.5, 3.0, 2.12)); d = smin(d, ellipsoid(sym(P), (1.45, .8, 6.3), (1.25, 1.7, 2.1)), .7); d = smin(d, ellipsoid(P, (0, -.4, 7.75), (1.75, 2.05, 1.75)), 1.1); return smin(d, ellipsoid(P, (0, 1.75, 6.3), (1.55, 1.35, 1.55)), .8)


def hips(P):
    d = ellipsoid(P, (0, -3.3, 5.6), (2.3, 2.4, 1.75)); d = smin(d, ellipsoid(P, (0, -5.4, 5.25), (2.35, 2.7, 1.85)), .8); return smin(d, ellipsoid(sym(P), (1.05, -6.35, 5.1), (1.35, 1.75, 1.75)), .5)


neck = lambda P: smin(capsule(P, (0, 1.5, 6.75), (0, 2.95, 5.75), 1.50, 1.18), ellipsoid(P, (0, 2.35, 5.2), (1.0, 1.2, 1.0)), .5)
loc = lambda P: ((P - np.array(HJ, F)) @ HM.astype(F)) / F(HD)


def skull(q):
    s = sym(q); d = ellipsoid(q, (0, .20, .18), (.98, 1.05, .82)); d = smin(d, box(q, (0, 1.52, -.10), (.50, .98, .46), .20, rot(-3)), .35); d = smin(d, ellipsoid(q, (0, 2.42, -.05), (.58, .42, .46)), .18); d = smin(d, ellipsoid(s, (.52, .70, -.40), (.50, .80, .52)), .25)
    d = smin(d, box(s, (.60, 1.12, .50), (.30, .34, .12), .10, rot(6, 18, -14)), .12); d = sub(d, ellipsoid(s, (.86, 1.22, .20), (.24, .26, .16)), .06); return sub(d, ellipsoid(s, (.30, 2.78, .06), (.15, .16, .11), rot(0, 0, 24)), .05)


def jaw(q): return smin(box(q, (0, 1.45, -.70), (.36, 1.00, .16), .14, rot(3)), ellipsoid(q, (0, .62, -.62), (.62, .50, .36)), .22)


def horn(path, wide, thick, n=7):
    """path in the head's own space; wide: half width across the flat side, thick: half thickness; the last point is the tip when its width is 0."""
    P = [head_pt(*p) for p in path]; R = []
    for i, p in enumerate(P):
        if wide[i] <= 0: R.append([p]); continue
        d = nrm(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); a = HM @ E(0, 1, 0) if i < 4 else HM @ E(-.3, 1, .6); a = nrm(a - d * (a @ d)); b = np.cross(d, a); R.append([p + (a * wide[i] * math.cos(t) + b * thick[i] * math.sin(t)) * HD for t in np.arange(n) * 2 * math.pi / n + .3 * (i % 2)])
    return mesh.loft(R), P


VIOLET = ("glow", dict(hot="#e2c2ff", mid="#a468ff", cool="#6a2fe0"))


def make():
    rig = skeleton(); j = rig.at; S = Sheet(HG, TILT, seed=4)
    st = style("frost", skin=("fur", dict(base="#4a3d4e", tip="#b9cbe0", dark="#1f1927")))
    cr = Creature("Drifthorn", rig, st, kind="boss", asym="the one long horn is its RIGHT; the left horn is snapped off beside the cheek", clips=moves.clips(), hero=moves.HERO)
    saddle = lambda P: step(6.6, 8.6, P[:, 2]) * step(-4.6, -2.6, P[:, 1]); hide = hide_paint(saddle, seed=2)

    # ---- body
    cr.add("Chest", chest, hide, detail=.9, flat=True); cr.add("Hips", hips, hide, detail=.8, flat=True); cr.add("Neck", neck, hide, detail=.6, flat=True)
    down = lambda p: E(.35 * np.sign(p[0]) * (abs(p[0]) < 2.0), -.22, -1); T = Plates(11)
    away = lambda p: E(p[0] * .30, (p[1] + .4) * .22, -1)
    ring_ = lambda z, r, angs, L, w, tone, lift: T.row(chest, [(r * math.sin(math.radians(a)), -.4 + r * math.cos(math.radians(a)), z) for a in angs], away, L, w, tone, lift)
    ring_(8.95, 1.4, (-140, -98, -58, -20, 20, 58, 98, 140), 1.65, .62, .95, .05); ring_(8.0, 2.0, (-134, -104, -76, -48, 48, 76, 104, 134), 2.0, .66, .62, .06); ring_(8.0, 2.2, (-17, 17), 1.7, .62, .62, .03); ring_(7.35, 2.7, (-38, 38), 1.9, .62, .40, .05)
    for s in (-1, 1): T.row(chest, [(s * 2.8, y, 6.85) for y in (-2.1, -1.15, -.15, .85, 1.75)], away, 2.1, .62, .22, .16)
    cr.add("Chest", T.mesh(), T.paint(seed=3), crease=22)
    H = Plates(12)
    for s in (-1, 1): H.row(hips, [(s * 2.6, y, 6.0) for y in (-7.0, -6.1, -5.1, -4.1, -3.2)], down, 2.0, .62, .10, .24)
    H.row(hips, [(x, -8.3, 5.6) for x in (-1.5, -.75, .05, .8, 1.5)], (0, -.15, -1), 2.0, .52, .05, .10); H.row(hips, [(x, -7.9, 4.6) for x in (-1.15, -.4, .4, 1.15)], (0, .05, -1), 1.75, .55, .02, .02); H.row(hips, [(x, -7.7, 6.6) for x in (-1.0, -.1, .85)], (0, -.8, -1), 1.7, .55, .25, .12)
    cr.add("Hips", H.mesh(), H.paint(seed=4), crease=22)

    def skirt(name, y0, y1, k, seed, x=2.62, top=5.9):
        ys = np.linspace(y0, y1, k); Q = Plates(seed); n = (1, 0, .05)
        for i, y in enumerate(ys): Q.add((x + .10, y, top - .35), (.10, -.05, -1), n, 2.65 * (1 + .12 * math.sin(i * 2.4 + seed)), .60, .06, tone=.04)
        for i, y in enumerate((ys[1:] + ys[:-1]) / 2): Q.add((x - .20, y, top - .75), (.05, -.05, -1), n, 2.55 * (1 + .14 * math.sin(i * 1.9 + seed + 1)), .56, .04, tone=0)
        cr.pair(name, Q.mesh() + mesh.sheet([[(x - e, y, z) for y in np.linspace(y0 - .3, y1 + .3, 4)] for z, e in ((top + .1, .75), (top - .75, .05), (3.6, .05))], .26), Q.paint(seed=seed, frost=.72), crease=22)
        c = j(name.replace("*", "Right")); cr.pair(name, mesh.box(c + E(.05, 0, -.1), (.8, .8, .7), .1), hide)
    skirt("*Skirt", -2.0, 2.0, 5, 21); skirt("*HindSkirt", -7.2, -3.1, 5, 22, 2.50, 5.65)
    B = Plates(31)
    for i, x in enumerate((-1.25, -.62, 0, .62, 1.25)): B.add((x, 2.55 - .22 * abs(x), 4.95), (x * .05, .08, -1), (x * .25, 1, 0), (2.1, 2.4, 2.75, 2.3, 2.0)[i], .52, .06, tone=.10)
    for i, x in enumerate((-.95, -.3, .35, .95)): B.add((x, 2.25, 4.65), (0, .02, -1), (0, 1, 0), (1.8, 2.2, 2.1, 1.8)[i], .5, .04)
    cr.add("Bib", B.mesh() + mesh.box((0, 2.25, 4.75), (2.2, .5, 1.1), .1), B.paint(seed=6, frost=.72), crease=22)
    M = Plates(41); back = lambda p: E(.5 * np.sign(p[0]), -.55, -.75)
    for s in (-1, 1): M.row(neck, [(s * 1.6, y, z) for y, z in ((1.8, 6.1), (2.5, 5.7), (3.1, 5.2))], (0, -.35, -1), 1.75, .50, .15, .14)
    fwd = lambda p: E(p[0] * .9, .35, -1)
    M.row(neck, [(-.75, 2.2, 7.7), (.1, 2.3, 7.8), (.8, 2.1, 7.6)], fwd, 1.5, .52, .62, .10); M.row(neck, [(s * 1.5, 1.7, 7.0) for s in (-1, 1)], (0, .1, -1), 1.9, .56, .4, .12); cr.add("Neck", M.mesh(), M.paint(seed=7), crease=22)

    # ---- a show cloth from better days, frozen over the rump
    rows = []
    for a, y in enumerate((-3.35, -4.5, -5.7, -6.85)):
        row = []
        for i, t in enumerate(np.linspace(-1, 1, 11)):
            th = t * 112; p = E(0, y, 5.0) + E(math.sin(math.radians(th)), 0, math.cos(math.radians(th))) * 2.6; q = E(snap(hips, p, .14)); n = E(normal(hips, q))
            if abs(t) > .9: q = q + E(.10 * np.sign(t), 0, -(.95, .15, .75, .40)[a] - .25 * (t > 0) * (a % 2))
            row.append(q)
        rows.append(row)
    cr.add("Armor_Cloth", mesh.sheet(rows, .16), cloth_paint(), on="Hips", crease=30)

    # ---- head
    face = lambda P: step(.55, 1.3, loc(P)[:, 1]); hf = hide_paint(lambda P: P[:, 0] * 0 + .15, flow=tuple(HM @ E(0, 1, -.15)), seed=8)

    def head_paint(P, N, c):
        q = loc(P); s = sym(q); col = hf(P, N, c); g = stretched(P, tuple(HM @ E(0, 1, 0)), 8, 1.0, 4, 2); m = mix(np.repeat(hx("#83766f"), len(P), 0), hx("#c9bfae"), step(.3, .7, g)); col = mix(col, m, step(1.35, 2.15, q[:, 1] + .3 * (g - .5)) * .9)
        col = mix(col, hx("#e2edf5"), step(.52, .80, .65 * N[:, 2] + .55 * g + .3 * (fbm(P, 1.2, 3, 2) - .5)) * .7); col = mix(col, hx("#15101c"), step(.10, .0, ellipsoid(s, (.88, 1.24, .20), (.30, .34, .22))) * .95); col = mix(col, hx("#211a26"), step(2.42, 2.60, q[:, 1]) * step(-.42, -.25, q[:, 2]) * .9); return mix(col, hx("#120d18"), step(.06, -.02, ellipsoid(s, (.30, 2.78, .06), (.17, .18, .13))) * .95)
    cr.add("Head", lambda P: skull(loc(P)) * HD, head_paint, detail=2.0, flat=True)
    cr.add("Jaw", lambda P: jaw(loc(P)) * HD, lambda P, N, c: mix(head_paint(P, N, c), hx("#1a1118"), step(.45, .75, N[:, 2]) * .9), detail=.8, flat=True)
    R_ = [(.05, .55, .92), (.62, .55, 1.02), (1.20, .55, .66), (1.52, .72, -.08), (1.74, 1.25, -.72), (2.08, 2.10, -.92), (2.42, 2.95, -.40), (2.58, 3.42, .70), (2.55, 3.45, 2.10)]
    m, path = horn(R_, (.66, .76, .66, .52, .43, .36, .28, .17, 0), (.26, .38, .40, .40, .37, .32, .25, .16, 0)); cr.add("Head", m, horn_paint(path, seed=1), crease=28)
    L_ = [(-x, y, z) for x, y, z in R_[:4]] + [(-1.60, .92, -.38)]; m, path = horn(L_, (.66, .74, .62, .47, .36), (.24, .34, .36, .35, .26)); cr.add("Head", m, horn_paint(path + [path[-1] + E(0, 0, -6)], seed=2), crease=28)
    for a, b, r in (((-1.62, .70, -.25), (-1.78, 1.25, -1.05), .17), ((-1.48, 1.0, -.2), (-1.50, 1.45, -.75), .13), ((-1.70, .95, -.15), (-2.02, 1.30, -.55), .11)): cr.add("Head", mesh.spike(head_pt(*a), head_pt(*b), r * HD, 4), clear_ice(seed=3), crease=1)
    D = Plates(51); f_ = tuple(HM @ E(0, .9, -.1)); up = HM @ E(0, .25, 1)
    for x, L in ((-.42, 1.05), (0, 1.35), (.42, 1.0)): D.add(head_pt(x, .75, .92), f_, up, L * HD, .30 * HD, -.10, tone=.3)
    for s in (-1, 1): D.add(head_pt(s * .95, .1, .15), HM @ E(s * .75, -.55, -.30), HM @ E(0, .2, 1), .95 * HD, .26 * HD, 0, tone=.2); D.add(head_pt(s * .72, .55, -.35), HM @ E(s * .15, .1, -1), HM @ E(s, 0, 0), 1.0 * HD, .36 * HD, .1, tone=.1)
    cr.add("Head", D.mesh(), D.paint(seed=9), crease=22)
    cr.add("Glow_Eyes", mesh.ball(head_pt(.75, 1.26, .17), E(.13, .19, .085) * HD, 7, 4, HM @ rot(-14, 0, 14)) + mesh.ball(head_pt(-.75, 1.26, .17), E(.13, .19, .085) * HD, 7, 4, HM @ rot(-14, 0, -14)), "eye", on="Head")
    G = Plates(61)
    for x, y, L in ((-.24, 1.45, .62), (.22, 1.6, .80), (0, 1.05, .85), (.10, 2.25, .42), (-.14, 2.05, .55)): G.add(head_pt(x, y, -.80), HM @ E(0, -1, -.62), HM @ E(0, 1, .1), L * HD, .24 * HD, .04, tone=.12)
    cr.add("Jaw", G.mesh(), G.paint(seed=10, frost=.95), crease=22)

    # ---- legs
    def limb(name, r0, r1, paint, **kw): a, b = j(name.replace("*", "Right")), j(kw.pop("to").replace("*", "Right")); cr.pair(name, lambda P: capsule(P, a, b, r0, r1), paint, flat=True, **kw)
    sock = hide_paint(lambda P: step(3.4, 2.4, P[:, 2]) * 1.2, pale="#c4b8a4", frost=.75, seed=12)
    limb("*FrontUpper", .95, .68, sock, to="*FrontLower", detail=.55); limb("*FrontLower", .68, .50, sock, to="*FrontHoof", detail=.5); limb("*HindUpper", 1.05, .68, sock, to="*HindLower", detail=.55); limb("*HindLower", .68, .50, sock, to="*HindHoof", detail=.5)
    for n in ("*FrontHoof", "*HindHoof"):
        c = j(n.replace("*", "Right")); cr.pair(n, hoof((c[0], c[1] - .05), .74, 1.05, .82, 4), ("claw", dict(base="#5d5563", deep="#241c2b", snow=.5)), crease=24); cr.pair(n, lambda P, c=c: capsule(P, c, c - v(0, 0, .35), .50, .52), sock, tris=60, flat=True)
        q = Plates(71 + len(n))
        for a in (-60, 0, 60, 130, 230): d = E(math.sin(math.radians(a)), math.cos(math.radians(a)), 0); q.add(c + d * .42 + E(0, 0, .35), d * .35 + E(0, 0, -1), d, .92, .34, .05, tone=.75)
        cr.pair(n, q.mesh(), q.paint(seed=13, frost=.8), crease=22)

    # ---- the crust on the hump and the crack in it
    ice = clear_ice(seed=5); at = lambda x, y, z, off=0: E(snap(chest, (x, y, z), off))
    crust = chunk(at(.05, -.30, 9.5), (1.05, 1.15, .62), 13, 3) + chunk(at(.95, -1.6, 8.9), (.62, 1.0, .45), 11, 5) + chunk(at(-.95, -1.5, 8.9), (.60, .95, .48), 11, 6) + chunk(at(.85, -2.8, 7.7), (.55, .75, .40), 10, 7) + chunk(at(-.90, -2.7, 7.7), (.58, .85, .38), 10, 8)
    cr.add("Chest", crust, ice, crease=1)
    zig = [(-.05, -1.05, .10), (.18, -1.45, .32), (-.16, -1.85, .42), (.20, -2.3, .46), (-.10, -2.75, .38), (.14, -3.2, .24), (.02, -3.65, .03)]; Rr = []
    for x, y, w in zig: p = at(x, y, 9.0 if y > -2.1 else 8.0); n = E(normal(chest, p)); Rr.append([p + n * .16 - E(w, 0, 0), p + n * .30, p + n * .16 + E(w, 0, 0), p - n * .25])
    cr.add("Weak_Hump", mesh.loft(Rr), VIOLET, on="Chest", crease=20, note="the violet crack in the hump, under the sheet of ice; it lies bare while the sheet is tipped forward")

    # ---- the sheet
    sp = sheet_paint(S, 2); cr.add("Slab", S.mesh(), sp, crease=1, uv=1.0)
    fl = [S.flake(1.9, 3.6, 1.9, 3, -.34, .40, .9), S.flake(-2.5, 6.6, 1.5, 5, -.28, .40, 1.2, tilt=(-3, 2)), S.flake(-.9, 9.0, 1.2, 8, -.20, .36, .9, tilt=(-4, 0)), S.flake(-2.2, 1.9, 1.5, 9, -.33, .34), S.flake(.4, -3.0, 1.5, 12, -.22, .34, tilt=(6, 0)), S.flake(-2.9, 9.4, 1.35, 21, .30, .55, 1.2, tilt=(5, 5)), S.flake(1.2, 9.6, 1.1, 22, .25, .60, 1.5, tilt=(-5, 3)), S.flake(3.3, -2.0, 1.2, 23, .30, .50, 1.1, tilt=(7, -5))]
    cr.add("Slab", join(fl), sp, crease=1); cr.add("Slab", chunk(E(HG) + E(0, .1, -.05), (1.25, 1.45, .55), 13, 14), clear_ice(seed=9), crease=1)
    ics = [icicle(S.put(x, u, -.05), L, .17 * (.8 + .4 * L), (0, .03), 4, i) for i, (x, u, L) in enumerate(((-3.35, 10.2, .55), (-2.2, 10.0, .95), (-1.45, 10.7, .5), (-.55, 10.4, .75), (.25, 9.7, 1.1), (1.25, 10.7, .55), (1.95, 9.5, .9), (2.5, 7.9, .6), (-4.0, 7.5, .5), (4.0, 6.7, .7)))]
    cr.add("Slab", join(ics), clear_ice("#b9dff0", "#6aa6cb", seed=10), crease=1)
    return cr
