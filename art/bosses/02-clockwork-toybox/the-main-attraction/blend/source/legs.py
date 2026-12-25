"""Six legs torn off six different toys.  Each function dresses one leg: H hip, K knee, A ankle, s side (+1 right).  Feet stand on z = 0 and point forward (+Y)."""
from kit import *
from toylib import *
from paint import H as HX, stretched


def joints(rig, n): return [rig.at(n + q).astype(float) for q in ("Upper", "Lower", "Foot")]
def cuff(a, b, r, w=.13, n=9): return mesh.rod(a, b, r, n=n, ch=min(.05, w / 2))


def torn(H, K, r, col, paint, cr, n, teeth=9, seed=0):
    """Ragged tin rim where the leg was ripped off its owner."""
    d = unit(K - H); M = frame(-d); return zigzag(.30, .78, .52, r * .92, r * 1.10, teeth, .07, H + d * .52, M)


def soldier(cr, rig, n, s):
    H, K, A = joints(rig, n); d1, d2 = K - H, A - K; BL = "#234a63"
    cr.add(n + "Upper", lambda P: smin(capsule(P, H, H + d1 * .55, .40, .60), capsule(P, H + d1 * .5, K, .58, .42), .15), enamel(BL, lambda P, N: np.where((np.abs(cross_side(P, H, K)) < .10)[:, None], HX("#a8362b"), HX(BL)), chip=.5, seed=3))
    cr.add(n + "Upper", torn(H, K, .52, BL, None, cr, n), enamel(BL, chip=.8, seed=4))
    top = K + d2 * .02
    cr.add(n + "Lower", lambda P: smin(smin(capsule(P, K, A, .40, .34), ellipsoid(P, K + d2 * .35 - v(0, .06, 0), (.44, .47, .60)), .12), sphere(P, K, .43), .1), leather_black(5))
    cr.add(n + "Lower", mesh.lathe(K + d2 * .20, K + d2 * .02, [(0, .47), (.35, .56), (1, .60), (.92, .45)], 9), enamel(CREAM, chip=.5, seed=6))
    cr.add(n + "Lower", mesh.box(K + d2 * .13 + v(s * .54, .05, 0), (.10, .24, .20), .03), brass(2))
    y = A[1]; x = A[0]
    foot = lambda P: smin(smin(capsule(P, A, v(x, y + .05, .40), .34, .36), capsule(P, v(x, y + .10, .36), v(x + s * .05, y + .98, .30), .36, .37), .18), capsule(P, v(x, y - .30, .28), v(x, y, .30), .30, .30), .12)
    cr.add(n + "Foot", lambda P: smax(foot(P), .16 - P[:, 2], .03), leather_black(7)); sole = [(-.36, -.62), (.36, -.62), (.40, -.10), (.36, .30), (.47, .90), (.34, 1.36), (-.24, 1.38), (-.42, .92), (-.33, .30), (-.40, -.10)]
    cr.add(n + "Foot", mesh.plate([(a * s, b) for a, b in sole], .20, ch=.04).at((x, y, .10), rot(-90, 0, 0) @ np.diag([1, 1, 1.0])), turned("#5b3a22", seed=3)); cr.add(n + "Foot", mesh.box((x, y - .40, .16), (.62, .42, .32), .05), "dark")
    cr.add(n + "Foot", mesh.ball((x + s * .05, y + 1.05, .30), (.43, .40, .27), 9, 4), brass(8))


def cross_side(P, a, b):
    """Signed distance from the plane through a, b that also holds the Y axis' direction: the side seam of a trouser leg."""
    d = unit(np.asarray(b, float) - a); u = np.cross(d, (1.0, 0, 0)); u = u / np.linalg.norm(u); return (P - np.asarray(a, F)) @ np.asarray(u, F)


def leather_black(seed=0): return enamel("#363a46", None, under="#77736a", bare="#8b8d88", rust="#2c2a2e", chip=.28, fade=.1, grime=.45, seed=seed, gloss=.8)


def horse(cr, rig, n, s):
    H, K, A = joints(rig, n); d1, d2 = K - H, A - K; hide = enamel("#cfc3a4", None, under="#8a5a30", bare="#6d4526", rust="#4b2d18", chip=.40, crackle=.7, seed=11)
    cr.add(n + "Upper", lambda P: smin(ellipsoid(P, H + d1 * .30, (.54, .66, .74), frame(-d1)), capsule(P, H + d1 * .4, K, .44, .36), .2), hide); cr.add(n + "Upper", torn(H, K, .56, None, None, cr, n, 8), hide)
    cr.add(n + "Lower", lambda P: smin(smin(sphere(P, K, .38), capsule(P, K, K + d2 * .72, .27, .22), .12), ellipsoid(P, A + v(0, -.02, .10), (.30, .33, .28)), .14), hide)
    m = K + d2 * .42; e = unit(d2) * .16; cr.add(n + "Lower", cuff(m - e, m + e, .34, .3), enamel(RED, chip=.5, seed=2)); cr.add(n + "Lower", mesh.ball(m + v(s * .33, .04, 0), .13, 7, 4), brass(3))
    x, y = A[0], A[1]; tuft = [mesh.spike(A + v(.22 * math.cos(a), .24 * math.sin(a), .0), A + v(.50 * math.cos(a), .52 * math.sin(a) - .05, -.30), .13, 4) for a in np.radians([180, 215, 250, 290, 325, 0])]
    cr.add(n + "Foot", lambda P: smax(tube(P, [(-.1, x, y + .16, .54, .62), (.10, x, y + .15, .52, .60), (.52, x, y + .02, .36, .38), (.80, x, y, .27, .29)], 2.3), P[:, 2] - .74, .08), brass(4, .2)); cr.add(n + "Foot", sum(tuft, None), enamel("#7d2c22", chip=.2, seed=9))


def duck(cr, rig, n, s):
    H, K, A = joints(rig, n); d1, d2 = K - H, A - K; YE, OR = "#c99a35", "#c4642a"
    fl = [mesh.spike(H + d1 * t + v(.40 * math.cos(a), .40 * math.sin(a), 0), H + d1 * (t + .42) + v(.72 * math.cos(a), .72 * math.sin(a), -.05), .24, 4) for t, k, o in ((.34, 7, 0), (.62, 6, .4)) for a in np.arange(k) * 2 * math.pi / k + o]
    cr.add(n + "Upper", lambda P: smin(ellipsoid(P, H + d1 * .42, (.62, .66, .86), frame(-d1)), sphere(P, K, .33), .18), enamel(YE, chip=.42, seed=21)); cr.add(n + "Upper", sum(fl, None), enamel("#d9b45a", chip=.3, seed=22))
    cr.add(n + "Lower", lambda P: smin(sphere(P, K, .32), capsule(P, K, A, .22, .21), .1), enamel(OR, chip=.45, seed=23)); cr.add(n + "Lower", sum((mesh.ring(K + d2 * t, .235, .055, d2, 8, 4) for t in (.30, .48, .66, .84)), None), enamel(OR, chip=.6, seed=24))
    x, y = A[0], A[1]; web = [(-.20, -.50), (.20, -.50), (.30, .10), (.86, 1.02), (.50, 1.00), (.34, 1.22), (.17, 1.10), (0, 1.44), (-.17, 1.10), (-.34, 1.22), (-.50, 1.00), (-.86, 1.02), (-.30, .10)]
    cr.add(n + "Foot", mesh.plate([(a * .92, b) for a, b in web], .15, ch=.03).at((x, y, .075), rot(-90, 0, 0)), enamel("#d07a34", chip=.45, seed=25))
    ribs = [mesh.lathe((x, y - .05, .36), (x + a * .92, y + b, .13), [(0, .17), (.55, .13), (.9, .12), (1, .05)], 6) for a, b in ((-.80, .98), (0, 1.38), (.80, .98))]; cr.add(n + "Foot", sum(ribs, None) + mesh.ball((x, y, .42), (.30, .32, .36), 8, 5) + mesh.spike((x, y - .25, .22), (x, y - .74, .10), .13, 5), enamel(OR, chip=.5, seed=26))


def robot(cr, rig, n, s):
    H, K, A = joints(rig, n); d1, d2 = K - H, A - K; TE = "#5f7f88"; M1 = frame(-d1, (0, 1, 0)); M2 = frame(-d2, (0, 1, 0))
    cr.add(n + "Upper", mesh.box(H + d1 * .48, (.86, .92, .98), .10, M1) + mesh.rod(K - v(0, .46, 0), K + v(0, .46, 0), .34, n=10, ch=.06), enamel(TE, chip=.6, seed=31)); cr.add(n + "Upper", mesh.box(H + d1 * .48 + M1[:, 0] * s * .40, (.14, .60, .62), .04, M1), enamel(CREAM, chip=.55, seed=32)); cr.add(n + "Upper", mesh.rod(H - d1 * .02, H + d1 * .3, .30, n=8), steel(seed=3))
    cr.add(n + "Upper", rivets([H + d1 * .48 + M1 @ np.array([a * .32, .47, b * .36]) for a in (-1, 1) for b in (-1, 1)], (0, 1, 0), .085) + rivets([H + d1 * .48 + M1 @ np.array([a * .32, -.47, b * .36]) for a in (-1, 1) for b in (-1, 1)], (0, -1, 0), .085), brass(5))
    cr.add(n + "Lower", mesh.box(K + d2 * .02, (.40, .74, .52), .07, M2) + mesh.rod(K + d2 * .1, A + d2 * .05, .17, n=8), steel(seed=5)); cr.add(n + "Lower", mesh.bellows(K + d2 * .24, A - d2 * .02, .37, .25, 4, 9), enamel(RED, chip=.45, seed=33))
    x, y = A[0], A[1]; cr.add(n + "Foot", mesh.box((x + s * .04, y + .12, .24), (1.08, 1.62, .48), .09) + mesh.box((x, y - .02, .54), (.72, .80, .36), .08, taper=.8), enamel(TE, chip=.6, seed=34)); cr.add(n + "Foot", mesh.box((x + s * .04, y + .78, .30), (1.16, .52, .50), .10), enamel(RED, chip=.55, seed=35)); cr.add(n + "Foot", rivets([(x + s * .04 + a * .43, y + b, .48) for a in (-1, 1) for b in (-.45, .36)], (0, 0, 1), .08), brass(6))


def lion(cr, rig, n, s):
    H, K, A = joints(rig, n); d1, d2 = K - H, A - K; wood = turned("#7a4a26", seed=41)
    cr.add(n + "Upper", mesh.lathe(H - d1 * .02, K, [(0, .34), (.16, .50), (.24, .50), (.29, .36), (.36, .42), (.62, .60), (.80, .56), (1, .30)], 10), wood); cr.add(n + "Upper", mesh.ring(H + d1 * .27, .43, .075, d1, 10, 4), brass(9))
    cr.add(n + "Lower", mesh.ball(K, .43, 9, 6) + mesh.lathe(K, A, [(0, .30), (.30, .26), (.36, .40), (.46, .40), (.52, .24), (.82, .22), (1, .30)], 9), wood); cr.add(n + "Lower", mesh.ball(K + v(s * .36, 0, 0), .18, 8, 4), brass(1))
    x, y = A[0], A[1]; claw = lambda P: smin(smin(sphere(P, A, .33), capsule(P, A, v(x, y + .15, .62), .32, .36), .1), np.min([chain(P, [v(x + a * .16, y + .12, .66), v(x + a * .40, y + .55 + b, .62), v(x + a * .46, y + .84 + b, .28)], [.20, .19, .13], .06) for a, b in ((-1, -.10), (0, .06), (1, -.10))], 0), .08)
    cr.add(n + "Foot", lambda P: np.minimum(claw(P), chain(P, [v(x, y - .10, .62), v(x, y - .46, .52), v(x, y - .54, .22)], [.20, .17, .11], .05)), brass(12, .25)); cr.add(n + "Foot", mesh.ball((x, y + .16, .37), .37, 10, 6), enamel("#2c5873", chip=.5, seed=43)); cr.add(n + "Foot", sum((mesh.spike((x + a * .46, y + .82 + b, .36), (x + a * .42, y + .92 + b, .03), .10, 5) for a, b in ((-1, -.10), (0, .06), (1, -.10))), None), "bone")


def elephant(cr, rig, n, s):
    H, K, A = joints(rig, n); d1, d2 = K - H, A - K; GR = "#6c7f8f"; hide = enamel(GR, None, under="#c9bd9c", chip=.42, crackle=.8, seed=51)
    cr.add(n + "Upper", lambda P: smin(capsule(P, H, K, .60, .56), ellipsoid(P, H + d1 * .4, (.72, .74, .72)), .2), hide); cr.add(n + "Upper", torn(H, K, .66, None, None, cr, n, 9), hide)
    cr.add(n + "Lower", lambda P: smin(sphere(P, K, .57), capsule(P, K, A, .52, .56), .1) - .025 * np.cos(P[:, 2] * 13), hide); m = K + d2 * .52; e = unit(d2) * .15; cr.add(n + "Lower", cuff(m - e, m + e, .67, .3, 11), enamel(RED, chip=.4, seed=52)); cr.add(n + "Lower", sum((mesh.ball(m + v(.69 * math.cos(a), .69 * math.sin(a), 0), .10, 5, 3) for a in np.radians(np.arange(0, 360, 45) + 20)), None), brass(2))
    x, y = A[0], A[1]; cr.add(n + "Foot", lambda P: smax(tube(P, [(-.1, x, y + .06, .74, .80), (.12, x, y + .06, .74, .80), (.55, x, y, .60, .62), (.95, x, y, .54, .56)], 2.2), P[:, 2] - .92, .12), hide); cr.add(n + "Foot", sum((mesh.ball((x + .66 * math.sin(a), y + .10 + .72 * math.cos(a), .20), (.19, .13, .20), 7, 4, rot(0, 0, -math.degrees(a))) for a in np.radians([-66, -24, 24, 66])), None), enamel(CREAM, chip=.3, seed=53))


KINDS = dict(RightFront=soldier, LeftFront=horse, RightMid=duck, LeftMid=robot, RightHind=lion, LeftHind=elephant)
