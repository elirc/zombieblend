"""Keywound: a boxy wind-up tin terrier.  The giant key in its back turns with every step, winds back before it bites and runs down when it dies."""
import math
from kit import *
from tinlib import *
import moves


def make():
    S = 3.72; W = 1.04                                                                   # top of the coat, half width of the coat
    rig = quadruped(shoulder=S, length=1.0, width=1.0, leg=.64, hip=1.0, head=1.2, stance="column", tail=True)
    J = dict(Root=(0, .30, 2.70), Spine=(0, -.95, 2.72), Neck=(0, 1.36, 3.02), Head=(0, 1.92, 3.74), Jaw=(0, 2.38, 3.49), Tail=(0, -2.12, 3.32))
    for n, p in J.items(): rig.move(n, at=p)
    LX = 1.24                                                                            # legs are riveted on outside the body
    for s, n in ((-1, "Left"), (1, "Right")):
        for q, p in dict(FrontUpper=(.74, .98, 2.42), FrontLower=(LX, .90, 1.36), FrontPaw=(LX, .96, .44), HindUpper=(.66, -1.52, 2.40), HindLower=(LX - .02, -1.10, 1.42), HindPaw=(LX - .02, -1.72, .46)).items(): rig.move(n + q, at=(s * p[0], *p[1:]))
    for j, r in dict(Spine=.42, Neck=.26, Head=.26, Jaw=.12, Tail=.10).items(): rig.j[j]["r"] = r
    for j in rig.order:
        if j.endswith(("Upper", "Lower", "Paw")): rig.j[j]["r"] = .16
    rig.j["Tail"]["dangle"] = None
    for n in ("Left", "Right"): rig.limit(n + "FrontUpper", x=(-115, 88)); rig.limit(n + "FrontPaw", x=(-145, 125)); rig.limit(n + "HindUpper", x=(-88, 115))                    # the legs sit outside the body, so they may fold right back
    KY = -.50
    rig.add("Key", "Root", (0, KY, 3.55), limits=dict(x=(-12, 12), y=(-900, 900), z=(-12, 12)), r=.14)
    rig.add("Gear", "Root", (-.72, -.40, 2.88), part="Weak_Gear", limits=dict(x=(-900, 900), y=(-2, 2), z=(-2, 2)), r=.12)

    rig.layers = [moves.clockwork]

    cr = Creature("Keywound", rig, style("toybox"), asym="an open hatch with turning gears in its LEFT flank, and its LEFT ear is folded over", clips=dict(walk=moves.walk, bite=dict(gape=52, pace=1.3, rear=13), howl=dict(up=19, up_head=26, pace=1.2), death=moves.death), hero=dict(clip="bite", t=1.33, yaw=-40, pitch=7))
    red, blue, navy = enamel(RED, seed=1), enamel(BLUE, seed=2), enamel(NAVY, seed=4, chip=.6)
    cream = enamel(CREAM, chip=.45, rust=.6, seed=3); key, dark, steel = brass(seed=5), "dark", iron(seed=6); tooth = enamel("#e2dcc6", chip=.25, rust=.5, seed=9, metal="#a9adab")
    y0, y1, w0, w1, z0, z1 = -1.27, 1.23, -.92, .16, 2.44, 3.34                          # coat from y0 to y1, window from w0 to w1

    def coat(P, N, col):                                                                 # the check, with a bound edge in front, behind and below
        col = tartan(P, N, col); e = np.minimum(np.minimum(P[:, 1] - y0, y1 - P[:, 1]), P[:, 2] - 2.12); col = mix(col, hx(CREAM), step(.115, .10, e)); return mix(col, hx(RED), step(.022, .012, np.abs(e - .125)))
    check_ = enamel(BLUE, coat, seed=7, chip=.4); lining = enamel("#8d9391", chip=.7, rust=.7, seed=12)

    def boxprint(P, N, col):                                                             # seams, rivets and maker's star printed on the red box
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; col = mix(col, hx("#5d1814"), .8 * step(.030, .018, np.abs(y + 1.52)) * step(-1.0, -1.1, y))
        rear = step(-.6, -.8, N[:, 1]); d = np.hypot(P[:, 0], z - 2.62); col = mix(col, hx(CREAM), rear * step(.44, .42, d)); col = mix(col, hx(NAVY), rear * step(.035, .02, np.abs(d - .36))); col = mix(col, star_print(P, col, (0, 0, 2.62), .30, BLUE, 1), rear)
        side = step(.6, .8, np.abs(N[:, 0])); col = mix(col, hx(CREAM), side * step(.030, .018, np.abs(np.maximum(np.abs(y - 1.42) - .13, 1.80 - z)))); col = studs(P, col, [(q * .86, 1.42, zz) for q in (-1, 1) for zz in (1.98, 2.34, 2.70, 3.06, 3.40)], .060)
        return studs(P, col, [(q * .80, yy, zz) for q in (-1, 1) for yy in (-1.98, -1.36) for zz in (2.06, 2.42, 2.78, 3.14)] + [(xx, yy, 3.48) for xx in (-.52, -.18, .18, .52) for yy in (-1.98, -1.36)], .060)

    def skullprint(P, N, col):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; top = step(.5, .7, N[:, 2]); col = mix(col, hx(CREAM), top * step(.02, -.02, x - .10 - .16 * np.clip(y - 1.9, 0, 1))); s = step(.6, .8, np.abs(N[:, 0])); col = mix(col, hx("#5d1814"), .8 * step(.028, .016, np.abs(y - 1.98)) * s)
        return studs(P, col, [(q * .70, yy, zz) for q in (-1, 1) for yy in (1.80,) for zz in (3.50, 3.80, 4.10, 4.36)] + [(q * .5, yy, 4.45) for q in (-1, 1) for yy in (1.80, 2.60)], .055)

    def muzzleprint(P, N, col): return mix(studs(P, col, [(q * .45, 3.45 + .22 * i, 4.03 - .07 * (i % 2)) for q in (-1, 1) for i in range(3)], .035, hx("#3a2a20")), hx(BLUE), step(.5, .7, N[:, 2]) * step(.055, .04, np.abs(np.abs(P[:, 0]) - .20)))
    def mouth(p, up): return blend(p, lambda P, N, c: mix(hx("#141d20") + 0 * P, hx("#1fb0a4"), step(3.55, 2.7, P[:, 1]) * .8), lambda P, N, c: step(.6, .8, N[:, 2] * up) * step(4.02, 3.96, P[:, 1]) * step(.36, .34, np.abs(P[:, 0])))
    def plateprint(cy, cz, r): return lambda P, N, col: star_print(P, ringmark(ringmark(col, np.hypot(P[:, 1] - cy, P[:, 2] - cz), r * .80, .035, RED), np.hypot(P[:, 1] - cy, P[:, 2] - cz), r * .93, .02, NAVY), (0, cy, cz), r * .66, BLUE, 0)
    def cuffprint(P, N, col): col = mix(col, hx(BLUE), step(.02, -.02, np.abs(P[:, 2] - 1.36) - .11)); return mix(col, hx(RED), step(.03, .015, np.abs(P[:, 2] - 1.14)))
    redbox, skull, muzzle, cuffs = enamel(RED, boxprint, seed=1), enamel(RED, skullprint, seed=8), enamel(CREAM, muzzleprint, chip=.4, rust=.6, seed=3), enamel(CREAM, cuffprint, chip=.45, rust=.6, seed=10)

    def works(P, N, c):                                                                  # shadows of more wheels turning behind the glow
        col = paint_glow(P, N, c); u, w = P[:, 1], P[:, 2]
        for cy, cz, r, n in ((-.02, 3.12, .24, 9), (-.72, 2.66, .22, 8), (.02, 2.60, .17, 7)): a = np.arctan2(w - cz, u - cy); d = np.hypot(u - cy, w - cz); col = mix(col, hx("#0a5560"), .9 * step(.02, -.02, d - r - .035 * np.sign(np.sin(a * n))) * step(.05, .09, d))
        return mix(col, hx("#0a4a55"), .8 * step(.05, .0, np.minimum(np.minimum(u - w0, w1 - u), np.minimum(w - z0, z1 - w))))
    paint_glow = cr.paint("glow"); works.lit = 1.0

    # ---- body: a red tin box inside a tartan coat
    cr.add("Chest", ybox([(-1.30, 1.86, 3.50, .82, .82, .10), (.2, 1.66, 3.56, .86, .86, .10), (1.46, 1.60, 3.56, .86, .86, .10), (1.68, 1.86, 3.34, .66, .70, .10)]), redbox)
    U = [(-W, 3.32), (-W, 3.58), (-W + .14, S), (W - .14, S), (W, 3.58), (W, 2.12), (W - .12, 2.12), (W - .12, 3.44), (-W + .12, 3.44), (-W + .12, 3.32)]
    cr.add("Chest", M.plate(U, y1 - y0, c=(0, (y0 + y1) / 2, 0), ch=.04), check_)
    for a, b, lo, hi in ((y0, w0, 2.12, z1), (w1, y1, 2.12, z1), (w0 - .02, w1 + .02, 2.12, z0)): cr.add("Chest", M.box((-W + .06, (a + b) / 2, (lo + hi) / 2), (.12, b - a, hi - lo)), check_)
    for s in (-1, 1): cr.add("Chest", saw((s * (W - .05), y0 + .02, 2.20), (s * (W - .05), y1 - .02, 2.20), (0, 0, -.12), 7, .34, .06, (s, 0, 0)), cream)
    cr.add("Chest", saw((-.52, 1.60, 3.0), (.52, 1.60, 3.0), (0, .10, -.55), 5, .62, .06, (0, 1, 0)), cream)
    door = M.loft([[(x - t * .05, y, z + t * .02) for t, y in ((0, w0 + .03), (0, w1 - .03), (1, w1 - .03), (1, w0 + .03))] for x, z in ((-W - .01, 2.46), (-W - .34, 2.10), (-W - .42, 1.62))])
    cr.add("Chest", door, blend(enamel(BLUE, tartan, seed=7, chip=.5), lining, lambda P, N, c: step(.05, .25, N[:, 2])))
    cr.add("Hips", ybox([(-2.26, 2.12, 3.26, .56, .62, .10), (-2.06, 1.94, 3.48, .78, .78, .10), (-.62, 1.90, 3.46, .78, .78, .10)]), redbox)

    # ---- the key
    def bow(s):
        R = rot(0, s * 14, 0); return M.sweep([v(0, KY + s * .80, 5.32) + rot(-s * 14, 0, 0) @ v(0, .70 * math.cos(a) * (1 + .10 * math.sin(a)), .86 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 20, endpoint=False)], .17, closed=True, sec=[(.8, .95), (-.8, .95), (-1.05, 0), (-.8, -.95), (.8, -.95), (1.05, 0)])
    cr.add("Key", bow(1) + bow(-1), key)
    cr.add("Key", M.lathe((0, KY, 3.30), (0, KY, 5.3), [(0, .17), (.22, .17), (.23, .32), (.31, .32), (.33, .19), (.72, .19), (.86, .30), (1, .12)], 10), key)

    # ---- neck, head, jaw
    a, b = rig.at("Neck"), rig.at("Head"); R = frame(b - a); L = float(np.linalg.norm(b - a))
    for i, (q0, q1, h) in enumerate(((-.25, .42, .60), (.1, .72, .50), (.4, L + .25, .40))): cr.add("Neck", zbox([(q0, 0, 0, h, h * .92, .1), (q1, 0, 0, h, h * .92, .1)]).at(a, R), [cream, blue, red][i])
    h = lambda y: y + .06
    cr.add("Head", ybox([(1.44, 3.42, 4.26, .56, .56, .10), (1.64, 3.34, 4.46, .70, .68, .10), (2.72, 3.38, 4.42, .70, .66, .10), (2.86, 3.50, 4.30, .58, .54, .10)]), skull)
    cr.add("Head", ybox([(2.40, 3.56, 4.20, .46, .44, .08), (4.04, 3.60, 4.10, .42, .40, .08), (4.14, 3.68, 4.02, .34, .32, .08)]), mouth(muzzle, -1))
    cr.add("Head", M.box((0, 4.16, 4.04), (.38, .24, .28), ch=.05), dark)
    for s in (-1, 1):
        n = unit(v(s * .35, 1, 0)); e = v(s * .56, 2.97, 3.98)
        cr.add("Head", M.rod(e - n * .17, e + n * .05, .24, n=10, ch=.03), steel); cr.add("Glow_Eyes", M.lathe(e, e + n * .13, [(0, .185), (.45, .165), (1, .07)], 10), lens(e, n, .185), on="Head")
        cr.add("Head", saw((s * .10, 3.02, 4.26), (s * .92, 2.84, 4.62), (0, .20, -.20), 4, .26, .07, (0, .7, .7), seed=3), cream)
        cr.add("Head", saw((s * .45, 3.0, 3.92), (s * .43, 4.16, 3.90), (s * .08, 0, -.22), 4, .20, .05, (s, 0, 0)), cream)
        cr.add("Head", saw((s * .35, 2.86, 3.62), (s * .33, 4.04, 3.62), (0, 0, -.04), 6, .22, .05, (s, 0, 0)), tooth)
        cr.add("Head", M.tooth((s * .29, 4.04, 3.64), (s * .29, 4.08, 3.10), .085, .075), tooth)
    cr.add("Head", M.loft([[(.24, 1.66, 4.40), (.70, 1.60, 4.36), (.70, 1.86, 4.36), (.24, 2.04, 4.40)], [(.28, 1.62, 4.86), (.86, 1.50, 4.82), (.88, 1.66, 4.80), (.30, 1.84, 4.84)], [(.72, 1.50, 5.46)]]), red)
    cr.add("Head", M.loft([[(-.24, 1.66, 4.40), (-.24, 2.04, 4.40), (-.70, 1.86, 4.36), (-.70, 1.60, 4.36)], [(-.28, 1.62, 4.92), (-.28, 1.86, 4.84), (-.90, 1.74, 4.80), (-.88, 1.54, 4.88)], [(-.40, 2.02, 4.94), (-.44, 2.06, 4.82), (-.98, 1.98, 4.76), (-.96, 1.96, 4.88)], [(-.88, 2.52, 4.42)]]), red)
    cr.add("Head", disc((.80, 2.38, 3.50), .26, .14) + disc((-.80, 2.38, 3.50), .26, .14, (-1, 0, 0)), key)
    cr.add("Glow_Throat", M.box((0, 2.82, 3.52), (.66, .30, .22), ch=.05), "glow", on="Head")
    cr.add("Jaw", ybox([(2.14, 3.20, 3.62, .38, .42, .08), (2.50, 3.10, 3.60, .40, .44, .08), (2.62, 3.10, 3.54, .40, .44, .08), (3.86, 3.18, 3.50, .36, .38, .08), (3.96, 3.24, 3.46, .30, .32, .06)]), mouth(cream, 1))
    for s in (-1, 1):
        cr.add("Jaw", saw((s * .39, 2.98, 3.34), (s * .37, 4.00, 3.34), (s * .07, 0, -.22), 4, .38, .05, (s, 0, 0)), cream)
        cr.add("Jaw", saw((s * .30, 2.90, 3.46), (s * .28, 3.88, 3.46), (0, 0, .05), 5, .20, .05, (s, 0, 0)), tooth)
    cr.add("Jaw", saw((-.42, 3.94, 3.36), (.42, 3.94, 3.36), (0, .07, -.26), 4, .42, .06, (0, 1, 0)), cream)

    # ---- tail
    cr.add("Tail", M.loft([[(x * w, -2.12 + y * w + dy, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w, dy in ((3.16, .18, .02), (3.9, .19, -.42), (4.35, .17, -.46))] + [[(0, -2.34, 4.95)]]), cream)

    # ---- legs
    for e, a0, a1, a2, lx in (("Front", .98, .90, .96, LX), ("Hind", -1.52, -1.10, -1.72, LX - .02)):
        P = "*%s" % e; r = .48 if e == "Front" else .60
        cr.pair(P + "Upper", M.rod((.46, a0, 2.42), (1.3, a0, 2.42), .22, n=8), steel)
        cr.pair(P + "Upper", disc((1.52, a0, 2.42), r, .22, n=14), enamel(CREAM, plateprint(a0, 2.42, r), seed=11, chip=.5))
        cr.pair(P + "Upper", zbox([(1.18, lx, a1, .20, .21, .05), (1.42, lx, a1, .24, .27, .05), (2.42, lx + .02, a0, .23, r * .82, .05)]), red)
        cr.pair(P + "Lower", cuff((lx, a1, 1.52), (lx, a2, .26), (.23, .26), (.43, .47), 4, .22, front=.26, hollow=.04), cuffs)
        cr.pair(P + "Paw", ybox([(a2 - .30, 0, .34, .26, .24, .06), (a2, 0, .60, .32, .22, .06), (a2 + .52, 0, .42, .36, .28, .06), (a2 + .62, 0, .30, .32, .25, .06)]).at((lx, 0, 0)), navy)
        for x in (-.23, 0, .23): cr.pair(P + "Paw", M.box((lx + x * 1.05, a2 + .70, .15), (.21, .30, .30), taper=.7), navy); cr.pair(P + "Paw", M.spike((lx + x * 1.1, a2 + .80, .12), (lx + x * 1.2, a2 + 1.06, .02), .07, 4), "claw")

    # ---- works in the flank
    cr.add("Glow_Works", M.box((-.87, (w0 + w1) / 2, (z0 + z1) / 2), (.08, w1 - w0 + .06, z1 - z0 + .06)), works, on="Chest")
    cr.add("Weak_Gear", M.plate(M.gear(9, .40, .30), .09, R=rot(0, 0, 90)).at((-1.02, -.40, 2.88)), steel); cr.add("Weak_Gear", M.rod((-.64, -.40, 2.88), (-1.12, -.40, 2.88), .10, n=6), key)
    cr.add("Chest", M.plate(M.gear(7, .25, .17), .05, R=rot(0, 0, 90)).at((-.935, -.02, 3.08)), key)
    return cr
