"""Blender side: Geo -> mesh objects, validation, export, sidecar, preview scene. (Blender 5.3)"""
import json, math, os, time
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import mm_geo

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.unit_settings.system = 'NONE'; sc.unit_settings.scale_length = 1.0
    return sc

def material(atlas, texdir):
    path = os.path.join(texdir, atlas.name + '.png'); atlas.save(path)
    img = bpy.data.images.load(path, check_existing=False); img.name = atlas.name; img.pack()
    m = bpy.data.materials.new(atlas.name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = img; nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
    bs.inputs['Metallic'].default_value = 0.0; bs.inputs['Roughness'].default_value = 0.55
    return m

def mesh_object(g, name, mat, parent, coll):
    me = bpy.data.meshes.new(name); me.from_pydata(g.v, [], g.tri)
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.array(g.uv, dtype=np.float32).reshape(-1))
    me.materials.append(mat); me.shade_smooth()
    _, _, N = mm_geo.corner_normals(g); me.normals_split_custom_set([tuple(n) for n in N.reshape(-1, 3)]); me.update()
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); ob.parent = parent
    return ob

def empty(name, loc, parent, coll, size=0.08, kind='ARROWS'):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size; e.empty_display_type = kind; e.location = loc; e.parent = parent; coll.objects.link(e); return e

def build(a, texdir, prefix=True, location=(0, 0, 0)):
    """a: asset dict from the definition modules -> (root empty, [mesh objects], [attachment empties])"""
    coll = bpy.data.collections.new(a['id']); bpy.context.scene.collection.children.link(coll)
    root = empty(a['id'] + ('_root' if not prefix and a['id'] in a['parts'] else ''), location, None, coll, 0.2, 'PLAIN_AXES'); atlas = next(iter(a['parts'].values())).atlas; mat = material(atlas, texdir)
    obs = [mesh_object(g, f"{a['id']}_{k}" if prefix else k, mat, root, coll) for k, g in a['parts'].items()]
    ats = [empty('ATT_' + k, p, root, coll) for k, p in a.get('att', {}).items()]
    return root, obs, ats

def check_mesh(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); r = dict(tris=len(bm.faces), open=sum(1 for e in bm.edges if not e.is_manifold), ngon=sum(1 for f in bm.faces if len(f.verts) != 3), zero=sum(1 for f in bm.faces if f.calc_area() < 1e-9)); vol = bm.calc_volume(signed=True); bm.free()
    if r['open'] or r['ngon'] or r['zero'] or vol <= 0: raise AssertionError(f"{ob.name}: {r} vol={vol}")
    return r['tris']

def bounds(obs):
    P = np.concatenate([np.array([tuple(v.co) for v in o.data.vertices]) for o in obs]); return P.min(0), P.max(0)

def rbx(p): return [round(float(p[0]), 4) + 0.0, round(float(p[2]), 4) + 0.0, round(-float(p[1]), 4) + 0.0]

def export(root, objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + objs: o.select_set(True)
    bpy.context.view_layer.objects.active = root; loc = root.location.copy(); root.location = (0, 0, 0); bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_materials='EXPORT', export_image_format='AUTO',
                              export_normals=True, export_texcoords=True, export_tangents=False, export_cameras=False, export_lights=False, export_extras=False)
    root.location = loc

def save_blend(path):
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)

# ---------------------------------------------------------------- previews
def flat_mat(name, col, rough=0.9, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m

def stage(sc, w=960, h=540, samples=24, world=(0.020, 0.023, 0.032), strength=1.0):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    try: sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception as e: print('denoiser', e)
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'; sc.render.use_persistent_data = True
    wd = bpy.data.worlds.new('w'); wd.use_nodes = True; bg = wd.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (*world, 1); bg.inputs[1].default_value = strength; sc.world = wd
    try: sc.view_settings.view_transform = 'Standard'
    except TypeError: pass

def light(name, loc, target, energy, size, col=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = col; o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def camera(eye, target, fov=None, ortho=None):
    d = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', d); bpy.context.scene.collection.objects.link(o); d.clip_start = 0.01
    if ortho: d.type = 'ORTHO'; d.ortho_scale = ortho
    else: d.sensor_fit = 'HORIZONTAL'; d.angle = math.radians(fov)
    o.location = eye; o.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o; return o

def shot(path):
    t = time.time(); bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True); print('render', os.path.basename(path), round(time.time() - t, 1), 's')

def figure(x, y, col=(0.10, 0.11, 0.13)):
    """5.2-stud block figure for scale"""
    m = flat_mat('figure', col); out = []
    for c, s in (((0, 0, 4.6), (1.1, 1.1, 1.15)), ((0, 0, 3.0), (2, 1, 2.0)), ((-1.5, 0, 3.0), (.95, .95, 2.0)), ((1.5, 0, 3.0), (.95, .95, 2.0)), ((-.5, 0, 1.0), (.95, .95, 2.0)), ((.5, 0, 1.0), (.95, .95, 2.0))):
        me = bpy.data.meshes.new('fig'); v = [(c[0] + sx*s[0]/2, c[1] + sy*s[1]/2, c[2] + sz*s[2]/2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(m); o = bpy.data.objects.new('fig', me); o.location = (x, y, 0); bpy.context.scene.collection.objects.link(o); out.append(o)
    return out
def plane(z, col=(0.02, 0.022, 0.028), size=80, rough=0.95):
    me = bpy.data.meshes.new('floor'); s = size; me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)]); me.materials.append(flat_mat('floor', col, rough)); o = bpy.data.objects.new('floor', me); bpy.context.scene.collection.objects.link(o); return o
