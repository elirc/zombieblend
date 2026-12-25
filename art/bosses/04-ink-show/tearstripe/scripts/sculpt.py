"""Tearstripe: a circus tiger stuck halfway through his hoop.  In front he is painted papier-mache; behind the ring he is blank paper, and his stripes are tears."""
from kit import *
from tigerprint import *
from tigerform import *


def make():
    rig = skeleton(); look = Look(ao=.30, cav=.10, edge=.04, top=.10, cool=(1.0, .97, .93), steps=0, line="#120e0c", relief=.12); st = style("ink", look=look, pal=dict(mid="#ff4a32")); wc = woodcut
    cr = Creature("Tearstripe", rig, st, kind="boss", asym="a bite is missing from his LEFT ear; the hoop hangs askew, its LEFT side towards his tail")
    ink, bare, white = wc(flat(INK), lambda P: P[:, 2] + P[:, 1] * .4, .24), wc(blank(), lambda P: P[:, 2] + P[:, 1] * .3, .24, dark=.8), flat(W); low = lambda P: P[:, 2] * .9 + P[:, 1] * .4; face = lambda P: P[:, 2] * .8 + np.abs(P[:, 0]) * .5
    axis_ = lambda a, b: (lambda P, a=a, d=unit3(b - a): (P - v(*a)) @ v(*d))
    # ---- painted half
    cr.add("Chest", chest, wc(trunk(), low), detail=1.5, crease=30); cr.add("Chest", rip_flaps(), flap_paint); cr.add("Neck", neck, wc(neck_paint(), low), detail=.5)
    cr.add("Head", skull, wc(strokes(head_base, face_strokes()), face, .20), detail=2, crease=35, uv=1.4); cr.add("Jaw", chin, wc(jaw_paint, face, .20), detail=1, crease=35, uv=1.2)
    cr.add("Head", nose(), wc(flat(INK), face, .14, light=1.6)); cr.add("Head", fangs(), white); cr.add("Jaw", fangs(True), white); cr.add("Jaw", tongue(), flat(RED))
    for k, p in (("cream", bare), ("black", ink), ("red", wc(flat(RED), low, .24))): m = ruff(k); cr.add("Head", m + m.flip(), p)
    cr.pair("*FrontUpper", shoulder, wc(shoulder_paint(), axis_(SHO, ELB)), crease=30); cr.pair("*FrontLower", forearm, wc(forearm_paint(), axis_(ELB, WRI)), crease=30, detail=.8); cr.pair("*FrontPaw", paw, wc(paw_paint, lambda P: P[:, 1], .22, dark=.7), crease=35, uv=1.1); cr.pair("*FrontPaw", claws(), ink)
    cr.add("Weak_Breast", lambda P: ellipsoid(P, BREAST - RN * .55, (.80, .62, .95)), ember(BREAST - RN * .55, RU, .46), on="Chest")
    cr.add("Glow_Eyes", sum((mesh.ball(fc(s * .66, 1.12, .20), (.24 * HS, .14 * HS, .12 * HS), 8, 4, rot(0, 0, s * -24) @ rot(0, s * -16, 0)) for s in (-1, 1)), None), eye_paint, on="Head", uv=1.4)
    # ---- the hoop
    cr.add("Hoop", hoop(), hoop_paint, uv=1.1); cr.add("Hoop", rod(), ink); cr.add("Armor_Poster", poster() + poster_flaps(), poster_paint, on="Hoop", uv=1.1)
    # ---- blank half
    cr.add("Hips", frame_(), ink); cr.add("Armor_BlankHide", hide(), wc(hide_paint, lambda P: P[:, 2] * .5 + P[:, 1], .24, dark=.8), on="Hips"); cr.add("Weak_Lantern", lantern(), ember((0, -2.9, 5.47), (0, 1, 0)), on="Hips")
    cr.pair("*HindUpper", thigh_lath(), ink); cr.pair("*HindUpper", thigh(), bare); cr.pair("*HindLower", shin_lath(), ink); cr.pair("*HindLower", shin(), bare); cr.pair("*HindPaw", hind_paw(), bare)
    for i, n in enumerate(("Tail", "Tail2", "Tail3")): cr.add(n, tail(i), bare); cr.add(n, tail_wire(i), ink)
    cr.add("Tail3", tuft(), bare)
    return cr
