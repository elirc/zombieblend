"""Previews from the exported GLB + JSON.  args: hero hero2 front side back broken walk slam slamfront stagger collapse size"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); ART_ = os.path.abspath(os.path.join(ROOT, "..", "..")); sys.path.insert(0, os.path.join(ART_, "zombies", "scripts"))
from cstage import *
TMP = tempfile.mkdtemp(prefix="boss_"); GLB = os.path.join(ROOT, "glb", "boss_ottokar.glb"); V = {"front": 0, "side": 90, "back": 180}
SLAM = [0, 1.05, 1.8, 2.4, 3.0, 3.13, 3.26, 3.9, 4.7]
SH = dict(size=(320, 270), span=17.5, ctr=(0, 1.0, 6.4), k=2.6)


def figure(x, y=0):
    """Plain 5-stud player stand-in."""
    m = simple_mat("player", (.42, .47, .55)); B = [((0, 0, 2.9), (2, 1, 2)), ((-1.5, 0, 2.9), (.96, .96, 2)), ((1.5, 0, 2.9), (.96, .96, 2)), ((-.5, 0, .95), (.96, .96, 1.9)), ((.5, 0, .95), (.96, .96, 1.9)), ((0, 0, 4.45), (1.1, 1.1, 1.1))]
    for c, s in B:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + c[0], y + c[1], c[2])); o = bpy.context.object; o.scale = s; o.data.materials.append(m); b = o.modifiers.new("b", "BEVEL"); b.width = .08; b.segments = 2


def size(path):
    s = scene(960, 540, 28); f = simple_mat("floor", (.050, .056, .066)); plane(160, (0, 0, 0), f); tiles(.004, (.050, .056, .066), (.070, .077, .090)); plane(160, (0, -14, 0), f, (90, 0, 0))
    L = rig_lights(2.6, (0, 0, 0)); light(L, 2.2); lamp("SPOT", (0, -3, 16), (0, -14, 7), 3800, (.40, .56, .80), 3.0, spot_size=2.7, spot_blend=1.0)
    c = Creature(GLB); c.place(at=(8.6, -1.0, 0), yaw=14)
    for n, x, y, w in (("hound_cinderjowl", -12.4, 1.8, -50), ("hound_stakejaw", -5.8, 1.0, -42), ("hound_doublebill", 1.0, .6, -36)):
        h = Creature(os.path.join(ART_, "hounds", "glb", n + ".glb")); h.place(at=(x, y, 0), yaw=w)
    load("carny", (14.2, 1.5, 0), yaw=16, pose=POSES["carny"]); figure(-17.0, 2.2)
    m = simple_mat("bar", (.6, .55, .4), emit=(1, .8, .45), strength=.6)
    for i in range(12):                                             # height marks every stud, longer every fifth
        for x in (-19.8,): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, -1.0, i + 1)); o = bpy.context.object; o.scale = (.9 if (i + 1) % 5 == 0 else .4, .05, .05); o.data.materials.append(m)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-19.8, -1.0, 6)); o = bpy.context.object; o.scale = (.05, .05, 12); o.data.materials.append(m)
    camera((-1.6, 52, 7.0), (-2.6, 0, 5.4), 42); shot(path)


for w in sys.argv[2:]:
    dst = os.path.join(ROOT, "previews", "boss_ottokar_%s.png" % w if w != "size" else "size_comparison.png"); t0 = time.time(); P_ = dict(k=2.6, backdrop=-16)
    if w in V: portrait(GLB, dst, V[w], size=(620, 540), dist=44, look=(0, -.6 if w == "side" else 0, 5.5), lens=100, height=6.5, **P_)
    elif w == "hero": portrait(GLB, dst, -34, "walk", .42, size=(840, 540), dist=34, look=(.5, 0, 5.35), lens=62, height=2.4, **P_)
    elif w == "hero2": portrait(GLB, dst, -24, "windUpSlam", 2.9, size=(720, 540), dist=36, look=(0, 0, 7.4), lens=62, height=2.2, **P_)
    elif w == "broken": portrait(GLB, dst, -20, "stagger", 1.9, size=(720, 540), dist=30, look=(0, 0, 5.2), lens=70, height=5.0, hide=[n for n, q in json.load(open(GLB[:-4] + ".json"))["meshes"].items() if n.startswith("Armor_") or q.get("breaksWith", "").startswith("Armor_")], **P_)
    elif w == "walk": sheet(GLB, "walk", [1.7 * i / 9 for i in range(9)], dst, TMP, **{**SH, "span": 15, "ctr": (0, -.3, 5.6)})
    elif w == "slam": sheet(GLB, "windUpSlam", SLAM, dst, TMP, **{**SH, "span": 24, "ctr": (0, 2.2, 7.6)})
    elif w == "slamfront": sheet(GLB, "windUpSlam", SLAM, dst, TMP, yaw=-28, **{**SH, "span": 24, "ctr": (0, 1.2, 7.8)})
    elif w == "stagger": sheet(GLB, "stagger", [0, .18, .45, .8, 1.1, 1.6, 2.4, 3.0, 3.5], dst, TMP, yaw=40, **{**SH, "ctr": (0, 0, 6.0)})
    elif w == "collapse": sheet(GLB, "collapse", [0, .5, .95, 1.4, 1.75, 2.1, 2.6, 3.0, 4.6], dst, TMP, yaw=40, **{**SH, "ctr": (0, 0, 5.6)})
    elif w == "size": size(dst)
    print(dst, "%.1f s" % (time.time() - t0))
