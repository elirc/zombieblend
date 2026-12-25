"""Reads an exported GLB directly from its bytes (no Blender) and checks it against the rig contract.
Runs in system Python too:  python zglb.py <file.glb> [...]"""
import json, struct, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zcore import RIG, PARTS, MAX_TRIS, TOTAL_TRIS

DT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(path):
    b = open(path, "rb").read()
    magic, ver, ln = struct.unpack("<4sII", b[:12]); assert magic == b"glTF" and ln == len(b)
    n, _ = struct.unpack("<II", b[12:20]); js = json.loads(b[20:20 + n]); o = 20 + n
    m, _ = struct.unpack("<II", b[o:o + 8]); return js, b[o + 8:o + 8 + m]


def accessor(js, bn, i):
    a = js["accessors"][i]; v = js["bufferViews"][a["bufferView"]]; t = DT[a["componentType"]]; c = NC[a["type"]]
    st = v.get("byteStride", 0); off = v.get("byteOffset", 0) + a.get("byteOffset", 0); w = np.dtype(t).itemsize * c
    if st in (0, w): return np.frombuffer(bn, t, a["count"] * c, off).reshape(-1, c)
    return np.stack([np.frombuffer(bn, t, c, off + k * st) for k in range(a["count"])])


def node_matrix(n):
    if "matrix" in n: return np.array(n["matrix"], float).reshape(4, 4).T
    M = np.eye(4); q = n.get("rotation", [0, 0, 0, 1]); x, y, z, w = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R * np.array(n.get("scale", [1, 1, 1])); M[:3, 3] = n.get("translation", [0, 0, 0]); return M


def components(T, n):
    lab = np.arange(n)
    while True:
        m = lab[T].min(1); new = lab.copy()
        for c in range(3): np.minimum.at(new, T[:, c], m)
        new = new[new]
        if (new == lab).all(): return lab[T[:, 0]]
        lab = new


def check(path, verbose=True):
    js, bn = read(path); bad = []; name = os.path.splitext(os.path.basename(path))[0]
    nodes = js["nodes"]; parent = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    mesh = {n["name"]: i for i, n in enumerate(nodes) if "mesh" in n}
    if sorted(mesh) != sorted(PARTS): bad.append("mesh nodes %s" % sorted(set(mesh) ^ set(PARTS)))
    roots = [i for i in js["scenes"][js.get("scene", 0)]["nodes"]]
    if len(roots) != 1 or nodes[roots[0]].get("name") != name or "mesh" in nodes[roots[0]]: bad.append("root is not one empty named " + name)
    if any(parent.get(i) != roots[0] for i in mesh.values()): bad.append("a part is not a direct child of the root")
    for k in ("cameras", "skins", "animations"):
        if js.get(k): bad.append("contains " + k)
    if "KHR_lights_punctual" in js.get("extensionsUsed", []): bad.append("contains lights")
    if len(js.get("materials", [])) != 1 or len(js.get("images", [])) != 1: bad.append("materials %d images %d" % (len(js.get("materials", [])), len(js.get("images", []))))
    im = js["images"][0]; bv = js["bufferViews"][im["bufferView"]]; png = bn[bv.get("byteOffset", 0):][:bv["byteLength"]]
    size = struct.unpack(">II", png[16:24]) if im["mimeType"] == "image/png" else None
    if size is None or max(size) > 512: bad.append("texture %s" % (size,))
    total, allV, rep = 0, [], {}
    for p in PARTS:
        i = mesh[p]; M = node_matrix(nodes[roots[0]]) @ node_matrix(nodes[i]); prims = js["meshes"][nodes[i]["mesh"]]["primitives"]
        if len(prims) != 1 or prims[0].get("mode", 4) != 4: bad.append(p + " is not one triangle primitive")
        a = prims[0]["attributes"]; V = accessor(js, bn, a["POSITION"]).astype(float); N = accessor(js, bn, a["NORMAL"]).astype(float); uv = accessor(js, bn, a["TEXCOORD_0"])
        T = accessor(js, bn, prims[0]["indices"]).reshape(-1, 3).astype(int); V = (M @ np.c_[V, np.ones(len(V))].T).T[:, :3]
        if uv.min() < 0 or uv.max() > 1: bad.append(p + " UVs leave 0..1")
        B = np.c_[V[:, 0], -V[:, 2], V[:, 1]]                       # glTF (x, y up, z) -> Blender axes
        BN = np.c_[N[:, 0], -N[:, 2], N[:, 1]]
        _, first, weld = np.unique(np.round(B, 5), axis=0, return_index=True, return_inverse=True); weld = weld.ravel()
        W = weld[T]; e = np.sort(np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]), 1)
        _, cnt = np.unique(e, axis=0, return_counts=True); open_ = int((cnt != 2).sum())
        if open_: bad.append("%s: %d edges without exactly two faces" % (p, open_))
        c = np.cross(B[T[:, 1]] - B[T[:, 0]], B[T[:, 2]] - B[T[:, 0]]); agree = float(((c * BN[T].mean(1)).sum(1) > 0).mean())
        if agree < .97: bad.append("%s: normals and winding agree on only %.0f%%" % (p, agree * 100))
        comp = components(W, len(first)); vol = {k: (np.einsum("ij,ij->i", B[T[comp == k, 0]], np.cross(B[T[comp == k, 1]], B[T[comp == k, 2]]))).sum() / 6 for k in np.unique(comp)}
        if min(vol.values()) <= 0: bad.append("%s: %d inside-out shells" % (p, sum(x <= 0 for x in vol.values())))
        lo, hi = B.min(0), B.max(0); n = len(T); total += n; allV.append(B); ctr, sz = (np.array(q) for q in RIG[p])
        if n > MAX_TRIS[p]: bad.append("%s: %d triangles" % (p, n))
        r = (hi - lo) / sz; off = (hi + lo) / 2 - ctr
        if (r < .75 - 1e-3).any() or (r > 1.25 + 1e-3).any(): bad.append("%s size %s" % (p, np.round(hi - lo, 3)))
        if (abs(off) > .151).any(): bad.append("%s centre off by %s" % (p, np.round(off, 3)))
        if p.startswith("Left") and hi[0] >= .12 or p.startswith("Right") and lo[0] <= -.12: bad.append(p + " is on the wrong side")
        rep[p] = dict(tris=n, size=hi - lo, off=off, shells=len(vol), pivot=M[:3, 3], agree=agree, lo=lo, hi=hi)
    A = np.concatenate(allV); lo, hi = A.min(0), A.max(0)
    if total > TOTAL_TRIS: bad.append("total %d" % total)
    if abs(lo[2]) > .02: bad.append("feet at %.3f" % lo[2])
    # facing: toes and fingertips reach further towards +Y than heels and wrists do towards -Y
    for p in ("LeftFoot", "RightFoot", "LeftHand", "RightHand"):
        if rep[p]["hi"][1] < -rep[p]["lo"][1] + .05: bad.append(p + " does not point to +Y")
    sj = json.load(open(os.path.splitext(path)[0] + ".json"))
    if sj["totalTriangles"] != total: bad.append("JSON says %d triangles" % sj["totalTriangles"])
    for p in PARTS:
        if sj["parts"][p]["triangles"] != rep[p]["tris"] or np.abs(np.array(sj["parts"][p]["min"]) - rep[p]["lo"]).max() > 2e-3 or np.abs(np.array(sj["parts"][p]["max"]) - rep[p]["hi"]).max() > 2e-3: bad.append(p + " differs from the JSON")
    if verbose:
        print("%s  %d bytes, %d nodes, texture %s %s (%d bytes)" % (name, os.path.getsize(path), len(nodes), size, im["mimeType"], len(png)))
        for p in PARTS:
            r = rep[p]; q = r["size"] / np.array(RIG[p][1])
            print("  %-14s %4d/%-4d tris  %2d shells  size %.2f %.2f %.2f = %3.0f%% %3.0f%% %3.0f%% of box  centre %+.2f %+.2f %+.2f  pivot %s" % (p, r["tris"], MAX_TRIS[p], r["shells"], *r["size"], *(q * 100), *r["off"], tuple(float(x) for x in np.round(r["pivot"], 3) + 0.0)))
        print("  total %d/%d  overall W %.2f D %.2f H %.2f  feet %.4f" % (total, TOTAL_TRIS, *(hi - lo), lo[2]))
        for x in bad: print("  PROBLEM", x)
        print("  RESULT", "FAIL" if bad else "PASS")
    return bad, total, hi - lo


if __name__ == "__main__":
    f = [check(p)[0] for p in sys.argv[1:]]
    sys.exit(1 if any(f) else 0)
