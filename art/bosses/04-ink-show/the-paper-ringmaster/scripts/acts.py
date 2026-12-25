"""The acts of the Paper Ringmaster.  He struts with the whip dragging behind him.  Attacks: crack (the whip goes round over his head and comes down in one long line), ring (a low sweep right across the front)
and bow (he takes a deep bow and the claws of his left hand come down with it).  Places are in Blender axes, angles as in the kit."""
from kit import *
from paperlib import *
import motion

HINGE = unit(A(.62, .26, 2.38))
FREE = dict(ArmR=0)


def flap(s, deg):
    """Angles that swing one half of the chest open round its slanted hinge."""
    B = C_BR[:3, :3]; return to_euler(B @ np.array(axis_rot(HINGE * [s, 1, 1], -s * deg), float) @ B.T)


class Show:
    def __init__(self, rig, g):
        self.rig = rig; self.R = {s: Reach(rig, s, g["tip"][s], g["palm"][s]) for s in (1, -1)}; self.g = g; self.SH = {s: r2b(rig.j[n + "UpperArm"]["pos"]) for s, n in ((1, "Right"), (-1, "Left"))}

    def pose(self, t, body, R, L, flaps=0, beard=6, darts=0, ride=1.0):
        """body: channels.  R, L: keyframe lists for each hand: w (wrist), e (which way the elbow points), p (where the fingers or the whip handle point), n (palm or thumb side).
        ride: 1 the places move with the chest, 0 they stay put in the world (a number or a key list; one per hand in R["ride"], L["ride"])."""
        q = tracks(t, **body); vec = lambda k: np.asarray(q.get(k, np.zeros(3)), float); W = self.rig.solve({"Waist": vec("Waist")}, (vec("pos"), vec("rot")))["UpperTorso"]
        for s, k in ((1, R), (-1, L)):
            m = k.get("ride", ride); m = float(key(t, m)[0]) if isinstance(m, list) else float(m); v_ = []
            for c in "wepn":
                x = k[c]; x = key(t, x) if isinstance(x, list) else np.asarray(x, float); x = b2r(x); y = (W @ np.append(x, 1))[:3] if c == "w" else W[:3, :3] @ x; v_.append(x * (1 - m) + y * m)
            q.update(self.R[s](W, *v_))
        one = lambda x: float(key(t, x)[0]) if isinstance(x, list) else float(x)
        for s, n in ((1, "Right"), (-1, "Left")): b = one(beard); q[n + "Beard"] = (-.30 * b, -.25 * s * b, s * b); q[n + "Flap"] = flap(s, one(flaps)); d = one(darts[0 if s > 0 else 1]) if isinstance(darts, tuple) else one(darts); q[n + "Shoulder"] = (0, 0, s * d)
        return q


# how he carries the whip between acts: hand low at his side, the handle pointing back
CR = dict(w=A(3.30, .10, 5.55), e=A(.75, -.65, .1), p=A(.22, -.86, -.46), n=A(.2, .4, -.9))
CL = dict(w=A(-3.35, .95, 6.55), e=A(-.8, -.6, -.1), p=A(-.35, .90, .22), n=A(.1, -.2, 1))
HR = dict(w=A(3.343, -.664, 5.349), e=A(.622, -.728, .290), p=A(.143, -.898, -.416), n=A(.247, .439, -.864))      # the same hand exactly where the first frame of the walk has it: the acts begin and end with it


def make_clips(rig): S = {}; f = lambda fn: lambda r: fn(Show(r, PLACES), r); return dict(walk=f(walk), crack=f(crack), ring=f(ring), bow=f(bow), stagger=f(stagger), death=f(death), slam=None, sweep=None)


PLACES = {}
LAY = A(.10, -1, 0)                                                                      # the whip lies behind him


def finish(rig, A_, guide=None, *keep, home=None):
    """Takes needless whole turns off the arms, works out the whip and leaves out the keys that nobody needs.  home: when and how he draws the whip back behind him (see lash).
    Every act begins with the whip where the walk has it, and all but the death end with it there, so the game can blend into and out of the walk without sweeping thirteen links through his legs."""
    A_ = centre(unwind(A_), rig.order)
    if A_["loop"]: return thin(rig, lash(rig, A_, "Whip", guide, start=LAY), keep=keep)
    if getattr(rig, "rest", None) is None: rig.rest = trail(rig, walk(Show(rig, PLACES), rig), "Whip")
    return thin(rig, lash(rig, A_, "Whip", guide, rest=rig.rest, home=home), keep=keep)


def step_(rig, side, off, t0, t1, t2, t3, lift=.6):
    """One foot goes to `off` between t0 and t1 and comes back between t2 and t3."""
    def feet(l, t):
        if l["side"] != side: return (0, 0, 0), 0
        k = float(ease(t, t0, t1) - ease(t, t2, t3)); y = lift * (bump(t, t0, t1) + bump(t, t2, t3)); return b2r(np.asarray(off, float) * k) + [0, y, 0], -14 * bump(t, t0, t1) - 14 * bump(t, t2, t3)
    return feet


def walk(S, rig):
    """A strut: the knee comes up, the toe points, he hangs back for a moment and only then lets himself fall on to the foot."""
    T, sw0, duty = 3.3, 3.3, .60

    def make(sink, rc):
        sw = sw0 * rc

        def body(t):
            a = 2 * pi * t / T; two = cs(2 * (a - .55)); side = sn(a - .30)
            q = dict(pos=[(0, (-.34 * side, -.05 - sink - .13 * two, 0))], rot=[(0, (5 - 1.6 * cs(2 * (a - 1.1)), 9 * cs(a), 3.4 * side))], Waist=[(0, (-2 - 2.5 * cs(2 * a - 2.0), -15 * cs(a - .15), -5.5 * side))], Neck=[(0, (-4 + 3 * cs(2 * a - 2.6), 9 * cs(a - .4), 4 * sn(a - .7)))])
            R = dict(CR, w=CR["w"] + A(.10 * side, -.45 * cs(a - .2), .22 * sn(2 * a)), p=CR["p"] + A(.12 * sn(a), 0, .10 * cs(a)))
            lw = A(-3.45 - .35 * cs(a - .3), 1.35 + 1.0 * cs(a - .3), 7.0 + .95 * cs(a - .5)); L = dict(CL, w=lw, p=A(-.45 - .35 * cs(a - .8), .80, .35 + .55 * cs(a - .9)), n=A(.25, -.35, .9))
            return S.pose(t, q, R, L, beard=6 + 5 * cs(2 * a), darts=(3 * sn(2 * a - .8), 3 * sn(2 * a - .8)))

        def feet(l, t):
            u = (t / T - l["phase"]) % 1; z0 = -sw / 2 - .25
            if u < duty: w = u / duty; return motion.roll(rig, l, (l["side"] * -.12, 0, z0 + sw * w), 30 * ease(w, .72, 1.0))
            w = (u - duty) / (1 - duty); k = float(key(w, [(0, 0), (.42, .62), (.62, .80), (1, 1)])[0]); o, p = motion.roll(rig, l, (l["side"] * (-.12 + .16 * sn(pi * w)), 0, z0 + sw * (1 - k)), 30 * (1 - ease(w, 0, .30)))
            return o + [0, 1.75 * float(key(w, [(0, 0), (.40, 1), (.60, .86), (1, 0)])[0]), 0], p - 34 * float(key(w, [(0, 0), (.35, 1), (.62, .8), (.96, 0), (1, 0)])[0])
        return bake(rig, "walk", T, dense(T), body, feet, True, guard="trunk", groundSpeed=round(sw / (duty * T), 3), stridePerCycle=round(sw / duty, 3), dutyFactor=duty, events=motion._steps(rig, T))
    A_ = finish(rig, motion.fit(make, rig, "walk")); rig.rest = trail(rig, A_, "Whip"); return A_


def crack(S, rig):
    """The whip goes back, climbs, goes once round over his head, and comes down in front of him in one long line."""
    up, hit, stay, T = 2.45, 3.02, 3.95, 7.6
    R = dict(w=[(0, HR["w"]), (.55, (3.75, -1.5, 6.0)), (1.05, (3.6, -.9, 10.6)), (1.45, (2.6, .2, 12.6)), (1.85, (2.2, .9, 12.7)), (2.2, (2.6, .1, 12.7)), (up, (2.9, -.9, 12.4)), (2.62, (2.6, 1.6, 12.6)), (2.80, (2.2, 3.7, 10.2), "in"), (2.95, (1.9, 4.1, 8.0)), (hit, (1.9, 4.0, 7.5)), (stay, (1.95, 3.95, 7.4)), (4.7, (3.4, 2.2, 6.6)), (5.5, (3.9, .4, 5.8)), (6.4, HR["w"]), (T, HR["w"])],
             e=[(0, HR["e"]), (1.0, (.9, -.3, -.2)), (up, (.9, -.2, -.1)), (2.8, (.9, 0, -.2)), (stay, (.9, -.1, -.3)), (T, HR["e"])],
             p=[(0, HR["p"]), (.55, (.3, -.95, 0)), (1.05, (.25, -.55, .80)), (1.45, (-.25, .35, .90)), (1.85, (.35, .30, .90)), (up, (.10, -.75, .65)), (2.62, (0, .1, 1.0)), (2.80, (0, .85, .50)), (2.95, (0, .97, -.25)), (stay, (0, .95, -.30)), (4.7, (.75, .55, -.4)), (5.5, (.70, -.55, -.45)), (6.4, HR["p"]), (T, HR["p"])],
             n=[(0, HR["n"]), (1.05, (.1, -.8, -.6)), (up, (0, .6, .75)), (2.8, (0, .5, -.85)), (stay, (0, -.3, -.95)), (T, HR["n"])])
    L = dict(w=[(0, CL["w"]), (.7, (-3.2, 2.4, 8.2)), (1.5, (-3.7, 2.5, 9.3)), (up, (-3.6, 2.7, 9.4)), (2.85, (-3.9, -.3, 7.4)), (hit, (-3.9, -1.3, 7.0)), (stay, (-3.8, -1.2, 6.8)), (T, CL["w"])], e=[(0, CL["e"]), (up, (-.7, -.2, -.7)), (hit, (-.8, -.2, .6)), (stay, (-.8, -.2, .6)), (T, CL["e"])], p=[(0, CL["p"]), (.7, (-.1, .9, .4)), (up, (-.2, .8, .6)), (hit, (-.6, -.7, .3)), (stay, (-.6, -.7, 0)), (T, CL["p"])], n=[(0, CL["n"]), (up, (.4, -.6, .7)), (hit, (.2, -.2, -1)), (stay, (.2, -.2, -1)), (T, CL["n"])])
    B = dict(pos=[(0, (0, -.06, 0)), (.7, (.25, -.45, .45)), (1.6, (.05, -.12, .30)), (up, (.10, -.20, .55)), (2.7, (0, -.35, -.10)), (hit, (-.05, -1.05, -.75), "in"), (stay, (-.05, -1.0, -.70)), (5.4, (.12, -.45, 0)), (T, (0, -.06, 0))],
             rot=[(0, 3), (.7, (4, -20, -3)), (1.6, (8, -4, 0)), (up, (12, -14, 0)), (2.7, (0, 4, 0)), (hit, (-13, 8, 0), "in"), (stay, (-12, 7, 0)), (5.4, (0, -10, 0)), (T, 3)],
             Waist=[(0, -1), (.7, (6, -22, -4)), (1.6, (10, 6, 3)), (up, (17, -18, -2)), (2.7, (0, 6, 0)), (hit, (-27, 12, 3), "in"), (stay, (-25, 11, 3)), (5.4, (-2, -20, 0)), (T, -1)],
             Neck=[(0, -2), (.7, (0, 34, 0)), (1.6, (-8, 6, 0)), (up, (-14, 24, 0)), (hit, (24, -8, 0)), (stay, (20, -8, 0)), (5.4, (4, 20, 0)), (T, -2)])
    D = heading([(0, (.1, -1, -.3)), (.75, (.3, -1, -.1)), (1.15, (.55, -.80, .62)), (1.42, (-.55, -.45, .62)), (1.66, (-.80, .50, .50)), (1.88, (.30, .88, .45)), (2.10, (.92, .10, .48)), (2.30, (.40, -.86, .52)), (up, (.06, -.88, .62)), (2.56, (.02, -.30, 1.0)), (2.66, (0, .62, .85)), (2.76, (0, 1.0, .16)), (2.86, (0, .97, -.24)), (hit, (-.02, .95, -.30)), (stay, (-.02, .95, -.30))]); lag = .021

    def guide(t):
        w = float(key(t, [(.45, 0), (1.10, .30), (1.45, .75), (2.9, .92), (hit + .10, .85), (hit + .55, 0)])[0]); return (lambda k: D(t - lag * k * (1.6 if t < up else 1.0))), w
    A_, miss = bake(rig, "crack", T, dense(T, (0, up, hit, stay, T)), lambda t: S.pose(t, B, R, L, beard=[(0, 6), (1.0, 12), (up, 40), (hit, 14), (stay, 8), (T, 6)], darts=([(0, 0), (1.2, -16), (up, -20), (hit, 8), (stay, 5), (T, 0)], [(0, 0), (up, 14), (hit, -8), (T, 0)])), step_(rig, 1, (.35, -1.15, 0), .20, .75, 4.9, 5.7), guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[hit - .08, hit + .16], events=[dict(t=0.0, name="WindUp"), dict(t=1.3, name="WhipWhirl"), dict(t=up, name="Swing"), dict(t=hit, name="Crack"), dict(t=stay, name="Release"), dict(t=4.35, name="WhipDrawnBack"), dict(t=T, name="Recovered")])
    if miss > .02: print("   note: crack: a leg is %.2f short" % miss)
    A_ = finish(rig, A_, guide, up, hit, home=(4.35, .10, 1.15)); return motion.mark_hit(rig, A_, hit, ["Whip%d" % i for i in range(8, 14)])


def ring(S, rig):
    """Low and wide: he winds himself up to the right like a spring and lets the whip run right across the front."""
    up, hit, end, T = 1.95, 2.42, 2.85, 7.0
    R = dict(w=[(0, HR["w"]), (.8, (3.9, -1.4, 6.6)), (1.6, (3.4, -2.5, 7.3)), (up, (3.3, -2.6, 7.3)), (2.15, (4.6, -.6, 6.6)), (hit, (3.9, 3.0, 6.1)), (2.65, (.6, 4.5, 6.2)), (end, (-1.1, 4.0, 6.6)), (3.4, (-1.3, 3.8, 6.8)), (4.3, (2.4, 3.3, 6.5)), (5.0, (3.9, 1.0, 5.9)), (5.8, HR["w"]), (T, HR["w"])], e=[(0, HR["e"]), (up, (.7, .2, .5)), (hit, (.8, -.3, .4)), (end, (.7, .2, .6)), (T, HR["e"])],
             p=[(0, HR["p"]), (.8, (.5, -.85, -.1)), (up, (.05, -.98, .1)), (2.15, (.85, -.45, -.1)), (hit, (.75, .62, -.15)), (2.65, (-.6, .78, -.1)), (end, (-.96, .15, 0)), (3.4, (-.9, .0, -.2)), (4.2, (.2, .88, -.40)), (4.8, (.85, .15, -.45)), (5.3, (.6, -.7, -.42)), (5.8, HR["p"]), (T, HR["p"])], n=[(0, HR["n"]), (up, (0, 0, -1)), (end, (0, 0, -1)), (T, HR["n"])])
    L = dict(w=[(0, CL["w"]), (.9, (-2.2, 3.0, 7.2)), (up, (-1.6, 3.2, 7.0)), (hit, (-3.8, .6, 6.8)), (end, (-3.8, -1.7, 7.6)), (3.4, (-3.8, -1.6, 7.4)), (T, CL["w"])], e=[(0, CL["e"]), (up, (-.9, .1, -.4)), (end, (-.6, .2, .6)), (T, CL["e"])], p=[(0, CL["p"]), (up, (.7, .7, .1)), (hit, (-.8, .5, .2)), (end, (-.7, -.6, .3)), (T, CL["p"])], n=[(0, CL["n"]), (up, (0, -.7, .7)), (end, (.2, .2, -1)), (T, CL["n"])])
    B = dict(pos=[(0, (0, -.06, 0)), (.9, (.30, -.55, .25)), (up, (.38, -.95, .30)), (hit, (0, -.95, -.20)), (end, (-.35, -.80, -.25)), (3.4, (-.35, -.80, -.25)), (4.7, (.05, -.45, 0)), (T, (0, -.06, 0))], rot=[(0, 3), (.9, (2, -14, -3)), (up, (-2, -24, -4)), (hit, (-6, 2, 0)), (end, (-4, 24, 4)), (3.4, (-4, 22, 4)), (4.7, (1, -4, 0)), (T, 3)],
             Waist=[(0, -1), (.9, (2, -26, -5)), (up, (-5, -44, -8)), (hit, (-14, 2, -3)), (end, (-10, 42, 3)), (3.4, (-9, 40, 2)), (4.7, (-2, -12, 0)), (T, -1)], Neck=[(0, -2), (.9, (2, 30, 0)), (up, (4, 48, 4)), (hit, (8, 0, 0)), (end, (6, -28, 0)), (3.4, (4, -24, 0)), (4.7, (4, 14, 0)), (T, -2)])
    D = heading([(0, (.1, -1, -.3)), (.9, (.15, -1, -.25)), (up, (-.25, -1, -.22)), (2.14, (.62, -.80, -.34)), (2.28, (1, .05, -.36)), (hit, (.70, .75, -.36)), (2.56, (-.05, 1, -.36)), (2.70, (-.78, .66, -.35)), (end, (-1.0, .05, -.36)), (3.4, (-.96, -.20, -.4))]); lag = .015

    def guide(t): return (lambda k: D(t - lag * k)), float(key(t, [(1.1, 0), (up, .35), (2.15, .92), (end + .05, .85), (end + .7, 0)])[0])
    A_, miss = bake(rig, "ring", T, dense(T, (0, up, hit, end, T)), lambda t: S.pose(t, B, R, L, beard=[(0, 6), (up, 30), (hit, 12), (T, 6)], darts=([(0, 0), (up, -10), (hit, 8), (T, 0)], [(0, 0), (up, 10), (end, -10), (T, 0)])), step_(rig, -1, (-.5, .75, 0), .25, .85, 4.2, 5.0), guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[2.26, 2.55], hurtsOnce=True, events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=end, name="SwingEnd"), dict(t=3.5, name="WhipDrawnBack"), dict(t=T, name="Recovered")])
    if miss > .02: print("   note: ring: a leg is %.2f short" % miss)
    A_ = finish(rig, A_, guide, up, hit, home=(3.5, .09, 1.5)); w_ = ["Whip%d" % i for i in range(3, 14)]
    motion.mark_hit(rig, A_, hit, w_, path=True); return motion.second_hit(rig, A_, 2.68, w_, window=(2.55, end), path=True)      # one circle cannot cover the whole sweep: the first is the ground on his right, the second the ground on his left


def bow(S, rig):
    """He throws the left hand up, holds it there for the applause, and bows.  The claws come down with him."""
    up, hit, stay, T = 1.70, 2.06, 3.0, 5.0
    L = dict(w=[(0, CL["w"]), (.6, (-3.6, 1.2, 8.8)), (1.2, (-3.0, .4, 12.4)), (up, (-2.9, .1, 12.7)), (1.86, (-3.0, 3.2, 11.0)), (hit, (-1.6, 5.30, 2.72), "in"), (stay, (-1.4, 5.20, 2.90)), (3.35, (-2.0, 4.9, 4.1)), (3.8, (-3.2, 3.2, 5.2)), (T, CL["w"])], e=[(0, CL["e"]), (up, (-.9, -.3, 0)), (hit, (-.9, 0, .4)), (stay, (-.9, 0, .4)), (T, CL["e"])],
             p=[(0, CL["p"]), (.6, (-.4, .5, .8)), (up, (-.1, -.45, .9)), (1.86, (0, .7, .7)), (hit, (.10, .80, -.62)), (stay, (.15, .74, -.66)), (3.35, (-.1, .9, -.35)), (3.8, (-.3, .9, 0)), (T, CL["p"])], n=[(0, CL["n"]), (up, (.2, .9, .4)), (1.86, (0, .7, -.7)), (hit, (.1, -.7, -.7)), (stay, (.1, -.7, -.7)), (T, CL["n"])], ride=[(0, 1), (up, 1), (hit, 0, "in"), (stay, 0), (3.8, .5), (T, 1)])
    R = dict(HR, w=[(0, HR["w"]), (1.2, (4.0, .5, 6.1)), (up, (4.0, .4, 6.1)), (hit, (3.4, -1.5, 6.3)), (stay, (3.3, -1.7, 6.3)), (T, HR["w"])], p=[(0, HR["p"]), (1.2, (.62, -.30, -.72)), (up, (.62, -.35, -.70)), (hit, (.20, -.88, -.42)), (stay, HR["p"]), (T, HR["p"])], ride=[(0, 1), (up, .3), (hit, 0), (stay, 0), (T, 1)])
    B = dict(pos=[(0, (0, -.06, 0)), (.7, (-.15, -.20, .30)), (up, (-.10, -.10, .55)), (hit, (.05, -1.62, .50), "in"), (stay, (.05, -1.57, .50)), (T, (0, -.06, 0))], rot=[(0, 3), (up, (11, 10, 2)), (hit, (-26, -6, 0), "in"), (stay, (-25, -6, 0)), (T, 3)], Waist=[(0, -1), (up, (18, 18, 3)), (hit, (-50, -12, -4), "in"), (stay, (-48, -12, -4)), (T, -1)], Neck=[(0, -2), (up, (-10, -14, 0)), (hit, (36, 6, 0)), (stay, (30, 6, 0)), (T, -2)])
    A_, miss = bake(rig, "bow", T, dense(T, (0, up, hit, stay, T)), lambda t: S.pose(t, B, R, L, beard=[(0, 6), (up, 34), (hit, 10), (T, 6)], darts=([(0, 0), (up, 8), (T, 0)], [(0, 0), (1.2, -18), (up, -20), (hit, 6), (T, 0)])), step_(rig, -1, (-.25, 1.35, 0), .9, 1.5, 3.4, 4.1), guard="trunk", windUpEnds=up, hitTime=hit, hitWindow=[hit - .06, hit + .14], events=[dict(t=0.0, name="WindUp"), dict(t=up, name="Swing"), dict(t=hit, name="Slam"), dict(t=stay, name="Release"), dict(t=T, name="Recovered")])
    if miss > .02: print("   note: bow: a leg is %.2f short" % miss)
    A_ = finish(rig, A_, None, up, hit, home=(3.5, .02, 1.0)); return motion.mark_hit(rig, A_, hit, ["LeftHand"])


def stagger(S, rig):
    """The blow folds him open: the chest swings out like two stage doors and everybody can see the light inside.  Then he has to shut himself again by hand."""
    a, b, T = .95, 3.25, 5.4
    L = dict(w=[(0, CL["w"]), (.35, (-4.0, 1.4, 9.2)), (.9, (-4.2, .4, 7.8)), (1.6, (-4.0, .5, 6.6)), (2.7, (-4.0, .8, 6.6)), (3.35, (-3.2, 3.0, 8.0)), (3.75, (-1.0, 2.95, 8.1)), (4.1, (-1.1, 2.9, 8.0)), (T, CL["w"])], e=[(0, CL["e"]), (.9, (-.8, -.3, -.4)), (3.35, (-.9, 0, -.3)), (4.1, (-.9, .2, -.3)), (T, CL["e"])], p=[(0, CL["p"]), (.35, (-.6, .3, .8)), (1.6, (-.4, .5, -.7)), (2.7, (-.4, .6, -.6)), (3.35, (.2, .9, .3)), (3.75, (.9, .1, .35)), (4.1, (.9, .1, .35)), (T, CL["p"])], n=[(0, CL["n"]), (1.6, (.6, .6, .2)), (2.7, (.6, .6, .2)), (3.75, (0, -.95, .1)), (4.1, (0, -.95, .1)), (T, CL["n"])])
    R = dict(HR, w=[(0, HR["w"]), (.35, (4.1, 1.2, 8.6)), (.9, (4.1, .2, 7.2)), (1.6, (3.8, .3, 5.8)), (2.7, (3.8, .4, 5.8)), (3.75, (3.7, .3, 6.2)), (T, HR["w"])], p=[(0, HR["p"]), (.35, (.5, .3, .8)), (.9, (.7, -.3, -.3)), (1.6, (.3, .1, -.95)), (2.7, (.3, .1, -.95)), (T, HR["p"])])
    B = dict(pos=[(0, (0, -.06, 0)), (.20, (0, -.05, .55)), (.60, (.12, -.35, 1.25)), (1.1, (0, -.60, 1.35)), (1.7, (-.10, -.95, 1.20)), (2.8, (-.05, -.90, 1.15)), (3.8, (0, -.35, .4)), (T, (0, -.06, 0))], rot=[(0, 3), (.20, (13, 6, 0)), (.60, (15, 10, -4)), (1.1, (4, -6, 4)), (1.7, (-5, -2, 2)), (2.8, (-4, 0, 1)), (3.8, (1, 4, 0)), (T, 3)],
             Waist=[(0, -1), (.20, (22, 10, 0)), (.60, (20, 14, 5)), (1.1, (4, -8, -4)), (1.7, (9, 0, 0)), (2.8, (7, 2, 0)), (3.4, (-12, 8, 0)), (3.8, (-15, 6, 0)), (T, -1)], Neck=[(0, -2), (.14, -12), (.5, (26, 12, 8)), (1.1, (10, -16, -8)), (1.7, (-26, 6, 6)), (2.8, (-22, -6, 4)), (3.4, (-18, 0, 0)), (T, -2)])
    sh = lambda t: 5 * sn(t * 7.5) * float(ease(t, .8, 1.1) * (1 - ease(t, 2.9, 3.3)))

    def feet(l, t):
        u = t; r = l["side"] > 0; t0, t1, D, t2, t3 = (.10, .55, 1.70, 3.45, 3.95) if r else (.52, 1.02, 1.05, 3.95, 4.5); g = float(ease(u, t0, t1) - ease(u, t2, t3)); return np.array([l["side"] * .30 * g, .55 * bump(u, t0, t1) + .45 * bump(u, t2, t3), D * g]), 10 * bump(u, t0, t1) - 12 * bump(u, t2, t3)
    A_, miss = bake(rig, "stagger", T, dense(T, (0, a, b, T)), lambda t: S.pose(t, B, R, L, flaps=[(0, 0), (.12, 0), (.42, 150, "out"), (.62, 128), (.80, 142), (b, 136), (3.72, 6, "in"), (3.84, 12), (3.98, 0)], beard=[(0, 6), (.25, 55), (1.1, 30), (2.7, 24), (3.8, 4), (T, 6)], darts=[(0, 0), (.25, -16), (.8, 10), (1.6, 14), (2.8, 13), (T, 0)]) | {"Hat": (0, 0, sh(t))}, feet, guard="trunk", weakSpotOpen=[a, b], events=[dict(t=0.0, name="Hit"), dict(t=a, name="WeakSpotOpen"), dict(t=b, name="WeakSpotClosing"), dict(t=3.75, name="FlapsShut"), dict(t=T, name="Recovered")])
    if miss > .02: print("   note: stagger: a leg is %.2f short" % miss)
    D = heading([(.55, (.35, .5, -.1)), (.95, (.85, .2, -.1)), (1.40, (.80, -.55, -.45)), (1.9, (.60, -.80, -.3))]); guide = lambda t: ((lambda k: D(t)), float(key(t, [(.55, 0), (.9, .012), (1.6, .012), (1.95, 0)])[0]))      # the whip falls down beside him in one long line, not in a heap
    return finish(rig, A_, guide, home=(2.9, .06, 1.2))


def death(S, rig):
    """One last bow.  Then he goes stiff and falls over backwards, flat, like a cut-out that nobody is holding up any more; his chest falls open and the light goes out."""
    give, down_, T = 2.55, 3.62, 5.8; J = np.array(rig.j["Root"]["pos"], float); piv = A(0, 0, .62)                # Roblox axes: the heels
    th = lambda t: float(key(t, [(give, 0), (give + .35, 5), (down_, 86, "in")])[0]) + 3.2 * bump(t, down_, down_ + .34) - (.8 * bump(t, down_ + .34, down_ + .6))
    R = dict(w=[(0, HR["w"]), (.3, (4.1, 1.0, 9.0)), (.95, (3.8, .4, 6.4)), (1.55, (1.0, 3.1, 7.6)), (2.1, (.7, 3.0, 7.6)), (give, (2.2, 2.6, 8.6)), (3.1, (3.9, 1.0, 10.2)), (down_, (4.2, -.35, 10.0), "in"), (T, (4.25, -.42, 9.9))], e=[(0, HR["e"]), (.95, (.9, -.3, -.2)), (1.55, (.9, .1, -.4)), (give, (.9, 0, -.3)), (down_, (.5, -.2, .8)), (T, (.5, -.2, .8))],
             p=[(0, HR["p"]), (.3, (.5, .3, .8)), (.95, (.5, -.4, -.7)), (1.25, (.45, .85, -.15)), (1.55, (-.75, .1, .65)), (2.1, (-.75, .1, .65)), (give, (.2, .5, .8)), (down_, (.75, -.12, .55)), (T, (.80, -.14, .50))], n=[(0, HR["n"]), (1.25, (.3, -.3, -.9)), (1.55, (.3, -.9, .2)), (down_, (.5, .1, -.8)), (T, (.5, .1, -.8))])
    L = dict(w=[(0, CL["w"]), (.3, (-4.0, 1.2, 9.4)), (.95, (-3.9, .6, 7.0)), (1.55, (-3.9, -1.0, 8.0)), (2.1, (-3.9, -1.2, 8.1)), (give, (-3.7, 1.2, 8.8)), (3.1, (-3.8, 1.6, 11.2)), (down_, (-4.1, -.45, 10.7), "in"), (T, (-4.1, -.52, 10.6))], e=[(0, CL["e"]), (1.55, (-.8, -.3, -.4)), (give, (-.8, -.2, -.3)), (down_, (-.8, -.1, -.5)), (T, (-.8, -.1, -.5))],
             p=[(0, CL["p"]), (.3, (-.5, .3, .8)), (.95, (-.5, .5, -.6)), (1.55, (-.7, -.6, .3)), (2.1, (-.7, -.6, .3)), (give, (-.3, .6, .7)), (down_, (-.45, -.05, .9)), (T, (-.45, -.05, .9))], n=[(0, CL["n"]), (1.55, (.2, -.2, -1)), (give, (.2, .8, .4)), (down_, (0, 1, .1)), (T, (0, 1, .1))])

    def body(t):
        B = dict(pos=[(0, (0, -.06, 0)), (.2, (0, -.05, .30)), (.7, (.12, -.35, .20)), (1.55, (0, -.55, .45)), (2.1, (0, -.55, .45)), (give, (0, -.06, 0))], rot=[(0, 3), (.2, (9, 5, 0)), (.7, (2, -5, 3)), (1.55, (-8, 0, 0)), (2.1, (-8, 0, 0)), (give, 0)], Waist=[(0, -1), (.2, (20, 8, 0)), (.7, (6, -8, -4)), (1.55, (-34, 4, 0)), (2.1, (-36, 4, 0)), (give, (3, 0, 0)), (down_, 0), (T, 0)],
                 Neck=[(0, -2), (.14, -10), (.4, (24, 8, 6)), (1.0, (0, -10, -4)), (1.55, (-18, 0, 0)), (2.1, (-20, 0, 0)), (give, (4, 0, 0)), (3.1, (-14, 0, 0)), (down_, (-10, 0, 0)), (down_ + .3, (-13, 10, 4)), (T, (-13, 26, 6))])
        q = S.pose(t, B, R, L, flaps=[(0, 0), (.1, 0), (.36, 95, "out"), (.8, 30), (1.4, 0), (down_ - .1, 0), (down_ + .30, 118, "in"), (down_ + .55, 96), (down_ + .8, 108), (T, 108)], beard=[(0, 6), (.25, 50), (1.0, 10), (give, 8), (3.2, 40), (T, 26)], darts=[(0, 0), (.25, -14), (1.55, 12), (give, 0), (down_, -6), (T, -8)])
        a = th(t)
        if a: q["pos"] = piv + euler((a, 0, 0)) @ (J - piv) - J + np.asarray(q["pos"], float) * (1 - ease(t, give, give + .5)); q["rot"] = np.asarray(q["rot"], float) + [a, 0, 0]
        k = float(ease(t, give + .3, down_)); q["RightTail"] = (46 * k, 0, 4 * k); q["LeftTail"] = (46 * k, 0, -4 * k); q["Tickets"] = (0, 0, 0); return q

    def feet(l, t):
        a = th(t)
        if not a: return (0, 0, 0), 0
        an = np.array(rig.j[l["foot"]]["pos"], float); p0 = piv * [0, 1, 1] + [an[0], 0, 0]; return p0 + euler((a, 0, 0)) @ (an - p0) - an, a
    A_, miss = bake(rig, "death", T, dense(T, (0, give, down_, T)), body, feet, down=lambda t: float(ease(t, down_ - .12, down_)), guard="trunk", holds=True, legsGiveWay=round(give, 3), events=[dict(t=0.0, name="Hit"), dict(t=1.55, name="LastBow"), dict(t=give, name="Topples"), dict(t=down_, name="BodyDown"), dict(t=down_ + .4, name="FadeGlow"), dict(t=T, name="End")])
    D = heading([(.15, (.5, -.6, -.5)), (.7, (.85, .05, -.55)), (1.4, (.85, .12, -.55)), (2.3, (.80, .35, -.45))]); guide = lambda t: ((lambda k: D(t)), float(key(t, [(.10, 0), (.60, .03), (2.2, .03), (give + .1, 0)])[0]))      # in the last bow the whip stays out on his right, clear of the legs
    return finish(rig, A_, guide)
