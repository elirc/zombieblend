"""Rewrites only the animations in a hound's JSON (system Python, no Blender):  python 15_motion.py <hound> [out folder: writes a trial copy of the GLB + JSON there]"""
import sys, json, shutil, os
from hound_motion import *
n = sys.argv[1]; src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "glb", "hound_" + n); dst = src
if len(sys.argv) > 2: dst = os.path.join(sys.argv[2], "hound_" + n); shutil.copy(src + ".glb", dst + ".glb")
_, J, meta = BUILD[n](); joints = meta.get("joints") or hound_joints(J); rig = Rig(joints); js = json.load(open(src + ".json"))
assert len(sys.argv) > 2 or [q["position"] for q in js["joints"]] == [q["pos"] for q in joints], "joints changed: rebuild in Blender"
js["animations"] = all_motion(rig, meta); bad = rig.check_limits(js["animations"]); print("limits:", bad or "ok"); json.dump(js, open(dst + ".json", "w"))
import re
s = json.dumps(js, indent=1); open(dst + ".json", "w").write(re.sub(r"\[\s+((?:-?[\d.e-]+,?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)).strip() + "]", s)); sys.exit(1 if bad else 0)
