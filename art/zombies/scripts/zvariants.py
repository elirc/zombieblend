"""The three carnival zombies: carny (ride operator), clown, patron."""
from zanatomy import *


def L_(name, f, paint, lit=0):
    l = Layer(name, f, paint); l.lit = lit
    return l


# =====================================================================================  CARNY
def carny():
    SK = dict(base="#7d8a68", dark="#46503a", bruise="#5b4a4c", blotch="#a6a67c")
    DEN, SHIRT, CAP, RED, LEATH = "#3b4552", "#8f8468", "#54462f", "#7f342b", "#3a2d22"
    parts = {}
    # ---- head: gaunt, slack jaw, flat cap pulled to one side
    H = HeadShape(C=(0, .03, 4.575), tilt=(-6, 6, -4), cran=(.44, .49, .41), face=(.335, .37, .43), jaw_w=.95, jaw_z=-.555, chin=.10, hollow=1.25, cheek=.08,
                  mouth=(((-.085, .47, -.32), (.075, .47, -.37)), (.115, .125)), nose="hook", eye_r=(.105, .092), lid=(20, 14), ears=(1, .5), seed=1, wrinkle=.25, brow_out=.165, brow_in=.075)
    CR = rot(-7, -8, 5)

    def cap(P):
        h = H.h(P)
        q = local(h, (0, -.06, .36), CR)
        crown = ellipsoid(q, (.02, -.02, .085), (.585, .605, .165))
        crown = smax(crown, -.015 - q[:, 2], .05)
        d = smin(crown, smax(tube(q, [(-.12, 0, -.02, .50, .555), (.1, 0, -.02, .51, .56)], 2.1), np.abs(q[:, 2] + .045) - .055, .03), .03)
        brim = ellipsoid(local(q, (0, .47, -.035), rot(-10, 0, 0)), (0, 0, 0), (.40, .28, .15))
        b2 = ellipsoid(local(q, (0, .45, -.090), rot(-10, 0, 0)), (0, 0, 0), (.43, .31, .15))
        d = np.minimum(d, smax(smax(brim, -b2, .012), .28 - q[:, 1], .02))
        d = smin(d, sphere(q, (.02, -.02, .245), .035), .01)
        return d + folds(P, 3, .022, (4, 4, 4))

    def tweed(P, N, col):
        q = local(H.h(P), (0, -.06, .36), CR)
        a = np.arctan2(q[:, 0], q[:, 1])
        seam = step(.035, .0, np.abs(((a / (2 * np.pi) * 8) % 1) - .5) * np.maximum(length(q[:, :2]), .06)) * (q[:, 2] > .0)
        chk = ((np.floor(q[:, 0] * 19) + np.floor(q[:, 1] * 19)) % 2) * .16 + .92
        col = col * chk[:, None]
        col = mix(col, col * .45, seam)
        return mix(col, hexrgb("#2f261d")[None], step(.012, .0, np.abs(q[:, 2] + .005)) * .6)

    scalp = ("#2a241d", lambda h: step(.02, -.10, h[:, 1] - .10 * step(.1, -.1, h[:, 2])) * step(-.24, -.08, h[:, 2]) * (.78 + .22 * noise(h, 22, 4)))
    xs = [-.125, -.075, -.022, .035, .125]
    up = [(x, .455 - abs(x) * .55, -.235 - .1 * abs(x) - .03 * x, l, w, le) for x, l, w, le in zip(xs, (.07, .085, .095, .075, .085), (.045, .05, .055, .05, .05), (.005, 0, .004, -.006, -.012))]
    lo = [(x, .445 - abs(x) * .5, -.465 - .06 * x, l, w, le) for x, l, w, le in zip((-.10, -.045, .06, .11), (.07, .085, .06, .085), (.05, .05, .055, .045), (.0, .008, -.01, .0))]
    parts["Head"] = Part("Head", [
        Group("skull", [L_("skin", lambda P: smin(H.skin(P), H.neck(P), .05), skin(seed=2, extra=H.paint_extra(stub=.8, scalp=scalp), **SK))], 840, .017,
              focus=lambda P: step(-.05, .25, H.h(P)[:, 1])),
        Group("cap", [L_("cap", cap, cloth(CAP, 5, pattern=tweed, fade=.3, stain="#2a2019"))], 300, .02),
        *H.eye_groups(48, iris=("#c7b84e", "#a9aca0"), pupil=(.026, .0), look=((.06, -.05), (0, .02))), H.teeth(up, lo)], uv=1.9)

    # ---- torso: long-john shirt, bib overalls with one strap torn loose, neckerchief
    prof = [(2.25, 0, .01, .68, .41), (2.6, 0, .0, .63, .41), (3.0, 0, -.04, .72, .45), (3.35, .0, -.10, .79, .48), (3.62, 0, -.13, .75, .44), (3.86, 0, -.10, .46, .31), (4.05, 0, -.03, .22, .2)]
    body = lambda P: torso(P, prof)
    chest = lambda P: ellipsoid(P, (-.62, .36, 3.20), (.17, .50, .30), rot(0, 20, 0)) + folds(P, 5, .075, (10, 10, 10))
    shirt = lambda P: sub(body(P) + folds(P, 11, .022) + creases(P, 2.75, .25, .012, 4), chest(P), .01)
    flesh = lambda P: np.maximum(body(P) + .045 + ribs(P, .02), ellipsoid(P, (-.60, .30, 3.22), (.30, .42, .36)))

    def bib_region(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        front = np.maximum(np.abs(x + .03 * (z - 3)) - smooth_interp(z, [2.3, 2.75, 3.05, 3.45], [.95, .72, .46, .40]), z - (3.42 + .05 * x))
        back = np.maximum(np.abs(x) - smooth_interp(z, [2.3, 2.7, 3.2], [.95, .62, .16]), z - 3.22)
        r = np.where(y > -.03, front, back)
        return np.minimum(r, z - 2.62 - .03 * np.sin(x * 9))

    def strap_region(P, sx):
        x, y, z = P[:, 0] * sx, P[:, 1], P[:, 2]
        c = np.where(y > 0, .32 + .10 * (z - 3.4), .16 + .42 * np.clip(z - 3.1, 0, 1))
        return np.maximum(np.abs(x - c) - .072, 3.02 - z)

    denim_t = lambda P: np.minimum(smax(body(P) - .050 + folds(P, 12, .014), bib_region(P), .025), smax(body(P) - .062, strap_region(P, 1), .02))

    def loose(P):   # torn left strap hanging from the bib, bib corner flopped over
        d = chain(P * v(1, 1, 1), [(-.33, .455, 3.40), (-.43, .53, 3.27), (-.47, .53, 3.02), (-.42, .515, 2.80)], [.028, .03, .03, .028], .01)
        q = P - v(-.42, .52, 3.08)
        flat_ = np.abs(q[:, 0] - .06 * np.sin(q[:, 2] * 7)) - .075
        return smax(d - .045, np.maximum(flat_, np.abs(P[:, 1] - np.interp(P[:, 2], [2.8, 3.02, 3.27, 3.4], [.47, .485, .50, .455])) - .026), .015)

    def pocket(P):
        x, z = P[:, 0], P[:, 2]
        r = np.maximum(np.abs(x) - .23, np.abs(z - 3.06) - .15)
        r = np.maximum(r, (np.abs(x) * .45 - (z - 2.885)) * .9)
        return smax(body(P) - .078, np.where(P[:, 1] > 0, r, 1), .015)

    def denim_pat(P, N, col):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        r = bib_region(P)
        st = step(.012, .004, np.abs(r + .035)) * step(.3, .5, (np.sin((x + z) * 95) + 1) / 2) * (z > 2.6)
        col = mix(col, hexrgb("#b08a45")[None], st * .75)
        return col

    def pocket_pat(P, N, col):       # faded ticket-star patch
        q = np.stack([P[:, 0], P[:, 2] - 3.07], 1)
        a = np.arctan2(q[:, 0], q[:, 1]); rr = length(q)
        star = rr * (1 + .42 * np.cos(5 * a) * -1) < .095
        ed = step(.014, .005, np.abs(np.abs(P[:, 0]) - .205)) + step(.012, .004, np.abs(P[:, 2] - 3.175))
        col = mix(col, hexrgb("#b08a45")[None], np.clip(ed, 0, 1) * .6)
        return mix(col, hexrgb("#b9983f")[None], star * .85)

    def kerchief(P):
        ring = torus(P, (0, .03, 3.985), .235, .062, rot(14, 4, 0), (1.05, 1.0)) + folds(P, 21, .02, (9, 9, 9))
        kn = sphere(P, (.07, .295, 3.88), .062)
        t1 = chain(P, [(.05, .31, 3.86), (-.03, .385, 3.70), (-.055, .40, 3.58)], [.03, .062, .02])
        t2 = chain(P, [(.09, .31, 3.86), (.17, .39, 3.72), (.215, .40, 3.63)], [.03, .055, .02])
        return union(.02, ring, kn, t1, t2)

    def dots(P, N, col):
        q = (P * 11) % 1 - .5
        return mix(col, hexrgb("#c9b48c")[None], (length(q) < .24) * .6)
    metal = flat("#8c8468", 3, edge=.8)
    buckle = lambda P: np.minimum(box(P, (.335, .435, 3.36), (.085, .04, .055), .015), box(P, (-.33, .435, 3.36), (.05, .035, .045), .015))
    parts["UpperTorso"] = Part("UpperTorso", [
        Group("torso", [L_("shirt", shirt, cloth(SHIRT, 13, stain="#4a3521", stain_amt=.8, pattern=lambda P, N, col: mix(col, col * .72, step(.25, .1, np.abs(((np.abs(P[:, 0]) * 11) % 1) - .5)) * .35))),
                        L_("flesh", flesh, skin(seed=19, extra=lambda P, N, c, col: stains(P, col, "#3a2620", 5, 8, .5, .66, .7), **SK)),
                        L_("denim", denim_t, cloth(DEN, 14, pattern=denim_pat, stain="#23262b")),
                        L_("pocket", pocket, cloth("#46546a", 15, pattern=pocket_pat, stain="#23262b")),
                        L_("loose", loose, cloth(DEN, 16)), L_("buckle", buckle, metal),
                        L_("kerchief", kerchief, cloth(RED, 17, pattern=dots, stain="#3a1d18")),
                        L_("neck", neck, skin(seed=18, **SK))], 498, .024)], uv=1.0)

    # ---- hips: belt line, key ring and rag
    hips = lambda P: smax(smax(tube(P, [(1.9, 0, 0, .74, .42), (2.1, 0, 0, .83, .46), (2.3, 0, 0, .78, .45), (2.5, 0, 0, .70, .43)], 2.5), P[:, 2] - 2.43, .06), 1.985 - P[:, 2], .08)
    denim_h = lambda P: hips(P) + folds(P, 23, .02) + creases(P, 2.05, .12, .012, 9)
    belt = lambda P: smax(hips(P) - .045, np.abs(P[:, 2] - 2.335 + .02 * P[:, 0]) - .055, .015)
    rag = lambda P: smax(chain(P, [(-.70, -.33, 2.27), (-.78, -.40, 2.12), (-.74, -.42, 1.99)], [.05, .09, .05]) + folds(P, 25, .02, (12, 12, 5)), 1.965 - P[:, 2])
    keys = lambda P: np.minimum(torus(P, (.72, .36, 2.20), .062, .016, rot(80, 0, 40)), np.minimum(capsule(P, (.74, .38, 2.14), (.76, .40, 2.00), .022), capsule(P, (.70, .40, 2.14), (.665, .425, 2.01), .02)))
    parts["LowerTorso"] = Part("LowerTorso", [
        Group("hips", [L_("denim", denim_h, cloth(DEN, 24, stain="#23262b")), L_("belt", belt, flat(LEATH, 26)), L_("rag", rag, cloth(RED, 27)),
                       L_("buckle", lambda P: box(P, (0, .485, 2.335), (.085, .03, .065), .015), metal)], 270, .022),
        Group("keys", [L_("keys", keys, metal)], 64, .013)])

    # ---- arms: sleeves shoved up; left sleeve torn off at the elbow
    for s, n in ((-1, "Left"), (1, "Right")):
        sd = 30 + s * 3
        slv = lambda P, s=s, sd=sd: smin(upper_arm(mir(P, s), 1.04, .355), ellipsoid(mir(P, s), (1.53, 0, 3.12), (.285, .27, .25)), .06) + folds(P, sd, .03) + creases(P, 3.18, .16, .020, sd)
        bare = lambda P, s=s: upper_arm(mir(P, s), .98)
        if s < 0:
            hemf = lambda P: ragged(P, (-1.42, 0), 3.20, .20, 5, 3)
            layers = [L_("shirt", lambda P, f=slv: smax(f(P) - .045, hemf(P) - P[:, 2], .015), cloth(SHIRT, sd, stain="#4a3521", stain_amt=.8, hem=3.1, hem_h=.35)),
                      L_("skin", lambda P, s=s, f=bare: smin(f(P), sphere(mir(P, s), E, .175), .03), skin(seed=sd, **SK))]
        else:
            layers = [L_("shirt", lambda P, f=slv: f(P) - .03, cloth(SHIRT, sd, stain="#4a3521", stain_amt=.8))]
        parts[n + "UpperArm"] = Part(n + "UpperArm", [Group("arm", layers, 280, .022)])
        # forearm with a fat rolled cuff at the elbow
        cuffz = 2.93 if s > 0 else 2.80

        def roll(P, s=s, sd=sd):
            Q = mir(P, s)
            if s > 0:
                a = torus(Q, (1.50, 0, 2.93), .270, .100, rot(6, 4, 0), (1.02, 1.04)); b = torus(Q, (1.495, 0, 3.05), .215, .09, rot(-4, 0, 0))
                return union(.03, a, b, sphere(Q, E, .235)) + folds(P, sd, .025, (6, 6, 9))
            sl = tube(Q, [(2.4, 1.50, 0, .45, .45), (2.8, 1.50, 0, .385, .39), (3.05, 1.49, 0, .27, .27), (3.2, 1.49, 0, .22, .22)], 2)
            sl = np.where(Q[:, 2] > 3.1, sphere(Q, E, .235), sl)
            return smax(sl + folds(P, sd, .04, (5, 5, 4)), ragged(P, (-1.50, 0), 2.70, .26, 6, 8) - P[:, 2], .015)
        parts[n + "LowerArm"] = Part(n + "LowerArm", [Group("arm", [
            L_("skin", lambda P, s=s: fore_arm(mir(P, s)) + folds(P, 40 + s, .010, (6, 6, 4)), skin(seed=40 + s, vein=.8, **SK)),
            L_("cuff", roll, cloth(SHIRT, sd + 4, stain="#4a3521", stain_amt=.85, hem=2.7, hem_h=.4))], 300, .02)])
        hs = lambda P, s=s: hand(mir(P, s))
        gl = [L_("hand", hs, hand_paint(SK["base"], 44 + s, dark=SK["dark"], bruise=SK["bruise"])), L_("nails", lambda P, s=s: hand_nails(mir(P, s)), flat("#2c261c", 4, edge=.6))]
        parts[n + "Hand"] = Part(n + "Hand", [Group("hand", gl, 370, .014)], uv=1.25)

    # ---- legs: baggy denim, knee patch on the right, torn left knee, ragged hems, work boots
    for s, n in ((-1, "Left"), (1, "Right")):
        sd = 50 + s * 4
        def seam(P, N, col, s=s):
            Q = mir(P, s)
            ln = step(.014, .004, np.abs(Q[:, 1] + .02)) * (Q[:, 0] > .6)
            return mix(col, hexrgb("#a07f42")[None], ln * step(.3, .5, (np.sin(P[:, 2] * 95) + 1) / 2) * .6)
        th = lambda P, s=s, sd=sd: thigh(mir(P, s), .425, .345) + folds(P, sd, .035) + creases(P, 1.92, .16, .020, sd, 30) + creases(P, 1.18, .16, .018, sd + 1, 34)
        parts[n + "UpperLeg"] = Part(n + "UpperLeg", [Group("leg", [L_("denim", th, cloth(DEN, sd, pattern=seam, stain="#23262b", stain_amt=.7))], 250, .024)])

        def sh(P, s=s, sd=sd):
            Q = mir(P, s)
            d = shin(Q, .345, .365) + folds(P, sd + 2, .035) + creases(P, .55, .16, .026, sd + 2, 30) + creases(P, 1.12, .12, .015, sd, 34)
            d = np.maximum(d, -(d + .055)) if False else d
            return smax(d, ragged(P, (.5 * s, 0), .40, .15, 7, sd) - P[:, 2], .015)
        lay = [L_("denim", sh, cloth(DEN, sd + 2, hem=.35, hem_h=.6, pattern=seam, stain="#23262b")),
               L_("boot", lambda P, s=s: boot_shaft(mir(P, s), .60), flat(LEATH, sd))]
        if s > 0:
            pat = lambda P, sd=sd: smax(sh(P, 1, sd) - .028, box(local(P, (.5, .30, 1.02), rot(0, 9, 0)), (0, 0, 0), (.185, .3, .165), .02), .01)

            def pp(P, N, col):
                q = local(P, (.5, .30, 1.02), rot(0, 9, 0)); r = np.maximum(np.abs(q[:, 0]) - .155, np.abs(q[:, 2]) - .135)
                return mix(col, hexrgb("#c2a468")[None], step(.012, .004, np.abs(r)) * step(.3, .5, (np.sin((q[:, 0] + q[:, 2]) * 80) + 1) / 2) * .8)
            lay.append(L_("patch", pat, cloth("#7a4a38", sd + 5, pattern=pp)))
        else:
            hole = lambda P: ellipsoid(P, (-.50, .36, 1.05), (.20, .24, .15), rot(0, 15, 0)) + folds(P, 9, .06, (11, 11, 11))
            lay[0] = L_("denim", lambda P, sd=sd: sub(sh(P, -1, sd), hole(P), .01), cloth(DEN, sd + 2, hem=.35, hem_h=.6, pattern=seam, stain="#23262b"))
            lay.append(L_("knee", lambda P: capsule(P, (-.5, .035, 1.22), (-.5, .02, .75), .290, .27), skin(seed=70, extra=lambda P, N, c, col: stains(P, col, "#4a2a22", 6, 5, .42, .6, .8), **SK)))
        parts[n + "LowerLeg"] = Part(n + "LowerLeg", [Group("leg", lay, 340, .022)])

        def boot_pat(P, N, c, s=s):
            Q = mir(P, s); q = foot_q(Q); col = flat(LEATH, 60 + s, grime="#6b5a44", grime_amt=.45)(P, N, c)
            lace = step(.014, .005, np.abs(((q[:, 1] * 13) % 1 - .5) / 13)) * (np.abs(q[:, 0]) < .085) * (q[:, 1] > .02) * (q[:, 1] < .30) * (N[:, 2] > .2)
            col = mix(col, hexrgb("#8d7c5c")[None], lace * .8)
            return mix(col, col * .5, step(.014, .004, np.abs(q[:, 1] - .36 + .25 * q[:, 0] ** 2 * 6)) * .8)
        parts[n + "Foot"] = Part(n + "Foot", [Group("boot", [L_("boot", lambda P, s=s: boot(mir(P, s)), boot_pat),
                                                             L_("sole", lambda P, s=s: sole(mir(P, s)), flat("#1f1a16", 61, grime="#54473a"))], 260, .018)])
    return parts


# =====================================================================================  CLOWN
def clown():
    SK = dict(base="#75836a", dark="#3f4a3c", bruise="#5a4650", blotch="#9aa080")
    RED, CREAM, BLUE, MUST = "#6c2f2a", "#978c71", "#4a616f", "#8a6e33"
    parts = {}
    H = HeadShape(C=(0, .0, 4.545), tilt=(-3, -8, 5), cran=(.47, .50, .44), face=(.37, .37, .43), jaw_w=1.02, jaw_z=-.52, chin=.10, hollow=.8, cheek=.095, brow=.9,
                  brow_in=.085, brow_out=.215, mouth=([(-.285, .33, -.145), (-.17, .45, -.285), (0, .48, -.335), (.18, .44, -.275), (.29, .33, -.12)], [.028, .080, .098, .085, .028]), mouth_k=.02,
                  nose="flat", eye_r=(.092, .106), lid=(20, 24), ears=(1, 1), seed=101, wrinkle=.9)

    def paint_face(P, N, c, col, h):
        """cracked greasepaint, smeared off one cheek and the jaw"""
        x, y, z = h[:, 0], h[:, 1], h[:, 2]
        flake = fbm(h, 6.5, 111, 3) + .16 * (z + .05) - .20 * step(.12, .40, x) * step(.05, -.25, z) - .25 * step(-.32, -.52, z) + .02
        on = step(.40, .47, flake) * step(-.12, .06, y + .15 * (z > .1))
        crack = step(.93, .985, ridge(h, 5.5, 120, 2))
        white = hexrgb("#bdb7a2")[None] * (.80 + .3 * fbm(P, 5, 121, 2))[:, None]
        col = mix(col, mix(white, white * .42, crack * .8), on * .92)
        for i, sx in enumerate((-1, 1)):                            # long diamonds through the eyes, one dragged down
            e = self_eyes[i]; dz = z - e[2]
            half = .100 * np.clip(1 - np.abs(dz) / np.where(dz > 0, .25, .30 if sx < 0 else .22), 0, 1)
            wob = .018 * (noise(h, 19, 130) - .5) * 2
            m = step(.012, -.012, np.abs(x - e[0] + (.05 * dz if sx < 0 else 0)) - half + wob) * (y > .12)
            col = mix(col, hexrgb("#23262f")[None], m * .88 * (1 if sx < 0 else .8))
        mm = H.mouth_d(h)                                            # smeared mouth
        smear = step(.085, .055, mm + .035 * (noise(h, 13, 131) - .5)) + step(.30, .1, np.abs(z + .14 - .5 * (x - .28))) * step(.22, .32, x) * step(.50, .30, x) * step(.4, .7, noise(h * v(3, 3, 16), 1, 132)) * .9
        return mix(col, hexrgb("#7e2422")[None] * (.75 + .5 * noise(h, 9, 133))[:, None], np.clip(smear, 0, 1) * (y > .05) * .88)
    self_eyes = H.eyes

    def nose(P):
        h = H.h(P); d = sphere(h, (0, .545, -.045), .112)
        return sub(d, ellipsoid(h, (.055, .66, .02), (.05, .05, .035)), .015) + folds(P, 6, .008, (9, 9, 9))

    def hair(P):
        h = H.h(P); d = None
        for sx, locks in ((-1, [(.50, -.06, .30, .13), (.60, -.10, .16, .15), (.58, -.02, .00, .13), (.54, -.20, -.14, .12), (.42, -.40, .22, .14), (.44, -.42, .0, .14)]),
                          (1, [(.55, -.10, .34, .12), (.63, -.06, .13, .15), (.55, -.16, -.03, .13), (.45, -.38, .16, .15), (.42, -.42, -.06, .13)])):
            for x, y, z, r in locks:
                b = v(sx * .36, y * .8, z * .55 + .06); t = v(sx * x, y, z)
                e = capsule(h, b, t, r * .95, r * .55)
                d = e if d is None else smin(d, e, .035)
        d = smin(d, ellipsoid(h, (0, -.46, .02), (.30, .14, .24)), .08)
        curl = np.sin(h[:, 2] * 40 + 11 * noise(h, 4.5, 8)) * .5 + np.sin(h[:, 1] * 38 + h[:, 0] * 20 + 9 * noise(h, 5, 9)) * .5
        return d + .018 * curl + folds(P, 15, .045, (8, 8, 8))

    HA = rot(-8, 19, 0)

    def hat(P):
        q = local(H.h(P), (.17, -.03, .530), HA) / .93
        crown = tube(q, [(-.05, 0, 0, .165, .165), (.08, .0, 0, .150, .150), (.17, .02, 0, .165, .16), (.26, .045, 0, .175, .165)], 2)
        crown = smax(crown, np.abs(q[:, 2] - .11) - (.145 + .03 * np.sin(q[:, 0] * 14)), .02)
        crown = sub(crown, sphere(q, (-.10, .10, .29), .085), .02)
        brim = smax(tube(q, [(-.1, 0, 0, .275, .275), (.1, 0, 0, .275, .275)], 2), np.abs(q[:, 2] - .02 - .045 * np.sin(np.arctan2(q[:, 1], q[:, 0]) * 2 + .6) * length(q[:, :2]) / .27) - .024, .02)
        return np.minimum(crown, brim)

    def hatp(P, N, col):
        q = local(H.h(P), (.17, -.03, .530), HA) / .93
        return mix(col, hexrgb(MUST)[None], step(.008, -.004, np.abs(q[:, 2] - .075) - .035) * step(.24, .20, length(q[:, :2])))
    tx = np.linspace(-.20, .21, 9); gone = {2, 6}
    top = lambda x: np.interp(x, [-.28, -.17, 0, .18, .29], [-.13, -.205, -.237, -.190, -.10]); bot = lambda x: np.interp(x, [-.28, -.17, 0, .18, .29], [-.16, -.36, -.43, -.355, -.14])
    arc = lambda x: .455 - 1.15 * x * x
    up = [(x, arc(x), top(x), .070 + .022 * ((i * 7) % 3), .050, .004 * ((i % 3) - 1)) for i, x in enumerate(tx) if i not in gone]
    lo = [(x, arc(x) - .015, bot(x) - .0, .062 + .02 * ((i * 5) % 3), .050, .006 * ((i % 2) - .5)) for i, x in enumerate(np.linspace(-.145, .15, 6)) if i != 3]
    parts["Head"] = Part("Head", [
        Group("skull", [L_("skin", lambda P: smin(H.skin(P), H.neck(P), .05), skin(seed=102, extra=H.paint_extra(lip="#5c2022", drool="#33201a", more=paint_face), **SK))], 720, .017,
              focus=lambda P: step(-.05, .25, H.h(P)[:, 1])),
        Group("nose", [L_("nose", nose, flat("#94302a", 3, .35, 7, .8, "#3c1512", .5))], 60, .016, 70),
        Group("hair", [L_("hair", hair, cloth(BLUE, 105, fade=.35, stain="#22303a", mould=.4, weave=.12))], 340, .022, 40),
        Group("hat", [L_("hat", hat, cloth("#33303a", 107, pattern=hatp, stain="#1d1a1c"))], 130, .018, 45),
        *H.eye_groups(48, iris=("#c9a83c", "#bfc2b0"), pupil=(.024, .020), look=((.10, .0), (-.06, .04))), H.teeth(up, lo, col="#b9a873")], uv=1.9)

    # ---- torso: pear shaped two-tone suit, tattered double ruff, wool pom-poms
    prof = [(2.25, 0, .02, .78, .46), (2.55, 0, .05, .80, .50), (2.85, 0, .03, .78, .49), (3.2, 0, -.05, .76, .47), (3.55, 0, -.10, .72, .43), (3.84, 0, -.08, .46, .31), (4.05, 0, -.02, .22, .2)]
    body = lambda P: torso(P, prof, (.46, .925, .238, 3.71, 3.61), droop=-.035)
    rip = lambda P: np.minimum(ellipsoid(P, (.40, .48, 2.84), (.15, .30, .34), rot(0, -34, 0)), ellipsoid(P, (.27, .5, 2.70), (.17, .3, .09), rot(0, 18, 0))) + folds(P, 5, .085, (10, 10, 10)) + .05 * (np.abs(((P[:, 2] * 8 + P[:, 0] * 3) % 1) - .5) - .25)
    suit = lambda P: sub(body(P) + folds(P, 111, .032) + creases(P, 2.6, .3, .016, 104, 26), rip(P), .01)
    flesh = lambda P: np.maximum(body(P) + .040 + ribs(P, .012), ellipsoid(P, (.36, .40, 2.80), (.32, .42, .42)))

    def twotone(P, N, col):
        x = P[:, 0] + .02 * np.sin(P[:, 2] * 9)
        half = step(-.01, .01, x)
        col = mix(hexrgb(RED)[None] * np.ones((len(P), 1), F), hexrgb(CREAM)[None], half)
        # faded diamonds on the cream side, pin dots on the red side
        g = np.stack([P[:, 0] * 2.7 + .5 * (P[:, 1] < 0), P[:, 2] * 1.75 + .2], 1); f = np.abs(g - np.round(g)); dia = step(.31, .29, f[:, 0] + f[:, 1])
        col = mix(col, hexrgb("#6d4a45")[None], dia * half * .8)
        q = np.stack([P[:, 0], P[:, 2]], 1) * 5.2; q[:, 0] += .5 * (np.floor(q[:, 1]) % 2); d = length(q - np.floor(q) - .5)
        col = mix(col, hexrgb(CREAM)[None], step(.21, .17, d) * (1 - half) * .75)
        return mix(col, col * .35, step(.016, .006, np.abs(x)) * .8)

    def ruff_z(P, tier):
        x, y = P[:, 0], P[:, 1] - .02
        a = np.arctan2(y, x); r = np.sqrt((x / 1.16) ** 2 + y ** 2)
        wave = np.sin(a * (10 if tier else 9) + tier * 1.7 + .7 * np.sin(a * 2)) * (.02 + .125 * step(.18, .62, r))
        return a, r, (3.955 if tier else 3.835) + wave - .10 * (r - .2) - .10 * y - .035 * x

    def ruff(P, tier):
        a, r, z = ruff_z(P, tier)
        q = np.stack([np.cos(a), np.sin(a), 0 * a + tier], 1).astype(F)
        R1 = (.475 if tier else .585) - .16 * step(.60, .75, noise(q, 2.4, 140 + tier)) - .035 * noise(q, 7, 141)
        return smax(smax(np.abs(P[:, 2] - z) * .72 - .024, (r - R1) * .9, .02), .14 - r, .02)

    def ruffp(P, N, col):
        a, r, _ = ruff_z(P, 1)
        col = mix(col, hexrgb(RED)[None], step(.40, .47, r + .05 * (noise(P, 8, 4) - .5)) * .7 * (P[:, 2] > 3.80))
        return mix(col, col * .6, step(.30, .2, r))
    pom = lambda P: np.min([sphere(P, c, r) for c, r in (((-.02, .515, 3.36), .085), ((.0, .575, 2.98), .085))], 0) + folds(P, 119, .035, (17, 17, 17))
    thread = lambda P: chain(P, [(.01, .545, 2.64), (.03, .60, 2.58), (.0, .59, 2.50)], [.014, .014, .012])
    parts["UpperTorso"] = Part("UpperTorso", [
        Group("torso", [L_("suit", suit, cloth(RED, 113, pattern=twotone, stain="#33231c", stain_amt=.8)),
                        L_("flesh", flesh, skin(seed=119, extra=lambda P, N, c, col: stains(P, col, "#3a2620", 5, 8, .45, .62, .8), **SK)),
                        L_("pom", pom, cloth(BLUE, 115, weave=.2)), L_("neck", neck, skin(seed=118, **SK))], 262, .024),
        Group("ruff", [L_("ruff", lambda P: np.minimum(ruff(P, 0), ruff(P, 1)), cloth(CREAM, 117, pattern=ruffp, stain="#4a3a26", stain_amt=.8, mould=.4))], 236, .018, 50)])

    hips = lambda P: smax(smax(tube(P, [(1.9, 0, 0, .80, .46), (2.12, 0, .02, .87, .49), (2.3, 0, .02, .83, .48), (2.5, 0, .02, .76, .45)], 2.4), P[:, 2] - 2.43, .06), 1.985 - P[:, 2], .08)
    parts["LowerTorso"] = Part("LowerTorso", [Group("hips", [
        L_("suit", lambda P: hips(P) + folds(P, 123, .03) + creases(P, 2.05, .12, .012, 9), cloth(RED, 124, pattern=twotone, stain="#33231c", stain_amt=.8)),
        L_("sash", lambda P: smax(hips(P) - .05 + creases(P, 2.34, .1, .012, 5, 60), np.abs(P[:, 2] - 2.335 + .03 * P[:, 0]) - .060, .02), cloth(BLUE, 126)),
        L_("tail", lambda P: smax(chain(P, [(-.52, .46, 2.32), (-.58, .53, 2.16), (-.55, .55, 2.0)], [.05, .08, .055]) + folds(P, 25, .02, (12, 12, 5)), 1.965 - P[:, 2]), cloth(BLUE, 127))], 270, .022)])

    for s, n in ((-1, "Left"), (1, "Right")):
        sd = 130 + s * 3; base = RED if s < 0 else CREAM
        slv = lambda P, s=s, sd=sd: smin(upper_arm(mir(P, s), 1.06, .355), ellipsoid(mir(P, s), (1.53, 0, 3.12), (.29, .28, .25)), .06) + folds(P, sd, .035) + creases(P, 3.2, .16, .022, sd)
        parts[n + "UpperArm"] = Part(n + "UpperArm", [Group("arm", [L_("suit", lambda P, f=slv: f(P) - .025, cloth(base, sd, pattern=twotone, stain="#33231c", stain_amt=.8))], 270, .022)])

        def lower(P, s=s, sd=sd):
            Q = mir(P, s)
            if s > 0:      # whole sleeve, pinched by a ruffled cuff
                t = tube(Q, [(2.45, 1.50, -.03, .20, .20), (2.75, 1.50, -.01, .265, .27), (3.0, 1.49, 0, .25, .25), (3.1, 1.49, 0, .245, .245)], 2)
                t = np.where(Q[:, 2] > 3.1, sphere(Q, E, .245), t)
                return smax(t + folds(P, sd, .035) + creases(P, 2.6, .15, .022, sd), 2.45 - Q[:, 2], .02)
            t = tube(Q, [(2.5, 1.50, 0, .46, .46), (2.85, 1.50, 0, .38, .385), (3.05, 1.49, 0, .27, .27), (3.2, 1.49, 0, .22, .22)], 2)
            t = np.where(Q[:, 2] > 3.1, sphere(Q, E, .24), t)
            return smax(t + folds(P, sd, .04, (5, 5, 4)), ragged(P, (-1.5, 0), 2.76, .28, 6, 12) - P[:, 2], .015)

        def cuff(P, s=s):
            Q = mir(P, s); x, y = Q[:, 0] - 1.49, Q[:, 1] + .04; a = np.arctan2(y, x); r = np.sqrt(x * x + y * y)
            z = 2.47 + np.sin(a * 7 + 1) * .06 * step(.1, .35, r) - .12 * r
            return smax(np.abs(Q[:, 2] - z) * .75 - .026, r - .425 + .05 * noise(P, 6, 9), .02)
        ly = [L_("skin", lambda P, s=s: fore_arm(mir(P, s), 1.04), skin(seed=140 + s, vein=.8, **SK)), L_("suit", lower, cloth(base, sd + 4, pattern=twotone, stain="#33231c", stain_amt=.8))]
        if s > 0: ly.append(L_("cuff", cuff, cloth(CREAM, sd + 5, stain="#4a3a26", mould=.4)))
        parts[n + "LowerArm"] = Part(n + "LowerArm", [Group("arm", ly, 310, .02)])

        def glove(P, N, c, s=s):
            """grubby white gloves with the fingertips burst"""
            Q = mir(P, s); col = cloth("#a59f8c", 144 + s, stain="#3d3226", stain_amt=.85, mould=.4)(P, N, c)
            line = step(.012, .004, np.abs(np.abs(Q[:, 0] - HX) - .055)) * (Q[:, 1] < HY + .14) * (Q[:, 1] > HY - .12) * (N[:, 2] > .4)
            col = mix(col, hexrgb("#4a4338")[None], line * .8)
            bare = step(.0, .02, Q[:, 1] - (HY + .47 + .05 * noise(P, 15, 5))) if s > 0 else step(.0, .02, Q[:, 1] - (HY + .33 + .10 * noise(P, 11, 5)))
            return mix(col, hand_paint(SK["base"], 145)(P, N, c), bare)
        parts[n + "Hand"] = Part(n + "Hand", [Group("hand", [L_("hand", lambda P, s=s: hand(mir(P, s), 1.0), glove), L_("nails", lambda P, s=s: hand_nails(mir(P, s)), flat("#2c261c", 4, edge=.6))], 370, .014)], uv=1.25)

        # ---- legs: ballooning pantaloons, striped stockings, burst long shoes
        lc = RED if s < 0 else CREAM
        th = lambda P, s=s, sd=sd: thigh(mir(P, s), .44, .375) + folds(P, sd + 20, .045) + creases(P, 1.92, .16, .020, sd, 28) + creases(P, 1.2, .18, .022, sd + 1, 28)
        parts[n + "UpperLeg"] = Part(n + "UpperLeg", [Group("leg", [L_("suit", th, cloth(lc, sd + 21, pattern=twotone, stain="#33231c", stain_amt=.8))], 250, .024)])

        def bloom(P, s=s, sd=sd):
            Q = mir(P, s)
            t = tube(Q, [(.45, .50, -.02, .22, .22), (.62, .50, -.02, .33, .335), (.85, .50, -.02, .395, .40), (1.05, .50, 0, .385, .385), (1.2, .50, 0, .37, .37)], 2.1)
            t = np.where(Q[:, 2] > 1.2, sphere(Q, KNEE, .37), t) + folds(P, sd + 22, .045) + creases(P, .62, .16, .026, sd, 26)
            return smax(t, (.56 if s > 0 else ragged(P, (.5 * s, 0), .66, .16, 6, 5)) - P[:, 2], .02)

        def frill(P, s=s):
            Q = mir(P, s); x, y = Q[:, 0] - .5, Q[:, 1] + .02; a = np.arctan2(y, x); r = np.sqrt(x * x + y * y)
            z = .55 + np.sin(a * 8) * .055 * step(.1, .35, r) - .15 * r
            return smax(np.abs(Q[:, 2] - z) * .75 - .026, r - .36 + .06 * noise(P, 6, 19), .02)

        def sock(P, N, col):
            return mix(col, hexrgb(RED if s > 0 else BLUE)[None], step(-.1, .1, np.sin(P[:, 2] * 52 + 1.2 * noise(P, 4, 3))))
        ly = [L_("suit", bloom, cloth(lc, sd + 23, pattern=twotone, stain="#33231c", hem=.5, hem_h=.5)),
              L_("sock", lambda P, s=s: smax(capsule(mir(P, s), (.5, -.02, .9), (.5, 0, .30), .215, .175) + folds(P, 8, .02, (6, 6, 12)), -mir(P, s)[:, 2] + .1), cloth(CREAM, sd + 24, pattern=lambda P, N, col, k=sock: k(P, N, col), hem=.2, hem_h=.5))]
        if s > 0: ly.append(L_("frill", frill, cloth(CREAM, sd + 25, stain="#4a3a26", mould=.4, hem=.4, hem_h=.4)))
        parts[n + "LowerLeg"] = Part(n + "LowerLeg", [Group("leg", ly, 340, .022)])

        def shoe(P, s=s):
            q = foot_q(mir(P, s), 11 if s > 0 else 5)
            d = ellipsoid(q, (0, -.16, .19), (.245, .25, .17))
            d = smin(d, ellipsoid(q, (0, .15, .16), (.24, .30, .13)), .08)
            d = smin(d, ellipsoid(q, (.0, .405, .185), (.375, .29, .185)), .07)
            return smax(d, .05 - q[:, 2], .02)

        def ssole(P, s=s):
            q = foot_q(mir(P, s), 11 if s > 0 else 5); x, y = q[:, 0], q[:, 1]
            w = smooth_interp(y, [-.42, -.24, .02, .21, .41, .58, .72], [.17, .26, .25, .32, .395, .33, .10])
            return smax(smax(np.abs(x) - w, np.abs(y - .145) - .575, .06), np.abs(q[:, 2] - .042) - .042, .018)

        def shoep(P, N, c, s=s):
            q = foot_q(mir(P, s), 11 if s > 0 else 5)
            a = flat(MUST if s > 0 else RED, 160, .3, 5, .7, "#2b2019", .7)(P, N, c); b = flat(RED if s > 0 else MUST, 161, .3, 5, .7, "#2b2019", .7)(P, N, c)
            col = mix(a, b, step(.005, -.005, q[:, 1] - .24 + .5 * q[:, 0] ** 2))
            col = mix(col, col * .4, step(.016, .006, np.abs(q[:, 1] - .24 + .5 * q[:, 0] ** 2)))
            lace = step(.012, .004, np.abs(((q[:, 1] * 12) % 1 - .5) / 12)) * (np.abs(q[:, 0]) < .10) * (q[:, 1] > .0) * (q[:, 1] < .22) * (N[:, 2] > .2)
            return mix(col, hexrgb(CREAM)[None] * .8, lace * .8)
        ly = [L_("shoe", shoe, shoep), L_("sole", ssole, flat("#241d18", 61, grime="#54473a"))]
        parts[n + "Foot"] = Part(n + "Foot", [Group("shoe", ly, 265, .018)])
    return parts


# =====================================================================================  PATRON
def patron():
    SK = dict(base="#87906f", dark="#4a5140", bruise="#664c50", blotch="#adab86")
    OCH, CRM, KHA, HAIR, RED, LEATH = "#7c6236", "#968c72", "#4b4336", "#2b221b", "#86302b", "#3c2a20"
    parts = {}
    H = HeadShape(C=(.02, .02, 4.555), tilt=(-4, 11, -6), cran=(.455, .49, .43), face=(.38, .37, .43), jaw_w=1.08, jaw_z=-.555, chin=.09, hollow=.75, cheek=.075, brow=1.0, fat=.72, wrinkle=.55,
                  brow_in=.095, brow_out=.20, mouth=([(-.17, .45, -.30), (-.02, .475, -.345), (.15, .45, -.40)], [.075, .130, .100]), nose="rot", eye_r=(.112, .094), eye_z=(.05, .035), lid=(6, 14), ears=(.5, 1), seed=201)

    def hairf(P):
        h = H.h(P)
        cap_ = ellipsoid(h, (0, -.13, .15), (.475, .50, .43))
        line = h[:, 1] - (.10 - .30 * step(.10, .30, h[:, 2]) * step(.36, .10, np.abs(h[:, 0]))) - .06 * np.sin(h[:, 0] * 31)      # receding, bald on top
        low = -.24 - h[:, 2] + .05 * np.sin(h[:, 0] * 40)
        d = smax(smax(cap_ + folds(P, 9, .03, (12, 5, 5)), line, .02), low, .02)
        # greasy strands plastered across the bald patch, ending in uneven points on the forehead
        sweep = h[:, 0] * .55 + h[:, 1] * .25
        saw = np.abs(((sweep * 7.5 + .8 * noise(h, 3, 12)) % 1) * 2 - 1)
        gap = step(.60, .95, noise(np.stack([sweep * 9, 0 * sweep, 0 * sweep + 3], 1), 1, 13)) * .30
        edge = h[:, 1] - (.235 + .17 * saw - gap - .22 * step(.0, .36, h[:, 0]))
        mop = smax(ellipsoid(h, (0, -.10, .155), (.468, .515, .438)) - .014 - .016 * saw, edge * .8, .015)
        d = smin(d, smax(mop, .24 - h[:, 2] - .30 * h[:, 1] * 0, .02), .02)
        for x, y, z, tx, ty, tz, r in ((-.44, -.16, .10, -.52, -.12, -.10, .06), (.44, -.16, .10, .53, -.16, -.06, .06), (.30, -.42, .20, .40, -.52, .10, .06), (-.10, -.10, .56, -.30, -.24, .64, .040),
                                      (-.02, -.26, .53, -.10, -.50, .56, .045), (-.40, -.34, .14, -.50, -.43, .02, .06)):
            d = smin(d, capsule(h, (x, y, z), (tx, ty, tz), r, .010), .05)
        return d

    def specs(P):
        """bent spectacles, one lens gone"""
        h = local(H.h(P), (0, .50, .045), rot(0, -7, 0)); d = None
        for i, sx in enumerate((-1, 1)):
            q = local(h, (sx * .195, -.005, 0), rot(90, 0, sx * -12))
            t = torus(q, (0, 0, 0), .142, .019)
            d = t if d is None else np.minimum(d, t)
            d = np.minimum(d, chain(h, [(sx * .335, -.02, .02), (sx * .47, -.18, .02), (sx * .51, -.50, .03)], [.018, .018, .018]))
        return np.minimum(d, chain(h, [(-.06, .025, .02), (0, .055, .035), (.06, .025, .02)], [.019, .019, .019]))
    xs = [-.155, -.10, -.04, .025, .10, .155]
    up = [(x, .452 - 1.0 * x * x, -.236 - .02 * (x > .05) - .30 * max(x, 0), l, .056, .0) for x, l in zip(xs, (.05, .062, .07, .045, .065, .05))]
    lo = [(x, .440 - 1.0 * x * x, -.425 - .14 * x, l, .054, .004) for x, l in zip((-.115, -.05, .08, .14), (.055, .065, .06, .05))]
    parts["Head"] = Part("Head", [
        Group("skull", [L_("skin", lambda P: smin(H.skin(P), H.neck(P), .05), skin(seed=202, extra=H.paint_extra(stub=.35), **SK))], 720, .017, focus=lambda P: step(-.05, .25, H.h(P)[:, 1])),
        Group("hair", [L_("hair", hairf, flat(HAIR, 203, .5, 9, .9, "#15100c", .5))], 330, .018, 40),
        Group("specs", [L_("specs", specs, flat("#2a2622", 5, .3, 5, .9))], 230, .013, 60),
        *H.eye_groups(48, iris=("#a7ab9c", "#c2a544"), pupil=(.0, .024), look=((-.05, .10), (.05, -.04))), H.teeth(up, lo, col="#c2b17c")], uv=1.9)

    # ---- torso: slumped, soft belly bursting out of a striped shirt
    prof = [(2.25, 0, .06, .74, .47), (2.5, 0, .09, .82, .51), (2.75, 0, .08, .85, .525), (3.05, 0, .02, .82, .485), (3.35, 0, -.06, .79, .455), (3.60, 0, -.10, .72, .41), (3.84, 0, -.10, .44, .30), (4.05, 0, -.02, .22, .2)]
    body = lambda P: torso(P, prof, (.44, .925, .235, 3.70, 3.60), droop=.05)

    def tornhem(P):
        """shirt gapes open over the belly"""
        a = np.exp(-((P[:, 0] + .10) / .34) ** 2) * (P[:, 1] > 0)
        return ragged(P, (0, .05), 2.40, .10, 13, 7) + a * (.36 + .10 * np.sin(P[:, 0] * 23))
    shirt = lambda P: smax(body(P) - .030 + folds(P, 211, .03) + creases(P, 2.95, .25, .016, 204, 26), tornhem(P) - P[:, 2], .015)
    belly = lambda P: smax(body(P) + .022, P[:, 2] - 3.25)

    def stripes(P, N, col):
        w = .035 * (noise(P, 2.5, 220) - .5)
        t = (P[:, 2] + w + .10 * P[:, 0] * 0) * 4.6
        band = step(.44, .48, np.abs((t % 1) - .5) * 2)
        col = mix(col, hexrgb(CRM)[None], band)
        thin = step(.10, .06, np.abs((t % 1) - .5))
        return mix(col, hexrgb("#5b2723")[None], thin * .9)

    def shirtp(P, N, col):
        col = stripes(P, N, col)
        y = P[:, 1] > 0
        pl = step(.014, .004, np.abs(np.abs(P[:, 0] - .02) - .055)) * y * (P[:, 2] > 3.2) * (P[:, 2] < 3.95)
        col = mix(col, col * .4, pl)
        # popcorn butter
        g = step(.52, .62, fbm(P, 3.6, 231, 3)) * step(3.5, 2.9, P[:, 2]) * y
        return mix(col, hexrgb("#8f7a2c")[None], g * .55)
    collar = lambda P: np.minimum(*[smax(box(P, (sx * .165, .225, 3.86), (.135, .035, .095), .02, rot(38, sx * 24, sx * -26)), -9 + 0 * P[:, 0]) for sx in (-1, 1)])
    collar2 = lambda P: smin(collar(P), torus(P, (0, .0, 3.93), .225, .05, rot(16, 0, 0), (1.08, 1.0)), .03)

    def strap(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        c = np.where(y > 0, .26 + .10 * np.clip(3.9 - z, 0, 1) * 0 - .22 * (3.75 - z), .20)
        return smax(body(P) - .062, np.maximum(np.maximum(np.abs(np.abs(x - .0) - np.clip(.30 - .20 * (3.8 - z), .10, .4)) - .030, 3.02 - z), -y - .02), .01)
    cam = lambda P: np.minimum(box(P, (.02, .545, 2.96), (.195, .075, .125), .025, rot(-6, 5, 0)), box(P, (.02, .53, 3.09), (.075, .055, .04), .012, rot(-6, 5, 0)))
    lens = lambda P: cyl(P, (.02, .58, 2.95), (.025, .650, 2.94), .085, .012)

    def lensp(P, N, c):
        r = length((P - v(.025, .650, 2.94))[:, [0, 2]]); col = flat("#4b4740", 6, edge=.9)(P, N, c)
        return mix(col, hexrgb("#10151c")[None], step(.062, .055, r) * (N[:, 1] > .5)) + (np.exp(-((P[:, 0] + .0) ** 2 + (P[:, 2] - 2.965) ** 2) / .0002) * .35)[:, None]
    ros_c = v(-.44, .455, 3.34)

    def rosette(P):
        q = local(P, ros_c, rot(10, 0, 9)); a = np.arctan2(q[:, 2], q[:, 0]); r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
        d = smax(r - .150 - .012 * np.sin(a * 11), np.abs(q[:, 1]) - .040, .02)
        for sx in (-1, 1):
            d = smin(d, smax(box(q, (sx * .060, -.005, -.23), (.046, .020, .13), .008, rot(0, sx * 14, 0)), -9 + 0 * r), .01)
        return d

    def rosp(P, N, col):
        q = local(P, ros_c, rot(10, 0, 9)); r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
        col = mix(col, hexrgb("#b89a4a")[None], step(.082, .070, r))
        return mix(col, col * .5, step(.012, .004, np.abs(r - .078)) + .5 * step(.2, .9, np.sin(np.arctan2(q[:, 2], q[:, 0]) * 11)) * (r > .085) * (r < .16))
    pops = [(-.24, .54, 3.10), (.36, .49, 2.72), (.30, .45, 3.25)]
    corn = lambda P: np.min([sphere(P, c, .032) for c in pops], 0) + folds(P, 31, .02, (22, 22, 22))
    parts["UpperTorso"] = Part("UpperTorso", [
        Group("torso", [L_("shirt", shirt, cloth(OCH, 213, pattern=shirtp, stain="#40301f", stain_amt=.75)),
                        L_("belly", belly, skin(seed=219, extra=lambda P, N, c, col: mix(stains(P, col, "#3a2620", 5, 8, .5, .68, .7), hexrgb("#2a2420")[None], step(.03, .012, length((P - v(-.06, .62, 2.62))[:, [0, 2]])) * .9), **SK)),
                        L_("collar", collar2, cloth(CRM, 214)), L_("strap", strap, flat(LEATH, 6)), L_("neck", neck, skin(seed=218, **SK))], 356, .022),
        Group("rosette", [L_("rosette", rosette, cloth(RED, 215, pattern=rosp, stain="#3a1d18", stain_amt=.3))], 62, .014, 40),
        Group("camera", [L_("camera", cam, flat("#26221f", 7, .3, 6, .9)), L_("lens", lens, lensp)], 84, .018, 40)])

    hips = lambda P: smax(smax(tube(P, [(1.9, 0, 0, .76, .44), (2.1, 0, .02, .86, .49), (2.3, 0, .04, .82, .49), (2.5, 0, .04, .74, .45)], 2.4), P[:, 2] - 2.43, .06), 1.985 - P[:, 2], .08)
    parts["LowerTorso"] = Part("LowerTorso", [Group("hips", [
        L_("khaki", lambda P: hips(P) + folds(P, 223, .02) + creases(P, 2.05, .12, .012, 9), cloth(KHA, 224, stain="#26211a")),
        L_("belt", lambda P: smax(hips(P) - .035, np.abs(P[:, 2] - 2.26) - .05, .015), flat(LEATH, 226)),
        L_("buckle", lambda P: box(P, (.0, .545, 2.26), (.08, .03, .06), .015), flat("#8c7a4a", 3, edge=.8)),
        L_("tails", lambda P: smax(smax(hips(P) - .075 + folds(P, 225, .03), ragged(P, (0, 0), 2.17, .22, 9, 21) + .5 * step(.42, .2, np.abs(P[:, 0])) * (P[:, 1] > 0) - P[:, 2], .015), P[:, 2] - 2.43), cloth(OCH, 227, pattern=stripes, stain="#40301f", stain_amt=.75))], 270, .022)])

    for s, n in ((-1, "Left"), (1, "Right")):
        sd = 230 + s * 3
        def sleeve(P, s=s, sd=sd):
            Q = mir(P, s)
            return smin(upper_arm(Q, 1.05, .35), ellipsoid(Q, (1.54, 0, 3.13), (.29, .28, .25)), .06) + folds(P, sd, .03) + creases(P, 3.2, .16, .02, sd) - .025
        ly = [L_("shirt", (lambda P, f=sleeve: smax(f(P) - .02, ragged(P, (1.42, 0), 3.27, .20, 6, 31) - P[:, 2], .015)) if s > 0 else sleeve, cloth(OCH, sd, pattern=stripes, stain="#40301f", stain_amt=.75))]
        if s > 0: ly.append(L_("skin", lambda P: smin(upper_arm(P, 1.0, .30), sphere(P, E, .185), .03), skin(seed=sd, **SK)))
        parts[n + "UpperArm"] = Part(n + "UpperArm", [Group("arm", ly, 270, .022)])

        def lower(P, s=s, sd=sd):
            Q = mir(P, s)
            if s < 0:
                t = tube(Q, [(2.36, 1.50, -.05, .225, .225), (2.46, 1.50, -.04, .215, .215), (2.60, 1.50, -.01, .345, .35), (2.80, 1.50, 0, .345, .355), (3.03, 1.49, 0, .26, .26), (3.2, 1.49, 0, .24, .24)], 2)
                t = np.where(Q[:, 2] > 3.1, sphere(Q, E, .24), t) + folds(P, sd, .04, (5, 5, 5)) + creases(P, 2.8, .2, .02, sd, 28)
                return smax(t - .02, ragged(P, (-1.5, 0), 2.41, .07, 7, 14) - P[:, 2], .015)
            t = tube(Q, [(2.6, 1.50, 0, .45, .45), (2.9, 1.50, 0, .385, .39), (3.06, 1.49, 0, .28, .28), (3.2, 1.49, 0, .22, .22)], 2)
            t = np.where(Q[:, 2] > 3.1, sphere(Q, E, .235), t)
            return smax(t + folds(P, sd, .04, (5, 5, 4)), ragged(P, (1.5, 0), 2.86, .30, 5, 41) - P[:, 2], .015)
        ly = [L_("skin", lambda P, s=s: fore_arm(mir(P, s), 1.12) + folds(P, 40 + s, .012, (6, 6, 4)), skin(seed=240 + s, vein=.9, extra=lambda P, N, c, col: stains(P, col, "#3a2620", 6, 9, .52, .66, .7), **SK)),
              L_("shirt", lower, cloth(OCH, sd + 4, pattern=stripes, stain="#40301f", stain_amt=.75))]
        if s > 0:      # paper admission band
            ly.append(L_("band", lambda P: smax(smax(np.abs(capsule(P, (1.49, -.06, 2.3), (1.49, -.03, 2.6), .150, .165)) - .012, np.abs(P[:, 2] - 2.44) - .035, .008), -9 + 0 * P[:, 0]), cloth("#a39569", 7, pattern=lambda P, N, col: mix(col, hexrgb("#7a2b28")[None], step(.014, .006, np.abs(P[:, 2] - 2.44)) * .8))))
        parts[n + "LowerArm"] = Part(n + "LowerArm", [Group("arm", ly, 310, .02)])
        parts[n + "Hand"] = Part(n + "Hand", [Group("hand", [L_("hand", lambda P, s=s: hand(mir(P, s), 1.08), hand_paint(SK["base"], 244 + s, dark=SK["dark"], bruise=SK["bruise"])),
                                                             L_("nails", lambda P, s=s: hand_nails(mir(P, s)), flat("#2c261c", 4, edge=.6))], 360, .014)], uv=1.25)

        th = lambda P, s=s, sd=sd: thigh(mir(P, s), .43, .345) + folds(P, sd + 20, .03) + creases(P, 1.92, .16, .020, sd, 30) + creases(P, 1.2, .16, .016, sd + 1, 34)
        ly = [L_("khaki", th, cloth(KHA, sd + 21, stain="#26211a", stain_amt=.7))]
        if s < 0:
            gash = lambda P: ellipsoid(P, (-.60, .40, 1.62), (.075, .20, .24), rot(0, 24, 0)) + folds(P, 5, .05, (9, 9, 9))
            ly = [L_("khaki", lambda P, f=th: sub(f(P), gash(P), .01), cloth(KHA, sd + 21, stain="#26211a", stain_amt=.7)), L_("skin", lambda P: capsule(P, (-.48, .03, 1.9), (-.5, .02, 1.3), .355, .28), skin(seed=251, **SK))]
        parts[n + "UpperLeg"] = Part(n + "UpperLeg", [Group("leg", ly, 250, .024)])

        def sh(P, s=s, sd=sd):
            Q = mir(P, s); d = shin(Q, .345, .37 if s > 0 else .40) + folds(P, sd + 22, .035) + creases(P, .6, .18, .024, sd, 30) + creases(P, 1.12, .12, .015, sd, 34)
            return smax(d, ragged(P, (.5 * s, 0), .36 if s > 0 else .78, .14 if s > 0 else .30, 7 if s > 0 else 5, sd) - P[:, 2], .015)
        ly = [L_("khaki", sh, cloth(KHA, sd + 22, hem=.35 if s > 0 else .7, hem_h=.55, stain="#26211a"))]
        if s > 0: ly.append(L_("sock", lambda P: smax(capsule(P, (.5, -.02, .8), (.5, 0, .30), .20, .165) + folds(P, 8, .02, (6, 6, 12)), .1 - P[:, 2]), cloth("#6f6a5a", 8, hem=.2, hem_h=.5)))
        else: ly.append(L_("skin", lambda P: ankle_skin(mir(P, -1)) - .035, skin(seed=252, vein=.8, extra=lambda P, N, c, col: mix(stains(P, col, "#3a2620", 6, 9, .5, .66, .7), hexrgb("#2f2a22")[None], step(.5, .2, P[:, 2]) * .45), **SK)))
        parts[n + "LowerLeg"] = Part(n + "LowerLeg", [Group("leg", ly, 340, .022)])
        if s > 0:
            def loaf(P, N, c):
                q = foot_q(P); col = flat("#4a2c20", 261, .3, 6, .8, "#1d1611", .6)(P, N, c)
                col = mix(col, col * .45, step(.014, .005, np.abs(length((q - v(0, .22, 0))[:, :2] / v(.23, .30)) - 1) * .25) * (N[:, 2] > .15))
                return mix(col, hexrgb("#8c7a4a")[None], step(.0, -.01, np.maximum(np.abs(q[:, 0]) - .10, np.abs(q[:, 1] - .16) - .025)) * (N[:, 2] > .3))
            parts["RightFoot"] = Part("RightFoot", [Group("shoe", [L_("shoe", lambda P: boot(P, 8), loaf), L_("sole", lambda P: sole(P, 8), flat("#1f1a16", 61, grime="#54473a"))], 260, .018)])
        else:
            def fp(P, N, c, col):
                col = stains(P, col, "#2f2820", 4, 262, .40, .60, .7)
                return mix(col, hexrgb("#2b251d")[None], step(.10, .02, P[:, 2]) * .7)
            parts["LeftFoot"] = Part("LeftFoot", [Group("foot", [L_("skin", lambda P: bare_foot(mir(P, -1) + v(0, .02, 0), 12), skin(seed=260, extra=fp, **SK)), L_("nails", lambda P: toe_nails(mir(P, -1) + v(0, .02, 0), 12), flat("#4a412c", 4, edge=.6))], 330, .016)])
    return parts


def build(variant):
    if variant == "strongman":
        import zstrongman
        META["strongman"] = zstrongman.META
        return zstrongman.strongman()
    return {"carny": carny, "clown": clown, "patron": patron}[variant]()


META = {
    "clown": {"check": "Red ball nose points +Y (front). Suit is RED on the LEFT half (-X) and CREAM on the RIGHT half (+X). The little hat sits over the RIGHT side (+X). Pom-poms run down the front.",
              "colors": {"skin": "#75836a", "greasepaint": "#bdb7a2", "suitRed": "#7c2f2b", "suitCream": "#a3987c", "hairAndSash": "#4d6778", "shoeMustard": "#9a7a35", "nose": "#94302a", "hat": "#33303a", "gloves": "#a59f8c"}},
    "patron": {"check": "Bare foot is the LEFT foot (-X); shoe on the RIGHT foot (+X). The camera hangs on the front (+Y). Prize rosette is on the LEFT chest (-X). Paper wristband on the RIGHT wrist (+X).",
               "colors": {"skin": "#87906f", "shirtOchre": "#8a6b33", "shirtCream": "#a59b80", "trousers": "#4b4336", "hair": "#2b221b", "rosette": "#86302b", "leather": "#3c2a20"}},
    "carny": {"check": "Cap brim points +Y (front). The neckerchief knot is on the front. Overalls strap is only on the RIGHT shoulder (+X); the LEFT strap (-X) is torn and hangs from the bib. Knee patch is on the RIGHT leg (+X).",
              "colors": {"skin": "#7d8a68", "denim": "#3f4c60", "shirt": "#a3957a", "cap": "#5a4a38", "neckerchief": "#8e3b30", "leather": "#3f3024", "teeth": "#c9b98a", "eyes": "#efe6b4"}},
}
