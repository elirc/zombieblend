"""Anatomy shared by all zombies: skull, teeth, arms, clawed hands, torso, trousers, boots.
Everything is a closure over numpy SDFs; limb code works on the +X side (mirror first)."""
from zcore import *

S, E, W_ = (1.19, 0, 3.66), (1.49, 0, 3.10), v(1.49, -0.06, 2.30)
HIP, KNEE, ANK = (0.47, 0, 1.98), (0.50, 0.0, 1.20), (0.50, 0, 0.30)


def mir(P, s):
    return P * np.array([s, 1, 1], F)


# ================================================================ HEAD
class HeadShape:
    """Skull with sockets, brows, cheekbones, open jaw.  All numbers in head-local studs."""
    def __init__(self, C=(0, 0.02, 4.58), tilt=(0, 0, 0), cran=(.45, .50, .42), cran_c=(0, -.10, .15), face=(.35, .37, .42),
                 cheek=.075, brow=1.0, brow_in=.09, brow_out=.19, jaw_w=1.0, jaw_z=-.53, chin=.09, hollow=1.0,
                 mouth=(((-.09, .47, -.34), (.09, .47, -.35)), (.115, .11)), mouth_k=.03,
                 nose="hook", eye_r=(.098, .098), eye_z=(.045, .045), eye_x=.185, lid=(18, 18), ears=(1, 1), wrinkle=1.0, seed=0, fat=0.0):
        self.__dict__.update({k: v_ for k, v_ in locals().items() if k != "self"})
        self.R = rot(*tilt)
        self.eyes = [np.array([sx * eye_x, .345, eye_z[i]], F) for i, sx in enumerate((-1, 1))]

    def h(self, P):
        return local(P, self.C, self.R)

    def world(self, q):
        return np.asarray(q, F) @ self.R.T + np.asarray(self.C, F)

    def mouth_d(self, h):
        return chain(h, self.mouth[0], self.mouth[1], .04)

    def skin(self, P):
        h = self.h(P); o = self
        d = smin(ellipsoid(h, o.cran_c, o.cran), ellipsoid(h, (0, .12, -.09), o.face), .15)
        jw, jz = o.jaw_w, o.jaw_z
        mand = chain(h, [(-.37 * jw, -.04, -.12), (-.31 * jw, .05, -.40), (-.14 * jw, .35, jz), (.14 * jw, .35, jz), (.31 * jw, .05, -.40), (.37 * jw, -.04, -.12)],
                     [.055, .08, .08, .08, .08, .055], .05)
        d = smin(d, mand, .09)
        d = smin(d, ellipsoid(h, (0, .40, jz - .01), (.13 * jw, .085, o.chin)), .06)
        d = smin(d, ellipsoid(h, (0, .36, -.18), (.20, .15, .10)), .08)                  # muzzle
        if o.fat:
            for sx in (-1, 1):
                d = smin(d, ellipsoid(h, (sx * .30, .14, -.33), (.17 * o.fat, .22, .20)), .1)
            d = smin(d, ellipsoid(h, (0, .12, jz - .02), (.27, .26, .12 * o.fat)), .1)
        for i, sx in enumerate((-1, 1)):
            d = smin(d, chain(h, [(sx * .44, -.02, .0), (sx * .375, .24, -.035), (sx * .20, .43, -.10)], [.05, o.cheek, .05]), .06)
            d = sub(d, ellipsoid(h, (sx * .43, .24, -.25), (.12 * o.hollow, .19, .13)), .09)
            d = sub(d, ellipsoid(h, (sx * .50, .24, .17), (.09, .16, .13)), .08)           # temple
            ex, ez = o.eyes[i][0], o.eyes[i][2]
            d = sub(d, ellipsoid(h, (ex, .51, ez - .005), (.150, .17, .125), rot(0, sx * 14, 0)), .055)
            b = o.brow
            d = smin(d, chain(h, [(sx * .41, .19, ez + o.brow_out - .05), (sx * .27, .405, ez + o.brow_out), (sx * .065, .485, ez + o.brow_in)],
                              [.05, .085 * b, .070 * b]), .075)
            # heavy upper lid, thin lower lid
            q = h - o.eyes[i]
            sph = length(q) - (o.eye_r[i] + .020)
            a = np.radians(o.lid[i])
            up = q[:, 2] * np.cos(a) + sx * q[:, 0] * -np.sin(a) * 1.0
            d = smin(d, smax(sph, .028 - up, .015), .02)
            d = smin(d, smax(sph - .004, up + .062, .015), .02)
            # ear
            if o.ears[i]:
                er = ellipsoid(h, (sx * .475, -.07, -.03), (.045, .10, .145), rot(8, sx * 10, sx * -22))
                er = sub(er, ellipsoid(h, (sx * .53, -.045, -.02), (.035, .055, .085)), .02)
                if o.ears[i] < 1:
                    er = sub(er, sphere(h, (sx * .50, -.12, .11), .085), .01)
                d = smin(d, er, .025)
        if o.nose == "hook":
            d = smin(d, chain(h, [(0, .445, .10), (.012, .56, -.03), (.0, .575, -.115)], [.042, .058, .06]), .035)
            for sx in (-1, 1):
                d = smin(d, sphere(h, (sx * .058, .505, -.12), .043), .025)
                d = sub(d, ellipsoid(h, (sx * .036, .565, -.172), (.022, .035, .03)), .01)
        elif o.nose == "rot":                                                          # half gone
            d = smin(d, chain(h, [(0, .445, .11), (0, .54, .02), (.02, .52, -.09)], [.042, .055, .045]), .03)
            d = sub(d, ellipsoid(h, (-.035, .56, -.10), (.034, .06, .055), rot(0, 15, 0)), .012)
            d = sub(d, ellipsoid(h, (.045, .55, -.12), (.024, .05, .035)), .012)
        elif o.nose == "snub":
            d = smin(d, chain(h, [(0, .445, .10), (0, .52, .0), (0, .55, -.08)], [.04, .05, .072]), .035)
            for sx in (-1, 1):
                d = smin(d, sphere(h, (sx * .062, .50, -.10), .048), .025)
                d = sub(d, ellipsoid(h, (sx * .035, .575, -.135), (.022, .03, .024)), .01)
        else:
            d = smin(d, chain(h, [(0, .445, .10), (0, .49, -.06)], [.04, .05]), .035)
        m = o.mouth_d(h)
        d = d - .030 * np.exp(-((m - .022) / .026) ** 2) * step(.10, .30, h[:, 1])              # lips
        d = sub(d, m, o.mouth_k)
        # forehead furrows and cheek folds
        fw = step(.22, .36, h[:, 1]) * np.exp(-((h[:, 2] - .30) / .075) ** 2)
        d = d + .010 * o.wrinkle * fw * np.sin(h[:, 2] * 105 + 3 * np.abs(h[:, 0]) * 6)
        for sx in (-1, 1):
            d = d + .014 * o.wrinkle * np.exp(-(capsule(h, (sx * .13, .5, -.12), (sx * .27, .36, -.36), .005) / .022) ** 2)
        return d + folds(P, o.seed + 70, .010, (5, 5, 5))

    def neck(self, P):
        return capsule(P, (0, -.03, 4.05), self.world((0, -.14, -.20)), .15, .24)

    def paint_extra(self, lip="#5a3b3c", drool="#33201a", stub=0.0, scalp=None, socket="#2c2526", inside="#170b0c", more=None):
        def ex(P, N, c, col):
            h = self.h(P)
            for i, sx in enumerate((-1, 1)):
                q = (h - self.eyes[i]) / np.array([1.15, 1.6, 1.0], F)
                col = mix(col, hexrgb(socket)[None], np.exp(-(np.maximum(length(q) - .075, 0) / .070) ** 2) * .90)
            m = self.mouth_d(h)
            fr = step(.18, .32, h[:, 1])
            col = mix(col, hexrgb(lip)[None], np.exp(-(np.maximum(m - .01, 0) / .030) ** 2) * fr * .8)
            run = noise(h * np.array([21, 3, 2.6], F), 1, 5) * .62 + .42 * fbm(h, 9, 6, 2) + .22 * np.exp(-(h[:, 0] / .15) ** 2) - 1.5 * np.maximum(-.47 - h[:, 2], 0)
            run = step(.52, .70, run) * step(-.28, -.40, h[:, 2]) * fr * step(.16, .05, m)
            col = mix(col, hexrgb(drool)[None], run * .75)
            if stub:
                s_ = step(-.10, -.26, h[:, 2]) * step(-.05, .12, h[:, 1])
                col = mix(col, col * .55, s_ * stub * (.45 + .55 * step(.4, .7, noise(P, 42, 3))))
            if scalp:
                hexs, fn = scalp
                col = mix(col, hexrgb(hexs)[None], fn(h))
            if more:
                col = more(P, N, c, col, h)
            deep = step(.012, -.02, m) * fr
            return mix(col, hexrgb(inside)[None], deep)
        return ex

    def eye_groups(self, tris=60, iris=("#b9b45a", "#8b8f8a"), sclera=("#efe6b4", "#e3dfc6"), pupil=(.030, .0), look=((.0, .0), (.0, .0))):
        out = []
        for i in (0, 1):
            c, r = self.eyes[i], self.eye_r[i]

            def f(P, c=c, r=r):
                return length(self.h(P) - c) - r

            def paint(P, N, k, c=c, r=r, i=i):
                q = (self.h(P) - c) / r
                rr = np.sqrt((q[:, 0] - look[i][0]) ** 2 + (q[:, 2] - look[i][1]) ** 2) + (q[:, 1] < 0) * 9
                col = np.repeat(hexrgb(sclera[i])[None], len(P), 0)
                vn = step(.80, .97, ridge(P, 13, 60 + i, 2)) * step(.42, .85, rr)
                col = mix(col, hexrgb("#7c3b2e")[None], vn * .55)
                col = mix(col, hexrgb("#8a7a4a")[None], step(.6, 1.05, rr) * .6)
                col = mix(col, hexrgb(iris[i])[None], step(.46, .38, rr))
                col = mix(col, hexrgb(iris[i])[None] * .35, step(.06, .02, np.abs(rr - .44)) * .8)
                if pupil[i]:
                    col = mix(col, hexrgb("#0d0b08")[None], step(pupil[i] / r + .05, pupil[i] / r - .03, rr))
                g = np.exp(-(((q[:, 0] + .25) ** 2 + (q[:, 2] - .30) ** 2) / .02)) * (q[:, 1] > 0)
                return mix(col, np.ones((1, 3), F), g * .9)
            l = Layer("eye%d" % i, f, paint); l.lit = .85
            out.append(Group("eye%d" % i, [l], tris, .016, 80))
        return out

    def teeth(self, upper, lower, col="#c9b98a", dark="#5a4526", depth=.022):
        """rows: list of (x, y, z_gum, length, width, lean) in head-local studs."""
        pcs, caps = [], []
        for rowi, row in enumerate((upper, lower)):
            sg = -1 if rowi == 0 else 1
            for x, y, z, L, w, lean in row:
                a, b = self.world((x, y, z - sg * .02)), self.world((x + lean, y + .012, z + sg * L))
                side = (self.R @ v(1, 0, 0)); out = self.R @ v(0, 1, 0)
                # follow the dental arch
                yaw = np.arctan2(x, .30) * .9
                sd = side * np.cos(yaw) - out * np.sin(yaw); ot = out * np.cos(yaw) + side * np.sin(yaw)
                pcs.append(wedge(a, b, (w / 2, depth), (w / 2 * .62, depth * .55), sd, ot))
                caps.append((a, b, w / 2))
        def f(P):
            return np.min([capsule(P, a, b, r * .9, r * .6) for a, b, r in caps], 0)

        def paint(P, N, c):
            t = np.zeros(len(P), F); best = np.full(len(P), 9, F)
            for a, b, r in caps:
                ab = b - a; u = np.clip((P - a) @ ab / (ab @ ab), 0, 1); dd = length(P - a - u[:, None] * ab)
                m = dd < best; best[m] = dd[m]; t[m] = u[m]
            cc = mix(np.repeat(hexrgb(dark)[None], len(P), 0), hexrgb(col)[None], step(.12, .6, t))
            return stains(P, cc, "#4a3a20", 14, 8, .5, .7, .6)
        l = Layer("teeth", f, paint); l.lit = .5
        return shells("teeth", pcs, l)


# ================================================================ ARMS AND HANDS
def upper_arm(Q, r=1.0, dy=.33):
    """dy: shoulder depth; broad from the side, slim from the front."""
    d = capsule(Q, S, E, .22 * r, .165 * r)
    d = smin(d, ellipsoid(Q, (1.24, -.02, 3.54), (.250 * r, dy, .33)), .10)
    return smin(d, ellipsoid(Q, (1.38, .04, 3.34), (.20 * r, .22 * r, .26)), .08)


def fore_arm(Q, r=1.0):
    d = chain(Q, [E, (1.50, .01, 2.86), (1.49, -.03, 2.52), W_], [.165 * r, .185 * r, .125 * r, .105 * r], .05)
    d = smin(d, capsule(Q, (1.60, -.10, 3.00), (1.57, -.10, 2.36), .05, .045), .05)      # ulna
    return smin(d, sphere(Q, (1.52, -.15, 3.08), .085), .05)                             # elbow point


HX, HY = 1.49, -.075                                 # hand frame
FINGERS = [(-.150, 1.0), (-.050, 1.13), (.058, 1.09), (.160, .93)]


def _finger(fx, L, spread):
    sp = fx * 1.15 * spread
    y = HY + .15
    return [(HX + fx, y, 2.195), (HX + fx + sp * .5, y + .235 * L, 2.216), (HX + fx + sp * .85, y + .370 * L, 2.145), (HX + fx + sp * .95, y + .385 * L, 2.055)]


def hand(Q, r=1.0, spread=1.0):
    """Palm down, fingers arched forward and clawing down: becomes a grasping claw when the arm is raised."""
    d = ellipsoid(Q, (HX, HY + .02, 2.185), (.200 * r, .22, .090 * r))
    d = smin(d, capsule(Q, W_ - v(0, 0, .035), (HX, HY - .01, 2.19), .095, .09), .05)
    for fx, L in FINGERS:
        a, b, c, e = _finger(fx, L, spread)
        d = smin(d, chain(Q, [a, b, c, e], [.058 * r, .053 * r, .048 * r, .038 * r], .012), .025)
        d = smin(d, sphere(Q, b, .060 * r), .012)
    return smin(d, chain(Q, [(HX - .12, HY - .05, 2.17), (HX - .285, HY + .07, 2.175), (HX - .365, HY + .22, 2.12), (HX - .355, HY + .30, 2.045)], [.07, .060 * r, .050, .038], .02), .03)


def hand_nails(Q, spread=1.0):
    ds = []
    for fx, L in FINGERS:
        e = v(*_finger(fx, L, spread)[3])
        ds.append(capsule(Q, e + v(0, .022, .03), e + v(fx * .06, .032, -.078), .034, .011))
    ds.append(capsule(Q, (HX - .355, HY + .318, 2.06), (HX - .345, HY + .34, 1.975), .032, .011))
    return np.min(ds, 0)


def hand_paint(base, seed, **kw):
    def ex(P, N, c, col):
        t = step(.30, .58, P[:, 1])
        col = mix(col, hexrgb("#3d3a33")[None], t * .55)
        return stains(P, col, "#3a241c", 7, seed + 3, .55, .68, .55)
    return skin(base, seed, extra=ex, **kw)


# ================================================================ TORSO
def torso(P, prof, sh=(.46, .925, .240, 3.72, 3.62), bottom=2.31, traps=.16, e=2.3, droop=.035):
    d = smax(tube(P, prof, e), P[:, 2] - 4.02, .06)
    x0, x1, r, z0, z1 = sh
    A = np.abs(P[:, 0])
    Q = P.copy(); Q[:, 0] = A; Q[:, 2] -= droop * np.clip(P[:, 0], -1, 1)      # one shoulder hangs lower
    d = smin(d, capsule(Q, (x0, -.06, z0), (x1, -.02, z1), r, r * .95), .12)
    if traps:
        d = smin(d, capsule(Q, (.10, -.09, 3.98), (.60, -.09, 3.76), traps * .8, traps), .1)
    return smax(d, bottom - P[:, 2], .10)


def ribs(P, amp=.016):
    """Rib ridges to add to a distance."""
    z = P[:, 2] + .34 * np.abs(P[:, 0]) - .12 * P[:, 1]
    return amp * np.sin(z * 44) * step(2.75, 2.95, P[:, 2]) * step(3.70, 3.55, P[:, 2]) * step(.03, .12, np.abs(P[:, 0]))


def neck(P, top=(0, .05, 4.16), r=.175):
    d = capsule(P, (0, -.05, 3.80), top, r * 1.1, r)
    for sx in (-1, 1):
        d = smin(d, capsule(P, (sx * .06, .13, 3.80), (sx * .15, .03, 4.14), .035, .04), .03)
    return smin(d, sphere(P, (0, .20, 4.02), .045), .04)


# ================================================================ LEGS
def thigh(Q, r0=.43, r1=.35, flat=.96):
    d = capsule(Q, HIP, KNEE, r0, r1)
    d = smin(d, sphere(Q, (.47, .03, 1.62), r0 * .93), .08)
    return smax(d, Q[:, 2] - 2.27, .10)


def shin(Q, r0=.345, r1=.36, hem=.42):
    """Trouser lower leg; cut it with ragged()."""
    prof = [(.2, .50, -.01, r1 * 1.04, r1 * 1.05), (.45, .50, -.02, r1, r1 * 1.02), (.75, .50, -.035, r1 * .92, r1 * .96), (1.0, .50, -.01, r0 * .96, r0 * .98), (1.2, .50, 0, r0, r0)]
    d = tube(Q, prof, 2.1)
    d = np.where(Q[:, 2] > 1.2, sphere(Q, KNEE, r0), d)
    return d


def ankle_skin(Q):
    d = capsule(Q, (.50, -.03, 1.15), (.50, -.03, .30), .17, .115)
    d = smin(d, ellipsoid(Q, (.50, -.11, .80), (.15, .16, .26)), .06)
    return smin(d, capsule(Q, (.40, -.01, .29), (.60, -.01, .29), .055), .04)


def boot_shaft(Q, top=.62, r=.215):
    d = capsule(Q, (.50, -.02, top + .1), (.50, .0, .30), r * 1.04, r)
    return smax(d, Q[:, 2] - top, .03)


def foot_q(Q, yaw=8):
    """Foot-local coordinates: ankle at origin, toes turned out."""
    return local(Q, (.50, 0, 0), rot(0, 0, -yaw))


def boot(Q, yaw=8, L=1.0, W=1.49, H=.90):
    q = foot_q(Q, yaw)
    up = ellipsoid(q, (0, -.10, .20), (.235 * W, .27, .185 * H))
    up = smin(up, ellipsoid(q, (0, .30 * L, .165), (.245 * W, .33 * L, .165 * H)), .10)
    up = smin(up, sphere(q, (0, 0, .225), .145), .05)
    return smax(up, .05 - q[:, 2], .02)


def sole(Q, yaw=8, L=1.0, W=1.49, t=.085):
    q = foot_q(Q, yaw)
    x, y = q[:, 0], q[:, 1]
    w = smooth_interp(y, [-.36, -.1, .1, .35 * L, .62 * L], [.20 * W, .225 * W, .205 * W, .265 * W, .20 * W])
    outline = np.maximum(np.abs(x) - w, np.abs(y - (.62 * L - .36) / 2) - (.62 * L + .36) / 2)
    outline = smax(outline, length(np.stack([x / (.27 * W) * .45, (y - .14 * L) / (.52 * L) * .45], 1)) - .47, .05)
    return smax(outline, np.abs(q[:, 2] - t / 2) - t / 2, .018)


def bare_foot(Q, yaw=10):
    q = foot_q(Q, yaw) / v(1.27, 1, 1)
    d = ellipsoid(q, (0, -.12, .13), (.18, .20, .13))
    d = smin(d, chain(q, [(0, .0, .22), (.01, .2, .15), (.01, .36, .09)], [.13, .15, .10]), .08)
    d = smin(d, ellipsoid(q, (.0, .28, .085), (.28, .17, .08)), .06)
    for i, (x, y, r) in enumerate([(-.245, .47, .085), (-.100, .50, .066), (.022, .475, .062), (.135, .435, .058), (.238, .38, .055)]):
        d = smin(d, chain(q, [(x * .85, .32, .08), (x, y - .03, .090), (x, y + .03, r * .85)], [r * .85, r, r * .85], .01), .015)
    return smax(d, .003 - q[:, 2], .01)


def toe_nails(Q, yaw=10):
    q = foot_q(Q, yaw) / v(1.27, 1, 1)
    return np.min([ellipsoid(q, (x, y + .055, r + .028), (r * .6, .05, .03), rot(-28, 0, 0)) for x, y, r in
                   [(-.245, .47, .085), (-.100, .50, .066), (.022, .475, .062), (.135, .435, .058), (.238, .38, .055)]], 0)
