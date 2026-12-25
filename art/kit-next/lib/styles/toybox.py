"""Clockwork Toybox (wave 2): old tin and wooden toys in chipped red, blue and cream enamel, brass, teal glow.  Hard, simple geometric shapes."""
from paint import *

WAVE = 2


@recipe
def tin(base="#a33a2e", metal="#a3a5a0", primer="#33241d", rust="#7d4526", chip=.5, fade=.35, seed=0):
    """Enamelled tin: faded paint chipped down to primer and bare metal, worst on the edges, with rust runs and scratches."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.84 + .30 * fbm(P, 1.1, seed, 3))[:, None]; col = mix(col, col.mean(1, keepdims=True) * np.array([1.12, 1.06, .96], F) + .06, fade * step(.42, .72, fbm(P, 1.4, seed + 2, 2)))
        s = stretched(P, (.2, 1, .3), 16, 1.1, seed + 6, 1); col = mix(col, np.minimum(col * 1.5 + .08, 1), step(.80, .88, s) * .5)
        w = fbm(P, 2.3, seed + 4, 4) + .30 * c["edge"] + .10 * noise(P, 9, seed + 5); t = .84 - .22 * chip
        bare = fillcol(P, metal) * (.62 + .55 * noise(P, 6, seed + 7))[:, None]; bare = mix(bare, H(rust), step(.45, .65, fbm(P, 3.1, seed + 8, 3)) * .8)
        col = mix(col, H(rust), step(.58, .74, fbm(P, (5, 5, .7), seed + 11, 2)) * .45); col = mix(col, H(primer), step(t - .045, t - .015, w) * .9); col = mix(col, bare, step(t + .005, t + .03, w)); return mix(col, H("#241a15"), .55 * c["cav"])
    return paint


STYLE = Style("toybox",
    dict(red="#a33a2e", blue="#33586f", cream="#cdbf98", metal="#a3a5a0", rust="#7d4526", brass="#8c6a2c", hot="#dffff8", mid="#35d6c4", cool="#0b6f78"),
    dict(
        skin=("tin", dict(base="red", metal="metal", rust="rust")),
        skin2=("tin", dict(base="blue", metal="metal")),
        plate=("tin", dict(base="cream", metal="metal")),
        trim=("verdigris", dict(base="brass", amount=.15)),
        cloth=("cloth", dict(base="blue")),
        wood=("wood", {}),
        bone=("tin", dict(base="#d8d2bd", chip=.3)),
        claw=("metal", dict(base="#77736c", rusty=.4)),
        dark=("plain", dict(base="#17191c")),
        rope=("rope", {}),
        **glows("hot", "mid", "cool")),
    Look(ao=.60, cav=.50, edge=.50, top=.14, relief=.35))
