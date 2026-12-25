"""Pieces of a jointed creature (sculpt side, pure numpy): bounds, roles, surface cracks, posed preview."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zcore import *
import crig
from concurrent.futures import ThreadPoolExecutor


class Piece(Part):
    """One mesh object.  role: body, cloth, glow, armor, weapon.  on: the rig part it rides on (itself for rig parts)."""
    def __init__(self, name, groups, on=None, role="body", uv=1.0, scale=1.6, weak=False, note="", span=((-4, -7, -1), (4, 7, 7))):
        self.name, self.groups, self.uv, self.scale = name, groups, uv, scale
        self.on, self.role, self.weak, self.note = on or name, role, weak, note
        self.span = span; self.lo = self.hi = None

    def fit(self):
        lo, hi = (np.array(a, F) for a in self.span); st = .22 * max(1, (hi - lo).max() / 14)
        ax = [np.arange(lo[i], hi[i] + st, st, dtype=F) for i in range(3)]
        G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3); d = chunked(self.sdf, G); m = d < st * .9
        assert m.any(), self.name + " is empty"
        self.lo, self.hi = (G[m].min(0) - st * .6 - .05).astype(F), (G[m].max(0) + st * .6 + .05).astype(F)
        for g in self.groups:                              # explicit shells carry their own size
            if g.mesh is not None: self.lo = np.minimum(self.lo, g.mesh[0].min(0) - .1); self.hi = np.maximum(self.hi, g.mesh[0].max(0) + .1)
        return self


def fit_all(ps):
    with ThreadPoolExecutor(3) as ex: list(ex.map(lambda p: p.fit(), ps.values()))
    return ps


# ---------------------------------------------------------------- cracks that hug a surface
def snap(f, p, off=0.0):
    p = np.asarray(p, F).reshape(1, 3)
    for _ in range(12):
        g = grad(f, p, .01); p = p - g * ((f(p) - off) / np.maximum((g * g).sum(1), .3))[:, None] * .8
    return p[0]


def grow_cracks(f, start, direction, n=6, step=.38, seed=0, branch=.45, r=.06, wander=.7):
    """Jagged branching line over the surface of f.  -> list of (a, b, ra, rb)"""
    rnd = np.random.default_rng(seed); segs = []

    def walk(p, d, n, r):
        p = snap(f, p)
        for i in range(n):
            nrm = unit(grad(f, p[None], .02))[0]; j = rnd.normal(size=3) * wander; d2 = d + j; d2 = d2 - nrm * (d2 @ nrm); d2 = d2 / max(np.linalg.norm(d2), 1e-6)
            q = snap(f, p + d2 * step * rnd.uniform(.7, 1.3)); r2 = r * (.86 if i < n - 1 else .35); segs.append((p, q, r, r2))
            if n - i > 2 and rnd.random() < branch:
                s_ = np.cross(nrm, d2) * rnd.choice([-1, 1]); walk(q, unit((d2 * .4 + s_)[None])[0], max(2, (n - i) // 2), r2 * .8)
            p, r = q, r2; d = d * .7 + d2 * .3
    walk(np.asarray(start, F), unit(np.asarray(direction, F)[None])[0], n, r)
    return segs


def seg_sdf(segs):
    A = np.array([s[0] for s in segs], F); B = np.array([s[1] for s in segs], F); ra = np.array([s[2] for s in segs], F); rb = np.array([s[3] for s in segs], F)
    lo, hi = np.minimum(A, B).min(0) - .5, np.maximum(A, B).max(0) + .5

    def f(P):
        q = np.clip(P, lo, hi); far = length(P - q); out_ = far + .4; m = far < .35
        if m.any():
            d = None; Pm = P[m]
            for a, b, x, y in zip(A, B, ra, rb):
                e = capsule(Pm, a, b, x, y); d = e if d is None else np.minimum(d, e)
            out_[m] = d
        return out_.astype(F)
    return f


def ember_halo(crack, base, reach=.22):
    """Paint wrapper: charred skin with a hot rim beside a crack."""
    def paint(P, N, c):
        col = base(P, N, c); d = crack(P)
        col = mix(col, hexrgb("#17100e")[None], step(reach * 1.5, reach * .3, d) * .85)
        col = mix(col, hexrgb("#c2461a")[None], step(reach * .55, .0, d) * .95)
        return col
    return paint


def ember(P, N, c, seed=0, hot="#ffd77a", mid="#ff8a2a", cool="#c23a12"):
    n = fbm(P, 5.5, seed, 3); col = mix(np.repeat(hexrgb(cool)[None], len(P), 0), hexrgb(mid)[None], step(.30, .52, n))
    return mix(col, hexrgb(hot)[None], step(.50, .72, n))


def glow_layer(name, f, seed=0, paint=None):
    l = Layer(name, f, paint or (lambda P, N, c: ember(P, N, c, seed))); l.lit = .95
    return l


def link(c, along, side, L=.20, W=.12, r=.045, nu=8, nv=3, gap=0):
    """Low-poly chain link: closed oval ring, centre c, long axis `along`, flat axis `side`.  gap > 0: snapped open, capped at both ends (gap = radians missing)."""
    c = np.asarray(c, F); a = unit(np.asarray(along, F)[None])[0]; s = np.asarray(side, F); s = unit((s - a * (s @ a))[None])[0]; n = np.cross(a, s); V, T = [], []
    ang = np.linspace(0, 2 * np.pi, nu, endpoint=False) if not gap else np.linspace(gap / 2, 2 * np.pi - gap / 2, nu)
    for u in ang:
        p = c + a * np.cos(u) * L + s * np.sin(u) * W; o = unit((a * np.cos(u) / L + s * np.sin(u) / W)[None])[0]
        for w in np.linspace(0, 2 * np.pi, nv, endpoint=False): V.append(p + o * np.cos(w) * r + n * np.sin(w) * r)
    for i in range(nu if not gap else nu - 1):
        j = (i + 1) % nu
        for k in range(nv):
            q = (k + 1) % nv; A, B, C, D = i * nv + k, j * nv + k, j * nv + q, i * nv + q; T += [(A, B, C), (A, C, D)]
    if gap:
        e = (nu - 1) * nv; T += [(0, k, k + 1) for k in range(1, nv - 1)] + [(e, e + k + 1, e + k) for k in range(1, nv - 1)]
    V = np.array(V, F); T = np.array(T); x, y, z = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    if np.einsum("ij,ij->", x - c, np.cross(y - c, z - c)) < 0: T = T[:, [0, 2, 1]]
    return V, [tuple(int(q) for q in t) for t in T]


def hang(pts, L=.2, W=.12, r=.045, gap_last=1.6, **kw):
    """Chain of links through pts (link centres), each turned a quarter from the last."""
    out_ = []; pts = [np.asarray(p, F) for p in pts]
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; s = np.array([1, 0, 0], F) if i % 2 == 0 else np.cross(d, [1, 0, 0]); out_.append(link(p, d if len(pts) > 1 else (0, 0, 1), s, L, W, r, gap=gap_last if i == len(pts) - 1 else 0, **kw))
    return out_


def links_sdf(pts, L, W, r):
    return lambda P: np.min([length((P - np.asarray(p, F)) / v(1, 1, 1)) for p in pts], 0) - L


# ---------------------------------------------------------------- quick posed preview (no Blender)
def prep(p, vox):
    G, lo = sample_grid(p.sdf, p.lo, p.hi, vox); p.field = lambda P: tri(G, lo, vox, P); return p


def trace(pieces, world, yaw, pitch, ppu, ctr, W, H, ground=True, scroll=0.0, exposure=1.0):
    """world: {rig part: 4x4 Roblox matrix} or None"""
    R = rot(0, 0, 180 + yaw) @ rot(-pitch, 0, 0); right, fwd, up = R[:, 0], R[:, 1], R[:, 2]
    X, Y = np.meshgrid((np.arange(W) - W / 2 + .5) / ppu, (H / 2 - np.arange(H) - .5) / ppu)
    O = (np.asarray(ctr, F) + X.reshape(-1, 1) * right + Y.reshape(-1, 1) * up - fwd * 25).astype(F)
    key, rim = unit(np.array([right * -.55 + up * .8 - fwd * .7]))[0], unit(np.array([right * .8 + up * .5 + fwd * .7]))[0]
    Z = np.full(W * H, 1e9, F); C = np.tile(np.array([.014, .018, .025], F), (W * H, 1))
    if ground and fwd[2] < -.01:
        t = -O[:, 2] / fwd[2]; P = O + fwd * t[:, None]; g = ((np.floor(P[:, 0]) + np.floor(P[:, 1] + scroll)) % 2) * .012 + .030
        m = length(P[:, :2]) < 14; C[m] = (g[:, None] * np.array([1, 1.05, 1.15], F))[m]; Z[m] = t[m]

    def one(p):
        M = crig.C_BR.T @ (world.get(p.on, np.eye(4)) if world else np.eye(4)) @ crig.C_BR; Mi = np.linalg.inv(M); Rm = M[:3, :3].astype(F)
        o = (O @ Mi[:3, :3].T + Mi[:3, 3]).astype(F); f = (Mi[:3, :3] @ fwd).astype(F); inv = 1 / np.where(np.abs(f) < 1e-6, 1e-6, f)
        t1, t2 = (p.lo - o) * inv, (p.hi - o) * inv; tn, tf = np.minimum(t1, t2).max(1), np.maximum(t1, t2).min(1); idx = np.nonzero(tf > tn)[0]
        t, tmax = tn[idx].copy(), tf[idx]; live = np.arange(len(idx)); hit = np.zeros(len(idx), bool)
        for _ in range(90):
            if not len(live): break
            d = p.field(o[idx[live]] + f * t[live, None]); hit[live[d < .004]] = True; t[live] += np.maximum(d, .003) * .8; live = live[(d >= .004) & (t[live] < tmax[live])]
        idx, t = idx[hit], t[hit]
        if not len(idx): return idx, t, np.zeros((0, 3), F)
        P = o[idx] + f * t[:, None]; N = unit(grad(p.field, P, .012)); col = p.shade(P, N, field=p.field) ** 2.2
        if p.role == "glow": return idx, t, (col * 1.5 + .05).astype(F)
        Nw = N @ Rm.T; L = 1.7 * np.clip(Nw @ key, 0, 1)[:, None] * np.array([1.05, .95, .8]) + 1.1 * np.clip(Nw @ rim, 0, 1)[:, None] * np.array([.55, .75, 1.1]) + np.array([.26, .28, .33])
        return idx, t, (col * L * exposure).astype(F)
    with ThreadPoolExecutor(3) as ex:
        for idx, t, col in ex.map(one, pieces):
            m = t < Z[idx]; Z[idx[m]] = t[m]; C[idx[m]] = col[m]
    return (np.clip(C, 0, 1) ** (1 / 2.2)).reshape(H, W, 3)
