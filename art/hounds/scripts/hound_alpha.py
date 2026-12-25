"""DOUBLE BILL, the alpha: two different show dogs stapled together down the middle.
Left half: a broad mastiff, thick foreleg, muzzled head held low.  Right half: a tall long-muzzled hound, lean roped foreleg, head held high in a crushed ringmaster hat.
Heads, rump and tail start from the approved sculpts (moved, scaled, the right muzzle stretched); chest, necks, seam, staples, hat and front legs are new."""
from hound_sculpt import *


class Move:
    """Places a copy of a finished sculpt: world = (p - C) * s turned by R, put at T."""
    def __init__(self, C, T, R, s, y0=9.0, k=1.0, nx=1.0): self.C, self.T, self.R, self.s, self.y0, self.k, self.nx = v(*C), v(*T), R.astype(F), F(s), y0, k, nx
    # beyond y0 (sculpt units) the muzzle is k times longer and narrows to nx of its width
    def _w(self, y): return 1 + (self.nx - 1) * step(self.y0 - .1, self.y0 + .5, y)
    def fwd(self, p):
        p = np.array(p, F).reshape(-1, 3); q = p.copy(); q[:, 0] = p[:, 0] * self._w(p[:, 1]); q[:, 1] = np.where(p[:, 1] > self.y0, self.y0 + (p[:, 1] - self.y0) * self.k, p[:, 1]); return ((q - self.C) * self.s) @ self.R.T + self.T
    def pt(self, p): return tuple(self.fwd(p)[0])
    def inv(self, P):
        q = (((P - self.T) @ self.R) / self.s + self.C).astype(F)
        if self.k != 1: q[:, 1] = np.where(q[:, 1] > self.y0, self.y0 + (q[:, 1] - self.y0) / self.k, q[:, 1]); q[:, 0] /= self._w(q[:, 1])
        return q

    def turned(self, R, about):
        """Same copy, turned by R about a world point."""
        m = Move(self.C, v(*about) + R.astype(F) @ (self.T - v(*about)), R.astype(F) @ self.R, self.s, self.y0, self.k, self.nx); return m

    def layer(self, l, tint=None):
        if l.name not in ("hide", "ears"): tint = None                 # only the coat changes colour
        def paint(P, N, c):
            col = l.paint(self.inv(P), (N @ self.R).astype(F), c); return tint(P, col) if tint else col
        return lay(l.name, lambda P: l.f(self.inv(P)) * self.s * min(1.0, self.nx + .05), paint, getattr(l, "lit", 0))

    def group(self, g, tris=None, keep=None, tint=None):
        ls = [self.layer(l, tint) for l in g.layers if keep is None or l.name in keep]
        if g.mesh is not None: V, T = g.mesh; return Shells(g.name, ls[0], self.fwd(V), T, g.smooth)
        f = g.focus; return Group(g.name, ls, tris or g.tris, g.voxel * float(self.s), g.crease, (lambda P: f(self.inv(P))) if f else None)


def alpha_joints(J, JR):
    q = lambda name, parent, part, key, lim: dict(name=name, parent=parent, part=part, pos=[round(float(x), 4) for x in crig.b2r(J[key])], limits=lim)
    one = lambda K: hound_joints({**K, "neck": J["neckL"], "head": J["headL"], "jaw": J["jawL"]})
    base = [b if a["name"].startswith("RightFront") else a for a, b in zip(one(J), one(JR))]; base = [j for j in base if j["name"] not in ("Neck", "Head", "Jaw")]; heads = []
    for s in "LR":
        heads += [q("Neck" + s, "Root", "Neck" + s, "neck" + s, {"x": (-35, 50), "y": (-30, 30), "z": (-20, 20)}), q("Head" + s, "Neck" + s, "Head" + s, "head" + s, {"x": (-40, 45), "y": (-30, 30), "z": (-25, 25)}), q("Jaw" + s, "Head" + s, "Jaw" + s, "jaw" + s, {"x": (-50, 6), "y": (-6, 6), "z": (-4, 4)})]
    return base[:2] + heads + base[2:]


def doublebill():
    A, JA, _ = cinderjowl(); S, JS, _ = stakejaw(); parts = {}
    ML = Move((0, 3.16, 3.05), (-.74, 3.28, 2.50), rot(-2, 0, 9), .93); MR = Move((0, 3.16, 2.80), (.70, 2.42, 4.22), rot(-7, 0, -8), .80, 3.50, 1.55, .80); I_ = Move((0, 0, 0), (0, 0, 0), np.eye(3), 1.0)
    J = dict(JA, root=(0, .35, 2.85), front1=(1.04, 1.12, 3.02), front2=(1.16, .54, 1.86), front3=(1.12, 1.14, .66), neckL=(-.46, 1.55, 2.98), neckR=(.46, 1.18, 3.80),
             headL=ML.pt(JA["head"]), headR=MR.pt(JS["head"]), jawL=ML.pt(JA["jaw"]), jawR=MR.pt(JS["jaw"]))
    JR = dict(J, front1=(.98, .92, 3.62), front2=(1.10, .40, 2.18), front3=(1.10, 1.02, .66))                # the right foreleg belongs to a taller, leaner dog
    CL, CR = ("#74493a", "#2c1c19", "#5c2c24", "#8c6a54"), ("#a39a8a", "#4d463f", "#7a5a50", "#c0b7a4")       # russet mastiff, ash-pale hound
    coatL = lambda s: hide(s, *CL, embers=.8, lines=.8); coatR = lambda s: hide(s, *CR, embers=.5, lines=.5, grime=.45); hideL, hideR = coatL(1), coatR(61)
    def tint(gain):                                                                                   # same change for the reused heads, rump and tail
        g = np.array(gain, F)[None]; return lambda P, col: np.clip(col * g, 0, 1)
    TL, TR = tint((1.10, .76, .66)), tint((1.42, 1.46, 1.46)); halves = lambda P, col: np.where((wob(P) < 0)[:, None], TL(P, col), TR(P, col))
    wob = lambda P: P[:, 0] + .07 * np.sin(P[:, 1] * 6) + .05 * np.sin(P[:, 2] * 9 + 1)                   # the line where the two hides are sewn together

    def sewn(P, N, c):
        x = wob(P); col = np.where((x < 0)[:, None], hideL(P, N, c), hideR(P, N, c)); col = mix(col, hexrgb("#1c1210")[None], step(.055, .025, np.abs(x)))
        st = np.abs(((P[:, 1] * 2.6 + P[:, 2] * 2.6) % 1) - .5); return mix(col, hexrgb("#b7a67e")[None], step(.10, .06, st) * step(.17, .14, np.abs(x)) * .9)

    # ---- chest: one body as wide as a doorway, split open along the top
    def chest0(P):
        d = ellipsoid(P, (0, .88, 2.86), (1.32, 1.38, 1.20)); d = smin(d, ellipsoid(P, (-.46, 1.00, 3.42), (.86, 1.10, .70)), .25); d = smin(d, ellipsoid(P, (.46, .62, 4.02), (.70, 1.02, .82)), .22)
        d = smin(d, ellipsoid(P, (0, 1.55, 2.30), (.90, .78, .80)), .25)
        for sx in (-1, 1):
            for i in range(4): y = -.20 + .30 * i; d = d + .04 * np.exp(-((P[:, 1] - y - .25 * (P[:, 2] - 2.6)) / .07) ** 2) * step(.6, .95, sx * P[:, 0]) * step(3.3, 2.9, P[:, 2])
        d = smin(smax(d, -.78 - P[:, 1], .3), ellipsoid(P, (0, -.40, 2.86), (.90, 1.0, .94)), .28); return d + folds(P, 203, .05, (1.8, 1.8, 1.8))
    SP = [tuple(snap(chest0, (x, y, z))) for x, y, z in ((-.10, -.20, 4.1), (-.10, .35, 4.6), (-.14, .95, 4.6), (-.08, 1.55, 4.3))]                      # the seam
    wound = lambda P: chain(P, SP, [.17, .30, .31, .20], .08) + folds(P, 209, .07, (5, 5, 5))
    segs = grow_cracks(chest0, (-1.05, 1.0, 3.55), (-.5, -.3, -1), 5, .33, 211, .5, .07) + grow_cracks(chest0, (1.0, .9, 4.05), (.5, -.4, -1), 5, .33, 217, .5, .07); cr = seg_sdf(segs)
    parts["Chest"] = P_("Chest", [Group("m", [lay("hide", lambda P: sub(chest0(P), wound(P), .05) + .05 * np.exp(-(np.maximum(cr(P), 0) / .07) ** 2), ember_halo(lambda P: np.minimum(cr(P), wound(P) + .02), sewn, .24))], 380, .05)])
    parts["Glow_ChestCracks"] = P_("Glow_ChestCracks", [Group("m", [glow_layer("glow", lambda P: smax(cr(P), chest0(P) - .012, .01), 25)], 110, .03, 60)], "Chest", "glow", .7)
    parts["Glow_WeakSpot_Seam"] = P_("Glow_WeakSpot_Seam", [Group("m", [glow_layer("glow", lambda P: smax(chain(P, SP, [.13, .25, .26, .15], .08) + .04 * np.sin(P[:, 1] * 11), chest0(P) - .02, .05), 29)], 120, .04, 50)], "Chest", "glow", 1.1, True, "Burning seam along the top of the shoulders where the two dogs are stapled together; opens up when Armor_SeamStaples breaks")

    # ---- five iron staples across the seam (breakable)
    pcs, caps = [], []
    for i, (y, w, tw) in enumerate(((-.02, .42, .10), (.42, .52, -.12), (.90, .54, .10), (1.36, .44, -.10))):
        a, b = snap(chest0, (-.12 - w, y - tw, 4.4)), snap(chest0, (-.12 + w, y + tw, 4.9)); up = v(0, 0, 1); a1, b1 = a + v(-.05, 0, .20), b + v(-.03, 0, .15); ax = unit((b1 - a1)[None])[0]; o = unit(np.cross(ax, up)[None])[0]; n = np.cross(o, ax)
        pcs += [wedge(a1 - ax * .05, b1 + ax * .05, (.075, .055), (.075, .055), o, n), wedge(a - v(0, 0, .22), a1 + v(0, 0, .02), (.05, .05), (.075, .055), o, ax), wedge(b - v(0, 0, .22), b1 + v(0, 0, .02), (.05, .05), (.075, .055), o, ax)]; caps += [(a1, b1), (a, a1), (b, b1)]
    parts["Armor_SeamStaples"] = P_("Armor_SeamStaples", [shells("staples", pcs, lay("iron", lambda P: np.min([capsule(P, a, b, .07, .07) for a, b in caps], 0), iron(231, "#5a4a3e")))], "Chest", "armor", 1.0)

    # ---- rump, blanket and tail from Cinderjowl; the hind cracks come along
    for n, t in (("Hips", 270), ("Glow_HipCracks", 80), ("Tail", 64)): p = A[n]; parts[n] = P_(n, [I_.group(p.groups[0], t, None, halves)], p.on, p.role, p.uv)

    # ---- two necks
    def neck(pts, r, seed):
        return lambda P: chain(P, pts, r, .2) + .035 * np.sin(P[:, 1] * 15 + 3 * noise(P, 1.5, seed)) * step(1.8, 2.3, P[:, 1]) + folds(P, seed, .04, (2, 2, 2))
    hL, hR = J["headL"], J["headR"]
    nL = neck([(-.42, 1.20, 3.02), (-.64, 2.05, 2.84), hL], [.94, .76, .54], 241); nR = neck([(.44, .82, 3.75), (.60, 1.42, 4.14), hR], [.80, .60, .43], 243)
    def collar(P): return smax(np.abs(nL(P) - .055) - .065, np.abs((P[:, 1] - 2.10) + .22 * (P[:, 2] - 2.8) + .10 * (P[:, 0] + .7)) - .15, .03)
    rope = lambda P: np.min([smax(np.abs(nR(P) - .04) - .06, np.abs((P - v(.60, 1.42, 4.14)) @ v(.10, .82, .56) - y) - .055, .03) for y in (-.05, .13)], 0)
    parts["NeckL"] = P_("NeckL", [Group("m", [lay("hide", nL, hideL), lay("collar", collar, iron(3))], 190, .05)]); parts["NeckR"] = P_("NeckR", [Group("m", [lay("hide", nR, hideR), lay("rope", rope, rope_paint(lambda P: P[:, 0] + P[:, 2], 245))], 190, .05)])

    # ---- the heads
    a = A["Head"]; parts["HeadL"] = P_("HeadL", [ML.group(a.groups[0], 340, None, TL), ML.group(a.groups[1])], uv=1.8); parts["Glow_EyesL"] = P_("Glow_EyesL", [ML.group(A["Glow_Eyes"].groups[0], 48)], "HeadL", "glow", 1.2)
    a = A["Jaw"]; parts["JawL"] = P_("JawL", [ML.group(a.groups[0], 120, None, TL), ML.group(a.groups[1])], uv=1.4); parts["Armor_Muzzle"] = P_("Armor_Muzzle", [ML.group(A["Armor_Muzzle"].groups[0], 200)], "HeadL", "armor", 1.1)
    b = S["Head"]; parts["HeadR"] = P_("HeadR", [MR.group(b.groups[0], 312, None, TR), MR.group(b.groups[2])], uv=1.8); parts["Glow_EyesR"] = P_("Glow_EyesR", [MR.group(S["Glow_Eyes"].groups[0], 48)], "HeadR", "glow", 1.2)
    b = S["Jaw"]; MJ = MR.turned(rot(8, 0, 0), J["jawR"]); parts["JawR"] = P_("JawR", [MJ.group(b.groups[0], 200, None, TR), MJ.group(b.groups[1])], uv=1.3)          # jaw closed a little more than on Stakejaw

    # ---- crushed ringmaster hat, tilted over the right head
    HB = v(*MR.pt((.04, 2.98, 3.44))); HR = rot(12, 14, -8)

    def hat(P):
        q = local(P, HB, HR); r = np.hypot(q[:, 0], q[:, 1] * .92); an = np.arctan2(q[:, 1], q[:, 0]); z = q[:, 2]; top = .60 + .06 * np.sin(an * 2 + .6)
        rim = smax(np.abs(z - .10 * (q[:, 0] / .55) ** 2 - .02 * np.sin(an * 3)) - .035, r - .52 - .03 * np.sin(an * 5), .02)
        crown = smax(r - .31 - .07 * (z / .7) ** 2 + .035 * np.sin(z * 14) * step(.25, .4, z), np.maximum(z - top, -.12 - z), .03); return np.minimum(rim, sub(crown, ellipsoid(q, (.30, .20, .72), (.20, .22, .24)), .03)) + folds(P, 251, .03, (4, 4, 4))

    def hatp(P, N, c):
        z = local(P, HB, HR)[:, 2]; col = flat("#2b2430", 252, .4, 5, .9, "#5b4c3c", .5)(P, N, c); return mix(col, hexrgb("#9a2f28")[None] * (.7 + .5 * noise(P, 5, 253))[:, None], step(.05, .07, z) * step(.24, .22, z))
    parts["Armor_TopHat"] = P_("Armor_TopHat", [Group("m", [lay("hat", hat, hatp)], 120, .034, 50)], "HeadR", "armor", 1.2)

    # ---- legs: thick mastiff foreleg on the left, long lean one bound with rope on the right; matching hind legs
    lf, rf, hd = {}, {}, lambda nm: coatL(sum(map(ord, nm)) % 50); hr_ = lambda nm: coatR(60 + sum(map(ord, nm)) % 50)
    legs(lf, J, hd, sh=(.60, .84, .92), fr=(.50, .43, .37), tris=(116, 88, 134, 116, 78, 98), pawL=(.70, .56), pawW=(.52, .42), pawH=(.30, .27))
    f2, f3 = v(*JR["front2"]), v(*JR["front3"]); wrap = lambda P: np.min([smax(capsule(P, f2, f3, .30, .25) - .05, np.abs((P - f2 - (f3 - f2) * u) @ unit((f3 - f2)[None])[0]) - .10, .03) for u in (.42, .60)], 0)
    legs(rf, JR, hr_, sh=(.42, .66, 1.02), fr=(.35, .28, .27), extra={"RightFrontLower": [lay("rope", wrap, rope_paint(lambda P: P[:, 0] + P[:, 2], 247))]}, tris=(116, 100, 112, 116, 78, 98), pawL=(.58, .56), pawW=(.40, .42), pawH=(.28, .27))
    for n in ("Upper", "Lower", "Paw"):
        parts["LeftFront" + n] = lf["LeftFront" + n]; parts["RightFront" + n] = rf["RightFront" + n]
        parts["LeftHind" + n] = lf["LeftHind" + n]; parts["RightHind" + n] = rf["RightHind" + n]
    joints = alpha_joints(J, JR)
    return parts, J, dict(title="Double Bill", joints=joints, mirrored="none", check="Both heads point +Y. The broad head with the iron muzzle is on the LEFT (-X), held low; the long-muzzled head with the top hat and bear-trap jaw is on the RIGHT (+X), held high. The thick front leg is the LEFT one.",
                          colors={"hideLeft": "#74493a", "hideRight": "#a39a8a", "ember": "#ff8a2a", "iron": RUST, "blanketRed": "#823530", "hatBlack": "#2b2430", "hatBand": "#9a2f28"},
                          motion=dict(neck=-4, head=2, rear=17, rear_head=-4, howl_neck=26, howl_head=26, down=(-6, 2), fall=((22, 6), (-20, -8))))
