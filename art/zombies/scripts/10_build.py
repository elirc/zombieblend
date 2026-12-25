"""Build, validate and export zombies.  args: [variant ...] [draft]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zlib_common import *
import zvariants
args = [a for a in sys.argv[2:]]
draft = "draft" in args
names = [a for a in args if a != "draft"] or VARIANTS
SIZE = 512
problems = []
for variant in names:
    t0 = time.time(); reset()
    spec = zvariants.build(variant); meta = zvariants.META[variant]
    assert list(spec) and set(spec) == set(PARTS), "part names: %s" % sorted(set(PARTS) ^ set(spec))
    jobs = [(g, p) for p in spec.values() for g in p.groups if g.mesh is None]
    with ThreadPoolExecutor(3) as ex:
        for (g, p), r in zip(jobs, ex.map(lambda j: polygonise(*j), jobs)): g._poly = r
    t1 = time.time()
    data = {n: build_part(spec[n]) for n in PARTS}
    for p in spec.values():
        for g in p.groups: g._poly = None
    # stand exactly on z = 0
    dz = min(d["V"][:, 2].min() for d in data.values())
    obs = [make_object(n, data[n]) for n in PARTS]
    t2 = time.time()
    unwrap(obs, data, {n: spec[n].uv for n in PARTS}, SIZE)
    t3 = time.time()
    im, fill = bake(obs, data, SIZE)
    t4 = time.time()
    img = make_image("zombie_%s_atlas" % variant, im, out("blend", "zombie_%s_atlas.png" % variant))
    mat = make_material("zombie_%s" % variant, img)
    root = bpy.data.objects.new("zombie_%s" % variant, None); bpy.context.scene.collection.objects.link(root)
    root.empty_display_size = .5
    info, total = {}, 0
    for o in obs:
        o.data.materials.append(mat); o.parent = root
        o.data.normals_split_custom_set(data[o.name]["N"].reshape(-1, 3).tolist())
        V = data[o.name]["V"]; lo, hi = V.min(0), V.max(0); n = len(o.data.polygons); total += n
        info[o.name] = {"triangles": n, "min": [round(float(x), 4) for x in lo], "max": [round(float(x), 4) for x in hi]}
        problems += [variant + ": " + b for b in check_boxes(o.name, lo, hi)]
        if n > MAX_TRIS[o.name]: problems.append("%s: %s has %d tris" % (variant, o.name, n))
        f = edge_faults(o.data)
        if f: problems.append("%s: %s has %d open or shared edges" % (variant, o.name, f))
        if any(len(p.vertices) != 3 for p in o.data.polygons): problems.append("%s: %s has n-gons" % (variant, o.name))
        c, s = RIG[o.name]
        print("%-14s %5d tris  size %.2f %.2f %.2f  (box %.2f %.2f %.2f)  centre off %+.2f %+.2f %+.2f" % (o.name, n, *(hi - lo), *s, *((hi + lo) / 2 - c)))
    A = np.concatenate([data[n]["V"] for n in PARTS]); lo, hi = A.min(0), A.max(0)
    print("%s: %d tris, overall %.3f x %.3f x %.3f, feet z %.4f, atlas fill %.0f%%" % (variant, total, *(hi - lo), lo[2], fill * 100))
    if total > TOTAL_TRIS: problems.append("%s: %d tris" % (variant, total))
    if abs(lo[2]) > .02: problems.append("%s: feet at z %.3f" % (variant, lo[2]))
    # facing: eyes (or face) must be on the +Y side of the head
    eye = [data["Head"]["V"][data["Head"]["T"][data["Head"]["G"] == i]].reshape(-1, 3).mean(0) for i, g in enumerate(spec["Head"].groups) if g.name.startswith("eye")]
    if not all(e[1] > (data["Head"]["V"][:, 1].min() + data["Head"]["V"][:, 1].max()) / 2 + .1 for e in eye): problems.append(variant + ": face is not towards +Y")
    pal = {k: v_ for k, v_ in meta["colors"].items()}
    js = {"variant": variant, "asset": "zombie_" + variant, "blenderVersion": bpy.app.version_string, "units": "1 unit = 1 stud",
          "axes": "Blender: +Z up, faces +Y, left = -X. Roblox = (x, z, -y).", "totalTriangles": total,
          "overallSize": [round(float(x), 4) for x in hi - lo], "texture": {"file": "embedded in the GLB", "size": [SIZE, SIZE], "kind": "atlas, base colour only"},
          "baseColorsSRGB": pal, "orientationCheck": meta["check"], "jointCentersBlender": JOINTS, "parts": info}
    for n in PARTS:
        a, b = np.array(info[n]["min"]), np.array(info[n]["max"]); c = (a + b) / 2
        js["parts"][n]["centerRoblox"] = [round(float(c[0]), 4), round(float(c[2]), 4), round(float(-c[1]), 4)]
        js["parts"][n]["sizeRoblox"] = [round(float((b - a)[0]), 4), round(float((b - a)[2]), 4), round(float((b - a)[1]), 4)]
    bad = [p for p in problems if p.startswith(variant)]
    if bad and not draft:
        continue
    json.dump(js, open(out("glb", "zombie_%s.json" % variant), "w"), indent=1)
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs + [root]: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out("glb", "zombie_%s.glb" % variant), export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
                              export_cameras=False, export_lights=False, export_animations=False, export_skins=False, export_morph=False, export_image_format="AUTO", export_vertex_color="NONE")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=out("blend", "zombie_%s.blend" % variant), compress=True)
    print("%s times: mesh %.1f decimate %.1f uv %.1f bake %.1f total %.1f" % (variant, t1 - t0, t2 - t1, t3 - t2, t4 - t3, time.time() - t0))
for p in problems: print("PROBLEM", p)
if problems and not draft:
    sys.exit(3)
