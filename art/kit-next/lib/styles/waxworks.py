"""Waxworks (wave 1): melting wax figures in ivory and tallow, wire armature, soot, candle-flame glow.  Soft, drooping shapes."""
from paint import *

WAVE = 1


@recipe
def wax(base="#d6bd84", deep="#80501f", light="#f2e5bd", soot=.35, runs=.6, seed=0):
    """Candle wax: pale runs, amber in the hollows, thin edges that glow through, soot stains."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.86 + .28 * fbm(P, .9, seed, 3))[:, None]; r = stretched(P, (0, 0, 1), 4.2, .55, seed + 3)
        col = mix(col, H(light), step(.52, .66, r) * runs); col = mix(col, H(deep), step(.47, .30, r) * runs * .55)
        col = mix(col, H(deep), np.clip(.80 * c["cav"] + .55 * (1 - c["ao"]) + .22 * np.clip(-N[:, 2], 0, 1), 0, .85)); col = mix(col, H(light), .75 * c["edge"])
        return mix(col, H("#33261c"), step(.60, .76, fbm(P, (1.7, 1.7, .8), seed + 9, 3)) * soot)
    return paint


STYLE = Style("waxworks",
    dict(ivory="#d9c594", tallow="#c39a4c", amber="#80501f", cream="#f2e5bd", wire="#4b4139", soot="#2b221b", red="#8f3a2c", hot="#fff3c4", mid="#ffb648", cool="#d9641c"),
    dict(
        skin=("wax", dict(base="ivory", deep="amber", light="cream")),
        skin2=("wax", dict(base="tallow", deep="#6a3d14", light="#ecd08a", soot=.5)),
        plate=("metal", dict(base="wire")),
        trim=("verdigris", dict(green="#5b7a62", amount=.25)),
        cloth=("cloth", dict(base="red")),
        wood=("wood", {}),
        bone=("bone", dict(base="#e3d5a8")),
        claw=("wax", dict(base="#8d6a35", deep="#3f2814", light="#d7b56e")),
        dark=("plain", dict(base="soot")),
        rope=("rope", {}),
        **glows("hot", "mid", "cool")),
    Look(ao=.52, cav=.30, edge=.22, top=.16, cool=(1.04, .94, .82), relief=.65))
