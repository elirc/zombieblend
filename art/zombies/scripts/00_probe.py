"""Pipeline probe: version, modules, GLB export, one tiny Cycles CPU frame."""
import bpy, os, sys, time, importlib, tempfile
here = os.path.dirname(os.path.abspath(__file__)); logs = os.path.join(os.path.dirname(here), "logs")
print(bpy.app.version_string, sys.version)
for m in ("numpy", "openvdb", "pyopenvdb", "PIL", "scipy"):
    try:
        mod = importlib.import_module(m); print(m, "OK", getattr(mod, "__version__", ""))
    except Exception as e: print(m, "missing", e)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=1); cube = bpy.context.object
mat = bpy.data.materials.new("m"); print("use_nodes", mat.use_nodes)
try: mat.use_nodes = True
except Exception as e: print(e)
print([n.bl_idname for n in mat.node_tree.nodes])
b = mat.node_tree.nodes.get("Principled BSDF"); print([s.name for s in b.inputs] if b else "no bsdf")
cube.data.materials.append(mat)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
print("smart", bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02))
print("pack props", [p.identifier for p in bpy.ops.uv.pack_islands.get_rna_type().properties])
bpy.ops.object.mode_set(mode="OBJECT")
print("mesh custom normals", hasattr(cube.data, "normals_split_custom_set"), [d for d in dir(cube.data) if "normal" in d or "smooth" in d])
md = cube.modifiers.new("d", "DECIMATE"); print("decimate", [p.identifier for p in md.bl_rna.properties]); cube.modifiers.clear()
t = time.time(); bpy.ops.export_scene.gltf(filepath=os.path.join(logs, "probe.glb"), export_format="GLB", export_yup=True); print("glb", time.time() - t)
print("gltf props", [p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties])
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 8
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.location = (0, -4, 0); cam.rotation_euler = (1.5708, 0, 0); sc.camera = cam
l = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT")); l.data.energy = 300; l.location = (2, -3, 3); sc.collection.objects.link(l)
sc.render.resolution_x, sc.render.resolution_y = 96, 54
sc.render.filepath = os.path.join(logs, "probe.png")
print("view transforms", sc.view_settings.view_transform, sc.view_settings.look, "denoise", sc.cycles.use_denoising)
t = time.time(); bpy.ops.render.render(write_still=True); print("render", time.time() - t)
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"; t = time.time(); bpy.ops.render.render(write_still=True); print("denoised render", time.time() - t)
except Exception as e: print("denoise fail", e)
