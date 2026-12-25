"""Gatefold: a painted parade panorama folded like a map, that creeps along on its own folds."""
from kit import *
from foldout import *


def make_rig():
    g = Rig("multi", 10.6); g.size = dict(height=10.6, body=4.5, reach=4.0, hips=1.3, knee=2.0, thin=1.0); X = dict(x=(-200, 200), y=(-6, 6), z=(-6, 6)); at = lambda q, x=0: (0, q[0], q[1])
    g.add("Root", None, at(V1), "Board3", dict(x=(-180, 180), y=(-60, 60), z=(-60, 60)), r=.35)
    g.add("Board2", "Root", at(V1), limits=X, r=.35); g.add("Board1", "Board2", at(P1), limits=X, r=.35); g.add("UpperJaw", "Board1", at(N), limits=X, r=.35); g.add("LowerJaw", "Board1", at(N), limits=X, r=.35)
    g.add("Board4", "Root", at(P2), limits=X, r=.35); g.add("Board5", "Board4", at(V2), limits=X, r=.35); g.add("Board6", "Board5", at(P3), limits=X, r=.35)
    return g


def hold(rig, n, T=2.0, **m): return bake(rig, n, T, [0, T / 2, T], lambda t: {}, loop=n == "walk", guard="trunk", **m)[0]


def make():
    rig = make_rig(); st = style("ink")
    cr = Creature("Gatefold", rig, st, asym="x", clips=dict(walk=lambda r: hold(r, "walk"), slam=lambda r: hold(r, "slam", windUpEnds=.8, hitTime=1.0), sweep=None, stagger=lambda r: hold(r, "stagger"), death=lambda r: hold(r, "death")), hero=dict(clip="slam", t=0.0, yaw=-38, pitch=8))
    sc = lambda s: (lambda q: q)
    cr.add("Board1", B1.card(HORSE, -T, .16).mesh(), "trim"); cr.add("Board1", B1.card(MANE, -T + .03, -.03).mesh(), "dark")
    for s in (1, -1):
        m = (lambda q: q) if s > 0 else mirror; cr.add("Board1", B1.card(m(EAR), .10, .30).mesh(), "trim")
        k = [(s * (2.28 + x * .72), a) for x, a in BLINKER]; cr.add("Board1", B1.card(k if s > 0 else k[::-1], .14, .30).mesh(), "plate")
    cr.add("Board1", B1.card(PLUME, .28, .46).mesh(), "plate")
    o, h = SLIDE1; cr.add("Board1", B1.card(o, -.34, -.08, h).mesh(), "trim")
    jaw = lambda deg, pts, c0, c1: jaw_board(deg).card(pts, c0, c1).mesh()
    cr.add("UpperJaw", jaw(UP, SNOUT, -.02, .26), "trim"); cr.add("LowerJaw", jaw(DOWN, CHIN, -.40, -.08), "plate")
    cr.add("UpperJaw", teeth(UP, SNOUT, -1, .95), "bone"); cr.add("LowerJaw", teeth(DOWN, CHIN, 1, .85), "bone")
    cr.add("Board2", B2.card(SCREEN2, -T, 0).mesh(), "plate"); [cr.add("Board2", B2.card(o, -.02, .18, h).mesh(), "trim") for o, h in BONES]
    cr.add("Board3", B3.card(SCREEN3, -T, 0, [STAR3]).mesh(), "trim"); cr.add("Weak_Drum", B3.card(circle(DRUM[:2], DRUM[2], 20), -.02, .30).mesh(), "glow", on="Board3")
    cr.add("Board4", B4.card(SCREEN4, -T, 0).mesh(), "dark"); cr.add("Board4", B4.card(TRUNK, -.02, .22).mesh(), "trim"); [cr.add("Board4", B4.card(q, .0, .16).mesh(), "bone") for q in (TUSK, mirror(TUSK))]
    cr.add("Board5", B5.card(SCREEN5, -T, 0, [GAP5, circle(BELL[:2], .85, 10)]).mesh(), "trim"); cr.add("Board5", B5.card(circle(BELL[:2], BELL[2] + .05, 20), -.02, .24, [circle(BELL[:2], 2.2, 16)]).mesh(), "plate")
    cr.add("Board6", B6.card(SCREEN6, -T, 0, spokes(1) + spokes(-1)).mesh(), "dark")
    return cr


UP, DOWN = 36.0, -7.0


def jaw_board(deg):
    """Half of the torn end, bent forward at the hinge until it points `deg` degrees above the floor.  Its a axis runs back towards the hinge, as if it went on straight from board 1."""
    b = Board(N, (N[0] - math.cos(math.radians(deg)), N[1] - math.sin(math.radians(deg))), True, (XN, XN), (0, 0)); return b


def teeth(deg, outline, way, size):
    b = jaw_board(deg); P = [q for q in outline]; out = None; r = np.random.default_rng(3 if way < 0 else 8); run = [A_(*q) for q in P if q[1] < -.9]; seg = [np.hypot(*(b_ - a_)) for a_, b_ in zip(run, run[1:])]; S = np.r_[0, np.cumsum(seg)]; n = 9 if way < 0 else 8
    for i in range(n):
        s0, s1 = S[-1] * (i + .04) / n, S[-1] * (i + .96) / n; at = lambda s: A_(*[np.interp(s, S, [q[j] for q in run]) for j in (0, 1)]); p, q = at(s0), at(s1); m = (p + q) / 2; h = size * r.uniform(.62, 1.15) * (1.25 if i in (2, n - 3) else 1); inn = (A_(0, -1.6) - m); inn /= np.hypot(*inn); c0 = -.0 if way < 0 else -.10
        f = lambda v_, c: b.at(v_[0], v_[1], c); w = inn * .16; tip = m + inn * h * .25; ring = [f(p, c0), f(q, c0), f(q + w, c0), f(p + w, c0)]; out = (Mesh([*ring, f(tip, c0 + way * h)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 2, 1), (0, 3, 2)])) + out if out is not None else Mesh([*ring, f(tip, c0 + way * h)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 2, 1), (0, 3, 2)])
    return out
