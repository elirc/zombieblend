"""Cagebreaker: a boarhound chiselled out of ice plates that tore the front off its cage and never got out of the back."""
from kit import *
from icelib import *
import ironcage as cage
import moves

TILT = rot(7, 0, -2)                                         # how the cage sits on the sloping back
SEAT = v(0, -1.42, 1.98)                                     # middle of its floor


def cracked_hide(seed=0, dark="#171c33", base="#2c3658", light="#4a5a88", crack="#8fa9dc", frost="#a9c1de"):
    """Hide frozen stiff: near black indigo that has split into large scales, with frost only where snow would lie."""
    def paint(P, N, c):
        f = noise(N * 2.6 + 5, 1.0, seed + 1); t = .55 * fbm(P, 1.1, seed, 3) + .45 * f; col = mix(fillcol(P, dark), hx(base), step(.26, .56, t)); col = mix(col, hx(light), step(.56, .80, t) * .65); col = mix(col, hx("#4b3a86"), step(.55, .80, fbm(P, .7, seed + 4, 2)) * .35)
        Q = P + .20 * np.stack([noise(P, 1.9, seed + 21), noise(P, 1.9, seed + 22), noise(P, 1.9, seed + 23)], 1).astype(F); d, g, cid = cells(Q, 1.9, seed + 7, 1.0); col = col * (.84 + .32 * cid)[:, None]; col = mix(col, hx(dark) * .5, step(.17, .06, g) * .8); col = mix(col, hx(crack), step(.30, .18, g) * step(.10, .18, g) * (.10 + .30 * cid))
        s = step(.62, .92, .75 * N[:, 2] + .50 * fbm(P, 2.8, seed + 10, 3)); col = mix(col, hx(frost), s * .75); col = mix(col, hx("#0d1020"), np.clip(.45 * c["cav"] + .50 * (1 - c["ao"]), 0, .8)); return mix(col, hx("#9fb8e2"), .55 * c["edge"])
    return paint


def cage_iron(seed=0, base="#454b58", dark="#1c1f27", light="#8d98a8", rusty="#8c4522", bright="#c0713a", frost=.8):
    """Cold wrought iron: grey and worn bright on the edges, rust in patches and never everywhere, snow on whatever looks up."""
    def paint(P, N, c):
        col = mix(fillcol(P, dark), hx(base), step(.20, .60, .6 * fbm(P, 2.2, seed, 2) + .4 * noise(N * 2.1 + 3, 1.0, seed + 2))); f = fbm(P, 1.15, seed + 4, 3) + .10 * (noise(P, 6.0, seed + 5) - .5); col = mix(col, hx(rusty), step(.50, .57, f) * .92); col = mix(col, hx(bright), step(.60, .67, f) * .8)
        col = mix(col, hx("#e6f1f8"), step(.50, .72, N[:, 2] * .9 + .5 * (fbm(P, 2.4, seed + 12, 2) - .5)) * frost); return mix(mix(col, hx(dark), np.clip(.35 * c["cav"] + .4 * (1 - c["ao"]), 0, .7)), hx(light), .55 * c["edge"])
    return paint


def crystal(seed=0, hot="#f3e8ff", mid="#b06cff", cool="#6a2fd6"):
    """Violet ice with the light inside it: every cut face has its own tone, the edges are the brightest."""
    def paint(P, N, c):
        f = noise(N * 3.1 + 2, 1.0, seed); t = .60 * f + .40 * fbm(P, 1.3, seed + 2, 2); col = mix(fillcol(P, cool), hx(mid), step(.28, .52, t)); col = mix(col, hx("#cf9dff"), step(.56, .74, t)); return mix(col, hx(hot), np.clip(1.1 * c["edge"], 0, .9))
    paint.lit = 1.0; return paint


def skeleton():
    """High in front, low behind: a big chest and a raised neck pull, short hind legs carry the cage."""
    r = quadruped(shoulder=4.2, length=.98, width=.86, leg=.72, hip=.76, head=1.02, stance="dog", bulk=.95)
    r.move("Root", at=(0, .45, 2.95)); r.move("Spine", at=(0, -.40, 2.66)); r.move("Neck", at=(0, 1.30, 3.42)); r.move("Head", at=(0, 2.10, 4.42)); r.move("Jaw", at=(0, 2.50, 4.10)); r.move("Tail", at=(-.24, -2.16, 2.40))
    r.limit("Neck", x=(-82, 45)); r.limit("Head", x=(-50, 60)); r.j["Tail"]["dangle"] = None      # it sticks out through the doorway, so the clips steer it between the bars
    r.add("CageIce", "Spine", (0, -1.42, 2.90), limits=dict(x=(-20, 20), y=(-12, 12), z=(-20, 20)), r=.22)
    r.layers = [moves.last_bars]; d = SEAT + TILT @ np.array(cage.DOOR); r.add("Armor_CageDoor", "CageIce", d, limits=dict(x=(-25, 25), y=(-130, 40), z=(-25, 25)), r=.12, open=True)
    return r


def make():
    rig = skeleton(); st = style("frost")
    cr = Creature("Cagebreaker", rig, st, size="M", clips=moves.CLIPS, asym="the torn cage door hangs open on its LEFT, and its left ear is snapped off short", hero=dict(clip="bite", t=1.92, yaw=-57, pitch=9, warm=(1.0, .94, .86)))
    o, u = rig.at("Head"), rig.size["head"]; at = lambda j: rig.at("Right" + j)
    hide = lambda seed=0: cracked_hide(seed); ice = sheet_ice(seed=3, snow=.45, crack=1.0); iron = cage_iron(seed=5)

    # ---- body
    def chest(P):
        q = sym(P); d = gem(P, (0, .72, 3.02), (.82, 1.30, 1.18), 22, 3, rot(16, 0, 0)); d = smin(d, gem(P, (0, 1.22, 2.50), (.52, .74, .98), 16, 5, rot(18, 0, 0)), .10); d = smin(d, gem(P, (0, .62, 3.72), (.46, .95, .52), 16, 8, rot(12, 0, 0)), .10)
        return smin(d, capsule(P, (0, .2, 2.95), (0, -.62, 2.60), .70, .52), .18)
    cr.add("Chest", chest, hide(seed=1), flat=True)
    for f in ([lambda P: gem(sym(P), (.62, .92, 3.22), (.38, .66, .98), 15, 11, rot(-16, 0, 8)), lambda P: gem(P, (0, 1.60, 2.62), (.46, .40, .98), 15, 12, rot(16, 0, 0)), lambda P: gem(P, (0, .50, 3.92), (.38, .70, .32), 13, 13, rot(10, 0, 0)), lambda P: gem(sym(P), (.62, .02, 2.95), (.24, .46, .62), 12, 14, rot(10, 0, 12))]): cr.layer("Chest", f, ice)

    def hips(P):
        q = sym(P); d = capsule(P, (0, -.35, 2.68), (0, -1.5, 2.36), .54, .50); d = smin(d, gem(P, (0, -1.62, 2.42), (.62, .74, .60), 18, 4, rot(-10, 0, 0)), .14); return smin(d, gem(q, (.50, -1.42, 2.12), (.40, .62, .72), 14, 6, rot(10, 0, 0)), .10)
    cr.add("Hips", hips, hide(seed=2), flat=True); cr.layer("Hips", lambda P: gem(sym(P), (.62, -1.46, 2.22), (.32, .52, .62), 13, 16, rot(12, 0, 6)), ice); cr.layer("Hips", lambda P: gem(P, (0, -1.35, 2.78), (.42, .55, .28), 12, 17, rot(-6, 0, 0)), ice)
    a, b = rig.at("Neck"), rig.at("Head")
    neck = lambda P: smin(curve(P, [a + v(0, -.45, -.10), a + v(0, .10, .22), b + v(0, .02, .02)], [.70, .60, .46], 4), gem(P, (a + b) / 2 + v(0, .16, -.10), (.36, .52, .74), 14, 7, rot(-36, 0, 0)), .16)
    cr.add("Neck", neck, hide(seed=3), flat=True); cr.layer("Neck", lambda P: gem(sym(P), (a + b) / 2 + v(.40, .02, .06), (.22, .42, .62), 12, 21, rot(-38, 0, 6)), ice)
    d = nrm(b - a); crest = None
    for i, (t, L, w) in enumerate(((.02, .80, .20), (.30, .95, .21), (.58, .85, .19), (.84, .66, .16))): p = a + (b - a) * t + v((-1) ** i * .05, -.34, .30); crest = mesh.shard(p, p + v((-1) ** i * .10, -.72, .66) * L, w, 5, i) + crest
    cr.add("Neck", crest, icicle_ice("#7fb4d3", "#eef8ff"))

    # ---- legs
    for part in ("FrontUpper", "FrontLower", "HindUpper", "HindLower"): cr.pair("*" + part, shapes.dog_leg(rig, "Right" + part, 1.0, 1.05), hide(seed=4), flat=True)
    mid = lambda p, q, t=.5: at(p) * (1 - t) + at(q) * t
    along = lambda p, q: frame(at(q) - at(p))
    cr.layer("*FrontUpper", lambda P: gem(P, mid("FrontUpper", "FrontLower", .42) + v(.10, .06, .02), (.27, .36, .62), 12, 31, along("FrontUpper", "FrontLower")), ice)
    cr.layer("*FrontLower", lambda P: gem(P, mid("FrontLower", "FrontPaw", .40) + v(.02, .10, .02), (.25, .24, .60), 11, 32, along("FrontLower", "FrontPaw")), ice)
    cr.layer("*HindUpper", lambda P: gem(P, mid("HindUpper", "HindLower", .5) + v(.08, .08, .0), (.28, .34, .52), 12, 33, along("HindUpper", "HindLower")), ice)
    for k, w, L in (("Front", .46, .98), ("Hind", .40, .88)):
        q = at(k + "Paw"); z = float(q[2]); base = v(q[0], q[1], 0); toes = [(-w * .74, L * .62, .92), (0, L * .80, 1.08), (w * .78, L * .60, .92)]

        def paw(P, base=base, z=z, w=w, L=L, toes=toes):
            p = P - base; d = capsule(p, (0, 0, z), (0, .10, .30), .25, .28); d = smin(d, gem(p, (0, .16, .20), (w, .46, .32), 13, 41), .08)
            for x, y, s in toes: d = smin(d, gem(p, (x, y * .72, .17), (.19 * s, .36 * s, .24 * s), 12, 42, rot(0, 0, -x * 30)), .03)
            return smax(d, .014 - P[:, 2], .01)
        cr.pair("*%sPaw" % k, paw, ice); cr.pair("*%sPaw" % k, sum((mesh.spike(base + v(x, y + .10, .20), base + v(x * 1.14, y + .42 * s, .02), .085 * s, 4) for x, y, s in toes), None), icicle_ice("#5b7fa6", "#e6f3fb", "#24435f"))

    # ---- head: a square boarhound's head cut from one block, with an underjaw that sticks out
    U = F(u)
    def head(P):
        p = (P - o) / U; q = sym(p); t = np.clip((p[:, 1] - .40) / .85, 0, 1); d = gem(p, (0, .20, .20), (.44, .54, .40), 20, 51); d = smin(d, gem(q, (.27, .28, -.02), (.20, .36, .27), 12, 52), .05)
        w, h, z0 = .290 - .085 * t, .235 - .045 * t, .020 - .030 * t; x = np.abs(p[:, 0]) - w; z = np.abs(p[:, 2] - z0) - h; m = np.maximum(np.maximum(x, z), (x + z + .10) * .72); m = smax(m, np.maximum(p[:, 1] - 1.24 + .25 * np.maximum(p[:, 2] - .10, 0), .10 - p[:, 1]), .03); d = smin(d, m * .95, .05)
        d = smin(d, gem(q, (.215, .62, .325), (.20, .27, .095), 11, 53, rot(-14, -24, 14)), .02); d = sub(d, ellipsoid(q, (.300, .74, .205), (.11, .15, .075), rot(-14, 0, 14)), .015); d = smin(d, gem(p, (0, 1.19, .115), (.135, .115, .105), 12, 54), .02); return smax(d, -.165 - p[:, 2], .02) * U
    nose = lambda P: length((P - o) / U - v(0, 1.25, .115)); fh = hide(seed=6)
    def face(P, N, c):
        col = ice(P, N, c); q = (sym(P - o.astype(F)) / U - v(.29, .72, .20)) / v(.17, .27, .14); m = step(1.2, .6, length(q)); col = mix(col, hx("#1a1f36"), m * .9); col = mix(col, fh(P, N, c), step(-.02, -.14, (P[:, 2] - o[2]) / U) * step(.6, .3, (P[:, 1] - o[1]) / U)); return mix(col, mix(fillcol(P, "#10121e"), hexrgb("#6d80a2")[None], .7 * c["edge"]), step(.150, .125, nose(P)))
    cr.add("Head", head, face, detail=2.2, crease=35)
    for s in (-1, 1):
        r0 = o + v(s * .27, .06, .42) * u; dr = unit(v(s * .30, -.22, .92)); op = v(s * .12, .97, .10); L = (.92 if s > 0 else .56) * u; prof = [(0, .21, .14), (.34, .250, .17), (.72, .150, .10), (1, .012, .01)] if s > 0 else [(0, .20, .13), (.50, .215, .15), (.70, .16, .10), (.76, .085, .06), (1, .012, .01)]; cr.add("Head", ear_leaf(r0, dr, op, L, [(t, w * u, k * u) for t, w, k in prof]), ear_paint(r0, dr, op, L, ice))
    j = (rig.at("Jaw") - o) / u

    def jaw(P):
        p = (P - o) / U; q = sym(p); t = np.clip((p[:, 1] - .20) / 1.05, 0, 1); w, hh = .262 - .070 * t, .135 - .045 * t; zc = -.185 - hh - .015 * t; x = np.abs(p[:, 0]) - w; z = np.abs(p[:, 2] - zc) - hh; d = np.maximum(np.maximum(x, z), (x + z + .07) * .72); d = smax(d, np.maximum(p[:, 1] - 1.28, .12 - p[:, 1]), .03); d = smin(d, gem(p, (0, 1.10, -.36), (.21, .20, .16), 12, 61), .03); return smin(d, gem(q, (.20, .26, -.30), (.12, .24, .17), 11, 62), .04) * U
    cr.add("Jaw", jaw, ice, detail=1.2, crease=35)
    up, lo = [], []; tooth = icicle_ice()
    for s in (-1, 1):
        for y, L, w in ((.62, .11, 1), (.78, .14, 1), (.94, .16, 1), (1.12, .22, 1.25)): x = .285 - .065 * (y - .4) / .85 - .035; up.append((o + v(s * x, y, -.10) * u, o + v(s * x, y - .02, -.16 - L) * u, .042 * u * w, .036 * u))
        for y, L, w in ((.70, .12, 1), (.86, .14, 1), (1.02, .16, 1)): x = .240 - .05 * (y - .2); lo.append((o + v(s * x, y, -.26) * u, o + v(s * x, y, -.18 + L) * u, .038 * u * w, .032 * u))
        lo.append((o + v(s * .205, 1.19, -.27) * u, o + v(s * .262, 1.25, .09) * u, .056 * u, .050 * u))                 # the tusks of the underjaw stand up outside the lip
    cr.add("Head", mesh.teeth(up), tooth); cr.add("Jaw", mesh.teeth(lo), tooth)
    eye = [o + v(s * .292, .745, .200) * u for s in (-1, 1)]; cr.add("Glow_Eyes", sum((mesh.ball(p, (.070 * u, .120 * u, .058 * u), 8, 5, rot(-22, -14 * s, 0)) for p, s in zip(eye, (-1, 1))), None), "#c08cff", on="Head")
    LO, RO = orb(eye[0] + v(-.05, .05, 0), (-.7, .7, 0), .19), orb(eye[1] + v(.05, .05, 0), (.7, .7, 0), .19); ep = lambda P, N, c: np.where(P[:, :1] < 0, LO(P, N, c), RO(P, N, c)); ep.lit = 1.0; cr.pieces["Glow_Eyes"].groups[0].layers = [(None, ep)]

    # ---- tail: a stiff whip of icicles through the empty doorway
    e = rig.at("Tail"); cr.add("Tail", lambda P: curve(P, [e + v(.10, .40, .0), e + v(-.05, -.35, .0), e + v(-.24, -1.0, -.10)], [.22, .17, .10], 3), hide(seed=8), detail=.4); m = None
    for i, (y, z, L) in enumerate(((-.45, -.01, .55), (-.72, -.05, .55), (-.95, -.09, .72))):
        for s in (-1, 1): p = e + v(s * .03 + .24 * y + .05, y, z); m = mesh.shard(p, p + v(s * .13 - .18, -.90, -.10 + .10 * s) * L, .085, 4, i) + m
    cr.add("Tail", m, icicle_ice())

    # ---- the cage
    put = lambda m: m.at(SEAT, TILT); cr.add("Armor_Cage", put(cage.iron()), iron, on="CageIce", uv=.62)
    dm, lock = cage.door(); D = rig.at("Armor_CageDoor"); ajar = rot(0, 0, -68); swing = lambda m: put(m).at(D - ajar @ D, ajar); cr.add("Armor_CageDoor", swing(dm), iron, uv=.62, ball=False); cr.add("Armor_CageDoor", swing(lock), rust("#6b6258", "#7d5a35", "#a98a55", seed=9))
    for m in cage.panes() + cage.roof_ice(): cr.add("Armor_Cage", put(m), ice)
    cr.add("Armor_Cage", put(cage.icicles()), icicle_ice()); ci = rig.at("CageIce"); cr.add("CageIce", mesh.ball(ci + v(0, 0, .02), (.46, .52, .30), 7, 4), ice, ball=False)
    # ---- the violet ice that froze it to the hound's back
    h = v(0, -1.50, 2.86); m = mesh.shard(h + v(0, .05, -.10), h + v(.10, .10, 1.34), .30, 5, 1)
    for i, (x, y, z, w) in enumerate(((.44, .06, .98, .21), (-.40, -.20, 1.10, .22), (.14, -.52, .80, .20), (-.20, .50, .60, .20), (.62, -.30, .44, .15), (-.60, .26, .40, .16))): m += mesh.shard(h + v(x * .45, y * .45, -.12), h + v(x, y, z), w, 5, i + 2)
    cr.add("Glow_IceHeart", m, crystal(seed=4), on="Hips", weak=True, note="the violet ice that froze the cage to its back; the bars half cover it until the cage breaks")
    # ---- collar with what is left of the chain
    plated = lambda P: np.minimum(neck(P), gem(sym(P), (a + b) / 2 + v(.40, .02, .06), (.22, .42, .62), 12, 21, rot(-38, 0, 6))); cc = a + (b - a) * .36 + v(0, -.04, .02); g, _ = band(plated, cc, nrm(b - a), 1.4, 11, .115, .07, .01); cr.add("Neck", g, iron); fr = E(snap(neck, cc + v(0, 1.0, -.45), .06)); cr.add("Neck", mesh.ring(fr + v(0, .10, -.12), .15, .045, (1, 0, 0), 8, 4), iron)
    return cr.fill()
