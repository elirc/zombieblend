"""Build, check and export the giant.  args: [draft]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_motion import *
from cbuild import build_creature
FOLDER = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); draft = "draft" in sys.argv[2:]
parts, J_, meta = boss(); joints = boss_joints(); rig = Rig(joints)
bad = build_creature("boss_ottokar", parts, joints, meta, all_motion(rig), FOLDER, 1024, 15000, 3000, dict(width=7.7, height=(10, 12)), draft, {"Right" + k: "Left" + k for k in ("UpperLeg", "LowerLeg", "Foot")})
if bad and not draft: sys.exit(3)
