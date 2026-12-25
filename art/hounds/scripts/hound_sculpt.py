"""Demon show-hounds of the Midnight Midway, sculpted in Blender axes (+Z up, facing +Y, studs)."""
import os, sys
Z_ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "zombies", "scripts"))
if Z_ not in sys.path: sys.path.insert(0, Z_)
from creature import *

SPAN = ((-2.2, -4.6, -.4), (2.2, 5.4, 6.0))
RUST = "#4a372e"


def mir(P, s):
    return P * np.array([s, 1, 1], F)


def P_(name, groups, on=None, role="body", uv=1.0, weak=False, note=""):
    return Piece(name, groups, on, role, uv, 1.7, weak, note, SPAN)


def lay(name, f, paint, lit=0):
    l = Layer(name, f, paint); l.lit = lit; return l


def iron(seed=0, base=RUST):
    def paint(P, N, c):
        col = np.repeat(hexrgb(base)[None], len(P), 0) * (.75 + .5 * fbm(P, 3.4, seed, 3))[:, None]
        col = stains(P, col, "#7d4526", 3.1, seed + 4, .50, .66, .7); col = stains(P, col, "#211c1b", 5.2, seed + 9, .52, .68, .7)
        return mix(col, hexrgb("#8e8379")[None], .55 * c["edge"])
    return paint


def hide(seed=0, base="#6d5d55", dark="#352b29", bruise="#7a4638", blotch="#93867a", extra=None, embers=.8, lines=.9, grime=0.0):
    """Charred leather: dark cracked scales, ash on the high spots, a few seams still smouldering."""
    def ex(P, N, c, col):
        ln = ridge(P, 1.55, seed + 71, 2); fine = ridge(P, 3.7, seed + 73, 2)
        col = mix(col, col * .42, step(.88, .97, fine) * .7)
        col = mix(col, hexrgb("#171110")[None], step(.90, .965, ln) * lines)
        if grime: col = mix(col, hexrgb("#2b2320")[None], grime * np.clip(1.15 - P[:, 2] / 3.2 + .7 * (fbm(P, 1.3, seed + 79, 3) - .5), 0, 1))
        hot = step(.945, .98, ln) * step(.50, .64, fbm(P, .9, seed + 75, 2))
        col = mix(col, hexrgb("#d2551c")[None], hot * embers)
        col = mix(col, hexrgb("#8d8377")[None], .45 * c["edge"] + .22 * step(.55, .75, fbm(P, 5, seed + 77, 2)) * np.clip(N[:, 2], 0, 1))
        return extra(P, N, c, col) if extra else col
    return skin(base, seed, dark, bruise, blotch, ex, vein=0)


# ------------------------------------------------------------------ joints shared by the four-legged rigs
def hound_joints(J):
    """J: Blender positions.  Order matters: parents first."""
    big = {"x": (-75, 75), "y": (-20, 20), "z": (-48, 48)}
    def q(name, parent, part, key, lim): return dict(name=name, parent=parent, part=part, pos=[round(float(x), 4) for x in crig.b2r(J[key])], limits=lim)
    out = [q("Root", None, "Chest", "root", {"x": (-40, 40), "y": (-180, 180), "z": (-90, 90)}),
           q("Spine", "Root", "Hips", "spine", {"x": (-25, 25), "y": (-18, 18), "z": (-15, 15)}),
           q("Neck", "Root", "Neck", "neck", {"x": (-35, 50), "y": (-35, 35), "z": (-20, 20)}),
           q("Head", "Neck", "Head", "head", {"x": (-40, 45), "y": (-35, 35), "z": (-25, 25)}),
           q("Jaw", "Head", "Jaw", "jaw", {"x": (-50, 6), "y": (-6, 6), "z": (-4, 4)}),
           q("Tail", "Spine", "Tail", "tail", {"x": (-40, 50), "y": (-45, 45), "z": (-20, 20)})]
    for s, n in ((-1, "Left"), (1, "Right")):
        for e, par in (("Front", "Root"), ("Hind", "Spine")):
            m = lambda k: np.array(J[e.lower() + k]) * np.array([s, 1, 1])
            for part, parent, k, lim in (("Upper", par, "1", big), ("Lower", n + e + "Upper", "2", {"x": (-100, 100), "y": (-5, 5), "z": (-5, 5)}), ("Paw", n + e + "Lower", "3", {"x": (-85, 85), "y": (-30, 30), "z": (-48, 48)})):
                out.append(dict(name=n + e + part, parent=parent, part=n + e + part, pos=[round(float(x), 4) for x in crig.b2r(m(k))], limits=lim))
    return out


# ------------------------------------------------------------------ shared limbs
def paw_sdf(Q, c, L=.62, W=.46, H=.30):
    """Heavy splayed paw: c = ankle joint; four fat toes, sole on z = 0."""
    x, y = c[0], c[1]
    d = ellipsoid(Q, (x, y + .16, H * .95), (W * .92, L * .85, H * 1.02))
    d = smin(d, capsule(Q, c, (x, y + .06, .30), .32, .34), .10)
    for i, (tx, ty) in enumerate(((-.31, .50), (-.11, .64), (.12, .64), (.32, .50))):
        d = smin(d, ellipsoid(Q, (x + tx * W / .46, y + ty * L / .62, .185), (.135, .22, .185)), .035)
    return smax(d, .004 - Q[:, 2], .02)


def claw_sdf(Q, c, L=.62, W=.46):
    x, y = c[0], c[1]; ds = []
    for tx, ty in ((-.31, .50), (-.11, .64), (.12, .64), (.32, .50)):
        a = v(x + tx * W / .46, y + ty * L / .62, .20)
        ds.append(capsule(Q, a + v(0, .10, .04), a + v(tx * .12, .36, -.135), .075, .022))
    return np.min(ds, 0)


def legs(parts, J, hidep, sh=(.52, .72, .92), th=(.50, .82, .92), fr=(.40, .33, .30), hr=(.34, .27, .25), extra=None, tris=(150, 104, 140, 150, 98, 126), pawL=(.62, .56), pawW=(.46, .42), pawH=(.30, .27)):
    f1, f2, f3, h1, h2, h3 = (v(*J[k]) for k in ("front1", "front2", "front3", "hind1", "hind2", "hind3"))
    for s, n in ((-1, "Left"), (1, "Right")):
        def fu(P, s=s):
            Q = mir(P, s); d = ellipsoid(Q, (f1[0] + .02, f1[1] - .02, f1[2] - .22), sh)
            d = smin(d, capsule(Q, f1, f2, fr[0] * 1.2, fr[0]), .15); d = smin(d, ellipsoid(Q, f2 * .55 + f1 * .45 + v(.10, -.16, 0), (.33, .42, .50)), .10)
            d = smin(d, capsule(Q, f1 + v(.28, .22, -.15), f2 + v(.10, .20, .25), .20, .14), .07); d = smin(d, capsule(Q, f1 + v(.20, -.38, -.35), f2 + v(.04, -.22, .10), .24, .16), .07)
            return smin(d, sphere(Q, f2, fr[0] * 1.10), .08) + folds(P, 11 + s, .04, (2.4, 2.4, 2.4))

        def fl(P, s=s):
            Q = mir(P, s); d = capsule(Q, f2, f3, fr[0] * .88, fr[1]); d = smin(d, ellipsoid(Q, f2 * .62 + f3 * .38 + v(.07, .10, 0), (.30, .33, .40)), .08); d = smin(d, capsule(Q, f2 + v(-.12, .16, -.25), f3 + v(-.10, .16, .05), .13, .09), .05)
            d = smin(d, ellipsoid(Q, f2 + v(0, -.27, .02), (.19, .24, .22)), .08); d = smin(d, sphere(Q, f3, fr[2] * 1.08), .06)
            return d + folds(P, 15 + s, .025, (2.5, 2.5, 2.5))

        def hu(P, s=s):
            Q = mir(P, s); d = ellipsoid(Q, (h1[0] + .04, h1[1] + .06, h1[2] - .42), th); d = smin(d, capsule(Q, h1, h2, .46, hr[0]), .15)
            d = smin(d, capsule(Q, h1 + v(.34, .10, -.30), h2 + v(.12, .06, .28), .22, .15), .07)
            return smin(d, sphere(Q, h2, hr[0] * 1.12), .08) + folds(P, 19 + s, .04, (2.4, 2.4, 2.4))

        def hl(P, s=s):
            Q = mir(P, s); d = capsule(Q, h2, h3, hr[0] * .90, hr[1]); d = smin(d, ellipsoid(Q, h2 * .6 + h3 * .4 + v(.02, -.08, .05), (.26, .30, .38)), .10)
            return smin(d, sphere(Q, h3 + v(0, -.10, .05), hr[2]), .06) + folds(P, 23 + s, .02, (2.5, 2.5, 2.5))

        def hp(P, s=s):
            Q = mir(P, s); a = v(h3[0], h3[1] + .22, .30)
            return smin(paw_sdf(Q, a, pawL[1], pawW[1], pawH[1]), capsule(Q, h3, a, hr[2], hr[2] * 1.02), .12)
        X = extra or {}
        def add(nm, f, t, claws=None, uv=1.0, vox=.04):
            ls = [lay("hide", f, hidep(nm))] + ([lay("claws", claws, flat("#2a211b", 5, .4, 5, .9, "#120e0c", .4))] if claws else [])
            ls += X.get(nm, []); parts[nm] = P_(nm, [Group("m", ls, t, vox)], uv=uv)
        add(n + "FrontUpper", fu, tris[0], vox=.05); add(n + "FrontLower", fl, tris[1])
        add(n + "FrontPaw", lambda P, s=s: paw_sdf(mir(P, s), f3, pawL[0], pawW[0], pawH[0]), tris[2], lambda P, s=s: claw_sdf(mir(P, s), f3, pawL[0], pawW[0]), vox=.034)
        add(n + "HindUpper", hu, tris[3], vox=.05); add(n + "HindLower", hl, tris[4])
        add(n + "HindPaw", hp, tris[5], lambda P, s=s: claw_sdf(mir(P, s), (h3[0], h3[1] + .22, .30), pawL[1], pawW[1]), vox=.034)


def tooth_row(rows, layer_f=None, col="#c8b88c", name="teeth"):
    """rows: (base xyz, tip xyz, half width, half depth) in Blender coordinates"""
    pcs, caps = [], []
    for a, b, w, dp in rows:
        a, b = v(*a), v(*b); ax = b - a; side = np.cross(ax, [0, 1, 0]); side = side / max(np.linalg.norm(side), 1e-6); o = np.cross(side, ax); o = o / max(np.linalg.norm(o), 1e-6)
        pcs.append(wedge(a, b, (w, dp), (w * .22, dp * .22), side, o)); caps.append((a, b, w))
    A = np.array([c[0] for c in caps]); B = np.array([c[1] for c in caps])
    f = lambda P: np.min([capsule(P, a, b, w * .9, w * .2) for a, b, w in caps], 0)

    def paint(P, N, c):
        t = np.zeros(len(P), F); best = np.full(len(P), 9, F)
        for a, b, w in caps:
            ab = b - a; u = np.clip((P - a) @ ab / (ab @ ab), 0, 1); d = length(P - a - u[:, None] * ab); m = d < best; best[m] = d[m]; t[m] = u[m]
        return stains(P, mix(np.repeat(hexrgb("#4d3420")[None], len(P), 0), hexrgb(col)[None], step(.1, .6, t)), "#40301c", 9, 8, .5, .7, .5)
    l = lay(name, f, paint, .5); return shells(name, pcs, l)


# ================================================================== 1. CINDERJOWL
def cinderjowl():
    """Barrel-chested mastiff: split iron muzzle, rotten ruff, collar with a snapped chain, molten core burst through the withers."""
    J = dict(root=(0, .35, 2.75), spine=(0, -.40, 2.86), neck=(0, 1.55, 3.12), head=(0, 2.62, 3.02), jaw=(0, 2.98, 2.72), tail=(0, -2.50, 3.05),
             front1=(.95, 1.15, 3.12), front2=(1.08, .52, 1.88), front3=(1.09, 1.12, .62), hind1=(.77, -1.50, 2.95), hind2=(.88, -.92, 1.78), hind3=(.84, -1.95, .92))
    parts = {}
    HC, HS = v(0, 3.16, 3.05), 1.17                       # head-local units are scaled up

    # ---- body masses
    def chest0(P):
        d = ellipsoid(P, (0, .92, 2.72), (1.20, 1.42, 1.26)); d = smin(d, ellipsoid(P, (0, .95, 3.55), (.88, 1.00, .78)), .35)
        d = smin(d, ellipsoid(P, (0, 1.55, 2.25), (.78, .80, .80)), .25)
        for sx in (-1, 1):
            for i in range(4):                                   # heavy rib shadows
                y = -.15 + .30 * i; d = d + .035 * np.exp(-((P[:, 1] - y - .25 * (P[:, 2] - 2.6)) / .07) ** 2) * step(.6, .95, sx * P[:, 0]) * step(3.4, 3.0, P[:, 2])
        d = smin(smax(d, -.75 - P[:, 1], .3), ellipsoid(P, (0, -.40, 2.86), (.88, 1.0, .92)), .28); return d + folds(P, 3, .05, (1.8, 1.8, 1.8))
    core_c = v(0, 1.02, 4.12)
    crater = lambda P: ellipsoid(P, core_c + v(0, 0, .10), (.50, .60, .42))

    def chest(P):
        d = chest0(P); a = np.arctan2(P[:, 1] - core_c[1], P[:, 0]); r = length((P - core_c)[:, :2] / v(1, 1.2)[:2])
        lip = ellipsoid(P, core_c + v(0, 0, -.10), (.72, .84, .34)) + .06 * np.sin(a * 7 + 2 * noise(P, 2, 4)) + folds(P, 8, .08, (4, 4, 4))
        d = smin(d, lip, .10); d = sub(d, crater(P) + folds(P, 9, .05, (5, 5, 5)), .03)
        return np.minimum(d + .05 * np.exp(-(np.maximum(cr1(P), 0) / .07) ** 2), 9)
    segs = grow_cracks(chest0, (.42, 1.75, 3.62), (.5, .9, -1), 6, .34, 3, .5, .075) + grow_cracks(chest0, (-.40, 1.70, 3.62), (-.6, .8, -1), 6, .34, 11, .5, .075) \
        + grow_cracks(chest0, (.62, .55, 3.75), (.7, -.6, -.7), 5, .34, 21, .5, .07) + grow_cracks(chest0, (-.62, .6, 3.75), (-.7, -.7, -.6), 5, .34, 29, .5, .07)
    cr1 = seg_sdf(segs)
    hidep = lambda nm: hide(sum(map(ord, nm)) % 50)
    halo = lambda P: np.minimum(cr1(P), ellipsoid(P, core_c, (.60, .72, .45)))
    parts["Chest"] = P_("Chest", [Group("m", [lay("hide", chest, ember_halo(halo, hide(1), .24))], 372, .05)])
    parts["Glow_ChestCracks"] = P_("Glow_ChestCracks", [Group("m", [glow_layer("glow", lambda P: smax(cr1(P), chest0(P) - .012, .01), 5)], 190, .03, 60)], "Chest", "glow", .7)

    def core(P):
        d = ellipsoid(P, core_c + v(0, 0, -.06), (.44, .54, .30)); return d + .05 * np.sin(6 * P[:, 0] + 9 * noise(P, 2.5, 3)) + folds(P, 17, .06, (4.5, 4.5, 4.5))
    parts["Glow_WeakSpot_Core"] = P_("Glow_WeakSpot_Core", [Group("m", [glow_layer("glow", core, 9)], 110, .04, 50)], "Chest", "glow", 1.2, True, "Molten core on top of the withers, visible above the low head from the front")

    def hips0(P):
        d = ellipsoid(P, (0, -1.35, 2.72), (1.02, 1.42, 1.02)); d = smin(d, ellipsoid(P, (0, -.40, 2.86), (.86, 1.0, .90)), .3); d = smin(d, ellipsoid(P, (0, -1.7, 3.10), (.80, .95, .62)), .25)
        return d + folds(P, 5, .045, (1.7, 1.7, 1.7))

    def hem(P):
        x = np.abs(P[:, 0]); y = P[:, 1]; saw = np.abs((((y * 1.5 + .4 * np.sign(P[:, 0])) % 1) * 2) - 1)
        return 2.42 + .30 * saw + .35 * (noise(np.stack([np.sign(P[:, 0]) * 3, y * 1.4, 0 * y], 1), 1, 31) - .5)
    end = lambda P: np.maximum(P[:, 1] - (-.52 + .12 * np.sin(P[:, 0] * 7)), -2.45 + .20 * np.sin(P[:, 0] * 6 + 1) - P[:, 1])
    tear = lambda P: ellipsoid(P, (.72, -1.25, 3.10), (.34, .40, .30), rot(0, 40, 0)) + folds(P, 6, .12, (4, 4, 4))
    blanket = lambda P: sub(smax(hips0(P) - .075 + folds(P, 33, .03, (3, 3, 3)), np.maximum(hem(P) - P[:, 2], end(P)), .02), tear(P), .02)

    def blanketp(P, N, col):
        band = hem(P) - P[:, 2]; col = mix(col, hexrgb("#8c6d33")[None], step(-.30, -.27, band) * 1.0)
        col = mix(col, hexrgb("#4a2320")[None], step(.03, .01, np.abs(band + .30)))
        q = np.stack([P[:, 1] + 1.42, np.hypot(P[:, 0], (P[:, 2] - 2.6) * .0) * np.sign(P[:, 0])], 1); a = np.arctan2(q[:, 1], q[:, 0]); r = length(q)
        star = step(.02, -.02, r * (1 - .38 * np.cos(5 * a)) - .33) * (P[:, 2] > 3.2)
        dia = np.abs((P[:, 1] * 1.6) % 1 - .5) + np.abs((P[:, 2] * 1.3 + .1) % 1 - .5); col = mix(col, col * .62, step(.27, .24, dia) * .8 * (star < .5))
        return mix(col, hexrgb("#a68a4a")[None], star * .85)
    segs2 = grow_cracks(hips0, (.75, -.75, 2.45), (0, -1, -.5), 5, .34, 41, .5, .065) + grow_cracks(hips0, (-.75, -.75, 2.45), (0, -1, -.4), 5, .34, 43, .5, .065)
    cr2 = seg_sdf(segs2)
    parts["Hips"] = P_("Hips", [Group("m", [lay("hide", lambda P: hips0(P) + .05 * np.exp(-(np.maximum(cr2(P), 0) / .07) ** 2), ember_halo(cr2, hide(2), .22)),
                                            lay("blanket", blanket, cloth("#823530", 51, pattern=blanketp, stain="#2b1d18", stain_amt=.8, mould=.4))], 348, .045)])
    parts["Glow_HipCracks"] = P_("Glow_HipCracks", [Group("m", [glow_layer("glow", lambda P: smax(cr2(P), hips0(P) - .012, .01), 6)], 100, .03, 60)], "Hips", "glow", .7)

    # ---- neck, ruff, collar, chain
    def neck0(P):
        d = chain(P, [(0, 1.30, 3.10), (0, 2.15, 3.12), (0, 2.78, 3.00)], [1.02, .88, .60], .2); d = smin(d, ellipsoid(P, (0, 1.9, 3.6), (.60, .85, .45)), .25)
        return d + .035 * np.sin(P[:, 1] * 15 + 3 * noise(P, 1.5, 7)) * step(1.7, 2.2, P[:, 1]) + folds(P, 7, .04, (2, 2, 2))

    def ruffc(P):
        q = P - v(0, 2.02, 3.08); a = np.arctan2(q[:, 2], q[:, 0]); r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2); return q, a, r

    def ruff(P):
        q, a, r = ruffc(P); k = np.stack([np.cos(a), np.sin(a), 0 * a], 1).astype(F)
        y = (.10 + .30 * step(.9, 1.45, r)) + np.sin(a * 12 + .6 * np.sin(3 * a)) * (.03 + .20 * step(.85, 1.4, r)); R1 = 1.47 - .42 * step(.60, .76, noise(k, 2.2, 90)) - .10 * noise(k, 6, 91)
        return smax(smax(np.abs(q[:, 1] - y) * .70 - .042, r - R1, .03), .70 - r, .03)

    def ruffp(P, N, col):
        q, a, r = ruffc(P); col = mix(col, hexrgb("#823530")[None], step(1.17, 1.24, r + .08 * (noise(P, 4, 4) - .5)) * .85); return mix(col, col * .45, step(1.05, .85, r))
    parts["Neck"] = P_("Neck", [Group("m", [lay("hide", neck0, hide(4))], 190, .05),
                                Group("ruff", [lay("ruff", ruff, cloth("#a19476", 61, pattern=ruffp, stain="#3a2c1e", stain_amt=.9, mould=.5))], 205, .035, 50)])

    CH = [(0, 2.08, 1.80), (.02, 2.12, 1.55), (-.02, 2.10, 1.30)]

    def collar(P):
        d = smax(neck0(P) - .13, np.abs(P[:, 1] - 1.66 + .10 * (P[:, 2] - 3)) - .17, .03)
        return np.minimum(d, torus(P, (0, 1.98, 2.02), .17, .055, rot(0, 90, 0)))
    parts["Armor_Collar"] = P_("Armor_Collar", [Group("m", [lay("iron", collar, iron(3)), lay("studs", lambda P: np.min([sphere(P, (np.cos(a) * 1.10, 1.70 - .10 * np.sin(a) * 1.1, 3.10 + np.sin(a) * 1.10), .10) for a in np.radians((20, 55, 90, 125, 160))], 0), iron(4, "#8a7f74"))], 130, .035, 45), shells("chain", hang(CH, .17, .115, .042, nu=6), lay("iron", links_sdf(CH, .17, .1, .04), iron(12)))], "Neck", "armor")

    # ---- head
    H = lambda P: (P - HC) / HS
    hw = lambda x, y, z: tuple(v(x, y, z) * HS + HC)
    def head0(P):
        h = H(P); d = ellipsoid(h, (0, -.02, .08), (.64, .66, .52)); d = smin(d, box(h, (0, .62, -.06), (.37, .50, .29), .22), .16)
        for sx in (-1, 1):
            d = smin(d, ellipsoid(h, (sx * .52, .02, -.14), (.27, .40, .36)), .12)              # jaw muscle
            d = smin(d, ellipsoid(h, (sx * .32, .62, -.32), (.15, .40, .27), rot(0, sx * -10, 0)), .08)   # hanging jowl
            d = sub(d, ellipsoid(h, (sx * .335, .53, .15), (.16, .20, .12), rot(0, sx * 16, 0)), .06)
            d = smin(d, chain(h, [(sx * .60, .18, .28), (sx * .40, .42, .35), (sx * .12, .56, .24)], [.10, .125, .09]), .06)
        d = smin(d, ellipsoid(h, (0, 1.10, .06), (.19, .12, .14)), .05)
        for sx in (-1, 1): d = sub(d, ellipsoid(h, (sx * .085, 1.21, .03), (.045, .06, .05)), .02)
        d = d + .022 * np.sin(h[:, 1] * 34 + 4 * np.abs(h[:, 0])) * step(.55, .75, h[:, 1]) * step(1.05, .92, h[:, 1]) * step(-.05, .12, h[:, 2])
        d = sub(d, box(h, (0, .60, -.52), (.23, .62, .27), .1), .05)                               # roof of the mouth
        return d + folds(P, 13, .03, (3, 3, 3))

    def ears(P):
        h = H(P); a = chain(h, [(-.48, -.12, .42), (-.74, -.20, .60), (-.92, -.05, .36), (-.95, .02, .10)], [.15, .15, .12, .03], .06); a = smax(a, np.abs((h - v(-.80, -.12, .4)) @ v(.35, -.90, .25)) - .075, .04)
        b = chain(h, [(.48, -.12, .42), (.68, -.22, .66), (.78, -.26, .80)], [.16, .12, .04], .06); return np.minimum(a, sub(b, sphere(h, (.80, -.14, .62), .10), .02)) + folds(P, 14, .03, (5, 5, 5))

    def headp(P, N, c, col):
        h = H(P)
        for sx in (-1, 1): col = mix(col, hexrgb("#1c1412")[None], np.exp(-(np.maximum(length((h - v(sx * .335, .50, .15)) / v(1.1, 1.3, .9)) - .10, 0) / .09) ** 2) * .9); col = mix(col, hexrgb("#b5401a")[None], np.exp(-(np.maximum(length((h - v(sx * .335, .50, .15)) / v(1.1, 1.3, .9)) - .11, 0) / .035) ** 2) * .8)
        col = mix(col, hexrgb("#1d1716")[None], step(1.0, 1.10, h[:, 1]) * step(-.12, -.02, h[:, 2]) * .85)
        return mix(col, hexrgb("#3a1713")[None], step(-.22, -.34, h[:, 2]) * step(.32, .20, np.abs(h[:, 0])) * .9)
    up = []
    for sx in (-1, 1):
        up += [(hw(sx * .255, 1.00, -.20), hw(sx * .28, 1.05, -.62), .082, .088), (hw(sx * .10, 1.05, -.20), hw(sx * .105, 1.08, -.40), .058, .058)]
        up += [(hw(sx * .29, y, -.26), hw(sx * .30, y, -.26 - l), .064, .088) for y, l in ((.72, .24), (.48, .20))]
    parts["Head"] = P_("Head", [Group("m", [lay("hide", head0, hide(6, extra=headp)), lay("ears", ears, hide(7))], 445, .034, focus=lambda P: step(3.2, 3.6, P[:, 1])), tooth_row(up)], uv=1.7)
    eyes = lambda P: np.min([ellipsoid(H(P), (sx * .335, .455, .14), (.120, .115, .095)) for sx in (-1, 1)], 0)
    parts["Glow_Eyes"] = P_("Glow_Eyes", [Group("m", [glow_layer("glow", eyes, 7, lambda P, N, c: mix(np.repeat(hexrgb("#ff9a2e")[None], len(P), 0), hexrgb("#fff0b0")[None], step(.62, .30, np.abs(H(P)[:, 0].__abs__() - .335) / .10)))], 60, .022, 80)], "Head", "glow", 1.2)
    parts["Glow_Throat"] = P_("Glow_Throat", [Group("m", [glow_layer("glow", lambda P: ellipsoid(H(P), (0, .26, -.36), (.25, .38, .14)) + folds(P, 3, .03, (6, 6, 6)), 8)], 46, .035, 60)], "Head", "glow", 1.0)

    JC = v(*J["jaw"])
    def jaw(P):
        h = H(P); d = chain(h, [(-.44, -.12, -.33), (-.40, .40, -.60), (-.21, .98, -.62), (.21, .98, -.62), (.40, .40, -.60), (.44, -.12, -.33)], [.15, .15, .125, .125, .15, .15], .08)
        d = smin(d, ellipsoid(h, (0, .45, -.68), (.38, .60, .115)), .08); d = smin(d, ellipsoid(h, (0, 1.02, -.66), (.20, .13, .13)), .05); return d + folds(P, 16, .03, (3, 3, 3))
    lo = []
    for sx in (-1, 1):
        lo += [(hw(sx * .285, .90, -.57), hw(sx * .41, 1.02, -.04), .094, .100), (hw(sx * .12, 1.00, -.57), hw(sx * .12, 1.03, -.37), .058, .058), (hw(sx * .33, .58, -.55), hw(sx * .34, .58, -.35), .064, .088)]
    parts["Jaw"] = P_("Jaw", [Group("m", [lay("hide", jaw, hide(8, extra=lambda P, N, c, col: mix(col, hexrgb("#43201a")[None], step(-.60, -.52, H(P)[:, 2]) * step(.30, .20, np.abs(H(P)[:, 0])) * (N[:, 2] > .3) * .9)))], 150, .035), tooth_row(lo)], uv=1.4)

    def cage(P):
        h = H(P); b = head0(P); x, y, z = h[:, 0], h[:, 1], h[:, 2]
        d = smax(b - .085, np.abs(y - .33 - .10 * z) - .060, .015); d = smax(d, -.24 - z, .02)
        r2 = smax(smax(b - .085, np.abs(y - .84) - .055, .015), -.30 - z, .02); top = smax(smax(b - .080, np.abs(x) - .065, .015), np.maximum(y - .92, .02 - y), .02)
        side = smax(smax(b - .080, np.abs(z + .10) - .055, .015), np.maximum(y - 1.0, .02 - y) * 1.0, .02)
        d = np.min([d, r2, top, side], 0)
        bars = [chain(h, [(-.47, .86, -.26), (-.50, 1.14, -.34), (-.42, 1.36, -.52)], [.055, .05, .045]), chain(h, [(.46, .86, -.26), (.60, 1.02, -.38), (.80, 1.06, -.40)], [.055, .05, .045]), chain(h, [(0, .94, .24), (-.04, 1.24, .30), (-.10, 1.42, .12)], [.055, .05, .045])]
        return np.min([d] + bars, 0)
    parts["Armor_Muzzle"] = P_("Armor_Muzzle", [Group("m", [lay("iron", cage, iron(11))], 270, .028, 50)], "Head", "armor", 1.1)

    parts["Tail"] = P_("Tail", [Group("m", [lay("hide", lambda P: chain(P, [(0, -2.35, 3.05), (0, -2.85, 3.02), (0, -3.20, 2.72)], [.30, .20, .10], .06) + folds(P, 9, .05, (4, 4, 4)), hide(9)),
                                            lay("rag", lambda P: smax(sphere(P, (0, -2.90, 2.98), .27) + folds(P, 10, .10, (5, 5, 5)), np.abs(P[:, 1] + 2.90) - .09), cloth("#823530", 52, stain="#2b1d18"))], 70, .035)])
    legs(parts, J, hidep)
    return parts, J, dict(title="Cinderjowl", check="Head and muzzle point +Y. The LEFT ear (-X) flops down, the RIGHT ear (+X) is a cropped stub. Blanket tear is on the RIGHT flank (+X).",
                          colors={"hide": "#6d5d55", "ember": "#ff8a2a", "iron": RUST, "blanketRed": "#823530", "trimMustard": "#8c6d33", "ruff": "#a19476"}, motion=dict(down=(-8, 3)))


# ================================================================== 2. STAKEJAW
def rope_paint(a_of, seed=0, base="#8a7550"):
    """Twisted rope: a_of(P) -> distance along the rope."""
    def paint(P, N, c):
        t = a_of(P); col = np.repeat(hexrgb(base)[None], len(P), 0) * (.70 + .5 * noise(P, 6, seed))[:, None]
        col = mix(col, hexrgb("#3a2d1c")[None], step(.62, .30, np.abs(((t * 4.2) % 1) - .5) * 2) * .7); return stains(P, col, "#2a2018", 2.5, seed + 3, .5, .7, .8)
    return paint


def stakejaw():
    """Humped tent-puller: stakes hammered into a towering shoulder hump, low broad hyena-dog head in a bear trap, rotten jester hood, blazing throat sac."""
    J = dict(root=(0, .30, 2.95), spine=(0, -.45, 2.78), neck=(0, 1.62, 3.05), head=(0, 2.62, 2.92), jaw=(0, 2.98, 2.50), tail=(0, -2.35, 2.55),
             front1=(1.00, 1.05, 3.50), front2=(1.12, .55, 2.05), front3=(1.10, 1.08, .66), hind1=(.68, -1.50, 2.45), hind2=(.80, -1.00, 1.50), hind3=(.78, -1.90, .80))
    parts = {}; HC, HS = v(0, 3.16, 2.80), 1.26
    BASE, DARK, BRU, BLO, HOT = "#746a5e", "#332b27", "#66403a", "#968a77", dict(hot="#ffd9a0", mid="#ff5a26", cool="#a01c12")
    hidep = lambda nm, extra=None: hide(60 + (sum(map(ord, nm)) if isinstance(nm, str) else nm) % 50, BASE, DARK, BRU, BLO, extra, embers=.6, lines=.55, grime=.75)
    em = lambda s: (lambda P, N, c: ember(P, N, c, s, **HOT))

    def chest0(P):
        d = ellipsoid(P, (0, .72, 3.02), (1.20, 1.42, 1.28)); d = smin(d, ellipsoid(P, (0, .62, 3.95), (.92, 1.20, .92), rot(14, 0, 0)), .30); d = smin(d, ellipsoid(P, (0, 1.45, 2.75), (.95, .80, .90)), .25)
        for sx in (-1, 1):
            for i in range(4):
                y = -.45 + .30 * i; d = d + .05 * np.exp(-((P[:, 1] - y - .25 * (P[:, 2] - 2.6)) / .075) ** 2) * step(.45, .85, sx * P[:, 0]) * step(3.3, 2.9, P[:, 2])
        sp = np.min([ellipsoid(P, (0, y, z), (.13, .15, .17)) for y, z in ((1.45, 4.35), (1.02, 4.72), (.55, 4.86), (.08, 4.76), (-.34, 4.42))], 0)   # knuckled spine
        d = smin(d, sp, .10); d = smin(smax(d, -.80 - P[:, 1], .3), ellipsoid(P, (0, -.45, 2.78), (.78, .92, .84)), .32); return d + folds(P, 103, .055, (1.8, 1.8, 1.8))
    STK = [((.36, .95, 4.62), (.62, 1.18, 5.28)), ((-.46, .60, 4.66), (-.82, .72, 5.24)), ((.50, .05, 4.52), (.86, -.18, 5.14)), ((-.30, -.22, 4.44), (-.44, -.62, 5.10)), ((-.74, 1.12, 4.12), (-1.18, 1.42, 4.66))]
    segs = []
    for i, (a, b) in enumerate(STK[:4]): segs += grow_cracks(chest0, a, (a[0], (-1) ** i * .5, -.9), 4, .33, 130 + i, .5, .07)
    segs += grow_cracks(chest0, (1.10, .10, 3.0), (.1, -.9, -.5), 4, .32, 141, .5, .065) + grow_cracks(chest0, (-1.10, .10, 3.0), (-.1, -.9, -.5), 4, .32, 143, .5, .065)
    cr1 = seg_sdf(segs)
    chest = lambda P: chest0(P) + .05 * np.exp(-(np.maximum(cr1(P), 0) / .07) ** 2)

    def stake(a, b):
        a, b = v(*a), v(*b); ax = unit((b - a)[None])[0]; s = unit(np.cross(ax, v(0, 1, .2))[None])[0]; o = np.cross(s, ax); a = a - ax * .30
        return [wedge(a, b, (.075, .075), (.095, .095), s, o), wedge(b - ax * .02, b + ax * .09, (.16, .16), (.135, .135), s, o)]

    def stakep(P, N, c):
        t = np.min([length(P - v(*b)) for _, b in STK], 0); col = iron(107, "#4d4038")(P, N, c); col = mix(col, hexrgb("#a09688")[None], step(.24, .10, t) * .55); return mix(col, hexrgb("#c2461a")[None], step(.50, .85, t) * .7)
    ROPE = [tuple(v(*b) - .12 * unit((v(*b) - v(*a))[None])[0]) for a, b in STK]; rp = [ROPE[4], (-1.0, 1.02, 4.72), ROPE[1], (0, .70, 4.98), ROPE[0], (.62, .50, 4.88), ROPE[2], (.22, -.38, 4.72), ROPE[3]]
    ropef = lambda P: np.minimum(chain(P, rp, [.06] * 9), chain(P, [ROPE[3], (-.86, -.66, 4.36), (-1.06, -.72, 3.74)], [.06, .06, .05]))
    parts["Chest"] = P_("Chest", [Group("m", [lay("hide", chest, ember_halo(cr1, hidep(1), .24))], 345, .05), shells("stakes", sum((stake(a, b) for a, b in STK), []), lay("iron", lambda P: np.min([capsule(P, v(*a), v(*b), .08, .09) for a, b in STK], 0), stakep)),
                                  Group("rope", [lay("rope", ropef, rope_paint(lambda P: P[:, 0] + P[:, 1] * .6, 108))], 80, .034, 60)])
    parts["Glow_ChestCracks"] = P_("Glow_ChestCracks", [Group("m", [glow_layer("glow", lambda P: smax(cr1(P), chest0(P) - .012, .01), 5, em(105))], 144, .03, 60)], "Chest", "glow", .7)

    def hips0(P):
        d = ellipsoid(P, (0, -1.40, 2.42), (.86, 1.20, .80)); d = smin(d, ellipsoid(P, (0, -.45, 2.78), (.76, .92, .82)), .35); d = smin(d, ellipsoid(P, (0, -1.6, 2.72), (.60, .85, .48)), .22)
        d = smin(d, np.min([ellipsoid(P, (0, y, z), (.11, .14, .15)) for y, z in ((-.72, 3.62), (-1.10, 3.40), (-1.48, 3.24), (-1.86, 3.06))], 0), .10); return d + folds(P, 105, .05, (1.8, 1.8, 1.8))
    cr2 = seg_sdf(grow_cracks(hips0, (.70, -.80, 2.6), (.1, -1, -.2), 4, .32, 151, .5, .06) + grow_cracks(hips0, (-.70, -.80, 2.6), (-.1, -1, -.2), 4, .32, 153, .5, .06))
    parts["Hips"] = P_("Hips", [Group("m", [lay("hide", lambda P: hips0(P) + .05 * np.exp(-(np.maximum(cr2(P), 0) / .07) ** 2), ember_halo(cr2, hidep(2), .22))], 204, .05)])
    parts["Glow_HipCracks"] = P_("Glow_HipCracks", [Group("m", [glow_layer("glow", lambda P: smax(cr2(P), hips0(P) - .012, .01), 6, em(106))], 84, .03, 60)], "Hips", "glow", .7)

    # ---- neck: throat sac (weak spot) under a rope mane
    sac0 = lambda P: smin(ellipsoid(P, (0, 2.24, 2.12), (.56, .74, .50), rot(14, 0, 0)), ellipsoid(P, (0, 1.75, 2.10), (.44, .46, .42)), .15)

    def neck0(P):
        d = chain(P, [(0, 1.35, 3.12), (0, 2.05, 3.06), (0, 2.80, 2.88)], [1.12, .92, .62], .2); d = smin(d, ellipsoid(P, (0, 1.75, 3.72), (.62, .85, .48), rot(-18, 0, 0)), .25)
        return d + .04 * np.sin((P[:, 1] - .3 * P[:, 2]) * 13 + 3 * noise(P, 1.5, 107)) * step(1.7, 2.2, P[:, 1]) + folds(P, 107, .04, (2, 2, 2))
    neck = lambda P: sub(neck0(P), sac0(P) - .035 + folds(P, 109, .05, (4, 4, 4)), .05)
    strands = []
    for i, y in enumerate((1.55, 1.95, 2.35)):
        for sx in (-1, 1):
            q = snap(neck0, (sx * .18, y, 4.3 - .35 * (y - 1.5))); strands.append((sx, [q + v(-sx * .12, 0, .05), snap(neck0, q + v(sx * .55, .06, -.35)) + v(sx * .06, 0, 0), snap(neck0, q + v(sx * .95, .12, -1.00)) + v(sx * .07, 0, 0), snap(neck0, q + v(sx * .95, .12, -1.00)) + v(sx * .10, .04 * (i - 1), -.62 - .14 * ((i + (sx > 0)) % 3))]))
    manef = lambda P: np.min([chain(P, pts, [.13, .125, .11, .075], .03) for _, pts in strands], 0) + folds(P, 119, .03, (6, 6, 6))
    parts["Neck"] = P_("Neck", [Group("m", [lay("hide", neck, ember_halo(lambda P: sac0(P), hidep(4), .26))], 210, .05), Group("mane", [lay("rope", manef, rope_paint(lambda P: P[:, 2] * 1.1 + P[:, 1] * .5, 110))], 176, .04, 60)])

    def sacp(P, N, c):
        col = ember(P, N, c, 111, **HOT); w = ridge(P, 1.9, 112, 2); return mix(col, hexrgb("#5a120d")[None], step(.80, .95, w) * .75)
    parts["Glow_WeakSpot_Throat"] = P_("Glow_WeakSpot_Throat", [Group("m", [glow_layer("glow", lambda P: smax(sac0(P) + folds(P, 113, .06, (3, 3, 3)), 1.35 - P[:, 1], .05), 9, sacp)], 110, .045, 50)], "Neck", "glow", 1.1, True, "Swollen glowing throat sac under the neck; hidden behind the low head from the front, wide open whenever the head rears (lunge wind-up, howl)")

    # ---- head: broad dog skull with a steep forehead, short deep muzzle, big nose pad, torn upright ears
    H = lambda P: ((P - HC) / HS) @ rot(-7, 0, 0); RI = rot(-7, 0, 0)
    hw = lambda x, y, z: tuple((RI @ v(x, y, z)) * HS + HC)
    def head0(P):
        h = H(P); d = ellipsoid(h, (0, -.06, .12), (.56, .56, .46)); d = smin(d, ellipsoid(h, (0, .14, .33), (.40, .29, .26)), .10)         # skull, forehead
        d = smin(d, box(h, (0, .64, -.05), (.30, .50, .27), .20), .11); d = smin(d, ellipsoid(h, (0, 1.13, .13), (.215, .13, .16)), .04)       # deep muzzle, nose pad
        for sx in (-1, 1):
            d = smin(d, ellipsoid(h, (sx * .46, .02, -.12), (.25, .38, .32)), .12); d = smin(d, ellipsoid(h, (sx * .27, .66, -.24), (.14, .38, .20), rot(0, sx * -8, 0)), .07)          # cheek, jowl
            d = smin(d, chain(h, [(sx * .54, .16, .30), (sx * .36, .40, .36), (sx * .12, .46, .27)], [.09, .12, .08]), .05)                       # brow
            d = sub(d, ellipsoid(h, (sx * .325, .49, .17), (.15, .18, .11), rot(0, sx * 16, 0)), .05); d = sub(d, ellipsoid(h, (sx * .095, 1.25, .12), (.05, .07, .055)), .02)
        d = sub(d, box(h, (0, 1.20, .02), (.012, .10, .12), .01), .03)
        d = d + .022 * np.sin(h[:, 1] * 32 + 3 * np.abs(h[:, 0])) * step(.55, .72, h[:, 1]) * step(1.0, .9, h[:, 1]) * step(0, .12, h[:, 2]); d = sub(d, box(h, (0, .56, -.50), (.20, .60, .24), .08), .05); return d + folds(P, 114, .03, (3, 3, 3))

    def ear(h, sx):
        a, b = v(sx * .36, -.02, .46), v(sx * .70, -.20, 1.26); u = np.clip((h - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); q = h - a - u[:, None] * (b - a); ax = unit(np.array([v(sx * .75, .55, -.22)]))[0]; n = unit(np.cross(ax, b - a)[None])[0]
        t = (h - a) @ unit((b - a)[None])[0]; end_ = np.maximum(-.10 - t, t - length((b - a)[None])[0] + .03); w = .30 * (1 - u) ** .70 + .02; d = np.maximum(np.abs(q @ ax) - w, np.abs(q @ n + .25 * (q @ ax) ** 2 / .3) - (.095 - .045 * u)); return smax(d, end_, .02)

    def ears(P):
        h = H(P); L_, R_ = ear(h, -1), ear(h, 1)
        L_ = sub(L_, ellipsoid(h, (-.80, .02, .92), (.17, .30, .13), rot(0, 30, 0)), .015); L_ = sub(L_, sphere(h, (-.38, -.16, 1.02), .10), .015)       # two bites out of the left ear
        R_ = smax(R_, (h - v(.60, -.10, 1.00)) @ unit(np.array([v(.55, .35, .75)]))[0] + .05 * np.sin(h[:, 0] * 40), .015); return np.minimum(L_, R_) + folds(P, 117, .02, (6, 6, 6))        # right ear torn off short

    # rotten jester hood behind the ears: two drooping horns with bells
    HORN = [[(-.28, -.34, .34), (-.74, -.46, .44), (-1.02, -.40, .12), (-1.08, -.26, -.26)], [(.28, -.34, .34), (.68, -.58, .50), (1.00, -.82, .30), (1.10, -.88, -.10)]]

    def hood(P):
        h = H(P); d = smax(smin(ellipsoid(h, (0, -.14, .13), (.62, .54, .52)), ellipsoid(h, (0, -.45, .02), (.60, .40, .52)), .1), np.maximum(h[:, 1] + .02 - .09 * np.abs(((h[:, 0] * 3.2) % 1) * 2 - 1), -.12 - h[:, 2] + .10 * np.sin(h[:, 1] * 11)), .03)
        for q in HORN: d = smin(d, chain(h, q, [.27, .22, .15, .075], .06), .08)
        return d + folds(P, 115, .06, (4, 4, 4))
    split = lambda h: h[:, 0] + .05 * np.sin(h[:, 1] * 9)

    def hoodp(P, N, col):
        h = H(P); teal = hexrgb("#3b7f79")[None] * (col / np.maximum(hexrgb("#c0923a")[None], .05)).mean(1, keepdims=True).clip(.4, 1.3); s = np.abs(h[:, 0]); band = ((s * 3.0 + h[:, 1] * 1.2) % 1) < .5
        return mix(np.where((split(h) < 0)[:, None], teal, col), hexrgb("#241a14")[None], (band & (s > .55)) * .55)
    bells = [lay("bells", lambda P: np.min([sphere(H(P), (q[3][0], q[3][1] + .02, q[3][2] - .11), .115) for q in HORN], 0), iron(116, "#8a6a2c"))]

    def headp(P, N, c, col):
        h = H(P)
        for sx in (-1, 1):
            q = length((h - v(sx * .325, .47, .17)) / v(1.1, 1.3, .9)); col = mix(col, hexrgb("#1a1110")[None], np.exp(-(np.maximum(q - .10, 0) / .09) ** 2) * .9)
        col = mix(col, hexrgb("#151011")[None], step(1.02, 1.08, h[:, 1]) * step(-.10, -.04, h[:, 2]) * .92); return mix(col, hexrgb("#40151a")[None], step(-.16, -.26, h[:, 2]) * step(.28, .18, np.abs(h[:, 0])) * .9)
    up = [(hw(sx * .22, y, -.20), hw(sx * .235, y, -.20 - l), .055, .075) for sx in (-1, 1) for y, l in ((1.00, .28), (.70, .20))]
    parts["Head"] = P_("Head", [Group("m", [lay("hide", head0, hidep(6, headp)), lay("ears", ears, hidep(7, lambda P, N, c, col: mix(col, hexrgb("#5a2a26")[None], step(.2, .6, N[:, 1]) * .55)))], 372, .034, focus=lambda P: step(3.2, 3.6, P[:, 1])), Group("hood", [lay("hood", hood, cloth("#c0923a", 161, pattern=hoodp, stain="#4a3322", stain_amt=.65, mould=.3))] + bells, 232, .036), tooth_row(up)], uv=1.6)
    eyes = lambda P: np.min([ellipsoid(H(P), (sx * .325, .425, .165), (.118, .112, .088), rot(0, sx * 18, 0)) for sx in (-1, 1)], 0)
    parts["Glow_Eyes"] = P_("Glow_Eyes", [Group("m", [glow_layer("glow", eyes, 7, lambda P, N, c: mix(np.repeat(hexrgb("#ff6a30")[None], len(P), 0), hexrgb("#ffe6b0")[None], step(.45, .75, noise(P, 7, 5))))], 60, .02, 80)], "Head", "glow", 1.2)
    parts["Glow_Throat"] = P_("Glow_Throat", [Group("m", [glow_layer("glow", lambda P: ellipsoid(H(P), (0, .26, -.31), (.20, .36, .11)) + folds(P, 103, .03, (6, 6, 6)), 8, em(108))], 44, .035, 60)], "Head", "glow", 1.0)

    # ---- the trap: lower band is the jaw itself, upper band is breakable
    def ring(h, z0, w=.10, th=.05, off=0.0, drop=.16):
        """Flat U-shaped iron band round the snout; y runs forward."""
        x, y, z = h[:, 0], h[:, 1], h[:, 2]; R1 = .52 + off; yy = np.maximum(y - .72, 0); r = np.where(y > .72, np.sqrt(x * x + (yy * .92) ** 2), np.abs(x)); zc = z0 - drop * np.clip(y / 1.25, 0, 1)
        return smax(smax(np.abs(r - R1) - th, np.abs(z - zc) - w, .02), .02 - y, .02)
    TB = [(-.51, .26, 0), (-.52, .60, 0), (-.459, .985, 0), (-.195, 1.244, 0), (.195, 1.244, 0), (.459, .985, 0), (.52, .60, 0), (.51, .26, 0)]

    def trap_teeth(z0, up_, l=.24, off=0.0, drop=.16):
        rows = []
        for i, (x, y, _) in enumerate(TB):
            y2 = y + (.0 if up_ < 0 else (.09 if abs(x) > .45 else 0)); zc = z0 - drop * min(max(y2 / 1.25, 0), 1); k_ = 1 + off / .52; rows.append((hw(x * k_, y2, zc + up_ * .05), hw(x * k_ * (.93 if up_ > 0 else .97), y2, zc + up_ * (.10 + l)), .105, .05))
        return rows
    JZ, UZ = -.56, -.13

    def jaw(P):
        h = H(P); d = chain(h, [(-.36, -.10, -.30), (-.33, .30, -.50), (-.19, .90, -.64), (.19, .90, -.64), (.33, .30, -.50), (.36, -.10, -.30)], [.14, .13, .10, .10, .13, .14], .08); return smin(d, ellipsoid(h, (0, .42, -.63), (.32, .60, .10)), .08) + folds(P, 116, .03, (3, 3, 3))

    def hinge(h, up_=False):
        z = .02 if up_ else -.34; return np.min([smax(length((h - v(sx * .60, .02, -.18))[:, 1:]) - .17, np.abs(h[:, 0] - sx * .60) - .06, .02) for sx in (-1, 1)] + [capsule(h, (sx * .56, .02, -.18), (sx * .53, .34, JZ + .02 if not up_ else UZ), .08, .07) for sx in (-1, 1)], 0)
    trapl = lambda P: np.minimum(ring(H(P), JZ, .095, .05), hinge(H(P)))
    steel = "#978d80"
    parts["Jaw"] = P_("Jaw", [Group("m", [lay("hide", jaw, hidep(8, lambda P, N, c, col: mix(col, hexrgb("#43161a")[None], step(-.60, -.52, H(P)[:, 2]) * step(.28, .18, np.abs(H(P)[:, 0])) * (N[:, 2] > .3) * .9))), lay("iron", trapl, iron(117, "#53443a"))], 276, .034, 50), tooth_row(trap_teeth(JZ, 1, .24), col=steel, name="steel")], uv=1.3)
    trapu = lambda P: np.minimum(ring(H(P), UZ, .085, .045, .045), smax(smax(np.abs(head0(P) - .045) - .045, np.abs(H(P)[:, 1] - .72) - .085, .02), UZ - .05 - H(P)[:, 2], .02))
    parts["Armor_TrapJaw"] = P_("Armor_TrapJaw", [Group("m", [lay("iron", trapu, iron(118, "#5a4a3e"))], 172, .030, 50), tooth_row(trap_teeth(UZ, -1, .22, .045), col=steel, name="steel")], "Head", "armor", 1.1)

    # ---- battered drum lid roped over the left shoulder
    DC, DR = v(-1.47, .50, 3.72), rot(0, -72, 0) @ rot(0, 0, 0)

    def drum(P):
        q = (P - DC) @ DR; r = np.hypot(q[:, 0], q[:, 1]); a = np.arctan2(q[:, 1], q[:, 0]); bowl = .22 * (r / .9) ** 2; d = smax(np.abs(q[:, 2] + bowl - .02 * np.sin(3 * a)) - .045, r - .92 - .03 * np.sin(5 * a), .03)
        d = np.minimum(d, smax(np.abs(r - .90) - .06, np.abs(q[:, 2] + .24) - .12, .03)); return sub(d, ellipsoid(q, (.62, .70, 0), (.22, .28, .5)) + folds(P, 121, .08, (5, 5, 5)), .02)

    def drump(P, N, c):
        q = (P - DC) @ DR; r = np.hypot(q[:, 0], q[:, 1]); a = np.arctan2(q[:, 1], q[:, 0]); col = np.where((np.sin(a * 6) > 0)[:, None], hexrgb("#7a2c26")[None], hexrgb("#b0a07a")[None]); col = mix(col, hexrgb("#8f6b2a")[None], step(.80, .84, r)); col = mix(col, hexrgb("#8f6b2a")[None], step(.24, .22, r))
        n = fbm(P, 2.4, 122, 3); rust = iron(123)(P, N, c); return mix(mix(col * (.7 + .5 * n)[:, None], rust, step(.50, .62, n)), hexrgb("#9c9184")[None], .5 * c["edge"])
    parts["Armor_DrumLid"] = P_("Armor_DrumLid", [Group("m", [lay("tin", drum, drump)], 170, .036, 45)], "Chest", "armor", 1.2)

    TP = [(0, -2.20, 2.60), (0, -2.62, 2.66), (0, -3.02, 2.36), (0, -3.22, 1.86), (0, -3.30, 1.42)]
    tailf = lambda P: np.minimum(chain(P, TP, [.24, .16, .13, .12, .10], .05), np.min([sphere(P, TP[2], .21), sphere(P, TP[4], .20), chain(P, [TP[4], (.05, -3.40, 1.14)], [.13, .17]), chain(P, [TP[4], (-.06, -3.24, 1.10)], [.10, .13])], 0)) + folds(P, 125, .03, (6, 6, 6))
    parts["Tail"] = P_("Tail", [Group("m", [lay("rope", tailf, rope_paint(lambda P: P[:, 2] * 1.3 - P[:, 1] * .8, 126))], 92, .036, 60)])
    legs(parts, J, hidep, sh=(.52, .74, 1.02), th=(.38, .62, .74), fr=(.44, .38, .34), hr=(.27, .215, .215), tris=(146, 104, 134, 100, 78, 100), pawL=(.68, .50), pawW=(.50, .36), pawH=(.33, .24))
    return parts, J, dict(title="Stakejaw", check="Head points +Y. The striped drum lid (Armor_DrumLid) is on the LEFT shoulder (-X). The jester hood is teal on the LEFT (-X), mustard on the RIGHT (+X).", glow="#ff5a26",
                          colors={"hide": BASE, "ember": "#ff5a26", "iron": "#53443a", "steel": steel, "hoodMustard": "#c0923a", "hoodTeal": "#3b7f79", "rope": "#8a7550", "drumRed": "#7a2c26"},
                          motion=dict(neck=1, head=0, rear=28, rear_head=8, howl_neck=36, howl_head=28, floor=-1.44, lean=8, mid=22, late=12, sink=.36, down=(9, 4)))


def _alpha():
    from hound_alpha import doublebill
    return doublebill()


BUILD = {"cinderjowl": cinderjowl, "stakejaw": stakejaw, "doublebill": _alpha}
