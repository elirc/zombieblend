"""A stricter texture unwrap than the kit's, for this creature only.

The kit looks for faces that land on top of each other on a coarse 48 x 48 grid and lets patches bend by 74 degrees.  Folded places such as the brows then share a few
texels with a face behind them, which showed up as dark specks.  Here a patch may bend by at most 50 degrees and hold no face seen edge-on, and the search uses a fine
grid and is repeated until nothing overlaps.  Importing the module is enough; the kit itself is not changed."""
import numpy as np
import geom

LIMIT, EDGE, FINE = 50.0, .22, 240
if not getattr(geom, "strict", False):
    _charts, _overlap = geom.charts, geom.overlap_faces

    def charts(V, T, limit=74.0):
        ch, axes = _charts(V, T, min(limit, LIMIT)); n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); fn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        for _ in range(12):
            uv, _b = geom.project(V, T, ch); new = ch.max() + 1; moved = False
            for c in np.unique(ch):
                fs = np.nonzero(ch == c)[0]
                if len(fs) < 2: continue
                ax = n[fs].sum(0); ax = ax / max(np.linalg.norm(ax), 1e-12); bad = set(_overlap(uv, fs, FINE).astype(int).tolist()) | set(fs[fn[fs] @ ax < EDGE].astype(int).tolist())
                if not bad or len(bad) == len(fs): continue
                at = {}
                for f in bad:
                    for a, b in ((0, 1), (1, 2), (2, 0)): at.setdefault(tuple(sorted((int(T[f, a]), int(T[f, b])))), []).append(f)
                near = {f: set() for f in bad}
                for m in at.values():
                    for f in m: near[f].update(m)
                while bad:                                                               # neighbours that move out stay together
                    todo = [bad.pop()]
                    while todo:
                        f = todo.pop(); ch[f] = new
                        for g in near[f] & bad: bad.discard(g); todo.append(g)
                    new += 1
                moved = True
            if not moved: break
        return ch, axes
    geom.charts = charts; geom.overlap_faces = lambda uv, fs, res=48: _overlap(uv, fs, FINE); geom.strict = True
