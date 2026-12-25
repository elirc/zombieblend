"""Glacier: a flat-topped iceberg that broke off with a hound still frozen inside.  Its shaggy legs carry the berg, a small head juts out from under the front cliff, and the point below the waterline hangs down to its knees."""
from kit import *
from icelib import *
from berglib import *
import moves

HB = lambda p, c, half, ch=.10, R=None: (lambda q: np.maximum(np.maximum(q.max(1), (q[:, 0] + q[:, 1] + ch) * .707), np.maximum((q[:, 0] + q[:, 2] + ch) * .707, (q[:, 1] + q[:, 2] + ch) * .707)))(np.abs(local(p, c, R)) - np.asarray(half, F))      # box with cut corners: chiselled ice


def skeleton():
    """Four thick legs under the corners of a slab; the neck comes straight out of the front cliff."""
    r = quadruped(shoulder=8.0, length=1.0, width=.8, leg=.62, hip=1.0, head=.74, stance="column")
    for n in ("Left", "Right"): r.drop(n + "FrontUpper"); r.drop(n + "HindUpper")
    r.move("Root", at=(0, .40, 5.60)); r.j["Root"]["r"] = 1.0; r.move("Spine", at=(0, -.80, 5.35)); r.j["Spine"]["r"] = .70; r.limit("Spine", x=(-22, 22), y=(-14, 14), z=(-14, 14))
    r.move("Neck", at=(0, 3.90, 6.25)); r.move("Head", at=(0, 6.20, 6.20)); u = r.size["head"]; r.move("Jaw", at=(0, 6.20 + .14 * u, 6.20 - .20 * u)); r.move("Tail", at=(-.10, -5.10, 7.35)); r.j["Tail"]["dangle"] = None; r.j["Tail"]["r"] = .32; r.limit("Neck", x=(-60, 60)); r.limit("Tail", x=(-40, 60), y=(-40, 40), z=(-30, 30))
    wide = (dict(x=(-100, 100), y=(-60, 60), z=(-85, 85)), dict(x=(-140, 140), y=(-6, 6), z=(-6, 6)), dict(x=(-145, 145), y=(-90, 90), z=(-95, 95)))      # they fold right up when it lies on its side
    for s, n in ((-1, "Left"), (1, "Right")):
        ph = 0.0 if s < 0 else .5
        add_leg(r, n + "Front", "Root", (s * 1.26, 3.30, 4.95), (s * 1.44, 2.92, 2.85), (s * 1.46, 3.25, .98), (.50, .46, .40), 1.62, "Paw", phase=(ph + .12) % 1, hinge=(1, 0, 0), limits=wide)
        add_leg(r, n + "Hind", "Spine", (s * 1.24, -3.55, 4.95), (s * 1.48, -3.05, 3.05), (s * 1.50, -4.30, 1.42), (.50, .46, .36), 1.70, "Paw", phase=ph, hinge=(1, 0, 0), limits=wide)
    return r


def make():
    rig = skeleton(); st = style("frost"); cr = Creature("Glacier", rig, st, size="XL", clips=moves.CLIPS, asym="an old wagon wheel is frozen into the cliff on its LEFT flank", hero=dict(clip="bite", t=2.2, yaw=-60, pitch=6, warm=(1.0, .94, .86)))
    o, u = rig.at("Head"), rig.size["head"]; at = lambda j: rig.at("Right" + j); U = F(u)
    legfur = coat((0, -.12, -1), crust=.36, across=3.0, along=.36, wind=(0, .72, .68), low=(.30, 1.7)); fur = coat((0, -.5, -1), crust=.42, across=3.0, along=.36, wind=(0, .6, .8)); tooth = icicle_ice("#7fb4d3", "#f2fbff"); shag = lambda f, a=.10, s=0, fl=(0, -.12, -1): lambda P: f(P) - ruffle(P, fl, a, 3.0, .36, seed=s)

    # ---- the berg
    inner = lambda P: np.minimum(ellipsoid(sym(P), (.72, 1.6, 6.05), (.95, 2.5, 1.35), rot(-6, 0, 0)), ellipsoid(sym(P), (.72, -2.8, 5.85), (.95, 2.0, 1.15)))
    light = lambda P: step(.42, .08, np.abs(P[:, 1] - crack_y(P[:, 0], P[:, 2])).astype(F)) * step(8.2, 7.6, P[:, 2]); ice = lambda q=0: berg_ice(inner, seed=3, violet=light, shift=.34 * math.sin(q * 2.4))
    for n, f, C in (("Chest", True, FRONT), ("Hips", False, REAR)):
        cr.add(n, block(f) + cap(f), ice(), crease=24, ball=False)
        for q in C: cr.add(n, column(*q), ice(q[7]), crease=20)
    for n, (on, C) in CLIFFS.items():
        for q in C: cr.add("Armor_" + n, column(*q), ice(q[7]), on=on, crease=20)
    cr.add("Weapon_Keel", keel(), berg_ice(seed=5, strata=.6), on="Chest", crease=24)
    bed, crystals = core(); cr.add("Glow_Crevasse", bed, crystal(seed=6, hot="#a878f0", mid="#5a28c4", cool="#2a0f78"), on="Chest", crease=20); cr.add("Glow_Crevasse", crystals, crystal(seed=4), on="Chest", crease=20, weak=True, note="the violet ice in the crack between the two halves of the berg; it opens wide when the hound howls, and lies bare once the four cliffs beside it are gone")
    iron, wood = wagon_wheel((-2.22, -3.72, 6.05), (-1, -.42, .30), 1.36); cr.add("Hips", iron, rust(seed=3)); cr.add("Hips", wood, ("wood", {}))

    # ---- neck
    a, b = rig.at("Neck"), rig.at("Head")
    neck = lambda P: curve(P, [a + v(0, -.55, 0), a + v(0, 1.0, .0), b + v(0, .05, .02)], [1.05, .92, .70], 4)
    cr.add("Neck", shag(neck, .10, 2, (0, -.5, -1)), fur)

    # ---- legs: pillars of frozen hair, wider at the foot
    A_, B_, C_ = at("FrontUpper"), at("FrontLower"), at("FrontPaw"); legs = dict(FrontUpper=lambda P: curve(P, [A_ + v(0, 0, .25), A_ * .45 + B_ * .55, B_], [.86, .74, .62], 4), FrontLower=lambda P: curve(P, [B_, B_ * .5 + C_ * .5 + v(0, .03, 0), C_], [.62, .58, .60], 4))
    D_, E_, G_ = at("HindUpper"), at("HindLower"), at("HindPaw"); legs.update(HindUpper=lambda P: smin(curve(P, [D_ + v(0, 0, .25), D_ * .5 + E_ * .5 + v(0, -.10, 0), E_], [.92, .84, .60], 4), ellipsoid(P, D_ + v(.05, -.45, -.55), (.66, .80, 1.05), rot(-14, 0, 0)), .3), HindLower=lambda P: curve(P, [E_, E_ * .45 + G_ * .55 + v(0, .06, .10), G_], [.60, .52, .44], 4))
    for p in legs: cr.pair("*" + p, shag(legs[p], .10, 4), legfur)
    T = {p: Tufts() for p in legs}
    for p, c, k in (("FrontUpper", B_, .86), ("HindUpper", E_, .86), ("FrontLower", C_, .72), ("HindLower", G_, .56)):
        for i, g in enumerate(np.linspace(-150, 150, 7) + 180): w = math.radians(g); q = c + v(math.sin(w) * k, math.cos(w) * k, .42 if "Upper" in p else .30); T[p].crowd(legs[p], q, (0, -.10, -1), .95 if "Upper" in p else .62, .26, seed=i, lift=.16)
    for p in legs: cr.pair("*" + p, T[p].mesh(), tuft_paint(T[p], seed=3))
    for k, kw in (("Front", dict(w=.74, long=1.58, r=.52, toe=.26, high=.70, n=4)), ("Hind", dict(w=.68, long=1.45, r=.44, toe=.25, high=.68, back=.0, n=4))):
        q = at(k + "Paw"); f, cl = snow_paw((q[0], q[1], 0), float(q[2]), **kw); cr.pair("*%sPaw" % k, lambda P, f=f: smax(f(P), .016 - P[:, 2], .01), legfur); cr.pair("*%sPaw" % k, cl, tooth)

    # ---- head: a small berg of its own, flat on top
    def head(P):
        p = (P - o) / U; q = sym(p); t = np.clip((p[:, 1] - .40) / .95, 0, 1); w, h, zc = .325 - .090 * t, .250 - .050 * t, .080 - .030 * t
        m = np.maximum(np.maximum(np.maximum(np.abs(p[:, 0]) - w, np.abs(p[:, 2] - zc) - h), (np.abs(p[:, 0]) - w + np.abs(p[:, 2] - zc) - h + .12) * .707), np.maximum(p[:, 1] - 1.32, .2 - p[:, 1])); d = smin(HB(p, (0, .08, .13), (.41, .44, .34), .20), m, .06)
        d = smin(d, HB(q, (.30, .22, -.03), (.17, .28, .20), .14, rot(0, 0, 10)), .05); d = sub(d, ellipsoid(q, (.325, .66, .200), (.13, .18, .085), rot(-10, 0, 14)), .02); d = smin(d, HB(q, (.205, .52, .385), (.19, .27, .065), .06, rot(-13, 12, 14)), .025)
        d = smin(d, HB(p, (0, 1.32, .150), (.125, .075, .090), .06), .02); return smax(d, -.155 - p[:, 2], .02) * U
    nose = lambda P: length((P - o) / U - v(0, 1.40, .150)); hice = berg_ice(seed=9, z0=3.95, squeeze=1.75, strata=0, snowy=.85, lines=.55, cell=.6)
    def face(P, N, c):
        col = hice(P, N, c); q = (sym(P - o.astype(F)) / U - v(.30, .70, .20)) / v(.16, .28, .15); m = step(1.25, .60, length(q)); col = mix(col, hx("#121a36"), m * .92); return mix(col, mix(fillcol(P, "#0f1220"), hexrgb("#62759a")[None], .7 * c["edge"]), step(.165, .140, nose(P)))
    cr.add("Head", head, face, detail=2.0, crease=30)
    for s in (-1, 1):
        r0 = o + v(s * .27, -.02, .38) * u; dr = unit(v(s * .26, -.30, .92)); op = v(s * .30, .95, .10); L = (.80 if s > 0 else .54) * u; prof = [(0, .21, .14), (.30, .255, .17), (.72, .160, .10), (1, .012, .01)] if s > 0 else [(0, .21, .14), (.48, .225, .15), (.70, .17, .10), (.78, .09, .06), (1, .012, .01)]; cr.add("Head", ear_leaf(r0, dr, op, L, [(t, w * u, k * u) for t, w, k in prof]), ear_paint(r0, dr, op, L, hice))
    TH = Tufts()
    for s in (-1, 1):
        for i, (x, y, z) in enumerate(((.44, .02, .10), (.46, .10, -.10), (.40, -.10, .28), (.40, .22, -.22))): TH.crowd(head, o + v(s * x * 1.3, y, z) * u, (s * .35, -1, -.35), .42 * u, .115 * u, seed=i + 7, lift=.2)
    cr.add("Head", TH.mesh(), tuft_paint(TH, seed=2))

    def jaw(P):
        p = (P - o) / U; t = np.clip((p[:, 1] - .15) / 1.05, 0, 1); w, hh = .275 - .060 * t, .150 - .030 * t; zc = -.175 - hh; x = np.abs(p[:, 0]) - w; z = np.abs(p[:, 2] - zc) - hh; d = np.maximum(np.maximum(x, z), (x + z + .09) * .707); d = np.maximum(d, np.maximum(p[:, 1] - 1.20, .06 - p[:, 1])); return smin(d, HB(sym(p), (.20, .28, -.33), (.11, .26, .19), .09), .04) * U
    jice = berg_ice(seed=11, z0=3.45, squeeze=1.75, strata=0, snowy=.35, lines=.5, cell=.6); cr.add("Jaw", jaw, jice, detail=1.1, crease=30); cr.add("Jaw", mesh.shard(o + v(0, .82, -.34) * u, o + v(.02, .74, -.80) * u, .20 * u, 5, 2) + mesh.shard(o + v(-.10, .50, -.34) * u, o + v(-.10, .44, -.62) * u, .13 * u, 5, 4), jice, crease=24)      # the point under its chin repeats the one under its belly
    up, lo = [], []
    for s in (-1, 1):
        for y, L, w in ((.52, .13, 1), (.68, .20, 1), (.84, .15, 1), (.99, .24, 1.05), (1.15, .38, 1.35)): x = .325 - .090 * (y - .4) / .95 - .035; up.append((o + v(s * x, y, -.10) * u, o + v(s * x * 1.02, y - .02, -.155 - L) * u, .042 * u * w, .036 * u))
        for y, L, w in ((.62, .12, 1), (.78, .17, 1), (.94, .13, 1), (1.10, .27, 1.25)): x = .275 - .060 * (y - .15) / 1.05 - .040; lo.append((o + v(s * x, y, -.24) * u, o + v(s * x, y, -.17 + L) * u, .036 * u * w, .032 * u))
    for x, L in ((-.10, .17), (.03, .24), (.14, .14)): up.append((o + v(x, 1.27, -.10) * u, o + v(x, 1.27, -.155 - L) * u, .036 * u, .032 * u))
    cr.add("Head", mesh.teeth(up), tooth); cr.add("Jaw", mesh.teeth(lo), tooth)
    eye = [o + v(s * .300, .70, .195) * u for s in (-1, 1)]; cr.add("Glow_Eyes", sum((mesh.ball(p, (.066 * u, .115 * u, .056 * u), 7, 4, rot(-20, -14 * s, 0)) for p, s in zip(eye, (-1, 1))), None), "#c08cff", on="Head")
    LO, RO = orb(eye[0] + v(-.05, .05, 0), (-.7, .7, 0), .22), orb(eye[1] + v(.05, .05, 0), (.7, .7, 0), .22); ep = lambda P, N, c: np.where(P[:, :1] < 0, LO(P, N, c), RO(P, N, c)); ep.lit = 1.0; cr.pieces["Glow_Eyes"].groups[0].layers = [(None, ep)]

    # ---- tail: meltwater that ran off the back and froze as it fell
    e = v(-.10, 0, 0); fall = flight([e + v(0, -4.55, 7.25), e + v(-.02, -5.35, 7.36), e + v(-.04, -5.95, 6.90), e + v(-.02, -6.32, 5.80), e + v(.04, -6.50, 4.55), e + v(.10, -6.62, 3.05)], [.42, .58, .62, .50, .30], [.34, .36, .34, .28, .19], 5)
    for i, (x, y, z, L, r) in enumerate(((.42, -5.85, 6.9, 2.3, .22), (-.45, -5.95, 6.75, 2.7, .24), (.30, -6.28, 5.9, 1.9, .19), (-.32, -6.30, 5.6, 1.7, .18))): fall += mesh.shard(e + v(x * .8, y + .10, z + .2), e + v(x * 1.25, y - .22, z - L), r, 5, i)
    cr.add("Tail", fall, berg_ice(seed=13, strata=.5, snowy=1.0), crease=24)
    return cr.fill()
