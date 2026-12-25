"""Measurements of The Mooring Party: three men back to back, each in a frame of his own, and the arms that hold their tools.
Every man has a body frame: origin at his waist, x to his right, y ahead of him, z up his spine.  wb() takes a point from there to the world (Blender axes, studs)."""
from kit import *
import mesh as M
from rig import b2r, r2b, euler, to_euler, axis_rot, mat, about, add_leg

PI = math.pi
A = lambda *q: np.array(q, float)
nrm = lambda q: np.asarray(q, float) / np.linalg.norm(q)
MEN = ("Post", "Ring", "Hook")                                                             # by what they carry
AZ = dict(Post=0.0, Ring=119.0, Hook=-121.0)                                               # which way each one faces: degrees from the front, + towards the bundle's right
LEAN = dict(Post=12.0, Ring=29.0, Hook=31.0)
WAIST = dict(Post=A(0, .78, 5.72), Ring=A(0, .74, 5.62), Hook=A(0, .70, 5.66))
TURN = {k: rot(0, 0, -AZ[k]).astype(float) for k in MEN}
BODY = {k: TURN[k] @ rot(-LEAN[k], 0, 0).astype(float) for k in MEN}


def wg(k, *q): return TURN[k] @ A(*q)                                                       # from a man's ground frame (x right, y ahead, z up, origin in the middle of the bundle)
def wb(k, *q): return TURN[k] @ WAIST[k] + BODY[k] @ A(*q)
def db(k, *q): return BODY[k] @ A(*q)
def lb(k, P): return (P - (TURN[k] @ WAIST[k]).astype(F)) @ BODY[k].astype(F)               # world -> body frame, many points
def lg(k, P): return P @ TURN[k].astype(F)


# ---- legs: hip, knee, ankle in the ground frame, for the right leg; the left one is mirrored
HIP = dict(Post=A(.62, .74, 4.86), Ring=A(.66, .72, 4.80), Hook=A(.52, .70, 4.84))
KNEE = dict(Post=A(1.12, 1.98, 2.92), Ring=A(1.10, 1.96, 2.78), Hook=A(.96, 2.06, 2.94))
ANK = dict(Post=A(1.40, 2.42, .80), Ring=A(1.28, 2.36, .78), Hook=A(1.14, 2.56, .78))
TOE = dict(Post=1.18, Ring=1.02, Hook=1.30)

# ---- arms in the body frame: shoulder and elbow for the right side (x is mirrored for the left)
SH = dict(Post=A(1.60, .10, 3.62), Ring=A(1.16, .16, 2.86), Hook=A(.92, .08, 3.20))
EL = {("Post", 1): A(2.12, .02, 2.02), ("Post", -1): A(-2.14, .14, 1.94), ("Ring", 1): A(1.70, .92, 1.98), ("Ring", -1): A(-1.70, .92, 1.98), ("Hook", 1): A(1.36, -.42, 1.62), ("Hook", -1): A(-1.60, .30, 1.78)}
HEADJ = dict(Post=A(0, .80, 4.42), Ring=A(0, .58, 3.16), Hook=A(0, .34, 3.86)); HU = dict(Post=.76, Ring=.68, Hook=1.0); TILT = dict(Post=5.0, Ring=22.0, Hook=22.0)

# ---- tools in the body frame
PC, PA = A(.04, 2.24, 2.07), nrm((-math.sin(math.radians(24)), -.06, math.cos(math.radians(24)))); PL, PR = 6.1, .43      # the mooring post: middle, direction, length, radius
RC, RR, Rr = A(0, 2.80, 1.10), 1.34, .155                                                    # the iron ring: middle, radius, thickness
HA = nrm(BODY["Hook"].T @ A(-.17, .03, 1)); HG = A(1.80, 1.30, 2.46); HD, HL, HR_ = 3.75, 8.3, .115      # the boathook: direction, right-hand grip, pole above the grip, whole length, radius
GRIP = {("Post", 1): (PC - PA * .95, PA, nrm((.35, -1, .10)), PR), ("Post", -1): (PC + PA * 1.36, PA, nrm((-.30, -1, -.10)), PR),
        ("Ring", 1): (RC + A(math.sin(math.radians(43)), 0, math.cos(math.radians(43))) * RR, A(math.cos(math.radians(43)), 0, -math.sin(math.radians(43))), nrm((.10, -.86, .50)), Rr),
        ("Ring", -1): (RC + A(-math.sin(math.radians(43)), 0, math.cos(math.radians(43))) * RR, A(-math.cos(math.radians(43)), 0, -math.sin(math.radians(43))), nrm((-.10, -.86, .50)), Rr),
        ("Hook", 1): (HG, HA, nrm((-.42, -1, -.12)), HR_)}
HS = dict(Post=1.22, Ring=.86, Hook=.94)                                                    # size of the hands


def grip(k, s):
    """Grip point, direction of the shaft, direction from the shaft to the palm (at right angles to it), radius of the shaft."""
    g, a, p, r = GRIP[(k, s)]; p = nrm(p - a * (p @ a)); return g, a, p, r


def wrist(k, s):
    if (k, s) == ("Hook", -1): return A(-1.86, 1.72, 1.20)                                    # his free arm hangs and reaches
    g, a, p, r = grip(k, s); return g + p * (r + .40 * HS[k])


def side(s): return "R" if s > 0 else "L"


def build_rig():
    r = Rig("multi", 11.5); r.size = dict(H=11.5, reach=2.4, body=5.3, head=.8); wide = dict(x=(-200, 200), y=(-200, 200), z=(-200, 200))
    r.add("Root", None, (0, 0, 5.30), "Bundle", dict(x=(-60, 60), y=(-400, 400), z=(-60, 60)), r=.6)
    for k in MEN:
        r.add(k + "Torso", "Root", wb(k, 0, 0, 0), limits=dict(x=(-120, 120), y=(-120, 120), z=(-120, 120)), r=.55)
        r.add(k + "Head", k + "Torso", wb(k, *HEADJ[k]), limits=dict(x=(-70, 70), y=(-70, 70), z=(-60, 60)), r=.4 * HU[k] / .76); r.heads.append(dict(neck=None, head=k + "Head", jaw=None, lag=0.0, side=1))
        for s in (1, -1):
            q = side(s); m = A(s, 1, 1); t = dict(Post=.42, Ring=.32, Hook=.24)[k]
            r.add(k + "UpperArm" + q, k + "Torso", wb(k, *(SH[k] * m)), limits=wide, r=t); r.add(k + "LowerArm" + q, k + "UpperArm" + q, wb(k, *EL[(k, s)]), limits=wide, r=t * .9); r.add(k + "Hand" + q, k + "LowerArm" + q, wb(k, *wrist(k, s)), limits=wide, r=t * .75)
    order = [("Post", 1, .0), ("Ring", -1, .5), ("Ring", 1, .08), ("Hook", -1, .58), ("Hook", 1, .06), ("Post", -1, .54)]      # round the bundle, every second foot together
    for k, s, ph in order:
        m = A(s, 1, 1); add_leg(r, k + side(s), "Root", wg(k, *(HIP[k] * m)), wg(k, *(KNEE[k] * m)), wg(k, *(ANK[k] * m)), (.46, .38, .32), TOE[k], "Boot", "Thigh", "Shin", ph, limits=(wide, wide, wide), hinge=wg(k, 1, 0, 0)); r.legs[-1]["man"], r.legs[-1]["s"] = k, s
    for n, s in (("BightR", 1), ("BightL", -1)): r.add(n, "Root", KNOT + A(s * .98, -.12, 0), limits=dict(x=(-60, 60), y=(-120, 120), z=(-60, 60)), r=.18)
    for n, pts in TAILS.items():
        for i, p in enumerate(pts[:-1]): r.add("%s%d" % (n, i + 1), "%s%d" % (n, i) if i else "Root", p, limits=dict(x=(-80, 80), y=(-40, 40), z=(-80, 80)), r=.18, dangle=dict(stiff=.9, damp=.55, hang=.9, max=48))
    return r


KNOT = A(0, -2.12, 5.46)
TAILS = dict(TailA=[KNOT + A(.36, .06, -.86), KNOT + A(.62, -.16, -2.00), KNOT + A(.70, -.26, -2.95)], TailB=[KNOT + A(-.34, -.02, -.86), KNOT + A(-.60, -.30, -2.05), KNOT + A(-.52, -.52, -3.75)])


# ---------------------------------------------------------------- arms that hold on
def _fr(u, n): x = nrm(u); z = nrm(n - x * (x @ n)); return np.stack([x, np.cross(z, x), z], 1)


def reach(rig, ch, k, s, D, swivel=0.0):
    """Turns shoulder, elbow and wrist so that the hand is moved by D (4x4, in the space of the man's own torso, Roblox axes).  swivel: degrees the elbow is lifted outwards.  -> studs it falls short
    (An arm of its own instead of the kit's leg solver, because that one cannot reach across a chest.)"""
    q = side(s); N = [k + "UpperArm" + q, k + "LowerArm" + q, k + "Hand" + q]; O, E, W = (np.array(rig.j[n]["pos"], float) for n in N); T = (D @ np.append(W, 1))[:3]; d0, d = W - O, T - O; l1, l2 = np.linalg.norm(E - O), np.linalg.norm(W - E); L = np.linalg.norm(d); L1 = float(np.clip(L, abs(l1 - l2) + .12, .992 * (l1 + l2))); u = d / L
    pole = nrm((E - O) - d0 * ((E - O) @ d0) / (d0 @ d0)); pole = axis_rot(u, -swivel * s) @ about_axis(d0, d) @ pole; a = (l1 * l1 - l2 * l2 + L1 * L1) / (2 * L1); h = math.sqrt(max(l1 * l1 - a * a, 1e-9)); E1, W1 = O + u * a + pole * h, O + u * L1
    n0, n1 = np.cross(E - O, W - E), np.cross(E1 - O, W1 - E1); R1 = _fr(E1 - O, n1) @ _fr(E - O, n0).T; R2 = _fr(W1 - E1, n1) @ _fr(W - E, n0).T; ch[N[0]], ch[N[1]], ch[N[2]] = to_euler(R1), to_euler(R1.T @ R2), to_euler(R2.T @ D[:3, :3]); return abs(L - L1)


def tool(rig, ch, k, move=(0, 0, 0), turn=(0, 0, 0), about_=None, swivel=(0, 0)):
    """Moves a man's tool, and both hands with it, in his body frame: turn = degrees about his x, y and z axis round the point about_ (default: the middle of the tool), then move in studs."""
    c = {"Post": PC, "Ring": RC, "Hook": HG}[k] if about_ is None else A(*about_); B = BODY[k]; R = B @ rot(*turn).astype(float) @ B.T; R = b2rm(R); c = b2r(wb(k, *c)); D = mat(np.eye(3), b2r(B @ A(*move))) @ about(R, c); miss = reach(rig, ch, k, 1, D, swivel[0])
    if k != "Hook": miss = max(miss, reach(rig, ch, k, -1, D, swivel[1]))
    return miss


C3 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
def b2rm(R): return C3 @ R @ C3.T


def bend(k, fwd=0.0, side_=0.0, twist=0.0):
    """Angles for a man's waist or neck: fwd = degrees he bows, side_ = leans to his right, twist = turns to his left."""
    T = TURN[k]; return to_euler(b2rm(T @ rot(0, side_, 0).astype(float) @ rot(-fwd, 0, 0).astype(float) @ rot(0, 0, twist).astype(float) @ T.T))


def about_axis(a, b):
    """Smallest turn that brings direction a to direction b (3x3)."""
    a, b = nrm(a), nrm(b); c = float(a @ b); w = np.cross(a, b); K = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); return np.eye(3) + K + K @ K / max(1 + c, 1e-6)


REST = dict(Post=(PC, PA), Ring=(RC, A(0, 1, 0)), Hook=(HG, HA))                              # middle and direction of every tool, body frame


def place(rig, ch, k, c, a, root=None, swivel=(0, 0), twist=0.0):
    """Puts a man's tool, and the hands on it, where it should be: c = its middle (for the boathook: his grip) and a = its direction (for the ring: the way it faces), both in his ground frame.  Set his torso in ch first.
    root = (position, rotation) of the bundle, if c and a are meant for a man who stands on the ground and not on a bundle that tilts and sinks."""
    c0, a0 = wb(k, *REST[k][0]), db(k, *REST[k][1]); T = TURN[k]; c1, a1 = T @ A(*c), T @ nrm(a); R = about_axis(a0, a1); R = axis_turn(a1, twist) @ R; G = mat(np.eye(3), b2r(c1)) @ mat(b2rm(R), (0, 0, 0)) @ mat(np.eye(3), -b2r(c0))
    if root is not None: G = np.linalg.inv(mat(np.eye(3), root[0]) @ about(euler(np.asarray(root[1], float)), rig.j["Root"]["pos"])) @ G
    D = np.linalg.inv(about(euler(np.asarray(ch.get(k + "Torso", (0, 0, 0)), float)), rig.j[k + "Torso"]["pos"])) @ G; miss = reach(rig, ch, k, 1, D, swivel[0])
    if k != "Hook": miss = max(miss, reach(rig, ch, k, -1, D, swivel[1]))
    MISS[k] = max(MISS.get(k, 0), miss); return miss


MISS = {}


def axis_turn(a, deg):
    a = nrm(a); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
