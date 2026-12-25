"""Thornwood Harvest (wave 6): bark, straw, burlap, gourds and mushrooms, yellow-green glow.  Twisted, lopsided, organic shapes."""
from paint import *

WAVE = 6


@recipe
def bark(base="#64503a", dark="#1f1610", moss="#64763a", lichen="#a9b083", axis=(0, 0, 1), mossy=.45, seed=0):
    """Ridged bark plates split by dark fissures, moss on top."""
    def paint(P, N, c):
        q = 1 - np.abs(2 * stretched(P, axis, 2.5, .62, seed, 3) - 1); g = stretched(P, axis, 9, 1.6, seed + 4, 2); col = fillcol(P, base) * (.62 + .72 * g)[:, None]; col = mix(col, H(dark), step(.76, .93, q) * .95); col = lighten(col, step(.55, .30, q) * .35)
        m = fbm(P, 1.3, seed + 7, 4) + .30 * np.clip(N[:, 2], 0, 1); col = mix(col, H(moss) * (.7 + .6 * noise(P, 8, seed + 9))[:, None], step(.78 - .3 * mossy, .90 - .3 * mossy, m) * .9)
        d, _, cid = cells(P, 2.2, seed + 13); col = mix(col, H(lichen), step(.30, .20, d) * (cid > .82) * .75); return lighten(mix(col, H(dark), .7 * c["cav"]), .5 * c["edge"])
    return paint


@recipe
def straw(base="#b8974c", dark="#4f3a18", light="#e8d391", axis=(1, 0, .15), twine=0.0, seed=0):
    """Packed straw: crossing stalks with dark gaps.  twine = spacing in studs of binding cords across `axis`."""
    A = [unit(np.asarray(axis, F)), unit(np.asarray(axis, F) + v(.1, .55, .5)), unit(np.asarray(axis, F) + v(-.1, .3, -.75))]

    def paint(P, N, c):
        s = np.max([stretched(P, a, 11, .55, seed + 5 * i, 1) - .05 * i for i, a in enumerate(A)], 0); col = mix(fillcol(P, dark), H(base), step(.46, .66, s)); col = mix(col, H(light), step(.70, .84, s) * .8); col = col * (.78 + .42 * fbm(P, 1.0, seed + 20, 2))[:, None]
        if twine: t = (P @ A[0]) / twine; col = mix(col, H("#3a2a17"), step(.085, .055, np.abs(t - np.round(t))) * .9)
        return mix(mix(col, H("#2a1d0c"), .75 * c["cav"]), H(light), .45 * c["edge"])
    return paint


@recipe
def burlap(base="#94794f", dark="#3f301d", stitch="#2a1e14", freq=7.0, patches=.35, seed=0):
    """Coarse sacking with darker patches and stitched seams."""
    def paint(P, N, c):
        w = np.sin(P[:, 0] * freq * 2.2 + P[:, 1] * freq * 1.3) * np.sin(P[:, 2] * freq * 2.4 - P[:, 1] * freq * .8); col = fillcol(P, base) * (.86 + .13 * w + .22 * (fbm(P, 1.5, seed, 3) - .5))[:, None]
        d, gap, cid = cells(P, .75, seed + 4); col = np.where((cid < patches)[:, None], col * np.array([.72, .74, .70], F), col); seam = (cid < patches) & (gap < .10); col = np.where((seam & (np.sin((P[:, 0] + P[:, 1] + P[:, 2]) * freq * 2.6) > .1))[:, None], H(stitch), col)
        col = stains(P, col, dark, 2.2, seed + 9, .55, .72, .7); return lighten(mix(col, H(dark), .6 * c["cav"]), .4 * c["edge"])
    return paint


@recipe
def gourd(base="#b4672c", dark="#4d2912", light="#e0a052", c0=(0, 0, 0), axis=(0, 0, 1), ribs=9, seed=0):
    """Ribbed pumpkin or squash skin round a centre."""
    M = frame(axis, (.1, 1, .1))

    def paint(P, N, c):
        q = (P - np.asarray(c0, F)) @ M; w = .5 + .5 * np.cos(np.arctan2(q[:, 1], q[:, 0]) * ribs); col = mix(fillcol(P, dark), H(base), step(.02, .55, w)); col = mix(col, H(light), step(.6, 1, w) * step(.40, .65, fbm(P, 2, seed, 3)) * .6); d, _, cid = cells(P, 4, seed + 3); col = mix(col, H("#d8c07c"), step(.26, .16, d) * (cid > .7) * .5); return lighten(mix(col, H(dark), .7 * c["cav"]), .45 * c["edge"])
    return paint


@recipe
def mushroom(base="#8f3f2c", spot="#d9c9a0", gill="#b9a27c", freq=1.5, seed=0):
    """Toadstool cap on top, pale gills underneath."""
    def paint(P, N, c):
        col = fillcol(P, base) * (.75 + .5 * fbm(P, 1.6, seed, 3))[:, None]; d, _, cid = cells(P, freq, seed + 2); col = mix(col, H(spot), step(.36, .30, d) * (cid > .35)); g = H(gill) * (.62 + .5 * np.abs(np.sin(np.arctan2(P[:, 1], P[:, 0]) * 22)))[:, None]; return lighten(mix(col, g, step(-.15, -.45, N[:, 2])), .4 * c["edge"])
    return paint


STYLE = Style("thornwood",
    dict(bark="#64503a", moss="#64763a", straw="#b8974c", burlap="#94794f", gourd="#b4672c", hot="#f8ffd0", mid="#b8e03a", cool="#4c7a14"),
    dict(
        skin=("bark", dict(base="bark", moss="moss")),
        skin2=("straw", dict(base="straw")),
        plate=("wood", dict(base="#77593a", dark="#2a1c10")),
        trim=("metal", dict(base="#4d443a")),
        cloth=("burlap", dict(base="burlap")),
        wood=("bark", dict(base="#7b6547", mossy=.2)),
        bone=("bone", dict(base="#c7b98a", root="#4a4020")),
        claw=("wood", dict(base="#3f2d1d", dark="#140d08", light="#a88a5a")),
        dark=("plain", dict(base="#17120c")),
        rope=("rope", dict(base="#9b8250")),
        **glows("hot", "mid", "cool")),
    Look(ao=.70, cav=.50, edge=.32, top=.18, cool=(.94, 1.0, .92), relief=.7))
