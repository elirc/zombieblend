"""Checks on the exported files (no Blender, no sculpt code): reads the GLB from its bytes and plays the JSON keyframes on it."""
import hashlib, json, struct, zlib
from kit import *
from motion import sample, blows
import geom, mesh as mesh_

DT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path):
    """-> {mesh name: (V, T, N, uv)} in Blender axes, the glTF header, the texture as PNG bytes"""
    b = open(path, "rb").read(); magic, _, ln = struct.unpack("<4sII", b[:12]); assert magic == b"glTF" and ln == len(b), "not a complete GLB"; n = struct.unpack("<I", b[12:16])[0]; js = json.loads(b[20:20 + n]); o = 20 + n; bn = b[o + 8:o + 8 + struct.unpack("<I", b[o:o + 4])[0]]

    def acc(i):
        a = js["accessors"][i]; q = js["bufferViews"][a["bufferView"]]; t = DT[a["componentType"]]; c = NC[a["type"]]; st = q.get("byteStride", 0); off = q.get("byteOffset", 0) + a.get("byteOffset", 0); w = np.dtype(t).itemsize * c
        return np.frombuffer(bn, t, a["count"] * c, off).reshape(-1, c) if st in (0, w) else np.stack([np.frombuffer(bn, t, c, off + k * st) for k in range(a["count"])])

    def node(q):
        if "matrix" in q: return np.array(q["matrix"], float).reshape(4, 4).T
        x, y, z, w = q.get("rotation", [0, 0, 0, 1]); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]); return mat(R * np.array(q.get("scale", [1, 1, 1])), q.get("translation", [0, 0, 0]))
    out = {}; N = js["nodes"]; root = node(N[js["scenes"][js.get("scene", 0)]["nodes"][0]])
    for q in N:
        if "mesh" not in q: continue
        M = root @ node(q); p = js["meshes"][q["mesh"]]["primitives"][0]; a = p["attributes"]; V = acc(a["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]; out[q["name"]] = (r2b(V), acc(p["indices"]).reshape(-1, 3).astype(int), r2b(acc(a["NORMAL"]).astype(float)), acc(a["TEXCOORD_0"]))
    png = b""
    if js.get("images") and "bufferView" in js["images"][0]: q = js["bufferViews"][js["images"][0]["bufferView"]]; png = bn[q.get("byteOffset", 0):][:q["byteLength"]]
    return out, js, png


def paths(folder): n = os.path.basename(os.path.normpath(folder)); return n, os.path.join(folder, "glb", n + ".glb"), os.path.join(folder, "glb", n + ".json")


# ---------------------------------------------------------------- which model and clips a picture shows
SHOWN = ("hero", "side", "silhouette", "motion", "clips", "front", "back", "left")


def ids(folder):
    """Short fingerprints of the exported model and of its clips."""
    _, g, j = paths(folder); js = json.load(open(j, encoding="utf-8")); h = lambda b: hashlib.sha1(b).hexdigest()[:10]; return dict(model=h(open(g, "rb").read()), clips=h(json.dumps([js["animations"], js.get("preview")], sort_keys=True).encode()))


def stamp(folder, names):
    """Writes the fingerprints into the pictures, so that an old picture can be told from a new one."""
    tag = json.dumps(ids(folder)).encode()
    for n in names:
        p = os.path.join(folder, "previews", n + ".png")
        if not os.path.isfile(p): continue
        b = open(p, "rb").read(); o = 8; out = b[:8]
        while o < len(b):                                                                # PNG chunks: length, type, data, checksum
            ln, ty = struct.unpack(">I4s", b[o:o + 8]); c = b[o:o + 12 + ln]; o += 12 + ln
            if ty == b"tEXt" and c[8:].startswith(b"mmkit\0"): continue
            if ty == b"IEND": d = b"tEXt" + b"mmkit\0" + tag; out += struct.pack(">I", len(d) - 4) + d + struct.pack(">I", zlib.crc32(d))
            out += c
        open(p, "wb").write(out)


def shown(path):
    """The fingerprints in a picture, or None."""
    b = open(path, "rb").read(); i = b.find(b"tEXtmmkit\0")
    try: return json.loads(b[i + 10:i + 4 + struct.unpack(">I", b[i - 4:i])[0]]) if i > 0 else None
    except ValueError: return None


def stale(folder):
    """-> pictures that are missing, pictures of an older model or older clips, pictures without a fingerprint that are older than the files"""
    _, g, j = paths(folder); now = ids(folder); miss, old, unsure = [], [], []
    for n in SHOWN:
        p = os.path.join(folder, "previews", n + ".png")
        if not os.path.isfile(p): miss += [n] if n in SHOWN[:4] else []; continue
        q = shown(p)
        if q is None: unsure += [n] if os.path.getmtime(p) < os.path.getmtime(g) - 2 else []
        elif q["model"] != now["model"] or n in ("hero", "silhouette", "motion", "clips") and q["clips"] != now["clips"]: old.append(n)
    return miss, old, unsure


def check_hits(anims):
    """The rules for attacks: every blow needs a time, a point and a radius."""
    bad = []
    for c, a in anims.items():
        for w, o in blows(a):
            n = "%s%s" % (c, " " + w if w else ""); t = o.get("hitTime", o.get("time"))
            if t is None or not 0 < t <= a["length"]: bad.append("clip %s: hitTime is missing or outside the clip" % n)
            if len(o.get("hitPoint") or ()) != 3: bad.append("clip %s has no hitPoint (x, y, z)" % n)
            elif not np.abs(o["hitPoint"]).max() > 0: bad.append("clip %s: hitPoint is (0, 0, 0), the floor below the creature's middle: mark_hit did not find the part that strikes" % n)
            if not o.get("hitRadius", 0) > 0: bad.append("clip %s has no hitRadius (studs round hitPoint in which a player is hurt; hitReach is not a radius)" % n)
            elif o["hitRadius"] > 12: bad.append("clip %s: hitRadius %.1f is larger than any creature" % (n, o["hitRadius"]))
            if w and "hitTime" not in o: bad.append("clip %s: call its time hitTime, as in the first blow" % n)
    return bad


def eyes(ms, on, heads):
    """Glow_...Eye... meshes on a head must be seen from in front, and more from there than from behind.  Looks at everything on that head from ten sides, so it does not matter how long the muzzle is or how deep the eyes sit.  Eyes named ...Back... may look back.  -> problems"""
    ey = [n for n in ms if "Eye" in n and n.startswith("Glow_") and "Back" not in n and on.get(n) in heads]; bad = []
    if not ey: return bad
    from motion import view_axes
    see = {n: [0.0, 0.0] for n in ey}
    for n in ey:
        names = [m for m in ms if on.get(m) == on[n]]; V = np.concatenate([ms[m][0] for m in names]).astype(F); off = np.cumsum([0] + [len(ms[m][0]) for m in names]); T = np.concatenate([np.asarray(ms[m][1]) + o for m, o in zip(names, off)]); who = np.repeat(np.arange(len(names)), [len(ms[m][1]) for m in names])
        c = (ms[n][0].max(0) + ms[n][0].min(0)) / 2; e = float(np.ptp(ms[n][0], axis=0).max()) * 1.3 + 1e-3; res = 150
        for back in (0, 1):
            for yaw in (0, 25, -25, 50, -50):
                r, u, d = view_axes(yaw + 180 * back, 5); xy = np.stack([((V - c) @ r / e + .5) * res, (.5 - (V - c) @ u / e) * res], 1); q, _ = geom.zbuffer(xy, -(V @ d), T, res, res); see[n][back] += float((who[q[q >= 0]] == names.index(n)).sum()) * (e / res) ** 2 / 5
        size = float(np.linalg.norm(np.cross(*(ms[n][0][ms[n][1]][:, i] - ms[n][0][ms[n][1]][:, 0] for i in (1, 2))), axis=1).sum()) / 2; f, b = see[n]
        if f < .02 * size: bad.append("%s cannot be seen from the front: only %.3f square studs show" % (n, f))
        elif f < 1.15 * b: bad.append("%s do not face +Y: %.3f square studs of them show from the front and %.3f from behind" % (n, f, b))
    return bad


def floating(ms, on, k):
    """Closed pieces that touch nothing else on the same part.  They move along with it, but they hang in the air.  -> notes"""
    try:
        from scipy.spatial import cKDTree
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
    except ImportError: return []
    out = []; step = .07 * max(k, .5); hold = {}; [hold.setdefault(on.get(n, n), []).append(n) for n in ms]
    for p, ns in hold.items():
        P, L, at = [], [], []
        for n in ns:
            V, T = np.asarray(ms[n][0], float), np.asarray(ms[n][1]); w = np.unique(np.round(V, 4), axis=0, return_inverse=True)[1].ravel()[T]; lab = mesh_.pieces(w, int(w.max()) + 1)
            for q in np.unique(lab):
                t = V[T[lab == q]]; ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; m = np.minimum(np.ceil(ar / step ** 2 * 1.5).astype(int), 400) + 1; i = np.repeat(np.arange(len(t)), m); r = np.random.default_rng(1).random((len(i), 2)); r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r); s = t[i, 0] + (t[i, 1] - t[i, 0]) * r[:, :1] + (t[i, 2] - t[i, 0]) * r[:, 1:]; s = np.concatenate([s, t.reshape(-1, 3)]); P.append(s if len(s) < 3000 else s[np.unique(np.round(s / (.4 * step)).astype(np.int64), axis=0, return_index=True)[1]]); L.append((n, len(t), float(np.abs(np.einsum("ij,ij->", t[:, 0], np.cross(t[:, 1], t[:, 2]))) / 6)))
        if len(P) < 2: continue
        tree = cKDTree(np.concatenate(P)); own = np.repeat(np.arange(len(P)), [len(q) for q in P]); a, b = own[tree.query_pairs(step * 1.3, output_type="ndarray")].T; m = a != b
        g = connected_components(coo_matrix((np.ones(int(m.sum())), (a[m], b[m])), shape=(len(P), len(P))), directed=False)[1]; main = g[int(np.argmax([q[2] for q in L]))]; size = max(np.ptp(np.concatenate(P), axis=0).max(), 1e-6)
        for q in np.unique(g):
            if q == main: continue
            i = np.nonzero(g == q)[0]; Q = np.concatenate([P[a] for a in i]); rest = np.concatenate([P[a] for a in np.nonzero(g == main)[0]])
            if len(rest) and mesh_deep(ms, ns, Q, L, g == main): continue
            d = float(cKDTree(rest).query(Q)[0].min()); out.append((d, "%s: %d loose piece%s (%d triangles) at (%.2f, %.2f, %.2f), %.2f studs from anything else on %s" % (L[i[0]][0], len(i), "" if len(i) == 1 else "s", sum(L[a][1] for a in i), *Q.mean(0), d, p)))
    return [s for _, s in sorted(out, reverse=True)[:6]]


def mesh_deep(ms, ns, Q, L, main):
    """Is the piece inside another mesh of the same part (a glow behind a grille, an eye in a closed skull)?"""
    for n in {q[0] for q, m in zip(L, main) if m}:
        V, T = ms[n][0], np.asarray(ms[n][1]); lo, hi = V.min(0), V.max(0)
        if (Q.mean(0) < lo).any() or (Q.mean(0) > hi).any(): continue
        vox = max(float((hi - lo).max()) / 40, .03); g = mesh_.inside_grid(np.asarray(V, F), T, lo - vox, vox, tuple(np.ceil((hi - lo) / vox).astype(int) + 3)); i = np.round((Q - lo + vox) / vox).astype(int); ok = ((i >= 0) & (i < g.shape)).all(1)
        if ok.any() and g[tuple(i[ok].T)].mean() > .3: return True
    return False


def verify(folder):
    """Names, sizes, feet, facing, triangles, watertight, naming, texture patches, hit data, previews, JSON match.  -> list of problems"""
    name, g, j = paths(folder); ms, js, png = read_glb(g); sj = json.load(open(j, encoding="utf-8")); bad = list(q for q in sj.get("problems", []) if not q.startswith("note")); N = js["nodes"]; roots = js["scenes"][js.get("scene", 0)]["nodes"]; meshn = {i for i, q in enumerate(N) if "mesh" in q}; dog = sj["kind"] == "dog"; budget = (6000 if sj["sizeClass"] == "XL" else 4500) if dog else 15000; tex = 512 if dog and sj["sizeClass"] in ("S", "M") else 1024; notes = []
    if len(roots) != 1 or N[roots[0]].get("name") != name or set(N[roots[0]].get("children", [])) != meshn: bad.append("the GLB is not one empty called %s with every mesh directly below it" % name)
    if any(len(m["primitives"]) != 1 for m in js["meshes"]): bad.append("a mesh has more than one material")
    if sorted(ms) != sorted(sj["meshes"]): bad.append("mesh names differ from the JSON: %s" % sorted(set(ms) ^ set(sj["meshes"])))
    bad += ["contains " + k for k in ("cameras", "skins", "animations") if js.get(k)]
    if len(js.get("materials", [])) != 1 or len(js.get("images", [])) != 1: bad.append("needs exactly one material and one texture")
    size = struct.unpack(">II", png[16:24]) if png[:4] == b"\x89PNG" else (0, 0)
    if not 0 < max(size) <= tex: bad.append("texture %dx%d, limit %d" % (*size, tex))
    elif max(size) < tex: (notes if sj.get("kit", {}).get("version") in (None, "wave 1", "wave 2") else bad).append("texture %dx%d: %s are allowed %d, and look soft without it" % (*size, "bosses" if not dog else "dogs of class " + sj["sizeClass"], tex))
    clash, between = geom.texture_faults(ms, max(size) or tex); px, full = geom.sharpness(ms, max(size) or tex); nc = sum(clash.values()) + between
    if nc > 40: bad.append("texture: %d pixels belong to two surfaces at once, which shows as dark or light specks: %s%s" % (nc, ", ".join("%s %d" % q for q in sorted(clash.items(), key=lambda q: -q[1])[:4]), ", %d between two meshes" % between if between else ""))
    tot = 0; lo = np.full(3, 9e9); hi = -lo
    for n, (V, T, Nn, uv) in ms.items():
        if uv.min() < -1e-4 or uv.max() > 1.0001: bad.append(n + ": texture coordinates leave 0..1")
        _, w = np.unique(np.round(V, 5), axis=0, return_inverse=True); W = w.ravel()[T]; e = np.sort(np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]), 1); c = np.unique(e, axis=0, return_counts=True)[1]
        if (c != 2).any(): bad.append("%s: %d edges without exactly two faces" % (n, (c != 2).sum()))
        cr = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); ag = float(((cr * Nn[T].mean(1)).sum(1) > 0).mean()); lab = geom.labels(W, W.max() + 1)[W[:, 0]]; vol = np.bincount(lab, np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])))[np.unique(lab)]
        if ag < .96: bad.append("%s: shading normals agree with only %.0f%% of the faces" % (n, ag * 100))
        if vol.min() <= 0: bad.append("%s: %d pieces are inside out" % (n, (vol <= 0).sum()))
        a, b = V.min(0), V.max(0); lo, hi = np.minimum(lo, a), np.maximum(hi, b); tot += len(T); q = sj["meshes"].get(n)
        if len(T) > 3000: bad.append("%s: %d triangles, limit 3000" % (n, len(T)))
        if q and (q["triangles"] != len(T) or np.abs(np.array(q["min"]) - a).max() > 2e-3 or np.abs(np.array(q["max"]) - b).max() > 2e-3): bad.append(n + " does not match the JSON")
        if q and q["ridesOn"] not in [k["part"] for k in sj["joints"]]: bad.append(n + " rides on a part without a joint")
        if n.startswith("Left") and (a + b)[0] > .1 or n.startswith("Right") and (a + b)[0] < -.1: bad.append(n + " is on the wrong side")
        if q and q["breakable"] != n.startswith("Armor_") or n.startswith("Weak_") and not q["weakSpot"]: bad.append(n + ": prefix and role disagree")
    S = hi - lo
    if tot > budget or tot != sj["totalTriangles"]: bad.append("%d triangles (budget %d, JSON says %d)" % (tot, budget, sj["totalTriangles"]))
    if abs(lo[2]) > .02: bad.append("feet at z %.3f" % lo[2])
    if dog and sj["sizeClass"] != "XL" and (S[0] > 3.5 or hi[2] > 6.5): bad.append("%.2f x %.2f does not fit 3.5 x 6.5" % (S[0], hi[2]))
    if not dog and (S[0] > 9 or not 9 <= hi[2] <= 14): bad.append("%.2f wide, %.2f tall: bosses are at most 9 wide and 9 to 14 tall" % (S[0], hi[2]))
    if dog and sj["shoulderHeight"] is not None and not CLASS[sj["sizeClass"]][0] - .1 <= sj["shoulderHeight"] <= CLASS[sj["sizeClass"]][1] + .1: bad.append("shoulder height %.2f is outside class %s (%g to %g)" % (sj["shoulderHeight"], sj["sizeClass"], *CLASS[sj["sizeClass"]]))
    hd = [h for h in sj["heads"] if h in ms]; body = next((b for b in ("Chest", "UpperTorso", "Body", "Skirt") if b in ms), None)
    if dog and hd and body and not np.mean([ms[h][0][:, 1].mean() for h in hd]) > ms[body][0][:, 1].mean() + .2: bad.append("the head is not in front (+Y) of the body")
    bad += eyes({n: q[:2] for n, q in ms.items()}, {n: sj["meshes"][n]["ridesOn"] for n in ms if n in sj["meshes"]}, sj["heads"]); notes += floating({n: q[:2] for n, q in ms.items()}, {n: sj["meshes"][n]["ridesOn"] for n in ms if n in sj["meshes"]}, S[2] / 11 if not dog else (sj["shoulderHeight"] or 4) / 4.3)
    if not dog and not sj["weakSpots"]: bad.append("no weak spot")
    if not sj["orientationCheck"]: bad.append("no orientation feature")
    need = ("walk", "bite", "howl", "death") if dog else ("walk", "stagger", "death"); A = sj["animations"]; bad += ["clip %s is missing" % c for c in need if c not in A]
    bad += check_hits(A)
    if dog and "bite" in A and "hitTime" not in A["bite"]: bad.append("clip bite has no hitTime")
    if not dog and "stagger" in A and "weakSpotOpen" not in A["stagger"]: bad.append("clip stagger has no weakSpotOpen times")
    if not dog and sum("hitTime" in a for a in A.values()) < 2: bad.append("bosses need two attacks (clips with a hitTime)")
    for c, a in A.items():
        if any(len(k) != len(a["times"]) for k in list(a["joints"].values()) + [a["root"]["position"], a["root"]["rotation"]]) or set(a["joints"]) != {q["name"] for q in sj["joints"]} or a["times"][0] != 0 or abs(a["times"][-1] - a["length"]) > 1e-3 or np.any(np.diff(a["times"]) <= 0): bad.append("clip %s has uneven or missing keys" % c)
    bad = list(dict.fromkeys(bad)); print("VERIFY %s: %d meshes, %d/%d tris, texture %d, %.2f wide %.2f long %.2f tall, lowest %.3f, shoulder %s (%s), %d KB" % (name, len(ms), tot, budget, size[0], S[0], S[1], hi[2], lo[2], sj["shoulderHeight"], sj["sizeClass"], os.path.getsize(g) // 1024)); print("   weak: %s | armour: %s | glow: %s" % (*(", ".join(n for n, q in sj["meshes"].items() if q[k]) or "none" for k in ("weakSpot", "breakable", "glow")),)); print("   texture: %.0f pixels per stud%s, %.0f%% of it in use, %d fought over by two surfaces" % (px, " (soft: under 24)" if px < 24 else "", full * 100, nc)); [print("   PROBLEM", b) for b in bad]; [print("   NOTE", b) for b in notes]; miss, old, unsure = stale(folder); L = lambda q: ", ".join(n + ".png" for n in q)
    if miss: print("   PREVIEWS MISSING:", L(miss))
    if old: print("   PREVIEWS OUT OF DATE (they show an older model or older clips):", L(old))
    if unsure: print("   PREVIEWS OLDER THAN THE GLB (no fingerprint, so this may only be the order they were saved in):", L(unsure))
    print("VERIFY", ("FAIL" if bad else "PASS") + (", but run render: %d previews are missing or out of date" % len(miss + old) if miss or old else "")); return bad


# ---------------------------------------------------------------- motion
class Solid:
    """Inside test and depth for a closed mesh, on a voxel grid."""
    def __init__(self, V, T, vox):
        self.lo = V.min(0) - vox * 2; self.vox = vox; self.n = np.ceil((V.max(0) + vox * 2 - self.lo) / vox).astype(int) + 1; ins = mesh_.inside_grid(V, T, self.lo, vox, tuple(self.n))
        try: from scipy.ndimage import distance_transform_edt as edt; self.d = edt(ins).astype(F) * vox
        except ImportError: self.d = ins * F(vox)

    def depth(self, P):
        i = np.round((P - self.lo) / self.vox).astype(int); ok = ((i >= 0) & (i < self.n)).all(1); out = np.zeros(len(P)); q = i[ok]; out[ok] = self.d[q[:, 0], q[:, 1], q[:, 2]]; return out


def motion_check(ms, js, quick=False):
    """Plays every clip.  ms: {mesh: (V, T, ...)} in Blender axes.  js: the sidecar.  -> list of problems
    Everything that was measured but not judged, or not measured at all, is listed under NOT JUDGED before the verdict."""
    dog = js["kind"] == "dog"; rig = Rig("x", 1, [dict(name=q["name"], parent=q["parent"], part=q["part"], pos=q["position"], limits=q["limitsDegrees"], r=q.get("overlapRadius", .2), open=q.get("open")) for q in js["joints"]]); on = {n: m["ridesOn"] for n, m in js["meshes"].items()}; k = js["shoulderHeight"] / 4.3 if dog else js["overallSizeRoblox"][1] / 11; vox = .055 * max(k, .6) if dog else .10 * k
    ms = {n: (b2r(q[0]).astype(float), np.asarray(q[1])) for n, q in ms.items()}; solid = {n: Solid(V, T, vox) for n, (V, T) in ms.items()}; par = {q["part"]: (rig.j[q["parent"]]["part"] if q["parent"] else None) for q in rig.j.values()}; bad = []; ov = []; skipped = []; feet = [f for f in js["feet"] if f in ms]; also = [f for f in js.get("alsoStands", []) if f in ms and f not in feet]; hold = {}; [hold.setdefault(on[n], []).append(n) for n in ms]; print("MOTION", js["asset"]); four = "Chest" in ms and "Hips" in ms; deepest = .42 * k if dog else max(.8 * k, .42 * float(ms["Chest"][0][:, 1].max()) / 4.3 if four else 0)
    for q in rig.j.values():                                                             # a ball round every joint inside both neighbours: no rotation can open a gap
        if not q["parent"] or q["open"]: continue
        hinge = max(abs(x) for ax in "yz" for x in q["limits"][ax]) <= 8; p = np.array(q["pos"]) + np.outer(np.linspace(-.15, .15, 9) * k * 4 if hinge else [0], [1, 0, 0]); dep = lambda b: np.max([solid[n].depth(p) for n in hold.get(b, []) if not n.startswith("Armor_")] or [np.zeros(len(p))], 0); m = np.minimum(dep(q["part"]), dep(par[q["part"]])); r = float(m.max()); ov.append((r, q["name"]))
        if r < min(.30 * q["r"], .12 * k): bad.append("joint %s can open a gap: only %.2f studs are shared by %s and %s (wanted %.2f)" % (q["name"], r, q["part"], par[q["part"]], min(.30 * q["r"], .12 * k)))
    free = [q["name"] for q in rig.j.values() if q["parent"] and q["open"]]
    if free: skipped.append("gaps at joints marked open=True: " + ", ".join(free))
    print("   thinnest joints: " + ", ".join("%s %.2f" % (n, r) for r, n in sorted(ov)[:4])); bad += rig.check_limits(js["animations"]); touch = {tuple(p) for p in js.get("mayTouch", [])}; touch |= {(b, a) for a, b in touch}; soft = {q["part"] for q in js["joints"] if q.get("swings")}
    if touch: skipped.append("clipping between parts allowed with cr.touch: " + ", ".join("%s and %s" % p for p in sorted({tuple(sorted(p)) for p in touch})[:8]) + (" ..." if len(touch) > 16 else ""))

    def rel(a, b):
        up = lambda x: [x, par.get(x), par.get(par.get(x))]; return a == b or a in up(b) or b in up(a) or par.get(a) == par.get(b) or (a, b) in touch
    sub = {n: np.unique(np.round(V, 2 if len(V) > 1500 else 3), axis=0) for n, (V, _) in ms.items()}; bones = sorted(set(on.values())); hz = 20 if quick else 40; rest = {}; loose = {}; heavy_death = []
    ctr = {b: (lambda P: ((P.min(0) + P.max(0)) / 2, float(np.linalg.norm(P - (P.min(0) + P.max(0)) / 2, axis=1).max())))(np.concatenate([sub[n] for n in hold[b]])) for b in bones}
    for an, A in js["animations"].items():
        sp = A.get("groundSpeed", 0) if not A.get("glides") else 0; ts = np.linspace(0, A["length"], int(A["length"] * hz) + 1); low = (9, None, 0); sole = feet + (also if an == "walk" else []); drift = {f: 0.0 for f in sole}; after = dict(drift); trail = {f: [np.zeros(2)] for f in sole}; prev = {}; deep = {}; tall = 0; wide = 0; dead = an == "death"; gives = legs_give_way(A, rig) if dead else None
        for i, t in enumerate(ts):
            W = rig.solve(*sample(A, t if not A["loop"] else min(t, A["length"] - 1e-6))); ylow = {}
            for n in ms:
                y = sub[n] @ W[on[n]][1, :3] + W[on[n]][1, 3]; ylow[n] = y.min(); tall = max(tall, y.max()); x = sub[n] @ W[on[n]][0, :3] + W[on[n]][0, 3]; wide = max(wide, x.max(), -x.min())
                if ylow[n] < low[0]: low = (float(ylow[n]), n, float(t))
            fallen = dead and gives is not None and t > gives
            for f in sole:                                                              # the sole points that stay down between two samples must not travel over the ground.  Counted is how far the foot gets from where it was, so a tremble on the spot is no slide
                p = sub[f] @ W[on[f]][:3, :3].T + W[on[f]][:3, 3]; p[:, 2] -= sp * t; down = p[:, 1] < .045 * k + .01
                if f in prev:
                    both = down & prev[f][1] & (np.abs(p[:, 1] - prev[f][0][:, 1]) < .15 / hz)
                    if both.any(): m = (p - prev[f][0])[both][:, [0, 2]]; trail[f].append(trail[f][-1] + m[np.linalg.norm(m, axis=1).argmin()])
                    elif not fallen: trail[f] = [np.zeros(2)]
                    if fallen and not was: trail[f] = trail[f][-2:]                      # from here on the feet may slide
                    far = float(np.linalg.norm(np.array(trail[f]) - trail[f][-1], axis=1).max())
                    if fallen: after[f] = max(after[f], far)
                    else: drift[f] = max(drift[f], far)
                prev[f] = (p, down)
            was = fallen
            if i % (hz // 10) == 0:
                for a in bones:
                    ca = W[a][:3, :3] @ ctr[a][0] + W[a][:3, 3]
                    for b in bones:
                        if rel(a, b) or np.linalg.norm(ca - W[b][:3, :3] @ ctr[b][0] - W[b][:3, 3]) > ctr[a][1] + ctr[b][1]: continue
                        M = np.linalg.inv(W[b]) @ W[a]
                        for n in hold[a]:
                            q = sub[n] @ M[:3, :3].T + M[:3, 3]
                            for m2 in hold[b]:
                                if (q.max(0) < solid[m2].lo).any() or (q.min(0) > solid[m2].lo + solid[m2].n * vox).any(): continue
                                if (n, m2) not in rest: rest[(n, m2)] = solid[m2].depth(sub[n])
                                x = float((solid[m2].depth(q) - rest[(n, m2)]).max())
                                if x > deep.get((n, m2), (0,))[0]: deep[(n, m2)] = (x, float(t))
        if an == "walk" and also: print("            it also stands on " + ", ".join("%s, which slides %.3f" % (f, drift[f]) for f in also))
        worst = max(drift.values(), default=0); slid = max(after.values(), default=0); d = sorted(((x, n, t) for n, (x, t) in deep.items() if x > .12 * k), reverse=True); print("   %-8s %.2f s  foot drift %.3f%s  lowest %.2f (%s)  tallest %.1f, %.1f wide%s" % (an, A["length"], worst, " (+ %.2f while falling)" % slid if dead else "", low[0], low[1], tall, 2 * wide, "  speed %.2f" % sp if sp else "")); sink = -.35 * k if dead else -min(.12 * max(k, .8), .15)
        if d: print("            cuts: " + ", ".join("%s into %s %.2f at %.1f s" % (*n, x, t) for x, n, t in d[:4]) + (", and %d smaller" % (len(d) - 4) if len(d) > 4 else ""))
        if low[0] < sink: bad.append("%s: %s goes %.2f under the ground at %.2f s" % (an, low[1], -low[0], low[2]))
        off = {f: x for f, x in drift.items() if x > (.35 if f in also and par.get(f) is None else .10)}      # the trunk may rock a little on what it sits on
        if off: bad.append("%s: %s slides %.2f studs while planted%s" % (an, max(off, key=off.get), max(off.values()), "" if not dead else ", before the legs give way at %.1f s" % gives if gives is not None else " (no moment was found at which the legs give way)"))
        if slid > 1.0: bad.append("%s: %s slides %.2f studs while the body falls, limit 1" % (an, max(after, key=after.get), slid))
        blow = [t for _, o in blows(A) for t in o.get("hitWindow", [])]; gate = dog and js["sizeClass"] != "XL"
        if gate and an == "walk" and tall > 6.6: bad.append("walk: %.1f studs tall while it walks; size %s must stay under 6.5 to fit a 7 x 7 opening" % (tall, js["sizeClass"]))
        elif gate and blow and tall > 7: bad.append("%s: %.1f studs tall; an attack of size %s must fit under a 7 stud opening" % (an, tall, js["sizeClass"]))
        elif gate and tall > 7: skipped.append("%s is %.1f studs tall, higher than the 7 stud openings: the game should only play it in the open" % (an, tall))
        if an == "walk" and gate and 2 * wide > 7: bad.append("walk: it swings %.1f studs wide, the openings are 7" % (2 * wide))
        if an == "walk" and not dog and 2 * wide > 12: skipped.append("walk: it swings %.1f studs wide and the gates are 12: carry the arms closer, clips=dict(walk=dict(tuck=8)), or take a narrower stance" % (2 * wide))
        if not dog and an == "walk" and tall > 14.5: skipped.append("walk: %.1f studs tall while it walks, the size limit is 14" % tall)
        for w, o in blows(A):                                                            # does the part that strikes get to where players are hurt?
            t = o.get("hitTime", o.get("time")); P = [n for n in ms if n in o.get("hitParts", ()) or on[n] in o.get("hitParts", ())]
            if t is None or not P or len(o.get("hitPoint") or ()) != 3: continue
            W = rig.solve(*sample(A, t)); near = min(float(np.hypot(*((sub[n] @ W[on[n]][:3, :3].T + W[on[n]][:3, 3])[:, [0, 2]] - np.array(o["hitPoint"])[[0, 2]]).T).min()) for n in P)
            if near > o.get("hitRadius", 0): bad.append("%s%s: at hitTime %s is %.1f studs from hitPoint, outside hitRadius %.2f" % (an, " " + w if w else "", P[0], near, o.get("hitRadius", 0)))
        if dead: bad += end_pose(A, rig, ms, on, feet, k, an, js, solid)
        for x, n, t in d:
            if x <= deepest: continue
            if on[n[0]] in soft or on[n[1]] in soft: loose[n] = max(loose.get(n, (0, "")), (x, an))
            elif dead: heavy_death.append((x, n))
        heavy = [(x, n, t) for x, n, t in d if x > deepest and not (on[n[0]] in soft or on[n[1]] in soft)]
        if heavy and not dead: x, n, t = heavy[0]; bad.append("%s: %s goes %.2f into %s at %.1f s (change the pose, or allow it: cr.touch(\"%s\", \"%s\"))" % (an, n[0], x, n[1], t, on[n[0]], on[n[1]]))
        for w in js.get("wheels", []):
            if A.get("groundSpeed") and abs(A["joints"][w["joint"]][-1][0] / 360 * -2 * np.pi * w["radius"] - A["groundSpeed"] * A["length"]) > .1: bad.append("%s: %s does not roll at the ground speed" % (an, w["part"]))
    top = lambda q: ", ".join("%s into %s %.2f" % (*n, x) for x, n in sorted(q, reverse=True)[:3])
    if loose: skipped.append("deep clipping of swinging parts: " + ", ".join("%s into %s %.2f in %s" % (*n, x, c) for n, (x, c) in sorted(loose.items(), key=lambda q: -q[1][0])[:4]))
    if heavy_death: skipped.append("deep clipping in the death clip: " + top(heavy_death))
    skipped.append("cuts shallower than %.2f studs (listed above as cuts)" % deepest)
    if not feet and not also and not js.get("wheels"): skipped.append("foot slide: it has no feet")
    if "death" not in js["animations"]: skipped.append("death: there is no such clip")
    if quick: skipped.append("this was the quick mesh, not the exported model: clipping reads a little deeper here than on the GLB")
    [print("   PROBLEM", b) for b in bad]; [print("   NOT JUDGED", b) for b in skipped]; print("MOTION", "FAIL" if bad else "PASS, apart from what is listed as NOT JUDGED (%d)" % len(skipped)); return bad


def legs_give_way(A, rig):
    """Seconds into the death clip: `legsGiveWay` as written by the kit, else when the hips have come down by a tenth.  None: they never do."""
    if "legsGiveWay" in A: return float(A["legsGiveWay"])
    r = rig.j[rig.order[0]]; ts = np.linspace(0, A["length"], 90); y = np.array([float((rig.solve(*sample(A, t))[r["part"]] @ np.append(r["pos"], 1))[1]) for t in ts]); i = np.nonzero(y < y[0] - .10 * r["pos"][1])[0]
    return float(ts[max(i[0] - 1, 0)]) if len(i) else None


def end_pose(A, rig, ms, on, feet, k, an="death", js=None, solid=None):
    """The last pose must be a body lying on the floor: the root, every other heavy part of the body (a dog on a cart, a rider), and the heads.  -> problems"""
    bad = []; W1, W0 = rig.solve(*sample(dict(A, loop=False), A["length"])), rig.solve({}); y = lambda W, n: ms[n][0] @ W[on[n]][1, :3] + W[on[n]][1, 3]; lows = {n: float(y(W1, n).min()) for n in ms}; n = min(lows, key=lows.get); root = rig.order[0]; trunk = [p for p in [rig.j[root]["part"]] + [rig.j[q]["part"] for q in rig.order if rig.j[q]["parent"] == root and (rig.j[q]["part"] == "Hips" or q.endswith("Waist"))] if p in ms]
    if lows[n] < -.15: bad.append("%s ends with %s %.2f studs under the floor, limit .15" % (an, n, -lows[n]))
    if lows[n] > .10: bad.append("%s ends hovering: nothing is closer to the floor than %.2f studs (%s)" % (an, lows[n], n))
    if not trunk: return bad
    js = js or {}; up_ = {q["part"]: rig.j[q["parent"]]["part"] if q["parent"] else None for q in rig.j.values()}; chain = lambda p: [p] + (chain(up_[p]) if up_.get(p) else []); heads = [h for h in js.get("heads", []) if h in ms]; swing = {q["part"] for q in js.get("joints", []) if q.get("swings")}; limb = {p for f in feet for p in chain(f)[:3]} | {w["part"] for w in js.get("wheels", [])} | set(heads) | swing
    side = lambda p: not (limb & set(chain(p))) and not any(w in q for q in chain(p) for w in ("UpperArm", "LowerArm", "Hand", "Neck", "Jaw")); vol = {n: abs(geom.volume(*ms[n])) for n in ms if n in up_ and on[n] == n and (n in trunk or side(n))}; most = sum(vol.values()) or 1; core = [n for n in vol if n in trunk or vol[n] > .10 * most]
    mean = lambda W, n: float(y(W, n).mean()); part = {n: mean(W1, n) / max(mean(W0, n), 1e-6) for n in core}; share = sum(vol[n] * mean(W1, n) for n in core) / max(sum(vol[n] * mean(W0, n) for n in core), 1e-6); tilt = lambda n: float(np.degrees(np.arccos(np.clip(W1[on[n]][1, 1], -1, 1)))); over = bool(core) and tilt(max(core, key=vol.get)) > 55; up = [f for f in feet if lows[f] > .30 * k + .05]; tl = min(lows[p] for p in core); stands = [n for n in core if vol[n] > .2 * most and part[n] > .85 and lows[n] > .6 * k and tilt(n) < 55]
    print("            ends with the body at %.0f%% of its standing height, %.2f studs above the floor%s" % (share * 100, max(tl, 0), "" if len(core) < 2 else " (" + ", ".join("%s %.0f%%" % (n, part[n] * 100) for n in core) + ")"))
    if over: print("            it lies on its side, front or back")                         # a wide skirt that has tipped over reaches higher than before, and still lies
    if share > .78 and not over: bad.append("%s does not end lying down: the body is still at %.0f%% of its standing height (limit 78%%)" % (an, share * 100))
    elif stands: bad.append("%s does not end lying down: %s is still at %.0f%% of its standing height, %.2f studs above the floor" % (an, stands[0], part[stands[0]] * 100, lows[stands[0]]))
    elif tl > (most_ := (.5 if over else .35) * k + .02): bad.append("%s ends propped up: the body is %.2f studs above the floor, limit %.2f" % (an, tl, most_))      # one that has tipped over may lie on its own arms
    if up: bad.append("%s ends with %s in the air (%.2f studs)" % (an, ", ".join(up), max(lows[f] for f in up)))
    for h in heads:
        with_ = [n for n in ms if h in chain(on[n]) and on[n] not in swing and not (n.startswith("Glow_") and on[n] == h)]; lo = min(lows[n] for n in with_); was = min(float(y(W0, n).min()) for n in with_); down = _can_drop(A, rig, ms, on, h, with_, core, solid) if solid and lo > .5 * k else 0.0
        if lo > .5 * k: print("            %s ends %.2f studs above the floor%s" % (h, lo, ", and could come %.2f lower" % down if down > .1 else ""))
        if down > .35 * k and lo > (.5 * k if js.get("kind") == "dog" else max(.35 * was, .5 * k)) or lo > .75 * was and lo > .8 * k: bad.append("%s ends with the %s held up in the air: %.2f studs above the floor%s" % (an, h, lo, ", although its neck lets it come %.2f lower" % down if down > .1 else ""))
    if "legsGiveWay" in A:
        g = A["legsGiveWay"]; t = A["length"]; Wg = rig.solve(*sample(A, g)); yg = {n: mean(Wg, n) for n in core}
        for s in np.arange(g, A["length"], .05):                                         # the first moment at which a heavy part has sunk by 6% or tipped by 6 degrees
            W = rig.solve(*sample(A, s))
            if any(mean(W, n) < yg[n] - .06 * mean(W0, n) or np.trace(W[on[n]][:3, :3].T @ Wg[on[n]][:3, :3]) < 1 + 2 * np.cos(np.radians(6)) for n in core): t = float(s); break
        if t - g > .7 * max(k, 1) ** .5: bad.append("%s: legsGiveWay is %.2f s, but the body only starts to come down at %.2f s; until then the feet must not slide" % (an, g, t))
    return bad


def _can_drop(A, rig, ms, on, h, bundle, core, solid):
    """How much lower the head could lie in the last pose if neck and head were turned as far as their joints allow, without going into the body or the floor."""
    pose, root = sample(dict(A, loop=False), A["length"]); pose = {j: np.array(a, float) for j, a in pose.items()}; W = rig.solve(pose, root); low = lambda W: min(float((ms[n][0] @ W[on[n]][1, :3]).min() + W[on[n]][1, 3]) for n in bundle); l0 = low(W); best = 0.0; joint = next(j for j in rig.order if rig.j[j]["part"] == h); pts = {n: ms[n][0][:: max(len(ms[n][0]) // 150, 1)] for n in bundle}
    par = rig.j[joint]["parent"]; js = [joint] + ([par] if par and par != rig.order[0] and "Waist" not in par and rig.j[par]["part"] not in core else [])
    def cut(W): return max([float(solid[b].depth((pts[n] @ W[on[n]][:3, :3].T + W[on[n]][:3, 3] - W[b][:3, 3]) @ W[b][:3, :3]).max()) for b in core if b in solid for n in bundle] or [0.0])
    c0 = cut(W); keep = {j: pose[j].copy() for j in js}
    for a in np.arange(-60, 61, 10):
        for b in np.arange(-60, 61, 15) if len(js) > 1 else (0,):
            for j, d in zip(js, (a, b)): lo, hi = rig.j[j]["limits"]["x"]; pose[j] = keep[j] + [np.clip(keep[j][0] + d, lo, hi) - keep[j][0], 0, 0]
            W = rig.solve(pose, root); l = low(W)
            if l > -.02 and l0 - l > best + .02 and cut(W) < c0 + .12: best = l0 - l
    return best


def motion_file(folder, quick=False): _, g, j = paths(folder); return motion_check(read_glb(g)[0], json.load(open(j, encoding="utf-8")), quick)


def precheck(cr, anims=None):
    """The same checks on the quick meshes, before Blender."""
    anims = anims or cr.final_clips(); V = {n: cr.rough[n][0] for n in cr.names()}; tris = {n: sum(g.want for g in cr.piece(n).groups) for n in cr.names()}; lo, hi, sh, bad = facts(cr, V); bad += cr.warn
    for n, p in cr.pieces.items():
        for g in p.groups:
            if g.mesh is not None: bad += ["%s: %s" % (n, f) for f in mesh_.check(g.mesh.V, g.mesh.T)]
        M = [g.mesh for g in p.groups if g.mesh is not None]
        if len(M) > 1 and not any("open or shared" in f for m in M for f in mesh_.check(m.V, m.T)):          # each piece is closed, so what is left are pieces that lie exactly on each other
            f = [f for f in mesh_.check(np.concatenate([m.V for m in M]), np.concatenate([m.T + o for m, o in zip(M, np.cumsum([0] + [len(m.V) for m in M]))])) if "open or shared" in f]
            if f: bad.append("%s: %s, because two add() calls put pieces exactly on top of each other" % (n, f[0]))
    rough = {n: cr.rough[n][:2] for n in cr.names()}; on = {n: cr.on(n) for n in cr.names()}; bad += eyes(rough, on, [cr.rig.j[h["head"]]["part"] for h in cr.rig.heads if h["head"]]) + ["note: " + f for f in floating(rough, on, cr.k)]
    js = record(cr, V, tris, anims, bad, {}); S = hi - lo; print("SIZE %.2f wide %.2f long %.2f tall%s, about %d of %d triangles, %d meshes" % (*S[:2], hi[2], "" if sh is None else ", shoulder %.2f (%s)" % (sh, cr.size), sum(tris.values()), cr.budget, len(tris))); bad += ["note: about %d triangles is over the %d allowed, and verify will refuse the model.  Meshes with a fixed count leave too little for the sculpted parts: take some out" % (sum(tris.values()), cr.budget)] * (sum(tris.values()) > cr.budget) + check_hits(js["animations"]); [print("   NOTE" if b.startswith("note") else "   PROBLEM", b) for b in bad + list(getattr(cr, "hit_notes", []))]; return [b for b in bad if not b.startswith("note")] + motion_check({n: cr.rough[n] for n in cr.names()}, js, True)
