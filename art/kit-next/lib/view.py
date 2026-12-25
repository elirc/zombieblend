"""Quick pictures without Blender: the look sheet, animation sheets, silhouettes (numpy + Pillow)."""
import json, time
from PIL import Image, ImageDraw
from creature import *
from geom import *
from motion import sample, view_axes, main_attack, hero_pose


def split_big(V, T, N, G, most, limit=60000):
    """Cut large flat triangles up so vertex colours can carry the paint.  Corner arrays in, corner arrays out."""
    P = V[T]
    for _ in range(4):
        e = np.max([np.linalg.norm(P[:, i] - P[:, (i + 1) % 3], axis=1) for i in range(3)], 0); b = e > most
        if not b.any() or len(P) > limit: break
        a, n = P[b], N[b]; m = [(a[:, i] + a[:, (i + 1) % 3]) / 2 for i in range(3)]; q = [(n[:, i] + n[:, (i + 1) % 3]) / 2 for i in range(3)]; t = lambda x, y: np.concatenate([np.stack([x[:, 0], y[0], y[2]], 1), np.stack([y[0], x[:, 1], y[1]], 1), np.stack([y[2], y[1], x[:, 2]], 1), np.stack([y[0], y[1], y[2]], 1)])
        P, N, G = np.concatenate([P[~b], t(a, m)]), np.concatenate([N[~b], t(n, q)]), np.concatenate([G[~b], np.tile(G[b], 4)])
    return P, unit(N), G


class Doll:
    """Painted quick meshes that can be posed and drawn from anywhere."""
    def __init__(self, cr, colour=True, only=None, fine=.10):
        self.rig, self.part = cr.rig, {}; fx = np.array([-1, 1, 1], F)
        for n, pc in cr.pieces.items():
            if n not in cr.rough or only and n not in only: continue
            V, T, G = cr.rough[n]; VV, TT, NN, CC, k = [], [], [], [], 0
            for i, g in enumerate(pc.groups):
                t = T[G == i]; u, w = np.unique(t, return_inverse=True); W, t = V[u], w.reshape(-1, 3)
                if g.mesh is not None or g.flat: P, N, _ = split_big(W, t, corner_normals(W, t, 1 if g.flat else g.crease), np.full(len(t), i), fine * cr.scale, 60000 if fine >= .1 else 200000); W, N, t = P.reshape(-1, 3).astype(F), N.reshape(-1, 3).astype(F), np.arange(P.shape[0] * 3).reshape(-1, 3)
                else: N = unit(grad(g.sdf, W, .02 * cr.scale)).astype(F)
                VV.append(W); TT.append(t + k); NN.append(N); CC.append(chunked2(lambda p, q: pc.shade(p, q, i, cr.style.look), W, N) if colour else np.full((len(W), 3), .5, F)); k += len(W)
            self.part[n] = [cr.on(n), np.concatenate(VV), np.concatenate(TT), np.concatenate(NN), np.concatenate(CC), pc.glow]
        for l, r in cr.mirror.items():
            if r in self.part and (not only or l in only): _, V, T, N, C, gl = self.part[r]; self.part[l] = [cr.left_on[l], V * fx, T[:, ::-1], N * fx, C, gl]

    def posed(self, pose=None, root=((0, 0, 0), (0, 0, 0)), at=(0, 0, 0)):
        W = self.rig.solve(pose or {}, root); V, T, N, C, L, k = [], [], [], [], [], 0
        for n, (on, v0, t, n0, c, gl) in self.part.items():
            M = C_BR.T @ W[on] @ C_BR; V.append(v0 @ M[:3, :3].T.astype(F) + (M[:3, 3] + np.asarray(at)).astype(F)); N.append(n0 @ M[:3, :3].T.astype(F)); T.append(t + k); C.append(c); L.append(np.full(len(v0), 1.0 if gl else 0.0, F)); k += len(v0)
        return tuple(np.concatenate(q) for q in (V, T, N, C, L))


class Model:
    """The exported GLB with its texture, posed by the clips in its JSON: what the game will get, drawn without Blender."""
    def __init__(self, folder):
        import check, io
        _, g, j = check.paths(folder); ms, _, png = check.read_glb(g); self.js = js = json.load(open(j, encoding="utf-8")); self.rig = Rig("x", 1, [dict(name=q["name"], parent=q["parent"], part=q["part"], pos=q["position"], limits=q["limitsDegrees"]) for q in js["joints"]]); im = Image.open(io.BytesIO(png)).convert("RGB"); self.tex = np.asarray(im, F) / 255
        self.part = {n: (js["meshes"][n]["ridesOn"], V.astype(F), T, N.astype(F), uv.astype(F), js["meshes"][n]["glow"]) for n, (V, T, N, uv) in ms.items()}
    posed = Doll.posed


def chunked2(f, P, N, n=150000): return np.concatenate([f(P[i:i + n], N[i:i + n]) for i in range(0, max(len(P), 1), n)])


def shoot(posed, yaw=-35, pitch=8, size=(420, 400), span=None, ctr=None, floor=True, flat=False, ss=2, light=.72, tex=None):
    """Orthographic picture as a float array.  span: studs across the height.  tex: the colours are texture coordinates into this image.  Whatever is more than .03 studs below the floor is drawn in red."""
    V, T, N, C, L = posed; r, u, d = view_axes(yaw, pitch); X, Y, Z = V @ r, V @ u, V @ d; w, h = size[0] * ss, size[1] * ss
    if span is None: span = max(np.ptp(Y), np.ptp(X) * h / w) * 1.12; ctr = r * (X.max() + X.min()) / 2 + u * (Y.max() + Y.min()) / 2
    ctr = np.asarray(ctr, float); s = h / span; xy = np.stack([(X - ctr @ r) * s + w / 2, h / 2 - (Y - ctr @ u) * s], 1); who, bc = zbuffer(xy, -Z, T, w, h); m = who >= 0
    if flat: out = np.full((h, w, 3), .62, F); out[m] = .02
    else:
        out = np.zeros((h, w, 3), F); yy, xx = np.mgrid[0:h, 0:w]; out[:] = np.array([.105, .118, .14], F) * (1.25 - .5 * (yy / h)[..., None])
        if floor:
            px = (xx + .5 - w / 2) / s + ctr @ r; py = (h / 2 - yy - .5) / s + ctr @ u
            if pitch > 1: t = (px * r[2] + py * u[2]) / d[2]; gx, gy = px * r[0] + py * u[0] - t * d[0], px * r[1] + py * u[1] - t * d[1]; q = ((np.floor(gx) + np.floor(gy)) % 2)[..., None]; k = F(np.clip((s / ss * d[2] - 3) / 5, 0, 1)); q1 = (np.floor(gy if abs(r[1]) > .8 else gx) % 2)[..., None] * F(max(abs(r[1]), abs(r[0])) > .8); out[:] = np.array([.16, .175, .20], F) + (q * k + q1 * (1 - k)) * F(.05)
        tt = T[who[m]]; b = bc[m][..., None]; n = unit((N[tt] * b).sum(1)); c = (C[tt] * b).sum(1); c = np.clip(c if tex is None else texel(tex, c), 0, 1); lit = (L[tt] * bc[m]).sum(1)[:, None]; key, rim_ = unit(-r * .75 + u * .75 + d * .75), unit(r * .9 + u * .55 - d * .7); e = .20 + .16 * n[:, 2:3] + 1.05 * np.clip(n @ key, 0, 1)[:, None] * np.array([1.0, .93, .82]) + .55 * np.clip(n @ rim_, 0, 1)[:, None] * np.array([.6, .8, 1.15])
        out[m] = np.clip((c ** 2.2 * np.where(lit > .5, 1.5, e * 1.25 * light)) ** (1 / 2.2), 0, 1)
        if floor: z = (V[tt][..., 2] * bc[m]).sum(1); i = np.nonzero(m); dn = z < -.03; out[i[0][dn], i[1][dn]] = out[i[0][dn], i[1][dn]] * F(.3) + np.array([.66, .02, .05], F)
    return out.reshape(h // ss, ss, w // ss, ss, 3).mean((1, 3))


def texel(tex, uv):
    """Texture colours at glTF coordinates, blended between the four nearest texels."""
    h, w = tex.shape[:2]; x, y = np.clip(uv[:, 0] * w - .5, 0, w - 1.001), np.clip(uv[:, 1] * h - .5, 0, h - 1.001); i, j = x.astype(int), y.astype(int); a, b = (x - i)[:, None], (y - j)[:, None]; return (tex[j, i] * (1 - a) + tex[j, i + 1] * a) * (1 - b) + (tex[j + 1, i] * (1 - a) + tex[j + 1, i + 1] * a) * b


def label(a, text):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); ImageDraw.Draw(im).text((8, 6), text, fill=(235, 235, 235) if a[:30, :200].mean() < .4 else (20, 20, 20)); return np.asarray(im) / 255


def sheet(tiles, cols, path):
    h, w = tiles[0].shape[:2]; tiles = tiles + [np.zeros((h, w, 3))] * (-len(tiles) % cols); a = np.concatenate([np.concatenate(tiles[i:i + cols], 1) for i in range(0, len(tiles), cols)]); os.makedirs(os.path.dirname(path) or ".", exist_ok=True); Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(path); return path


def look(cr, path, only=None, anims=None, d=None, pitch=None, yaw=None):
    """Sheet of the painted sculpt from eight sides, or of single meshes, close up.  yaw, pitch: an extra view."""
    d = d or Doll(cr, only=only, fine=.04 if only else .10); rest = d.posed(); z = (420, 400)
    own = [label(shoot(rest, -35 if yaw is None else yaw, 10 if pitch is None else pitch, z), "yaw %g pitch %g" % (-35 if yaw is None else yaw, 10 if pitch is None else pitch))] if yaw is not None or pitch is not None else []
    if only: return sheet(own + [label(shoot(rest, y, p, z), t) for t, y, p in (("front 3/4", -35, 10), ("front", 0, 4), ("right side", 90, 4), ("left side", -90, 4), ("back", 180, 4), ("back 3/4", 145, 14), ("top", 0.01, 80), ("below", -35, -40))], 4, path)
    c, t = hero_pose(cr.hero, anims); hero = d.posed(*sample(anims[c], t)); V = rest[0]; H = V[:, 2].max(); hd = [cr.rig.at(h["head"]) for h in cr.rig.heads] or [np.array([0, 0, H * .8])]; f = np.mean(hd, 0) + v(0, .3, .35) * cr.rig.size.get("head", .8); sp = (3.1 if cr.kind == "dog" else 4.2) * cr.rig.size.get("head", 1) * (1.5 if len(hd) > 1 else 1)
    return sheet([label(shoot(hero, cr.hero["yaw"], 8, z), "hero: %s %.1fs" % (c, t)), label(shoot(rest, 90, 3, z), "right side"), label(shoot(rest, -90, 3, z), "left side"), label(shoot(rest, 0, 3, z), "front"), label(shoot(rest, 145, 14, z), "back 3/4"), label(shoot(rest, 35, -38, z), "from below"), label(shoot(rest, -32, 6, z, sp, f), "head"), label(np.concatenate([shoot(rest, 90, 3, (210, 400), flat=True), shoot(rest, -35, 8, (210, 400), flat=True)], 1), "silhouette")] + own, 4, path)


def anim_sheet(cr, anims, path, names=None, n=8, yaw=90, d=None, pitch=9):
    """Every clip as a strip of poses over 1-stud tiles.  d: a Doll (quick meshes) or a Model (the GLB)."""
    d = d or Doll(cr); tex = getattr(d, "tex", None); size = (230, 210); rows = []
    for c in names or anims:
        A = anims[c]; ts = np.linspace(0, A["length"], n, endpoint=not A["loop"]) if "hitTime" not in A else np.unique(np.r_[np.linspace(0, A["windUpEnds"], n // 2), A["hitTime"], np.linspace(A["hitTime"], A["length"], n - n // 2)])[:n]; fr = [d.posed(*sample(A, t), at=(0, A.get("groundSpeed", 0) * t, 0)) for t in ts]; r, u, dd = view_axes(yaw, pitch); mv = [np.array([0, A.get("groundSpeed", 0) * t, 0]) for t in ts]; ex = lambda q: (min((f[0] @ q).min() - m @ q for f, m in zip(fr, mv)), max((f[0] @ q).max() - m @ q for f, m in zip(fr, mv))); (x0, x1), (y0, y1) = ex(r), ex(u); mid = r * (x0 + x1) / 2 + u * (y0 + y1) / 2; span = max(y1 - y0, (x1 - x0) * size[1] / size[0]) * 1.08
        rows += [label(shoot(f, yaw, pitch, size, span, mid + m, ss=2, tex=tex), "%s %.2f" % (c, t)) for f, t, m in zip(fr, ts, mv)] + [np.zeros((size[1], size[0], 3))] * (n - len(ts))
    return sheet(rows, n, path)
