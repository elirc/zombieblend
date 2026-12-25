"""Old Two-Step: a frozen dancing bear, back on all fours.  High rump, low head pushed through a stiff torn ruff, right foreleg swollen into a huge club of jagged ice."""
from kit import *
from bearice import *
from shag import *
import moves

HD = 1.42                                                                                # head size
NK, HJ, JJ = (0, 4.10, 6.75), (0, 5.75, 6.15), (0, 6.95, 5.15)
RUFF_C, RUFF_AX = A(0, 4.95, 6.75), unit(A(0, 1, -.10)).astype(float)
CLUB = A(2.72, 4.35, 2.55)


def skeleton():
    import rig as R
    g = quadruped(shoulder=9.3, stance="bear", tail=False)
    for n in ["Neck"] + [q for q in list(g.order) if q.endswith("Upper")]: g.drop(n)
    g.legs, g.heads, X = [], [], (1, 0, 0)
    g.move("Root", at=(0, 1.9, 6.8)); g.move("Spine", at=(0, -1.0, 6.9)); g.j["Root"]["r"] = 1.5; g.j["Spine"]["r"] = 1.5
    g.limit("Root", x=(-60, 80)).limit("Spine", x=(-40, 40), y=(-24, 24), z=(-22, 22))
    R.add_head(g, "Root", NK, HJ, JJ, r=(1.1, .95, .42)); g.limit("Neck", x=(-65, 80)).limit("Head", x=(-60, 65)).limit("Jaw", x=(-55, 14))
    R.add_leg(g, "LeftFront", "Root", (-1.75, 2.9, 6.2), (-2.25, 2.0, 3.7), (-2.25, 2.8, 1.1), (.85, .66, .56), 3.0, "Paw", phase=.10, hinge=X)
    R.add_leg(g, "RightFront", "Root", (2.05, 2.7, 7.3), (2.7, 2.35, 5.75), (2.8, 3.85, 4.4), (.95, .8, .8), 2.3, "Paw", phase=.60, hinge=X)
    for s, n in ((-1, "Left"), (1, "Right")): R.add_leg(g, n + "Hind", "Spine", (s * 1.75, -3.0, 6.0), (s * 2.35, -2.0, 3.4), (s * 2.3, -3.6, 1.1), (.95, .76, .6), 3.2, "Paw", phase=0 if s < 0 else .5, hinge=X)
    g.size.update(shoulder=9.3, head=1.75)
    g.add("Ruff", "Neck", (0, 4.90, 6.75 + 1.32), limits=dict(x=(-12, 12), y=(-10, 10), z=(-10, 10)), r=.5, dangle=dict(stiff=2.4, damp=.16, hang=0, max=7, clear=False))
    for n in ("RightFront", "LeftFront"): g.limit(n + "Upper", x=(-100, 175), y=(-85, 85), z=(-110, 110)).limit(n + "Lower", x=(-130, 130)).limit(n + "Paw", x=(-140, 140), y=(-88, 88), z=(-110, 110))
    return g


# ---------------------------------------------------------------- the ruff: a pleated collar, frozen stiff and torn away on the club's side
def ruff_point(th, rho, R, amp, n, back, ph=0.0, r0=1.35):
    """th: degrees from the top towards the bear's right.  rho: 0 inner edge, 1 rim."""
    M = frame(RUFF_AX, (0, 0, 1)); t = np.radians(th); r = r0 + (R - r0) * rho; tri = 2 * abs(((th * n / 360 + ph) % 1) * 2 - 1) - 1
    return RUFF_C + M @ A(r * np.sin(t) * (1 - .15 * rho), r * np.cos(t), tri * amp * (.22 + .78 * rho) - (back if back < 0 else back * (.36 + .64 * np.cos(t))) * rho ** 1.4)


def tier(R0, amp, n, seed, back, shift=0.0, gap=(96, 140), rips=(), low=.72, thick=(.24, .18, .12)):
    """rips: [(angle, how deep)] tears in from the rim."""
    q = np.random.default_rng(seed); rows = []; ths = [gap[1] + i * 180 / n for i in range(2 * n + 1) if gap[1] + i * 180 / n <= gap[0] + 360]; rag = [q.uniform(-.28, .22) for _ in ths]
    for k, rho in enumerate((0, .55, 1)):
        row = []
        for i, th in enumerate(ths):
            R = R0 * ((1 + low) / 2 + (1 - low) / 2 * np.cos(np.radians(th))); cut = max([d for a, d in rips if abs((th - a + 180) % 360 - 180) < 95 / n] or [0]); row.append(ruff_point(th, rho * (1 - cut), R + rag[i] * (.3, .3, 1)[k], amp, n, back) + RUFF_AX * shift)
        rows.append(row)
    return mesh.sheet(rows, list(thick))


def cloth_paint(base, band, R0, low=.72, seed=0, frost="#dbe8f3"):
    M = frame(RUFF_AX, (0, 0, 1)).astype(F); B, K, W, D = (hexrgb(x)[None] for x in (base, band, frost, "#2c2430"))

    def paint(P, N, c):
        q = (P - RUFF_C.astype(F)) @ M; r = np.hypot(q[:, 0], q[:, 1]); R = R0 * ((1 + low) / 2 + (1 - low) / 2 * q[:, 1] / np.maximum(r, 1e-3)); rho = r / R; col = np.repeat(B, len(P), 0) * (.78 + .36 * fbm(P, .8, seed, 3))[:, None]
        col = mix(col, D, step(.62, .28, rho) * .72); col = mix(col, K, step(.80, .83, rho + .02 * (noise(P, 2, seed + 1) - .5))); col = mix(col, D, step(.60, .74, fbm(P, .7, seed + 6, 3)) * .35)
        col = mix(col, W, step(.52, .72, fbm(P, 1.6, seed + 3, 3) + .35 * step(.72, 1.02, rho) + .20 * np.clip(N[:, 2], 0, 1)) * .8); col = mix(col, D, .6 * c["cav"]); return mix(col, W, .8 * c["edge"])
    return paint


VIOLET = ("glow", dict(hot="#dcb8ff", mid="#a468ff", cool="#6a2fe0"))


def ice_paint(base="#9ccbe6", deep="#2a5f95", pale="#e6f3fa", seed=0):
    """Old thick ice: every cut face its own blue, darker towards the ground, white bruises, snow on what faces up."""
    B, D, W = (hexrgb(x)[None] for x in (base, deep, pale))

    def paint(P, N, c):
        f = noise(N * 3.1 + 5, 1.0, seed + 1); t = np.clip(.62 * f + .30 * fbm(P, .55, seed, 3) + .055 * P[:, 2] - .10, 0, 1); col = mix(np.repeat(D, len(P), 0), B, step(.18, .62, t)); col = mix(col, W, step(.62, .86, t) * .55)
        _, gap, cid = cells(P * v(1, .8, .62), .52, seed + 7); col = col * (.84 + .30 * cid)[:, None]; col = mix(col, W, step(.050, .018, gap) * step(.30, .55, fbm(P, .8, seed + 5, 2)) * .9); col = mix(col, W, step(.60, .75, fbm(P, 1.1, seed + 9, 3)) * .30); col = mix(col, W, step(.45, .8, N[:, 2]) * step(.30, .55, fbm(P, 1.4, seed + 3, 3)) * .9)
        col = mix(col, hexrgb("#7f78cf")[None], step(.58, .80, fbm(P, .5, seed + 4, 2)) * .35); col = mix(col, D * .55, .5 * c["cav"]); return mix(col, hexrgb("#ffffff")[None], .85 * c["edge"])
    return paint


def make():
    rig = skeleton(); j = rig.at
    st = style("frost", skin=("fur", dict(base="#5a4650", tip="#b9cbe0", dark="#231a26")))
    cr = Creature("Old Two-Step", rig, st, kind="boss", asym="the club of ice is its RIGHT foreleg", hero=dict(clip="slam", t=2.95, yaw=32, pitch=4, attack="slam", size=(900, 900)), clips=dict(walk=moves.walk, stomp=None, bite=None, slam=moves.two_step, sweep=moves.swat, stagger=moves.stagger, death=moves.last_bow))

    # ---- trunk
    def chest(P):
        d = ellipsoid(P, (0, 1.5, 6.7), (2.45, 3.0, 2.7)); d = smin(d, ellipsoid(P, (1.45, 2.6, 7.7), (1.6, 1.8, 1.8)), 1.0); d = smin(d, ellipsoid(P, (-1.35, 2.7, 6.7), (1.45, 1.7, 1.9)), 1.0)
        d = smin(d, ellipsoid(P, (0, 3.9, 6.6), (1.75, 1.5, 1.75)), .9); return smin(d, ellipsoid(P, (0, .1, 5.35), (2.1, 2.3, 1.65)), 1.0)
    uv = lambda P: body_uv(P, 6.9, 2.7, 16, 1.9)
    cr.add("Chest", furry(chest, uv, 16, .34, 1), fur_paint(uv, 16, 1), flat=True)

    def hips(P):
        d = ellipsoid(P, (0, -3.0, 7.6), (2.75, 2.9, 2.95)); d = smin(d, ellipsoid(P, (0, -1.2, 7.0), (2.5, 2.4, 2.75)), 1.0); d = smin(d, ellipsoid(sym(P), (1.3, -3.6, 6.9), (1.6, 2.0, 2.3)), .8); return smin(d, capsule(P, (0, -5.5, 8.0), (0, -6.75, 7.5), .70, .36), .35)
    uh = lambda P: rump_uv(P, 7.2, 2.8, 16, 2.0, .7)
    cr.add("Hips", furry(hips, uh, 16, .36, 2), fur_paint(uh, 16, 2), flat=True)
    un = lambda P: body_uv(P, 6.6, 1.5, 11, 1.3, .3)
    cr.add("Neck", furry(lambda P: smin(capsule(P, NK, HJ, 1.5, 1.35), sphere(P, (0, 4.6, 6.2), 1.35), .5), un, 11, .2, 3), fur_paint(un, 11, 3), flat=True)

    # ---- the frozen breast: two slabs of ice with a violet crack between them, bare only while it stands up to dance
    B0 = snap(chest, (0, 1.75, 3.2)).astype(float); BN = normal(chest, B0).astype(float); BM = np.stack([A(1, 0, 0), BN, np.cross(A(1, 0, 0), BN)], 1)      # local x sideways, y outwards, z up the breast
    zig = [(.10, -1.75), (-.16, -1.15), (.20, -.62), (-.22, -.05), (.14, .48), (-.10, 1.02), (.16, 1.60)]; g_ = .20
    left = [(x - g_ * w, z) for (x, z), w in zip(zig, (.3, 1, 1.3, 1.5, 1.2, .9, .3))] + [(-.75, 1.75), (-1.30, 1.05), (-1.12, .35), (-1.55, -.35), (-1.05, -1.05), (-.62, -1.85)]; right = [(x + g_ * w, z) for (x, z), w in zip(zig, (.3, 1, 1.3, 1.5, 1.2, .9, .3))] + [(.72, 1.90), (1.12, 1.30), (1.50, .55), (1.18, -.20), (1.36, -.95), (.66, -1.60)]
    slab = lambda pts, tilt, off: mesh.plate(pts, .85, ch=.10).at(B0 + BN * off, BM @ rot(0, 0, tilt))
    cr.add("Chest", slab(left, 9, -.10) + slab(right, -9, -.10), ice_paint("#b4d9ec", "#3d72a4", seed=3), crease=1)
    cr.add("Weak_Breast", mesh.plate([(x - .34 * w, z * .97) for (x, z), w in zip(zig, (.6, 1, 1.2, 1.4, 1.1, .9, .6))] + [(x + .34 * w, z * .97) for (x, z), w in reversed(list(zip(zig, (.6, 1, 1.2, 1.4, 1.1, .9, .6))))], .7).at(B0 + BN * -.035, BM), VIOLET, on="Chest", note="the violet crack in the ice on its breast; it can only be hit while the bear stands on its hind legs")

    q = np.random.default_rng(21); ic = lambda f, pts, L, r, lean=(0, -.12): join(icicle(snap(f, p).astype(float) + A(0, 0, .22), L * q.uniform(.55, 1.35), r * q.uniform(.75, 1.2), lean, 4, int(q.integers(999))) for p in pts)
    cr.add("Chest", ic(chest, [(s_ * x, y, 4.4) for s_ in (-1, 1) for x, y in ((1.55, .9), (1.7, -.1), (1.35, -1.1))], 1.15, .25), ice_paint("#c4e2f1", "#6a9cc4", seed=5), crease=1)
    cr.add("Hips", ic(hips, [(s_ * x, y, z) for s_ in (-1, 1) for x, y, z in ((1.2, -1.3, 4.6),)] + [(-2.6, -3.3, 5.0), (-2.55, -2.6, 5.0), (2.6, -2.7, 5.0)], 1.0, .24), ice_paint("#c4e2f1", "#6a9cc4", seed=6), crease=1)

    # ---- head
    H, h = A(*HJ), HD; loc = lambda P: (P - H.astype(F)) / F(h)

    def skull(q):
        s = sym(q); d = ellipsoid(q, (0, .50, .24), (1.14, 1.20, .92)); d = smin(d, ellipsoid(s, (.76, .42, -.24), (.58, .72, .66)), .35); d = smin(d, box(q, (0, 1.95, -.20), (.47, 1.02, .37), .26, rot(-7)), .28)
        d = smin(d, ellipsoid(s, (.30, 2.52, -.40), (.33, .46, .33)), .12); d = smin(d, box(s, (.50, 1.40, .60), (.46, .30, .13), .10, rot(14, -24, -14)), .12)
        e = np.minimum(ellipsoid(q, (1.02, .02, .98), (.46, .24, .50), rot(0, 20, 0)), ellipsoid(q, (-1.02, .02, .98), (.46, .24, .50), rot(0, -20, 0))); e = sub(e, ellipsoid(s, (1.07, .28, 1.03), (.28, .20, .32)), .05); e = sub(e, sphere(q, (-1.50, .05, 1.36), .36), .04); d = smin(d, e, .14)
        return sub(d, ellipsoid(s, (.55, 1.62, .33), (.28, .24, .15), rot(0, -16, 0)), .06)
    face = lambda P: step(1.15, .45, loc(P)[:, 1])
    ue = lambda P: (lambda q: body_uv(q, .0, .9, 12, .72, .25))(loc(P))
    fp = fur_paint(ue, 12, 5, mask=face, frost=.75)

    def head_paint(P, N, c):
        q = loc(P); s = sym(q); col = fp(P, N, c); white = step(.7, 2.1, q[:, 1]) * step(.24, .55, fbm(P, 1.3, 9, 3) + .30 * np.clip(N[:, 2], 0, 1)); col = mix(col, hexrgb("#a9bdd2")[None], white * .85)
        col = mix(col, hexrgb("#120d18")[None], step(.14, .0, ellipsoid(s, (.55, 1.60, .32), (.33, .30, .19), rot(0, -16, 0))) * .95); col = mix(col, hexrgb("#2a1c26")[None], step(.05, -.02, ellipsoid(s, (1.07, .28, 1.03), (.30, .22, .34))) * .85); return mix(col, hexrgb("#1a1118")[None], step(-.50, -.60, q[:, 2]) * step(1.0, 1.3, q[:, 1]) * .9)
    cr.add("Head", furry(lambda P: skull(loc(P)) * h, ue, 12, .24, 5, face), head_paint, detail=2.4, flat=True)
    cr.add("Head", lambda P: (lambda q: smin(box(q, (0, 2.90, .02), (.30, .16, .19), .10, rot(-10)), box(q, (0, 2.94, -.18), (.12, .10, .14), .06), .06))(loc(P)) * h, ("plain", dict(base="#1d1520", var=.2)), tris=90)
    fang = lambda x, y, z, L, r, up=-1: mesh.lathe(H + A(x, y, z) * h, H + A(x * 1.04, y + .04, z + up * L) * h, [(0, r * h), (.5, r * .72 * h), (1, 0)], 4)
    row = lambda q, up: sum((fang(s * x, y, z, L, r, up) for s in (-1, 1) for x, y, z, L, r in q[1:]), fang(q[0][0], *q[0][1:], up) + fang(-q[0][0], *q[0][1:], up))
    cr.add("Head", row([(.31, 2.66, -.52, .52, .105), (.10, 2.82, -.52, .22, .06), (.36, 2.28, -.52, .26, .075), (.37, 1.98, -.52, .32, .08), (.38, 1.66, -.50, .22, .07)], -1), "bone")
    cr.add("Glow_Eyes", mesh.ball(H + A(.54, 1.52, .32) * h, A(.22, .14, .10) * h, 7, 4, rot(0, -18, 0)) + mesh.ball(H + A(-.54, 1.52, .32) * h, A(.22, .14, .10) * h, 7, 4, rot(0, 18, 0)), "eye", on="Head")
    jaw = lambda q: smin(box(q, (0, 1.78, -.88), (.38, .86, .15), .12, rot(-4)), ellipsoid(q, (0, .9, -.74), (.74, .55, .40)), .2)
    cr.add("Jaw", lambda P: jaw(loc(P)) * h, lambda P, N, c: mix(fp(P, N, c), hexrgb("#1a1118")[None], step(.45, .75, N[:, 2]) * .95), flat=True)
    cr.add("Jaw", row([(.27, 2.48, -.78, .42, .09), (.09, 2.56, -.78, .18, .055), (.31, 2.10, -.78, .20, .07), (.32, 1.75, -.78, .24, .07)], 1), "bone")
    cr.add("Jaw", join(icicle(H + A(x, y, -.96) * h, L, .19, (0, -.10), 4, i) for i, (x, y, L) in enumerate(((-.28, 2.35, .8), (.04, 2.50, 1.5), (.30, 2.25, .6), (-.12, 2.0, 1.1), (.24, 1.75, .9), (-.36, 1.6, .65)))), "bone", crease=1)

    # ---- ruff
    cr.add("Ruff", mesh.ring(RUFF_C + A(0, -.04, 0), 1.40, .36, RUFF_AX, 14, 5), cloth_paint("#3b3564", "#3b3564", 3.0, seed=4), crease=30)
    cr.add("Ruff", tier(5.15, .80, 15, 3, 1.7, 0, rips=((20, .42), (-62, .5), (-118, .3))), cloth_paint("#b9ada6", "#4d4686", 5.15, seed=1), crease=20)
    cr.add("Ruff", tier(3.45, .62, 12, 8, -.55, .45, rips=((48, .4),)), cloth_paint("#5a5396", "#c2b7ae", 3.45, seed=2), crease=20)

    # ---- legs
    def limb(name, a, b, r0, r1, n, extra=None, amp=.24, seed=7, **kw):
        a, b = A(*a), A(*b); f = lambda P: capsule(P, a, b, r0, r1); g = (lambda P: smin(f(P), extra(P), .6)) if extra else f; uu = lambda P: limb_uv(P, a, b, n, 1.5); (cr.pair if "*" in name else cr.add)(name, furry(g, uu, n, amp, seed), fur_paint(uu, n, seed), flat=True, **kw)
    limb("LeftFrontUpper", j("LeftFrontUpper"), j("LeftFrontLower"), 1.42, 1.02, 9, seed=11); limb("LeftFrontLower", j("LeftFrontLower"), j("LeftFrontPaw"), .98, .80, 7, seed=12)
    limb("RightFrontUpper", j("RightFrontUpper"), j("RightFrontLower"), 1.5, 1.25, 9, seed=13); limb("RightFrontLower", j("RightFrontLower"), j("RightFrontPaw"), 1.2, 1.1, 8, seed=14)
    ell = lambda P: capsule(P, j("LeftFrontUpper"), j("LeftFrontLower"), 1.42, 1.02)
    cr.add("LeftFrontUpper", ic(ell, [(-2.0, .9, 4.0), (-2.5, 1.0, 3.9), (-2.9, 1.5, 4.0)], .95, .20), ice_paint("#c4e2f1", "#6a9cc4", seed=7), crease=1)
    limb("*HindUpper", j("RightHindUpper"), j("RightHindLower"), 1.5, 1.12, 9, lambda P: ellipsoid(P, (2.0, -2.9, 5.5), (1.4, 1.95, 2.3)), seed=15); limb("*HindLower", j("RightHindLower"), j("RightHindPaw"), 1.08, .84, 7, seed=16)

    def paw(cx, y0, y1, w):
        def f(P):
            d = smin(capsule(P, (cx, y0, .95), (cx, (y0 + y1) / 2, .55), .88, .72), ellipsoid(P, (cx, y1 - .75, .42), (w, .95, .62)), .35)
            for i in range(5): x = (i - 2) * w * .44; d = smin(d, ellipsoid(P, (cx + x, y1 - .22 - .10 * abs(i - 2), .36), (w * .27, .50, .42)), .06)
            return d
        return f

    def talons(cx, y1, w): return sum((mesh.lathe((cx + (i - 2) * w * .44, y1 + .02 - .10 * abs(i - 2), .42), (cx + (i - 2) * w * .52, y1 + .95 - .10 * abs(i - 2), .03), [(0, .17), (.45, .13), (1, 0)], 4) for i in range(1, 5)), mesh.lathe((cx - 2 * w * .44, y1 - .18, .42), (cx - 2 * w * .52, y1 + .75, .03), [(0, .17), (.45, .13), (1, 0)], 4))
    cr.add("LeftFrontPaw", paw(-2.25, 2.7, 4.9, 1.15), ("fur", dict(flow=(0, .6, -.6))), flat=True); cr.add("LeftFrontPaw", talons(-2.25, 4.9, 1.15), "claw")
    cr.pair("*HindPaw", paw(2.3, -3.8, -1.3, 1.15), ("fur", dict(flow=(0, .6, -.6))), flat=True); cr.pair("*HindPaw", talons(2.3, -1.3, 1.15), "claw")

    # ---- club
    C = CLUB; lump = [chunk(C + A(.02, .1, -.45), (1.95, 2.25, 2.3), 18, 4, z0=0), chunk(C + A(.1, 1.45, -.9), (1.7, 1.65, 1.85), 13, 9, z0=0), chunk(C + A(.1, -1.15, -.8), (1.7, 1.5, 1.9), 13, 7, z0=0), chunk(C + A(0, -.35, 1.45), (1.65, 1.75, 1.4), 13, 5)]; club = join(lump)
    q = np.random.default_rng(2); W = lambda x, y, z: C + A(x, y, z)
    for a, b, r in ((W(.8, -.4, .7), W(1.75, -1.2, 5.6), 1.0), (W(.6, -1.2, .4), W(1.55, -2.6, 3.6), .80), (W(.7, .9, .5), W(1.5, 2.6, 4.0), .80), (W(.5, 1.5, -.2), W(1.0, 4.1, 1.5), .85), (W(.5, -.3, -.5), W(1.95, -.7, 1.7), .85), (W(-.1, 1.5, -.9), W(-.3, 3.7, -.6), .80), (W(-.3, .8, .7), W(-1.1, 2.1, 2.2), .55)): club = crystal(a, b, r, 5, int(q.integers(999)), tip=.80) + club
    cr.add("RightFrontPaw", club, ice_paint(), crease=1)
    # a tambourine from its dancing days, frozen into the outside
    tc, tx = C + A(1.45, 1.15, .15), unit(A(.90, .40, .12)).astype(float); TM = frame(tx, (0, 0, 1)); hoop = lambda r0, r1, w, n=14: ring_band(tc, TM, r0, r1, w, n)
    cr.add("RightFrontPaw", hoop(1.02, 1.22, .42), ("wood", dict(base="#7c3b50", dark="#2f1826", light="#c9b7b4")), crease=30)
    cr.add("RightFrontPaw", sum((disc(tc + TM @ (A(np.cos(t), np.sin(t), 0) * 1.12), TM @ A(-np.sin(t), np.cos(t), .15), .33, .07) for t in np.radians((52, 100, 148, -8))), disc(tc + TM @ (A(np.cos(3.5), np.sin(3.5), 0) * 1.12), TM @ A(-np.sin(3.5), np.cos(3.5), .15), .33, .07)), ("verdigris", dict(amount=.3)), crease=30)
    cr.add("RightFrontPaw", mesh.plate([(1.05 * np.cos(t), 1.05 * np.sin(t)) for t in np.radians((-70, -40, -10, 20))] + [(.35, .52), (.52, .10), (.05, .02), (.12, -.55)], .06).at(tc + tx * .1, np.stack([TM[:, 0], -TM[:, 2], TM[:, 1]], 1)), ("cloth", dict(base="#b9ada6")), crease=30)
    cr.add("Glow_Club", seams(lump, .85, .125), VIOLET, on="RightFrontPaw", tris=620, ball=False)
    return cr.fill()
