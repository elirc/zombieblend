"""Miss Coldcatch: the catcher of the flying act.  She hung by her knees and held out her arms, and the flyer never let go of the other bar.
So everything on her froze the wrong way up: her hair stands, the icicles on her shoulders and round her skirt point at the sky, and what melted ran down
her arms, night after night, until it was two blades of ice twice as long as she is.  Now she is the right way up again, and has to drag them behind her."""
from kit import *
from coldlib import *
import mesh as M
from acts import make_clips

# ---------------------------------------------------------------- key places (Blender axes, studs; x > 0 is her right)
HIP, WAIST, NK, HC = A(0, -.52, 6.45), A(0, -.38, 7.10), A(0, 1.22, 9.55), A(0, 1.86, 10.92)
both = lambda x, y, z: {1: A(x, y, z), -1: A(-x, y, z)}
SH, EL, WR, TIP = both(1.30, .92, 9.02), both(2.74, -.34, 7.55), both(3.08, -2.60, 5.55), both(3.70, -7.55, .14)
LH, LK, LA = both(.72, -.50, 6.10), both(.82, .16, 3.80), both(.74, -.50, 1.45)
D0 = {s: unit(TIP[s] - WR[s]) for s in (1, -1)}; E0 = {s: unit(A(s * .55, -.66, .52) - D0[s] * (A(s * .55, -.66, .52) @ D0[s])) for s in (1, -1)}
SWING = A(0, -1.28, 6.42)
HEAD = 1.0


def build_rig():
    r = Rig("biped", 13.0); r.size.update(height=13.0, head=1.1, torso=(7.1, 9.6), shoulders=1.4, bulk=.8, hunch=.3, H=13.0)
    r.add("Root", None, HIP, "LowerTorso", dict(x=(-110, 100), y=(-180, 180), z=(-100, 100)), r=.80)
    r.add("Waist", "Root", WAIST, "UpperTorso", dict(x=(-95, 60), y=(-65, 65), z=(-45, 45)), r=.72); r.add("Neck", "Waist", NK, "Head", dict(x=(-60, 60), y=(-65, 65), z=(-40, 40)), r=.40)
    r.heads = [dict(neck=None, head="Neck", jaw=None, lag=0.0, side=1)]; wide = dict(x=(-720, 720), y=(-720, 720), z=(-720, 720))
    for s, n in ((-1, "Left"), (1, "Right")):
        for j, p, q, rr in (("UpperArm", "Waist", SH, .46), ("LowerArm", n + "UpperArm", EL, .40), ("Hand", n + "LowerArm", WR, .34)): r.add(n + j, p, q[s], limits=dict(wide), r=rr)
        r.arms.append(dict(side=s, sh=n + "UpperArm", el=n + "LowerArm", wr=n + "Hand", hand=n + "Hand", lag=0.0, gain=1.0, splay=0.0))
        add_leg(r, n, "Root", LH[s], LK[s], LA[s], (.56, .42, .30), .95, "Foot", "UpperLeg", "LowerLeg", 0.0 if s < 0 else .5, hinge=(1, 0, 0)); r.limit(n + "UpperLeg", x=(-140, 140), z=(-80, 80)); r.limit(n + "LowerLeg", x=(-165, 60)); r.limit(n + "Foot", x=(-125, 125))
    r.add("Trapeze", "Root", SWING, limits=dict(x=(-95, 95), y=(-40, 40), z=(-60, 60)), r=.16, dangle=dict(stiff=.8, damp=.18, hang=.4, max=70)); return r


PLUM, ROSE, GOLD, CREAM = "#37204a", "#8f8fb6", "#b99143", "#c9cdd8"


def paints():
    st = style("frost", k=1.6, pal=dict(hot="#e2c4ff", mid="#a65cff", cool="#5b1fd6"), look=Look(ao=.60, cav=.42, edge=.36, top=.24, cool=(.86, .95, 1.12), relief=.55))

    def rime(col, P, N, amt=.75, z=.45, seed=5):
        """Hoarfrost on whatever faces up."""
        return mix(col, H("#dfeaf2"), step(z, z + .35, .62 * fbm(P, 1.7, seed, 3) + .42 * np.clip(N[:, 2], -.3, 1)) * amt)

    def satin(P, N, c):
        """The costume: plum and faded rose lozenges, sewn round with gold thread, a sequin where they meet."""
        a = np.arctan2(P[:, 0], P[:, 1] - np.interp(P[:, 2], YZ, YY).astype(F)) * 1.05; p, q = a * 1.55 + P[:, 2] * .98, a * 1.55 - P[:, 2] * .98; odd = (np.floor(p) + np.floor(q)) % 2; fp, fq = np.abs(p - np.round(p)), np.abs(q - np.round(q))
        col = np.where(odd[:, None] > .5, H(PLUM), H(ROSE)).astype(F) * (.74 + .5 * fbm(P, 1.5, 3, 3))[:, None]; col = mix(col, H("#1f1430"), step(.64, .80, fbm(P, 2.2, 9, 3)) * .6); col = mix(col, H(GOLD), step(.055, .030, np.minimum(fp, fq)) * .75); col = mix(col, H("#f3e6b8"), step(.15, .10, np.hypot(fp, fq)))
        return mix(rime(col, P, N), H("#160a18"), .62 * c["cav"])

    def silk(P, N, c):
        """Skirt: cream and plum gores, stiff with frost."""
        a = np.arctan2(P[:, 0], P[:, 1] + .48); w = np.sin(a * 12 + .4); col = np.where(w[:, None] > 0, H(PLUM), H(CREAM)).astype(F); col = mix(col, H(GOLD), step(.12, .04, np.abs(w)) * .75); col = col * (.72 + .5 * fbm(P, 1.7, 13, 3))[:, None]; r = np.hypot(P[:, 0], P[:, 1] + .48); col = mix(col, H("#bcd6e6"), step(1.55, 2.35, r + .7 * (fbm(P, 1.9, 21, 3) - .5)) * .85)
        return mix(rime(col, P, N, .55), H("#1a0e1e"), .65 * c["cav"])

    def tights(P, N, c):
        col = mix(fillcol(P, "#8d8aa8"), H("#6a6788"), step(.35, .7, fbm(P, 1.4, 41, 3))); col = mix(col, H("#c9d4e4"), .45 * step(.50, .72, fbm(P, 2.2, 42, 3))); s = np.abs(((np.arctan2(P[:, 0] - np.sign(P[:, 0]) * .8, P[:, 1]) * 1.2 + P[:, 2] * 1.9) % 1) - .5); col = mix(col, H("#4d4a6b"), step(.06, .02, s) * .55); return mix(col, H("#2a2740"), .7 * c["cav"])

    def flesh(P, N, c):
        col = mix(fillcol(P, "#a9bfd2"), H("#8097b4"), step(.38, .72, fbm(P, 1.4, 31, 3))); col = mix(col, H("#8a76a8"), step(.55, .8, fbm(P, 1.8, 32, 2)) * .45); face = step(9.6, 9.9, P[:, 2]); vein = np.abs(fbm(P, 1.7, 33, 3) - .5); col = mix(col, H("#4c6f9c"), step(.040, .020, vein) * (1 - face) * .45); col = mix(col, H("#eef7fc"), step(.016, .006, vein) * (1 - face) * .8); col = mix(col, H("#e6eff5"), (.5 - .38 * face) * c["edge"] + .30 * step(.5, .9, N[:, 2])); return mix(col, H("#2b3350"), (.78 - .20 * face) * c["cav"])

    def velvet(P, N, c): return rime(mix(fillcol(P, "#2a1029"), H("#120611"), step(.35, .7, fbm(P, 2.4, 71, 3))), P, N, .6, .52, 72)

    def glove(P, N, c):
        col = mix(fillcol(P, "#4b2347"), H("#2f1531"), step(.35, .7, fbm(P, 2.0, 51, 3))); col = mix(col, H("#c6d6e4"), step(.56, .74, fbm(P, 1.7, 52, 3) + .12 * N[:, 2]) * .7); return mix(col, H("#140a17"), .6 * c["cav"])

    def hair(P, N, c):
        s = fbm(P * np.array([1, 1, .16], F), 4.2, 61, 3); col = mix(fillcol(P, "#1d1226"), H("#4d2f63"), step(.36, .66, s)); col = mix(col, H("#a8bfd8"), np.clip(step(12.1, 13.9, P[:, 2] + 2.2 * (s - .5)), 0, 1) * .85); return mix(mix(col, H("#d5e3ef"), .35 * c["edge"]), H("#0e0914"), .6 * c["cav"])
    p = dict(satin=satin, silk=silk, tights=tights, flesh=flesh, glove=glove, velvet=velvet, hair=hair, ice=st("ice", 4, base="#a4cfe4", deep="#2f638f", tint="#8d80d0", snow=.75), spire=st("ice", 2, base="#cfe7f1", deep="#6d9fc4", tint="#a79be0", snow=.3), deepice=st("ice", 6, base="#6fa6c6", deep="#1d4468", tint="#7d6cc8", snow=.4), iron=st("metal", 5, base="#453f42", rust="#8a4c28", dark="#19171b", shine="#a9b4bd", rusty=.9), brass=st("verdigris", 4, base="#a5803c", amount=.22, green="#5f8f94", dark="#2c2210", shine="#ecd9a4"), rope=st("rope", 3, base="#9b8a6c", dark="#3a2d22"), slipper=st("cloth", 7, base="#55305f", dirt="#c9d6e2", stain="#36182f", fade=.25), glow=st("glow", 5, hot="#d9b6ff", mid="#a65cff", cool="#6a28e6", freq=.8), eye=st("glow", 2, hot="#c08aff", mid="#b073ff", cool="#a45fff", freq=.5))
    p["rime"] = rime; p["heart"] = lambda P, N, c: mix(mix(H("#8a3df0"), H("#c79bff"), np.clip(.5 + .9 * (N @ np.array([.5, -.2, .8], F)) - .3, 0, 1)), H("#f1e4ff"), .85 * step(.30, .05, np.hypot(P[:, 0] * 1.3, .55 * (P[:, 2] - 8.62)))); return st, p


# ---------------------------------------------------------------- body
YZ, YY = [6.2, 7.1, 8.0, 9.0, 9.8], [-.50, -.38, .10, .82, 1.25]
def yc(z): return float(np.interp(z, YZ, YY))


def bodice(P):
    d = tube(P, [(6.5, 0, -.48, 1.04, .84), (7.1, 0, -.38, .84, .72), (7.7, 0, -.08, .94, .84), (8.3, 0, .32, 1.16, .98), (8.9, 0, .74, 1.24, .92), (9.35, 0, 1.02, .78, .66), (9.8, 0, 1.24, .44, .46)], 2.2); d = smax(d, np.maximum(6.62 - P[:, 2], P[:, 2] - 9.72), .10)
    return smin(d, capsule(sym(P), (.80, .84, 9.00), (1.28, .92, 9.02), .50, .47), .22)


def body(cr, p, st):
    crack = lambda P: ellipsoid(P, (0, -.40, 8.62), (.42, .40, .98), rot(-34, 0, 0)); f = lambda P: sub(bodice(P), crack(P), .05)
    cr.add("UpperTorso", f, blend(p["satin"], p["deepice"], lambda P, N, c: step(.10, .02, crack(P))), tris=1160, voxel=.07)
    cr.add("UpperTorso", M.ring((0, 1.20, 9.60), .50, .10, (0, .45, 1), 12, 4) + M.sweep([ray(bodice, A(0, yc(z), z), A(x, 1, 0)) for x, z in ((-1.15, 9.02), (-.50, 8.62), (0, 8.15), (.50, 8.62), (1.15, 9.02))], .075, 4) + sum((M.rivet((0, float(ray(bodice, A(0, yc(z), z), (0, 1, 0))[1]) - .02, z), (0, 1, -.1), .12, 6) for z in (7.95, 7.55, 7.15)), None), p["brass"], crease=45)
    # the crack between her shoulder blades: open to the sky whenever she is bent double
    cr.add("Weak_BackCrack", lambda P: gem(P, (0, -.16, 8.62), (.34, .36, .90), 16, 5, rot(-34, 0, 0)), p["heart"], on="UpperTorso", tris=130, flat=True, note="the crack of light between her shoulder blades; faces up and forwards while she is bent over her stuck blades, and while she hangs in the stagger")
    veins = None; o = A(0, -.16, 8.62); back = lambda x, z: ray(bodice, A(0, yc(z) + .1, z), A(x, -1, .12))
    for pts in ([(.18, 8.05), (.34, 7.86), (.26, 7.62), (.44, 7.40)], [(-.22, 8.10), (-.44, 7.96), (-.40, 7.70)], [(.30, 8.50), (.62, 8.42), (.74, 8.58), (.98, 8.52)], [(-.30, 8.55), (-.58, 8.40), (-.82, 8.50)], [(0, 7.95), (-.08, 7.66), (.06, 7.40), (-.04, 7.22)]): q = [back(x, z) - A(0, .05, 0) for x, z in pts]; veins = M.sweep(q, [.085] + [.075] * (len(q) - 2) + [.02], 4) + veins
    cr.add("Weak_BackCrack", veins, p["glow"], on="UpperTorso", crease=30)
    fr = None; rnd = np.random.default_rng(4)
    for i in range(9): a = 2 * pi * (i + .3) / 9; o = A(.50 * sn(a), 0, 1.02 * cs(a)); q = A(0, -.16, 8.62) + rot(-34, 0, 0) @ o; q = ray(bodice, A(0, yc(q[2]) + .1, q[2]), A(q[0] * 1.0, -.86, .35)); fr = M.shard(q + A(0, .18, -.12), q + A(.50 * sn(a), -.42, .30 * cs(a) + .62) * rnd.uniform(.8, 1.45), rnd.uniform(.22, .33), 5, 20 + i) + fr
    cr.add("UpperTorso", fr, p["ice"], crease=30)
    # spires on her shoulders: a small frozen city, the wrong way up
    R = [((s * x, y, 9.30 + dz), A(s * .10 * h, -.10 * h, h * (1.0 if s > 0 else k)), r) for s in (1, -1) for x, y, dz, h, k, r in ((.80, .52, -.02, 1.90, 1.25, .25), (1.14, .42, -.10, 2.55, .85, .30), (1.12, .92, .02, 1.15, 1.45, .23), (1.48, .66, -.12, 1.50, 1.40, .26), (.60, .24, -.12, 1.15, 1.2, .22), (1.44, 1.08, -.08, .80, 1.0, .20), (1.30, .16, -.35, 1.05, 1.1, .22))]
    cr.add("UpperTorso", spires(R, 5, 40), p["spire"], crease=30)
    # hips, shorts, and two rounds of stiff petals under the skirt
    cr.add("LowerTorso", lambda P: smax(smin(smin(ellipsoid(P, (0, -.50, 6.42), (1.10, .92, .72)), ellipsoid(P, (0, -.52, 5.86), (1.26, .84, .72)), .25), cyl(P, (0, -.46, 6.5), (0, -.40, 7.0), .88, .08), .12), P[:, 2] - 7.14, .05), p["slipper"], tris=330, voxel=.075)
    for z0, r0, z1, r1, m, off, w in ((6.70, .86, 4.90, 1.52, 11, 0, .50), (6.78, .92, 5.45, 1.98, 11, .5, .54)):
        q = None
        for i in range(m):
            a = 2 * pi * (i + off) / m; d, t = A(sn(a), cs(a), 0), A(cs(a), -sn(a), 0); o = A(0, -.48, 0); j = rnd.uniform(-.22, .16); long = (.5 - .5 * cs(a)) * (.62 if off == 0 else .30); z1_, r1_ = z1 - long, r1 + .16 * long; mid = o + d * (r0 * .35 + r1_ * .72) + A(0, 0, z0 * .42 + z1_ * .58)      # longer behind
            q = M.sheet([[o + d * r0 + t * x * w * .55 + A(0, 0, z0) for x in (-1, 0, 1)], [mid + t * x * w + d * .10 * (1 - x * x) for x in (-1, 0, 1)], [o + d * r1_ + A(0, 0, z1_ + j) + t * x * w * (.30 + .5 * long) for x in (-1, 0, 1)]], .11) + q
        cr.add("LowerTorso", q, p["silk"], crease=60)
    cr.add("LowerTorso", M.ring((0, -.42, 7.02), .92, .14, (0, .06, 1), 16, 4, .84) + sum((M.rivet((.98 * sn(a), -.42 + .80 * cs(a), 7.02), (sn(a), cs(a), 0), .17, 4) for a in np.linspace(0, 2 * pi, 8, endpoint=False)), None), p["brass"], crease=45)


def skirt_(cr, p, st):
    """The skirt froze flat out as she swung, and the drops along its hem grew up round her like a railing."""
    m = 13; o = A(0, -.48, 0); q = None; rnd = np.random.default_rng(14); tilt = Rx(-7); at = lambda r, a, z: o + A(0, 0, 6.75) + tilt @ A(r * sn(a), r * cs(a), z)
    for i in range(m):
        a = 2 * pi * i / m; w = pi / m * 1.06; k = rnd.uniform(.94, 1.06); q = M.sheet([[at(r * (k if r > 2 else 1) * (1.0 if x else (1.0 + .05 * (r > 2))), a + x * w, z + (.13 * (r / 2.3) if not x else 0)) for x in (-1, 0, 1)] for r, z in ((.82, .02), (1.66, .04), (2.46, -.20))], .13) + q
    cr.add("Armor_Skirt", q, p["silk"], on="LowerTorso", crease=42)
    R = []
    for i in range(22): a = 2 * pi * (i + rnd.uniform(-.25, .25)) / 22; r = 2.35 + rnd.uniform(-.10, .06); f = at(r, a, -.30); back = .5 - .5 * cs(a); h = rnd.uniform(.42, .85) + (.55 if i % 3 == 0 else 0) + .25 * back; R.append((f, tilt @ A(.10 * sn(a) * h, .10 * cs(a) * h, h), rnd.uniform(.13, .20)))
    cr.add("Armor_Skirt", spires(R, 4, 80), p["spire"], on="LowerTorso", crease=30)


# ---------------------------------------------------------------- head
def head(cr, p, st):
    c = lambda x, y, z: HC + A(x, y, z)

    def face(P):
        q = sym(P); d = ellipsoid(P, HC, (.80, .84, .94)); d = smin(d, ellipsoid(P, c(0, .24, -.56), (.50, .55, .50)), .22); d = smin(d, sphere(P, c(0, .58, -.88), .15), .14); d = smin(d, ellipsoid(q, c(.43, .50, -.16), (.22, .25, .16)), .12); d = sub(d, ellipsoid(q, c(.64, .68, -.58), (.16, .20, .26)), .18); d = smin(d, capsule(P, c(0, .80, .12), c(0, .90, -.19), .06, .095), .07); d = sub(d, ellipsoid(q, c(.32, .90, .06), (.21, .24, .14)), .06); d = smin(d, ellipsoid(P, c(0, .76, -.54), (.17, .10, .075)), .05)
        return smin(d, capsule(P, NK + A(0, -.10, -.25), HC + A(0, -.16, -.4), .37, .34), .14)

    def tears(P):
        """She cried while she hung, so the tears ran up: out of the eyes, over the mask, into her hair."""
        x, z = np.abs(P[:, 0]), P[:, 2] - HC[2]; d = np.full(len(P), 9.0, F)
        for x0, k, r in ((.24, .10, .040), (.36, .30, .050), (.47, .42, .036)): d = np.minimum(d, np.abs(x - x0 - k * np.clip(z - .1, 0, 1) - .025 * np.sin(z * 11 + x0 * 30)) - r * np.clip(1.15 - .5 * z, .4, 1))
        return step(.02, -.02, d) * step(.06, .16, z) * (P[:, 1] > HC[1])

    def lips(P, N, k): q = P - c(0, 0, -.54).astype(F); return step(.03, -.02, np.hypot(q[:, 0] / .20, q[:, 2] / .085) - 1) * (P[:, 1] > HC[1])
    def fissure(P):
        """Distance to the crack that runs from under her mask down her LEFT cheek, the side of the broken blade."""
        q = np.stack([-P[:, 0], P[:, 2] - HC[2]], 1); d = np.full(len(P), 9.0, F)
        for a_, b_ in (((.50, -.06), (.42, -.24)), ((.42, -.24), (.54, -.38)), ((.54, -.38), (.40, -.56)), ((.40, -.56), (.44, -.80)), ((.42, -.24), (.24, -.33)), ((.54, -.38), (.70, -.46)), ((.40, -.56), (.22, -.70))): a_, b_ = np.array(a_, F), np.array(b_, F); e = b_ - a_; u = np.clip((q - a_) @ e / (e @ e), 0, 1); d = np.minimum(d, np.hypot(*(q - a_ - u[:, None] * e).T))
        return np.where(P[:, 1] > HC[1] - .1, d, 9.0)

    def porcelain(P, N, k):
        col = mix(p["flesh"](P, N, k), H("#4a2350"), np.clip(lips(P, N, k), 0, 1) * .9); d = fissure(P); col = mix(col, H("#e3f0f8"), step(.075, .040, d) * .75); return mix(col, H("#2a2f63"), step(.034, .018, d) * .95)
    wet = lambda f: lambda P, N, k: mix(f(P, N, k), H("#e9f4fb"), tears(P) * .9); cr.add("Head", face, wet(porcelain), tris=1040, voxel=.040)

    def eye_of(P):
        q = np.abs(P[:, 0]); z = P[:, 2] - HC[2]; m = z - (.04 + .20 * q); h = .235 + .08 * q - 1.15 * np.clip(q - .70, 0, None); return np.maximum(np.maximum((np.abs(m) - h) * .85, HC[1] + .10 - P[:, 1]), -(ellipsoid(sym(P), c(.33, .90, .07), (.185, .60, .105), rot(0, -12, 0))))
    def lace(P, N, k): d = np.maximum((np.abs(P[:, 2] - HC[2] - .04 - .20 * np.abs(P[:, 0])) - .235 - .08 * np.abs(P[:, 0]) + 1.15 * np.clip(np.abs(P[:, 0]) - .70, 0, None)) * .85, -(ellipsoid(sym(P), c(.33, .90, .07), (.185, .60, .105), rot(0, -12, 0)))); return mix(p["velvet"](P, N, k), H("#cfdbe6"), step(-.055, -.030, d) * .9)
    cr.add("Head", lambda P: smax(face(P) - .065, eye_of(P), .02), wet(lace), tris=260, voxel=.04)
    cr.add("Glow_Eyes", sum((M.ball(c(s * .32, .70, .06), (.18, .13, .12), 8, 5) for s in (-1, 1)), None), p["eye"], on="Head")
    # hair: it fell towards the ring while she hung, and that is where it stayed, a little to one side, still swinging
    cap = lambda P: smax(ellipsoid(P, c(0, -.12, .16), (.90, .92, .96)), (-.20 - (P[:, 2] - HC[2] - .95 * (P[:, 1] - HC[1]))) / 1.38, .05); cr.add("Head", cap, p["hair"], tris=230, voxel=.06)
    g = np.random.default_rng(9); L = None
    for i, (a, r, h, w, sw) in enumerate(((0, .56, 2.10, .36, .30), (35, .62, 1.75, .30, .05), (78, .68, 1.40, .30, -.25), (122, .66, 1.85, .33, -.10), (165, .60, 2.25, .35, .20), (205, .62, 1.80, .32, .50), (245, .70, 2.05, .34, .85), (285, .70, 1.55, .30, .70), (322, .62, 2.35, .35, .60), (30, .20, 2.62, .42, .35), (190, .24, 2.45, .40, .75), (268, .34, 2.75, .40, 1.05))):
        a = np.radians(a); b = c(r * sn(a), r * .95 * cs(a) - .10, .40); d = A(sn(a), cs(a), 0); k = (-1) ** i; q = lambda u, o, x: b + d * o * r + A(-sw * x + k * .10 * sn(5 * u), -.62 * x, .94 * h * u); L = M.sweep([b, q(.26, .30, .06), q(.50, .34, .26), q(.72, .14, .58), q(.90, -.06, .92), q(1.0, .02, 1.30)], [w * .92, w * 1.05, w * .88, w * .60, w * .30, 0], 5) + L
    for i, (a, h, sw, r) in enumerate(((60, 2.35, .10, .74), (110, 2.0, -.45, .80), (150, 2.5, -.10, .66), (225, 2.5, 1.10, .74), (255, 2.05, 1.35, .84), (300, 2.55, 1.15, .72), (340, 2.66, .30, .50))):
        a = np.radians(a); b = c(r * sn(a), r * .95 * cs(a) - .10, .45); d = A(sn(a), cs(a), 0); k = (-1) ** i; q = lambda u, o, x: b + d * o + A(-sw * x + k * .16 * sn(6 * u), -.75 * x, .94 * h * u); L = M.sweep([b, q(.35, .30, .10), q(.62, .24, .42), q(.84, .10, .90), q(1.0, .12, 1.45)], [.14, .16, .12, .07, 0], 4) + L       # loose ends
    cr.add("Head", L, p["hair"], crease=38)
    R = []
    for i, (x, y, z, dx, dy, h, w) in enumerate(((-.74, .10, .60, -.14, -.25, 1.05, .15), (-.52, .52, .72, -.08, -.10, .62, .12), (.76, .02, .58, .10, -.22, .85, .14), (-.64, -.42, .55, -.10, -.34, .90, .14), (.66, -.40, .50, .12, -.30, 1.05, .14))): R.append((c(x, y, z), A(dx, dy, h), w))
    cr.add("Head", spires(R, 4, 90), p["spire"], crease=30)                               # the last drops froze along her parting


# ---------------------------------------------------------------- arms
def arms(cr, p, st):
    a, b, w = SH[1], EL[1], WR[1]; d, f = unit(b - a), unit(w - b); L1, L2 = np.linalg.norm(b - a), np.linalg.norm(w - b)
    cr.pair("*UpperArm", lambda P: smin(capsule(P, a, b, .40, .34), ellipsoid(P, a + d * 1.0, (.42, .42, .62), np.asarray(frame(d), F)), .1), p["flesh"], tris=170, voxel=.06)
    cr.pair("*UpperArm", lambda P: smax(ellipsoid(P, a + d * .16, (.70, .70, .66), np.asarray(frame(d), F)) + .05 * np.cos(9 * np.arctan2(*(((P - a.astype(F)) @ np.asarray(frame(d), F)).T[:2]))), ((P - a.astype(F)) @ d.astype(F)) - .62, .04), p["satin"], tris=300, voxel=.055, ball=False)
    cr.pair("*UpperArm", M.ring(a + d * .64, .52, .09, d, 12, 4) + M.ring(b - d * .30, .42, .08, d, 12, 4), p["brass"], crease=45)
    cr.pair("*LowerArm", lambda P: smin(capsule(P, b, w, .37, .30), ellipsoid(P, b + f * .9, (.42, .42, .7), np.asarray(frame(f), F)), .1), p["glove"], tris=160, voxel=.06)
    cr.pair("*UpperArm", spires([(a + A(x, y, z), A(dx, dy, h), r) for x, y, z, dx, dy, h, r in ((.10, -.06, .50, .10, -.10, .95, .19), (.36, .18, .36, .24, -.04, .70, .17), (.30, -.34, .34, .20, -.22, .80, .17))], 5, 120), p["spire"], crease=30)
    B = np.asarray(frame(f), float); crust = lambda P: np.min([gem(P, b + f * t * L2 + B @ A(x, y, 0), r, 12, k, np.asarray(B, F) @ rot(0, 0, 40 * k)) for t, x, y, r, k in ((.62, .06, .05, (.43, .40, 1.15), 1), (.94, -.06, -.04, (.47, .45, .90), 2))], 0); cr.pair("*LowerArm", crust, p["ice"], tris=170, flat=True, ball=False)
    g = np.random.default_rng(31); q = None
    for i, (t, k) in enumerate(((.10, 0), (.22, 2.2), (.34, 4.3), (.46, 1.1), (.58, 3.3), (.70, 5.4), (.78, 2.7), (.84, .6))): o = B @ A(cs(k), sn(k), 0); u = b + f * L2 * t + o * .30; q = M.shard(u, u + f * g.uniform(1.0, 1.7) + o * g.uniform(.25, .60), g.uniform(.17, .25), 4, 60 + i) + q
    cr.pair("*LowerArm", q, p["spire"], crease=30)
    # the blades: her hands are still in there, reaching
    for s, n in ((1, "Right"), (-1, "Left")):
        S = Sabre(WR[s], TIP[s], E0[s], width=1.78 if s > 0 else 1.66, bow=.66, thick=.34, seed=3 if s > 0 else 8, notch=None if s > 0 else (.60, .69, .22), n=20); hand = [((.02, 0), (.13, .0), .26)] + [((.10, x), (.10 + l, x * 1.55), .085) for x, l in ((-.26, .13), (-.09, .165), (.09, .17), (.26, .14))] + [((.05, .22), (.12, .52), .085)]

        def paint(P, N, k, S=S, hand=hand):
            t, x, z = S.local(P); w = S.width * np.interp(t, [0, .08, .20, .36, .55, .75, .90, 1], [.50, .74, .96, 1.0, .88, .62, .34, .02]).astype(F); col = p["ice"](P, N, k); col = mix(col, H("#24507d"), step(.55, .05, t) * .45); col = mix(col, H("#f4fbff"), step(.30, .56, x / np.maximum(w, .05) + .10 * (fbm(P, 2.6, 4, 2) - .5)) * .85); d = np.full(len(P), 9.0, F)
            for (t0, x0), (t1, x1), r in hand: a_, b_ = np.array([t0 * S.L, x0], F), np.array([t1 * S.L, x1], F); q = np.stack([t * S.L, x], 1) - a_; e = b_ - a_; u = np.clip(q @ e / (e @ e), 0, 1); d = np.minimum(d, np.hypot(*(q - u[:, None] * e).T) - r)
            return mix(col, H("#371a3c"), step(.10, -.05, d) * .82)
        cr.add(n + "Hand", S.mesh(), paint, crease=28); cr.add(n + "Hand", lambda P, s=s: smin(sphere(P, WR[s], .37), ellipsoid(P, WR[s] + D0[s] * .45, (.32, .32, .5), np.asarray(frame(D0[s]), F)), .1), p["glove"], tris=110, voxel=.06)
        cr.add(n + "Hand", S.drips((.08, .19, .30, .42, .55, .68) if s > 0 else (.07, .17, .28, .40, .52, .63), 1.55, .21, .60, 5 * s + 30), p["spire"], crease=30); cr.add(n + "Hand", sum((M.shard(WR[s] + D0[s] * .1 + S.n * k * .22 + S.e * x, WR[s] + D0[s] * l + S.n * k * .58 + S.e * x * 2.4, .26, 5, 70 + i) for i, (k, x, l) in enumerate(((1, .26, 1.65), (-1, .22, 1.35), (1, -.24, 1.20), (-1, -.26, 1.70), (1, .02, 1.05)))), None), p["ice"], crease=30)
        if s < 0: q = S.mid(.60) - S.e * .1; cr.add(n + "Hand", M.shard(q, S.mid(.66) + S.e * 1.15 + S.d * .60, .30, 5, 77), p["ice"], crease=30)       # what is left of the piece that broke out
        cr.add("Glow_%sVein" % n, S.vein(.16, .56 if s < 0 else .82, 8, .10, 3 + s), p["glow"], on=n + "Hand", crease=30)


def legs(cr, p, st):
    h, k, a = LH[1], LK[1], LA[1]
    cr.pair("*UpperLeg", lambda P: smin(capsule(P, h, k, .56, .42), ellipsoid(P, h + (k - h) * .5 + A(.03, .06, 0), (.56, .58, .9)), .15), p["tights"], tris=220, voxel=.065)
    cr.pair("*UpperLeg", lambda P: smax(ellipsoid(P, h + A(.06, 0, -.40), (.80, .82, .74)) + .05 * np.cos(10 * np.arctan2(P[:, 0] - h[0], P[:, 1] - h[1])), 5.10 - P[:, 2], .06), p["slipper"], tris=290, voxel=.055, ball=False); cr.pair("*UpperLeg", M.ring(h + (k - h) * .44, .62, .10, k - h, 12, 4), p["brass"], crease=45)
    cr.pair("*LowerLeg", lambda P: smin(smin(capsule(P, k, a, .40, .26), ellipsoid(P, k + (a - k) * .30 + A(.02, -.12, 0), (.42, .46, .78)), .12), ellipsoid(P, k + A(0, .14, 0), (.34, .32, .36)), .08), p["tights"], tris=300, voxel=.055)
    # the catcher's lock: the ropes of the trapeze, still wound round her shins
    hx_ = [k + (a - k) * t + Rz(0) @ A(r * cs(q), r * sn(q) + .0, 0) for t, r, q in [(.30 + .52 * i / 20, float(np.interp(i / 20, [0, .4, 1], [.52, .46, .34])), i * 2 * pi / 6.2) for i in range(21)]]; cr.pair("*LowerLeg", M.sweep(hx_ + [hx_[-1] + A(.42, -.30, -.10), hx_[-1] + A(.62, -.62, -.42)], [.10] * 22 + [.05], 4), p["rope"], crease=70)

    def foot(P):
        q = P - v(a[0], 0, 0); d = capsule(q, (0, a[1], a[2]), (0, a[1] + .10, 1.02), .26, .25); d = smin(d, sphere(q, (0, a[1] - .14, 1.05), .24), .10); d = smin(d, chain(q, [(0, a[1] - .02, 1.02), (0, a[1] + .34, .74), (0, a[1] + .66, .40), (0, a[1] + .82, .16)], [.24, .29, .27, .21], .08), .10); d = smin(d, ellipsoid(q, (0, a[1] + .92, .13), (.25, .30, .16)), .08); return smax(d, -q[:, 2], .03)
    iced = lambda P, N, c: mix(p["rime"](p["slipper"](P, N, c), P, N, .8, .30, 81), H("#cfe2ee"), .7 * step(.42, .18, P[:, 2] + .5 * (fbm(P, 3.0, 82, 2) - .5)))
    cr.pair("*Foot", foot, iced, tris=300, voxel=.05); cr.pair("*Foot", M.ring(a + A(0, .02, -.08), .33, .07, (0, .25, 1), 10, 4), p["brass"], crease=45, ball=False)
    cr.pair("*Foot", spires([(a + A(x, y, z), A(dx, dy, h), r) for x, y, z, dx, dy, h, r in ((.10, -.10, -.42, .22, -.62, 1.05, .15), (-.12, -.12, -.46, -.10, -.70, .72, .13), (.16, .16, -.55, .42, -.40, .66, .12))], 4, 150), p["spire"], crease=30, ball=False)     # wings at her heels


def trapeze(cr, p, st):
    """The bar she hung from, dragged along by its two ropes, one of them longer than the other."""
    l, r = A(-1.85, -1.86, 3.05), A(1.85, -1.86, 3.62); at = lambda x: l + (r - l) * (x + 1.85) / 3.7; ra, rb = SWING + A(-.62, .02, .05), SWING + A(.62, .02, .05)
    cr.add("Trapeze", M.lathe(l, r, [(0, .15), (.03, .20), (.09, .20), (.11, .13), (.89, .13), (.91, .20), (.97, .20), (1, .15)], 8), p["iron"], crease=40, ball=False)
    for q, x in ((ra, -1.45), (rb, 1.45)): e = at(x); m = (q + e) / 2 + A(0, -.06, 0); cr.add("Trapeze", M.sweep([q, m, e], .085, 5) + M.ball(e, (.20, .24, .22), 6, 4) + M.ball(q, .17, 6, 4), p["rope"], crease=60, ball=False)
    cr.add("Trapeze", M.sweep([ra, SWING + A(0, -.04, .08), rb], .12, 5), p["iron"], crease=60, ball=False)
    cr.add("Trapeze", M.ball(SWING, (.36, .27, .27), 8, 6), p["rope"], crease=60)              # the knot at the back of her belt
    cr.add("Trapeze", sum((M.shard(at(x) + A(0, 0, -.02), at(x) + A(.03, 0, -L), .16, 4, 100 + i) for i, (x, L) in enumerate(((-1.10, .75), (-.62, 1.15), (-.15, .60), (.40, .95), (.85, .55)))), None), p["spire"], crease=30, ball=False)


def make():
    rig = build_rig(); st, p = paints(); cr = Creature("Miss Coldcatch", rig, st, asym="her LEFT blade has a piece broken out of its edge and her LEFT cheek is cracked; her hair sways to her LEFT", clips=make_clips(rig, dict(SH=SH, EL=EL, WR=WR, TIP=TIP, D0=D0, E0=E0)), hero=dict(clip="catch", t=3.28, yaw=-30, pitch=4, attack="guillotine"))
    body(cr, p, st); skirt_(cr, p, st); head(cr, p, st); arms(cr, p, st); legs(cr, p, st); trapeze(cr, p, st); return cr
