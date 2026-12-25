"""Drowned Pier (wave 3): dredged from under the boardwalk.  Barnacles, kelp, wet timber, verdigris brass, plain cold blue glow.  Lumpy, encrusted shapes."""
from paint import *

WAVE = 3


@recipe
def barnacle(base="#46554f", shell="#bdb59b", mouth="#1b1a18", weed="#3d4a28", amount=.5, freq=2.6, seed=0):
    """Sea crust: wet dark growth with clusters of painted barnacles.  Add a few mesh.barnacle() shells on top for the outline."""
    def paint(P, N, c):
        n = fbm(P, 1.6, seed, 4); col = fillcol(P, base) * (.62 + .75 * n)[:, None]; col = mix(col, H(weed), step(.50, .64, stretched(P, (0, 0, 1), 5, .8, seed + 2)) * .75); col = stains(P, col, "#7b5a3c", 3.0, seed + 5, .60, .72, .5)
        where = step(.60 - .28 * amount, .70 - .28 * amount, fbm(P, .9, seed + 7, 2) + .10 * c["edge"])
        for f, s in ((freq, 11), (freq * 1.9, 23)):                                       # big shells, then small ones between them
            d, gap, cid = cells(P, f, seed + s); r = d / (.30 + .20 * cid); on = where * step(1.0, .88, r); rib = .80 + .28 * noise(P, f * 7, seed + s)
            sh = fillcol(P, shell) * (rib * (.55 + .55 * step(1.0, .35, r)))[:, None]; sh = mix(sh, H(mouth), step(.36, .26, r)); col = mix(col, H("#14181a"), where * step(1.25, 1.0, r) * .5); col = mix(col, sh, on)
        return lighten(mix(col, H("#11181a"), .5 * c["cav"]), .45 * c["edge"])
    return paint


@recipe
def kelp(base="#3f4d22", light="#7c8a3c", dark="#151a0e", flow=(0, 0, 1), seed=0):
    def paint(P, N, c):
        s = stretched(P, flow, 6, .5, seed, 2); col = mix(fillcol(P, dark), H(base), step(.25, .6, s)); col = mix(col, H(light), step(.62, .74, s) * .7); return mix(mix(col, H(dark), .5 * c["cav"]), H(light), .6 * c["edge"])
    return paint


STYLE = Style("pier",
    dict(crust="#46554f", shell="#bdb59b", timber="#5a4633", brass="#8c6a2c", green="#4f8a76", weed="#3f4d22", rope="#8a7a58", hot="#dcebff", mid="#3f9bff", cool="#123c9e"),
    dict(
        skin=("barnacle", dict(base="crust", shell="shell")),
        skin2=("wetwood", dict(base="timber")),
        plate=("verdigris", dict(base="brass", green="green")),
        trim=("metal", dict(base="#4c463f")),
        cloth=("kelp", dict(base="weed")),
        wood=("wetwood", dict(base="timber")),
        bone=("bone", dict(base="shell", root="#4a4a38")),
        claw=("bone", dict(base="#8f8a74", root="#2c2c24")),
        dark=("plain", dict(base="#0f1618")),
        rope=("rope", dict(base="rope")),
        **glows("hot", "mid", "cool")),
    Look(ao=.70, cav=.50, edge=.35, top=.14, cool=(.80, .98, 1.10), relief=.65))
