"""Previews from the exported GLB + JSON.  args: <hound>:<hero|front|side|back|top|walk|walkfront|bite|bitefront|howl|death>[,...]"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.join(ROOT, "..", "zombies", "scripts"))
from cstage import *
TMP = tempfile.mkdtemp(prefix="hound_")
P = lambda *a: os.path.join(ROOT, *a)
V = {"front": 0, "side": 90, "side2": -90, "back": 180}
UP = {"doublebill": .45}                                             # taller dogs: raise and pull back the camera
for a in sys.argv[2:]:
    n, vs = a.split(":"); glb = P("glb", "hound_%s.glb" % n)
    up = UP.get(n, 0)
    for w in vs.split(","):
        dst = P("previews", "hound_%s_%s.png" % (n, w)); t0 = time.time()
        if w in V: portrait(glb, dst, V[w], size=(720, 480), look=(0, .3 if w == "side" else 0, 2.3 + up), lens=(62 if "side" in w else 80) * (1 - .22 * up))
        elif w == "hero": portrait(glb, dst, -38, "walk", .10, size=(840, 540), dist=18, look=(0, .25, 2.3 + up), lens=64 * (1 - .22 * up), height=2.6)
        elif w == "hero2": portrait(glb, dst, -28, "lungeBite", 1.02, size=(840, 540), dist=17, look=(0, 0, 2.2), lens=74, height=1.7)
        elif w == "top": portrait(glb, dst, -30, size=(720, 540), dist=12, look=(0, 0, 2.3), lens=62, height=13)
        elif w == "walk": sheet(glb, "walk", [1.3 * i / 9 for i in range(9)], dst, TMP)
        elif w == "walkfront": sheet(glb, "walk", [1.3 * i / 9 for i in range(9)], dst, TMP, yaw=22, span=7.5, ctr=(0, .2, 2.3))
        elif w == "bite": sheet(glb, "lungeBite", [0, .5, 1.05, 1.18, 1.26, 1.32, 1.42, 1.9, 2.4], dst, TMP, span=11, ctr=(0, 1.1, 2.4))
        elif w == "bitefront": sheet(glb, "lungeBite", [0, .5, 1.05, 1.18, 1.26, 1.32, 1.42, 1.9, 2.4], dst, TMP, yaw=35, span=9, ctr=(0, .8, 2.3))
        elif w == "howl": sheet(glb, "howl", [0, .4, .8, 1.25, 1.8, 2.6, 2.9, 3.2, 3.6], dst, TMP, span=10.5, ctr=(0, .3, 2.7))
        elif w == "death": sheet(glb, "death", [0, .3, .65, 1.0, 1.3, 1.6, 1.9, 2.2, 3.0], dst, TMP, yaw=60, span=10.5, ctr=(0, .3, 2.0))
        print(dst, "%.1f s" % (time.time() - t0))
