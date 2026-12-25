"""Finds same-facing, coplanar, overlapping triangles from different shells (z-fighting) in a set of Geos."""
import numpy as np
def clip(P, a, b):
    out = []; n = len(P); s = lambda p: (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])
    for i in range(n):
        p, q = P[i], P[(i+1) % n]; sp, sq = s(p), s(q)
        if sp >= 0: out.append(p)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append((p[0] + (q[0]-p[0])*t, p[1] + (q[1]-p[1])*t))
    return out
def area(P): return .5 * sum(P[i][0]*P[(i+1) % len(P)][1] - P[(i+1) % len(P)][0]*P[i][1] for i in range(len(P))) if len(P) > 2 else 0
def find(geos, eps=0.0022, amin=2e-4):
    T = []; sh = []; k = 0
    for g in geos:
        v = np.array(g.v); i = 0
        for m, c in g.shells:
            for t in g.tri[i:i+c]: T.append(v[list(t)]); sh.append((k, g.name + ':' + m))
            i += c; k += 1
    T = np.array(T); N = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); L = np.linalg.norm(N, axis=1, keepdims=True); N = N / np.maximum(L, 1e-12); C = T.mean(1); lo, hi = T.min(1), T.max(1); hits = {}
    for i in range(len(T)):
        j = np.nonzero((N[i+1:] @ N[i] > .9998) & (np.abs((C[i+1:] - C[i]) @ N[i]) < eps + .0) & (lo[i+1:] <= hi[i] + 1e-6).all(1) & (hi[i+1:] >= lo[i] - 1e-6).all(1))[0] + i + 1
        for q in j:
            if sh[i][0] == sh[q][0]: continue
            u = T[i][1] - T[i][0]; u = u / np.linalg.norm(u); w = np.cross(N[i], u); A = [(p @ u, p @ w) for p in T[i]]; B = [(p @ u, p @ w) for p in T[q]]; P = B
            for e in range(3):
                P = clip(P, A[e], A[(e+1) % 3])
                if len(P) < 3: break
            a = area(P) if len(P) > 2 else 0
            if a > amin: key = (sh[i], sh[q]); h = hits.setdefault(key, [0, None]); h[0] += a; h[1] = np.round(C[i] * .5 + C[q] * .5, 2)
    return hits
