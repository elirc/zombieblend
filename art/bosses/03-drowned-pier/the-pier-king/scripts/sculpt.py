"""The Pier King: a long, low stretch of drowned pier, lashed together with chain and walking on six crooked piles.  The mooring posts round its front end stand up like a crown, and it bites with loose planks."""
from kit import *
from kinglib import *
from kingclips import CLIPS

FRONT, MID, REAR = 1.95, -1.75, -5.55                                                      # where the three pairs of piles stand (y)


def skeleton():
    g = Rig("multi", 11.8); g.size = dict(height=11.8, body=5.0, reach=3.6, hips=2.1, knee=3.2, thin=1.0)
    g.add("Root", None, (0, .1, 4.95), "Deck", dict(x=(-40, 40), y=(-180, 180), z=(-40, 40)), r=.6)
    g.add("Stern", "Root", (0, -3.05, 4.95), limits=dict(x=(-32, 32), y=(-24, 24), z=(-24, 24)), r=.5)
    add_head(g, "Root", None, (0, 3.15, 5.05), (0, 4.05, 4.15), r=(.6, .55, .4)); g.limit("Head", x=(-48, 44), y=(-40, 40), z=(-24, 24)); g.limit("Jaw", x=(-52, 30), y=(-8, 8), z=(-10, 10))
    P = dict(Front=((1.55, FRONT, 4.95), (3.64, FRONT + .30, 5.05), (3.46, FRONT + .20, .85), "Root", .34), Mid=((1.55, MID, 4.95), (3.70, MID - .10, 5.20), (3.50, MID - .20, .85), "Root", .67), Rear=((1.50, REAR, 4.68), (3.62, REAR - .35, 4.90), (3.40, REAR - .25, .85), "Stern", .0))
    for s, n in ((1, "Right"), (-1, "Left")):
        for q, (h, k, a, par, ph) in P.items(): m = np.array([s, 1, 1]); add_leg(g, n + q, par, np.array(h) * m, np.array(k) * m, np.array(a) * m, (.50, .52, .46), toe=.5, phase=(ph + (.5 if s < 0 else 0)) % 1)
    g.add("LampPost", "Stern", (1.35, -7.05, 5.05), limits=dict(x=(-30, 30), y=(-20, 20), z=(-20, 20)), r=.3, dangle=dict(stiff=1.5, damp=.2, hang=0, max=14)); g.add("Lamp", "LampPost", (2.75, -8.55, 8.95), limits=dict(x=(-80, 80), y=(-20, 20), z=(-80, 80)), r=.14, dangle=dict(stiff=.9, damp=.16, hang=1, plumb=True, max=70))
    for n, p, par in (("KelpRight", (2.62, -3.75, 5.0), "Stern"), ("KelpLeft", (-2.55, -4.0, 5.0), "Stern")): g.add(n, par, p, limits=dict(x=(-60, 60), y=(-20, 20), z=(-70, 70)), r=.14, dangle=dict(stiff=.9, damp=.2, hang=.9, max=50))
    return g


def make():
    rig = skeleton(); st = style("pier"); H = rig.H
    cr = Creature("The Pier King", rig, st, asym="the railing stands on its LEFT side only; the lamp post leans off the stern on its RIGHT", clips=CLIPS, hero=dict(clip="bite", t=1.9, yaw=-32, pitch=3, attack="bite"))
    old, dark, pale = timber(st, "#6f5d49", seed=3), timber(st, "#4a3a2c", seed=9, bleach=.35, light="#8d8069"), timber(st, "#85755d", seed=15, bleach=.85, light="#c9bfa6"); along = timber(st, "#4f3f30", seed=21, axis=(0, 1, 0), bleach=.4, light="#978a72"); up_ = timber(st, "#5d4c3a", seed=27, axis=(0, 0, 1), bleach=.55)
    crust = st("skin", 5, base="#454841", weed="#38391f", amount=.8); copper = st("plate", 4, base="#86602a", amount=.9); rust = ("metal", dict(base="#4a3f3a", rust="#8a4a22", rusty=.85, shine="#b59a80", k=1.4)); kelp = st("cloth", 3, base="#2f301b", light="#6b6436", dark="#11110a"); cold = st("glow", 2, hot="#8ec6ff"); shell = st("bone", 3, base="#b9b093")
    lies = lambda ax, sd: tuple(timber(st, c, seed=sd + i, axis=ax, bleach=b, light=l) for i, (c, b, l) in enumerate((("#6f5d49", .6, "#b3a68c"), ("#4a3a2c", .35, "#8d8069"), ("#85755d", .85, "#c9bfa6")))); old_y, dark_y, pale_y = lies((0, 1, -.33), 51); old_z, dark_z, pale_z = lies((0, .1, 1), 61)      # the same three woods with the grain the other way
    W3 = (old, dark, pale); rnd = np.random.default_rng(11)

    def deck(part, y0, y1, n, z, half, skip=(), broken={}, tilt=0.0, rag=.35, w=None):
        """Boards from y0 back to y1; z(y) is the height of the deck, half(y) half its width."""
        for k in range(n):
            if k in skip: continue
            y = y0 + (y1 - y0) * (k + .5) / n; a, b = broken.get(k, (-1, 1)); h = half(y)
            m = board(a * h - rnd.uniform(0, .25) * (a == -1), b * h + rnd.uniform(0, .25) * (b == 1), y, z(y) + rnd.uniform(-.03, .05), (w or abs(y1 - y0) / n * .93), .22, rnd.uniform(-2.2, 2.2), tilt + rnd.uniform(-3, 3), rnd.uniform(-1.2, 1.2), rag, int(rnd.integers(999))); cr.add(part, m, W3[int(rnd.integers(3))], crease=30)

    # ---- the middle of the pier
    zt = 5.72; flat = lambda y: zt
    deck("Deck", 3.0, -3.0, 9, flat, lambda y: 2.72, skip=(5,), broken={4: (-1, .1), 6: (-.35, 1)})
    for x in (-1.85, 0, 1.85): cr.add("Deck", beam((x, 3.1, 5.36), (x, -3.25, 5.36), .42, .50), along, crease=30)
    for y in (FRONT, MID): cr.add("Deck", beam((-1.95, y, 4.95), (1.95, y, 4.95), .98, .84), dark, crease=30)
    cr.add("Deck", rod((-2.3, -3.05, 4.95), (2.3, -3.05, 4.95), .34, n=8), dark); cr.add("Deck", rod((-2.2, 3.15, 5.05), (2.2, 3.15, 5.05), .36, n=8), dark)
    # ---- the stern: sags, and ends in torn boards
    zs = lambda y: 5.66 + .10 * (y + 3.0) - .035 * (y + 3.0) ** 2 * (y < -5)
    deck("Stern", -3.2, -8.1, 7, zs, lambda y: 2.55 - .06 * (-y - 3), broken={3: (-1, .45), 5: (-.7, 1), 6: (-1, .3)}, tilt=-6, rag=.55)
    for x, y1 in ((-1.7, -8.0), (.1, -7.2), (1.7, -8.6)): cr.add("Stern", beam((x, -2.95, 5.30), (x, y1, zs(y1) - .42), .40, .46), along, crease=30)
    cr.add("Stern", beam((-1.9, REAR, 4.68), (1.9, REAR, 4.68), .98, .84), dark, crease=30); cr.add("Stern", sum((ball((x, -3.05, 4.95), .44, 8, 5) for x in (-1.7, 0, 1.7)), None), dark)

    # ---- the head: the end of the pier has come loose and tips up.  Under its boards sits a crust of barnacles with a face in it
    hw = lambda y: 2.95 - .10 * max(y - 5.4, 0) ** 2; zh = lambda y: 5.95 + .17 * (y - 3.3)
    deck("Head", 7.7, 3.4, 6, zh, hw, broken={0: (-.95, .62), 2: (-.8, 1)}, tilt=9.6, rag=.3)
    for x in (-1.9, 1.9): cr.add("Head", beam((x, 3.2, 5.50), (x, 7.2, 6.28), .42, .46), along, crease=30)
    cr.add("Head", rod((-1.9, 3.15, 5.05), (1.9, 3.15, 5.05), .46, n=8), dark)
    EY = [v(s * 1.02, 7.00, 5.38) for s in (1, -1)]
    def face(P):
        a = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1); d = box(a, (0, 4.85, 5.35), (2.25, 1.75, .55), .5, rot(9, 0, 0)); d = smin(d, ellipsoid(a, (1.95, 6.05, 4.95), (.80, 1.05, .68)), .35); d = smin(d, ellipsoid(a, (0, 6.75, 5.05), (.62, .75, .55)), .30)
        d = smin(d, chain(a, [(.10, 7.05, 5.85), (1.10, 7.22, 6.02), (2.10, 6.65, 5.95)], [.30, .34, .30], .1), .20); d = d + lumps(P, 5, .12, 1.3); d = sub(d, ellipsoid(a, (1.02, 7.15, 5.36), (.52, .62, .36), rot(0, -14, 0)), .10)
        return sub(d, ellipsoid(P, (0, 5.7, 4.45), (1.55, 1.9, .55)), .2)
    maw = [(v(0, 5.0, 4.2), 2.3, .95)] + [(e + v(0, .35, 0), .95, .8) for e in EY]
    cr.add("Head", face, lit_by(crust, maw), detail=2.2)
    cr.add("Head", beam((-2.75, 7.05, 6.56), (.10, 7.70, 5.86), .52, .50), old, crease=30); cr.add("Head", beam((2.80, 7.00, 6.64), (-.02, 7.86, 5.80), .52, .50), dark, crease=30)       # heavy brow, broken in the middle
    def gaze(P, N, c):
        d = np.min([length((P - e - v(0, .2, 0)) * v(1, 0, 1.3)) for e in EY], 0); return mix(mix(np.tile(hexrgb("#e6f2ff"), (len(P), 1)), hexrgb("#3f9bff")[None], step(.05, .20, d)), hexrgb("#0d2f9a")[None], step(.24, .42, d))
    gaze.lit = 1.0; cr.add("Glow_Eyes", sum((ball(e, (.46, .34, .30), 9, 5, rot(0, -14 * np.sign(e[0]), 0)) for e in EY), None), gaze, on="Head")
    TH = v(0, 4.55, 4.75)                                                                   # the light sits at the back of the throat, behind what is left of three boards
    def gullet(P, N, c):
        d = length((P - TH) * v(.72, .60, 1.0)); w = fbm(P, .8, 77, 2); return mix(mix(np.tile(hexrgb("#d9ebff"), (len(P), 1)), hexrgb("#3f9bff")[None], step(.35, .75, d + .3 * (w - .5))), hexrgb("#0a2468")[None], step(.85, 1.45, d + .4 * (w - .5)))
    gullet.lit = 1.0; cr.add("Glow_Maw", lambda P: ellipsoid(P, (0, 4.72, 4.66), (1.25, .85, .32), rot(9, 0, 0)), gullet, on="Head", tris=160)
    for k, (y, x0, x1, tz) in enumerate(((4.62, -1.6, .75, 3), (5.08, -.65, 1.7, -4), (5.60, -1.65, -.05, 6))): cr.add("Head", board(x0, x1, y, 4.28 + .20 * (y - 4.5), .24, .14, (4, -5, 7)[k], 9, tz, .4, 300 + k), dark, crease=30)
    # crown: the mooring posts go right through the deck.  Two of them come out below as tusks
    CROWN = ((-.06, 7.15, 5.3, .42, 0, 1), (1.98, 6.75, 4.3, .39, .85, 0), (-1.92, 6.80, 4.7, .41, 0, 1), (2.72, 5.35, 3.5, .36, 0, 1), (-2.74, 5.30, 3.3, .37, .9, 0), (2.60, 3.85, 2.4, .34, .7, 0), (-2.60, 3.80, 2.8, .34, 0, 1))
    tops = []
    for k, (x, y, h, r, br, cap) in enumerate(CROWN):
        out = np.array([x * .105, (y - 4.6) * .055, 0]) * h; a = np.array([x, y, zh(y) - .15]); b = a + out + [0, 0, h]; tusk = k in (1, 2); low = np.array([x * .97, y - .05, 4.75]) if tusk else a - (0, 0, .5); d = (b - a) / np.linalg.norm(b - a)
        cr.add("Head", post(low + (0, 0, .1), b, r, 20 + k, br), striped(up_, a, d, 1.55, crust, 6.9 + .25 * k % .7, seed=k, k=st.k), crease=40); tops.append((a, b, d, r))
        if tusk: cr.add("Head", mesh.lathe(low + (0, 0, .22), low + np.array([np.sign(x) * .10, .42, -1.35 - .25 * (k - 1)]), [(0, r * .99), (.30, r * .86), (.7, r * .45), (1, 0)], 7), pale_z, crease=30); cr.add("Head", coil(low + (0, 0, .15), low + (0, 0, .60), r * 1.12, .10, 3, 8), rust)
        if cap: cr.add("Head", mesh.lathe(b - d * .22, b + d * .62, [(0, r * 1.22), (.30, r * 1.28), (.42, r * .95), (1, 0)], 8), copper, crease=30)
        if k in (1, 3, 4): cr.add("Head", coil(a + d * (h * .52), a + d * (h * .52 + .62), r * 1.12, .10, 3, 8), "rope")
    hang = lambda i, f: tops[i][0] + (tops[i][1] - tops[i][0]) * f + (np.array([tops[i][0][0], tops[i][0][1] - 4.2, 0]) / max(np.hypot(tops[i][0][0], tops[i][0][1] - 4.2), .1)) * tops[i][3] * 1.1
    ringed = [hang(i, f) for i, f in ((6, .72), (4, .66), (2, .56), (0, .46), (1, .60), (3, .64), (5, .78))]; cr.add("CrownChain", chain_run(ringed, sag=.45, step=.66, L=.46, W=.30, r=.11), rust, on="Head")
    for k, (x, y, l, t_) in enumerate(((-1.22, 6.75, .80, 4), (-.60, 7.20, 1.12, -6), (.16, 7.25, .72, 3), (.84, 6.98, 1.02, -5), (1.40, 6.70, .66, 5))): cr.add("Head", plank((x, y, 5.22), (x + t_ * .01, y + .16, 4.72 - l), .50, .20, (0, 1, .1), .5, 90 + k), (pale_z, old_z)[k % 2], crease=30)       # upper teeth: broken board ends
    cr.add("Head", ring((0, 7.72, 5.10), .46, .11, (0, 1, .25), 12, 5), rust); cr.add("Head", ball((0, 7.62, 5.60), (.24, .26, .24), 7, 5), rust)       # a mooring ring through its nose

    for k, (x, y, z, r_, h_) in enumerate(((2.62, 6.55, 5.30, .30, .34), (2.70, 6.05, 5.05, .24, .28), (2.45, 6.75, 4.85, .22, .26), (-2.60, 6.30, 5.00, .32, .36), (-2.66, 5.70, 5.25, .24, .28), (-2.35, 6.85, 5.40, .20, .24), (2.68, 4.70, 5.20, .27, .30))): cr.add("Head", barnacle((x, y, z), (x, (y - 5) * .5, -.25), r_, h_, 7, k), shell)
    cr.add("Head", ribbon((-2.45, 7.18, 6.70), 2.3, .50, (-.35, 1, 0), .13, 7, 7) + ribbon((-2.05, 7.28, 6.62), 1.45, .40, (-.2, 1, 0), .12, 9, 5) + ribbon((-2.84, 6.75, 6.75), 1.75, .44, (-1, .5, 0), .12, 12, 5), kelp)       # kelp hangs over its left brow

    # ---- jaw: loose planks on a hinge, held by a batten and two chains
    J = rig.at("Jaw").astype(float); cr.add("Jaw", rod(J - (2.0, 0, 0), J + (2.0, 0, 0), .33, n=8), dark); cr.add("Jaw", rod(J - (2.92, 0, 0), J - (1.9, 0, 0), .24, n=7) + rod(J + (1.9, 0, 0), J + (2.92, 0, 0), .24, n=7), rust); cr.add("Head", sum((beam((x * 2.70, 4.25, 5.95), (x * 2.70, 4.02, 3.78), .46, .15, (x, 0, 0)) for x in (1, -1)), None), rust, crease=30); tip = []; dr = -.33
    for k, (x, yaw, L, w, dz) in enumerate(((-1.72, -7, 3.5, .74, .30), (-.90, 1, 4.35, .76, -.06), (-.05, -2, 3.9, .76, .10), (.82, 4, 4.6, .72, -.20), (1.66, 8, 3.4, .76, .22))):
        a = np.array([x, J[1] - .1, J[2] - .12]); b = a + np.array([np.sin(np.radians(yaw)) * L, L, dr * L + dz]); cr.add("Jaw", plank(a, b, w, .26, (0, .2, 1), .5, 70 + k), (dark_y, old_y, pale_y, dark_y, old_y)[k], crease=30); tip.append((a, b))
    cr.add("Jaw", beam((-2.2, 6.15, 3.19), (2.25, 6.30, 3.07), .44, .32), along, crease=30)
    for k, (i, f, l, sx) in enumerate(((0, .93, .95, -.12), (1, .95, 1.2, .1), (1, .72, .65, -.3), (2, .93, .8, -.1), (3, .95, 1.3, .05), (3, .72, .7, .32), (4, .92, 1.0, .1))): a, b = tip[i]; p = a + (b - a) * f + (sx, 0, 0); cr.add("Jaw", shard(p - (0, 0, .15), p + np.array([sx * .3, .34, l]), .22, 4, k), pale_z, crease=30)

    # ---- the piles it walks on.  They stand outside the deck and rise past it; stubs of the old cross timbers hold them
    CROOK = dict(RightFront=(-.42, .20, .08, -.12, .06, .10), LeftFront=(.05, -.34, -.38, .16, -.16, -.12), RightMid=(-.10, -.38, -.40, .22, -.22, .16), LeftMid=(-.46, .22, .02, .30, .02, -.24), RightRear=(-.36, -.30, .10, -.42, .02, .18), LeftRear=(.06, .34, -.42, -.10, -.18, -.16))
    for q, sd, above in (("Front", 1, 1.15), ("Mid", 2, 2.45), ("Rear", 3, 1.65)):
        for s, side in ((1, "Right"), (-1, "Left")):
            h, k, a = (rig.at(side + q + n).astype(float) for n in ("Upper", "Lower", "Foot")); d1, d2 = unit(k - h).astype(float), unit(a - k).astype(float); id_ = sd * 10 + (s > 0); above_ = above * (1.0 if s > 0 else .62 if q == "Mid" else 1.15)
            wood_ = timber(st, "#54432f", seed=id_, axis=tuple(d1), bleach=.6, k=.85); wet = crusted(timber(st, "#5a4938", seed=40 + id_, axis=tuple(d2), bleach=.75, slime=.4, k=.85), crust, lambda P, b_=2.2 + .5 * (sd % 2): (b_ - P[:, 2]) * .7, k=st.k, seed=id_)
            cr.add(side + q + "Upper", lambda P, h=h, k=k, d=d1, i=id_: smin(capsule(P, h - d * .15, k, .36, .40), torus(P, h + (k - h) * .55, .36, .15, frame(d)), .1) + lumps(P, i, .06, 1.6), wood_, detail=.7)
            x1, y1, x2, y2, lx, ly = CROOK[side + q]; top = k - d2 * above_ + np.array([lx * s, ly, 0]); p1, p2 = k + (a - k) * .36 + np.array([x1 * s, y1, 0]), k + (a - k) * .70 + np.array([x2 * s, y2, 0])
            cr.add(side + q + "Lower", lambda P, k=k, a=a, i=id_, top=top, p1=p1, p2=p2: curve(P, [top, k, p1, p2, a], [.38, .47, .44, .46, .52]) + lumps(P, i, .09, 1.5), wet, detail=1.15)
            if (q == "Mid") == (s > 0) or q == "Front": cr.add(side + q + "Lower", mesh.lathe(top - d2 * -.10, top - d2 * .50, [(0, .47), (.35, .50), (.5, .36), (1, 0)], 7), copper, crease=30)
            else: cr.add(side + q + "Lower", sum((shard(top + (.2 * np.cos(i * 1.57 + sd), .2 * np.sin(i * 1.57 + sd), -.15), top + (.26 * np.cos(i * 1.57 + sd), .26 * np.sin(i * 1.57 + sd), .5 + .28 * (i % 3)), .22, 4, i) for i in range(4)), None), old_z, crease=30)
            cr.add(side + q + "Lower", coil(k - d2 * .42, k + d2 * .38, .55, .15, 3, 8), "rope" if (sd + (s > 0)) % 2 else rust)
            cr.add(side + q + "Foot", lambda P, a=a, i=id_: smin(ellipsoid(P, (a[0], a[1], .42), (.66, .66, .46)), sphere(P, a, .54), .3) + lumps(P, 14 + i, .12, 1.6), crust, detail=.6)
            for i in range(6): t = i * 1.047 + .3 * sd; o = np.array([np.cos(t), np.sin(t), 0]); cr.add(side + q + "Foot", shard(a + o * .22 + (0, 0, .25), a * (1, 1, 0) + o * (.84 + .12 * (i % 2)) + (0, 0, .06), .36, 4, i + sd), (old_z, pale_z)[i % 2], crease=30)      # the end has split under the load and splays like toes
            rb = np.random.default_rng(50 + id_)
            for i in range(4): t = rb.uniform(0, 6.28); cr.add(side + q + "Lower", barnacle(p2 + (a - p2) * (u := rb.uniform(-.1, .75)) + v(.44 * np.cos(t), .44 * np.sin(t), 0), (np.cos(t), np.sin(t), .25), rb.uniform(.18, .27), rb.uniform(.18, .30), 6, i), shell)

    # ---- under the deck: a lump of crust with a light in it, slung in chain
    B = v(0, .15, 4.25)
    bulb = lambda P: ellipsoid(P, B, (1.25, 1.65, .92)) + lumps(P, 21, .12, 1.3); slit = lambda P: np.min([ellipsoid(P, B + v(s * 1.15, y, -.12), (.62, .46, .34), rot(0, 0, s * 8)) for s in (1, -1) for y in (-.62, .55)] + [ellipsoid(P, B + v(0, 1.62, -.10), (.55, .5, .34))], 0)
    cr.add("Belly", lambda P: sub(bulb(P), slit(P), .06), lit_by(crust, [(slit, .30, .9)]), on="Deck", detail=1.0); cr.add("Weak_Heart", lambda P: ellipsoid(P, B, (1.08, 1.46, .74)), "glow", on="Deck", tris=360, note="hangs under the deck between the piles; the stagger clip lifts the side of the pier to show it")
    for y in (-.45, .85): cr.add("Slings", chain_run([(1.7, y, 5.3), (1.42, y, 4.35), (.85, y, 3.45), (0, y, 3.18), (-.85, y, 3.45), (-1.42, y, 4.35), (-1.7, y, 5.3)], .36, .23, .09, .52, 6), rust, on="Deck")
    # chain lashings where the pier has come apart
    for part, y, z, h, w in (("Deck", 2.72, 5.35, .78, 3.0), ("Stern", -3.55, 5.28, .78, 2.85)): cr.add("Lash" + part, chain_run([(w, y, z + h * .55), (w, y, z - h * .75), (0, y, z - h * 1.0), (-w, y, z - h * .75), (-w, y, z + h * .55), (0, y, z + h * .78)], closed=True, step=.66), rust, on=part)

    # light between the boards
    gl = [board(-2.2, 2.2, y, z_, .34, .05, rag=0) for y, z_ in ((-.36, 5.58), (1.0, 5.56), (-1.7, 5.56))]; cr.add("Glow_Boards", sum(gl, None), cold, on="Deck", uv=.3)

    # ---- what is left of the promenade: railing on the left, lamp post at the stern
    paintw = blend(pale, dark, lambda P, N, c: 0 * P[:, 0])
    R_ = None
    for y, l in ((2.6, 1.75), (.3, 1.65), (-1.9, 1.35)): R_ = beam((-2.62, y, 5.6), (-2.78 - .05 * l, y - .06, 5.7 + l), .26, .26, (0, 1, 0)) + R_
    cr.add("Armor_Railing", R_ + beam((-2.86, 2.95, 7.42), (-2.86, .1, 7.32), .30, .16) + beam((-2.85, .55, 7.30), (-2.80, -2.6, 6.75), .28, .16) + beam((-2.78, 2.75, 6.62), (-2.76, -1.3, 6.45), .16, .14), timber(st, "#8f9490", light="#d8d6c8", seed=33, axis=(0, 1, 0), bleach=.8, slime=.2), on="Deck", crease=30)
    lp, la = rig.at("LampPost").astype(float), rig.at("Lamp").astype(float); pole = spline([lp - (0, 0, .5), lp + (-.06, -.02, 1.4), lp + (.10, -.22, 2.9), lp + (.55, -.70, 3.95), la + (-.24, .22, .34), la + (0, 0, .02)], 3)
    iron = st("plate", 6, base="#6f6a4a", amount=.8); cr.add("LampPost", sweep(pole, list(np.linspace(.20, .10, len(pole))), 6), iron); cr.add("LampPost", mesh.lathe(lp - (0, 0, .32), lp + (0, 0, .75), [(0, .42), (.25, .40), (.45, .27), (.8, .30), (1, .18)], 8), iron); cr.add("LampPost", ring(lp + (.10, -.22, 2.9), .22, .09, (.25, -.3, 1), 8, 4), iron)
    cr.add("Lamp", mesh.lathe(la + (0, 0, .10), la - (0, 0, .42), [(0, .08), (.25, .16), (.5, .42), (1, .52)], 8) + ring(la - (0, 0, 1.18), .22, .07, n=8, m=4), iron); cr.add("Glow_Lamp", ball(la - (0, 0, .78), (.42, .42, .46), 8, 5), "glow", on="Lamp")
    for n, s in (("KelpRight", 1), ("KelpLeft", -1)):
        p = rig.at(n).astype(float); m = None
        for k in range(3): m = ribbon(p + [.03 * s, .48 * k - .48, .10], (1.7, 2.5, 1.5)[k], .52, (s, .1 * k - .1, 0), .14, 80 + 5 * k + s, 6) + m
        cr.add(n, m, kelp); cr.add(n, ball(p, (.24, .75, .22), 8, 4), kelp); cr.add("Stern", rod(p + (-.10 * s, .1, .75), p + (0, 0, -.05), .10, n=5) + ball(p, .24, 6, 4), "rope")
    # old tyres hung along the right side as fenders
    for k, (y, z, r) in enumerate(((.95, 4.72, .74), (-.55, 4.50, .66))): cr.add("Armor_Fenders", ring((3.02, y, z), r, .27, (1, .06, .10), 14, 6) + ring((3.02, y, z), r * 1.33, .09, (1, .06, .10), 14, 4), ("dark", dict(base="#2a2827")), on="Deck", crease=40); cr.add("Armor_Fenders", chain_run([(2.72, y + .03, 5.95), (3.05, y + .02, 5.80), (3.05, y, z + r * .8)], .34, .22, .08, .42, 6), rust, on="Deck")
    return cr
