"""Snuffwing: a fat wax moth that crawls low on six wire legs under two tall ragged wings, shut above its back like one torn sail.  Inside each wing sleeps a face."""
from kit import *
from waxwork import *
from wings import *
import mothmoves

HINGE, WROOT = v(.92, .20, 3.18), v(.95, .20, 3.58)                                          # the two hinges of the right wing
LEGS = dict(Front=((1.05, 1.45, 2.05), (2.55, 2.75, 3.55), (3.35, 3.95, .62)), Mid=((1.25, .15, 1.95), (2.95, .05, 3.70), (3.72, -.20, .62)), Hind=((1.05, -1.05, 1.95), (2.75, -2.55, 3.50), (3.45, -4.05, .62)))
FEEL = [v(.42, 3.05, 3.05), v(.95, 3.70, 4.35), v(1.75, 4.55, 5.05), v(2.45, 5.35, 4.70), v(2.72, 5.90, 3.45), v(2.62, 6.20, 1.95), v(2.30, 6.25, .42)]; FMI = 3      # shaft of the right feeler, FMI: its halfway joint
HEAD = v(0, 2.95, 2.20)


def rig_():
    g = Rig("multi", 13.4); g.size = dict(height=13.4, body=2.4, reach=4.2, hips=1.2, knee=3.6, thin=1.0, head=1.2)
    g.add("Root", None, (0, .2, 2.30), "Body", dict(x=(-60, 60), y=(-180, 180), z=(-60, 60)), r=1.1)
    g.add("Abdomen", "Root", (0, -1.05, 2.15), limits=dict(x=(-30, 30), y=(-30, 30), z=(-20, 20)), r=1.0)
    g.add("Tail", "Abdomen", (0, -3.45, 1.70), limits=dict(x=(-35, 35), y=(-35, 35), z=(-20, 20)), r=.85)
    g.add("Head", "Root", (0, 1.95, 2.35), limits=dict(x=(-45, 50), y=(-40, 40), z=(-35, 35)), r=.70); g.heads.append(dict(neck=None, head="Head", jaw=None, lag=0.0, side=1))
    for s, n in ((-1, "Left"), (1, "Right")):
        m = v(s, 1, 1)
        g.add(n + "Feeler", "Head", FEEL[0] * m, limits=dict(x=(-95, 95), y=(-80, 80), z=(-70, 70)), r=.24); g.add(n + "FeelerTip", n + "Feeler", FEEL[FMI] * m, limits=dict(x=(-110, 110), y=(-60, 60), z=(-60, 60)), r=.18)
        g.add(n + "Hinge", "Root", HINGE * m, limits=dict(x=(-20, 20), y=(-110, 110), z=(-30, 30)), r=.42); g.add(n + "Wing", n + "Hinge", WROOT * m, limits=dict(x=(-105, 45), y=(-20, 20), z=(-125, 125)), r=.32)
        g.arms.append(dict(side=s, sh=n + "Hinge", el=n + "Wing", wr=n + "Wing", hand=n + "Wing", lag=0.0, gain=1.0, splay=0.0))
        for k, (h, kn, a) in LEGS.items(): add_leg(g, n + k, "Root", v(*h) * m, v(*kn) * m, v(*a) * m, (.30, .24, .16), .15, "Foot", phase={"Front": .0, "Mid": .5, "Hind": .0}[k] + (.5 if s < 0 else 0))
    for l in g.legs: l["phase"] %= 1
    return g


# ------------------------------------------------------------------ body
EYE = (.70, .50, .14)


def skull(P):
    s = sym(P); d = ellipsoid(P, HEAD, (1.0, .98, .92)); d = smin(d, capsule(P, (0, 1.8, 2.35), HEAD, .82, .9), .3)
    d = smin(d, ellipsoid(P, HEAD + v(0, .78, -.42), (.42, .42, .52), rot(-14, 0, 0)), .30)  # drooping nose
    d = smin(d, ellipsoid(s, HEAD + v(.55, .52, -.58), (.36, .36, .42)), .25)                # hanging cheeks
    e = HEAD + v(*EYE); d = sub(d, sphere(s, e, .52), .10); lid = smax(np.abs(sphere(s, e, .55)) - .085, -(s - e.astype(F)) @ unit(v(.42, .25, 1)).astype(F) + .10, .05); return smin(d, lid, .10)      # lids that hang low at the outer end


def thorax(P):
    d = ellipsoid(P, (0, .35, 2.35), (1.66, 1.95, 1.42), rot(6, 0, 0)); d = smin(d, ellipsoid(P, (0, 1.35, 2.45), (1.32, 1.05, 1.22)), .35)
    d = smin(d, ellipsoid(sym(P), (.95, .15, 3.05), (.55, 1.05, .60)), .30)                  # shoulders of the wings
    return d


def rings(P, a, b, r, seams, amp):
    """A fat body of soft folds: a bent tube whose thickness swells between the seams.  r(t) radius, seams: where the folds are (0..1)."""
    S = spline([a, *b], 6).astype(F); n = len(S); best = np.full(len(P), 9e9, F); T = np.zeros(len(P), F)
    for i in range(n - 1):
        ab = S[i + 1] - S[i]; u = np.clip((P - S[i]) @ ab / (ab @ ab), 0, 1); d = length(P - S[i] - u[:, None] * ab); w = d < best; best = np.where(w, d, best); T = np.where(w, (i + u) / (n - 1), T)
    fold = np.minimum.reduce([np.abs(T - s) for s in seams]); return best - r(T) - amp * np.clip(1 - np.exp(-(fold / .035) ** 2), 0, 1) + amp, T


ABD = [v(0, -.75, 2.25), v(0, -2.2, 2.10), v(.05, -3.6, 1.62), v(.10, -4.8, 1.05), v(.12, -5.85, .62)]
ARAD = lambda t: F(np.interp(t, (0, .18, .40, .62, .82, .94, 1), (1.25, 1.84, 1.92, 1.52, .98, .62, .32)))
SEAMS = (.16, .31, .455, .60, .73, .85, .95)


def abdomen(P): d, t = rings(P * v(1, 1, 1), ABD[0], ABD[1:], ARAD, SEAMS, .17); return d * F(.9), t


def make():
    rig = rig_(); st = style("waxworks"); right, left = Wing(1), Wing(-1)
    cr = Creature("Snuffwing", rig, st, kind="boss", asym="its LEFT wing has lost the tip and has the larger hole; the RIGHT wing is whole", clips=mothmoves.CLIPS, hero=dict(clip="clap", t=1.45, yaw=-14, pitch=5, attack="clap"), seed=4)
    ivory = waxy("#e2d2a6", "#a06c33", "#fbf3d8", soot=.10, under=.35, seed=2); inside = waxy("#ecdcb0", "#b87a38", "#fff6dc", soot=.0, under=.2, seed=9); tallow = waxy("#c99a4c", "#6d3b14", "#f0d08a", soot=.12, seed=5); umber = waxy("#6b4322", "#2a160a", "#a9743c", soot=.10, seed=7); fur = waxy("#e8d8ae", "#8c5a28", "#fff5d8", soot=.05, seed=12); faceW = waxy("#efdfb6", "#9c5e26", "#fff8e2", soot=.0, under=.15, seed=15)
    wire = ("metal", dict(base="#54463b", rusty=.55)); dark = ("plain", dict(base="#1c110a"))

    # --- wings
    for w, n in ((right, "Right"), (left, "Left")):
        cr.add(n + "Wing", w.sheet, w.paint(ivory, inside, 3 if w.side > 0 else 8), tris=2150, crease=50)
        cr.add("Wax_%sFace" % n, lambda P, w=w: w.mask(P, *((0.0, 4) if w.side > 0 else (1.0, -5))), w.face_paint(faceW, w.paint(ivory, inside, 3 if w.side > 0 else 8)), on=n + "Wing", tris=1150)
        k = knob(HINGE * v(w.side, 1, 1), WROOT * v(w.side, 1, 1)); cr.add(n + "Hinge", k, tallow); cr.add(n + "Hinge", mesh.ring((HINGE + WROOT) / 2 * v(w.side, 1, 1), .47, .10, axis=(0, 0, 1), n=12, m=5), wire)

    # --- body
    cr.add("Body", lambda P: thorax(P) + lumps(P, 3, .06, .7), umber, detail=1.0)
    for x, y, h, f in STUBS: cr.add("Body", mesh.candle((x, y, 3.35), .30 + h, .17, 7, wick=False), ivory)
    slot = lambda P: ellipsoid(P, (0, .10, 3.75), (.72, 1.75, .85))                          # room for the candles
    tier = lambda z0, drop, n, sd, t: coat(thorax, lambda P: tongues(P, (0, .55, 2.4), z0, drop, n, sd, 1.5), t, .10, .10)
    r1, r2, r3 = tier(2.35, 1.05, 13, 3, .16), tier(2.95, .95, 12, 5, .34), tier(3.35, .80, 10, 2, .50)
    cr.add("Armor_Ruff", lambda P: smax(sub(smin(smin(r1(P), r2(P), .06), r3(P), .06), slot(P), .10), np.maximum(-.55 - P[:, 1] + .3 * np.sin(P[:, 2] * 5), P[:, 1] - 2.25), .12), blend(fur, waxy("#cfa869", "#7b4a20", "#f4deab", soot=.05, seed=13), lambda P, N, c: step(-.04, .06, smin(r2(P), r3(P), .05) - r1(P))), on="Body", detail=1.5)
    cr.add("Abdomen", lambda P: smax(abdomen(P)[0], -(P[:, 1] + 3.62), .10), bands(tallow, umber), detail=1.1)
    sad = lambda P: abdomen(P)[0]; s1, s2 = coat(sad, lambda P: tongues(P, (0, -1.7, 2.3), 3.15, 1.0, 9, 4, 1.8), .13, .10, .10), runs(sad, [((1.1, -1.5, 3.5), 1.7, .22), ((-1.1, -1.2, 3.5), 2.1, .24), ((-1.2, -2.4, 3.3), 1.4, .20), ((1.2, -2.6, 3.2), 1.9, .22), ((.2, -3.0, 3.6), .6, .2)], hangs=.2)
    cr.add("Abdomen", lambda P: smax(smin(s1(P), s2(P), .2), np.maximum(P[:, 1] + .55, -P[:, 1] - 3.45), .12), fur, detail=1.0)
    cr.add("Tail", lambda P: smax(abdomen(P)[0], P[:, 1] + 3.28, .10), bands(tallow, umber))
    cr.add("Weak_Back", lambda P: ellipsoid(P, (0, .12, 3.42), (.70, 1.55, .36)) + lumps(P, 4, .05, 1.6), ("glow", dict(hot="#fff2ae", mid="#ffb02e", cool="#ee6a12")), on="Body")
    fl, fp = flames([((x, y, 3.62 + h), (0, 0, 1), f, .20) for x, y, h, f in STUBS], 7); cr.add("Glow_Candles", fl, fp, on="Body")

    # --- head: a sad, heavy face with a coiled wire tongue
    pour, new = poured(skull, lambda P: 2.72 + .55 * np.abs(P[:, 0]) + .10 * np.sin(P[:, 0] * 9), [((.10, 3.55, 2.95), 1.35, .20), ((-.30, 3.45, 3.0), .75, .17), ((1.02, 3.0, 2.8), 1.1, .18), ((-1.02, 2.9, 2.8), 1.5, .20), ((-.85, 2.4, 2.9), 1.0, .18), ((.8, 2.3, 2.9), 1.3, .18)], .12, .06, .10)
    cr.add("Head", pour, blend(waxy("#7d4d26", "#2f190c", "#c08c50", soot=.10, seed=3), fur, new), detail=2.2)
    eyes, look_ = irises([(HEAD + v(s * EYE[0], EYE[1], EYE[2]), .47, v(s * .50, .85, -.05)) for s in (-1, 1)], pupil=0); cr.add("Glow_Eyes", eyes, look_, on="Head")
    c = v(0, 4.10, 1.02); cr.add("Head", mesh.sweep([v(0, 3.72, 1.62), v(0, 4.02, 1.62)] + [c + v(0, math.sin(a), math.cos(a)) * (.52 - .053 * a) for a in np.linspace(.35, 8.2, 15)], [.12, .11] + list(np.linspace(.10, .055, 15)), 5), wire)

    # --- feelers
    up, lo = FEEL[:FMI + 1], FEEL[FMI:]; cr.pair("*Feeler", lambda P: curve(P, up, [.28, .21, .18, .19]), tallow); cr.pair("*FeelerTip", lambda P: curve(P, lo, [.20, .17, .15, .12]), tallow)
    S = spline(FEEL, 8); at = lambda t: S[int(round(t * (len(S) - 1)))]
    for i, t in enumerate(np.linspace(.17, .985, 15)):
        p = at(t); d = tooth_dir(t); L = 1.45 * math.sin(math.pi * min(.18 + .74 * (t - .17) / .8, 1)) ** .7; part = "*Feeler" if t < FMI / (len(FEEL) - 1) else "*FeelerTip"
        cr.pair(part, mesh.sweep([p, p + d * L * .55 + v(0, 0, -.06), p + d * L + v(0, 0, -.22)], [.085, .07, .035], 5), wire)

    # --- legs
    for k, (h, kn, a) in LEGS.items():
        h, kn, a = v(*h), v(*kn), v(*a); out = unit(v(a[0] - h[0], a[1] - h[1], 0)); m = (h + kn) / 2 + v(0, 0, .22)
        cr.pair("*%sUpper" % k, lambda P, h=h, m=m, kn=kn: curve(P, [h, m, kn], [.36, .24, .27]), tallow)
        cr.pair("*%sLower" % k, mesh.sweep(spline([kn, (kn + a) / 2 + out * .22 + v(0, 0, .15), a], 3), .14, 6), wire); cr.pair("*%sLower" % k, lambda P, kn=kn: sphere(P, kn, .30), tallow)
        cr.pair("*%sFoot" % k, mesh.sweep([a + v(0, 0, .1), a - v(0, 0, .28), a + out * .10 - v(0, 0, .50), a + out * .38 - v(0, 0, .52), a + out * .62 - v(0, 0, .30)], .10, 6), wire); cr.pair("*%sFoot" % k, lambda P, a=a: sphere(P, a, .20), tallow)
    return cr


STUBS = [(0, .95, .22, .75), (.08, .25, .55, .95), (-.06, -.45, .30, .80)]
def tooth_dir(t): return unit(v(-.35, -.9, -.35) * max(t - .35, 0) * 2 + v(.15, .25, -1) * max(.8 - t, 0))
def knob(a, b): return lambda P: smin(sphere(P, a, .50), sphere(P, b, .44), .2)


def bands(a, b): return blend(a, b, lambda P, N, c: step(.06, .02, np.minimum.reduce([np.abs(abdomen(P)[1] - s - .03) for s in SEAMS]) - .012))
