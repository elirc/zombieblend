"""Mother Tallow: a fortune-teller whose skirt is her own table.  The cloth runs from the table edge to the floor under a pour of wax, a caged crystal eye floats
over it between her lower hands, her upper hands conjure, and her hair is one twisted taper that burns at the tip.  She is modelled in her idle pose: every arm angle is a change from that."""
from kit import *
from waxlib import *
from poses import clip_layers, tighten, rap, gaze, rake, death

IVORY = dict(base="#e3d3a4", deep="#8a4d1e", light="#fbf3d6"); TALLOW = dict(base="#cfae6c", deep="#6e3d15", light="#f1dfab")
WINE, PLUM, GOLD = "#6b1f2c", "#3b1526", "#c08e35"
TOP = 4.65                                                                                   # table height


def cloth_paint(seed=0, k=2.0, wine=WINE, plum=PLUM, bands=(), n=22, hem=None):
    """Heavy cloth in broad wine and plum stripes that follow the folds, with gold braid at the given heights and wax soaked into the hem."""
    def paint(P, N, c):
        q = P / F(k); a = np.arctan2(P[:, 1], P[:, 0]) / (2 * np.pi) * n; f = np.abs((a % 2) - 1); col = mix(fillcol(P, wine), H_(plum), step(.42, .56, f)); col = mix(col, H_(GOLD) * .85, step(.055, .025, np.abs(f - .49)) * .85)
        col = col * (.74 + .50 * fbm(q, 2.0, seed, 3))[:, None]; col = mix(col, col.mean(1, keepdims=True) * np.array([1.25, 1.0, .90], F), step(.52, .75, fbm(q, 2.6, seed + 4, 2)) * .30)
        for z0, h in bands:
            m = step(h + .03, h, np.abs(P[:, 2] - z0)); g = fillcol(P, GOLD) * (.80 + .45 * fbm(q, 3, seed + 6, 2))[:, None]; dia = np.abs(((a * 1.5) % 1) - .5) * 1.2 + np.abs(P[:, 2] - z0) / h * .5; g = mix(g, H_(wine) * .8, step(.40, .33, dia)); g = mix(g, H_("#4a2c10"), step(.80, .95, np.abs(P[:, 2] - z0) / h) * .6); col = mix(col, g, m)
        if hem is not None: col = mix(col, H_("#d8bd80"), step(hem + .55, hem - .1, P[:, 2] + .5 * (fbm(q, (3, 3, 1), seed + 9, 2) - .5)) * .85)
        return mix(mix(col, H_("#12060a"), np.clip(.8 * c["cav"] + .6 * (1 - c["ao"]), 0, .85)), H_("#c78a72"), .35 * c["edge"])
    return paint


def cloth_plain(base=WINE, seed=0, k=2.0, edge=None):
    def paint(P, N, c):
        q = P / F(k); col = fillcol(P, base) * (.72 + .52 * fbm(q, 2.0, seed, 3))[:, None]; col = mix(col, H_(PLUM), step(.52, .68, stretched_(q, 6, .8, seed + 3)) * .6)
        if edge is not None: col = mix(col, H_(GOLD) * (.8 + .4 * noise(q, 5, seed))[:, None], step(.03, -.02, edge(P)))
        return mix(mix(col, H_("#12060a"), np.clip(.8 * c["cav"] + .6 * (1 - c["ao"]), 0, .85)), H_("#cf8f78"), .4 * c["edge"])
    return paint


def conjurer(W, fwd, palm, thumb, L=1.35, curl=(18, 34), spread=.20, r=.115, side=.17, palm_r=.27):
    """Long thin hand.  fwd: where the fingers point, palm: where the palm faces, thumb: +1 or -1, which side the thumb is on.  -> shape, finger tips"""
    f = unit(np.asarray(fwd, float)); n = np.asarray(palm, float); n = unit(n - f * (n @ f)); s = np.cross(f, n) * thumb; W = np.asarray(W, float); segs, tips = [], []
    for i, x in enumerate((1.5, .5, -.5, -1.5)):
        l = L * (.92, 1.06, 1.0, .80)[i]; b = W + f * .55 + s * x * side; a1, a2 = np.radians(curl); d1 = unit(f * np.cos(a1) + n * np.sin(a1) + s * x * spread); d2 = unit(f * np.cos(a1 + a2) + n * np.sin(a1 + a2) + s * x * spread * .7); m = b + d1 * l * .48; e = m + d2 * l * .56
        segs += [(b - f * .15, m, r, r * .86), (m, m + d2 * l * .10, r * 1.12, r * .92), (m + d2 * l * .10, e, r * .86, r * .30)]; tips.append(e)
    b = W + f * .18 + s * .22; m = b + unit(f * .55 + s * .85 + n * .45) * L * .36; e = m + unit(f * .9 + s * .15 + n * .55) * L * .40; segs += [(b, m, r * 1.15, r * .95), (m, e, r * .95, r * .32)]; tips.append(e)
    M = np.stack([s, n, f], 1).astype(F); fing = seg_sdf(segs, far=1.0, k=.03)
    return (lambda P: smin(smin(ellipsoid(P, W + f * .30, (palm_r * 1.12, palm_r * .62, .44), M), sphere(P, W, palm_r * .80), .12), fing(P), .07)), tips


def build_rig():
    H = 11.4; rig = skirt(height=H, skirt=.405, radius=.345, arms=2, shoulders=.82, arm=1.22, hunch=.45, head=1.05, neck=.95, bulk=.78)
    rig.move("Waist", by=(0, -.75, 0), children=True); rig.move("Neck", at=(0, -.05, 8.95)); rig.move("Head", at=(0, .55, 9.75)); rig.j["Waist"]["r"] = .72; rig.j["Neck"]["r"] = .36; rig.j["Head"]["r"] = .40
    any3 = dict(x=(-400, 400), y=(-400, 400), z=(-400, 400))
    for s, n in ((1, "Right"), (-1, "Left")):
        for t, p, rr in (("", ((1.32, -.80, 8.60), (3.10, -1.05, 7.95), (3.70, .70, 9.70)), (.36, .27, .20)), ("2", ((1.00, -.62, 6.95), (2.30, .10, 6.00), (1.62, 1.60, 6.22)), (.30, .23, .18))):
            for q, at, r in zip(("UpperArm", "LowerArm", "Hand"), p, rr): j = n + q + t; rig.move(j, at=(s * at[0], *at[1:])); rig.j[j]["r"] = r; rig.j[j]["limits"] = dict(any3)
    for a in rig.arms: a.update(lag=0.0, gain=1.0, splay=0.0)
    rig.add("Eye", "Root", (0, -.75, 6.15), part="Weak_Eye", limits=dict(x=(-40, 60), y=(-60, 60), z=(-40, 40)), r=.2, open=True)
    rig.add("Earring", "Head", (.80, .42, 10.02), limits=dict(x=(-70, 70), y=(-20, 20), z=(-70, 70)), r=.08, dangle=dict(stiff=1.1, damp=.15, hang=.9, max=60, clear=False), open=True)      # clear=False: beside the hair it would be turned out until it stands off her head
    rig.layers = [clip_layers(rig)]; return rig


def make():
    rig = build_rig()
    st = style("waxworks", pal=dict(hot="#fff2a0", mid="#ffc42a", cool="#f28a10"))
    cr = Creature("Mother Tallow", rig, st, asym="one brass hoop earring, on her RIGHT; the taper of hair leans to her LEFT",
                  clips=dict(walk=dict(pace=1.25), slam=None, sweep=rake, rap=rap, gaze=gaze, death=death), hero=dict(clip="gaze", t=2.2, yaw=-34, pitch=3, attack="gaze"))
    wx = lambda kind=IVORY, **kw: waxy(**{**kind, **kw}); brass = ("verdigris", dict(base="#ad8234", green="#5d8468", dark="#3a2709", shine="#f8dd94", amount=.18)); PL = lambda r_, a, z: v(r_ * np.cos(np.radians(a)), r_ * np.sin(np.radians(a)), z)

    # ---- the table and its cloth
    top = lambda P: smax(cyl(P, (0, 0, TOP - .55), (0, 0, TOP), 2.98, .16), -P[:, 2] + 3.4, .05)
    drape = lambda P: cone_skirt(P, [(1.35, 3.30), (2.0, 3.12), (3.1, 2.84), (4.15, 2.90), (4.55, 2.92)], 11, .13, .4)
    cloth_ = lambda P: smin(drape(P), top(P), .08); lap = lambda P: smin(cloth_(P), ellipsoid(P, (0, -.70, TOP), (1.05, .92, .38)), .25)
    ed = lambda P: 3.96 + .20 * np.sin(7 * np.arctan2(P[:, 1], P[:, 0])) + .09 * np.sin(12 * np.arctan2(P[:, 1], P[:, 0]) + 1)
    rn = [(97, 1.2, .24), (80, 2.35, .30), (64, 1.5, .25), (112, 2.0, .28), (128, 2.8, .32), (146, 1.1, .24), (161, 2.2, .29), (180, 1.5, .26), (201, 2.7, .31), (222, 1.2, .24), (243, 2.3, .30), (264, 1.5, .26), (287, 2.7, .31), (309, 1.1, .24), (330, 2.1, .29), (349, 1.4, .25), (8, 2.6, .31), (27, 1.2, .24), (45, 2.2, .29)]
    sk, fresh = poured(lap, ed, [(PL(3.3, a, 4.32), l_ * .92 + .25, r) for a, l_, r in rn], .12, .09, .07, hangs=.35)
    cr.add("Skirt", sk, blend(cloth_paint(1, bands=((1.72, .15),)), wx(seed=2, warm=[(PL(2.1, a, TOP + .4), 1.3, .5) for a in (0, 40, 140, 180, 215, 250, 290, 325)]), fresh), detail=2.0, uv=1.15)
    hem_ = lambda P: cone_skirt(P, [(0, 3.80), (.5, 3.66), (1.4, 3.26), (2.6, 2.60)], 11, .13, .4)
    lob = lambda P: (lambda a: 1 + .055 * np.sin(7 * a + 1) + .035 * np.sin(12 * a))(np.arctan2(P[:, 1], P[:, 0]))
    pool = lambda P: ellipsoid(np.stack([P[:, 0] / lob(P), P[:, 1] / lob(P), P[:, 2]], 1), (0, 0, .0), (4.06, 4.06, .42))
    hr = seg_sdf([(PL(3.80, a, -.05), PL(3.66, a, h), .44, .15) for a, h in ((80, .55), (128, .85), (161, .50), (201, .80), (243, .60), (287, .85), (330, .55), (8, .80), (45, .45), (104, .35))], far=1.3, k=.04)      # where the long drips have been landing
    wxh = lambda P: smin(pool(P), hr(P), .34)
    cr.add("Hem", lambda P: smin(hem_(P), wxh(P), .10), blend(cloth_paint(3, bands=((.98, .15),), hem=.35), wx(TALLOW, seed=4), lambda P, N, c: step(.10, -.05, wxh(P) - hem_(P))), detail=1.5)
    # ---- candles along the back and sides of the table
    cs = [(-4, 2.45, 1.05, .30), (14, 2.62, .55, .26), (152, 2.55, .75, .30), (171, 2.40, 1.35, .31), (192, 2.55, .60, .26), (212, 2.42, 1.70, .33), (236, 2.55, .95, .30), (258, 2.40, .60, .27), (283, 2.50, 1.45, .32), (305, 2.55, .80, .28), (327, 2.42, 1.95, .34), (346, 2.60, .65, .25)]; fl = []
    for i, (a, d, h, r) in enumerate(cs):
        c = PL(d, a, TOP - .02); lean = (.05 * np.sin(i * 2.1), .05 * np.cos(i * 1.3)); cr.add("Candles", mesh.candle(c, h, r, 7, lean, wick=False), wx(dict(TALLOW, deep="#9a5a22") if i % 3 == 0 else dict(IVORY, base="#eadcb0", deep="#a8652c"), seed=i, soot=0, under=.2, warm=[(c + v(0, 0, h), .85, .9)]), on="Skirt", crease=60); fl.append((c + v(lean[0], lean[1], h - .03), (lean[0], lean[1], 1), .55 + .12 * (i % 3), .17))
    drip_ = drops([(PL(d + r * .8, a + 5, TOP + h * .97), h * .8, .10) for a, d, h, r in cs if h > .9]); cr.add("Candles", lambda P: drip_(P), wx(seed=5), tris=300)
    m, p = flames(fl, 5); cr.add("Glow_Candles", m, p, on="Skirt")

    # ---- the crystal eye and its cage
    ec, er = v(0, 2.42, 6.42), .92
    def eye_paint(P, N, c):
        q = unit(P - F(ec)); t = np.degrees(np.arccos(np.clip(q @ unit(v(0, 1, .10)), -1, 1))); an = np.arctan2(q[:, 2], q[:, 0]); ray = noise(np.stack([np.cos(an) * 5, np.sin(an) * 5, t * .02], 1), 1.0, 3); swirl = fbm(q * 2.2 + np.stack([t * .012, t * .02, t * 0], 1), 1.6, 7, 3)
        col = mix(fillcol(P, "#3a0f08"), H_("#c4500c"), step(.38, .66, swirl)); col = mix(col, H_("#ffb52a"), step(.62, .76, swirl)); iris = mix(mix(fillcol(P, "#fff0a0"), H_("#ffb21c"), step(12, 26, t + 8 * ray)), H_("#b23a06"), step(26, 39, t + 7 * ray)); col = mix(iris, col, step(38, 43, t)); col = mix(col, H_("#1a0703"), step(44, 41, t) * step(36, 40, t) * .8)
        px, pz = (q @ v(1, 0, 0)), (q @ unit(v(0, -.10, 1))); return mix(col, H_("#120402"), (step(.075, .045, np.abs(px) / np.maximum(1 - (pz / .36) ** 2, .02) ** .5 * 1.0) * step(.36, .33, np.abs(pz))) * step(60, 50, t))
    eye_paint.lit = 1.0; cr.add("Weak_Eye", mesh.ball(ec, er, 16, 10, frame((0, 1, .1))), eye_paint, uv=2.2, note="the crystal eye she sees with: break the cage first")
    for ax, sq in (((.80, .62, .12), 1), ((-.80, .62, .12), 1), ((0, .50, .87), 1)): cr.add("Armor_Cage", mesh.ring(ec, er * 1.24, .072, axis=ax, n=18, m=4), brass, on="Weak_Eye")
    for z in (1, -1): cr.add("Armor_Cage", mesh.lathe(ec + v(0, 0, z * er * 1.10), ec + v(0, 0, z * er * 1.62), [(0, .10), (.25, .17), (.5, .08), (.72, .15), (1, 0)], 7), brass)

    # ---- torso
    w = rig.at("Waist"); nk = rig.at("Neck")
    def trunk(P):
        q = sym(P); d = ellipsoid(P, w + v(0, .02, .25), (.86, .74, .95)); d = smin(d, ellipsoid(P, (0, -.80, 6.25), (.74, .62, 1.15)), .3); d = smin(d, ellipsoid(P, (0, -.72, 7.75), (1.12, .78, .95)), .35)
        d = smin(d, capsule(q, (.25, -.72, 8.30), rig.at("RightUpperArm") + v(-.1, 0, -.06), .38, .33), .3); d = smin(d, sphere(q, rig.at("RightUpperArm2"), .42), .2); return smin(smin(d, capsule(P, (0, -.62, 8.3), nk, .55, .40), .25), ellipsoid(P, (0, -.45, 8.98), (.62, .56, .30)), .12)
    corset = lambda P: smax(trunk(P) - .05, np.maximum(P[:, 2] - (7.45 + .35 * np.abs(P[:, 0])), 4.5 - P[:, 2]), .04)
    lace = lambda P, N, c, col: mix(col, H_(GOLD), np.clip(step(.055, .03, np.abs(np.abs(P[:, 0]) - .30)) + step(.05, .025, np.abs(((P[:, 2] * 1.6 + np.abs(P[:, 0]) * 1.3) % 1) - .5) * .62) * (np.abs(P[:, 0]) < .30) + step(.07, .04, np.abs(P[:, 2] - 7.38 - .35 * np.abs(P[:, 0]))), 0, 1) * (P[:, 1] > -.75) * .9)
    cr.add("UpperTorso", [(trunk, wx(seed=8)), (corset, over(cloth_plain(PLUM, 5), lace))], detail=1.0)
    # shawl with a fringe of coins
    def shawl(P):
        q = P - v(0, -.62, 0); a = np.arctan2(q[:, 1], q[:, 0]); lowz = 7.62 + .22 * np.cos(5 * a + .4) - .30 * np.abs(np.sin(a)) + .55 * np.exp(-((a - np.pi / 2) / .5) ** 2); R_ = smooth_interp(P[:, 2], [7.2, 8.0, 8.55, 8.95, 9.25], [2.04, 1.92, 1.66, 1.00, .54]) * (1 + .045 * np.cos(13 * a)); e = np.hypot(q[:, 0], q[:, 1] * 1.28) - R_; return smax(np.where(e < 0, e * (2 * step(8.45, 8.80, P[:, 2]) - 1), e) * .72 - .11, np.maximum(lowz - P[:, 2], P[:, 2] - 9.22), .05)
    se = lambda P: (lambda q: P[:, 2] - .16 - (lambda a: 7.62 + .22 * np.cos(5 * a + .4) - .30 * np.abs(np.sin(a)) + .55 * np.exp(-((a - np.pi / 2) / .5) ** 2))(np.arctan2(q[:, 1], q[:, 0])))(P - v(0, -.62, 0))
    cr.add("Armor_Shawl", shawl, cloth_plain(WINE, 6, edge=se), on="UpperTorso", tris=760)
    for a in np.arange(-152, 214, 26):
        if 70 < a < 110: continue
        ar = np.radians(a); aa = (ar + np.pi) % (2 * np.pi) - np.pi; lz = 7.62 + .22 * np.cos(5 * aa + .4) - .30 * abs(np.sin(aa)) + .55 * np.exp(-((aa - np.pi / 2) / .5) ** 2); d = v(np.cos(ar), np.sin(ar) / 1.28, 0); R_ = 2.03 / np.hypot(d[0], d[1] * 1.28); c = v(0, -.62, 0) + d * R_ * .98 + v(0, 0, lz - .10); o_ = unit(d); cr.add("Armor_Shawl", mesh.lathe(c - o_ * .045, c + o_ * .045, [(0, .17), (1, .17)], 7), brass)

    # ---- upper arms: bell sleeves that hang from the forearms
    for n_, s in (("*UpperArm", 1),): sh, el = rig.at("RightUpperArm"), rig.at("RightLowerArm"); cr.pair(n_, lambda P, sh=sh, el=el: smin(capsule(P, sh, el, .36, .29), ellipsoid(P, sh * .5 + el * .5, (.36, .36, .7), frame(el - sh)), .12), cloth_plain(WINE, 7), detail=.55)
    el, wr = rig.at("RightLowerArm"), rig.at("RightHand"); fd = unit(wr - el); hx = unit(v(fd[0], fd[1], 0)); L_ = float(np.linalg.norm(wr - el)); sd = np.cross(hx, v(0, 0, 1))
    def sleeve(P):
        q = P - F(el); u = q @ hx; z = q[:, 2]; y = q @ sd; hu, hz = float((wr - el) @ hx), float(wr[2] - el[2]); t = np.clip(u / hu, -.2, 1.15); poly = [(-.30, -.05), (hu * .80, hz * .80 + .18), (hu * 1.02, hz * .86 - .1), (hu * 1.20, hz * .25 - 1.30), (hu * .92, hz * .1 - 1.75), (hu * .55, -1.05), (hu * .15, -.72)]
        flat = poly2(np.stack([u, z], 1), poly); fold = .13 * np.sin(u * 4.2 + z * 1.2) * step(.2, 1.6, hz * t - z); body = smax(np.abs(y - fold) * .85 - (.13 + .10 * step(.9, .0, hz * t - z)), flat, .10); return smin(body, capsule(P, el, el + (wr - el) * .84, .33, .31), .22)
    cr.pair("*LowerArm", [(sleeve, cloth_plain(WINE, 9, edge=lambda P: -(poly2(np.stack([(P * F([1, 1, 1]) - F(el)) @ hx, P[:, 2] - el[2]], 1), [(-.4, 1), (3, 3), (2.26, -.06), (1.70, -1.42), (1.05, -.80), (.2, -.5), (-.5, 0)])))), (lambda P: capsule(P, el + (wr - el) * .70, wr, .22, .19), wx(seed=10))], detail=1.1)
    hnd, tp = conjurer(wr, (-.10, 1, -.28), (-.15, -.28, -1), -1, 1.45, (10, 42), .24); cr.pair("*Hand", hnd, wx(dict(IVORY, base="#eadcb2"), seed=11, under=.06, soot=.08), detail=1.5)
    # lower arms: bare wax with bangles, hands cupped round the eye
    s2, e2, w2 = rig.at("RightUpperArm2"), rig.at("RightLowerArm2"), rig.at("RightHand2")
    cr.pair("*UpperArm2", lambda P: smin(capsule(P, s2, e2, .30, .24), ellipsoid(P, s2 * .55 + e2 * .45, (.31, .31, .5), frame(e2 - s2)), .1), wx(seed=12), detail=.6)
    cr.pair("*LowerArm2", lambda P: smin(capsule(P, e2, w2, .25, .18), sphere(P, e2, .28), .1), wx(seed=13), detail=.6)
    for t in (.62, .78): cr.pair("*LowerArm2", mesh.ring(e2 + (w2 - e2) * t, .27, .055, axis=w2 - e2, n=9, m=4), brass)
    h2, _ = conjurer(w2, (-.12, .86, .22), (-1, .10, -.05), 1, 1.25, (6, 34), .20, .105, .16, .25); cr.pair("*Hand2", h2, wx(dict(IVORY, base="#eadcb2"), seed=14, under=.06, soot=.08, warm=[(ec, 1.6, .45)]), detail=1.4)

    # ---- head: a hollow wax mask lit from inside, tears of wax, hair wound into one tall taper
    o = rig.at("Head") + v(0, .0, -.08); u = 1.12; U = lambda x, y, z: o + v(x, y, z) * u; cr.add("Neck", lambda P: smin(capsule(P, nk + v(0, -.05, -.15), rig.at("Head"), .35, .32), sphere(P, nk, .42), .1), wx(seed=15), detail=.6)
    slit = lambda q, y: ellipsoid(q, (.285, y, .80), (.185, .30, .092), rot(0, -24, 0))
    def grin(p, y, k_=1.0): e = np.stack([p[:, 0], p[:, 1], p[:, 2] - 1.15 * p[:, 0] ** 2], 1); return ellipsoid(e, (0, y, .17), (.33 * k_, .32, .058 * k_))
    def mask(P):
        p = (P - o) / F(u); q = sym(p); d = ellipsoid(p, (0, .14, .98), (.66, .76, .82)); d = smin(d, ellipsoid(p, (0, .44, .34), (.43, .46, .54)), .16); d = smin(d, ellipsoid(p, (0, .70, -.08), (.20, .20, .24)), .14)
        d = smin(d, ellipsoid(q, (.36, .66, .58), (.17, .20, .13), rot(0, -18, 0)), .1); d = smin(d, ellipsoid(q, (.27, .84, 1.00), (.27, .15, .075), rot(0, -22, 0)), .07); d = smin(d, capsule(p, (0, 0, -.2), (0, .1, .5), .34, .40), .15)
        d = smin(d, chain(p, [(0, .84, .98), (0, 1.05, .64), (.0, 1.13, .46), (0, 1.02, .40)], [.075, .10, .11, .07], .05), .07); d = smin(d, ellipsoid(p, (0, .86, .06), (.20, .13, .07)), .05)
        d = sub(d, slit(q, 1.0), .03); return sub(d, grin(p, 1.02), .03) * F(u)
    tears = drops([(U(.30, .86, .70), 1.05, .095), (U(-.27, .88, .70), 1.55, .11), (U(-.40, .80, .74), .85, .08), (U(.18, .93, .13), .55, .07)], lambda p, t: (0, -.10 * min(t, 1), 0))
    locks = drops([(U(s * x, y, z), l_, r) for s in (-1, 1) for x, y, z, l_, r in ((.62, .20, .95, 1.75, .17), (.66, -.05, .95, 2.15, .18), (.56, -.32, .95, 2.5, .19))] + [(U(0, -.56, .9), 2.3, .20)])
    dark = lambda P, N_, c, col: (lambda p: mix(col, H_("#6a2408"), step(.05, -.05, np.minimum(slit(sym(p), .98), grin(p, 1.0))) * .85))((P - o) / F(u))
    cr.add("Head", [(lambda P: smin(mask(P), tears(P), .05), over(wx(dict(IVORY, base="#eee0b8", light="#fffbe8"), seed=16, soot=.06, under=.35, warm=[(U(.28, .9, .8), .30, .45), (U(-.28, .9, .8), .30, .45), (U(0, .9, .2), .30, .35)]), dark)), (locks, wx(TALLOW, seed=17))], detail=2.4, uv=1.5, focus=lambda P: step(.2, .7, P[:, 1]))
    gf = lambda P: (lambda p: np.minimum(ellipsoid(sym(p), (.285, .74, .80), (.20, .14, .12), rot(0, -24, 0)), grin(p, .72, 1.06)) * F(u))((P - o) / F(u)); cr.add("Glow_Face", lambda P: smax(gf(P), P[:, 1] - U(0, .83, 0)[1], .02), ("glow", dict(hot="#fff3b0", mid="#ffc02a", cool="#ff9a14", freq=.8)), on="Head", tris=420)
    # head band with a coin, knotted
    band = lambda P: (lambda p: smax(np.abs(ellipsoid(p, (0, .14, 1.02), (.70, .80, .80))) - .055, np.abs(p[:, 2] - 1.22 + .10 * p[:, 1]) - .10, .03) * F(u))((P - o) / F(u)); cr.add("Head", band, cloth_plain(WINE, 11), tris=300)
    c = U(0, .90, 1.16); cr.add("Head", mesh.lathe(c - v(0, .05, 0), c + v(0, .10, .01), [(0, .24), (.7, .24), (1, .17)], 10), brass)
    for i, x in enumerate((-.36, .36)): c = U(x, .80, 1.15); cr.add("Head", mesh.lathe(c, c + unit(v(x, 1, 0)) * .10, [(0, .15), (1, .14)], 7), brass)
    # the taper
    z0, z1 = o[2] + 1.30 * u, 13.34
    def cen(t): return np.stack([-.62 * t ** 1.6 - .10 * np.sin(5 * t), o[1] + .06 * u - .42 * t - .10 * np.sin(4.5 * t)], -1)
    def hair(P):
        t = np.clip((P[:, 2] - z0) / (z1 - z0), -.25, 1.0); tt = np.clip(t, 0, 1); c = cen(tt); x, y = P[:, 0] - c[:, 0], P[:, 1] - c[:, 1]; a = np.arctan2(y, x); R_ = smooth_interp(t, [-.25, 0, .20, .45, .72, 1], [.72, .90, .98, .70, .40, .19]); lob = np.abs(np.cos(1.5 * a - 5.2 * t)) ** .7; r_ = np.hypot(x, y) - R_ * (.76 + .30 * lob); return smax(r_ * .62, np.maximum(P[:, 2] - z1, z0 - .30 - P[:, 2]), .08)
    hd_ = lambda P: smin(hair(P), hrun(P), .08); hrun = runs(hair, [(v(-.55, .2, 12.95), 1.2, .11), (v(-.3, .75, 12.4), 1.5, .13), (v(.5, .3, 12.3), 1.1, .12), (v(-.9, -.1, 12.3), 1.3, .12)], hangs=.1)
    cr.add("Hair", hd_, wx(dict(IVORY, base="#dcc48a", deep="#7a4216"), seed=18, warm=[(v(*cen(np.array([1.0]))[0], z1), 1.0, .9)]), on="Head", detail=1.7)
    c = cen(np.array([1.0]))[0]; m, p = flames([(v(c[0], c[1], z1 - .06), (-.18, -.05, 1), .72, .23)], 7); cr.add("Glow_Taper", m, p, on="Head")
    e0 = rig.at("Earring"); cr.add("Earring", mesh.ring(e0 - v(0, 0, .40), .38, .062, axis=(1, 0, 0), n=12, m=4), brass)
    for a in ("RightHand2", "LeftHand2", "RightHand", "LeftHand"): cr.touch("Weak_Eye", a)
    make_clips = cr.clips; cr.clips = lambda: tighten(rig, make_clips(), [n + q + t for n in ("Right", "Left") for t in ("", "2") for q in ("UpperArm", "LowerArm", "Hand")])
    return cr
