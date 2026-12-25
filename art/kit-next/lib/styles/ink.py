"""Ink Show (wave 4): torn posters and shadow theatre in black, cream and blood red, with flat tones and ink lines.  Flat graphic shapes, sharp edges."""
from paint import *

WAVE = 4


@recipe
def paper(base="#d6c79e", ink="#1a1512", red="#97261f", printed=.55, patch=1.0, seed=0):
    """Layers of torn show bills: flat patches, pale torn edges, bars of illegible print, a few blocks of red and black."""
    def paint(P, N, c):
        wob = np.stack([noise(P, 3.1, seed + 40 + i) for i in range(3)], 1) - .5; d, gap, cid = cells(P + wob * .32, 1.05 / patch, seed); col = fillcol(P, base) * (.86 + .22 * noise(P, 1.3, seed + 2))[:, None]; t = (cid * 7.13) % 1
        col = np.where((t > .74)[:, None], H(red) * (.85 + .3 * noise(P, 2.5, seed + 3))[:, None], col); col = np.where((t < .14)[:, None], H(ink) * 1.25, col); dark = t < .14
        a = cid * 6.28; u = P[:, 0] * np.cos(a) + P[:, 1] * np.sin(a) + P[:, 2] * .22; w = P[:, 2] * np.cos(a * .15) - P[:, 0] * .16; row = np.floor(w * 4.6); word = noise(np.stack([np.floor(u * 6.5) * .77, row * 1.31, cid * 40], 1), 1.0, seed + 9)
        line = (np.abs(w * 4.6 - row - .5) < .26) & (word > .42) & (((cid * 3.7) % 1) < printed); bars = (np.abs((u * 2.1) % 1 - .5) < .20) & (((cid * 5.3) % 1) < .22 * printed / .55)
        col = np.where((line | bars)[:, None], np.where(dark[:, None], H(base) * .9, mix(col, H(ink), .82)), col)
        col = mix(col, H("#efe5c8"), step(.075, .045, gap)); col = mix(col, H("#3a3026"), step(.045, .0, gap) * .7); col = stains(P, col, "#8a6a3a", 1.4, seed + 12, .58, .74, .4)
        return mix(mix(col, H(ink), .8 * c["cav"]), H("#f2ead0"), .7 * c["edge"])
    return paint


@recipe
def ink(base="#16120f", wash="#4a4136", paper="#d6c79e", dry=.4, flow=(0, .25, -1), seed=0):
    """Wet black ink and dry brush: solid black with streaks of bare paper where the brush ran out."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.85 + .5 * noise(P, 1.2, seed))[:, None]; s = stretched(P, flow, 9, .45, seed + 2, 2); area = fbm(P, .8, seed + 5, 2)
        col = mix(col, H(wash), step(.50, .62, s) * step(.40, .60, area) * .8); col = mix(col, H(paper), step(.58, .64, s) * step(.66 - .22 * dry, .74 - .22 * dry, area) * .95)
        return mix(col, H(paper), step(.45, .9, c["edge"]) * .55)
    return paint


STYLE = Style("ink",
    dict(cream="#d6c79e", black="#16120f", red="#97261f", hot="#fff1cf", mid="#ff4a32", cool="#9c1410"),
    dict(
        skin=("paper", dict(base="cream", ink="black", red="red")),
        skin2=("ink", dict(base="black", paper="cream")),
        plate=("plain", dict(base="red", var=.2)),
        trim=("plain", dict(base="cream", var=.15)),
        cloth=("cloth", dict(base="red", fade=.1)),
        wood=("plain", dict(base="#5c4c36")),
        bone=("plain", dict(base="#e6dab6", var=.1)),
        claw=("ink", dict(base="black", dry=.15)),
        dark=("plain", dict(base="black", var=.1)),
        rope=("plain", dict(base="#2a221b")),
        **glows("hot", "mid", "cool")),
    Look(ao=.42, cav=.20, edge=.10, top=.20, cool=(1, .97, .93), steps=3, line="#0f0c0a", relief=.25))
