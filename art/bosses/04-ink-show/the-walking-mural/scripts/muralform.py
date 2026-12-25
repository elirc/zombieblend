"""The Walking Mural: skeleton and sculpted forms (Blender axes, studs).  Write limbs for the RIGHT side."""
from kit import *
from paperform import *

SHO, ELB, WRI = A(2.55, 2.35, 8.15), A(3.30, 1.25, 4.85), A(2.98, 2.85, 1.12)                # arm
HIP, KNE, ANK = A(1.45, -3.65, 7.55), A(2.45, -2.05, 4.40), A(2.20, -4.85, 1.30)              # leg
KNU = A(3.00, 4.20, .62)                                                                      # line of the knuckles
BATTEN = A(0, -4.50, 8.86)                                                                    # the slat across the rump that the poster hangs from
HS = 1.22                                                                                     # size of the head
HEAD = A(0, 5.15, 6.20); JAW = HEAD + A(0, .30, -.72) * HS


def skeleton():
    g = Rig("quad", 9.6); g.size = dict(shoulder=9.6, length=1.0, width=1.0, leg=.8, hip=1.0, belly=5.6, bulk=1.0, chest_y=1.4, hip_y=-3.4, head=1.35, paw=1.0, stance="man")
    wide = dict(x=(-178, 178), y=(-90, 90), z=(-178, 178)); hinge = dict(x=(-150, 150), y=(-12, 12), z=(-12, 12)); foot = dict(x=(-178, 178), y=(-90, 90), z=(-178, 178))
    g.add("Root", None, (0, .8, 8.0), "Chest", dict(x=(-70, 70), y=(-180, 180), z=(-95, 95)), r=1.5)
    g.add("Spine", "Root", (0, -1.25, 7.9), "Hips", dict(x=(-35, 35), y=(-25, 25), z=(-22, 22)), r=1.5)
    add_head(g, "Root", (0, 3.45, 7.85), HEAD, JAW, r=(1.0, .80, .40)); g.limit("Neck", x=(-60, 65), y=(-60, 60), z=(-35, 35)); g.limit("Head", x=(-60, 60), y=(-60, 60), z=(-45, 45)); g.limit("Jaw", x=(-50, 12), y=(-8, 8), z=(-8, 8))
    g.add("Flap", "Spine", BATTEN, limits=dict(x=(-88, 12), y=(-12, 12), z=(-25, 25)), r=.40, dangle=dict(stiff=1.1, damp=.55, hang=.85, max=60))      # rear end of the poster: hangs over the rump to the middle of the thighs
    for s, n in ((-1, "Left"), (1, "Right")):
        m = A(s, 1, 1); ph = 0.0 if s < 0 else .5
        add_leg(g, n + "Front", "Root", SHO * m, ELB * m, WRI * m, (.95, .62, .42), toe=1.45, foot="Hand", up="Arm", low="Forearm", phase=(ph + .15) % 1, limits=(wide, hinge, foot), hinge=(1, 0, 0))
        g.add(n + "FrontFingers", n + "FrontHand", KNU * m, limits=dict(x=(-80, 80), y=(-15, 15), z=(-15, 15)), r=.26)
        add_leg(g, n + "Hind", "Spine", HIP * m, KNE * m, ANK * m, (.95, .72, .45), toe=1.55, foot="Boot", up="Thigh", low="Shin", phase=ph, limits=(wide, hinge, foot), hinge=(1, 0, 0))
    return g


_DIR = {}
def _dirs(n, seed):
    if (n, seed) not in _DIR:
        r = np.random.default_rng(seed); N = r.normal(size=(n * 8, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); keep = [N[0]]
        while len(keep) < n: keep.append(N[np.argmin((N @ np.array(keep).T).max(1))])
        _DIR[n, seed] = np.array(keep, F), r.uniform(.86, .97, n)
    return _DIR[n, seed]


def cut(P, c, r, R=None, n=16, seed=0, k=.02):
    """An ellipsoid pared down to n flat faces, like a block shaped with a broad chisel."""
    q = local(P, c, R); r = np.asarray(r, F); N, h = _dirs(n, seed); d = None
    for m, s in zip(N, h): e = q @ m - float(np.linalg.norm(m * r)) * float(s); d = e if d is None else smax(d, e, k)
    return smax(d, ellipsoid(q, (0, 0, 0), r * 1.02), k)


# ================================================================ torso
def chest(P):
    q = sym(P); d = ellipsoid(q, (0, 1.25, 7.85), (2.15, 2.7, 1.95))
    d = smin(d, capsule(q, (0, .6, 7.75), (0, -1.35, 7.85), 1.75, 1.42), .25)                 # belly and waist
    d = smin(d, cut(q, (1.85, .75, 8.0), (1.15, 2.15, 1.60), rot(0, 14, -9), 16, 3), .06)     # lats
    d = smin(d, cut(q, (1.28, 1.85, 9.30), (1.42, 1.95, 1.12), rot(6, 16, 10), 15, 4), .06)   # shoulder blades: the top of the hump
    d = smin(d, chain(q, [(1.75, 2.45, 9.0), (.95, 3.3, 8.75), (.45, 3.95, 7.95)], [.95, 1.0, .95], .1), .10)    # trapezius
    d = smin(d, cut(q, (1.12, 2.75, 6.55), (1.32, 1.15, .95), rot(-28, 0, 8), 14, 6), .05)    # pecs
    for i in range(3): d = smin(d, cut(q, (.55, .95 - .88 * i, 6.10 + .10 * i), (.56, .47, .38), None, 12, 9 + i), .04)     # belly muscles
    return sub(d, capsule(q, (0, -1.2, 9.75), (0, 3.2, 10.6), .14, .20), .10)                 # the groove of the spine


def barrel(P, c, r, n=3.0):
    """A cushion shape: an ellipsoid with fuller corners, no seams or creases."""
    q = np.abs(P - v(*c)) / F(r); m = (q ** n).sum(1) ** (1 / n); return (m - 1) * float(min(r)) * .92


def hips(P):
    """One smooth, closed barrel from the belt to the blunt back end.  Nothing on it is modelled in two halves."""
    d = capsule(P, (0, -1.25, 7.9), (0, -2.6, 7.88), 1.40, 1.45); return smin(d, barrel(P, (0, -3.0, 7.86), (2.12, 1.78, 1.52)), .22)


# ================================================================ limbs
def arm(P):
    d = cut(P, SHO + A(.14, -.02, .12), (1.45, 1.45, 1.58), rot(0, -12, 0), 17, 11); L = ELB - SHO; M = frame(L)
    d = smin(d, capsule(P, SHO + L * .1, ELB, 1.0, .70), .12)
    d = smin(d, cut(P, SHO + L * .54 + A(-.02, .50, 0), (.84, .76, 1.35), M, 13, 12), .05)                 # biceps
    return smin(d, cut(P, SHO + L * .52 + A(.12, -.55, .0), (.92, .82, 1.45), M, 13, 13), .05)             # triceps


def forearm(P):
    L = WRI - ELB; M = frame(L); d = capsule(P, ELB, WRI, .74, .54)
    d = smin(d, cut(P, ELB + L * .34 + A(.26, .24, 0), (.98, .98, 1.60), M, 14, 15), .05)
    return smin(d, cut(P, ELB + L * .36 + A(-.24, -.20, 0), (.90, .92, 1.50), M, 14, 16), .05)


def palm(P):
    """Back of the hand: high at the wrist, four knuckles in front.  Behind them it narrows to a rounded heel that stands on two pads, the outer edge of the hand and the ball of the thumb."""
    d = cut(P, (3.02, 3.62, .56), (1.16, .98, .62), rot(-9, 0, 0), 15, 21); d = smin(d, box(P, (3.0, 3.95, .52), (.98, .42, .46), .26), .16)
    d = smin(d, cut(P, WRI + A(0, .12, -.05), (.76, .84, .95), None, 14, 18), .22)
    d = smin(d, ellipsoid(P, (3.44, 3.02, .47), (.52, .98, .52), rot(0, 0, 14)), .26)                       # outer edge of the hand
    d = smin(d, ellipsoid(P, (2.90, 2.56, .50), (.66, .58, .55)), .34)                                     # the heel, round to the back
    for x, *_ in FING: d = smin(d, cut(P, KNU + A(x * .98, -.10 - .10 * abs(x), .16), (.31, .36, .30), None, 11, 31), .08)
    return smin(d, ellipsoid(P, (2.24, 3.02, .47), (.50, .88, .52), rot(0, 0, -24)), .30)                 # ball of the thumb


FING = [(-.84, 1.12, 17, .30), (-.29, 1.50, 5, .33), (.29, 1.44, -5, .32), (.82, 1.06, -18, .28)]        # x from the middle, length, splay, half width


def fingers():
    """Arched fingers that grip the floor with their tips."""
    m = None
    for x, L, a, w in FING:
        R = rot(0, 0, a); o = A(KNU[0] + x, KNU[1], 0); sec = lambda y, z, hw, hh: [o + R @ A(sx * hw * k, y, z + sz * hh) for sx, sz, k in ((-1, -.55, .8), (1, -.55, .8), (1, .35, 1), (.62, 1, 1), (-.62, 1, 1), (-1, .35, 1))]
        f = mesh.loft([sec(-.30, .60, w * .88, .27), sec(.05, .70, w * 1.06, .33), sec(L * .40, .74, w * .90, .28), sec(L * .52, .72, w * 1.06, .32), sec(L * .84, .38, w * .92, .27), sec(L * 1.02, .20, w * .84, .20), sec(L * 1.12, .10, w * .50, .10)])
        f.V[:, 2] = np.maximum(f.V[:, 2], 0); m = f if m is None else m + f
    return m


def thumb():
    P = [A(2.28, 3.0, .62), A(1.82, 3.62, .66), A(1.52, 4.22, .50), A(1.50, 4.78, .22)]; m = mesh.sweep(P, [.46, .42, .37, .20], 6, ref=(0, 0, 1)); m.V[:, 2] = np.maximum(m.V[:, 2], 0); return m


def thigh(P):
    L = KNE - HIP; d = ellipsoid(P, HIP + A(.15, .18, -.12), (1.22, 1.08, 1.36)); d = smin(d, capsule(P, HIP + A(0, .22, 0), KNE, 1.02, .84), .15)
    d = smin(d, ellipsoid(P, HIP + L * .50 + A(.18, .38, .28), (.98, .85, 1.65), frame(L)), .08)
    return smin(d, ellipsoid(P, HIP + L * .50 + A(.0, -.42, -.35), (.85, .70, 1.30), frame(L)), .10)


def shin(P):
    L = ANK - KNE; d = capsule(P, KNE, ANK, .82, .52); d = smin(d, ellipsoid(P, KNE + A(.02, .20, .02), (.80, .78, .86)), .10)
    d = smin(d, ellipsoid(P, KNE + L * .36 + A(.10, -.42, -.22), (.86, .78, 1.45), frame(L)), .08); return d


def boot(P):
    x = ANK[0]; d = chain(P, [ANK + A(0, .02, .55), ANK, (x + .02, -4.75, .85)], [.62, .60, .66], .1)
    d = smin(d, ellipsoid(P, (x + .04, -3.75, .62), (.78, 1.05, .62)), .15); d = smin(d, ellipsoid(P, (x + .06, -3.10, .52), (.80, .72, .50)), .12)
    d = smin(d, box(P, (x + .02, -4.98, .46), (.56, .50, .46), .12), .10); return d


# ================================================================ head
def skull(P):
    """Only the bare face and dome; hair, brows, whiskers and moustache are cut paper on top.  Local axes: y out of the face, z up."""
    p = (P - v(*HEAD)) / F(HS); q = sym(p); d = ellipsoid(p, (0, .55, .35), (1.10, 1.28, 1.22)); d = smin(d, box(p, (0, .85, -.10), (.95, .85, .62), .35), .20)
    d = smin(d, ellipsoid(q, (.66, 1.42, -.12), (.46, .50, .36)), .10)                        # cheekbones
    d = smin(d, box(q, (.42, 1.78, .52), (.52, .30, .20), .10, rot(-10, 16, -14)), .08)       # brow
    d = sub(d, ellipsoid(q, (.46, 2.04, .20), (.34, .34, .20), rot(0, 12, 0)), .06)           # eye pits
    nose = mesh.loft([[(-.15, 1.95, .48), (.15, 1.95, .48), (.17, 1.55, .5), (-.17, 1.55, .5)], [(-.20, 2.42, .10), (.20, 2.42, .10), (.26, 1.7, .10), (-.26, 1.7, .10)], [(-.30, 2.50, -.20), (.30, 2.50, -.20), (.40, 1.7, -.20), (-.40, 1.7, -.20)], [(-.24, 2.30, -.36), (.24, 2.30, -.36), (.34, 1.7, -.36), (-.34, 1.7, -.36)]])
    d = smin(d, nose(p), .05); d = smin(d, box(p, (0, 1.45, -.50), (.70, .62, .24), .14), .10)          # upper lip
    d = smax(d, -.62 - p[:, 2], .04); d = sub(d, box(p, (0, 1.25, -.62), (.52, .62, .20), .08), .04)    # flat palate, hollow behind the teeth
    for s in (1,): d = smin(d, ellipsoid(q, (1.12, .35, .10), (.20, .36, .46), rot(0, 0, -20)), .04)    # ears
    return d * F(HS)


def chin(P):
    p = (P - v(*HEAD)) / F(HS); q = sym(p); t = np.clip((p[:, 1] - .2) / 1.7, 0, 1)
    d = box(p, (0, 1.02, -1.10), (.86, .98, .36), .24, rot(4, 0, 0)); d = smin(d, ellipsoid(p, (0, 1.98, -1.18), (.60, .42, .44)), .12); d = smin(d, ellipsoid(q, (.78, .30, -.85), (.30, .50, .46)), .14)
    d = smax(d, p[:, 2] + .74, .04); d = sub(d, box(p, (0, 1.20, -.72), (.52, .62, .22), .08), .04); d = sub(d, capsule(p, (0, 2.42, -1.05), (0, 2.42, -1.4), .07), .06); return d * F(HS)


# ================================================================ cut-paper hair, brows, whiskers
def fc(x, y, z): return HEAD + A(x, y, z) * HS                                                 # face space: y out of the face, z up


def whiskers():
    """Side whiskers: black blades of card that sweep back and out from the cheeks.  Right side."""
    P = [((.92, .95, .62), (1.75, -.55, 1.18), .62), ((1.02, 1.05, .28), (2.12, -.62, .52), .74), ((1.04, 1.18, -.08), (2.20, -.45, -.28), .80), ((.98, 1.30, -.42), (1.98, .05, -1.05), .74), ((.84, 1.50, -.62), (1.42, .72, -1.55), .56)]
    return sum((blade(fc(*a), fc(*b), (0, .35, 1), w * HS, .15, .34, (0, .10, 0)) for a, b, w in P), None)


def moustache():
    """One half of the moustache (right): a flat black shape that runs from under the nose into the whiskers and ends in a raised point."""
    pts = [(-.02, -.30), (.34, -.28), (.72, -.40), (1.06, -.30), (1.42, .02), (1.62, .42), (1.60, -.02), (1.38, -.44), (1.10, -.66), (.92, -.62), (.80, -.80), (.62, -.66), (.48, -.80), (.32, -.62), (.14, -.72), (-.02, -.56)]
    m = mesh.plate(pts, .20, ch=.03); V = m.V.copy(); y = 2.30 - .34 * np.clip(V[:, 0], 0, 9) ** 1.35; V = np.stack([V[:, 0] * HS, (V[:, 1] + y) * HS, V[:, 2] * HS], 1) + HEAD; return mesh.Mesh(V, m.T)


def brow():
    pts = [(.06, .34), (.22, .60), (.62, .86), (1.02, .92), (1.22, 1.10), (1.16, .74), (1.24, .62), (.98, .58), (.60, .50), (.30, .30)]
    m = mesh.plate(pts, .20, ch=.03); V = m.V.copy(); y = 2.12 - .26 * np.clip(V[:, 0], 0, 9) ** 1.8; V = np.stack([V[:, 0] * HS, (V[:, 1] + y) * HS, V[:, 2] * HS], 1) + HEAD; return mesh.Mesh(V, m.T)


def forelock():
    """Hair parted in the middle: two flat curls that point down on to the forehead and away again.  Right side."""
    pts = [(.03, 1.40), (.10, 1.12), (.30, 1.00), (.62, 1.06), (.92, 1.28), (1.10, 1.14), (1.22, 1.42), (1.10, 1.72), (.66, 1.78), (.24, 1.70)]
    m = mesh.plate(pts, .20, ch=.03); V = m.V.copy(); y = 1.62 - .30 * V[:, 0] ** 2 - 1.05 * np.clip(V[:, 2] - 1.05, 0, 9); V = np.stack([V[:, 0] * HS, (V[:, 1] + y) * HS, V[:, 2] * HS], 1) + HEAD; return mesh.Mesh(V, m.T)


def teeth(lower=False):
    """Two rows of big square block-printed teeth."""
    m = None; n = 6
    for i in range(n):
        x = (i - (n - 1) / 2) * .235; y = 1.92 - .42 * abs(x) ** 1.6; h = (.24, .28, .26)[i % 3] if not lower else (.22, .19, .24)[i % 3]; z0 = -.62 + .06 if not lower else -.76 - .06
        q = mesh.box(fc(x, y, z0 - h / 2 if not lower else z0 + h / 2), (.215 * HS, .20 * HS, h * HS), .03, taper=1.0); m = q if m is None else m + q
    return m


# ================================================================ the tear in his left side
RIP = A(-2.6, -.15, 7.42); RIPS = [(-1.50, -.72), (-1.22, -.30), (-1.30, -.02), (-.72, .10), (-.52, .52), (-.18, .40), (.10, .92), (.42, .70), (.80, 1.22), (1.28, 1.30), (1.10, .72), (1.16, .38), (.62, .10), (.50, -.36), (.12, -.30), (-.16, -.78), (-.56, -.66), (-.86, -1.05), (-1.12, -.80)]


def rip_hole(P):
    q = P - v(*RIP); return smax(poly2(q[:, [1, 2]], RIPS), q[:, 0] - 1.7, .02)


def body(P): return smin(chest(P), hips(P), .05)


def torn_chest(P): return sub(chest(P), rip_hole(P), .02)


def rip_flaps(rear=False):
    """Paper that was torn outwards: four broad pieces of his skin, folded back round the hole.  The one behind it (rear=True) grows out of the hips, the others out of the chest."""
    X = np.linspace(-3.6, -.6, 300)

    def on(i):
        """The skin straight in from the left at a point of the tear's outline."""
        y, z = RIPS[i] if isinstance(i, int) else i; g = body(np.stack([X, 0 * X + RIP[1] + y, 0 * X + RIP[2] + z], 1).astype(F)); return A(X[int(np.argmax(g < 0))], RIP[1] + y, RIP[2] + z)
    m = None
    F_ = ((3, 6, (0, -.62, .80), .95, 95, 1), (7, 9, (0, .15, 1), .80, 80, 2), (13, 17, (0, .25, -1), 1.15, 80, 3), ((-1.36, -.86), (-1.50, -.16), (0, -1, -.15), .80, 100, 4))
    for i, j, up, L, curl, sd in F_[3:] if rear else F_[:3]:
        q = curl_flap(on(i), on(j), (-1, 0, 0), up, L, curl, sd); m = q if m is None else m + q
    return m


# ================================================================ the headline, and strips that hang off him
def headline(front=True):
    """Upper edge of his poster, still pasted along his back.  It tore in two over the small of the back."""
    ys = (3.15, 2.3, 1.4, .5, -.35, -1.12) if front else (-1.22, -1.95, -2.7, -3.5, -4.35)
    return banner(body, ys, 7.9, -69 if front else -78, 80, 13, .14, .42, 6 if front else 7, .08, .3, (lambda y: .60 * max(y - 2.3, 0) + .10 * (y < -1)) if front else (lambda y: .02 + .55 * max(-3.5 - y, 0)), (1, 1), .26)


def rear_flap():
    """The tail end of his poster: stiff paper that hangs from a slat over the rump and covers it down to the middle of the thighs.  Its sides bend forward round the thighs, its lower edge is torn and the lower left corner is gone."""
    rows = []; tear = (.70, .22, .40, -.12, .16, -.24, .06); side = np.random.default_rng(4)
    for k, (z, y, w) in enumerate(((8.92, -4.66, 2.08), (8.30, -5.02, 2.26), (7.30, -5.26, 2.42), (6.25, -5.38, 2.56), (5.18, -5.48, 2.62))):
        row = []
        for j in range(7):
            x = -1 + j / 3; e = side.uniform(-.10, .06) if abs(x) > .99 and k else 0; row.append(A(x * (w + e), y + (.30, .42, .70, 1.15, 1.35)[k] * abs(x) ** 2.6, z + (tear[j] if k == 4 else 0)))
        rows.append(row)
    return mesh.sheet(rows, .11)


def slat(): return mesh.rod(BATTEN + A(-2.30, 0, -.03), BATTEN + A(2.30, 0, .03), .21, n=6)


def strips():
    """Loose ends of old bills: part, sculpt, start, direction, length, width, hug, curl, seed."""
    arm_, fore, th, sh = arm, forearm, thigh, shin
    return [("RightFrontArm", arm_, (3.9, 2.0, 9.0), (.2, -1, .1), 2.1, .85, .34, 95, 1), ("RightFrontForearm", fore, (3.9, 1.2, 4.2), (.1, -.8, .6), 1.5, .62, .34, 120, 2), ("LeftFrontArm", arm_, (3.8, 1.2, 7.4), (.1, -1, -.3), 1.7, .75, .34, 110, 3), ("LeftFrontForearm", fore, (3.6, 2.1, 3.2), (.2, -1, .3), 1.35, .55, .34, 100, 4),
            ("RightHindThigh", th, (2.8, -2.9, 7.1), (.05, -.25, -1), 1.5, .75, .34, 95, 5), ("LeftHindShin", sh, (2.9, -3.2, 3.4), (.1, -1, .6), 1.5, .65, .34, 100, 6)]
