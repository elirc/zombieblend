"""Frostbite Menagerie (wave 5): cracked ice, packed snow, frozen fur, rusted cage iron, violet glow.  Jagged, faceted shapes (gem() with flat=True)."""
from paint import *

WAVE = 5


@recipe
def ice(base="#8fbdd6", deep="#28557c", frost="#e8f3f8", crack="#f7fdff", tint="#8f86c8", snow=.6, seed=0):
    """Cracked ice: each cut face its own blue, white cracks inside, frost on top.  Looks best on gem() shapes with flat=True."""
    def paint(P, N, c):
        f = noise(N * 2.7 + 5, 1.0, seed + 1); t = .55 * fbm(P, .7, seed, 3) + .45 * f; col = mix(fillcol(P, deep), H(base), step(.30, .62, t)); col = mix(col, H(tint), step(.62, .8, fbm(P, .9, seed + 4, 2)) * .45)
        col = mix(col, H(crack), step(.955, .985, ridge(P, .85, seed + 7, 2)) * .85); col = mix(col, H(frost), step(.965, .99, ridge(P, 2.1, seed + 8, 1)) * .45)
        col = mix(col, H(frost), np.clip(step(.35, .85, N[:, 2]) * step(.35, .6, fbm(P, 2.4, seed + 10, 3)) * snow * 1.3, 0, 1)); col = mix(col, H(deep) * .7, .55 * c["cav"]); return mix(col, H("#ffffff"), .8 * c["edge"])
    return paint


@recipe
def snow(base="#d4e2ec", shade="#7f9fbd", seed=0):
    """Packed snow with blue hollows and grit."""
    def paint(P, N, c):
        col = mix(fillcol(P, shade), H(base), step(.25, .62, fbm(P, 1.8, seed, 4) + .25 * np.clip(N[:, 2], -.4, 1))); col = mix(col, H("#5a6470"), step(.74, .82, fbm(P, 6, seed + 4, 2)) * .5); return mix(mix(col, H(shade), .6 * c["cav"]), H("#ffffff"), .6 * c["edge"])
    return paint


@recipe
def fur(base="#5d5f6c", tip="#b9c6d4", dark="#23242c", flow=(0, -.7, -.7), frost=.5, seed=0):
    """Clumped fur combed along `flow`, frosted at the tips."""
    def paint(P, N, c):
        s = stretched(P, flow, 7.5, .9, seed, 2); b = stretched(P, flow, 2.4, .5, seed + 3, 2); col = mix(fillcol(P, dark), H(base), step(.26, .62, .55 * s + .45 * b)); col = mix(col, H(tip), step(.60, .78, s) * (.35 + .5 * frost * np.clip(N[:, 2] + .5, 0, 1)))
        return mix(mix(col, H(dark), .7 * c["cav"]), H(tip), .55 * c["edge"])
    return paint


STYLE = Style("frost",
    dict(ice="#8fbdd6", deep="#28557c", frost="#e8f3f8", snow="#d4e2ec", iron="#4a4445", fur="#5d5f6c", hot="#f6eaff", mid="#b076ff", cool="#4a1f9c"),
    dict(
        skin=("fur", dict(base="fur", tip="#c9d8e4")),
        skin2=("ice", dict(base="ice", deep="deep", frost="frost")),
        plate=("ice", dict(base="ice", deep="deep", frost="frost")),
        trim=("metal", dict(base="iron", shine="#c6d2da")),
        cloth=("cloth", dict(base="#3d4a6b", dirt="#c9d6e0")),
        wood=("wood", dict(base="#6a5646", light="#c9d6e0")),
        bone=("ice", dict(base="#cfe6ef", deep="#6b9ab8", snow=.2)),
        claw=("ice", dict(base="#7fb0cc", deep="#1f4666", snow=.2)),
        dark=("plain", dict(base="#141a26")),
        rope=("rope", dict(base="#8d8a86")),
        **glows("hot", "mid", "cool")),
    Look(ao=.58, cav=.40, edge=.45, top=.20, cool=(.84, .95, 1.14), relief=.5))
