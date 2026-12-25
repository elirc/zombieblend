"""Triangles per part (a helper for building, not used by the model)."""
import os, sys
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, *[".."] * 4, "kit", "lib")); from kit import *
cr = load_asset(os.path.dirname(here)); n2 = set(cr.mirror.values()); t = {n: sum(len(g.mesh.T) if g.mesh is not None else g.tris or 0 for g in p.groups) for n, p in cr.pieces.items()}; print("total", sum(k * (2 if n in n2 else 1) for n, k in t.items())); print(", ".join("%s%s %d" % (n, "*2" if n in n2 else "", k) for n, k in sorted(t.items(), key=lambda q: -q[1] * (2 if q[0] in n2 else 1))))
