"""Kelpback: a drowned wolfhound, very long and quite bare, that a stand of kelp has taken root on.  The fronds stand higher than its legs and sway as if the sea were still there."""
from kit import *
from pierlib import *
from fronds import *
import moves

HC, HU = v(0, 5.62, 5.30), 1.27                                                          # middle of the skull, size of the head
#               name      on       base                H     W    out  sweep fwd  face twist
FRONDS = [Frond("Frond1", "Chest", (.34, 3.10, 6.95), 4.7, 1.60, 1.0, 1.3, .60, 30, 26, (.36, .68), 1),
          Frond("Frond2", "Chest", (-.32, 2.10, 7.20), 6.3, 1.80, -1.05, 2.1, .55, -10, 22, (.36, .68), 2),
          Frond("Frond3", "Chest", (.34, .80, 6.90), 5.3, 1.60, 1.25, 1.5, .35, 34, 30, (.36, .68), 3),
          Frond("Frond4", "Hips", (-.30, -.65, 6.66), 6.7, 1.85, -.85, 2.3, .40, 6, 26, (.36, .68), 4),
          Frond("Frond5", "Hips", (-.28, -3.10, 6.78), 5.0, 1.55, -.95, 2.2, .10, -12, 24, (.45,), 6),
          Frond("Frond6", "Hips", (.34, -1.95, 6.68), 2.3, 1.40, 0, 0, 0, 30, 6, (.42,), 5, [(0, 0, 0), (.10, .10, .75), (.26, .06, 1.55), (.50, -.10, 2.10), (.80, -.30, 1.75), (1.02, -.48, .95), (1.14, -.62, .0), (1.18, -.70, -1.0)], (.12, .30, .70, .95, .90, .55, .95, .95, .85, .70))]


def drowned(dark="#5b665b", mid="#959b87", pale="#cdc8ae", stain="#3a3c1a", bruise="#75636a", lamps=(), seed=0):
    """Bare skin that has been under water for years: grey-white and blotched, with brown runs under the weed and a blue shine near the floats."""
    L_ = np.array(lamps, F).reshape(-1, 3)

    def paint(P, N, c):
        a = fbm(P, .75, seed, 4); col = mix(fillcol(P, dark), hx(mid), step(.30, .52, a)); col = mix(col, hx(pale), step(.48, .66, fbm(P, (.9, .9, .6), seed + 3, 3) + .10 * step(.3, -.6, N[:, 2]))); col = mix(col, hx(bruise), step(.56, .72, fbm(P, 1.05, seed + 7, 3)) * .55)
        for fq, sd, lim in ((1.15, 31, .55), (2.3, 37, .50)):                                  # dappled like a seal
            d, _, cid = cells(P, fq, seed + sd, .95); r = .16 + .26 * ((cid * 7.7) % 1); w = step(.40, .60, fbm(P, .7, seed + sd + 2, 2) + .22 * N[:, 2] + .10 * step(3.0, 5.5, P[:, 2])); col = mix(col, hx("#2e3834"), step(r, r - .07, d) * (cid > 1 - lim) * w * .86)
        vein = ridge(P, (.8, .8, .55), seed + 11, 2); col = mix(col, hx("#46565c"), step(.94, .985, vein) * .45); run = stretched(P, (0, 0, 1), 2.6, .22, seed + 13, 2); hgt = step(3.6, 6.4, P[:, 2]) * step(-4.6, -3.4, P[:, 1]) * step(5.2, 4.2, P[:, 1]); col = mix(col, hx(stain), np.clip(hgt * (.35 + step(.45, .60, run)) + .8 * step(6.05, 6.5, P[:, 2]) * hgt, 0, 1) * .72)
        col = mix(col, hx("#2c3230"), step(.95, .25, P[:, 2]) * (.45 + .4 * noise(P, 1.6, seed + 5))); col = mix(col, hx("#262b24"), np.clip(.62 * c["cav"] + .30 * (1 - c["ao"]), 0, .8)); g = np.clip(N[:, 2], 0, 1) ** 2 * step(.50, .68, fbm(P, (2.0, 2.0, 1.0), seed + 15, 2)); col = mix(col, hx("#e2e6da"), np.clip(.40 * c["edge"] + .42 * g, 0, .75))
        if len(L_): Q = L_[None] - P[:, None]; r = np.sqrt((Q * Q).sum(2)); k = (np.clip((Q * N[:, None]).sum(2) / np.maximum(r, .05) * .6 + .4, 0, 1) * np.clip(1 - r / 1.25, 0, 1) ** 1.5).max(1); col = mix(col, np.clip(col * .6 + hx("#3f9bff") * .62, 0, 1), np.clip(k * 1.35, 0, .8))
        return col
    return paint


def make():
    rig = quadruped(shoulder=6.7, length=1.45, width=.60, leg=.64, hip=1.05, head=1.27, stance="dog", tail=True, paw=1.0)
    for n, p in dict(Root=(0, .95, 5.35), Spine=(0, -1.0, 5.55), Neck=(0, 3.30, 5.75), Head=(0, 5.10, 5.34), Jaw=(0, 5.62, 4.78), Tail=(0, -3.95, 5.72)).items(): rig.move(n, at=p)
    for s, n in ((-1, "Left"), (1, "Right")):
        for q, p in dict(FrontUpper=(.58, 2.55, 4.95), FrontLower=(.82, 1.85, 3.55), FrontPaw=(.80, 2.45, .95), HindUpper=(.56, -2.95, 5.25), HindLower=(.86, -2.05, 3.45), HindPaw=(.80, -3.60, 1.75)).items(): rig.move(n + q, at=(s * p[0], *p[1:]))
    for j, r in dict(Neck=.66, Head=.58, Jaw=.22, Tail=.20, Spine=.46).items(): rig.j[j]["r"] = r
    for j in rig.order:
        if j.endswith(("Upper", "Lower", "Paw")): rig.j[j]["r"] = .34 if "Upper" in j else .25 if "Lower" in j else .20
    for n in ("Left", "Right"): rig.limit(n + "FrontLower", x=(-145, 145)); rig.limit(n + "FrontPaw", x=(-138, 138))
    st = style("pier", look=Look(ao=.72, cav=.55, edge=.38, top=.18, cool=(.84, .94, 1.12), relief=.85))
    cr = Creature("Kelpback", rig, st, asym="the kelp frond over its RIGHT haunch is snapped and hangs down, and rope is wound round its RIGHT foreleg", clips=moves.CLIPS, hero=dict(clip="bite", t=2.36, yaw=-40, pitch=4, attack="bite"))
    lamps = [f.base for f in FRONDS]; skin = drowned(lamps=lamps, seed=4)
    moves.FRONDS[:] = FRONDS
    for f, tint in zip(FRONDS, (.25, -.35, .7, -.1, .45, .9)):
        f.rig(rig)
        for n, m in f.blades(): cr.add(n, m, kelp_paint(f, tint), crease=80)

    # ================================================================ trunk: a deep keel in front, hardly any waist, and a back that sags
    def barrel(P):
        q = sym(P); d = ellipsoid(P, (0, 1.85, 5.20), (.70, 1.55, 1.38), rot(12, 0, 0)); d = smin(d, capsule(P, (0, 2.45, 6.30), (0, -.1, 5.98), .34, .26), .5); d = smin(d, ellipsoid(P, (0, 2.95, 5.05), (.50, .62, .85), rot(22, 0, 0)), .45)
        d = smin(d, ellipsoid(q, (.50, 2.38, 5.55), (.25, .46, .86), rot(20, 0, 0)), .16); d = smin(d, capsule(P, (0, .7, 5.50), (0, -1.05, 5.60), .72, .43), .35); d = smin(d, capsule(P, (0, 2.6, 5.70), (0, 3.45, 5.74), .74, .66), .35)
        x = P[:, 1] + .33 * (P[:, 2] - 5.3); rib = np.clip(np.cos(x * 2 * np.pi / .46), -.4, 1); return d - .055 * rib * step(-.7, -.1, P[:, 1]) * step(2.2, 1.6, P[:, 1]) * step(6.15, 5.8, P[:, 2]) * step(4.0, 4.5, P[:, 2]) * step(.25, .45, np.abs(P[:, 0]))

    def rump(P):
        q = sym(P); d = capsule(P, (0, -.95, 5.58), (0, -2.7, 5.80), .44, .44); d = smin(d, ellipsoid(P, (0, -3.15, 5.66), (.52, .90, .56), rot(-14, 0, 0)), .3); d = smin(d, ellipsoid(q, (.46, -2.90, 5.15), (.33, .72, .92), rot(-14, 0, 0)), .16); d = smin(d, ellipsoid(q, (.40, -2.30, 6.10), (.16, .38, .22), rot(-20, 0, 0)), .08)
        k = np.round(np.clip(P[:, 1], -3.6, -1.2) / .42) * .42; return smin(d, ellipsoid(np.stack([P[:, 0], P[:, 1] - k, P[:, 2] - (6.18 + .02 * k)], 1), (0, 0, 0), (.16, .17, .16)), .06)
    trunk = dict(Chest=barrel, Hips=rump); rnd = np.random.default_rng(3); root = {"Chest": [], "Hips": []}; feet = {}
    for f in FRONDS:                                                                     # the holdfast: every stalk grips the body with a fist of roots
        g = f.base; b = snap(trunk[f.on], v(g[0] * .75, g[1] + .10, 6.4)); feet[f.name] = b; sd = np.sign(g[0])
        for i, d in enumerate(((sd, .5, -.9), (sd, -.55, -.9), (sd * .6, 1.1, -.3), (sd * .5, -1.1, -.3), (-sd * .9, .1, -.6))): root[f.on] += grow_lines(trunk[f.on], b, d, (6, 6, 3, 3, 4)[i], .40, int(rnd.integers(1e6)), .55, .135, .38)
        root[f.on].append((b - (0, 0, .1), b + (g - b) * .50, .27, .15))
    rootpaint = lambda P, N, c: mix(mix(mix(fillcol(P, "#4a3315"), hx("#8d6a2c"), step(.35, .62, fbm(P, 1.8, 3, 3))), hx("#16100a"), .8 * c["cav"]), hx("#cda95a"), .6 * c["edge"])
    for part, f in trunk.items(): cr.add(part, [(f, skin), (seg_sdf(root[part], k=.05), rootpaint)], join=.05, detail=1.35)
    neck = lambda P: smin(smin(capsule(P, (0, 3.2, 5.76), (0, 5.15, 5.40), .64, .48), capsule(P, (0, 3.4, 5.20), (0, 5.2, 4.98), .30, .20), .22), capsule(P, (0, 3.2, 6.25), (0, 4.9, 5.80), .16, .12), .15); cr.add("Neck", neck, skin)

    # ================================================================ head: a long hound's muzzle, sunken eyes, lips that have shrunk away from the teeth
    loc = lambda P: (P - HC) / F(HU); W_ = lambda x, y, z: HC + v(x, y, z) * HU

    def skull(P):
        p = loc(P); q = sym(p); d = ellipsoid(p, (0, .02, .06), (.55, .80, .48)); d = smin(d, ellipsoid(q, (.40, .08, -.16), (.21, .50, .36)), .12); a, b = v(0, .60, -.02), v(0, 2.12, -.18); t = np.clip((p[:, 1] - a[1]) / (b[1] - a[1]), 0, 1); c = a + (b - a) * t[:, None]; e = p - c; e[:, 0] *= 1.10; d = smin(d, (length(e) - (.43 - .16 * t + .05 * np.sin(t * 3.1))) * .88, .13)
        d = smin(d, ellipsoid(p, (0, 2.36, -.06), (.17, .15, .14)), .05); d = sub(d, ellipsoid(q, (.09, 2.49, -.08), (.045, .07, .05)), .02); d = smin(d, capsule(q, (.10, 1.10, .28), (.46, .38, .42), .07, .15), .07); d = smin(d, capsule(p, (0, -.75, .38), (0, .4, .50), .10, .06), .08)
        d = sub(d, sphere(q, (.37, .74, .19), .165), .05); d = sub(d, ellipsoid(q, (.40, 1.05, .02), (.10, .30, .10)), .06); d = d - .022 * np.clip(np.sin((p[:, 1] + .5 * p[:, 2]) * 26), -.2, 1) * step(1.1, 1.3, p[:, 1]) * step(2.1, 1.9, p[:, 1]) * step(-.05, .08, p[:, 2])
        d = smax(d, (-.34 + .05 * np.sin(p[:, 1] * 7.5) - .10 * step(.7, .1, p[:, 1])) - p[:, 2], .04); return d * F(HU)

    def face(P, N, c):
        p = loc(P); q = sym(p); col = skin(P, N, c); col = mix(col, hx("#1b1f22"), step(.10, .0, sphere(q, (.37, .78, .19), .15)) * .92); col = mix(col, hx("#16191b"), step(.03, -.01, ellipsoid(p, (0, 2.36, -.06), (.18, .16, .15)))); col = mix(col, hx("#4a3a44"), step(-.24, -.33, p[:, 2]) * step(.4, .7, p[:, 1]) * .8); return mix(col, hx("#2a1c26"), step(-.5, -.8, N[:, 2]) * step(.2, .5, p[:, 1]))
    cr.add("Head", skull, face, detail=2.2)

    def jawf(P):
        p = loc(P); q = sym(p); t = np.clip((p[:, 1] - .10) / 2.0, 0, 1); c = np.stack([p[:, 0] * 0, .10 + t * 2.0, -.52 - .26 * t + .03 * np.sin(t * 3.1)], 1); e = p - c; e[:, 2] /= .80; d = (length(e) - (.36 - .15 * t)) * .80; d = smin(d, capsule(q, (.33, .0, -.40), (.29, .55, -.56), .16, .15), .1); d = smin(d, ellipsoid(p, (0, 2.0, -.86), (.17, .22, .14)), .08); d = smax(d, p[:, 2] + .42 + .26 * t, .04); return sub(d, ellipsoid(p, (0, 1.15, -.46), (.17, .85, .16), rot(-7, 0, 0)), .04) * F(HU)
    cr.add("Jaw", jawf, lambda P, N, c: (lambda p: mix(skin(P, N, c), hx("#33202c"), step(.45, .75, N[:, 2]) * step(.24, .20, np.abs(p[:, 0]))))(loc(P)), detail=1.4)
    up, lo = [], []
    for s in (-1, 1):
        for y, x, L in ((.80, .33, .20), (1.05, .31, .27), (1.32, .29, .22), (1.60, .265, .30), (1.92, .235, .56), (2.16, .15, .26)): up.append((W_(s * x, y, -.26), W_(s * (x + .03), y + .03, -.36 - L), .055 * HU * (1 + L * .7), .045 * HU * (1 + L)))
        for y, x, L in ((.92, .25, .20), (1.20, .235, .26), (1.48, .215, .20), (1.80, .19, .46), (2.02, .10, .20)): t = (y - .1) / 2; lo.append((W_(s * x, y, -.52 - .26 * t), W_(s * (x + .05), y + .02, -.40 - .26 * t + L), .05 * HU * (1 + L * .7), .042 * HU * (1 + L)))
    cr.add("Head", mesh.teeth(up), "bone"); cr.add("Jaw", mesh.teeth(lo), "bone")
    ear = {}
    for s in (1, -1):                                                                    # laid back, as if the current had combed them
        a, b, w = W_(s * .42, -.18, .36), W_(s * (1.02 if s > 0 else .95), -1.22 if s > 0 else -.95, 1.12 if s > 0 else .95), unit(v(s * .10, .55, .75)); rows = []
        for t, h, cup in ((0, .32, .02), (.30, .38, .14), (.66, .25, .10), (1, .035, .0)): c = a + (b - a) * t + v(0, 0, .12 * math.sin(math.pi * t)); n = unit(np.cross(b - a, w)) * s; rows.append([c + w * h * HU, c - n * cup, c - w * h * HU * .8])
        cr.add("Head", mesh.sheet(rows, [.16, .13, .11, .07]), skin, crease=60)
    ob = [orb(W_(s * .36, .755, .185), (s * .75, .6, .12), .125) for s in (-1, 1)]; eyeball = lambda P, N, c: np.where((P[:, 0] < 0)[:, None], ob[0](P, N, c), ob[1](P, N, c)); eyeball.lit = 1.0
    cr.add("Glow_Eyes", sum((mesh.ball(W_(s * .36, .755, .185), .125, 8, 5) for s in (-1, 1)), None), eyeball, on="Head")

    # ================================================================ legs and tail
    def shoulder(P): d = ellipsoid(P, (.58, 2.45, 5.0), (.34, .60, .80), rot(22, 0, 0)); d = smin(d, capsule(P, (.62, 2.42, 4.75), (.82, 1.90, 3.62), .33, .24), .22); d = smin(d, capsule(P, (.62, 1.86, 4.70), (.84, 1.68, 3.75), .26, .15), .12); return smin(d, sphere(P, (.84, 1.62, 3.60), .17), .08)
    def forearm(P): d = capsule(P, (.82, 1.85, 3.55), (.80, 2.42, 1.0), .25, .18); d = smin(d, capsule(P, (.86, 2.02, 3.30), (.83, 2.22, 2.2), .21, .10), .10); return smin(d, sphere(P, (.80, 2.48, 1.14), .23), .08)
    def thigh(P): d = capsule(P, (.52, -2.90, 5.10), (.86, -2.10, 3.52), .50, .23); d = smin(d, capsule(P, (.58, -3.40, 4.85), (.86, -2.45, 3.6), .28, .13), .08); return smin(d, sphere(P, (.88, -1.92, 3.48), .19), .08)
    def shank(P): d = capsule(P, (.86, -2.05, 3.45), (.80, -3.52, 1.80), .24, .16); d = smin(d, capsule(P, (.87, -2.42, 3.38), (.84, -3.02, 2.62), .27, .11), .12); d = smin(d, capsule(P, (.84, -3.05, 2.62), (.80, -3.86, 1.90), .09, .15), .05); return smin(d, sphere(P, (.87, -1.90, 3.42), .17), .08)
    tide = lambda P: step(2.75, 1.75, P[:, 2] + 1.3 * (fbm(P, 1.1, 21, 2) - .5)) * step(.62, .85, P[:, 2] + .5 * (noise(P, 1.6, 23) - .5)); shell = growth_paint(skin, tide, 3.6, 6, shell="#b9ad8c", tint="#7d6a58")
    for n, f in (("FrontUpper", shoulder), ("HindUpper", thigh)): cr.pair("*" + n, f, skin)
    for n, f in (("FrontLower", forearm), ("HindLower", shank)): cr.pair("*" + n, lambda P, f=f: f(P) - growth(P, tide(P), 3.6, 6, .60), shell, detail=1.35)
    for e in ("Front", "Hind"): f, cl = toes(rig, "Right%sPaw" % e, .66, 1.30 if e == "Front" else 1.15, .19, 4, .74, 1.10, heel=(.74, .54, .42), split=.03, web=.07); cr.pair("*%sPaw" % e, lambda P, f=f: f(P) - growth(P, tide(P) * step(.66, .95, P[:, 2]), 3.6, 6, .60), growth_paint(skin, lambda P: tide(P) * step(.60, .85, P[:, 2]), 3.6, 6, shell="#b9ad8c", tint="#7d6a58"), detail=1.6); cr.pair("*%sPaw" % e, cl, "claw")
    ax, wa = v(-.02, .57, -2.6), v(.812, 2.06, 2.62); turns = [wa + unit(ax) * (.62 * t - .30) + rot(12, 0, 0) @ (.30 * v(math.cos(6.283 * 2.5 * t), math.sin(6.283 * 2.5 * t), 0)) for t in np.linspace(0, 1, 21)]      # a length of mooring rope, wound round and trailing
    end = [turns[-1], turns[-1] + v(.12, -.10, -.30), turns[-1] + v(.10, -.16, -.75), turns[-1] + v(.16, -.12, -1.10)]
    cr.add("RightFrontLower", mesh.sweep(turns, .085, 4, ref=(0, .2, 1)), hawser(turns, seed=5, twist=4.0), crease=70); cr.add("RightFrontLower", mesh.sweep(end, [.085, .08, .085, .13], 4), hawser(end, seed=6, twist=4.0), crease=70)
    cr.add("RightFrontLower", mesh.ring(turns[0] + v(.05, .02, .02), .17, .05, axis=(1, .4, 0), n=9, m=4), "plate")
    cr.add("Tail", lambda P: curve(P, [(0, -3.8, 5.76), (0, -4.6, 5.35), (0, -5.3, 4.55), (0, -5.85, 3.6)], [.24, .17, .12, .08], 4), skin)
    def bulb(P, N, c):
        B = np.array(lamps, F); i = ((P[:, None] - B[None]) ** 2).sum(2).argmin(1); q = P - B[i]; z = q[:, 2] / .37; a = np.arctan2(q[:, 1], q[:, 0]); ribs = step(.80, .97, np.cos(a * 5 + i * 1.3 + z)); n = .3 * (noise(P, 4, 2) - .5)
        col = mix(fillcol(P, "#1c55c8"), hx("#3f9bff"), step(-.95, -.35, z + n)); col = mix(col, hx("#d9ecff"), step(.75, .15, np.abs(z - .05) + n) * .85); return mix(col, hx("#1a4fc0"), ribs * .75)
    bulb.lit = 1.0; kelp = lambda P, N, c: mix(mix(mix(fillcol(P, "#23260c"), hx("#5f5c1c"), step(.30, .60, stretched(P, (.1, -.3, 1), 5, .8, 3))), hx("#a98635"), step(.60, .78, stretched(P, (.1, -.3, 1), 5, .8, 8)) * .7), hx("#d9c06a"), .6 * c["edge"])
    # ---- floats
    for part in trunk: cr.add("Glow_%sFloats" % part, sum((mesh.ball(f.base, (.32, .32, .37), 8, 4) for f in FRONDS if f.on == part), None), bulb, on=part)
    rnd = np.random.default_rng(8)
    for i, f in enumerate(FRONDS):                                                       # young blades round the foot of every stalk
        b = feet[f.name]
        for j, (dx, dy, dz, w) in enumerate(((.9 * np.sign(f.base[0]), .35, 1.05, .62), (-.35 * np.sign(f.base[0]), -.75, .95, .50))): k = rnd.uniform(.8, 1.25); cr.add(f.on, leaflet(b - (0, 0, .05), b + v(dx, dy, dz) * k, w * k, (.35, 1, .1) if j == 0 else (1, .3, 0), .18, i + j, 3), kelp, crease=75)
    cr.add("Tail", leaflet((0, -5.62, 4.0), (.10, -6.25, 2.35), .70, (.5, 1, .3), .22, 1), kelp, crease=75)
    return cr
