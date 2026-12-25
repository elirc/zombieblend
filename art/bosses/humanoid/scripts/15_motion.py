"""Rewrites only the animations in the boss JSON (system Python, no Blender):  python 15_motion.py [out folder: writes a trial copy of the GLB + JSON there]"""
import sys, json, shutil, os, re
from boss_motion import *
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "glb", "boss_ottokar"); dst = src
if len(sys.argv) > 1: dst = os.path.join(sys.argv[1], "boss_ottokar"); shutil.copy(src + ".glb", dst + ".glb")
joints = boss_joints(); rig = Rig(joints); js = json.load(open(src + ".json"))
assert len(sys.argv) > 1 or [q["position"] for q in js["joints"]] == [q["pos"] for q in joints], "joints changed: rebuild in Blender"
js["animations"] = all_motion(rig); js["joints"] = [dict(name=q["name"], parent=q["parent"], part=q["part"], position=q["pos"], limitsDegrees={k: list(a) for k, a in q["limits"].items()}) for q in joints]
bad = rig.check_limits(js["animations"]); print("limits:", bad or "ok"); s = json.dumps(js, indent=1)
open(dst + ".json", "w").write(re.sub(r"\[\s+((?:-?[\d.e-]+,?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)).strip() + "]", s)); sys.exit(1 if bad else 0)
