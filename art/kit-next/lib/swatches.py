"""A board of balls, one per recipe or per style role, to compare surfaces."""
from view import *


def board(path, names=()):
    """names: recipe names, or a wave name to see its twelve roles.  Nothing = every recipe."""
    tiles = []; ico = lambda P: smin(ellipsoid(P, (0, 0, 1.55), (1.25, 1.25, 1.3)), box(P, (.9, .5, .55), (.55, .55, .5), .06), .15) + .05 * np.sin(P[:, 2] * 5) * (P[:, 1] < -.2)
    L = [(s, r) for s in names if s in STYLES for r in STYLES[s].roles] or [(None, r) for r in (names or RECIPES)]
    V, T = surface_nets(*sample_grid(ico, (-1.6, -1.6, .0), (1.7, 1.6, 3.1), .045), .045); N = unit(grad(ico, V, .02)).astype(F); pc = Piece("x", "x", 1.7)
    for s, r in L:
        p = STYLES[s](r, 3) if s else RECIPES[r](seed=3, **(dict(z0=.2, z1=2.8) if r == "flamepaint" else {})); g = Group(None, [(ico, p)]); g.lo, g.hi = v(-2, -2, -1), v(2, 2, 4); pc.groups = [g]; C = pc.shade(V, N, 0, STYLES[s].look if s else Look()); tiles.append(label(shoot((V, T, N, C, np.full(len(V), 1.0 if getattr(p, "lit", 0) else 0, F)), -30, 12, (220, 220), floor=False), ("%s: %s" % (s, r)) if s else r))
    return sheet(tiles, 7 if not names else 6, path)
