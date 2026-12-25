"""The Walking Mural: a giant drawn too big for his own poster.  He tore out of it and took its headline along, and he goes on his hands and feet because upright he would not fit on the sheet.
He is pasted from the neck to the boots with old prints of the show; only the face is bare paper."""
from kit import *
from muralform import *
from skinpaint import *
from muralclips import CLIPS


def make():
    look = Look(ao=.30, cav=.10, edge=.04, top=.10, cool=(1.0, .97, .93), steps=0, line="#120e0c", relief=.12)
    rig = skeleton(); st = style("ink", look=look, pal=dict(mid="#ff4a32")); wc = woodcut
    cr = Creature("The Walking Mural", rig, st, kind="boss", asym="the glowing tear is in his LEFT side; a lion is printed on his LEFT arm, a tent on his RIGHT", clips=CLIPS, hero=dict(clip="walk", t=.3, yaw=-38, pitch=3, attack="slam"))
    bare = wc(flat(C), lambda P: P[:, 2] * .9 + np.abs(P[:, 0]) * .5, .22); black = wc(flat(K), lambda P: P[:, 2] - P[:, 0] * .4, .22); white = flat(W)
    along_y = lambda P: P[:, 1] + .25 * P[:, 2]
    # ---- body
    cr.add("Chest", torn_chest, wc(torso, along_y), detail=1.6, crease=30); cr.add("Hips", hips, wc(hips_paint, along_y), crease=30, detail=.7, uv=.85)
    cr.add("Neck", lambda P: capsule(P, (0, 3.3, 7.95), HEAD + A(0, .3, .1), 1.10, .95), wc(flat(C), lambda P: P[:, 1] - .6 * P[:, 2], .24), detail=.45, uv=.7)
    # ---- head
    cr.add("Head", skull, wc(head_paint, lambda P: P[:, 2] * .8 + np.abs(P[:, 0]) * .6, .20), crease=35, detail=2, uv=1.2); cr.add("Jaw", chin, wc(jaw_paint, lambda P: P[:, 2] * .8 + np.abs(P[:, 0]) * .6, .20), crease=35, detail=1.2, uv=1.1)
    for m in (whiskers(), moustache(), brow(), forelock()): cr.add("Head", m + m.flip(), wc(flat(K), lambda P: P[:, 2] * .8 + P[:, 1] * .7, .26), shadow=False)
    cr.add("Head", teeth(), flat(W)); cr.add("Jaw", teeth(True), flat(W))
    cr.add("Glow_Eyes", sum((mesh.ball(fc(s * .47, 1.93, .24), (.29 * HS, .17 * HS, .145 * HS), 8, 4, rot(0, 0, s * -10) @ rot(0, s * -18, 0)) for s in (-1, 1)), None), eye_paint, on="Head")
    # ---- limbs
    m = A(-1, 1, 1); fl = lambda f: (lambda P: f(P * v(-1, 1, 1)))
    cr.add("RightFrontArm", arm, wc(onlimb("armR", SHO, ELB, (1, .35, 0), 1, 1.12, .25), axis_(SHO, ELB)), crease=30); cr.add("LeftFrontArm", fl(arm), wc(onlimb("armL", SHO * m, ELB * m, (-1, .35, 0), -1, 1.12, .25), axis_(SHO * m, ELB * m)), crease=30)
    cr.add("RightFrontForearm", forearm, wc(snake, axis_(ELB, WRI), light=.4), crease=30); cr.add("LeftFrontForearm", fl(forearm), wc(onlimb("foreL", ELB * m, WRI * m, (-.72, .70, 0), -1, .92, .15), axis_(ELB * m, WRI * m)), crease=30)
    for n, w, q in (("Right", "SHOW", 1), ("Left", "TIME", -1)):
        cr.add(n + "FrontHand", palm if q > 0 else fl(palm), wc(hand_paint(q), lambda P: P[:, 1], .20, dark=.55, light=0), uv=1.25, crease=35); t = thumb(); cr.add(n + "FrontHand", t if q > 0 else t.flip(), wc(thumb_paint(q), lambda P: P[:, 1], .22, dark=.4, light=0), uv=1.3)
        g = fingers(); cr.add(n + "FrontFingers", g if q > 0 else g.flip(), wc(finger_paint(w, q), lambda P: P[:, 1], .20, dark=.30, light=0), uv=1.7)
    cr.pair("*HindThigh", thigh, wc(thigh_paint(), axis_(HIP, KNE)), crease=30); cr.pair("*HindShin", shin, wc(onlimb("shin", KNE, ANK, (1, .1, 0), 1, .92, .1), axis_(KNE, ANK)), crease=30); cr.pair("*HindBoot", boot, wc(boot_paint, lambda P: P[:, 1] + P[:, 2], .24))
    # ---- torn ends
    ring = lambda c, ax, *a, **k: (torn_ring(c, ax, *a, **k), c, ax)
    def cuffs(part, r, a, b, n=9, both=True):
        g, c, ax = r; p = two_sided(rays(c, ax, a, b, n), white, c, ax); cr.pair(part, g, p) if both else cr.add(part, g, p)
    cuffs("*FrontArm", ring(ELB, WRI - ELB, .86, 1.24, .95, 13, seed=1), C, K, 13); cuffs("*FrontForearm", ring(WRI + A(0, -.06, .42), A(0, .25, -1), .66, 1.10, .62, 12, seed=2), R, R)
    cuffs("*HindThigh", ring(HIP + (KNE - HIP) * .62, KNE - HIP, 1.22, 1.50, .75, 14, seed=3), R, C, 14); cuffs("*HindBoot", ring(ANK + A(.02, .18, .55), KNE - ANK, .66, 1.02, .85, 12, seed=4), R, R)
    cuffs("Chest", ring((0, 3.55, 7.95), HEAD - A(0, 3.4, 8.0), 1.20, 1.95, 1.0, 17, seed=5), R, C, 17, False)
    # ---- the tear, and the headline he took along
    cr.add("Chest", rip_flaps(), white); cr.add("Hips", rip_flaps(True), white); cr.add("Weak_Rip", lambda P: ellipsoid(P, (-1.15, -.15, 7.65), (.80, 1.05, .95)), ember, on="Chest")
    for n, f, o in (("Armor_TitleFront", True, "Chest"), ("Armor_TitleRear", False, "Hips")): cr.add(n, headline(f), wc(title_paint, along_y, light=0), on=o, uv=1.3)
    cr.add("Flap", slat(), wc(flat(K), lambda P: P[:, 0], .3), ball=False); cr.add("Flap", rear_flap(), wc(flap_paint, lambda P: P[:, 2], light=0, dark=.4), uv=1.3, ball=False)
    for i, (part, f, p, d, L, w, hug, curl, sd) in enumerate(strips()):
        g = peel(f, p, d, L, w, hug, curl, sd, 6, 4); g = g if part.startswith("Right") else g.flip(); cr.add(part, g, flat((R, W, W, R, W, R)[i]))
    return cr
