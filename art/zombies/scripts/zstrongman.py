"""Optional fourth variant: the strongman, a bulky brute on the same rig contract."""
from zanatomy import *
from zvariants import L_

META = {"check": "Handlebar moustache points +Y (front). The singlet strap is over the RIGHT shoulder (+X); the LEFT chest (-X) is bare with a stitched scar. Belt plate is on the front.",
        "colors": {"skin": "#7a7f70", "singlet": "#6b5836", "tights": "#54282a", "belt": "#33241b", "moustache": "#241a15", "brass": "#8f7a42", "wraps": "#8d866f"}}


def strongman():
    SK = dict(base="#7a7f70", dark="#454a45", bruise="#5d4654", blotch="#9d9d86")
    GOLD, TIGHT, LEATH, BRASS, WRAP = "#6b5836", "#54282a", "#33241b", "#8f7a42", "#8d866f"
    parts = {}
    H = HeadShape(C=(0, .05, 4.53), tilt=(-10, -5, 3), cran=(.40, .46, .37), face=(.36, .37, .41), jaw_w=1.26, jaw_z=-.50, chin=.13, hollow=.7, cheek=.09, brow=1.12, brow_in=.075, brow_out=.165,
                  mouth=([(-.17, .45, -.315), (0, .48, -.345), (.17, .45, -.31)], [.055, .085, .065]), nose="snub", eye_r=(.100, .104), eye_z=(.04, .04), lid=(20, 16), ears=(1, .5), seed=301, wrinkle=.45)

    def scar(P, N, c, col, h):
        ln = np.abs(h[:, 0] - .13 - .35 * (h[:, 2] - .3)) ; on = (h[:, 2] > .16) * (h[:, 1] > 0)
        st = step(.014, .005, np.abs(((h[:, 2] * 11) % 1 - .5) / 11)) * step(.07, .055, ln)
        return mix(col, hexrgb("#33211f")[None], np.clip(step(.016, .006, ln) + st, 0, 1) * on * .85)

    def tache(P):
        h = H.h(P); d = None
        for sx, tip in ((-1, [(-.40, .40, -.13), (-.435, .37, -.01), (-.36, .385, .055)]), (1, [(.36, .42, -.27), (.42, .37, -.40), (.43, .34, -.53)])):       # one side waxed, one side sagging
            e = chain(h, [(sx * .015, .560, -.175), (sx * .15, .545, -.200)] + tip, [.040, .058, .046, .032, .013], .03)
            d = e if d is None else smin(d, e, .02)
        return d + .004 * np.sin(h[:, 0] * 60 - np.abs(h[:, 0]) * 30 + h[:, 2] * 55)
    up = [(x, .465 - 1.0 * x * x, -.262, .050, .050, 0) for x in (-.11, -.055, .0, .06, .12)]
    lo = [(x, .475 - .9 * x * x, -.395 + .1 * abs(x), l, w, le) for x, l, w, le in ((-.150, .150, .062, -.01), (-.08, .062, .055, 0), (-.02, .070, .055, 0), (.045, .055, .055, 0), (.135, .135, .062, .012))]       # underbite tusks
    parts["Head"] = Part("Head", [
        Group("skull", [L_("skin", lambda P: smin(H.skin(P), capsule(P, (0, -.08, 4.06), H.world((0, -.16, -.15)), .24, .30), .05), skin(seed=302, extra=H.paint_extra(stub=.5, more=scar), **SK))], 960, .017, focus=lambda P: step(-.05, .25, H.h(P)[:, 1])),
        Group("tache", [L_("tache", tache, flat("#241a15", 3, .4, 9, .9))], 200, .014, 50), *H.eye_groups(48, iris=("#b58a35", "#c2a544"), pupil=(.022, .022), look=((.06, -.02), (-.06, -.02))), H.teeth(up, lo, col="#b7a472")], uv=1.9)

    prof = [(2.25, 0, .02, .78, .47), (2.55, 0, .03, .78, .50), (2.9, 0, .01, .90, .54), (3.25, 0, -.02, 1.02, .535), (3.55, 0, -.05, .98, .50), (3.82, 0, -.09, .62, .37), (4.05, 0, -.03, .30, .26)]

    def body(P):
        d = torso(P, prof, (.50, .93, .255, 3.72, 3.63), traps=.23, droop=.02)
        for sx in (-1, 1): d = smin(d, ellipsoid(P, (sx * .40, .34, 3.40), (.40, .19, .25), rot(0, sx * -10, 0)), .07)             # slab chest
        return d
    skin_t = lambda P: body(P) + folds(P, 311, .012)

    def singlet_region(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        edge = 3.06 + .62 * step(-.35, .55, x) + .03 * np.sin(x * 17)
        st = np.maximum(np.abs(x - .52) - .15, 3.4 - z)
        return np.minimum(np.maximum(z - edge, np.where(y > 0, -1, z - 3.35)), st)
    rip = lambda P: ellipsoid(P, (-.42, .5, 2.78), (.20, .35, .13), rot(0, 28, 0)) + folds(P, 5, .07, (10, 10, 10))
    singlet = lambda P: sub(smax(body(P) - .040 + folds(P, 312, .022), singlet_region(P), .02), rip(P), .01)

    def leopard(P, N, col):
        a = fbm(P, 7.5, 320, 1); ring_ = step(.10, .06, np.abs(a - .66)); mid = step(.66, .72, a)
        col = mix(col, hexrgb("#5b3d1f")[None], mid * .55)
        return mix(col, hexrgb("#2a1a12")[None], ring_ * step(.42, .5, noise(P, 13, 322)) * .9)

    def chestp(P, N, c, col):
        x, z = P[:, 0], P[:, 2]; ln = np.abs(z - 3.40 - .55 * (x + .45)); on = (P[:, 1] > .1) * (x < -.12) * (x > -.80)
        st = step(.014, .005, np.abs(((x * 9) % 1 - .5) / 9)) * step(.075, .06, ln)
        col = mix(col, hexrgb("#3a2322")[None], np.clip(step(.018, .007, ln) + st, 0, 1) * on * .85)
        return stains(P, col, "#3a2620", 4, 8, .55, .7, .6)
    belt = lambda P: smax(body(P) - .075, np.abs(P[:, 2] - 2.47 + .02 * P[:, 0]) - .125, .02)
    plate = lambda P: smax(ellipsoid(P, (0, .46, 2.48), (.26, .15, .175)), -9 + 0 * P[:, 0])

    def platep(P, N, c):
        col = flat(BRASS, 5, .3, 6, .8)(P, N, c); a = np.arctan2(P[:, 0], P[:, 2] - 2.48); r = np.hypot(P[:, 0], P[:, 2] - 2.48)
        return mix(col, col * .35, step(.012, .004, np.abs(r * (1 - .40 * np.cos(5 * a)) - .085)) * .9)
    parts["UpperTorso"] = Part("UpperTorso", [Group("torso", [
        L_("skin", skin_t, skin(seed=313, vein=.7, extra=chestp, **SK)), L_("singlet", singlet, cloth(GOLD, 314, pattern=leopard, stain="#33251a", stain_amt=.7)),
        L_("belt", belt, flat(LEATH, 315)), L_("plate", plate, platep), L_("neck", lambda P: neck(P, (0, .03, 4.14), .23), skin(seed=318, **SK))], 496, .024)])

    hips = lambda P: smax(smax(tube(P, [(1.9, 0, 0, .82, .46), (2.1, 0, .0, .92, .51), (2.3, 0, .01, .88, .50), (2.5, 0, .01, .80, .47)], 2.4), P[:, 2] - 2.43, .06), 1.985 - P[:, 2], .08)
    parts["LowerTorso"] = Part("LowerTorso", [Group("hips", [L_("trunk", lambda P: hips(P) + folds(P, 323, .025) + creases(P, 2.05, .12, .012, 9), cloth(GOLD, 324, pattern=leopard, stain="#33251a", stain_amt=.7))], 220, .022)])

    def tights(P, N, col):
        return mix(col, col * .55, step(-.1, .1, np.sin(np.arctan2(P[:, 1], np.abs(P[:, 0]) - .5) * 9)) * .7)
    for s, n in ((-1, "Left"), (1, "Right")):
        sd = 330 + s * 3

        def ua(P, s=s):
            Q = mir(P, s); d = capsule(Q, (1.22, 0, 3.64), (1.50, 0, 3.10), .30, .28)
            d = smin(d, ellipsoid(Q, (1.32, -.01, 3.55), (.36, .41, .37)), .07)
            d = smin(d, ellipsoid(Q, (1.49, .10, 3.30), (.27, .28, .25)), .05)
            return smin(d, ellipsoid(Q, (1.54, -.13, 3.32), (.27, .24, .27)), .05) + folds(P, 340 + s, .012)
        ly = [L_("skin", ua, skin(seed=340 + s, vein=1.0, **SK))]
        if s > 0: ly.append(L_("band", lambda P: smax(ua(P, 1) - .035, np.abs((P - v(1.40, 0, 3.32)) @ v(.35, 0, .94)) - .05, .015), flat(LEATH, 341)))
        parts[n + "UpperArm"] = Part(n + "UpperArm", [Group("arm", ly, 290, .022)])

        def fa(P, s=s):
            Q = mir(P, s); d = chain(Q, [E, (1.52, .01, 2.86), (1.50, -.03, 2.55), W_], [.275, .305, .200, .150], .06)
            return smin(d, sphere(Q, (1.53, -.22, 3.08), .11), .05) + folds(P, 342 + s, .012)

        def bracer(P, s=s):
            Q = mir(P, s); t = tube(Q, [(2.3, 1.50, -.04, .205, .215), (2.45, 1.50, -.03, .24, .25), (2.62, 1.51, -.01, .32, .325), (2.73, 1.51, 0, .395, .395)], 2.2)
            return smax(t, np.abs(Q[:, 2] - 2.525) - .215, .012)

        def bracep(P, N, c, s=s):
            Q = mir(P, s); col = flat(LEATH, 343 + s, .35, 6, .8, "#5d4c3a", .4)(P, N, c); r = np.minimum(np.abs(Q[:, 2] - 2.40), np.abs(Q[:, 2] - 2.63))
            stud = length(np.stack([((np.arctan2(Q[:, 1], Q[:, 0] - 1.5) * 1.6) % .5 - .25) * .6, Q[:, 2] - 2.52], 1))
            return mix(mix(col, col * .45, step(.014, .005, r)), hexrgb(BRASS)[None], step(.034, .026, stud))
        parts[n + "LowerArm"] = Part(n + "LowerArm", [Group("arm", [L_("skin", fa, skin(seed=344 + s, vein=1.0, **SK)), L_("bracer", bracer, bracep)], 280, .02)])
        parts[n + "Hand"] = Part(n + "Hand", [Group("hand", [L_("hand", lambda P, s=s: hand(mir(P, s), 1.0) - .003, hand_paint(SK["base"], 346 + s, dark=SK["dark"], bruise=SK["bruise"])),
                                                             L_("nails", lambda P, s=s: hand_nails(mir(P, s)), flat("#2c261c", 4, edge=.6))], 350, .014)], uv=1.25)
        th = lambda P, s=s, sd=sd: smin(thigh(mir(P, s), .455, .37), ellipsoid(mir(P, s), (.54, .08, 1.62), (.40, .40, .36)), .08) + folds(P, sd + 20, .02) + creases(P, 1.2, .12, .014, sd + 1, 34)
        trunk = lambda P, s=s, f=th, sd=sd: smax(f(P) - .035 + folds(P, sd, .03), ragged(P, (.47 * s, 0), 1.74, .12, 8, 17) - P[:, 2], .015)
        parts[n + "UpperLeg"] = Part(n + "UpperLeg", [Group("leg", [L_("tights", th, cloth(TIGHT, sd + 21, pattern=tights, stain="#241516", stain_amt=.6)), L_("trunk", trunk, cloth(GOLD, sd + 22, pattern=leopard, stain="#33251a", stain_amt=.7))], 260, .024)])

        def calf(P, s=s, sd=sd):
            Q = mir(P, s); d = chain(Q, [KNEE, (.51, -.03, .90), (.50, -.02, .5), (.5, 0, .3)], [.36, .335, .25, .20], .06)
            return smin(d, ellipsoid(Q, (.52, -.12, .90), (.33, .29, .28)), .06) + folds(P, sd + 24, .02) + creases(P, 1.12, .1, .012, sd, 34)

        def shaft(P, s=s):
            Q = mir(P, s); t = tube(Q, [(.2, .5, -.0, .27, .28), (.45, .5, -.01, .29, .30), (.72, .5, -.02, .385, .395)], 2.2)
            return smax(t, np.abs(Q[:, 2] - .45) - .27 - .02 * np.sin(Q[:, 0] * 23), .02)

        def lace(P, N, c, s=s):
            Q = mir(P, s); col = flat(LEATH, 350 + s, .35, 5, .7, "#5d4c3a", .5)(P, N, c); x, z = Q[:, 0] - .5, Q[:, 2]
            m = (N[:, 1] > .45) * (np.abs(x) < .12); zz = np.abs(np.abs(((z * 7) % 1) - .5) * 2 * .11 - np.abs(x))
            return mix(col, hexrgb(WRAP)[None], step(.018, .008, zz) * m * .85)
        ly = [L_("tights", calf, cloth(TIGHT, sd + 23, pattern=tights, stain="#241516", stain_amt=.6)), L_("shaft", shaft, lace)]
        if s < 0: ly.append(L_("wrap", lambda P: smax(calf(P, -1) - .035 + .012 * np.sin((P[:, 2] + .25 * P[:, 0]) * 62), np.abs(P[:, 2] - 1.17 + .1 * P[:, 0] + .05) - .12, .015), cloth(WRAP, 356, stain="#4a3324", stain_amt=.8)))
        parts[n + "LowerLeg"] = Part(n + "LowerLeg", [Group("leg", ly, 320, .022)])
        parts[n + "Foot"] = Part(n + "Foot", [Group("boot", [L_("boot", lambda P, s=s: boot(mir(P, s), 10), flat(LEATH, 360 + s, grime="#6b5a44", grime_amt=.45)), L_("sole", lambda P, s=s: sole(mir(P, s), 10), flat("#1f1a16", 61, grime="#54473a"))], 250, .018)])
    return parts
