"""Starter anatomy: shapes that size themselves to a rig (plain numpy).

Each function takes the rig and returns a shape f(P) (or a mesh.Mesh) in place, ready for cr.add(part, shape, paint).
They are a base to sculpt on, not a finished look: wrap them, cut them, add to them -
    base = shapes.dog_chest(rig);   f = lambda P: smin(base(P), ellipsoid(P, (0, 1, 4), (.8, .9, .7)), .2) + lumps(P, 3, .04)
Limbs are written for the RIGHT side (x > 0) and used with cr.pair.
"""
import mesh
from rig import *

UP = np.array([0, 0, 1.0])


def add(*fs, k=.06):
    """Soft union of several shapes as one shape."""
    fs = [f for f in fs if f is not None]

    def g(P):
        d = fs[0](P)
        for f in fs[1:]: d = smin(d, f(P), k)
        return d
    return g


def cut(f, *holes, k=.03):
    """f with other shapes removed."""
    def g(P):
        d = f(P)
        for h in holes: d = sub(d, h(P), k)
        return d
    return g


def rough(f, amp=.03, freq=2.0, seed=0): return lambda P: f(P) + lumps(P, seed, amp, freq)


def limb(rig, part, r0, r1, bulge=0.0, at=.35, out=(0, 0, 0), end=None, k=.05):
    """Tapered limb from a part's joint to its child's joint (or to the point `end`).  bulge: extra muscle radius at `at` along the way, pushed towards `out`."""
    a = rig.at(rig.by_part[part]); ks = rig.kids(part); b = np.asarray(end, F) if end is not None else rig.at(ks[0]); L = float(np.linalg.norm(b - a)); c = a + (b - a) * at + np.asarray(out, F) * r0; M = frame(b - a)

    def f(P):
        d = capsule(P, a, b, r0, r1); return smin(d, ellipsoid(P, c, (r0 + bulge, r0 + bulge, L * .36), M), k * 3) if bulge else d
    return f


# ================================================================ dogs
def _S(rig): return rig.size["shoulder"]


def dog_chest(rig, deep=1.0, wide=1.0, muscle=1.0, ribs=0.0, withers=1.0):
    """Ribcage, withers and shoulder muscle.  deep, wide: ribcage size.  ribs: depth of rib grooves in studs."""
    z = rig.size; S = z["shoulder"]; X, Y = S * z["width"] * z["bulk"], S * z["length"]; m = (S + z["belly"]) / 2; sp = rig.at("Spine"); fr = [rig.at(l["up"]) for l in rig.legs if "Front" in l["name"] and l["side"] > 0]

    def f(P):
        q = sym(P); d = ellipsoid(P, (0, .13 * Y, m - .01 * S), (.215 * X * wide, .27 * Y, (S - z["belly"]) * .50 * deep)); d = smin(d, ellipsoid(P, (0, .10 * Y, S - .135 * S), (.13 * X, .20 * Y, .125 * S * withers)), .10 * S); d = smin(d, ellipsoid(P, (0, .30 * Y, m - .02 * S), (.155 * X, .13 * Y, .20 * S * deep)), .08 * S)
        d = smin(d, capsule(P, (0, .05 * Y, m), sp, .19 * S * min(z["bulk"], 1.2), .165 * S * min(z["bulk"], 1.2)), .08 * S)
        for h in fr: d = smin(d, ellipsoid(q, h + v(-.02 * X, .0, .03 * S), (.10 * X * muscle, .135 * S * muscle, .19 * S * muscle), rot(14, 0, 0)), .06 * S)
        return d + ribs * np.clip(np.sin(P[:, 1] * 2 * np.pi / (.075 * S) + P[:, 2] * 1.2), -1, 1) * step(.30 * Y, .02 * Y, P[:, 1]) * step(S * .95, S * .8, P[:, 2]) if ribs else d
    return f


def dog_hips(rig, wide=1.0, muscle=1.0, tuck=1.0):
    """Waist, pelvis and rump.  tuck < 1 gives a wasp waist, > 1 a barrel."""
    z = rig.size; S = z["shoulder"]; X, Y = S * z["width"] * z["bulk"], S * z["length"]; sp = rig.at("Spine"); hd = [rig.at(l["up"]) for l in rig.legs if "Hind" in l["name"] and l["side"] > 0]; hz = hd[0][2] if hd else z["leg"] * S * z["hip"]; c = v(0, z["hip_y"], hz + .03 * S); w = .165 * S * min(z["bulk"], 1.2)

    def f(P):
        q = sym(P); d = capsule(P, sp, c, w, .155 * S * tuck * min(z["bulk"], 1.2)); d = smin(d, ellipsoid(P, c + v(0, -.03 * Y, .0), (.165 * X * wide, .17 * Y, .165 * S)), .08 * S)
        for h in hd: d = smin(d, ellipsoid(q, h + v(-.02 * X, 0, -.01 * S), (.095 * X * muscle, .13 * S * muscle, .16 * S * muscle)), .06 * S)
        return d
    return f


def dog_neck(rig, pre="", thick=1.0, crest=0.0):
    """Neck between chest and head; pre "Left"/"Right" on two-headed dogs.  crest: raises a mane ridge."""
    a, b = rig.at(pre + "Neck"), rig.at(pre + "Head"); r0, r1 = rig.j[pre + "Neck"]["r"] * thick, rig.j[pre + "Head"]["r"] * thick; S = _S(rig); t = a - (b - a) * .25

    def f(P):
        d = capsule(P, t, b, r0, r1); return smin(d, capsule(P, a + v(0, -.02 * S, r0 * .75), b + v(0, 0, r1 * .8), .05 * S * (1 + crest), .035 * S * (1 + crest)), .08 * S) if crest else d
    return f


def head_frame(rig, pre=""):
    """-> origin (skull centre-ish), unit u.  A point (x, y, z) * u + origin: y forward along the muzzle, z up.  The nose tip is near y = 1.5, the brow near (.26, .66, .36)."""
    return rig.at(pre + "Head"), rig.size["head"]


def dog_head(rig, pre="", muzzle=1.0, width=1.0, skull=1.0, brow=1.0, cheek=1.0, snout=1.0, sockets=1.0):
    """Upper head with a flat palate, open eye sockets and a nose.  muzzle: length (.5 pug, 1.4 borzoi).  snout: thickness of the muzzle.  width: overall head width."""
    o, u = head_frame(rig, pre); w = width; m = muzzle

    def f(P):
        p = (P - o) / F(u); q = sym(p); d = ellipsoid(p, (0, .26, .15), (.46 * w * skull, .54 * skull, .43 * skull)); d = smin(d, ellipsoid(q, (.27 * w, .30, -.02), (.21 * w * cheek, .36, .27 * cheek)), .12)
        a, b = v(0, .52, .02), v(0, .52 + .80 * m, -.045); t = np.clip((p[:, 1] - a[1]) / (b[1] - a[1]), 0, 1); r = (.34 - .10 * t) * snout; c = a + (b - a) * t[:, None]; e = p - c; e[:, 0] /= max(w, .5); e[:, 2] *= 1.12; d = smin(d, (length(e) - r) * .85, .10)
        d = smin(d, ellipsoid(p, b + v(0, .13 * snout, .13 * snout), (.135 * snout * w, .10, .095 * snout)), .035); d = smin(d, ellipsoid(q, (.225 * w, .63, .33), (.19 * w, .25, .085 * brow), rot(-16, 14, 0)), .06)
        if sockets: d = sub(d, sphere(q, (.27 * w, .78, .20), .125 * sockets), .04)
        d = smax(d, plane(p, (0, 0, -.135), (0, .10, -1)) if m > 0 else d, .05) if m else d
        d = np.where(p[:, 1] < .40, smin(d, ellipsoid(p, (0, .18, -.05), (.36 * w, .40, .34)), .05), d); return d * F(u)
    return f


def dog_jaw(rig, pre="", muzzle=1.0, width=1.0, chin=1.0, drop=0.0):
    """Lower jaw that closes against dog_head.  chin: depth.  drop: gap that stays open in the rest pose (0.1 shows teeth)."""
    o, u = head_frame(rig, pre); j = (rig.at(pre + "Jaw") - o) / u; w, m = width, muzzle

    def f(P):
        p = (P - o) / F(u); t = np.clip((p[:, 1] - j[1]) / (.92 * m + .16), 0, 1); c = np.stack([p[:, 0] * 0, j[1] + t * (.92 * m + .16), j[2] - .04 - .05 * t - drop * t], 1); e = p - c; e[:, 0] /= max(w, .5); e[:, 2] /= .72 * chin; d = (length(e) - (.265 - .095 * t)) * .72
        d = smax(d, p[:, 2] - (-.165 - drop * t) + .10 * (p[:, 1] - .4) * 0, .035); d = smin(d, capsule(sym(p), (.20 * w, j[1], j[2] + .02), (.22 * w, j[1] + .18, j[2] - .02), .115, .11), .05); return d * F(u)
    return f


def dog_teeth(rig, pre="", lower=False, n=5, size=1.0, muzzle=1.0, width=1.0, fang=1.8, drop=0.0, seed=0):
    """A row each side plus fangs, as a Mesh.  Upper teeth go on the Head part, lower ones on the Jaw.  Their roots end in dog_head and dog_jaw of the same muzzle and width; on a head of your own check that they reach the gum."""
    o, u = head_frame(rig, pre); rnd = np.random.default_rng(seed + lower); rows = []; y1 = .52 + .80 * muzzle + (.10 if not lower else -.02); y0 = .50; sg = 1 if lower else -1; z0 = -.17 - (drop if lower else 0)
    for s in (-1, 1):
        for i in range(n):
            t = i / max(n - 1, 1); y = y0 + (y1 - y0) * t; x = s * width * (.25 - .13 * t ** 2) * (.92 if lower else 1); big = fang if i == (n - 2 if not lower else n - 1) else 1; L = .15 * size * big * rnd.uniform(.8, 1.15); g = v(x, y, z0 - sg * .06); root = g if lower else v(x, y, max(g[2], -.10 + .10 * y)); rows.append((o + root * u, o + (g + v(-s * .015 * sg * -1, .02 * big, sg * (L + .06))) * u, .040 * size * u * big ** .5, .034 * size * u * big ** .5))
    return mesh.teeth(rows)


def eye_points(rig, pre="", width=1.0):
    """Centres of the two eye sockets and a good eyeball radius."""
    o, u = head_frame(rig, pre); return [o + v(s * .265 * width, .735, .205) * u for s in (-1, 1)], .098 * u


def eyes(rig, pre="", width=1.0, size=1.0, n=7, sides=(-1, 1)):
    """Eyeballs as a Mesh: give them to a Glow_Eyes part."""
    p, r = eye_points(rig, pre, width); return sum((mesh.ball(p[0 if s < 0 else 1], r * size, n, 5) for s in sides), None)


def ears(rig, pre="", kind="prick", size=1.0, width=1.0, side=None):
    """kind: prick, crop (short points), bat (tall, wide), hang, fold, round.  side=1 or -1 for just one ear.  Join to the head with shapes.add."""
    o, u = head_frame(rig, pre); s = size
    pts = dict(prick=((.27, .06, .40), (.40, -.02, 1.00 * s), (.17, .06), .15), crop=((.28, .06, .38), (.36, .02, .72 * s), (.13, .05), .12), bat=((.28, .02, .36), (.62, -.10, 1.18 * s), (.26, .06), .20), hang=((.36, .10, .40), (.56, .14, -.30 * s), (.19, .13), .18), fold=((.30, .08, .44), (.52, .34, .52 * s), (.16, .11), .14), round=((.36, .02, .42), (.44, .0, .66 * s), (.20, .16), .16))[kind]
    a, b = v(pts[0][0] * width, *pts[0][1:]), v(pts[1][0] * width, *pts[1][1:]); M = frame(b - a, (.35, 1, 0)); r0, r1 = pts[2]

    def f(P):
        p = (P - o) / F(u); p = sym(p) if side is None else mir(p, side); q = (p - a) @ M; L = float(np.linalg.norm(b - a)); t = np.clip(q[:, 2] / L, 0, 1); wd = r0 + (r1 - r0) * t; e = np.stack([q[:, 0] / wd, q[:, 1] / (wd * .42 + .02)], 1); d = (np.sqrt((e * e).sum(1)) - 1) * (wd * .42 + .02) * .9; d = smax(d, np.maximum(-q[:, 2] - .05, q[:, 2] - L), .06)
        if kind in ("prick", "bat", "crop"): d = sub(d, ellipsoid(q, (0, .10 * s ** .5, L * .42), (r0 * .62, .085, L * .40)), .03)
        return d * F(u)
    return f


def dog_leg(rig, part, thick=1.0, muscle=1.0):
    """Upper or lower leg of a dog, sized from the rig (right side).  part such as "RightFrontUpper"."""
    n = rig.by_part[part]; S = _S(rig); a = rig.j[n]["r"] * thick; b = rig.j[rig.kids(part)[0]]["r"] * thick; up = "Upper" in part; return limb(rig, part, a * (1.12 if up else 1.0), b, (.035 if up else .012) * S * muscle * thick, .30, (.0, .15 if "Front" in part else -.25, 0), k=.02 * S)


def paw(rig, part, size=1.0, toes=4, knuckle=1.0):
    """Paw with toes, cut flat at the floor."""
    a = rig.at(rig.by_part[part]); l = next(q for q in rig.legs if q["part"] == part); r = rig.j[l["foot"]]["r"]; t = l["toe"] * size; w = max(r * 1.5, t * .62) * size

    def f(P):
        q = P - v(a[0], a[1], 0); d = capsule(q, (0, 0, a[2]), (0, t * .20, r * .95), r * 1.02, r * 1.05); d = smin(d, ellipsoid(q, (0, t * .30, r * .55), (w * .98, t * .62, r * 1.05 * knuckle)), r * .8)
        for i in range(toes): x = (i - (toes - 1) / 2) / max(toes - 1, 1) * 1.55 * w; y = t * (.78 - .22 * (2 * x / (1.55 * w)) ** 2 * .9); rr = w * 1.02 / toes; d = smin(d, capsule(q, (x * .72, t * .25, r * .8), (x, y, rr * .85), rr * .9, rr), rr * .45)
        return d
    return f


def claws(rig, part, size=1.0, toes=4, length=1.0):
    """Claws to match paw(), as a Mesh."""
    a = rig.at(rig.by_part[part]); l = next(q for q in rig.legs if q["part"] == part); r = rig.j[l["foot"]]["r"]; t = l["toe"] * size; w = max(r * 1.5, t * .62) * size; out = None
    for i in range(toes): x = (i - (toes - 1) / 2) / max(toes - 1, 1) * 1.55 * w; y = t * (.78 - .22 * (2 * x / (1.55 * w)) ** 2 * .9); rr = w * 1.02 / toes; c = v(a[0] + x, a[1], 0); out = mesh.spike(c + v(0, y + rr * .45, rr * 1.15), c + v(x * .10, y + rr * (1.2 + 1.5 * length), rr * .22), rr * .52, 5) + out
    return out


def dog_tail(rig, kind="whip", length_=1.0, thick=1.0):
    """whip, stub, brush or curl."""
    a = rig.at("Tail"); S = _S(rig); r = rig.j["Tail"]["r"] * thick; L = length_ * S * .82
    p = dict(whip=([(0, 0, 0), (0, -.16, -.05), (0, -.32, -.17), (0, -.44, -.36)], [1.1, .9, .7, .3]), stub=([(0, 0, 0), (0, -.08, .02), (0, -.14, .05)], [1.15, .95, .6]), brush=([(0, 0, 0), (0, -.15, -.05), (0, -.30, -.18), (0, -.42, -.36)], [1.0, 1.7, 2.1, .5]), curl=([(0, 0, 0), (0, -.13, .06), (0, -.17, .20), (0, -.07, .27)], [1.1, 1.0, .85, .5]))[kind]
    return lambda P: curve(P, [a + v(*q) * L for q in p[0]], [q * r for q in p[1]], 3, .02 * S)


# ================================================================ bosses
def pelvis(rig, wide=1.0):
    H = rig.H; b = rig.size["bulk"]; w = rig.at("Waist"); hp = [rig.at(l["up"]) for l in rig.legs if l["side"] > 0]; z = hp[0][2] if hp else w[2] - .076 * H

    def f(P):
        d = ellipsoid(P, (0, w[1], (w[2] + z) / 2 + .005 * H), (.125 * H * b * wide, .092 * H * b, .078 * H)); q = sym(P)
        for h in hp: d = smin(d, sphere(q, h, .070 * H * b), .03 * H)
        return d
    return f


def _up(rig, pre):
    """Sizes, head joints and right arm of an upper body (pre = the prefix given to upper_body)."""
    z = {k: rig.size[pre + k] for k in ("head", "torso", "shoulders", "bulk", "hunch", "H")}; hd = next(h for h in rig.heads if h["head"].startswith(pre) and (pre or not any(h["head"].startswith(q[:-5]) for q in rig.order if q.endswith("Waist") and q != "Waist"))); return z, hd, [a for a in rig.arms if a["side"] > 0 and a["sh"].startswith(pre + "Right")]


def torso(rig, chest=1.0, belly=1.0, deep=1.0, shoulder=1.0, neck=1.0, hump=None, pre=""):
    """Trunk from the waist to a thick neck.  chest, belly: widths (a big belly with a small chest is a pear).  hump: size of the hunched back (from the rig's hunch)."""
    z, h, ar = _up(rig, pre); H = z["H"]; b = z["bulk"]; w = rig.at(pre + "Waist"); top = z["torso"][1]; sx = z["shoulders"]; hd = rig.at(h["neck"] or h["head"]); L = top - w[2]; hu = z["hunch"] if hump is None else hump; r = rig.j[ar[0]["sh"]]["r"] if ar else 0; ar = [rig.at(a["sh"]) for a in ar]

    def f(P):
        q = sym(P); d = ellipsoid(P, (0, w[1] + .012 * H, w[2] + .22 * L), (.128 * H * b * belly, .105 * H * b * belly * deep, .36 * L)); d = smin(d, ellipsoid(P, (0, w[1] + .010 * H * hu, w[2] + .70 * L), (max(sx * .92, .13 * H) * chest, .118 * H * b * deep, .40 * L)), .05 * H)
        d = smin(d, ellipsoid(P, (0, w[1] - .045 * H * (.5 + hu), w[2] + .86 * L), (.8 * sx * chest, .095 * H * b, .22 * L + .03 * H * hu)), .06 * H)
        for a in ar: d = smin(d, sphere(q, a, r * 1.12 * shoulder), .035 * H)
        return smin(d, capsule(P, (0, w[1] + .01 * H, top - .02 * H), hd, .060 * H * b * neck, .046 * H * b * neck), .03 * H)
    return f


def man_head(rig, jaw=1.0, brow=1.0, width=1.0, long=1.0, sockets=1.0, nose=1.0, pre=""):
    """Skull with brow, cheeks, chin and deep eye sockets.  Works in units u = rig.size["head"] from the head joint: the face is near y = .85, the eyes near (.31, .80, .74), the crown at z = 1.74."""
    z, h, _ = _up(rig, pre); o = rig.at(h["head"]); u = z["head"]; has = h["jaw"]

    def f(P):
        p = (P - o) / F(u); p = p * v(1 / width, 1, 1 / long); q = sym(p); d = ellipsoid(p, (0, .16, .92), (.72, .84, .82)); d = smin(d, ellipsoid(p, (0, .34, .36), (.52 * jaw, .56, .46)) if not has else ellipsoid(p, (0, .36, .56), (.52, .58, .28)), .2 if not has else .1); d = smin(d, capsule(p, (0, 0, -.05), (0, .10, .5), .50, .52), .15)
        if not has: d = smin(d, ellipsoid(p, (0, .66, .10), (.30 * jaw, .24, .20 * jaw)), .12)
        d = smin(d, ellipsoid(q, (.30, .82, .98), (.30, .16, .10 * brow), rot(0, 14, 0)), .08); d = smin(d, ellipsoid(q, (.46, .56, .48), (.17, .24, .16)), .1)
        if nose: d = smin(d, capsule(p, (0, .88, .80), (0, 1.02, .52), .08 * nose, .13 * nose), .07)
        if sockets: d = sub(d, sphere(q, (.31, .92, .74), .19 * sockets), .05)
        return d * F(u) * min(width, long, 1)
    return f


def man_eyes(rig, size=1.0, width=1.0, long=1.0, sides=(-1, 1), pre=""):
    z, h, _ = _up(rig, pre); o = rig.at(h["head"]); u = z["head"]; return sum((mesh.ball(o + v(s * .31 * width, .80, .74 * long) * u, .15 * u * size, 7, 5) for s in sides), None)


def man_jaw(rig, jaw=1.0, width=1.0, pre=""):
    z, h, _ = _up(rig, pre); j = rig.at(h["jaw"]); u = z["head"]

    def f(P):
        p = (P - j) / F(u); q = sym(p); d = capsule(q, (.40 * width, 0, 0), (.30 * width, .40, -.20), .15, .17 * jaw); d = smin(d, ellipsoid(p, (0, .44, -.22), (.38 * jaw * width, .26, .19 * jaw)), .12); d = smin(d, ellipsoid(p, (0, .12, -.18), (.34 * width, .42, .13)), .1); return smax(d, p[:, 2] + .02 - .02 * p[:, 1], .05) * F(u)
    return f


def arm(rig, part, thick=1.0, muscle=1.0):
    """Upper or lower arm (right side)."""
    n = rig.by_part[part]; H = rig.H; a = rig.j[n]["r"] * thick; b = rig.j[rig.kids(part)[0]]["r"] * thick; return limb(rig, part, a, b, .012 * H * muscle * thick, .38, (.0, .1, 0), k=.006 * H)


def hand(rig, part, kind="fist", size=1.0, spread=1.0):
    """kind: fist, open (thick fingers), claw (long hooked fingers), mitt.  Right side."""
    a = rig.at(rig.by_part[part]); r = rig.j[rig.by_part[part]]["r"] * 1.15 * size; s = 1 if a[0] >= 0 else -1

    def f(P):
        q = (P - a) / F(r) * v(s, 1, 1); d = capsule(q, (0, 0, .1), (0, .12, -1.1), .86, 1.0)
        if kind == "mitt": d = smin(d, ellipsoid(q, (0, .15, -1.7), (.75, 1.15, 1.25)), .3); return smin(d, capsule(q, (-.45, .7, -1.0), (-.75, 1.5, -1.7), .42, .34), .2) * F(r)
        if kind == "fist":
            d = smin(d, box(q, (0, .18, -1.75), (.80, 1.05, .85), .55), .3)
            for i in range(4): y = -.62 + i * .54; d = smin(d, capsule(q, (.40, y + .1, -2.35), (-.62, y + .1, -2.05), .33, .30), .10)
            return smin(d, capsule(q, (-.55, 1.0, -1.1), (-.85, .85, -2.0), .36, .32), .12) * F(r)
        L = 1.0 if kind == "open" else 1.7; e = .30 if kind == "open" else .24; d = smin(d, box(q, (0, .15, -1.55), (.45, 1.0, .75), .4), .25)
        for i in range(4): y = (-.75 + i * .56); t = y * spread; d = smin(d, chain(q, [(0, y, -2.0), (-.02, t * 1.25 + .1, -2.6 - .5 * L), (-.45, t * 1.35 + .15, -3.0 - 1.0 * L)], [e * 1.1, e, e * .55], .04), .10)
        return smin(d, chain(q, [(-.2, 1.0, -1.2), (-.45, 1.7 * spread, -1.9), (-.75, 1.75 * spread, -2.3 - .5 * L)], [e * 1.25, e * 1.1, e * .6], .04), .14) * F(r)
    return f


def leg(rig, part, thick=1.0, muscle=1.0):
    """Thigh or shin of a two-legged boss (right side)."""
    n = rig.by_part[part]; H = rig.H; up = part.endswith("UpperLeg"); a = rig.j[n]["r"] * thick; b = rig.j[rig.kids(part)[0]]["r"] * thick; return limb(rig, part, a * (1.12 if up else 1), b, (.012 if up else .008) * H * muscle, .30, (.0, .15 if up else -.4, 0), k=.006 * H)


def boot(rig, part, size=1.0, wide=1.0, sole=1.0):
    """Heavy boot cut flat at the floor (right side)."""
    l = next(q for q in rig.legs if q["part"] == part); a = rig.at(l["foot"]); r = rig.j[l["foot"]]["r"]; t = l["toe"] * size; w = r * 1.12 * wide

    def f(P):
        q = P - v(a[0], a[1], 0); d = capsule(q, (0, 0, a[2] + r * .1), (0, 0, r * .9), r * 1.05, r * 1.1); d = smin(d, box(q, (0, t * .33, r * .55), (w, t * .67, r * .62), r * .5), r * .5); d = smin(d, ellipsoid(q, (0, t * .62, r * .62), (w * 1.05, t * .40, r * .85)), r * .35); return np.minimum(d, box(q, (0, t * .33, .10 * r * sole), (w * 1.07, t * .70, .20 * r * sole), .06 * r)) if sole else d
    return f


def dress(rig, lobes=11, depth=.12, flare=1.0, drip=0.0):
    """The gliding skirt (from the waist to the floor, or to the top of the hem tier when the rig has one)."""
    z = rig.size; W = z["skirt"]; R = z["radius"] * flare; hem = "Hem" in rig.j; lo = .30 * W if hem else .02; w = z["waist"]; k = .84 if hem else 1.0; prof = [(lo, R * k), (lo + (W - lo) * .22, R * k * .90), (W * .72, (R * .52 + w * .4)), (W * .93, w * 1.08), (W * 1.03, w)]
    return lambda P: smin(cone_skirt(P, prof, lobes, depth), ellipsoid(P, (0, 0, W), (w * 1.02, w * .86, .055 * rig.H)), .05 * rig.H)


def hem(rig, lobes=13, depth=.14, flare=1.0):
    """The lower, swinging tier of the skirt."""
    z = rig.size; W = z["skirt"]; R = z["radius"] * flare; prof = [(.0, R * .97), (.10 * W, R), (.34 * W, R * .78), (.60 * W, R * .52)]; return lambda P: cone_skirt(P, prof, lobes, depth, 1.3)


def pod(rig, wide=1.0, tall=1.0):
    """Body of a many-legged boss."""
    z = rig.size; H = rig.H; c = rig.at("Root"); r = max(z["hips"] * 1.12, .12 * H) * wide; hp = [rig.at(l["up"]) for l in rig.legs]; wst = rig.at("Waist") if "Waist" in rig.j else None

    def f(P):
        d = ellipsoid(P, c, (r, r, .085 * H * tall))
        for h in hp: d = smin(d, sphere(P, h, rig.j[rig.legs[0]["up"]]["r"] * 1.35), .02 * H)
        return smin(d, capsule(P, c, wst, .10 * H, .098 * H * z.get("bulk", 1)), .04 * H) if wst is not None else d
    return f


def spider_leg(rig, part, thick=1.0, claw=True):
    """Any part of a leg from the multi-limbed rig: upper, lower, or the pointed foot."""
    n = rig.by_part[part]; r = rig.j[n]["r"] * thick; a = rig.at(n)
    if part.endswith("Foot"): return lambda P: smin(sphere(P, a, r * 1.15), ellipsoid(P, (a[0], a[1], r * .55), (r * 1.7, r * 1.7, r * .9)), r)
    b = rig.at(rig.kids(part)[0]); r1 = rig.j[rig.kids(part)[0]]["r"] * thick; m = (a + b) / 2 + v(0, 0, .02 * rig.H); return lambda P: curve(P, [a, m, b], [r, r * 1.08, r1], 3, r * .3)
