"""Independent byte-level check of a creature GLB + JSON (no Blender, no sculpt code):  python cglb.py <file.glb> <tri budget> <per mesh> <max texture> <max width> <max height>"""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zglb import read, accessor, node_matrix, components


def load(path):
    """-> {mesh name: (V in Roblox axes, T, N, uv)}, gltf json, binary"""
    js, bn = read(path); nodes = js["nodes"]; root = js["scenes"][js.get("scene", 0)]["nodes"][0]; out = {}
    for n in nodes:
        if "mesh" not in n: continue
        M = node_matrix(nodes[root]) @ node_matrix(n); pr = js["meshes"][n["mesh"]]["primitives"]; a = pr[0]["attributes"]
        V = accessor(js, bn, a["POSITION"]).astype(float); V = (M @ np.c_[V, np.ones(len(V))].T).T[:, :3]
        out[n["name"]] = (V, accessor(js, bn, pr[0]["indices"]).reshape(-1, 3).astype(int), accessor(js, bn, a["NORMAL"]).astype(float), accessor(js, bn, a["TEXCOORD_0"]))
    return out, js, bn


def check(path, budget, per_mesh, tex, width, height):
    ms, js, bn = load(path); sj = json.load(open(os.path.splitext(path)[0] + ".json")); bad = []; name = os.path.splitext(os.path.basename(path))[0]; nodes = js["nodes"]
    roots = js["scenes"][js.get("scene", 0)]["nodes"]; kids = set(nodes[roots[0]].get("children", [])); meshn = {i for i, n in enumerate(nodes) if "mesh" in n}
    if len(roots) != 1 or nodes[roots[0]]["name"] != name or kids != meshn or len(nodes) != len(meshn) + 1: bad.append("not one empty root with every mesh directly below it")
    if sorted(ms) != sorted(sj["meshes"]): bad.append("mesh names differ from the JSON")
    for k in ("cameras", "skins", "animations"):
        if js.get(k): bad.append("contains " + k)
    if len(js.get("materials", [])) != 1 or len(js.get("images", [])) != 1: bad.append("materials/images are not 1/1")
    bv = js["bufferViews"][js["images"][0]["bufferView"]]; png = bn[bv.get("byteOffset", 0):][:bv["byteLength"]]; size = struct.unpack(">II", png[16:24])
    if max(size) > tex: bad.append("texture %s" % (size,))
    total, lo_, hi_ = 0, np.full(3, 9e9), np.full(3, -9e9)
    print("%s  %d bytes, %d meshes, texture %s" % (name, os.path.getsize(path), len(ms), size))
    for p, (V, T, N, uv) in ms.items():
        B = np.c_[V[:, 0], -V[:, 2], V[:, 1]]; BN = np.c_[N[:, 0], -N[:, 2], N[:, 1]]
        if uv.min() < 0 or uv.max() > 1: bad.append(p + " UVs leave 0..1")
        _, first, weld = np.unique(np.round(B, 5), axis=0, return_index=True, return_inverse=True); W = weld.ravel()[T]
        e = np.sort(np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]), 1); _, cnt = np.unique(e, axis=0, return_counts=True)
        if (cnt != 2).any(): bad.append("%s: %d edges without exactly two faces" % (p, (cnt != 2).sum()))
        c = np.cross(B[T[:, 1]] - B[T[:, 0]], B[T[:, 2]] - B[T[:, 0]]); agree = float(((c * BN[T].mean(1)).sum(1) > 0).mean())
        if agree < .96: bad.append("%s: normals agree with winding on %.0f%%" % (p, agree * 100))
        comp = components(W, len(first)); vol = [np.einsum("ij,ij->i", B[T[comp == k, 0]], np.cross(B[T[comp == k, 1]], B[T[comp == k, 2]])).sum() / 6 for k in np.unique(comp)]
        if min(vol) <= 0: bad.append("%s: %d inside-out shells" % (p, sum(x <= 0 for x in vol)))
        lo, hi = B.min(0), B.max(0); lo_, hi_ = np.minimum(lo_, lo), np.maximum(hi_, hi); total += len(T); q = sj["meshes"][p]
        if len(T) > per_mesh: bad.append("%s: %d triangles" % (p, len(T)))
        if q["triangles"] != len(T) or np.abs(np.array(q["min"]) - lo).max() > 2e-3 or np.abs(np.array(q["max"]) - hi).max() > 2e-3: bad.append(p + " differs from the JSON")
        if p.startswith("Left") and hi[0] > .3 or p.startswith("Right") and lo[0] < -.3: bad.append(p + " is on the wrong side")
        print("  %-22s %4d tris %3d shells  size %.2f %.2f %.2f  %-6s%s%s on %s" % (p, len(T), len(vol), *(hi - lo), q["role"], " breakable" if q["breakable"] else "", " WEAK SPOT" if q["weakSpot"] else "", q["ridesOn"]))
    S = hi_ - lo_
    if total > budget or total != sj["totalTriangles"]: bad.append("total %d" % total)
    if abs(lo_[2]) > .02: bad.append("feet at %.4f" % lo_[2])
    if S[0] > width or hi_[2] > height: bad.append("size %s" % np.round(S, 3))
    eyes = [q for n, q in sj["meshes"].items() if n.startswith("Glow_Eyes")]                       # one pair per head
    if not eyes: bad.append("no eyes")
    for eye in eyes:
        hd = sj["meshes"][eye["ridesOn"]]
        if eye["max"][1] < 0 or eye["max"][1] < (hd["min"][1] + hd["max"][1]) / 2 - .05: bad.append("eyes do not face +Y")
    if not any(q["weakSpot"] for q in sj["meshes"].values()): bad.append("no weak spot")
    if not any(q["breakable"] for q in sj["meshes"].values()): bad.append("no breakable armour")
    print("  total %d/%d  W %.2f  L %.2f  H %.2f  feet %.4f" % (total, budget, S[0], S[1], hi_[2], lo_[2]))
    for b in bad: print("  PROBLEM", b)
    print("  RESULT", "FAIL" if bad else "PASS"); return bad


if __name__ == "__main__":
    a = sys.argv; sys.exit(1 if check(a[1], *(float(x) for x in a[2:7])) else 0)
