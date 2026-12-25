"""How Lanternlure moves: a slow stalk with the lantern nodding, a strike that baits first, and a swing with the lantern itself."""
from kit import *
from motion import scale, slow, fit, grid, roll, mark_hit, Z3


def _hop(rig, L, p, go, start, land, back, home, r):
    """Front paws hop forward with the lunge and come back; hind paws push off."""
    def feet(l, t):
        t = t / p
        if "Front" not in l["name"]: return roll(rig, l, Z3, float(key(t, [(0, 0), (start, 0), (land, 26), (back - .1, 18), (home, 0)])[0]))
        d = 0.0 if l["side"] > 0 else .06; k = float(key(t, [(start + d, 0), (land + d, go), (back + d, go), (home - .08 + d, 0)])[0]); y = .55 * bump(t, start + d, land + d) + .40 * bump(t, back + d, home - .08 + d); return np.array([0, y * L, -k * r]), 14 * bump(t, start + d, land + d)
    return feet


def strike(rig):
    """Sinks down, lowers the lantern in front of itself and makes it twitch while the jaws creep open; then the stalk whips out of the way and the jaws come through where the light was."""
    L = scale(rig); p = 1.30 * slow(rig); T = 3.5 * p; up, hit = 1.62 * p, 1.92 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        r = L * rc

        def body(t):
            y = -.10 * L - sink; on = ease(t, .8 * p, 1.0 * p) * (1 - ease(t, 1.5 * p, 1.6 * p)); tw = np.sin(t * 17) * on; w = 7 * np.sin((t - 2.0 * p) * 24) * ease(t, 1.98 * p, 2.06 * p) * (1 - ease(t, 2.3 * p, 2.6 * p))
            q = tracks(t, pos=k([(0, (0, y, 0)), (.95, (0, y - .50 * L, .48 * r)), (1.62, (0, y - .60 * L, .66 * r)), (1.92, (0, y - .10 * L, -1.30 * r), "in"), (2.20, (0, y - .24 * L, -1.22 * r)), (2.65, (0, y - .16 * L, -.90 * r)), (3.5, (0, y, 0))]),
                       rot=k([(0, 0), (.95, -6), (1.62, -7), (1.86, 5), (1.98, -3), (2.4, -3), (3.5, 0)]), Spine=k([(0, 0), (1.0, 9), (1.62, 11), (1.92, -9), (2.4, -4), (3.5, 0)]),
                       Neck=k([(0, -4), (.95, 0), (1.62, 5), (1.90, 0), (2.02, -9), (2.6, -8), (3.5, -4)]), Head=k([(0, 0), (.95, 3), (1.62, 6), (1.86, 17), (2.00, -5), (2.6, -1), (3.5, 0)]), Jaw=k([(0, 0), (.6, -4), (1.45, -30), (1.80, -40), (1.93, 13), (2.4, 12), (3.0, 2), (3.5, 0)]),
                       Tail=k([(0, 0), (1.3, 22), (1.9, -14), (3.5, 0)]), Stalk=k([(0, 0), (.95, (-22, 8, 4)), (1.60, (-25, 9, 5)), (1.84, (2, -36, -14)), (2.15, (0, -30, -8)), (2.7, (0, -12, -2)), (3.5, 0)]), StalkTip=k([(0, 0), (.95, -16), (1.60, -18), (1.84, (8, -24, -8)), (2.15, (2, -12, 0)), (2.7, 0), (3.5, 0)]))
            q["Stalk"] = q["Stalk"] + [1.6 * tw, 0, 0]; q["StalkTip"] = q["StalkTip"] + [4 * tw, 0, 3 * tw]; q["Head"] = q["Head"] + [0, 0, w]; return q
        return bake(rig, "bite", T, grid(T, (up, 2.12 * p), hit), body, _hop(rig, L, p, 1.18, 1.66, 1.90, 2.6, 3.2, r), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.84 * p, 3), round(2.04 * p, 3)], events=[dict(t=round(.9 * p, 3), name="LureTwitch"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "bite"); return mark_hit(rig, A, hit, ["Head", "Jaw"])


def lash(rig):
    """Winds its head round to the right and swings the lantern across in front of it like a flail."""
    L = scale(rig); p = 1.30 * slow(rig); T = 3.3 * p; up, hit = 1.35 * p, 1.70 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        def body(t):
            y = -.10 * L - sink; return tracks(t, pos=k([(0, (0, y, 0)), (.9, (.05 * L, y - .18 * L, .30 * L)), (1.35, (.06 * L, y - .20 * L, .34 * L)), (1.72, (-.05 * L, y - .22 * L, -.34 * L)), (2.2, (-.05 * L, y - .16 * L, -.26 * L)), (3.3, (0, y, 0))]), rot=k([(0, 0), (.9, (3, -7, 4)), (1.35, (3, -8, 5)), (1.72, (-4, 6, -4)), (2.2, (-1, 6, -3)), (3.3, 0)]), Spine=k([(0, 0), (.9, (0, 6, 0)), (1.35, (0, 7, 0)), (1.72, (2, -5, 0)), (2.2, (0, -4, 0)), (3.3, 0)]),
                       Neck=k([(0, -4), (.9, (8, -24, -6)), (1.35, (9, -28, -8)), (1.70, (-9, 6, 4)), (1.92, (-9, 26, 8)), (2.3, (-6, 22, 5)), (3.3, -4)]), Head=k([(0, 0), (.9, (8, -20, -8)), (1.35, (9, -23, -10)), (1.70, (-8, 5, 3)), (1.92, (-5, 22, 10)), (2.3, (0, 16, 6)), (3.3, 0)]), Jaw=k([(0, 0), (1.2, -9), (1.7, 8), (2.4, 4), (3.3, 0)]), Tail=k([(0, 0), (1.2, (8, 22, 0)), (1.9, (4, -24, 0)), (3.3, 0)]),
                       Stalk=k([(0, 0), (.9, (18, 0, 8)), (1.35, (22, 0, 10)), (1.70, (-30, 0, -4)), (1.95, (-26, 0, -8)), (2.4, (-8, 0, -3)), (3.3, 0)]), StalkTip=k([(0, 0), (.9, (14, 0, 0)), (1.35, (18, 0, 0)), (1.70, (-22, 0, 0)), (1.98, (-14, 0, 0)), (2.5, (6, 0, 0)), (3.3, 0)]))
        return bake(rig, "lash", T, grid(T, (up, 2.05 * p), hit), body, lambda l, t: (Z3, 0), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.52 * p, 3), round(1.95 * p, 3)], events=[dict(t=round(.5 * p, 3), name="StalkCreak"), dict(t=round(up, 3), name="SwingStart"), dict(t=round(hit, 3), name="LanternHit"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "lash"); return mark_hit(rig, A, hit, ["Lure"], path=True)


def stalk(name, t, T, pose):
    """The stalk nods with the step, leans against a howl, and folds down when the dog dies."""
    a = 2 * np.pi * t / T; add = dict(walk=(1.5 * np.sin(2 * a - .8), 1.5 * np.sin(a), 0), howl=(-15 * ease(t, .1 * T, .32 * T) * (1 - ease(t, .74 * T, T)), -10 * ease(t, .1 * T, .32 * T) * (1 - ease(t, .74 * T, T)), 0)).get(name)
    if name == "death": g = ease(t, .30 * T, .74 * T); add = (-20 * bump(t, 0, .34 * T) - 4 * g, -18 * ease(t, .02 * T, .30 * T), 0); pose["Stalk"] = np.asarray(pose.get("Stalk", (0, 0, 0)), float) + (0, 0, -64 * g)      # keels over to the right, lantern to the floor
    if add is None: return
    for j, k in (("Stalk", 1.0), ("StalkTip", 1.4)): pose[j] = np.asarray(pose.get(j, (0, 0, 0)), float) + np.array(add) * k


CLIPS = dict(walk=dict(sway=.8, neck=-5, head=1, jaw=-5, pace=1.30, stride=1.0, lift=1.15), bite=strike, howl=dict(up=20, up_head=20, gape=34), death=dict(lean=-12), lash=lash)
