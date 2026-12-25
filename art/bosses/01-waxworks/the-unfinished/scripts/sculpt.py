"""The Unfinished: a showman's giant whose sculptor walked out half-way.  Its right half is a polished wax strongman, its left half is still pipe, wire and one lit candle
behind bare ribs.  A pair of steel calipers does the work of the hand that was never made."""
from kit import *
from waxlib import *
from armature import *
from moves import snip, feel, hold_feet

IVORY = dict(base="#e0cb96", deep="#8a4d1e", light="#fbf1d2"); RAW = dict(base="#c69a55", deep="#64340f", light="#ecd096")
NAVY, CREAM, INK = "#27405c", "#e6d8b0", "#1b1512"


def make():
    H = 12.2; rig = humanoid(height=H, legs=.40, shoulders=1.12, arms=1.02, hunch=.22, head=1.3, stance=1.2, bulk=1.2, foot=1.05)
    for n, p, r in (("RightUpperArm", (2.55, -.15, 9.25), .80), ("RightLowerArm", (3.12, -.35, 6.35), .60), ("RightHand", (3.22, -.10, 3.95), .50), ("LeftUpperArm", (-2.25, -.15, 9.60), .40), ("LeftLowerArm", (-3.02, -.38, 6.85), .34), ("LeftHand", (-3.16, -.05, 4.45), .30)): rig.move(n, at=p); rig.j[n]["r"] = r
    for n, r in (("Root", 1.05), ("Waist", 1.0), ("LeftUpperLeg", .46), ("LeftLowerLeg", .38), ("LeftFoot", .36), ("RightLowerLeg", .58), ("RightFoot", .46)): rig.j[n]["r"] = r
    piv = rig.at("LeftHand") + v(-.02, .02, -.62)
    for n, r in (("CaliperIn", .25), ("CaliperOut", .27)): rig.add(n, "LeftHand", piv, limits=dict(x=(-5, 5), y=(-5, 5), z=(-45, 45)), r=r)
    st = style("waxworks", pal=dict(hot="#fff2a0", mid="#ffc42a", cool="#f28a10"))
    cr = Creature("The Unfinished", rig, st, asym="its RIGHT half is finished wax; its LEFT half is bare pipe and wire with steel calipers for a hand", clips=dict(walk=dict(pace=1.3, neck=4), slam=dict(wind=1.95, hold=.9), sweep=dict(arm="Left", wind=1.7, lift=66), snip=snip), hero=dict(clip="sweep", t=1.55, yaw=-29, pitch=4, attack="snip", glow=.6, fill=.97))
    rig.layers = [feel]
    iron = ("metal", dict(base="#5a5250", rust="#7a4122", dark="#1c1817", shine="#c5b8a8", rusty=.5, wear=.9)); tin_ = ("metal", dict(base="#a7a49b", rust="#8a5a34", dark="#5a554e", shine="#f2ece0", rusty=.25, wear=.8)); steel = ("metal", dict(base="#8d9298", rust="#7a4d2c", dark="#3a3c40", shine="#eef2f4", rusty=.3, wear=1.0))
    timber = ("wood", dict(base="#a5773f", dark="#4a2c14", light="#d8ac6c", axis=(0, 0, 1))); board = ("wood", dict(base="#8a6238", dark="#3b2413", light="#c79a63", axis=(1, .1, 0))); brass = ("verdigris", dict(base="#b08433", green="#5d8468", dark="#3a2709", shine="#f8dc92", amount=.2))
    boot = leathery("#3a2620", "#8a6448", 4, splash=.35); wx = lambda kind=IVORY, **kw: waxy(**{**kind, **kw})
    sr, er, wr = (rig.at("Right" + n) for n in ("UpperArm", "LowerArm", "Hand")); sl, el, wl = (rig.at("Left" + n) for n in ("UpperArm", "LowerArm", "Hand"))
    hr, kr, ar = (rig.at("Right" + n) for n in ("UpperLeg", "LowerLeg", "Foot")); hl, kl, al = (rig.at("Left" + n) for n in ("UpperLeg", "LowerLeg", "Foot"))

    def striped(P, N, c):
        """Painted trunks: broad navy and cream stripes that fan out from the waist."""
        a = np.arctan2(P[:, 0] - .15, P[:, 1] + .1) * 7.2 + .25 * np.sin(P[:, 2] * 2); m = step(-.16, .16, np.sin(a)); col = mix(fillcol(P, NAVY), H_(CREAM), m) * (.80 + .36 * fbm(P / 2, 1.8, 3, 3))[:, None]
        col = mix(col, H_("#b98a32") * (.8 + .4 * fbm(P / 2, 4, 6, 2))[:, None], step(.03, 0, np.abs(P[:, 2] - 3.80) - .075) * (P[:, 2] < 4.1)); col = mix(col, H_("#c9a566"), step(.60, .72, fbm(P / 2, 2.6, 5, 3)) * .8); return mix(mix(col, H_("#140f12"), .75 * c["cav"] + .45 * (1 - c["ao"])), H_("#f4e6c0"), .45 * c["edge"])

    # ================ the finished figure, whole; the wax half is cut out of it and the wires follow it
    def body(P):
        q = sym(P); d = ellipsoid(P, (0, .10, 8.35), (1.95, 1.22, 1.70)); d = smin(d, ellipsoid(P, (0, .08, 6.35), (1.30, .98, 1.5)), .55)
        d = smin(d, ellipsoid(q, (1.50, -.25, 8.15), (.72, .85, 1.25), rot(0, 14, 0)), .3); d = smin(d, capsule(q, (.30, -.05, 9.95), (2.05, -.15, 9.45), .60, .74), .35); d = smin(d, capsule(P, (0, .05, 9.4), (0, .50, 10.5), .74, .66), .3)
        d = smin(d, ellipsoid(q, (.96, .98, 8.66), (1.02, .56, .70), rot(-10, 0, -14)), .10); d = smin(d, capsule(q, (.22, .98, 9.58), (1.7, .50, 9.70), .12, .14), .26)                 # pecs, collar bones
        for z, x, r in ((7.34, .37, .35), (6.72, .36, .34), (6.12, .33, .32)): d = smin(d, ellipsoid(q, (x, 1.02 - .05 * (7.3 - z), z), (r, .20, .28)), .05)
        for i in range(3): d = smin(d, capsule(q, (1.36 - .10 * i, .72, 7.62 - .36 * i), (1.66 - .12 * i, .15, 7.95 - .36 * i), .13, .11), .22)                                                 # the muscle over the ribs
        return sub(d, capsule(P, (0, 1.42, 9.2), (0, 1.40, 5.9), .10, .07), .10)
    cutx = lambda P: smooth_interp(P[:, 2], [5.2, 5.9, 6.7, 7.5, 8.3, 9.0, 9.6, 10.6], [-.75, -.85, -.35, .22, .30, .05, -.55, -.35]) + .34 * (fbm(P, (.5, .9, 1.1), 5, 2) - .5) * 2
    waxhalf = lambda P: smax(smin(body(P), sphere(P, sr, .92), .3), cutx(P) - P[:, 0], .10)
    pp, _ = scatter(waxhalf, (-1.2, -1.2, 5.6), (.7, 1.3, 9.9), 26, 4, lambda P, N: N[:, 0] < -.6, .42); rnd = np.random.default_rng(3); blobs = pellets(pp, rnd.uniform(.20, .36, len(pp)))
    tears = drops([((-.42, .85, 9.62), 1.0, .16), ((.02, 1.22, 8.35), .9, .15), ((-.30, .95, 6.75), 1.3, .19), ((-.72, .55, 6.05), 1.0, .17), ((-.62, -.55, 6.1), 1.2, .18)])
    trunk = lambda P: smin(smin(waxhalf(P), blobs(P), .10), tears(P), .14)
    raw = lambda P, N, c: step(.62, .30, P[:, 0] - cutx(P) + .25 * (fbm(P, 2.0, 8, 2) - .5)); fl = v(-.72, .18, 7.35)

    def rake(P, N, c, col):
        """Marks of the toothed tool in the raw wax, and the sculptor's blue pencil on the finished side."""
        r = raw(P, N, c); w = np.sin(P @ v(3, 7, 15) + 2.2 * np.sin(P[:, 2] * 1.3)); col = mix(col, H_("#5d300f"), step(.55, .95, w) * r * .45); b = np.zeros(len(P), F); f = P[:, 1] > .4
        for z in (9.12, 8.28, 7.55, 6.95): b = np.maximum(b, step(.055, .03, np.abs(P[:, 2] - z - .10 * P[:, 0])) * f * (P[:, 0] < 1.9) * (np.sin(P[:, 0] * 15) > -.2))
        for x in (.62, 1.32): b = np.maximum(b, step(.055, .03, np.abs(P[:, 0] - x)) * f * (np.sin(P[:, 2] * 15) > -.2) * (P[:, 2] > 6.8))
        return mix(col, H_("#4a6d96"), b * .75 * (1 - r))
    cr.add("UpperTorso", trunk, over(blend(wx(seed=2), wx(RAW, seed=3, warm=[(fl + v(.6, 0, .6), 1.5, .8)]), raw), rake), detail=1.6)

    # ---- spine, collar bone, ribs
    s0, s1 = v(-.22, -.42, 5.2), v(-.16, -.02, 10.0); cr.add("UpperTorso", pipe(s0, s1, .20), iron)
    cr.add("UpperTorso", pipe(v(-.15, -.10, 9.55), sl, .19), iron); cr.add("UpperTorso", mesh.ball(sl, .50, 9, 6), iron)
    ribs = None
    for z, dz in ((9.05, -.25), (8.35, -.38), (7.62, -.42), (6.92, -.35), (6.2, -.15)): ribs = wire([s0 + (s1 - s0) * (z - 5.2) / 4.8] + hoop(body, (-.25, .1, z), 238, 96, 8, -.02, lambda u: dz * u), .105, 5, 2) + ribs
    for a in (200, 148): ribs = wire([ray(body, (-.25, .1, z), (np.cos(np.radians(a)), np.sin(np.radians(a)), 0)) for z in (9.35, 8.6, 7.8, 7.0, 6.2, 5.65)], .075, 4, 2) + ribs
    cr.add("UpperTorso", ribs, tin_)
    pd = drops([(sl + v(*q), l, r) for q, l, r in (((-.38, .34, .1), 1.0, .17), ((.10, .52, .1), 1.5, .18), ((.55, .30, 0), .8, .15), ((.42, -.42, .1), 1.2, .17), ((-.30, -.45, .1), .8, .16), ((1.05, .16, .02), .75, .13))])
    cr.add("UpperTorso", lambda P: smin(smin(ellipsoid(P, sl + v(.05, 0, .22), (.66, .64, .46)), capsule(P, sl + v(.2, 0, .18), sl + v(1.25, .05, .06), .36, .25), .2), pd(P), .16), wx(seed=31, warm=[(fl + v(0, 0, 1.6), 1.1, .5)]), detail=.9)
    # ---- the candle where a heart would be
    cr.add("UpperTorso", mesh.lathe(fl + v(0, 0, -.42), fl + v(0, 0, -.28), [(0, .20), (.3, .62), (1, .70), (.8, .50)], 10), brass); cr.add("UpperTorso", mesh.rod(fl + v(.1, -.05, -.36), v(-.22, -.25, 6.95), .09, n=5), iron)
    cr.add("UpperTorso", mesh.candle(fl + v(0, 0, -.34), .72, .40, 8), wx(seed=4, soot=0, warm=[(fl + v(0, 0, .5), .8, .8)]))
    m, p = flames([(fl + v(0, 0, .42), (0, 0, 1), 1.45, .46)], 8); cr.add("Weak_Heart", m, p, on="UpperTorso", note="the candle burning behind the bare ribs on its left side")

    # ================ hips: striped trunks and a champion's belt that stop where the sculptor stopped
    def hips(P): q = sym(P); d = ellipsoid(P, (0, .02, 5.15), (1.42, 1.05, .85)); return smin(d, ellipsoid(q, (1.12, 0, 4.75), (.98, 1.02, .85)), .3)
    hcut = lambda P: -.35 + .3 * (fbm(P, 1.2, 9, 2) - .5) * 2 + .5 * step(5.2, 4.2, P[:, 2])
    hdrip = drops([((-.42, .72, 4.95), 1.75, .20), ((-.10, .95, 4.75), 1.15, .17), ((-.55, -.60, 4.95), 1.5, .20), ((-.30, -.05, 4.5), 1.7, .22)])
    cr.add("LowerTorso", lambda P: smin(smax(hips(P), hcut(P) - .12 - P[:, 0], .10) + lumps(P, 5, .05, 1.6), hdrip(P), .15), wx(RAW, seed=5), detail=1.1); cr.layer("LowerTorso", lambda P: smax(hips(P) - .07, hcut(P) + .10 - P[:, 0], .04), striped)
    waist = lambda P: smin(smin(hips(P), body(P), .3), sphere(P, rig.at("Waist"), 1.0), .5)
    cr.add("LowerTorso", lambda P: smax(smax(np.abs(waist(P) - .08) - .14, np.abs(P[:, 2] - 5.66 - .10 * P[:, 1]) - .30, .06), hcut(P) + .25 - P[:, 0], .05), leathery("#5c3a22", "#a87a4a", 2, splash=.2), detail=.9)
    bc = snap(waist, (.42, 1.4, 5.76), .16); bn = normal(waist, bc); B = frame((0, 0, 1), bn)
    cr.add("LowerTorso", mesh.plate([(x * .56, y * .44) for x, y in mesh.ngon(12, 1)], .16, bc, B, .04), brass); cr.add("LowerTorso", mesh.plate(mesh.star(5, .34, .15), .12, bc + bn * .12, B, .03), brass)
    for q in (28, -4, -40): c = snap(waist, (2 * np.cos(np.radians(q)), 2 * np.sin(np.radians(q)), 5.70), .16); cr.add("LowerTorso", mesh.plate([(x * .22, y * .22) for x, y in mesh.ngon(6, 1)], .10, c, frame((0, 0, 1), normal(waist, c)), .03), brass)
    cr.add("LowerTorso", wire([bc + v(-.35, -.05, -.05)] + hoop(waist, (0, .0, 5.68), 112, 262, 7, .02), .075, 4, 2) + wire(hoop(hips, (0, .0, 4.95), 105, 262, 7, .02), .075, 4, 2), tin_)
    cr.add("LowerTorso", pipe(v(.2, -.05, 5.05), hl, .22), iron); cr.add("LowerTorso", mesh.ball(hl, .50, 9, 6), iron); cr.add("LowerTorso", mesh.box((-.62, -.05, 5.15), (.85, .95, .62), .05, rot(0, 6, 0)), timber)

    # ================ right leg: finished, boots laced, one foot still screwed to the modelling stand
    thigh = lambda P: smin(smin(capsule(P, hr, kr, .98, .66), ellipsoid(P, hr * .55 + kr * .45 + v(.12, .32, 0), (.78, .72, 1.05)), .25), ellipsoid(P, kr + v(0, .30, .05), (.50, .42, .48)), .12)
    cr.add("RightUpperLeg", thigh, wx(seed=2)); cr.layer("RightUpperLeg", lambda P: smax(thigh(P) - .09 - .07 * step(4.0, 3.72, P[:, 2]), 3.70 + .06 * np.sin(4 * np.arctan2(P[:, 1], P[:, 0] - hr[0])) - P[:, 2], .06), striped)
    shin = lambda P: smin(capsule(P, kr, ar, .60, .44), ellipsoid(P, kr * .62 + ar * .38 + v(.05, -.25, 0), (.64, .62, .85)), .25); top = lambda P: 2.02 + .16 * np.cos(np.arctan2(P[:, 0] - kr[0], P[:, 1]))
    cr.add("RightLowerLeg", shin, wx(seed=2)); cr.layer("RightLowerLeg", lambda P: smax(shin(P) - .09 - .08 * step(1.72, 1.95, P[:, 2]), P[:, 2] - top(P), .06), boot)
    cr.add("RightFoot", shapes.boot(rig, "RightFoot", 1.0, 1.0, 0), boot); slab = [(-1.15, -1.15), (.35, -1.30), (1.15, -.75), (1.05, .55), (1.25, 1.35), (.2, 1.62), (-.75, 1.40), (-1.1, .5)]
    cr.add("RightFoot", mesh.plate([(x, -y) for x, y in slab], .36, (ar[0], .38, .18), rot(90, 0, 0), .05), board)
    for i in range(3): z = 1.15 + .27 * i; w = .20; c = snap(shin, (ar[0], 1.5, z), .12); cr.add("RightLowerLeg", mesh.rod(c + v(-w, -.04, -.06), c + v(w, -.04, .08), .045, n=4) + mesh.rod(c + v(-w, -.04, .08), c + v(w, -.04, -.06), .045, n=4), "#d9c79a")
    cr.add("LeftUpperLeg", pellets([hl + (kl - hl) * t + v(*q) for t, q in ((.10, (.10, .32, 0)), (.18, (-.28, .22, 0)), (.24, (.16, -.30, 0)), (.30, (-.05, .34, 0)), (.14, (.36, .02, 0)), (.40, (.12, .24, 0)))], [.34, .30, .32, .27, .30, .22], .14), wx(RAW, seed=33), tris=260)
    # ================ left leg: pipe, calf wires and a floor flange
    cr.add("LeftUpperLeg", pipe(hl, kl, .22), iron); cr.add("LeftUpperLeg", mesh.ball(kl, .40, 8, 6), iron); cr.add("LeftUpperLeg", sum((bowed(hl + v(0, 0, -.2), kl + v(0, 0, .25), .82, .085, q) for q in (10, 100, 190, 280)), None), tin_)
    cr.add("LeftUpperLeg", mesh.ring(hl * .58 + kl * .42, .80, .07, kl - hl, 10, 4), tin_)
    cr.add("LeftLowerLeg", pipe(kl, al, .20), iron); cr.add("LeftLowerLeg", mesh.ball(kl, .36, 8, 6), iron); cr.add("LeftLowerLeg", sum((bowed(kl + v(0, 0, -.25), al + v(0, 0, .1), .58, .08, q) for q in (60, 180, 300)), None), tin_)
    cr.add("LeftFoot", mesh.lathe((al[0], al[1], .30), al + v(0, 0, .25), [(0, .85), (.16, .85), (.20, .46), (.75, .36), (1, .40)], 12), iron)
    cr.add("LeftFoot", mesh.plate([(-.95, .85), (.35, 1.05), (.9, .6), (.75, -.9), (-.15, -1.25), (-.85, -1.0)], .32, (al[0], .15, .16), rot(90, 0, 0), .05), board)
    for q in (45, 135, 225, 315): cr.add("LeftFoot", nut(v(al[0] + .64 * np.cos(np.radians(q)), al[1] + .64 * np.sin(np.radians(q)), .46), (0, 0, 1), .13, .16), brass)

    # ================ right arm
    def fist(P):
        q = (P - wr) / F(.86); d = smin(capsule(q, (0, 0, .1), (0, .05, -1.0), .74, .86), box(q, (.02, .08, -1.55), (.62, 1.08, .75), .42), .3)
        for i in range(4): y = -.86 + .60 * i; e = .06 * (i in (1, 2)); d = smin(d, chain(q, [(.36, y, -1.70), (.34, y, -2.42 - e), (-.50, y, -2.50 - e), (-.56, y, -1.85)], [.34, .345, .33, .28], .03), .05)
        return smin(d, chain(q, [(-.10, 1.02, -.95), (-.62, 1.28, -1.55), (-.92, .62, -2.10)], [.40, .37, .31], .06), .08) * F(.86)
    upper = lambda P: smin(smin(capsule(P, sr, er, .92, .62), ellipsoid(P, sr + v(.18, 0, -.25), (.98, 1.0, 1.15)), .2), ellipsoid(P, sr * .42 + er * .58 + v(0, .30, 0), (.74, .74, .95)), .14); fore = lambda P: smin(capsule(P, er, wr, .62, .52), ellipsoid(P, er * .68 + wr * .32 + v(.05, 0, 0), (.84, .80, .98)), .25)
    cr.add("RightUpperArm", upper, wx(seed=2)); cr.add("RightLowerArm", fore, wx(seed=2)); cr.layer("RightLowerArm", lambda P: smax(fore(P) - .10, np.abs(P[:, 2] - 4.52) - .42, .05), leathery("#5c3a22", "#a87a4a", 6, splash=.2)); cr.add("RightHand", fist, wx(seed=2), detail=2.0)
    rd = drops([(er + v(.10, -.62, -.05), 1.05, .17), (er + v(.42, -.42, .0), .7, .15), (er + v(-.22, -.52, .05), .6, .14)]); cr.add("RightUpperArm", lambda P: smin(rd(P), ellipsoid(P, er + v(.10, -.42, .12), (.42, .24, .26)), .16), wx(seed=2), tris=170)
    mc = sr + v(.40, 0, .10); MR = rot(0, -13, 0); chip = lambda P: np.minimum(gem(P, mc + MR @ v(.95, 1.15, .95), (.55, .55, .5), 9, 3), gem(P, mc + MR @ v(.9, -1.2, -.35), (.4, .45, .5), 9, 5))

    def mould(P):
        q = local(P, mc, MR); w = np.abs(q[:, 1]); d = box(q, (.10, 0, .12), (.78, 1.18, .88), .26); d = np.minimum(d, box(q, (.06, 0, -.92), (.70, 1.02, .42), .18)); d = np.minimum(d, box(q, (.12, 0, .02), (.10, 1.36, 1.10), .08))                 # two stacked blocks and the parting flange
        d = np.minimum(d, np.minimum(ellipsoid(q, (.88, 0, .16), (.24, .44, .44)), box(q, (.90, 0, -.92), (.14, .16, .30), .08))); return smax(smax(smax(d, -chip(P), .03), .06 - upper(P), .05), sr[0] - .05 - P[:, 0], .06)
    chalk = lambda P, N, c: mix(mix(fillcol(P, "#dedbd0") * (.82 + .28 * fbm(P / 2, 1.6, 4, 3))[:, None], H_("#8d8474"), np.clip(.8 * c["cav"] + .5 * (1 - c["ao"]) + step(.62, .75, fbm(P / 2, 2.2, 9, 3)) * .5, 0, .8)), H_("#fbf9f2"), .7 * c["edge"])
    cr.add("Armor_Mould", mould, chalk, on="RightUpperArm", detail=1.3); band = [mc + MR @ v(.52, y, z) for y, z in ((-1.02, -1.28), (-1.24, -.70), (-1.26, .60), (-.92, 1.06), (.92, 1.06), (1.26, .60), (1.24, -.70), (1.02, -1.28))]
    cr.add("Armor_Mould", mesh.sweep(band, .17, sec=[(-1, -.32), (1, -.32), (1, .32), (-1, .32)], ref=MR @ v(1, 0, 0)), iron); cr.add("Armor_Mould", wingnut(mc + MR @ v(.52, 0, 1.18), MR @ v(0, 0, 1), (0, 1, 0), .42), brass)
    # ================ left arm and the calipers
    cr.add("LeftUpperArm", pipe(sl, el, .17), iron); cr.add("LeftUpperArm", mesh.ball(sl, .44, 9, 6) + mesh.ball(el, .36, 8, 6), iron); cr.add("LeftUpperArm", sum((bowed(sl + v(0, 0, -.3), el + v(0, 0, .25), .62, .08, q) for q in (30, 150, 270)), None), tin_)
    cr.add("LeftLowerArm", pipe(el, wl, .15), iron); cr.add("LeftLowerArm", mesh.ball(el, .33, 8, 6) + mesh.ball(wl, .28, 8, 5), iron); cr.add("LeftLowerArm", coil(el + v(0, 0, -.3), wl + v(0, 0, .3), .38, .06, 6, R2=.26), tin_)
    cr.add("LeftHand", mesh.ball(wl, .32, 8, 5) + mesh.rod(wl, piv, .15, n=6) + mesh.rod(piv - v(0, .24, 0), piv + v(0, .30, 0), .40, n=10, ch=.05), steel); cr.add("LeftHand", wingnut(piv + v(0, .36, 0), (0, 1, 0), (0, 0, 1), .34), brass)
    sec = [(-.5, -1), (.5, -1), (.5, 1), (-.5, 1)]
    for s, n, y in ((-1, "CaliperOut", .10), (1, "CaliperIn", -.10)):
        path = spline([piv + v(s * x, y, z) for x, z in ((-.12, .36), (.10, -.02), (.62, -.55), (.98, -1.35), (.92, -2.15), (.52, -2.80), (.05, -3.20))], 3); rs = np.interp(np.linspace(0, 1, len(path)), [0, .12, .5, .85, 1], [.20, .34, .27, .19, .05])
        cr.add(n, mesh.sweep(path, list(rs), sec=sec, ref=(0, 1, 0)), steel)

    # ================ head: a handsome half, and the cage it was built on
    N = rig.at("Neck"); u = 1.42; o = N + v(0, .02, 0); U = lambda x, y, z: o + v(x, y, z) * u

    def skull(P):
        p = (P - o) / F(u); q = sym(p); d = ellipsoid(p, (0, .04, 1.08), (.66, .80, .74)); d = smin(d, ellipsoid(p, (0, .34, .48), (.50, .54, .56)), .16); d = smin(d, box(q, (.18, .66, .04), (.20, .20, .17), .13), .12); d = smin(d, capsule(p, (0, -.1, -.1), (0, .05, .6), .46, .46), .15)
        d = smin(d, capsule(q, (.10, .86, .99), (.52, .66, 1.10), .085, .07), .06); d = smin(d, ellipsoid(q, (.42, .55, .55), (.17, .22, .13)), .1); d = sub(d, ellipsoid(q, (.29, .92, .82), (.19, .17, .13)), .05)
        d = smin(d, chain(p, [(0, .86, .98), (0, 1.04, .64), (0, .94, .54)], [.075, .13, .11], .05), .05); d = smin(d, ellipsoid(q, (.66, -.02, .74), (.09, .18, .25)), .05); d = smin(d, capsule(q, (0, .87, .30), (.18, .80, .28), .07, .05), .06); return d * F(u)
    fcut = lambda P: o[0] - .10 * u - P[:, 0] + .10 * np.sin(P[:, 2] * 3.1)
    chin = drops([(U(.0, .84, .02), .85, .13), (U(.22, .74, .0), .5, .115), (U(.36, .30, .08), .62, .12)])

    def rouge(P, N_, c, col):
        """Painted like a shop dummy: pink cheek, dark lid, red lip."""
        p = (P - o) / F(u); col = mix(col, H_("#c8674a"), np.exp(-(length((p - v(.46, .70, .52)) / v(.22, .3, .17))) ** 2) * .55); col = mix(col, H_("#54301c"), np.exp(-(length((p - v(.29, .86, .84)) / v(.27, .3, .20))) ** 2) * .55); return mix(col, H_("#a83f32"), step(.17, .11, length((p - v(.10, .90, .22)) * v(.62, 1, 1.5))) * .85)
    cr.add("Armor_Face", lambda P: smin(smin(smax(skull(P), fcut(P), .04), smax(ellipsoid(P, U(.09, .84, .215), (.17 * u, .10 * u, .055 * u)), fcut(P), .02), .03), chin(P), .10), over(wx(dict(IVORY, base="#e6d0a0"), seed=20, soot=.1), rouge), on="Head", detail=2.4, uv=1.4)
    lock = lambda P: smooth_interp((P[:, 1] - o[1]) / u, [-.80, -.40, 0, .25, .50, .75], [.28, .42, .92, 1.10, 1.30, 1.36]) * F(u) + o[2] - P[:, 2]; comb = lambda P: np.arctan2((P[:, 2] - o[2]) / u - .95, P[:, 0] - o[0] + .15 * u)

    def hair_(P):
        d = smax(skull(P) - .105 * u - .045 * u * np.sin(comb(P) * 13 + .8), lock(P), .06); d = smin(d, curve(P, [U(-.02, .66, 1.60), U(.26, .76, 1.60), U(.55, .56, 1.40), U(.72, .20, 1.18)], [.15 * u, .19 * u, .16 * u, .10 * u], 3, .04), .10); d = smin(d, capsule(P, U(.63, .16, 1.02), U(.60, .30, .52), .10 * u, .05 * u), .06); return smax(d, fcut(P), .04)
    cr.layer("Armor_Face", hair_, lambda P, N_, c: mix(mix(fillcol(P, "#4a2a1a") * (.55 + .9 * noise(np.stack([comb(P) * 9, P[:, 1] * .7, P[:, 0] * 0], 1), 1.6, 7))[:, None], H_("#0e0705"), .8 * c["cav"]), H_("#a26c42"), .75 * c["edge"]))
    st_ = [U(.02, .98, .42), U(.20, .98, .36), U(.40, .88, .26), U(.62, .74, .30), U(.72, .66, .48), U(.62, .68, .60)]; cr.add("Armor_Face", lambda P: curve(P, st_, [.10 * u, .125 * u, .11 * u, .085 * u, .055 * u, .035 * u], 4, .03), "#42251a", detail=1.4)
    cr.add("Armor_Face", lambda P: curve(P, [U(.09, .95, .98), U(.28, .93, 1.13), U(.50, .74, 1.16)], [.06 * u, .075 * u, .035 * u], 3, .03), "#3a2115", detail=.8)
    cr.add("Head", wire([q * v(-1, 1, 1) + v(2 * o[0], 0, 0) for q in st_], .065, 4, 3), tin_)
    loops = [[ray(skull, U(0, .1, .9), (np.cos(q) * sx, np.cos(q) * cy, np.sin(q))) for q in np.radians(np.linspace(-58, 90, 8))] for sx, cy in ((-.35, .93), (-.92, .38), (-.92, -.38), (-.3, -.95))]
    for z, a0, a1 in ((1.25, 250, 90), (.55, 250, 92)): loops.append(hoop(skull, U(0, .1, z), a0, a1, 8))
    cr.add("Head", mesh.rod(N + v(0, -.12, -.35), U(0, 0, .9), .17, n=8), iron); cr.add("Head", sum((wire(q, .07, 4, 2) for q in loops), None), tin_); cr.add("Head", mesh.ring(U(-.33, .74, .82), .27 * u, .06, (-.05, 1, 0), 10, 4), tin_)
    m, p = irises([(U(.29, .70, .82), .20 * u, (.05, 1, 0)), (U(-.33, .68, .82), .24 * u, (-.05, 1, 0))]); cr.add("Glow_Eyes", m, p, on="Head")
    m, p = flames([(U(-.12, .08, .55), (0, 0, 1), 1.0, .30)]); cr.add("Glow_Skull", m, p, on="Head")

    # ================ tools left in its back
    for a, d, L, hd_ in ((v(1.05, -.85, 9.45), v(.95, -.55, 1), 2.0, 1.0),):
        hd, fe, lp = loop_tool(a, d, L, .18, hd_); cr.add("UpperTorso", hd, timber); cr.add("UpperTorso", fe, brass); cr.add("UpperTorso", lp, steel)
    a, d = v(.35, -.95, 9.2), unit(v(.10, -.85, 1)); cr.add("UpperTorso", mesh.lathe(a, a + d * 2.5, [(0, .10), (.25, .13), (.30, .20), (.60, .26), (.92, .19), (1, .10)], 7), "#8c2f24")
    make_clips = cr.clips

    def clips(): A = make_clips(); hold_feet(rig, A["death"]); return A
    cr.clips = clips; return cr
