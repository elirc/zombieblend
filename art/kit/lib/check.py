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
            if not o.get("hitRadius", 0) > 0: bad.append("clip %s has no hitRadius (studs round hitPoint in which a player is hurt; hitReach is not a radius)" % n)
            elif o["hitRadius"] > 12: bad.append("clip %s: hitRadius %.1f is larger than any creature" % (n, o["hitRadius"]))
            if w and "hitTime" not in o: bad.append("clip %s: call its time hitTime, as in the first blow" % n)
    return bad


def verify(folder):
    """Names, sizes, feet, facing, triangles, watertight, naming, texture patches, hit data, previews, JSON match.  -> list of problems"""
    name, g, j = paths(folder); ms, js, png = read_glb(g); sj = json.load(open(j, encoding="utf-8")); bad = list(q for q in sj.get("problems", []) if not q.startswith("note")); N = js["nodes"]; roots = js["scenes"][js.get("scene", 0)]["nodes"]; meshn = {i for i, q in enumerate(N) if "mesh" in q}; dog = sj["kind"] == "dog"; budget = (6000 if sj["sizeClass"] == "XL" else 4500) if dog else 15000; tex = 512 if dog else 1024
    if len(roots) != 1 or N[roots[0]].get("name") != name or set(N[roots[0]].get("children", [])) != meshn: bad.append("the GLB is not one empty called %s with every mesh directly below it" % name)
    if any(len(m["primitives"]) != 1 for m in js["meshes"]): bad.append("a mesh has more than one material")
    if sorted(ms) != sorted(sj["meshes"]): bad.append("mesh names differ from the JSON: %s" % sorted(set(ms) ^ set(sj["meshes"])))
    bad += ["contains " + k for k in ("cameras", "skins", "animations") if js.get(k)]
    if len(js.get("materials", [])) != 1 or len(js.get("images", [])) != 1: bad.append("needs exactly one material and one texture")
    size = struct.unpack(">II", png[16:24]) if png[:4] == b"\x89PNG" else (0, 0)
    if not 0 < max(size) <= tex: bad.append("texture %dx%d, limit %d" % (*size, tex))
    clash, between, px = geom.texture_faults(ms, max(size) or tex); nc = sum(clash.values()) + between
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
    ey = [n for n in ms if "Eye" in n and n.startswith("Glow_")]
    for n in ey:
        p = sj["meshes"][n]["ridesOn"]
        if p in ms and ms[n][0][:, 1].mean() < ms[p][0][:, 1].mean(): bad.append(n + " do not face +Y")
    if not dog and not sj["weakSpots"]: bad.append("no weak spot")
    if not sj["orientationCheck"]: bad.append("no orientation feature")
    need = ("walk", "bite", "howl", "death") if dog else ("walk", "stagger", "death"); A = sj["animations"]; bad += ["clip %s is missing" % c for c in need if c not in A]
    bad += check_hits(A)
    if dog and "bite" in A and "hitTime" not in A["bite"]: bad.append("clip bite has no hitTime")
    if not dog and "stagger" in A and "weakSpotOpen" not in A["stagger"]: bad.append("clip stagger has no weakSpotOpen times")
    if not dog and sum("hitTime" in a for a in A.values()) < 2: bad.append("bosses need two attacks (clips with a hitTime)")
    for c, a in A.items():
        if any(len(k) != len(a["times"]) for k in list(a["joints"].values()) + [a["root"]["position"], a["root"]["rotation"]]) or set(a["joints"]) != {q["name"] for q in sj["joints"]} or a["times"][0] != 0 or abs(a["times"][-1] - a["length"]) > 1e-3 or np.any(np.diff(a["times"]) <= 0): bad.append("clip %s has uneven or missing keys" % c)
    bad = list(dict.fromkeys(bad)); print("VERIFY %s: %d meshes, %d/%d tris, texture %d, %.2f wide %.2f long %.2f tall, lowest %.3f, shoulder %s (%s), %d KB" % (name, len(ms), tot, budget, size[0], S[0], S[1], hi[2], lo[2], sj["shoulderHeight"], sj["sizeClass"], os.path.getsize(g) // 1024)); print("   weak: %s | armour: %s | glow: %s" % (*(", ".join(n for n, q in sj["meshes"].items() if q[k]) or "none" for k in ("weakSpot", "breakable", "glow")),)); print("   texture: %.0f pixels per stud, %d fought over by two surfaces" % (px, nc)); [print("   PROBLEM", b) for b in bad]; miss, old, unsure = stale(folder); L = lambda q: ", ".join(n + ".png" for n in q)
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
    ms = {n: (b2r(q[0]).astype(float), np.asarray(q[1])) for n, q in ms.items()}; solid = {n: Solid(V, T, vox) for n, (V, T) in ms.items()}; par = {q["part"]: (rig.j[q["parent"]]["part"] if q["parent"] else None) for q in rig.j.values()}; bad = []; ov = []; skipped = []; feet = [f for f in js["feet"] if f in ms]; hold = {}; [hold.setdefault(on[n], []).append(n) for n in ms]; print("MOTION", js["asset"]); four = "Chest" in ms and "Hips" in ms; deepest = .42 * k if dog else max(.8 * k, .42 * float(ms["Chest"][0][:, 1].max()) / 4.3 if four else 0)
    for q in rig.j.values():                                                             # a ball round every joint inside both neighbours: no rotation can open a gap
        if not q["parent"] or q["open"]: continue
        hinge = max(abs(x) for ax in "yz" for x in q["limits"][ax]) <= 8; p = np.array(q["pos"]) + np.outer(np.linspace(-.15, .15, 9) * k * 4 if hinge else [0], [1, 0, 0]); dep = lambda b: np.max([solid[n].depth(p) for n in hold.get(b, [])] or [np.zeros(len(p))], 0); m = np.minimum(dep(q["part"]), dep(par[q["part"]])); r = float(m.max()); ov.append((r, q["name"]))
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
        sp = A.get("groundSpeed", 0) if not A.get("glides") else 0; ts = np.linspace(0, A["length"], int(A["length"] * hz) + 1); low = (9, None, 0); drift = {f: 0.0 for f in feet}; after = dict(drift); runs = dict(drift); prev = {}; deep = {}; tall = 0; dead = an == "death"; gives = legs_give_way(A, rig) if dead else None
        for i, t in enumerate(ts):
            W = rig.solve(*sample(A, t if not A["loop"] else min(t, A["length"] - 1e-6))); ylow = {}
            for n in ms:
                y = sub[n] @ W[on[n]][1, :3] + W[on[n]][1, 3]; ylow[n] = y.min(); tall = max(tall, y.max())
                if ylow[n] < low[0]: low = (float(ylow[n]), n, float(t))
            fallen = dead and gives is not None and t > gives
            for f in feet:                                                              # the sole points that stay down between two samples must not travel over the ground
                p = sub[f] @ W[f][:3, :3].T + W[f][:3, 3]; p[:, 2] -= sp * t; down = p[:, 1] < .045 * k + .01
                if f in prev:
                    both = down & prev[f][1] & (np.abs(p[:, 1] - prev[f][0][:, 1]) < .15 / hz)
                    if both.any(): runs[f] += float(np.linalg.norm((p - prev[f][0])[both][:, [0, 2]], axis=1).min())
                    elif not fallen: runs[f] = 0.0
                    if fallen: after[f] = max(after[f], runs[f] - before.get(f, 0.0))
                    else: drift[f] = max(drift[f], runs[f])
                if not fallen: before = dict(runs)
                prev[f] = (p, down)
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
        worst = max(drift.values(), default=0); slid = max(after.values(), default=0); d = sorted(((x, n, t) for n, (x, t) in deep.items() if x > .12 * k), reverse=True); print("   %-8s %.2f s  foot drift %.3f%s  lowest %.2f (%s)  tallest %.1f%s" % (an, A["length"], worst, " (+ %.2f while falling)" % slid if dead else "", low[0], low[1], tall, "  speed %.2f" % sp if sp else "")); sink = -.35 * k if dead else -min(.12 * max(k, .8), .15)
        if d: print("            cuts: " + ", ".join("%s into %s %.2f at %.1f s" % (*n, x, t) for x, n, t in d[:4]) + (", and %d smaller" % (len(d) - 4) if len(d) > 4 else ""))
        if low[0] < sink: bad.append("%s: %s goes %.2f under the ground at %.2f s" % (an, low[1], -low[0], low[2]))
        if worst > .10: bad.append("%s: %s slides %.2f studs while planted%s" % (an, max(drift, key=drift.get), worst, "" if not dead else ", before the legs give way at %.1f s" % gives if gives is not None else " (no moment was found at which the legs give way)"))
        if slid > 1.0: bad.append("%s: %s slides %.2f studs while the body falls, limit 1" % (an, max(after, key=after.get), slid))
        if dead: bad += end_pose(A, rig, ms, on, feet, k, an)
        for x, n, t in d:
            if x <= deepest: continue
            if on[n[0]] in soft or on[n[1]] in soft: loose[n] = max(loose.get(n, (0, "")), (x, an))
            elif dead: heavy_death.append((x, n))
        heavy = [(x, n, t) for x, n, t in d if x > deepest and not (on[n[0]] in soft or on[n[1]] in soft)]
        if heavy and not dead: x, n, t = heavy[0]; bad.append("%s: %s goes %.2f into %s at %.1f s (change the pose, or allow it: cr.touch(\"%s\", \"%s\"))" % (an, n[0], x, n[1], t, on[n[0]], on[n[1]]))
        for w in js.get("wheels", []):
            if sp and abs(A["joints"][w["joint"]][-1][0] / 360 * -2 * np.pi * w["radius"] - sp * A["length"]) > .1: bad.append("%s: %s does not roll at the ground speed" % (an, w["part"]))
    top = lambda q: ", ".join("%s into %s %.2f" % (*n, x) for x, n in sorted(q, reverse=True)[:3])
    if loose: skipped.append("deep clipping of swinging parts: " + ", ".join("%s into %s %.2f in %s" % (*n, x, c) for n, (x, c) in sorted(loose.items(), key=lambda q: -q[1][0])[:4]))
    if heavy_death: skipped.append("deep clipping in the death clip: " + top(heavy_death))
    skipped.append("cuts shallower than %.2f studs (listed above as cuts)" % deepest)
    if not feet and not js.get("wheels"): skipped.append("foot slide: it has no feet")
    if "death" not in js["animations"]: skipped.append("death: there is no such clip")
    if quick: skipped.append("this was the quick mesh, not the exported model: clipping reads a little deeper here than on the GLB")
    [print("   PROBLEM", b) for b in bad]; [print("   NOT JUDGED", b) for b in skipped]; print("MOTION", "FAIL" if bad else "PASS, apart from what is listed as NOT JUDGED (%d)" % len(skipped)); return bad


def legs_give_way(A, rig):
    """Seconds into the death clip: `legsGiveWay` as written by the kit, else when the hips have come down by a tenth.  None: they never do."""
    if "legsGiveWay" in A: return float(A["legsGiveWay"])
    r = rig.j[rig.order[0]]; h = lambda t: float((rig.solve(*sample(A, t))[r["part"]] @ np.append(r["pos"], 1))[1]); ts = np.linspace(0, A["length"], 90); y = np.array([h(t) for t in ts]); i = np.nonzero(y < y[0] - .10 * r["pos"][1])[0]
    return float(ts[max(i[0] - 1, 0)]) if len(i) else None


def end_pose(A, rig, ms, on, feet, k, an="death"):
    """The last pose must be a body lying on the floor.  -> problems"""
    bad = []; W1, W0 = rig.solve(*sample(dict(A, loop=False), A["length"])), rig.solve({}); y = lambda W, n: ms[n][0] @ W[on[n]][1, :3] + W[on[n]][1, 3]; lows = {n: float(y(W1, n).min()) for n in ms}; n = min(lows, key=lows.get); root = rig.order[0]; trunk = [p for p in [rig.j[root]["part"]] + [rig.j[q]["part"] for q in rig.order if rig.j[q]["parent"] == root and (rig.j[q]["part"] == "Hips" or q.endswith("Waist"))] if p in ms]
    if lows[n] < -.15: bad.append("%s ends with %s %.2f studs under the floor, limit .15" % (an, n, -lows[n]))
    if lows[n] > .10: bad.append("%s ends hovering: nothing is closer to the floor than %.2f studs (%s)" % (an, lows[n], n))
    if not trunk: return bad
    mid = lambda W: float(np.mean([y(W, n).mean() for n in trunk])); share = mid(W1) / max(mid(W0), 1e-6); up = [f for f in feet if lows[f] > .30 * k + .05]; tl = min(lows[p] for p in trunk); H = max(float(y(W0, p).max()) for p in trunk); print("            ends with the body at %.0f%% of its standing height, %.2f studs above the floor" % (share * 100, max(tl, 0)))
    if share > .78: bad.append("%s does not end lying down: the body is still at %.0f%% of its standing height (limit 78%%)" % (an, share * 100))
    elif tl > .22 * H: bad.append("%s ends propped up: the body is %.2f studs above the floor" % (an, tl))
    if up: bad.append("%s ends with %s in the air (%.2f studs)" % (an, ", ".join(up), max(lows[f] for f in up)))
    return bad


def motion_file(folder, quick=False): _, g, j = paths(folder); return motion_check(read_glb(g)[0], json.load(open(j, encoding="utf-8")), quick)


def precheck(cr, anims=None):
    """The same checks on the quick meshes, before Blender."""
    anims = anims or cr.final_clips(); V = {n: cr.rough[n][0] for n in cr.names()}; tris = {n: sum(g.want for g in cr.piece(n).groups) for n in cr.names()}; lo, hi, sh, bad = facts(cr, V); bad += cr.warn
    for n, p in cr.pieces.items():
        for g in p.groups:
            if g.mesh is not None: bad += ["%s: %s" % (n, f) for f in mesh_.check(g.mesh.V, g.mesh.T)]
    js = record(cr, V, tris, anims, bad, {}); S = hi - lo; print("SIZE %.2f wide %.2f long %.2f tall%s, about %d of %d triangles, %d meshes" % (*S[:2], hi[2], "" if sh is None else ", shoulder %.2f (%s)" % (sh, cr.size), sum(tris.values()), cr.budget, len(tris))); bad += check_hits(js["animations"]); [print("   NOTE" if b.startswith("note") else "   PROBLEM", b) for b in bad + list(getattr(cr, "hit_notes", []))]; return [b for b in bad if not b.startswith("note")] + motion_check({n: cr.rough[n] for n in cr.names()}, js, True)
