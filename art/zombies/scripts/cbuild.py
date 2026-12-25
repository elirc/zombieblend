"""Blender side for jointed creatures: Pieces -> closed meshes -> one atlas -> GLB + JSON (meshes, joints, keyframes)."""
from zlib_common import *
from creature import *
import crig


def build_creature(name, parts, joints, meta, anims, folder, size, budget, per_mesh, limits, draft=False, mirror=None):
    """mirror: {right part: left part} pairs that are exact mirror images and share texture space.
    limits: dict(width, height, length=(lo, hi)) in studs.  Writes <folder>/glb/<name>.glb + .json and <folder>/blend/*.  -> list of problems"""
    t0 = time.time(); reset(); fit_all(parts); bad = []; rig = crig.Rig(joints); O = lambda *p: os.path.join(folder, *p)
    mirror = mirror or {}; own = {n: p for n, p in parts.items() if n not in mirror}
    jobs = [(g, p) for p in own.values() for g in p.groups if g.mesh is None]
    with ThreadPoolExecutor(3) as ex:
        for (g, p), r in zip(jobs, ex.map(lambda j: polygonise(*j), jobs)): g._poly = r
    t1 = time.time(); data = {n: build_part(p) for n, p in own.items()}
    for p in own.values():
        for g in p.groups: g._poly = None
    fx = np.array([-1, 1, 1], F)
    for n, m in mirror.items(): d = data[m]; data[n] = dict(part=parts[n], V=d["V"] * fx, T=d["T"][:, [0, 2, 1]], N=d["N"][:, [0, 2, 1]] * fx, G=d["G"])
    data = {n: data[n] for n in parts}
    obs = [make_object(n, data[n]) for n in parts]; t2 = time.time()
    mine = [o for o in obs if o.name in own]; unwrap(mine, data, {n: p.uv for n, p in parts.items()}, size, 1.6, 74.0); t3 = time.time()
    for o in obs:
        if o.name in mirror:
            a = np.empty(len(o.data.loops) * 2, F); bpy.data.objects[mirror[o.name]].data.uv_layers[0].data.foreach_get("uv", a); o.data.uv_layers[0].data.foreach_set("uv", a.reshape(-1, 3, 2)[:, [0, 2, 1]].ravel())
    im, fill = bake(mine, data, size); t4 = time.time()
    img = make_image(name + "_atlas", im, O("blend", name + "_atlas.png")); mat = make_material(name, img)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root); root.empty_display_size = .5
    info, total = {}, 0; r4 = lambda a: [round(float(x), 4) + 0.0 for x in a]
    for o in obs:
        p = parts[o.name]; o.data.materials.append(mat); o.parent = root
        o.data.normals_split_custom_set(data[o.name]["N"].reshape(-1, 3).tolist())
        V = data[o.name]["V"]; lo, hi = V.min(0), V.max(0); n = len(o.data.polygons); total += n; c, s = (lo + hi) / 2, hi - lo
        info[o.name] = dict(role=p.role, ridesOn=p.on, breakable=p.role == "armor", weakSpot=bool(p.weak), glow=p.role == "glow", triangles=n, min=r4(lo), max=r4(hi), centerRoblox=r4((c[0], c[2], -c[1])), sizeRoblox=r4((s[0], s[2], s[1])))
        if p.note: info[o.name]["note"] = p.note
        if getattr(p, "breaksWith", None): info[o.name]["breaksWith"] = p.breaksWith          # remove this mesh together with that one
        if n > per_mesh: bad.append("%s has %d triangles" % (o.name, n))
        f = edge_faults(o.data)
        if f: bad.append("%s has %d open or shared edges" % (o.name, f))
        if (p.role == "glow") != o.name.startswith("Glow_"): bad.append(o.name + " glow naming")
        if p.on not in rig.by_part: bad.append("%s rides on unknown part %s" % (o.name, p.on))
        print("%-22s %5d tris  %-6s on %-14s size %.2f %.2f %.2f" % (o.name, n, p.role, p.on, *s))
    if set(rig.by_part) - set(parts): bad.append("joints without a mesh: %s" % sorted(set(rig.by_part) - set(parts)))
    A = np.concatenate([d["V"] for d in data.values()]); lo, hi = A.min(0), A.max(0); S = hi - lo
    print("%s: %d/%d tris, W %.3f L %.3f H %.3f, feet z %.4f, atlas fill %.0f%%" % (name, total, budget, S[0], S[1], hi[2], lo[2], fill * 100))
    if total > budget: bad.append("%d triangles, budget %d" % (total, budget))
    if abs(lo[2]) > .02: bad.append("feet at z %.3f" % lo[2])
    if S[0] > limits["width"]: bad.append("width %.3f" % S[0])
    if not limits["height"][0] <= hi[2] <= limits["height"][1]: bad.append("height %.3f" % hi[2])
    if "length" in limits and not limits["length"][0] <= S[1] <= limits["length"][1]: bad.append("length %.3f" % S[1])
    bad += rig.check_limits(anims)
    js = dict(asset=name, title=meta["title"], blenderVersion=bpy.app.version_string, units="1 unit = 1 stud", axes="Blender: +Z up, faces +Y, left = -X. Roblox = (x, z, -y), so it faces -Z.",
              totalTriangles=total, overallSizeRoblox=r4((S[0], S[2], S[1])), boundsMinBlender=r4(lo), boundsMaxBlender=r4(hi), texture=dict(file="embedded in the GLB", size=[size, size], kind="atlas, base colour only, shared by every mesh"),
              baseColorsSRGB=meta["colors"], glowColorSRGB=meta.get("glow", "#ff8a2a"), orientationCheck=meta["check"], notes=meta.get("notes", []), meshes=info,
              joints=[dict(name=q["name"], parent=q["parent"], part=q["part"], position=q["pos"], limitsDegrees={k: list(v_) for k, v_ in q["limits"].items()}) for q in joints],
              playback=dict(angles="degrees, CFrame.Angles(rx, ry, rz) order (R = Rx * Ry * Rz), Roblox axes, relative to the rest pose (every part at identity)",
                            formula="world(part) = world(parent part) * CFrame.new(joint) * CFrame.Angles(rx, ry, rz) * CFrame.new(-joint); joint = joints[].position, in the asset's own space (origin on the ground at the centre)",
                            root="root.position (studs) and root.rotation (degrees) go into the first joint, on top of the creature's movement", interpolation="linear between the entries of times (seconds)",
                            riders="meshes whose ridesOn is another part copy that part's CFrame", speed="walk: planted feet move back at groundSpeed studs/s, so play at rate = actualSpeed / groundSpeed"),
              animations=anims)
    img.pack(); fail = bool(bad) and not draft
    if not fail:
        for d in ("glb", "blend"): os.makedirs(O(d), exist_ok=True)
        json.dump(js, open(O("glb", name + ".json"), "w"), separators=(",", ":")); pretty(O("glb", name + ".json"))
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs + [root]: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=O("glb", name + ".glb"), export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_cameras=False, export_lights=False,
                                  export_animations=False, export_skins=False, export_morph=False, export_image_format="AUTO", export_vertex_color="NONE")
        bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=O("blend", name + ".blend"), compress=True)
    print("%s times: mesh %.1f decimate %.1f uv %.1f bake %.1f total %.1f" % (name, t1 - t0, t2 - t1, t3 - t2, t4 - t3, time.time() - t0))
    for b in bad: print("PROBLEM", name, b)
    return bad


def pretty(path):
    """Readable JSON: indented, but number lists stay on one line."""
    import re
    s = json.dumps(json.load(open(path)), indent=1); s = re.sub(r"\[\s+((?:-?[\d.e-]+,?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)).strip() + "]", s); open(path, "w").write(s)
