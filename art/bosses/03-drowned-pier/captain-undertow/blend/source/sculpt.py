"""Captain Undertow: a drowned giant on the end of his own mooring.  The sea has grown on his back and is still about to break over him: a wave of barnacled crust that curls forward above his cap.
He leans into every step, because behind him, on six links of chain, comes a bell buoy as heavy as he is."""
from kit import *
from towlib import *
import mesh as M
from acts import make_clips

# ---------------------------------------------------------------- key places (Blender axes, studs; x > 0 is his right)
HIP, WAIST, NK = A(0, -.75, 4.30), A(0, -.40, 5.50), A(0, 2.30, 8.55); HC = A(0, 3.10, 8.98)
SH = {1: A(2.15, 1.25, 8.30), -1: A(-2.15, 1.45, 8.25)}; EL = {1: A(3.05, -.60, 7.00), -1: A(-3.20, 1.75, 6.05)}; WR = {1: A(2.55, -2.60, 5.90), -1: A(-3.05, 3.00, 4.12)}
LH = {1: A(1.05, -.75, 4.0), -1: A(-1.05, -.65, 4.0)}; LK = {1: A(1.30, -.35, 1.92), -1: A(-1.35, 1.30, 3.02)}; LA = {1: A(1.25, -2.30, .95), -1: A(-1.30, 1.20, .95)}
FIST = {s: WR[s] + unit(WR[s] - EL[s]) * .62 for s in (1, -1)}; BEARD, HOOK = A(0, 3.60, 8.15), A(.12, 2.36, 5.34); TAIL = {1: A(.72, -1.72, 5.00), -1: A(-.72, -1.72, 5.00)}
# the buoy: its own axes are z up the tower and y towards the chain; it leans back against the pull
BASE = A(1.30, -7.70, 0); _d = FIST[1] - BASE; LEAN = 11.0; R0 = Rz(np.degrees(np.arctan2(-_d[0], _d[1]))) @ Rx(LEAN); HULL = [(0, 0), (1.15, 0), (1.80, .28), (2.05, .74), (2.05, 1.06), (1.74, 1.42), (1.05, 1.60), (0, 1.66)]
SKIN = np.array([[r * cs(a), r * sn(a), z] for r, z in HULL[1:6] for a in np.linspace(0, 2 * pi, 40, endpoint=False)] + [[.66 * cs(a), .66 * sn(a), z] for z in (4.75, 5.75) for a in np.linspace(0, 2 * pi, 12, endpoint=False)] + [[0, 0, 6.35]]); BASE[2] = -(SKIN @ R0.T)[:, 2].min()
EYE, BELL = A(0, 2.32, .92), A(0, 0, 4.42); buoy = lambda q: BASE + R0 @ np.asarray(q, float); START = FIST[1] + unit(buoy(EYE) - FIST[1]) * .20; NL = 6
LINKS = [START + (buoy(EYE) - START) * i / NL + A(0, 0, -.30 * sn(pi * i / NL)) for i in range(NL + 1)]

# ---------------------------------------------------------------- the wave on his back: a thick sheet along a curl in the plane x = 0
CURL = [(-1.05, 4.75, .55, 1.30), (-1.72, 6.5, .80, 1.85), (-1.66, 8.6, .95, 2.32), (-.80, 10.60, .92, 2.55), (.80, 11.92, .74, 2.60), (2.50, 12.30, .54, 2.42), (3.90, 11.84, .37, 2.02), (4.62, 11.02, .22, 1.46)]
_c = spline(np.array([(0, y, z) for y, z, _, _ in CURL]), 6)[:, 1:].astype(F); _s = np.linspace(0, len(CURL) - 1, len(_c)); _r, _w = (np.interp(_s, range(len(CURL)), [q[k] for q in CURL]).astype(F) for k in (2, 3)); _S = (_s / _s[-1]).astype(F)


def curl(P):
    P = np.stack([P[:, 0], P[:, 1] + .05 * P[:, 0] ** 2, P[:, 2] + .115 * P[:, 0] ** 2 * step(6.0, 10.5, P[:, 2])], 1).astype(F)        # the edges hang lower and further back than the middle
    return curl_(P)


def curl_(P):
    """-> distance to the curl line in the plane, how far along it (0 at the belt, 1 at the lip), radius and half width there, and on which side (positive: under the wave)"""
    a, ab = _c[:-1], _c[1:] - _c[:-1]; L2 = (ab ** 2).sum(1); out = []
    for i in range(0, len(P), 60000):
        q = P[i:i + 60000, 1:3]; t = np.clip(((q[:, None] - a) * ab).sum(2) / L2, 0, 1); e = q[:, None] - a - t[..., None] * ab; dd = (e ** 2).sum(2); k = dd.argmin(1); j = np.arange(len(q)); u = t[j, k]; f = lambda X: X[k] + (X[k + 1] - X[k]) * u; out.append(np.stack([np.sqrt(dd[j, k]), f(_S), f(_r), f(_w), ab[k, 1] * e[j, k, 0] - ab[k, 0] * e[j, k, 1]], 1))
    return np.concatenate(out).T


def wave(P):
    d, s, r, w, side = curl(P); w = w * (1 + .045 * np.sin(s * 34 + 1.5 * np.sign(P[:, 0])) * step(.45, .8, s)); return (np.hypot(np.maximum(np.abs(P[:, 0]) - (w - r), 0), d) - r + .05 * np.sin(P[:, 0] * 5.2 + 2.2 * s) * step(.15, .5, s)).astype(F)


def crest(x, s):
    """Point on the curl: x across, s along (1 at the lip)."""
    y, z = (float(np.interp(s, _S, _c[:, k])) for k in (0, 1)); return A(x, y - .05 * x * x, z - .115 * x * x * float(step(6.0, 10.5, z)))


def claws():
    """Claws of foam that hang from the lip and curl back under it, the way a breaking wave is drawn."""
    rnd = np.random.default_rng(11); out = None; w1 = 1.40
    spots = [(x + rnd.uniform(-.06, .06), 1.0, L) for x, L in zip(np.linspace(-w1, w1, 9), (.95, .62, 1.05, .55, .72, .50, .98, .66, 1.10))] + [(sd * float(np.interp(q, _S, _w)) * .97, q, L) for sd in (-1, 1) for q, L in ((.66, .75), (.77, 1.0), (.88, .80))]
    for x, q, L in spots: a = crest(x, q); o = np.sign(x) * (.10 + .25 * (q < .99)); out = M.sweep([a + A(0, -.06, .14), a + A(o * .7, .22, -.16 * L), a + A(o * 1.1, .22, -.55 * L), a + A(o * .6, -.10, -.98 * L)], [.27, .23, .15, 0], 5) + out
    return out


def foam_spots(n=66, seed=4):
    """Where the foam sits: along both edges of the curl and thickest at the lip.  -> (point, radius)"""
    rnd = np.random.default_rng(seed); out = []
    for i in range(n):
        lip = i < n * .46; s = 1.0 if lip else rnd.uniform(.50, .99); y, z = (np.interp(s, _S, _c[:, k]) for k in (0, 1)); w = float(np.interp(s, _S, _w)); r = float(np.interp(s, _S, _r)); x = rnd.uniform(-1, 1) * w * .96 if lip else rnd.choice([-1, 1]) * (w - r * .35); q = A(x, y + rnd.normal() * .10 - .05 * x * x, z + rnd.normal() * .12 + (0 if lip else rnd.uniform(-.5, .6) * r) - .115 * x * x * float(step(6.0, 10.5, z))); out.append((q, rnd.uniform(.12, .25) * (.75 + .5 * s)))
    return out


FOAM = foam_spots(); _fp, _fr = np.array([q for q, _ in FOAM], F), np.array([r for _, r in FOAM], F)


def foam(P):
    out = []
    for i in range(0, len(P), 40000): out.append((np.linalg.norm(P[i:i + 40000, None] - _fp[None], axis=2) - _fr[None]).min(1))
    return np.concatenate(out)


def build_rig():
    r = Rig("biped", 12.6); r.size.update(height=12.6, head=1.3, torso=(5.5, 8.6), shoulders=2.2, bulk=1.2, hunch=.8, H=12.6)
    r.add("Root", None, HIP, "LowerTorso", dict(x=(-110, 60), y=(-180, 180), z=(-100, 100)), r=1.3)
    r.add("Waist", "Root", WAIST, "UpperTorso", dict(x=(-60, 62), y=(-62, 62), z=(-45, 45)), r=1.4); r.add("Neck", "Waist", NK, "Head", dict(x=(-45, 40), y=(-50, 50), z=(-35, 35)), r=.75)
    r.heads = [dict(neck=None, head="Neck", jaw=None, lag=0.0, side=1)]; wide = dict(x=(-720, 720), y=(-720, 720), z=(-720, 720))
    for s, n in ((-1, "Left"), (1, "Right")):
        for j, p, q, rr in (("UpperArm", "Waist", SH, .80), ("LowerArm", n + "UpperArm", EL, .60), ("Hand", n + "LowerArm", WR, .45)): r.add(n + j, p, q[s], limits=dict(wide), r=rr)
        r.arms.append(dict(side=s, sh=n + "UpperArm", el=n + "LowerArm", wr=n + "Hand", hand=n + "Hand", lag=0.0, gain=1.0, splay=0.0))
        add_leg(r, n, "Root", LH[s], LK[s], LA[s], (.85, .70, .55), 1.75, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5, hinge=(1, 0, 0)); r.limit(n + "UpperLeg", x=(-140, 140), z=(-80, 80)); r.limit(n + "LowerLeg", x=(-160, 100)); r.limit(n + "Foot", x=(-125, 125))
        r.add(n + "Tail", "Root", TAIL[s], limits=dict(x=(-85, 85), y=(-30, 30), z=(-45, 45)), r=.25, dangle=dict(stiff=1.1, damp=.25, hang=.55, max=70))
    r.add("Beard", "Neck", BEARD, limits=dict(x=(-60, 60), y=(-30, 30), z=(-50, 50)), r=.30, dangle=dict(stiff=1.5, damp=.25, hang=.65, max=45, clear=False)); r.add("Lantern", "Waist", HOOK, limits=dict(x=(-85, 85), y=(-40, 40), z=(-70, 70)), r=.10, dangle=dict(stiff=1.0, damp=.10, hang=0, max=80))
    r.rope("Chain", "RightHand", LINKS, r=.12); free = {k: (-1440, 1440) for k in "xyz"}; [r.limit(j, **free) for j in r.ropes[-1]["joints"]]; r.add("Buoy", "Chain%d" % NL, buoy(EYE), limits=dict(free), r=.12, dangle=dict(rope=True, clear=False)); r.add("Bell", "Buoy", buoy(BELL), limits=dict(free), r=.10, dangle=dict(rope=True, clear=False))
    q = r.ropes[-1]; q["links"] = list(q["joints"]); q["joints"] = q["joints"] + ["Buoy", "Bell"]
    r.tow = Tow(START, BASE, R0, EYE, SKIN, BELL, hip=[("LowerTorso", HIP, 1.9), ("UpperTorso", A(0, .4, 7.4), 2.5), ("RightFoot", LA[1], .7)]); motion.drag = r.tow; return r


PATCHES = [(A(1.55, 1.95, 6.55), A(.62, .75, .1), .42, .36, "#4d5f6e"), (A(-2.95, .75, 7.35), A(-1, -.1, .1), .40, .48, "#5a5648"), (A(1.95, -.35, 3.2), A(1, .1, 0), .44, .40, "#53506a"), (A(-1.55, .95, 3.7), A(-.35, .9, .3), .40, .34, "#4d5f6e")]          # where he has been mended, which way that spot faces, half sizes, cloth


def patch(P, o, n):
    """-> depth, across and up, measured from the middle of a patch"""
    n = unit(np.asarray(n, float)); x = unit(np.cross(A(0, 0, 1), n)); x = unit(x + .12 * np.cross(n, x)); y = np.cross(n, x); q = P - np.asarray(o, float).astype(F); return q @ n.astype(F), q @ x.astype(F), q @ y.astype(F)


def paints():
    st = style("pier", k=1.5, look=Look(ao=.66, cav=.48, edge=.42, top=.15, cool=(.86, .95, 1.12), relief=.60)); H = lambda h: hexrgb(h)[None]

    def sea(P, N, c):
        """Back of the wave: dark water that has set hard, combed along the curl, breaking into pale foam at the lip."""
        d, s, r, w, side = curl(P); x = P[:, 0]; q = np.stack([x * 1.0, s * 5.0, d * .4], 1).astype(F); band = fbm(q, (2.6, .55, 1.0), 5, 3); col = mix(fillcol(P, "#17253a"), H("#476a90"), step(.36, .66, band)); col = mix(col, H("#a3bccb"), step(.58, .68, fbm(q, (4.4, .42, 1.0), 9, 2)) * step(.10, .55, s) * .75)
        under = step(.02, .25, side); col = mix(col, H("#0e1826"), under * .55); col = mix(col, H("#5b6a45"), step(.56, .70, fbm(P, .8, 12, 3)) * (1 - step(.5, .9, s)) * .55); f = step(.10, -.03, foam(P)); reach = step(.70, 1.0, s + .22 * (fbm(P, 1.6, 14, 3) - .5)); lace, gap, _ = cells(P, 2.3, 15); net = step(.16, .05, gap); col = mix(col, H("#a9b3b0"), reach * net * .85); col = mix(col, H("#d2d0bd"), np.maximum(f, reach * step(.55, .75, fbm(P, 2.0, 16, 2)) * .8)); col = mix(col, H("#7d8584"), f * step(.45, .65, fbm(P, 3.5, 17, 2)) * .6)
        return mix(col, H("#0b111a"), .55 * c["cav"])

    def wool(P, N, c):
        col = mix(fillcol(P, "#33456a"), H("#212d45"), step(.35, .7, fbm(P, 1.1, 21, 3))); col = mix(col, H("#8d9691"), step(.60, .78, fbm(P, (1.4, 1.4, .8), 22, 3)) * .50)      # salt
        col = mix(col, H("#46502f"), step(.60, .74, fbm(P, .9, 23, 3)) * .55); col = col * (.90 + .2 * noise(P, 14, 24))[:, None]
        for h, w, k in ((7.25, .030, .30), (6.55, .040, .55), (3.15, .035, .50), (2.55, .030, .35)): col = mix(col, H("#aab3b0"), step(w * 2.2, w * .5, np.abs(P[:, 2] - h - .55 * (fbm(P, 1.0, 26, 3) - .5))) * step(.38, .55, fbm(P, 2.4, 27, 2)) * k)          # tide marks
        for o_, n_, w_, h_, tone in PATCHES: u, x_, y_ = patch(P, o_, n_); a_ = np.maximum(np.abs(x_) / w_, np.abs(y_) / h_); inn = step(1.02, .98, a_) * (np.abs(u) < .45); col = mix(col, H(tone) * (.86 + .28 * noise(P, 9, 28))[:, None], inn * .85); rim = np.abs(a_ - 1.0) * min(w_, h_); col = mix(col, H("#0c1018"), step(.05, .015, rim) * (np.abs(u) < .45) * .8); run = np.where(np.abs(x_) / w_ > np.abs(y_) / h_, y_, x_); col = mix(col, H("#c3b48c"), step(.085, .06, np.abs(rim - .09)) * step(.045, .025, np.abs((run % .17) - .085)) * (a_ > .3) * (np.abs(u) < .45) * (a_ < 1) * .9)
        col = mix(col, H("#90a0ab"), .55 * c["edge"]); return mix(col, H("#0c1018"), .6 * c["cav"])

    def flesh(P, N, c):
        col = mix(fillcol(P, "#8b9a9c"), H("#5f7282"), step(.35, .7, fbm(P, 1.4, 31, 3))); col = mix(col, H("#6b5d6e"), step(.52, .75, fbm(P, 2.0, 32, 2)) * .55); col = mix(col, H("#b9c0b2"), .5 * c["edge"]); return mix(col, H("#262e3a"), .75 * c["cav"])

    def drum(P, N, c):
        """The buoy: rust red with one cream band, chipped to bare rust, white where the birds sat and green at the waterline."""
        q = ((P - BASE.astype(F)) @ R0.astype(F)).astype(F); z = q[:, 2]; col = mix(fillcol(P, "#a5392a"), H("#d9cba6"), step(.70, .73, z) * step(1.13, 1.10, z)); col = col * (.80 + .4 * fbm(q, 1.7, 41, 3))[:, None]; n = fbm(q, (2.2, 2.2, 1.3), 42, 3); col = mix(col, H("#2a1a14"), step(.545, .555, n)); col = mix(col, H("#7a4022"), step(.565, .60, n) * .9); col = mix(col, H("#7a4022"), step(.56, .70, fbm(np.stack([np.arctan2(q[:, 0], q[:, 1]) * 2.4, z * .5, z * 0], 1).astype(F), 2.2, 43, 2)) * step(1.6, .6, z) * .55); col = mix(col, H("#394327"), step(.55, .05, z + .45 * (fbm(q, 1.8, 44, 2) - .5)) * .85); col = mix(col, H("#e7c3a2"), .45 * c["edge"]); return mix(col, H("#170f0d"), .55 * c["cav"])
    def claw(P, N, c):
        col = mix(fillcol(P, "#dcdccb"), H("#8fb0c4"), step(.35, .75, fbm(P, (3.5, 3.5, 1.2), 51, 2)) * .75); col = mix(col, H("#5f86a6"), step(.52, .66, fbm(P, (7, 7, 1.6), 52, 2)) * .45); col = mix(col, H("#f1f0e2"), .5 * c["edge"]); return mix(col, H("#46586a"), .6 * c["cav"])

    def collar(P, N, c):
        col = mix(fillcol(P, "#26344f"), H("#182238"), step(.35, .7, fbm(P, 1.5, 53, 3))); col = mix(col, H("#8d9691"), step(.62, .80, fbm(P, 1.8, 54, 3)) * .35); col = mix(col, H("#71808e"), .35 * c["edge"]); return mix(col, H("#0c1018"), .6 * c["cav"])
    p = dict(claw=claw, collar=collar, sea=sea, foam=over(st("plain", 3, base="#d2d0bd", var=.35), lambda P, N, c, col: mix(mix(col, H("#8fa3ae"), step(.45, .7, fbm(P, 2.6, 19, 2)) * .6), H("#59636a"), .5 * c["cav"])), wool=wool, flesh=flesh, drum=drum, boot=st("leather", 3, base="#2f2a27", worn="#7d735f"), brass=st("verdigris", 4, base="#a27a34", amount=.40, green="#5f8f86", dark="#2c2210", shine="#e9cc86"), bell=st("verdigris", 8, base="#b0823a", amount=.50, green="#6b948c", dark="#2c2210", shine="#f0d694"), iron=st("metal", 5, base="#4b4a4b", rust="#86502c", dark="#1c1b1d", shine="#a49b90", rusty=.75), frame=st("metal", 6, base="#7c3527", rust="#7a4a2a", dark="#1c1412", shine="#c98d6c", rusty=.8), rope=st("rope", 2, base="#a8946a", dark="#2b241a", twist=2.2), kelp=st("kelp", 3, base="#3d4a24", light="#8a8c44", dark="#161a0f"), shell=st("bone", 3, base="#c9bd9f", root="#4a4637"), lamp=st("glow", 5, hot="#a6d0ff", mid="#4fa3ff", cool="#1d5ae0", freq=.9), eye=st("glow", 2, hot="#a6d0ff", mid="#5aaaff", cool="#2f7ff0", freq=1.0), crust=st("barnacle", 6, base="#3f4a55", shell="#86826f", amount=.30), cap=wool, dark=st("plain", 1, base="#0e1319"))
    return st, p


# ---------------------------------------------------------------- body
def trunk_(P):
    q = P; d = ellipsoid(q, (0, .30, 6.15), (1.98, 1.70, 1.62), rot(-14, 0, 0)); d = smin(d, ellipsoid(q, (0, .95, 7.85), (2.42, 1.62, 1.72), rot(-20, 0, 0)), .55); d = smin(d, capsule(q, (-1.85, 1.35, 8.25), (1.85, 1.30, 8.30), 1.02), .45); return smin(d, capsule(q, (0, 1.6, 8.3), (0, 2.45, 8.6), .95, .80), .35)


def on(f, p, off=0.0): return np.asarray(snap(f, np.asarray(p, F), off), float)


def wrap(f, c, axis, r, turns=1.0, n=14, tilt=0.0, seed=0, R=3.0):
    """Path of a rope of radius r laid round a sculpted body: rays from an axis through c, stopped at the surface."""
    c, B = np.asarray(c, float), np.asarray(frame(axis), float); k = int(n * turns); rnd = np.random.default_rng(seed); out = []
    for i in range(k + (0 if turns == int(turns) and turns == 1 else 1)):
        a = 2 * pi * i / n; d = B @ A(cs(a), sn(a), 0); h = B @ A(0, 0, 1) * ((i / n - turns / 2) * r * 1.9 + tilt * cs(a) + rnd.normal() * r * .12); t = np.linspace(.2, R, 60); D = f((c + h + d * t[:, None]).astype(F)); j = int(np.argmax(D > 0)) if (D > 0).any() else 59; out.append(c + h + d * (t[j] + r * .55))
    return np.array(out)


def body(cr, p, st):
    f = lambda P: smin(smin(trunk_(P), wave(P), .55), foam(P), .07) - warts(P, 1.7, .10, 5, .50) * step(1.2, .4, np.abs(P[:, 2] - 8.6) - 1.2)
    skin = blend(p["wool"], p["sea"], lambda P, N, c: step(-.12, .06, trunk_(P) - wave(P) + .22 * (fbm(P, 1.5, 3, 2) - .5)))
    cr.add("UpperTorso", f, skin, tris=1850, voxel=.095); cr.add("Foam", claws(), p["claw"], on="UpperTorso", crease=80)
    low = lambda P: smin(smin(ellipsoid(P, (0, -.70, 4.55), (1.60, 1.28, 1.15)), capsule(P, (0, -.62, 4.6), (0, -.35, 5.6), 1.35, 1.42), .4), torus(P, (0, -.70, 4.30), 1.42, .26), .30)
    cr.add("LowerTorso", low, p["wool"], tris=400, voxel=.10)
    # belt of mooring rope, twice round, with a brass plate that carries the lantern
    path = wrap(trunk_, (0, .15, 5.42), (0, .10, 1), .17, 1.95, 10, .04, 3); cr.add("UpperTorso", ropemesh(path, .17, 4), twisted(st, path, twist=1.6), crease=60)
    q = on(trunk_, (.12, 2.2, 5.45), .22); cr.add("UpperTorso", M.box(q, (.98, .20, .78), .08, rot(10, 0, 0)) + M.sweep([HOOK + A(0, -.75, .12), HOOK + A(0, -.30, .22), HOOK + A(0, 0, .02)], [.13, .12, .14], 5) + M.ball(HOOK, .17, 6, 4), p["brass"], crease=40)
    # two rows of buttons, one of them gone
    B = [on(trunk_, (x * (.62 + .10 * k), 3.0, 7.55 - .58 * k), .02) for k in range(4) for x in (-1, 1) if (k, x) != (2, 1)]; cr.add("UpperTorso", sum((M.lathe(b - (n_ := np.asarray(normal(trunk_, b.astype(F)), float)) * .05, b + n_ * .13, [(0, .19), (.6, .19), (1, .10)], 7) for b in B), None), p["brass"], crease=40)
    # high collar, open at the throat
    rows = []
    for t in (0, 1): rows.append([NK + A((1.10 + .30 * t) * sn(a), .12 - (1.02 + .34 * t) * cs(a), -.32 + (.98 - .52 * max(abs(a) - 1.2, 0)) * t - .30 * (1 - cs(a)) * .5 + (.05 * sn(a * 7) if t == 1 else 0)) for a in np.linspace(-2.15, 2.15, 9)])
    cr.add("UpperTorso", M.sheet(rows, .20), p["collar"], crease=62)
    # barnacles in the foam and down the back, mussels on his left shoulder, kelp caught in the crest
    up = lambda P: smin(wave(P), foam(P), .07); cr.add("UpperTorso", *barnacles(up, (-2.6, -2.8, 7.0), (2.6, 4.8, 12.9), 6, (.17, .30), 12, lambda P, N: (curl(P)[1] > .30) & (curl(P)[1] < .80) & (N[:, 2] > -.2), .7, 5), crease=62)
    k = []
    for i, (x, y, z, L) in enumerate(((-2.30, 1.2, 10.9, 1.5), (-2.35, .2, 10.6, 2.1), (2.35, .6, 10.7, 1.9), (2.30, 1.7, 10.95, 1.2))): k.append(blade(on(wave, (x, y, z), -.10), (.06 * (-1) ** i, .05, -1), (.25, 1, 0), L, .26, (0, .06, 0), 2, .05, .08 * (-1) ** i, 50 + i))
    cr.add("UpperTorso", sum(k, None), p["kelp"], crease=60)
    for s, n in ((-1, "Left"), (1, "Right")):
        t = TAIL[s]; rnd = np.random.default_rng(8 + s); rows = []
        for i in range(5): u = i / 4; w = .66 + .22 * u; rows.append([t + A(x * w + s * .10 * u, -.10 - .55 * u - .45 * u * u - .10 * abs(x) + .10 * sn(x * 3 + s), .38 - 3.15 * u + (rnd.uniform(-.42, .30) if i == 4 else 0)) for x in (-1, -.5, 0, .5, 1)])
        cr.add(n + "Tail", M.sheet(rows, .13), p["wool"], crease=50); cr.add(n + "Tail", M.ball(t + A(0, -.05, .0), (.26, .24, .26), 6, 4), p["brass"], ball=False)


def head(cr, p, st):
    c = lambda x, y, z: HC + A(x, y, z)

    def skull(P):
        q = sym(P); d = ellipsoid(P, HC, (.95, .98, 1.02)); d = smin(d, ellipsoid(P, c(0, .22, -.55), (.80, .82, .62)), .25); d = smin(d, ellipsoid(q, c(.50, .66, -.16), (.36, .34, .30)), .16); d = smin(d, curve(P, [c(0, .88, .30), c(0, 1.18, .06), c(0, 1.30, -.16)], [.16, .23, .30], 3), .12); d = smin(d, sphere(q, c(.20, 1.14, -.20), .16), .08)
        d = sub(d, ellipsoid(q, c(.40, 1.02, .10), (.27, .26, .20)), .08); d = smin(d, capsule(q, c(.12, 1.00, .26), c(.74, .74, .46), .17, .14), .09); d = smin(d, ellipsoid(q, c(.98, -.02, -.05), (.14, .28, .34)), .10); return d + lumps(P, 3, .03, 2.6)
    cr.add("Head", skull, p["flesh"], tris=800, voxel=.045)
    cr.add("Glow_Eyes", sum((M.ball(c(s * .40, .82, .10), (.21, .17, .17), 8, 5) for s in (-1, 1)), None), p["eye"], on="Head")
    # moustache of frayed hawser, brows of the same rope
    for s in (-1, 1):
        a = [c(s * .04, 1.22, -.42), c(s * .46, 1.12, -.52), c(s * .84, .78, -.82), c(s * 1.00, .66, -1.28)]; cr.add("Head", M.sweep(a, [.17, .23, .18, .13], 6), twisted(st, a, "#b9a780", twist=1.9), crease=65); e = a[-1]; cr.add("Head", sum((M.spike(e + A(0, 0, .12), e + A(.16 * x, .05 * y, -.42), .075, 4) for x, y in ((-1, 1), (0, -1), (1, 1))), None), p["rope"], crease=60)
        b = [c(s * .14, 1.10, .30), c(s * .46, 1.02, .46), c(s * .86, .72, .50)]; cr.add("Head", M.sweep(b, [.10, .13, .05], 5), twisted(st, b, "#b9a780", twist=2.4), crease=65)
    cr.add("Head", *barnacles(skull, tuple(c(.3, .0, -.7)), tuple(c(1.1, 1.0, .1)), 3, (.12, .20), 6, lambda P, N: N[:, 0] > .3, .26, 5), crease=62)
    # cap: tilted over his left ear, the crown gone soft with water
    up = unit(A(-.17, -.10, 1)); o = c(-.02, -.06, .50); at = lambda x, y, z: o + CAP @ A(x, y, z); CAP = np.stack([unit(np.cross(A(0, 1, 0), up)), unit(np.cross(up, unit(np.cross(A(0, 1, 0), up)))), up], 1)
    cr.add("Head", M.lathe(at(0, 0, -.12), at(0, 0, 1), [(0, 1.04), (.44, 1.08), (.62, 1.50), (.74, 1.54), (.84, 1.44), (.92, 1.02), (.96, .30)], 15, CAP[:, 1]), p["cap"], crease=48)
    cr.add("Head", M.ring(at(0, 0, .33), 1.09, .07, up, 15, 3), p["brass"], crease=60); rows = [[at((q - w * a * a) * sn(a), (q - w * a * a) * cs(a), z) for a in np.linspace(-1.05, 1.05, 8)] for q, z, w in ((1.00, .12, 0), (1.70, -.12, .16))]; cr.add("Head", M.sheet(rows, .10), p["dark"], crease=45)
    b = at(0, 1.16, .52); cr.add("Head", M.lathe(b + up * .20, b - up * .24, [(0, .07), (.15, .15), (.6, .19), (.9, .29), (1, .30)], 8) + M.ball(b - up * .28, .09, 5, 3), p["brass"], crease=45)          # a small bell for a badge
    ms = [(at(.86, .52, .80), (.5, .35, 1), (.3, 1, 0)), (at(1.12, .30, .78), (1, .2, .7), (0, 1, .2)), (at(.92, .16, .86), (.4, -.3, 1), (1, .4, 0))]; cr.add("Head", sum((mussel(q, np.asarray(d_, float), np.asarray(n_, float), .50, .19) for q, d_, n_ in ms), None), st("plain", 2, base="#27304a", var=.7), crease=40)          # mussels on the rim of the cap
    # beard: seven ends of rope, knotted, unlaid at the tips
    J = BEARD; cr.add("Beard", lambda P: smin(ellipsoid(P, J + A(0, -.06, -.12), (.80, .48, .62)), ellipsoid(P, J + A(0, .06, -.62), (.56, .36, .55)), .2) + .035 * np.sin(P[:, 0] * 17 + 2 * np.sin(P[:, 2] * 3)), st("rope", 2, base="#b9a780", dark="#3a3122", twist=1.0, axis=(0, 0, 1)), tris=230, voxel=.05); rnd = np.random.default_rng(3)
    for i, (x, L) in enumerate(((-.70, 1.10), (-.44, 1.75), (-.16, 1.45), (.10, 2.15), (.40, 1.65), (.68, 1.20))):
        y = .30 - .42 * x * x; a = [J + A(x, y, -.15), J + A(x * 1.02 + rnd.uniform(-.06, .06), y + .13, -.15 - L * .5), J + A(x * .86 + rnd.uniform(-.16, .16), y + .02, -.15 - L)]; cr.add("Beard", M.sweep(a, [.20, .17, .12], 5), twisted(st, a, "#b9a780", twist=2.0, seed=i), crease=65, ball=False); e = a[-1]
        cr.add("Beard", M.ball(e, (.19, .19, .17), 5, 3) + sum((M.spike(e, e + A(.13 * u, .08 * w, -.38), .08, 3) for u, w in ((-1, .5), (.2, -1), (1, .6))), None), p["rope"], crease=60, ball=False)


def fist(C, X, S, k=1.0):
    """Closed hand: X along the forearm, S across the knuckles.  -> shape"""
    U = np.cross(S, X); U = U * (1 if U[2] > 0 else -1); q = lambda a, b, c: C + (S * a + X * b + U * c) * k; fr = np.stack([S, X, U], 1).astype(F)

    def f(P):
        d = ellipsoid(P, q(0, -.02, .04), (.56 * k, .50 * k, .44 * k), fr)
        for i, a in enumerate((-.39, -.13, .13, .39)): r = (.165, .185, .18, .15)[i] * k; d = smin(d, curve(P, [q(a, .20, .36), q(a * 1.02, .52, .26), q(a, .56, -.12), q(a * .96, .24, -.42), q(a * .9, -.06, -.34)], [r, r * 1.05, r, r, r * .9], 2), .045 * k)
        return smin(d, curve(P, [q(-.50, -.20, .0), q(-.60, .16, -.20), q(-.34, .46, -.42), q(.02, .50, -.50)], [.18 * k, .19 * k, .17 * k, .14 * k], 2), .05 * k)
    return f, q


def arms(cr, p, st):
    for s, n in ((-1, "Left"), (1, "Right")):
        a, b, w = SH[s], EL[s], WR[s]; d, e = unit(b - a), unit(w - b); up = lambda P, a=a, b=b, d=d: smin(capsule(P, a, b, 1.00, .70), ellipsoid(P, a + d * .4 + A(0, 0, .1), (.98, 1.0, 1.02)), .2) + .045 * np.sin(((P - a.astype(F)) @ d.astype(F)) * 7.5 + 1.6 * np.sin(P[:, 0] * 2 + P[:, 1])) * step(.4, 1.9, (P - a.astype(F)) @ d.astype(F))
        cr.add(n + "UpperArm", up, p["wool"], tris=320, voxel=.075); L = float(np.linalg.norm(w - b)); lo = lambda P, b=b, w=w, e=e, L=L: smin(curve(P, [b, b + e * L * .30, b + e * L * .62], [.70, .72, .66], 2), cyl(P, b + e * L * .50, b + e * L * .78, .70, .10, .84), .08) + .04 * np.sin(((P - b.astype(F)) @ e.astype(F)) * 8 + 2 * np.sin(P[:, 0] * 3)) * step(L * .5, L * .2, (P - b.astype(F)) @ e.astype(F))
        cr.add(n + "LowerArm", lambda P, lo=lo, b=b, w=w, e=e, L=L: smin(lo(P), capsule(P, b + e * L * .6, w, .56, .47), .05), blend(p["wool"], p["flesh"], lambda P, N, c, b=b, e=e, L=L: step(L * .775, L * .79, (P - b.astype(F)) @ e.astype(F))), tris=330, voxel=.075)
        cr.add(n + "LowerArm", M.ring(b + e * L * .74, .84, .08, e, 12, 3), p["brass"], crease=60)
        X = e; S = unit(np.cross(X, A(0, 0, 1))) * (1 if s > 0 else -1); S = unit(S - X * (S @ X)); f, q = fist(FIST[s], X, S, 1.12 if s > 0 else 1.42); cr.add(n + "Hand", f, p["flesh"], tris=480 if s > 0 else 340, voxel=.055)
        if s > 0:                                                                        # two turns of chain round the wrist
            path = coil(b + e * L * .93, e, .62, .62, .13, 1.45, 7, 0, 0, 3, .03); path = path[:-1]; T = [unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]) for i in range(len(path))]; cr.add("RightLowerArm", sum((M.link(c, t, unit(np.cross(t, e)) if i % 2 else e, .37, .23, .10, nu=6, nv=3) for i, (c, t) in enumerate(zip(path, T))), None), p["iron"], crease=60)
            c = SH[1] + A(.34, -.02, .78); nr = unit(A(.42, 0, 1)); FR = np.asarray(frame(nr), float); o = lambda a, r, z=0: c + FR @ A(r * cs(a), r * sn(a), z)
            cr.add("Armor_Epaulette", M.lathe(c - nr * .10, c + nr * .24, [(0, .98), (.35, 1.04), (.6, .92), (1, .30)], 12), p["brass"], on="RightUpperArm", crease=40); g = [z for z in np.linspace(0, 2 * pi, 15)[:-1] if (o(z, 1)[0] - c[0]) > -.35]; cr.add("Armor_Epaulette", sum((M.rod(o(z, .98), o(z, 1.10) + A(.04, 0, -.62 - .10 * (i % 2)), .11, .09, 4) for i, z in enumerate(g)), None), p["rope"], on="RightUpperArm", crease=60)
        else:
            U = np.cross(S, X); U = U * (1 if U[2] > 0 else -1); C = FIST[-1]; fr = np.stack([S, X, U], 1).astype(F); rnd = np.random.default_rng(5); K = [(C + S * rnd.uniform(-.8, .8) + X * rnd.uniform(-.9, .5) + U * rnd.uniform(.35, .95), rnd.uniform(.34, .56)) for _ in range(8)]

            def rock(P):
                d = ellipsoid(P, C + U * .30 - X * .15, (1.16, 1.12, .98), fr)
                for c_, r_ in K: d = smin(d, sphere(P, c_, r_), .10)
                d = smax(d, -((P - (C - U * .22 + X * .30).astype(F)) @ unit(U * .9 - X * .35).astype(F)), .10); return d - warts(P, 2.1, .11, 9, .30)
            cr.add("Armor_Crust", rock, p["crust"], on="LeftHand", tris=520, voxel=.06); cr.add("Armor_Crust", *barnacles(rock, tuple(C - 1.9), tuple(C + 1.9), 9, (.17, .38), 9, lambda P, N: (P - C.astype(F)) @ U.astype(F) > .1, .45, 5), on="LeftHand", crease=62)
            m = []
            for i in range(5): g = on(rock, C + S * (-.8 + .4 * i) + X * (-.65 - .1 * (i % 2)) + U * 1.0, -.05); nn = np.asarray(normal(rock, g.astype(F)), float); m.append(mussel(g, nn + S * .5 * (-1) ** i, np.cross(nn, X), .50, .19))
            cr.add("Armor_Crust", sum(m, None), st("plain", 2, base="#27304a", var=.7), on="LeftHand", crease=40)
            g = lambda P: up(P); cr.add("LeftUpperArm", *barnacles(up, (-3.4, .4, 8.2), (-1.6, 2.6, 9.6), 4, (.16, .32), 3, lambda P, N: N[:, 2] > .3, .4, 5), crease=62)


def legs(cr, p, st):
    for s, n in ((-1, "Left"), (1, "Right")):
        h, k, a = LH[s], LK[s], LA[s]; d, e = unit(k - h), unit(a - k); L = float(np.linalg.norm(a - k)); X = unit(np.cross(d, e)) if s < 0 else A(1, 0, 0)
        cr.add(n + "UpperLeg", lambda P, h=h, k=k, d=d: capsule(P, h, k, .92, .72) + .045 * np.sin(((P - h.astype(F)) @ d.astype(F)) * 6 + 2 * np.sin(P[:, 0] * 2.2)) * step(.5, 1.6, (P - h.astype(F)) @ d.astype(F)), p["wool"], tris=270, voxel=.08)
        cuff = lambda P, k=k, e=e, L=L: cyl(P, k + e * L * .20, k + e * L * .42, .90, .12, .80)
        cr.add(n + "LowerLeg", lambda P, k=k, a=a, e=e, L=L, cuff=cuff: smin(smin(capsule(P, k, k + e * L * .4, .72, .66), capsule(P, k + e * L * .35, a, .70, .58), .1), cuff(P), .06), blend(p["boot"], p["wool"], lambda P, N, c, k=k, e=e, L=L: step(L * .19, L * .17, (P - k.astype(F)) @ e.astype(F))), tris=340, voxel=.075)
        cr.add(n + "LowerLeg", M.ring(k + e * L * .46, .73, .08, e, 11, 3) + M.box(k + e * L * .46 + A(s * .74, 0, 0), (.12, .32, .30), .03), p["brass"], crease=45)

        def foot(P, a=a):
            q = P - v(a[0], a[1], 0); d = capsule(q, (0, 0, .95), (0, -.05, .60), .60, .60); d = smin(d, ellipsoid(q, (0, .45, .52), (.60, .90, .50)), .25); d = smin(d, ellipsoid(q, (0, 1.12, .50), (.70, .72, .50)), .20)
            sole = smax(poly2(q[:, :2], [(-.52, -.62), (.52, -.62), (.58, .2), (.80, 1.05), (.52, 1.80), (0, 1.98), (-.52, 1.80), (-.80, 1.05), (-.58, .2)]) - .03, np.abs(q[:, 2] - .13) - .15, .04); return smin(d, sole, .03)
        cr.add(n + "Foot", foot, blend(p["boot"], st("plain", 4, base="#1b1a1b", var=.5), lambda P, N, c: step(.30, .27, P[:, 2])), tris=350, voxel=.065); cr.add(n + "Foot", *barnacles(foot, (a[0] - 1, a[1] + .2, .4), (a[0] + 1, a[1] + 2, 1.2), 2, (.15, .26), 14 + s, lambda P, N: N[:, 2] > .2, .4, 5), crease=62)


def lantern(cr, p, st):
    o = lambda x, y, z: HOOK + A(x, y, z) * .90; cr.add("Lantern", M.ball(HOOK, .15, 6, 4) + M.ring(o(0, 0, -.20), .17, .085, (0, 1, 0), 8, 4) + M.lathe(o(0, 0, -.72), o(0, 0, -.24), [(0, .54), (.18, .56), (.42, .34), (.7, .26), (.8, .16), (1, .10)], 9) + M.lathe(o(0, 0, -1.86), o(0, 0, -1.56), [(0, .34), (.3, .50), (.8, .54), (1, .44)], 9) + sum((M.rod(o(.49 * cs(a), .49 * sn(a), -1.62), o(.49 * cs(a), .49 * sn(a), -.68), .05, n=4) for a in np.arange(5) * 2 * pi / 5 + .3), None), p["brass"], crease=45, ball=False)
    cr.add("Weak_Lantern", M.lathe(o(0, 0, -1.62), o(0, 0, -.66), [(0, .36), (.25, .43), (.7, .43), (1, .30)], 9), p["lamp"], on="Lantern", note="the light he carries for the ones who follow; it swings free under his beard, and hangs in the open while he staggers")


def chain_and_buoy(cr, p, st):
    side = unit(np.cross(LINKS[-1] - LINKS[0], A(0, 0, 1)))
    for k in range(NL):                                                                  # one heavy link to a joint, each a quarter turned from the last
        a, b = LINKS[k], LINKS[k + 1]; d = unit(b - a); s0 = unit(side - d * (side @ d)); cr.add("Chain%d" % (k + 1), M.link((a + b) / 2, d, s0 if k % 2 else np.cross(d, s0), np.linalg.norm(b - a) / 2 + .03, .31, .16, nu=10, nv=4), p["iron"], crease=62, ball=False)
    B = buoy; cr.add("Weapon_Hull", M.lathe(B((0, 0, 0)), B((0, 0, 1)), [(z, r) for r, z in HULL], 18, R0 @ A(0, 1, 0)), p["drum"], on="Buoy", crease=40)
    leg = lambda x, y, z: B((x * (1.12 - .62 * (z - 1.45) / 3.25), y * (1.12 - .62 * (z - 1.45) / 3.25), z)); sq = ((-1, -1), (1, -1), (1, 1), (-1, 1)); cr.add("Buoy", sum((M.rod(leg(x, y, 1.40), leg(x, y, 4.7), .125, n=5) for x, y in sq), None) + sum((M.rod(leg(*sq[i], z), leg(*sq[(i + 1) % 4], z), .085, n=4) for z in (2.35,) for i in range(4)), None) + M.lathe(B((0, 0, 4.58)), B((0, 0, 4.86)), [(0, .80), (.3, .88), (1, .88)], 12) + M.ring(B(EYE - A(0, .32, 0)), .33, .17, R0 @ A(1, 0, 0), 8, 4) + M.rod(B((0, 0, 4.62)), B((0, 0, 4.26)), .14, n=5), p["frame"], crease=45)
    fen = np.array([B((2.10 * cs(a), 2.10 * sn(a), .92 + .05 * sn(a * 3))) for a in np.linspace(0, 2 * pi, 19)[:-1]]); cr.add("Weapon_Hull", M.sweep(fen, .13, 3, True), twisted(st, np.r_[fen, fen[:1]], twist=1.5), crease=60)
    cr.add("Glow_BuoyLamp", M.lathe(B((0, 0, 4.84)), B((0, 0, 5.62)), [(0, .44), (.3, .50), (.7, .48), (1, .30)], 9), p["lamp"], on="Buoy"); cr.add("Buoy", M.lathe(B((0, 0, 5.55)), B((0, 0, 6.35)), [(0, .64), (.12, .66), (.32, .44), (.62, .16), (.75, .10), (.80, .17), (1, .05)], 8) + sum((M.rod(B((.56 * cs(a), .56 * sn(a), 4.8)), B((.56 * cs(a), .56 * sn(a), 5.62)), .05, n=4) for a in np.arange(4) * pi / 2 + .4), None), p["frame"], crease=45)
    hull = lambda P: np.maximum(poly2(np.stack([np.hypot(*((P - BASE.astype(F)) @ R0.astype(F))[:, :2].T), ((P - BASE.astype(F)) @ R0.astype(F))[:, 2]], 1), [(0, -.1)] + [(r, z) for r, z in HULL[1:]]), -9)
    cr.add("Weapon_Hull", *barnacles(hull, tuple(BASE - 2.4), tuple(BASE + A(2.4, 2.4, 2.6)), 7, (.16, .34), 21, lambda P, N: ((P - BASE.astype(F)) @ R0.astype(F))[:, 2] > .25, .5, 5), crease=62)
    k = [blade(B((1.30 * cs(a), 1.30 * sn(a), 1.60)), R0 @ A(cs(a), sn(a), -.05), R0 @ A(-sn(a), cs(a), 0), L, .20, R0 @ A(.0, .0, -.75), 3, .05, .1, 80 + i) for i, (a, L) in enumerate(((2.7, 1.15), (4.0, 1.05), (.35, 1.2)))]; cr.add("Weapon_Hull", sum(k, None), p["kelp"], crease=60)
    o = lambda z: B(BELL + A(0, 0, z)); cr.add("Bell", M.lathe(o(.20), o(-1.36), [(0, .20), (.08, .38), (.30, .50), (.66, .64), (.86, .82), (.94, .98), (1.0, 1.00), (.97, .84), (.60, .50)], 12), p["bell"], ball=False); cr.add("Bell", M.rod(o(-.5), o(-1.42), .06, n=4) + M.ball(o(-1.48), .22, 7, 4), p["iron"], ball=False)


def make():
    rig = build_rig(); st, p = paints(); cr = Creature("Captain Undertow", rig, st, asym="the chain and the bell buoy are in his RIGHT hand, and the brass epaulette is on his RIGHT shoulder; his LEFT fist is overgrown with a boulder of barnacles", clips=make_clips(rig, dict(SH=SH, EL=EL, WR=WR, FIST=FIST)), hero=dict(clip="walk", t=.4, yaw=43, pitch=3, attack="toll"))
    body(cr, p, st); head(cr, p, st); arms(cr, p, st); legs(cr, p, st); lantern(cr, p, st); chain_and_buoy(cr, p, st); return cr
