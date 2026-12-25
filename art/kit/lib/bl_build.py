"""Runs inside Blender: sculpt -> closed low-poly parts -> one painted atlas -> GLB + JSON + .blend."""
import time
from concurrent.futures import ThreadPoolExecutor
from kit import *
from geom import *
import bpy, bmesh, openvdb


def polygonise(piece, g):
    """Closed quad mesh of a sculpted surface, snapped on to the exact shape."""
    for k in (1, .96, 1.05, .91, 1.09, .87):                                              # touching surfaces can share an edge on an unlucky grid
        vox = g.voxel * k; pad = vox * 3; G, lo = sample_grid(g.sdf, g.lo - pad, g.hi + pad, vox); G = fill_pinches(G, vox); grid = openvdb.FloatGrid(1.0); grid.copyFromArray(np.clip(G / vox, -3, 3).astype(np.float32)); pts, Q = grid.convertToQuads(isovalue=0.0); V = (np.asarray(pts, F) * vox + lo).astype(F); V0 = V.copy(); Q = np.asarray(Q, np.int64)
        assert len(Q), "%s: a sculpted shape has no surface" % piece.name
        for _ in range(2): d = g.sdf(V); n = grad(g.sdf, V); V = V - n * np.clip(d / np.maximum((n * n).sum(1), .2), -vox * .6, vox * .6)[:, None]
        V = unstick(V, V0); q = np.unique(np.round(V, 4), axis=0, return_inverse=True)[1].ravel()[Q]; e = np.sort(np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)]), 1)
        if (np.unique(e, axis=0, return_counts=True)[1] == 2).all(): break
    V, Q = drop_specks(V, Q); T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); return V, (Q[:, ::-1] if volume(V, T) < 0 else Q)


def edge_faults(me):
    ln = np.empty(len(me.loops), np.int32); me.loops.foreach_get("edge_index", ln); return int((np.bincount(ln, minlength=len(me.edges)) != 2).sum())


def weld_faults(me):
    v_ = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get("co", v_); t = np.empty(len(me.polygons) * 3, np.int32); me.polygons.foreach_get("vertices", t); w = np.unique(np.round(v_.reshape(-1, 3), 4), axis=0, return_inverse=True)[1].ravel()[t.reshape(-1, 3)]; e = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), 1); return int((np.unique(e, axis=0, return_counts=True)[1] != 2).sum())


def decimated(name, V, Q, tris, focus=None):
    """Reduce to at most `tris` triangles, still closed."""
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], Q.tolist()); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); T0 = len(Q) * 2; want = min(tris, T0); best = None
    if focus is not None:
        vg = ob.vertex_groups.new(name="keep"); w = 1 - .8 * np.clip(focus(V), 0, 1)
        for lv in range(11):
            ids = np.nonzero(np.round(w * 10) == lv)[0]
            if len(ids): vg.add(ids.tolist(), lv / 10, "REPLACE")
    for a in range(16):
        ob.modifiers.clear(); md = ob.modifiers.new("dec", "DECIMATE"); md.ratio = want / T0; md.use_collapse_triangulate = True
        if focus is not None: md.vertex_group = "keep"; md.vertex_group_factor = 1.0
        dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg); bm = bmesh.new(); bm.from_mesh(m2); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=bm.edges); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.to_mesh(m2); bm.free(); m2.update()
        n = len(m2.polygons); fault = edge_faults(m2) + weld_faults(m2) + sum(p.area < 1e-6 for p in m2.polygons)
        if not fault and n <= tris: best = m2; break
        want = max(int(want * (.985 if fault else max(.6, tris / n * .995))), 12); bpy.data.meshes.remove(m2)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    if best is None: return None
    v_ = np.empty(len(best.vertices) * 3, F); best.vertices.foreach_get("co", v_); t = np.empty(len(best.polygons) * 3, np.int32); best.polygons.foreach_get("vertices", t); bpy.data.meshes.remove(best); return drop_slivers(v_.reshape(-1, 3), t.reshape(-1, 3).astype(np.int64))


def build_piece(p, polys):
    """-> dict(piece, V, T, N per corner, G)"""
    VV, TT, NN, GG, n = [], [], [], [], 0
    for i, g in enumerate(p.groups):
        if g.mesh is not None: V, T = g.mesh.V.copy(), g.mesh.T.copy(); N = corner_normals(V, T, 1 if g.flat else g.crease)
        else:
            r = decimated(p.name, *polys[id(g)], g.want, g.focus)
            for k in (.93, 1.12, .82):                                                    # start again from a different grid
                if r is None: g.voxel *= k; r = decimated(p.name, *polygonise(p, g), g.want, g.focus)
            assert r is not None, "%s: could not make a closed mesh with %d triangles; give it more detail or a simpler shape" % (p.name, g.want)
            V, T = r; T = T[:, ::-1] if volume(V, T) < 0 else T; V[:, 2] = np.where(np.abs(V[:, 2]) < .012, 0, V[:, 2]); N = corner_normals(V, T, 1 if g.flat else g.crease, None if g.flat else unit(grad(g.sdf, V, .02)))
        VV.append(V.astype(F)); TT.append(T + n); NN.append(N); GG.append(np.full(len(T), i)); n += len(V)
    return dict(piece=p, V=np.concatenate(VV), T=np.concatenate(TT), N=np.concatenate(NN).astype(F), G=np.concatenate(GG))


def material(name, im, path):
    size = im.shape[0]; i = bpy.data.images.new(name, size, size, alpha=False); i.colorspace_settings.name = "sRGB"; px = np.ones((size, size, 4), F); px[..., :3] = im; i.pixels.foreach_set(px.ravel()); i.update(); i.filepath_raw = path; i.file_format = "PNG"; i.save(); i.pack(); m = bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .88; b.inputs["Metallic"].default_value = 0; b.inputs["Specular IOR Level"].default_value = .25; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = i; m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"]); m.use_backface_culling = True; return m


def build(folder):
    t = [time.time()]; tick = lambda: t.append(time.time()) or t[-1] - t[-2]; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.system = "NONE"; s.unit_settings.scale_length = 1.0
    cr = load_asset(folder).prepare(); O = lambda *p: os.path.join(folder, *p); [os.makedirs(O(d), exist_ok=True) for d in ("glb", "blend", "previews", "logs")]; name = cr.id; T1 = tick(); jobs = [(p, g) for p in cr.pieces.values() for g in p.groups if g.mesh is None]
    with ThreadPoolExecutor(3) as ex: polys = {id(g): r for (_, g), r in zip(jobs, ex.map(lambda j: polygonise(*j), jobs))}
    T2 = tick(); data = {n: build_piece(p, polys) for n, p in cr.pieces.items()}; polys.clear(); T3 = tick(); uvs, nch = layout(data, cr.tex); T4 = tick(); im, _ = bake(data, uvs, cr.tex, cr.style.look); T5 = tick()
    fx = np.array([-1, 1, 1], F)
    for l, r in cr.mirror.items(): d = data[r]; data[l] = dict(piece=d["piece"], V=d["V"] * fx, T=d["T"][:, [0, 2, 1]], N=d["N"][:, [0, 2, 1]] * fx, G=d["G"]); uvs[l] = uvs[r][:, [0, 2, 1]]
    mat = material(name + "_atlas", im, O("blend", name + "_atlas.png")); root = bpy.data.objects.new(name, None); s.collection.objects.link(root); root.empty_display_size = .5; obs, bad, tris = [], [], {}
    for n in cr.names():
        d = data[n]; me = bpy.data.meshes.new(n); me.from_pydata(d["V"].tolist(), [], d["T"].tolist()); me.update(); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uvs[n].astype(F).ravel()); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(mat); me.normals_split_custom_set(d["N"].reshape(-1, 3).tolist()); ob = bpy.data.objects.new(n, me); s.collection.objects.link(ob); ob.parent = root; obs.append(ob)
        k = tris[n] = len(me.polygons); f = edge_faults(me); z = d["V"].max(0) - d["V"].min(0); print("%-24s %5d tris  %-6s on %-16s size %.2f %.2f %.2f" % (n, k, cr.piece(n).role, cr.on(n), *z))
        if k > cr.per_mesh: bad.append("%s has %d triangles, limit %d" % (n, k, cr.per_mesh))
        if f: bad.append("%s has %d open or shared edges" % (n, f))
    V = {n: data[n]["V"] for n in cr.names()}; lo, hi, sh, more = facts(cr, V); bad += more + cr.warn; tot = sum(tris.values()); px, full = sharpness({n: (data[n]["V"], data[n]["T"], None, uvs[n]) for n in cr.names()}, cr.tex)
    if tot > cr.budget: bad.append("%d triangles, budget %d" % (tot, cr.budget))
    set_hull(cr.rig, {n: (cr.on(n), V[n]) for n in V}, {n: data[n]["T"] for n in V}); anims = cr.final_clips(); bad += cr.rig.check_limits(anims); js = record(cr, V, tris, anims, bad, dict(blenderVersion=bpy.app.version_string)); T6 = tick(); keep_version(folder, name)
    write_json(js, O("glb", name + ".json")); bpy.ops.object.select_all(action="DESELECT")
    for o in obs + [root]: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=O("glb", name + ".glb"), export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_cameras=False, export_lights=False, export_animations=False, export_skins=False, export_morph=False, export_image_format="AUTO", export_vertex_color="NONE")
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=O("blend", name + ".blend"), compress=True); T7 = tick(); S = hi - lo
    snapshot(folder)
    print("BUILT %s: %d/%d tris, %d meshes, wide %.2f long %.2f tall %.2f%s, %.0f texture pixels per stud at %d, %d patches, atlas %.0f%% used" % (name, tot, cr.budget, len(obs), S[0], S[1], hi[2], "" if sh is None else ", shoulder %.2f (%s)" % (sh, cr.size), px, cr.tex, nch, full * 100))
    if px < 24: print("   note: under 24 texture pixels per stud looks soft up close.  Give less to what is hardly seen (uv=.5), use pairs, and fewer small pieces")
    print("TIMES sculpt %.0f mesh %.0f reduce %.0f layout %.0f bake %.0f clips %.0f save %.0f, total %.0f s" % (T1, T2, T3, T4, T5, T6, T7, t[-1] - t[0]))
    for b in bad + list(getattr(cr, "hit_notes", [])): print("NOTE" if b.startswith("note") else "PROBLEM", b)
