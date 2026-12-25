"""Taperback: a long, flat wax snail whose shell is one ivory taper wound into a steep, narrow spire that leans back over its tail.  It creeps on six overlapping slabs of poured wax."""
from kit import *
from waxwork import *
import taper as tp
import snailmoves

# ------------------------------------------------------------------ where everything lies: y along the body, z up
FORE, HEAD, TAIL = v(0, 2.15, 1.72), v(0, 4.55, 1.95), v(0, -4.35, 1.42)                      # hinges of the front third, the head and the tail
YS = (-8.35, -7.4, -6.0, -4.35, -2.4, -.4, 2.15, 4.0, 5.2)
WID, HIG, MID = (.18, .60, 1.12, 1.56, 1.86, 1.96, 1.78, 1.52, 1.40), (.16, .34, .56, .80, 1.02, 1.12, 1.02, .92, .84), (.80, .96, 1.18, 1.44, 1.68, 1.78, 1.74, 1.84, 1.96)
width, high, mid = (lambda y, a=a: smooth_interp(np.asarray(y, F), YS, a) for a in (WID, HIG, MID))
SLABS = [(4.85, 1.72, 1.72), (2.62, 1.62, 2.44), (.35, 1.62, 2.66), (-1.95, 1.62, 2.54), (-4.25, 1.62, 2.10), (-6.55, 1.80, 1.36)]      # middle, half length, half width; front to back
ANKLE, HIPZ = .50, 2.05


def rig_():
    g = Rig("multi", 12.3); g.size = dict(height=12.3, body=1.9, reach=2.6, hips=1.0, knee=1.4, thin=1.0, head=1.3)
    g.add("Root", None, (0, -.6, 1.75), "Body", dict(x=(-60, 60), y=(-180, 180), z=(-60, 60)), r=1.0)
    g.add("Fore", "Root", FORE, limits=dict(x=(-30, 75), y=(-30, 30), z=(-25, 25)), r=.85); g.add("Head", "Fore", HEAD, limits=dict(x=(-70, 50), y=(-45, 45), z=(-30, 30)), r=.70); g.heads.append(dict(neck=None, head="Head", jaw=None, lag=0.0, side=1))
    g.add("Tail", "Root", TAIL, limits=dict(x=(-25, 25), y=(-25, 25), z=(-20, 20)), r=.66)
    g.add("RightStalk", "Head", STALK_R[0], limits=dict(x=(-80, 60), y=(-60, 60), z=(-60, 60)), r=.26); g.add("LeftStalk", "Head", STALK_L[0], limits=dict(x=(-80, 60), y=(-60, 60), z=(-60, 60)), r=.26)
    g.add("Shell", "Root", tp.BASE, limits=dict(x=(-110, 80), y=(-80, 80), z=(-120, 120)), r=.9); free = dict(x=(-180, 180), y=(-90, 90), z=(-180, 180))
    for i in range(tp.N): g.add("Taper%d" % (i + 1), "Taper%d" % i if i else "Shell", tp.JOINTS[i], limits=free, r=tp.RAD[i] * .8)
    e = tp.JOINTS[-1] + unit(tp.JOINTS[-1] - tp.JOINTS[-2]) * .40; g.add("Flame", "Taper%d" % tp.N, e, part="Glow_Flame", limits=dict(x=(-720, 720), y=(-360, 360), z=(-720, 720)), r=.05, open=True)
    g.arms.append(dict(side=1, sh="Shell", el="Taper1", wr="Taper2", hand="Taper2", lag=0.0, gain=1.0, splay=0.0))
    for i, (y, l, w) in enumerate(SLABS):
        par = "Fore" if i < 2 else "Tail" if i == 5 else "Root"; hz = float(min(HIPZ, mid(np.array([y]))[0] + .12)); L = (1.12, 1.12, 1.12, 1.12, .92, .72)[i]; k = math.sqrt(max(L ** 2 - ((hz - ANKLE) / 2) ** 2, .05)); add_leg(g, "Slab%d" % (i + 1), par, (0, y, hz), (0, y - k, (hz + ANKLE) / 2), (0, y, ANKLE), (.16, .16, .20), .3, "Sole", phase=(i * .5 + .17 * (i // 2)) % 1, hinge=(1, 0, 0))
    return g


STALK_R = [v(.72, 5.35, 2.50), v(1.02, 5.60, 3.55), v(1.24, 5.72, 4.60), v(1.62, 5.95, 5.55)]; STALK_L = [v(-.72, 5.35, 2.50), v(-1.12, 5.50, 3.35), v(-1.72, 5.95, 3.78), v(-2.22, 6.55, 3.38), v(-2.36, 6.90, 2.62)]


# ------------------------------------------------------------------ body
def slug(P, front=None, back=None):
    """The long body as one swelling tube with a flared, wavy hem.  front, back: hinges where it ends in a round knuckle, so that it can bend there without a gap."""
    y = P[:, 1]; yc = np.clip(y, -9 if back is None else back[1], 9 if front is None else front[1]); w, h, m = width(yc), high(yc), mid(yc); z = P[:, 2] - m; t = z / h
    x = P[:, 0] / (w * (1 + .34 * step(.10, -.85, t) - .05 * np.clip(t, 0, 1))); hem = 1 + .20 * step(0, -1, t) * np.sin(yc * 2.7 + 1.1 * np.sign(P[:, 0]) + .8 * np.sin(yc * 1.3)); r = np.sqrt((np.abs(x) ** 2.4 + ((z * z / (hem * hem) + (y - yc) ** 2) / (h * h)) ** 1.2) + 1e-9) ** (1 / 1.2); return (r - 1) * np.minimum(w, h) * .80


def folds(P, amp=.10, f=2.3): return amp * np.exp(-(np.sin(P[:, 1] * f * .5 + .65 * np.sin(P[:, 0] * .9) + .25 * P[:, 2] + .35 * np.sin(P[:, 1] * .8)) / .22) ** 2)


def ridge(P):
    """Lower edge of the ivory wax that lies along the back from the neck to the tail, in soft lobes."""
    y, s = P[:, 1], np.sign(P[:, 0]); return mid(y) + high(y) * (.62 + .17 * np.sin(2.6 * y + .9 * s) + .10 * np.sin(5.9 * y - 1.3 * s))


def slab(i):
    """A flat cake of poured wax with a rolled lip.  Its back edge lies on the front edge of the next one, like roof tiles."""
    y, l, w = SLABS[i]; n = 5 + i % 2
    def f(P):
        x, q = P[:, 0] / w, (P[:, 1] - y) / l; a = np.arctan2(q, x); edge = 1 + .040 * np.sin((2 * n + 1) * a + i * 1.7) + .035 * np.sin(5 * a + i * 2.9); r = (np.abs(x) ** 2.7 + np.abs(q) ** 2.7 + 1e-9) ** (1 / 2.7) / edge; d2 = (r - 1) * min(w, l) * .88; rd = .36
        up = .36 + .20 * np.clip(-q, -1, 1); lip = np.sqrt(np.maximum(d2 + rd, 0) ** 2 + (np.maximum(P[:, 2] - up, 0)) ** 2) - rd; lip = np.where(P[:, 2] < up, d2, lip)
        dish = .12 * np.exp(-((d2 + .62) / .2) ** 2); top = P[:, 2] - up - rd + dish; return smin(smax(lip, top, .08), ellipsoid(P, (0, y - .1, .35), (w * .72, l * .76, .98)), .14)
    return f


def hollow(P): return ellipsoid(P, (0, SLABS[0][0] - .32, -.02), (.98, .80, .30)) + lumps(P, 5, .05, 1.7)


def skull(P):
    s = sym(P); d = ellipsoid(P, (0, 5.55, 1.72), (1.52, 1.62, 1.02)); d = smin(d, slug(P, v(0, 5.4, 0), HEAD), .35)
    d = smin(d, ellipsoid(P, (0, 6.55, 1.62), (1.22, .88, .74)), .30)                          # blunt snout, one broad lump
    d = smin(d, capsule(P, (0, 5.0, 2.72), (0, 7.05, 2.12), .20, .28), .30)                    # ridge down the middle
    d = smin(d, capsule(s, STALK_R[0] - v(.05, 0, .25), STALK_R[0] + v(0, .02, .18), .52, .36), .25)      # collars of the stalks
    lipc = lambda t: v(1.30 * math.sin(t), 6.30 + 1.12 * math.cos(t), 1.42 - .10 * abs(math.sin(t))); d = smin(d, curve(P, [lipc(t) for t in np.radians((-100, -60, -25, 5, 35, 70, 100))], [.20, .30, .34, .36, .33, .30, .20]), .16)      # heavy upper lip
    return sub(d, ellipsoid(P, (0, 6.55, .92), (1.02, .80, .42)), .10)                         # the mouth behind it


def taperwax(i):
    """Ivory with a dark line along both sides where one turn lay on the next.  Unwound, the lines run on from piece to piece, so the taper does not look like a string of beads."""
    a, b = (tp.JOINTS[j].astype(F) for j in (i, i + 1)); ax = tp.AX[:, 2].astype(F); base = waxy("#f0e4c4", "#cda06a", "#fffcee", soot=0, under=0, seed=2, warm=[(tp.JOINTS[-1], 1.5, .55)])
    def paint(P, N, c):
        q = P - a; ab = b - a; n = q - np.clip(q @ ab / (ab @ ab), 0, 1)[:, None] * ab; t = np.abs(n @ ax) / np.maximum(length(n), 1e-5); w = F(1.0 if i < tp.N - 2 else 0.0); col = base(P, unit(n), dict(ao=c["ao"] * 0 + 1, cav=c["cav"] * 0, edge=c["edge"] * 0)); return mix(col, H_("#a8713a"), step(.80, .99, t) * .62 * w)
    return paint


def make():
    rig = rig_(); st = style("waxworks"); cr = Creature("Taperback", rig, st, kind="boss", asym="the lit end of the taper sticks out on its RIGHT; its LEFT eyestalk has melted and hangs", clips=snailmoves.CLIPS, hero=dict(clip="wave", t=2.45, yaw=-33, pitch=3, attack="lash"), seed=6)
    ivory = waxy("#efe2bd", "#c2925a", "#fffbe9", soot=0, under=.22, seed=2); spire = waxy("#f0e4c4", "#cda06a", "#fffcee", soot=0, under=.10, seed=2, warm=[(tp.JOINTS[-1], 1.5, .55), (tp.mid(tp.FREE), 1.2, .35)]); tallow = waxy("#e2b258", "#97561a", "#fbe3a2", soot=.05, under=.40, seed=5); honey = waxy("#b87027", "#5a2a0c", "#eebb66", soot=.08, seed=9); brass = ("verdigris", dict(base="#c9933a", amount=.14, shine="#ffe9a6")); wire = ("metal", dict(base="#54463b", rusty=.55)); molten = ("glow", dict(hot="#fff2ae", mid="#ffb02e", cool="#ee6a12"))

    # --- foot
    for i in range(6):
        n = "Slab%d" % (i + 1); f = slab(i); cr.add(n + "Sole", f if i else (lambda P, f=f: sub(f(P), hollow(P), .06)), honey if i else rim(honey, hollow, hot="#ffb04a", dark="#4a200a", reach=.25), tris=360 if i else 460)
        a, b, c = (rig.at(n + k) for k in ("Upper", "Lower", "Sole")); peg = lambda p, q: mesh.rod(p + unit(p - q) * .12, q + unit(q - p) * .12, .14, n=4); cr.add(n + "Upper", peg(a, b), wire, ball=False); cr.add(n + "Lower", peg(b, c), wire, ball=False)

    cr.add("Weak_Sole", lambda P: smax(ellipsoid(P, (0, SLABS[0][0] - .32, .24), (1.10, .92, .15)), .03 - P[:, 2], .02), molten, on="Slab1Sole", tris=90)

    # --- trunk, with ivory wax that ran down from the dish
    ax = tp.AX[:, 2].astype(F); trunk = lambda P: smin(slug(P, FORE, TAIL) + folds(P), capsule(P, tp.BASE - ax * 1.15, tp.BASE - ax * .35, 1.55, 1.40), .7)
    items = [((x, y, 3.4), L, r) for x, y, L, r in ((1.5, 1.0, 1.55, .24), (1.7, .2, 1.1, .20), (1.8, -.9, 1.7, .25), (1.7, -1.9, 1.1, .20), (1.4, -2.9, 1.35, .22), (-1.5, 1.1, 1.1, .21), (-1.7, .35, 1.7, .25), (-1.8, -.6, 1.2, .20), (-1.6, -3.0, 1.4, .22))]
    pour, new = poured(trunk, lambda P: np.minimum(2.55 + .16 * np.abs(P[:, 1] + .6) ** 1.5 + .12 * np.sin(P[:, 1] * 3.1 + np.sign(P[:, 0])), ridge(P)), items, .13, .07, .10, hangs=.12)
    hole = v(-2.02, -2.15, 1.72); melt = lambda P: ellipsoid(P, hole, (.62, .92, .56)) + lumps(P, 8, .08, 1.5)
    cr.add("Body", lambda P: sub(pour(P), melt(P), .10), blend(rim(tallow, melt, hot="#ffb04a", dark="#5a2a0c", reach=.3), ivory, new), tris=2100)
    cr.add("Glow_Flank", lambda P: ellipsoid(P, hole + v(.42, 0, 0), (.42, .84, .50)), molten, on="Body", tris=90)
    for y in (-2.62, -2.15, -1.68): cr.add("Body", mesh.sweep([v(-1.55, y, 2.35), v(-2.08, y + .04, 2.10), v(-2.24, y, 1.72), v(-2.14, y - .05, 1.32), v(-1.6, y, 1.05)], .055, 4), wire)
    for n, a, b, k in (("Fore", HEAD, FORE, 1050), ("Tail", TAIL, v(0, -7.75, 0), 560)):
        bare = lambda P, a=a, b=b: slug(P, a, b) + folds(P); over_ = coat(bare, ridge, .10, .05, .10); cr.add(n, lambda P, bare=bare, over_=over_: smin(bare(P), over_(P), .08), blend(tallow, ivory, lambda P, N, c, bare=bare, over_=over_: step(.10, -.05, over_(P) - bare(P))), tris=k)

    # --- head
    sk = lambda P: skull(P) + folds(P, .03, 3.4); top, fresh = poured(sk, lambda P: 2.30 + .16 * np.sin(P[:, 0] * 4 + P[:, 1] * 2) + .5 * np.clip(5.0 - P[:, 1], 0, 2), [((.35, 6.5, 2.4), .9, .17), ((-.55, 6.4, 2.4), 1.2, .19), ((1.25, 5.8, 2.2), 1.1, .19), ((-1.3, 5.6, 2.2), .8, .17)], .10, .05, .08)
    cr.add("Head", top, blend(tallow, ivory, fresh), tris=1500)
    for x, L, r in ((-1.02, .62, .15), (-.62, .88, .17), (-.20, .55, .15), (.24, .80, .17), (.66, .52, .14), (1.05, .74, .15)): cr.add("Head", mesh.drip((x, 6.30 + 1.12 * math.sqrt(max(1 - (x / 1.42) ** 2, 0)), 1.30), L * .98, r * .92, 7, 1.2), tallow, shadow=False, crease=80)
    cr.add("Head", lambda P: ellipsoid(P, (0, 6.40, .95), (.98, .70, .36)), "#1d0d06", tris=80)
    for s, pts in (("Right", STALK_R), ("Left", STALK_L)):
        rs = [.32, .23, .20, .26] if s == "Right" else [.32, .25, .20, .19, .26]; e = pts[-1]; look_ = unit(v(.25, 1, -.12)) if s == "Right" else unit(v(-.28, 1, -.55)); lidc = unit(v(.1, -.35, 1)) if s == "Right" else unit(v(.2, -.05, 1))
        def stalk(P, pts=pts, rs=rs, e=e, lidc=lidc, look_=look_): d = curve(P, pts, rs); cup = smax(np.abs(sphere(P, e, .56)) - .075, -((P - e) @ (lidc - look_ * .55).astype(F)) - .02, .05); return smin(d, smin(cup, sphere(P, e - look_ * .16, .44), .08), .14)
        cr.add(s + "Stalk", stalk, tallow, tris=420); eye, ep = irises([(e, .47, look_)], pupil=11); cr.add("Glow_%sEye" % s, eye, ep, on=s + "Stalk")
    cr.add("LeftStalk", mesh.sweep([STALK_L[1] + v(-.1, 0, .12), STALK_L[2] + v(-.02, -.12, .26), STALK_L[3] + v(-.12, -.05, .26), STALK_L[4] + v(-.35, -.1, .35)], .05, 4), wire)

    # --- shell in its candle dish
    Wd = tp.W; dish = mesh.lathe(Wd(0, 0, -.55), Wd(0, 0, .62), [(0, 1.3), (.16, 1.75), (.40, 2.34), (.82, 2.58), (1, 2.58), (1, 2.44), (.60, 2.20), (.46, 0)], 20); cr.add("Dish", dish, brass, on="Shell", crease=50)
    a0 = 200; hub = Wd(2.55 * math.cos(math.radians(a0)), 2.55 * math.sin(math.radians(a0)), .40); out = unit(hub - Wd(0, 0, .40)); cr.add("Dish", mesh.ring(hub + out * .62, .66, .13, axis=np.cross(out, tp.AX[:, 2]), n=12, m=5), brass)
    cr.add("Shell", tp.whorls(18, 6), spire, crease=75); cr.add("Dish", mesh.ring(tp.W(0, 0, .56), 2.55, .12, axis=tp.AX[:, 2], n=20, m=4), brass)
    def spill(P):
        d = None
        for a, L, r in ((34, .75, .19), (70, 1.0, .18), (104, 1.45, .21), (146, .9, .18), (242, .7, .18), (300, .45, .17), (336, .55, .18), (4, .50, .17)):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); p = [Wd(1.9 * c, 1.9 * s, .52), Wd(2.35 * c, 2.35 * s, .70), Wd(2.66 * c, 2.66 * s, .60)]; p += [p[-1] + v(.05 * c, .05 * s, -L * .55), p[-1] + v(.04 * c, 0, -L)]; e = curve(P, p, [r * 1.5, r * 1.3, r, r * .75, r * 1.2]); d = e if d is None else smin(d, e, .12)
        q = local(P, Wd(0, 0, .50), tp.AX); return smin(d, np.sqrt((np.hypot(q[:, 0], q[:, 1]) - 1.95) ** 2 + (q[:, 2] * 1.5) ** 2) - .30, .16)
    cr.add("Dish", spill, ivory, tris=1000)
    for i in range(tp.N): cr.add("Taper%d" % (i + 1), tp.piece(i), taperwax(i), crease=70)
    tip, d = tp.JOINTS[-1], unit(tp.JOINTS[-1] - tp.JOINTS[-2]); last = "Taper%d" % tp.N; cr.add(last, mesh.rod(tip, tip + d * .48, .055, n=4), "#1c110a"); fl, fp = flames([(rig.at("Flame") - v(0, 0, .10), (0, 0, 1), 1.25, .31)], 8); cr.add("Glow_Flame", fl, fp, ball=False)
    cr.add("Weak_Stump", lambda P: ellipsoid(P, Wd(0, 0, tp.height(tp.FREE) - .12), (.86, .86, .44), tp.AX), molten, on="Shell", tris=110)
    return cr
