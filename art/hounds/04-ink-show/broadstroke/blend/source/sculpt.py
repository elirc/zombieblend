"""Broadstroke: a heavy hound put down in a few huge strokes of a dry brush.  The strokes split into long slivers that fly forwards in a ruff round its neck and backwards from its haunches and tail."""
from kit import *
from brushlib import *
import moves

S = 5.2
SHO, ELB, WRI = (.72, 1.15, 3.35), (.94, .72, 2.05), (.96, 1.02, .66)
HIP, KNE, ANK = (.62, -1.80, 3.60), (.92, -1.20, 2.20), (.94, -2.20, 1.05)
NECK, HEAD, JAW = (2.00, 4.10), (3.10, 4.00), (3.45, 3.56)


def skeleton():
    g = Rig("quad", S); g.size = dict(shoulder=S, length=1.2, width=.8, leg=.66, hip=1.05, belly=2.1, bulk=1.2, chest_y=SHO[1], hip_y=HIP[1], head=1.4, paw=1.2, stance="bear"); p = lambda q, x=0: (x, *q)
    g.add("Root", None, (0, .55, 3.55), "Chest", dict(x=(-75, 75), y=(-180, 180), z=(-95, 95)), r=.6)
    g.add("Spine", "Root", (0, -.70, 3.70), "Hips", dict(x=(-34, 34), y=(-25, 25), z=(-22, 22)), r=.5)
    add_head(g, "Root", p(NECK), p(HEAD), p(JAW), (.45, .40, .16)); g.limit("Neck", x=(-70, 70)); g.limit("Head", x=(-65, 70)); g.limit("Jaw", x=(-55, 14))
    m = lambda q, s: (s * q[0], q[1], q[2]); fr = (dict(x=(-110, 110), y=(-60, 60), z=(-80, 80)), dict(x=(-150, 150), y=(-12, 12), z=(-12, 12)), dict(x=(-140, 140), y=(-70, 70), z=(-80, 80)))
    for s, n in ((-1, "Left"), (1, "Right")):
        ph = 0.0 if s < 0 else .5
        add_leg(g, n + "Front", "Root", m(SHO, s), m(ELB, s), m(WRI, s), (.40, .30, .24), 1.15, "Paw", phase=(ph + .10) % 1, hinge=(1, 0, 0), limits=fr)
        add_leg(g, n + "Hind", "Spine", m(HIP, s), m(KNE, s), m(ANK, s), (.40, .30, .24), 1.55, "Paw", phase=ph, hinge=(1, 0, 0), limits=fr)
        g.add(n + "Ear", "Head", (s * .48, 3.42, 4.56), limits=dict(x=(-70, 70), y=(-50, 50), z=(-70, 70)), r=.16)
        g.add(n + "Ruff", "Root", (s * .80, 1.75, 3.90), limits=dict(x=(-40, 40), y=(-60, 60), z=(-40, 40)), r=.25)
    g.add("TopRuff", "Root", (0, 1.70, 4.74), limits=dict(x=(-50, 60), y=(-40, 40), z=(-40, 40)), r=.25)
    g.add("Tail", "Spine", (0, -2.65, 4.36), limits=dict(x=(-60, 60), y=(-60, 60), z=(-60, 60)), r=.22)
    g.add("TailTip", "Tail", (0, -3.50, 4.90), limits=dict(x=(-60, 60), y=(-60, 60), z=(-60, 60)), r=.18)
    return g


SEC = [(1, .5), (.55, 1), (-.55, 1), (-1, .5), (-1, -.5), (-.55, -1), (.55, -1), (1, -.5)]


def limb(pts):
    """Hard-edged limb: (x, y, z, half width in x, half depth across) from top to bottom."""
    R = []; P = [np.array(q[:3], float) for q in pts]
    for i, q in enumerate(pts): d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.array([1.0, 0, 0]); u -= d * (u @ d); u /= np.linalg.norm(u); w = np.cross(d, u); R.append([P[i] + u * a * q[3] + w * b * q[4] for a, b in SEC])
    return rings(R)


def paw(x, y, w):
    m = rings([[(x - w, y - .50, 0), (x + w, y - .50, 0), (x + .62 * w, y - .34, .90), (x - .62 * w, y - .34, .90)], [(x - 1.1 * w, y + .34, 0), (x + 1.1 * w, y + .34, 0), (x + .75 * w, y + .26, .60), (x - .75 * w, y + .26, .60)]])
    for i in (-1, 0, 1): c = x + i * .72 * w; o = i * .10; h = .40 * w; f = .10 * (1 - abs(i)); m = m + rings([[(c - h, y, 0), (c + h, y, 0), (c + .85 * h, y, .66), (c - .85 * h, y, .66)], [(c + o - h, y + .66 + f, 0), (c + o + h, y + .66 + f, 0), (c + o + .8 * h, y + .52 + f, .44), (c + o - .8 * h, y + .52 + f, .44)], [(c + o - .6 * h, y + 1.04 + f, 0), (c + o + .6 * h, y + 1.04 + f, 0), (c + o + .4 * h, y + 1.00 + f, .10), (c + o - .4 * h, y + 1.00 + f, .10)]])
    return m


def make():
    rig = skeleton(); st = style("ink", look=Look(ao=.55, cav=.0, edge=.0, top=.18, cool=(1, .95, .90), steps=0, relief=.2))
    cr = Creature("Broadstroke", rig, st, size="L", asym="one red stroke crosses its LEFT flank", hero=dict(clip="bite", t=1.5, yaw=-38, pitch=8),
                  clips=dict(walk=dict(pace=1.45, stride=.94, neck=-3, head=1, jaw=-3), bite=dict(pace=1.45, rear=21, rear_head=-10, gape=40, neck=-3, reach=1.3), howl=dict(pace=1.25, neck=-3, up=15, up_head=21, gape=38), death=moves.death))
    B = lambda n, m, p, on=None, **k: cr.add(n, m, p, on=on, **{"crease": 34, "ball": False, **k}); D = lambda n, m, p, on=None, **k: cr.pair(n, m, p, on=on, **{"crease": 34, "ball": False, **k})
    def lay(n, s, both=False, on=None, extra={}, **k): (D if both else B)(n, s.mesh, brushed(s, **k), on=on, **extra)
    Z = (0, 0, 1); X = (1, 0, 0); Y = (0, 1, 0); pin = cr.paint(lambda P, N, c: tint(P, INK))

    # ---- the paper under the paint: cream, with a thin dry wash
    m = barrel([(2.45, 4.00, .60, .66), (1.95, 3.82, .92, 1.14), (1.0, 3.62, 1.04, 1.44), (-.2, 3.60, .98, 1.32), (-1.05, 3.72, .80, 1.02)]); B("Chest", m, washed(m, seed=1, load=.25))
    m = barrel([(-.30, 3.76, .78, .96), (-1.2, 3.78, .92, 1.10), (-2.1, 3.86, .88, 1.02), (-2.75, 4.05, .52, .62), (-3.0, 4.15, .22, .26)]); B("Hips", m, washed(m, seed=2, load=.25))

    # ---- the big strokes of the body
    s = Stroke([(0, 2.2, 5.04), (0, 1.0, 5.33), (0, -.4, 5.10), (0, -1.4, 5.06), (0, -2.6, 5.28)], X, [.84, 1.02, .98, .94, .95], Z, arch=[.46, .52, .46, .40, .30], body=(0, .56), lanes=4, rows=3, long=(.45, 1), seed=11, thick=.105); lay("Chest", s, seed=11, load=((0, 1), (.35, .82), (.75, .62), (1, .4)))
    s = Stroke([(0, -1.15, 4.80), (0, -2.0, 5.02), (0, -2.8, 4.78), (0, -4.0, 4.10)], X, [.80, .96, .92, .95], Z, arch=[.40, .46, .46, .30], body=(0, .48), lanes=4, rows=2, seed=17, thick=.105); lay("Hips", s, seed=12, load=((0, 1), (.5, .85), (1, .4)))
    s = Stroke([(1.12, 1.6, 3.56), (1.25, .5, 3.50), (1.24, -.5, 3.56), (1.24, -1.4, 3.78), (1.34, -2.3, 4.10)], Z, [.66, .84, .84, .70, .62], X, arch=.18, body=(0, .60), lanes=4, rows=3, seed=13, thick=.10); lay("Armor_*Flank", s, True, on="Chest", seed=13, load=((0, 1), (.25, .78), (.7, .58), (1, .35)))
    s = Stroke([(0, -.9, 2.40), (0, .3, 2.10), (0, 1.4, 2.06), (0, 2.3, 2.16), (0, 3.45, 2.00)], X, [.62, .84, .92, 1.02, 1.30], (0, 0, -1), arch=[.3, .40, .50, .62, .80], body=(0, .60), lanes=5, rows=3, seed=14, thick=.10); lay("Chest", s, seed=14, load=((0, .5), (.3, .9), (.7, .7), (1, .35)))
    s = Stroke([(-1.16, .95, 4.72), (-1.37, .2, 4.10), (-1.45, -.6, 3.34), (-1.34, -1.5, 2.50)], (0, .68, -.73), [.26, .34, .32, .32], (-1, 0, 0), body=(0, .60), lanes=3, rows=3, seed=15, thick=.10); lay("Armor_LeftFlank", s, on="Chest", seed=15, ink=RED, back=DEEP, load=((0, 1), (.3, .84), (1, .45)))

    # ---- the ruff, brushed forwards
    s = Stroke([(0, .95, 5.20), (0, 1.75, 5.48), (0, 2.55, 5.86), (0, 3.70, 6.34)], X, [.86, 1.02, 1.12, 1.50], Z, arch=[.42, .54, .58, .62], body=(0, .40), lanes=5, rows=2, long=(.5, 1), seed=21, thick=.105); lay("TopRuff", s, seed=21, load=((0, 1), (.4, .78), (1, .4)))
    s = Stroke([(1.04, 1.10, 3.95), (1.26, 1.9, 3.96), (1.42, 2.6, 3.90), (1.60, 3.80, 3.76)], Z, [.84, 1.0, 1.16, 1.60], X, arch=[.22, .24, .26, .14], body=(0, .40), lanes=5, rows=2, long=(.5, 1), seed=22, thick=.105); lay("*Ruff", s, True, seed=22, load=((0, 1), (.4, .78), (1, .4)))
    B("TopRuff", mesh.box((0, 1.70, 4.98), (.36, .40, .92)), pin); D("*Ruff", mesh.box((.88, 1.75, 3.90), (.80, .5, .5)), pin)

    # ---- neck: a shorter red ring inside the ruff
    m = barrel([(1.70, 4.05, .68, .76), (2.5, 4.05, .68, .74), (3.25, 4.02, .56, .60)]); B("Neck", m, washed(m, seed=3, load=.85))
    for i, (sd, c, fr, w) in enumerate(((X, (0, .82), Z, .64), (Z, (.76, 0), X, .62), (Z, (-.76, 0), (-1, 0, 0), .62))):
        s = Stroke([(c[0] * .86, 1.9, 4.05 + c[1] * .86), (c[0] * 1.10, 2.6, 4.05 + c[1] * 1.10), (c[0] * 1.50, 3.5, 4.05 + c[1] * 1.42)], sd, [w, w * 1.05, w * 1.45], fr, arch=.18, body=(0, .40), lanes=3, rows=1, long=(.6, 1), seed=31 + i, thick=.10); lay("Neck", s, seed=31 + i, ink=RED, back=INK, load=((0, 1), (.4, .9), (1, .55)))

    # ---- head
    m = barrel([(2.82, 4.04, .56, .62), (3.36, 4.12, .80, .74, .90), (3.95, 4.02, .76, .66, .86), (4.36, 3.86, .60, .50, .88), (5.30, 3.74, .54, .42, .85), (5.52, 3.76, .40, .28, .85)]); w4 = washed(m, seed=4, load=.25); B("Head", m, lambda P, N, c: mix(w4(P, N, c), tint(P, DEEP), step(.70, .85, -N[:, 2]) * (P[:, 1] > 3.3)))
    m = barrel([(3.12, 3.34, .54, .28), (3.70, 3.10, .58, .34), (4.85, 3.06, .50, .26), (5.36, 3.20, .38, .18)]); w5 = washed(m, seed=5, load=.25); B("Jaw", m, lambda P, N, c: mix(w5(P, N, c), tint(P, DEEP), step(.70, .85, N[:, 2]) * (P[:, 2] > 3.2)))
    s = Stroke([(0, 5.62, 3.90), (0, 5.25, 4.18), (0, 4.45, 4.34), (0, 3.90, 4.76), (0, 3.2, 5.00), (0, 2.1, 5.20)], X, [.30, .42, .48, .62, .66, .60], (0, .2, 1), arch=[.10, .14, .16, .22, .24, .2], body=(0, .66), lanes=3, rows=5, seed=41, thick=.09); lay("Head", s, seed=41, load=((0, 1), (.25, .80), (.6, .80), (1, .45)))
    s = Stroke([(.56, 5.15, 3.70), (.70, 4.40, 3.64), (.90, 3.7, 3.62), (1.04, 2.9, 3.62), (1.12, 2.2, 3.62)], Z, [.18, .26, .40, .46, .46], X, arch=.04, body=(0, .55), lanes=3, rows=3, seed=42, thick=.09); g = brushed(s, seed=42, load=((0, .9), (.5, .8), (1, .4)))
    B("Head", s.mesh, g); B("Head", s.mesh.flip(), lambda P, N, c: g(P * v(-1, 1, 1), N * v(-1, 1, 1), c))
    s = Stroke([(.48, 3.44, 4.46), (.78, 3.40, 5.00), (1.04, 3.50, 5.80)], (.86, .50, 0), [.32, .42, .38], (.5, -.86, 0), body=(0, .58), lanes=2, rows=1, long=(.62, 1), seed=45, thick=.10); lay("*Ear", s, True, seed=43, back=RED, load=((0, 1), (1, .6)))
    def ember(P, N, c): return mix(tint(P, "#ff3a22"), hx("#ffe3a8"), on(np.hypot((P[:, 1] - 4.10) / 1.7, P[:, 2] - 4.155 + .40 * (P[:, 1] - 4.10)) - .062, .02))
    ember.lit = 1.0
    def ember2(P, N, c): return mix(tint(P, "#c8210f"), hx("#ff9a4a"), on(np.hypot(P[:, 0] / 2.2, P[:, 2] - 3.38) - .09, .05))
    ember2.lit = 1.0
    for q in (1, -1): B("Glow_Eyes", rings([[(q * (x - .34), y - .10, z - h), (q * (x - .34), y - .10, z + h), (q * (x - .02), y, z + h), (q * x, y, z - h)] for x, y, z, h in ((.60, 4.40, 4.00, .03), (.82, 4.06, 4.15, .13), (.91, 3.60, 4.37, .11), (.80, 3.04, 4.62, .025))][::-1]), ember, on="Head")
    B("Jaw", mesh.box((0, 3.45, 3.48), (.8, .36, .60)), pin); D("*Ear", mesh.box((.47, 3.42, 4.58), (.24, .24, .44)), pin)
    B("Glow_Throat", barrel([(3.94, 3.33, .42, .27), (4.10, 3.33, .34, .21)]), ember2, on="Head")
    m = barrel([(5.50, 3.90, .34, .20), (5.72, 3.88, .26, .16)], 6); B("Head", m, "dark")
    # jagged teeth cut from the same paper
    for q in (1, -1):
        for y, h in ((5.22, .42), (4.80, .26), (4.42, .30)): B("Head", mesh.spike((q * .46, y, 3.46), (q * .48, y + .04, 3.46 - h), .15, 4), "bone")
        for y, h in ((5.02, .38), (4.62, .26)): B("Jaw", mesh.spike((q * .40, y, 3.20), (q * .42, y + .02, 3.20 + h), .14, 4), "bone")

    # ---- legs
    fade = lambda hi, lo, z0, z1: (lambda P, N: hi + (lo - hi) * step(z1, z0, P[:, 2]))
    def leg(n, pts, seed, load=.5): m = limb(pts); D(n, m, washed(m, flow=Z, seed=seed, load=load, k=.8))
    leg("*FrontUpper", [(.74, 1.20, 3.95, .36, .66), (.84, 1.02, 3.1, .44, .66), (.96, .74, 2.05, .46, .56), (.96, .72, 1.70, .38, .44)], 51, fade(.95, .45, 2.2, 3.4))
    leg("*FrontLower", [(.96, .70, 2.38, .40, .46), (.97, .80, 1.5, .45, .52), (.97, 1.0, .66, .42, .44), (.97, 1.02, .42, .36, .38)], 52, fade(.72, .10, 1.0, 2.1))
    leg("*HindUpper", [(.66, -1.85, 4.20, .34, .84), (.82, -1.65, 3.2, .46, .90), (.92, -1.25, 2.25, .40, .56), (.92, -1.17, 1.90, .32, .42)], 53, fade(.92, .40, 2.2, 3.4))
    leg("*HindLower", [(.92, -1.06, 2.46, .32, .38), (.95, -1.67, 1.70, .41, .48), (.95, -2.17, 1.06, .38, .42), (.94, -2.30, .85, .30, .32)], 54, fade(.70, .12, 1.1, 2.1))
    s = Stroke([(1.20, 1.36, 4.42), (1.44, 1.14, 3.40), (1.46, .74, 2.3), (1.40, .62, .95)], Y, [.62, .74, .62, .56], X, arch=.10, body=(0, .60), lanes=4, rows=2, seed=55, thick=.10); lay("*FrontUpper", s, True, seed=55, load=((0, 1), (.35, .80), (.7, .58), (1, .3)))
    s = Stroke([(1.30, -.70, 2.8), (1.42, -1.40, 3.66), (1.44, -2.45, 3.80), (1.44, -3.5, 3.46), (1.44, -4.7, 3.20)], (0, .1, 1), [.42, .80, .80, .70, .66], X, arch=.12, body=(0, .46), lanes=5, rows=2, long=(.45, 1), seed=57, thick=.10); lay("*HindUpper", s, True, seed=57, load=((0, 1), (.3, .78), (.6, .64), (1, .35)))
    s = Stroke([(1.28, -1.10, 2.55), (1.34, -1.70, 1.84), (1.36, -2.45, 1.26), (1.34, -3.2, 1.05)], (0, .72, -.69), [.36, .40, .40, .40], X, body=(0, .52), lanes=3, rows=2, bits=1, seed=59, thick=.09); lay("*HindLower", s, True, seed=58, load=((0, 1), (1, .4)))
    claw_ = lambda x, y, w: sum((mesh.spike((x + i * .82 * w, y + .84 + .1 * (1 - abs(i)), .15), (x + i * .98 * w, y + 1.34 + .1 * (1 - abs(i)), .02), .12, 4) for i in (-1, 0, 1)), None)
    for n, x, y, w in (("*FrontPaw", .98, 1.10, .52), ("*HindPaw", .96, -1.70, .50)):
        m = paw(x, y, w); D(n, m, washed(m, seed=61, load=.93)); D(n, claw_(x, y, w), "bone")
    m = limb([(.94, -2.17, 1.26, .30, .34), (.94, -2.05, .74, .32, .40), (.95, -1.85, .30, .34, .42)]); D("*HindPaw", m, washed(m, flow=Z, seed=62, load=.22))

    # ---- tail: one flick of the brush
    s = Stroke([(0, -2.45, 4.24), (0, -2.95, 4.64), (0, -3.55, 4.94), (0, -4.3, 5.04)], (.5, 0, .87), [.24, .46, .50, .16], (.87, 0, -.5), body=(0, 1), lanes=2, rows=4, seed=71, thick=.115); lay("Tail", s, seed=71, load=((0, 1), (1, .8)))
    s = Stroke([(.03, -3.30, 4.88), (.03, -4.1, 5.08), (.03, -4.9, 4.98), (.03, -5.8, 4.56)], (.5, 0, .87), [.44, .64, .66, .66], (.87, 0, -.5), body=(0, .38), lanes=4, rows=2, seed=72, thick=.10); lay("TailTip", s, seed=72, load=((0, 1), (1, .4)))
    rig.layers = [moves.strokes]
    B("Tail", mesh.box((0, -2.65, 4.38), (.34, .40, .34)), pin); B("TailTip", mesh.box((.02, -3.50, 4.90), (.16, .28, .24)), pin)
    return cr.fill()
