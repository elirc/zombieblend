"""The Lying Likeness: a colossal wax face, the likeness of nobody at all, that lies on its back and is carried chin first by six small wax footmen, who have sunk into it up to the chest."""
from kit import *
from waxwork import *
from face import *
import people, carry

WICK = v(.95, -5.25, 5.35)                                                                   # the candle that burns inside the head
NAMES = ("Front", "Mid", "Back")


def rig_():
    g = Rig("multi", 10.5); g.size = dict(height=10.5, body=5.4, reach=3.2, hips=2.6, knee=1.15, thin=1.0, head=3)
    g.add("Root", None, (0, 0, 4.9), "Body", dict(x=(-260, 90), y=(-180, 180), z=(-180, 180)), r=1.4)
    g.add("Jaw", "Root", JAW, limits=dict(x=(-30, 8), y=(-6, 6), z=(-6, 6)), r=.8)
    for s, n in ((1, "Right"), (-1, "Left")):
        m = v(s, 1, 1); g.add(n + "Eye", "Root", EYE * m, part="Glow_%sEye" % n, limits=dict(x=(-60, 60), y=(-60, 60), z=(-60, 60)), r=.3, open=True); g.add(n + "Lid", "Root", EYE * m, limits=dict(x=(-85, 75), y=(-20, 20), z=(-25, 25)), r=.3)
    g.add("Flame", "Root", WICK, part="Glow_Flame", limits=dict(x=(-360, 360), y=(-360, 360), z=(-360, 360)), r=.05, open=True)
    for i, (x, y) in enumerate(ROWS):
        for s, n in ((1, "Right"), (-1, "Left")):
            b = n + NAMES[i]; g.add(b + "Torso", "Root", (s * x, y, CHEST), limits=dict(x=(-360, 360), y=(-270, 270), z=(-360, 360)), r=.6)
            for q, o in (("Outer", 1), ("Inner", -1)):
                X = s * (x + o * people.HIPX); add_leg(g, b + q, b + "Torso", (X, y, people.HIP), (X, y + .02, people.KNEE), (X, y - .02, people.ANKLE), (.34, .26, .17), .62, "Shoe", "Thigh", "Shin", phase=0.0, hinge=(1, 0, 0), limits=(dict(x=(-160, 160), y=(-85, 85), z=(-120, 120)), dict(x=(-162, 30), y=(-30, 30), z=(-30, 30)), dict(x=(-125, 125), y=(-85, 85), z=(-95, 95))))
    return g


def lid_paint(base, e, nl):
    return lambda P, N, c: mix(mix(base(P, N, c), H_("#b98468"), .35), H_("#3a2014"), step(.10, .02, (P - e) @ nl.astype(F) + .02) * .85)


def cage():
    """The wire on which the rest of the crown should have been built."""
    m = None; hub = v(.15, -7.02, 5.95)
    for i, a in enumerate(np.radians((8, 52, 97, 140, 186, 232, 280, 322))):
        c, s = math.cos(a), math.sin(a); r = lambda k: v(2.75 * c * k, 0, 5.75 + 1.95 * s * k); p = [r(1.0) + v(0, -4.7, 0), r(1.02) + v(0, -5.7, 0), r(.80) + v(0, -6.55, 0), r(.42) + v(0, -6.95, 0), hub]
        if i in (2, 5): p = p[:3] + [r(1.02) + v(.1, -7.0, .1)]                               # two ends have sprung loose
        m = mesh.sweep(p, .075, 4) + m
    return m + mesh.sweep([v(2.10 * math.cos(a), -6.62, 5.78 + 1.48 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .06, 3, True, ref=(0, 1, 0))


def make():
    rig = rig_(); st = style("waxworks"); cr = Creature("The Lying Likeness", rig, st, kind="boss", asym="the LEFT half of the face has run: cheek, brow and eye hang lower", clips=carry.CLIPS, hero=dict(clip="faceplant", t=2.06, yaw=-36, pitch=6, attack="faceplant"), seed=8)
    ivory = waxy("#efe0bb", "#cfa26c", "#fff8e4", soot=0, under=.20, seed=2); tallow = waxy("#d9a550", "#8a4e18", "#f6d890", soot=.06, under=.40, seed=5); wire = ("metal", dict(base="#54463b", rusty=.55)); molten = ("glow", dict(hot="#fff2ae", mid="#ffb02e", cool="#ee6a12"))
    cr.add("Body", back, rim(tallow, hollow, hot="#ffb04a", dark="#5a2a0c", reach=.5), tris=2050)
    skin = made_up(ivory, tallow); cr.add("Wax_Face", mask, skin, on="Body", tris=2900)
    cr.add("Jaw", jaw, skin, tris=1480); cr.add("Glow_Mouth", lambda P: ellipsoid(P, (0, 3.18, 6.35), (1.10, .42, .85)), molten, on="Body", tris=70)
    for s, n in ((1, "Right"), (-1, "Left")):
        e = EYE * v(s, 1, 1); eye, ep = irises([(e, EYE_R, unit(v(0, .30, .95)))], pupil=12); cr.add("Glow_%sEye" % n, eye, ep)
        a = math.radians(6); nl = v(0, -math.cos(a), math.sin(a)); cr.add(n + "Lid", lambda P, e=e, nl=nl: smax(sphere(P, e, EYE_R + .12), -((P - e) @ nl.astype(F)) - .14, .10), lid_paint(ivory, e, nl), tris=130)
    cr.add("Weak_Crown", lambda P: ellipsoid(P, (0, -4.05, 5.45), (2.30, .85, 1.60)) + lumps(P, 4, .16, 1.0), molten, on="Body", tris=170)
    cr.add("Body", cage(), wire); w = WICK; cr.add("Body", mesh.candle(w - v(0, 0, 1.35), 1.35, .33, 8), ivory); fl, fp = flames([(w + v(0, 0, .02), (0, 0, 1), 1.15, .27)], 7); cr.add("Glow_Flame", fl, fp, ball=False)
    people.dress(cr, NAMES)
    return cr
