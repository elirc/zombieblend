import bpy, os, sys, time, tempfile
t0=time.time()
print(bpy.app.version_string, sys.version)
out=sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
me=bpy.data.meshes.new("probe"); 
me.from_pydata([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
ob=bpy.data.objects.new("probe",me); bpy.context.scene.collection.objects.link(ob)
print("shade", [a for a in dir(me) if "sharp" in a or "smooth" in a or "normals" in a])
print("attrs", [(a.name,a.data_type,a.domain) for a in me.attributes])
e=bpy.data.objects.new("ATT_x",None); bpy.context.scene.collection.objects.link(e); e.location=(1,2,3)
sc=bpy.context.scene
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); cam.location=(6,-6,5); cam.rotation_euler=(1.0,0,0.785); sc.camera=cam
l=bpy.data.objects.new("l",bpy.data.lights.new("l","SUN")); sc.collection.objects.link(l)
bpy.ops.export_scene.gltf(filepath=os.path.join(out,"probe.glb"),export_format="GLB",export_yup=True)
print("export",os.path.getsize(os.path.join(out,"probe.glb")),time.time()-t0)
sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.cycles.samples=8; sc.render.resolution_x=160; sc.render.resolution_y=90
print("denoisers", [i.identifier for i in sc.cycles.bl_rna.properties["denoiser"].enum_items] , sc.cycles.use_denoising)
print("view", [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items])
sc.render.filepath=os.path.join(out,"probe.png"); bpy.ops.render.render(write_still=True)
print("render",os.path.getsize(sc.render.filepath),time.time()-t0)
p=bpy.ops.export_scene.gltf.get_rna_type().properties
print("gltf", [k for k in p.keys()])
