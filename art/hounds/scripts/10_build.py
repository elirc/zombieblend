"""Build, check and export the hounds.  args: [hound ...] [draft]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hound_motion import *
from cbuild import build_creature
FOLDER = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
args = sys.argv[2:]; draft = "draft" in args; bad = []
LIM = {"alpha": 5.5}
for n in [a for a in args if a != "draft"] or list(BUILD):
    parts, J, meta = BUILD[n](); joints = hound_joints(J) if "joints" not in meta else meta["joints"]; rig = Rig(joints)
    bad += build_creature("hound_" + n, parts, joints, meta, all_motion(rig, meta), FOLDER, 512, 4500, 3000, dict(width=3.5, height=(4.0, 5.5), length=(7, 9)), draft, {n_: n_.replace("Right", "Left") for n_ in parts if n_.startswith(meta.get("mirrored", "Right"))})
if bad and not draft: sys.exit(3)
