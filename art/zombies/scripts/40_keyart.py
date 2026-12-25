"""Key art: the three zombies shambling out of the fog under one warm bulb.  args: [samples] [final]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zstage import *
import random
t0 = time.time()
smp = int(sys.argv[2]) if len(sys.argv) > 2 else 24
s = scene(960, 540, smp); s.cycles.max_bounces = 4; s.cycles.volume_bounces = 0; s.cycles.volume_max_steps = 64
wn = s.world.node_tree; wn.nodes["Background"].inputs[0].default_value = (.008, .015, .030, 1); wn.nodes["Background"].inputs[1].default_value = .40
rnd = random.Random(5)

# --- fog box
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -20.6, 9)); fog = bpy.context.object; fog.scale = (90, 42, 20.0)
fm = bpy.data.materials.new("fog"); nt = fm.node_tree; nt.nodes.clear()
o_ = nt.nodes.new("ShaderNodeOutputMaterial"); vs = nt.nodes.new("ShaderNodeVolumeScatter"); vs.inputs["Density"].default_value = .036; vs.inputs["Color"].default_value = (.72, .84, 1, 1); vs.inputs["Anisotropy"].default_value = .25
nt.links.new(vs.outputs[0], o_.inputs["Volume"]); fog.data.materials.append(fm)

# --- wet dirt
gm = bpy.data.materials.new("ground"); nt = gm.node_tree; b = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = .42; n1.inputs["Detail"].default_value = 3
n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 3.2; n2.inputs["Detail"].default_value = 4
r1 = nt.nodes.new("ShaderNodeMapRange"); r1.inputs["From Min"].default_value = .44; r1.inputs["From Max"].default_value = .56; r1.inputs["To Min"].default_value = .10; r1.inputs["To Max"].default_value = .85
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .55; bp.inputs["Distance"].default_value = .12
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n2.inputs["Vector"]); nt.links.new(n1.outputs[0], r1.inputs["Value"]); nt.links.new(r1.outputs[0], b.inputs["Roughness"])
nt.links.new(n2.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); b.inputs["Base Color"].default_value = (.040, .034, .030, 1)
plane(120, (0, -20, 0), gm)


def rod(a, b, r, m, n=8):
    a, b = Vector(a), Vector(b); bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=(b - a).length, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler(); o.data.materials.append(m); return o


def ball(p, r, m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=r, location=p); o = bpy.context.object; o.data.materials.append(m); return o


dark = simple_mat("dark", (.035, .032, .032)); wood = simple_mat("wood", (.095, .060, .038)); red = simple_mat("tentred", (.20, .035, .028)); cream = simple_mat("tentcream", (.30, .26, .19))
warm = simple_mat("bulb", (1, .7, .35), emit=(1, .60, .24), strength=26); hot = simple_mat("bulbhot", (1, .8, .5), emit=(1, .68, .32), strength=70); dead = simple_mat("deadbulb", (.05, .045, .04), .3)

# --- striped tent, ferris wheel and midway arch in the murk
def tent(x, y, r, h, top):
    n = 20; V, F_, mi = [], [], []
    for i in range(n):
        a = 2 * np.pi * i / n; V += [(x + r * np.cos(a), y + r * np.sin(a), 0), (x + r * np.cos(a), y + r * np.sin(a), h), (x + r * 1.08 * np.cos(a), y + r * 1.08 * np.sin(a), h - .35)]
    V.append((x, y, top))
    for i in range(n):
        j = (i + 1) % n; F_ += [(3 * i, 3 * j, 3 * j + 1, 3 * i + 1), (3 * i + 1, 3 * j + 1, 3 * n), (3 * i + 2, 3 * j + 2, 3 * j + 1, 3 * i + 1)]; mi += [i % 2] * 3
    me = bpy.data.meshes.new("tent"); me.from_pydata(V, [], F_); me.materials.append(red); me.materials.append(cream); me.polygons.foreach_set("material_index", mi)
    s.collection.objects.link(bpy.data.objects.new("tent", me))
tent(13.5, -15, 8.0, 5.2, 12.5)
wc = Vector((-13.5, -21, 10.2)); R0 = 8.2
bpy.ops.mesh.primitive_torus_add(major_radius=R0, minor_radius=.16, major_segments=40, minor_segments=5, location=wc, rotation=(np.pi / 2, 0, .30)); bpy.context.object.data.materials.append(dark)
bpy.ops.mesh.primitive_torus_add(major_radius=R0 * .62, minor_radius=.10, major_segments=32, minor_segments=5, location=wc, rotation=(np.pi / 2, 0, .30)); bpy.context.object.data.materials.append(dark)
for i in range(12):
    a = 2 * np.pi * i / 12 + .1; d = Vector((np.cos(a) * np.cos(.30), np.cos(a) * np.sin(.30), np.sin(a)))
    rod(wc, wc + d * R0, .07, dark, 5); ball(wc + d * R0 * .98, .17, warm if i in (1, 2, 5, 9) else dead)
    bpy.ops.mesh.primitive_cube_add(size=1.25, location=wc + d * (R0 + .1) - Vector((0, 0, .9))); bpy.context.object.data.materials.append(dark)
for sx in (-1, 1): rod(wc, (wc.x + sx * 4.6, wc.y, 0), .22, dark, 6)
sg = Vector((0, -6.5, 10.35)); tilt = -.045
for sx in (-1, 1): rod((sx * 6.6, -6.5, 0), (sx * 6.6, -6.5, 11.6), .24, wood, 6)
bpy.ops.mesh.primitive_cube_add(size=1, location=sg); bd = bpy.context.object; bd.scale = (13.6, .25, 2.1); bd.rotation_euler = (0, tilt, 0); bd.data.materials.append(wood)
cu = bpy.data.curves.new("title", "FONT"); cu.body = "MIDNIGHT MIDWAY"; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = 1.52; cu.extrude = .06; cu.offset = .018
tx = bpy.data.objects.new("title", cu); s.collection.objects.link(tx); tx.location = sg + Vector((0, .20, 0)); tx.rotation_euler = (np.pi / 2, tilt, np.pi); tx.scale = (.86, 1.08, 1)
cu.materials.append(simple_mat("paint", (.62, .42, .16), .7, emit=(.85, .42, .12), strength=.16))
for i in range(27):
    x = -6.5 + 13 * i / 26
    for z in (1.16, -1.16):
        if rnd.random() < .55: ball(sg + Vector((x, .16, z - x * tilt * -1)), .085, warm if rnd.random() < .60 else dead)

# --- bulb strings and the one good lamp
def string(a, b, sag, n, lit):
    a, b = Vector(a), Vector(b); pr = a
    for i in range(1, n + 1):
        t = i / n; p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))); rod(pr, p, .018, dark, 4); pr = p
        if i < n: ball(p - Vector((0, 0, .13)), .10, warm if rnd.random() < lit else dead)
string((10, 5.5, 9.0), (6.6, -6.5, 11.3), 1.5, 11, .45); string((-10.5, 5, 8.8), (-6.6, -6.5, 11.3), 1.6, 11, .40)
L0 = Vector((3.55, 5.0, 6.75))
rod(L0 + Vector((0, 0, .35)), L0 + Vector((-.15, -.3, 5)), .022, dark, 4); ball(L0, .15, hot)
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=.62, radius2=.12, depth=.36, end_fill_type="NOTHING", location=L0 + Vector((0, 0, .26))); sh = bpy.context.object; sh.data.materials.append(dark); sh.rotation_euler = (.12, .1, 0)
lamp("SPOT", tuple(L0 - Vector((0, 0, .18))), (1.2, 4.6, 0), 1500, (1, .60, .28), .16, spot_size=2.5, spot_blend=.6)
lamp("AREA", (4.6, 14.0, 7.4), (0, 4.0, 3.6), 900, (1, .66, .38), 1.6)                 # warm booth light on the faces
lamp("AREA", (-8.0, 13.0, 3.0), (-1, 4.0, 3.2), 170, (.42, .62, 1.0), 3.0)            # faint cold fill
lamp("SPOT", (9.5, -9, 10.5), (0, 3.5, 3), 3400, (.38, .60, 1.0), .9, spot_size=1.1, spot_blend=.8)       # moon rim
lamp("SPOT", (-10.5, -7, 9.5), (-1, 3.5, 3), 2700, (.36, .62, .95), .9, spot_size=1.1, spot_blend=.8)
lamp("AREA", (0, -17, 5), (0, 0, 4), 620, (.40, .58, .85), 12.0)                     # fog glow that cuts the silhouettes

# --- the cast
load("clown", (-.15, 5.3, 0), yaw=-3, pose=POSES["clown"], ground=True)
load("carny", (4.35, 2.6, 0), yaw=16, pose=POSES["carny"], ground=True)
load("patron", (-4.3, 3.0, 0), yaw=-14, pose=POSES["patron"], ground=True)
for v_, x, y, yaw, p in (("carny", 1.9, -3.2, 6, "patron"), ("patron", -7.4, -3.6, -20, "carny"), ("clown", -1.9, -5.2, 5, "patron"), ("patron", 7.6, -4.4, 24, "clown"), ("carny", -4.9, -9.5, -8, "clown"), ("clown", 4.8, -10.0, 12, "carny")):
    load(v_, (x, y, 0), yaw=yaw, pose=POSES[p], ground=True)
camera((-.7, 16.6, 1.9), (0, 2.0, 4.05), 33.5)
s.view_settings.exposure = .1
print("setup", round(time.time() - t0, 1))
s.render.filepath = out("previews", "keyart.png"); bpy.ops.render.render(write_still=True)
print("render", round(time.time() - t0, 1))
if "final" in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=out("blend", "keyart.blend"), compress=True)
