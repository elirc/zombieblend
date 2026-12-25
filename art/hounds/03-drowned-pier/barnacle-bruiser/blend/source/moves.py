"""How the Barnacle Bruiser moves: a rolling waddle, a scoop with the underjaw, and a charge with both shells."""
from kit import *
from motion import scale, slow, fit, grid, roll, mark_hit, Z3


def _hop(rig, L, p, go, start, land, back, home, r):
    """Front paws hop forward with the lunge and come back; hind paws push off."""
    def feet(l, t):
        t = t / p
        if "Front" not in l["name"]: return roll(rig, l, Z3, float(key(t, [(0, 0), (start, 0), (land, 24), (back - .1, 18), (home, 0)])[0]))
        d = 0.0 if l["side"] > 0 else .06; k = float(key(t, [(start + d, 0), (land + d, go), (back + d, go), (home - .08 + d, 0)])[0]); y = .42 * bump(t, start + d, land + d) + .32 * bump(t, back + d, home - .08 + d); return np.array([0, y * L, -k * r]), 10 * bump(t, start + d, land + d)
    return feet


def scoop(rig):
    """Sinks until the chin nearly drags on the boards, mouth wide open, then shovels forward and up and snaps shut."""
    L = scale(rig); p = 1.22 * slow(rig); T = 3.0 * p; up, hit = 1.20 * p, 1.50 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        r = L * rc

        def body(t):
            y = -.10 * L - sink; s = 1.0 * np.sin(t * 40) * ease(t, .6 * p, .9 * p) * (1 - ease(t, 1.16 * p, 1.22 * p)); w = 8 * np.sin((t - 1.62 * p) * 23) * ease(t, 1.60 * p, 1.68 * p) * (1 - ease(t, 1.95 * p, 2.2 * p))
            q = tracks(t, pos=k([(0, (0, y, 0)), (.85, (0, y - .42 * L, .50 * r)), (1.20, (0, y - .50 * L, .60 * r)), (1.50, (0, y - .16 * L, -1.05 * r), "in"), (1.78, (0, y - .02 * L, -1.10 * r)), (2.20, (0, y - .10 * L, -.80 * r)), (3.0, (0, y, 0))]),
                       rot=k([(0, 0), (.85, -5), (1.20, -7), (1.45, -4), (1.72, 6), (2.2, 1), (3.0, 0)]), Spine=k([(0, 0), (.9, 6), (1.20, 8), (1.50, -7), (2.0, -4), (3.0, 0)]),
                       Neck=k([(0, -3), (.85, -20), (1.20, -24), (1.46, -14), (1.74, 13), (2.2, 6), (3.0, -3)]), Head=k([(0, 2), (.85, 17), (1.20, 20), (1.46, 14), (1.74, 13), (2.2, 5), (3.0, 2)]), Jaw=k([(0, -3), (.5, -12), (1.05, -42), (1.40, -46), (1.52, 2), (2.0, 1), (3.0, -3)]), Tail=k([(0, 0), (1.1, 24), (1.5, -12), (3.0, 0)]))
            q["rot"] = q["rot"] + [0, s, 0]; q["Head"] = q["Head"] + [0, 0, w]; return q
        return bake(rig, "bite", T, grid(T, (up, 1.80 * p), hit), body, _hop(rig, L, p, 1.05, 1.24, 1.48, 2.15, 2.7, r), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.40 * p, 3), round(1.66 * p, 3)], events=[dict(t=round(.35 * p, 3), name="Growl"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="Bite"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "bite"); return mark_hit(rig, A, hit, ["Head", "Jaw"])


def butt(rig):
    """Turns one shell aside, tucks its chin and rams with both."""
    L = scale(rig); p = 1.22 * slow(rig); T = 3.1 * p; up, hit = 1.30 * p, 1.62 * p; k = lambda q: [(a * p, *b) for a, *b in q]

    def make(sink, rc):
        r = L * rc

        def body(t):
            y = -.10 * L - sink; s = 1.4 * np.sin(t * 36) * ease(t, .7 * p, 1.0 * p) * (1 - ease(t, 1.26 * p, 1.32 * p))
            q = tracks(t, pos=k([(0, (0, y, 0)), (.9, (0, y - .30 * L, .66 * r)), (1.30, (0, y - .34 * L, .78 * r)), (1.62, (0, y - .20 * L, -1.30 * r), "in"), (1.80, (0, y - .12 * L, -1.08 * r)), (2.35, (0, y - .14 * L, -.85 * r)), (3.1, (0, y, 0))]),
                       rot=k([(0, 0), (.9, (4, 5, -3)), (1.30, (5, 6, -4)), (1.62, (-7, 0, 0), "in"), (1.82, (3, 0, 0)), (2.35, 0), (3.1, 0)]), Spine=k([(0, 0), (.9, (4, -5, 2)), (1.30, (5, -6, 3)), (1.62, -6), (2.3, 0), (3.1, 0)]),
                       Neck=k([(0, -3), (.9, (14, 14, 0)), (1.30, (16, 16, 0)), (1.62, (-12, 0, 0), "in"), (1.86, (2, 0, 0)), (2.35, -6), (3.1, -3)]), Head=k([(0, 2), (.9, (-2, 8, -8)), (1.30, (-4, 9, -9)), (1.60, (-22, 0, 0), "in"), (1.86, (2, 0, 7)), (2.35, (4, 0, -5)), (3.1, 2)]), Jaw=k([(0, -3), (.9, -9), (1.30, -9), (1.5, 2), (2.0, 2), (3.1, -3)]), Tail=k([(0, 0), (1.2, 20), (1.6, -14), (3.1, 0)]))
            q["rot"] = q["rot"] + [0, s, 0]; return q
        return bake(rig, "butt", T, grid(T, (up, 1.90 * p), hit), body, _hop(rig, L, p, 1.18, 1.32, 1.60, 2.3, 2.85, r), windUpEnds=round(up, 3), hitTime=round(hit, 3), hitWindow=[round(1.52 * p, 3), round(1.74 * p, 3)], events=[dict(t=round(.4 * p, 3), name="Snort"), dict(t=round(up, 3), name="LungeStart"), dict(t=round(hit, 3), name="ShellImpact"), dict(t=round(T, 3), name="Recovered")])
    A = fit(make, rig, "butt"); return mark_hit(rig, A, hit, ["Armor_LeftShell", "Armor_RightShell", "Head"])


def ease_head(name, t, length, pose):
    """In the death it turns its head a little less far, so that the hook of the left shell stays off its front leg."""
    if name == "death": k = ease(t / length, .30, .55); pose["Neck"] = np.asarray(pose["Neck"], float) - [0, 9 * k, 0]; pose["Head"] = np.asarray(pose["Head"], float) - [0, 5 * k, 0]


CLIPS = dict(walk=dict(sway=1.6, neck=-3, pace=1.4, stride=.9), bite=scoop, howl=dict(up=20, up_head=20, gape=44), butt=butt)
