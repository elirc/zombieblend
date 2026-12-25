"""DEV ONLY contact sheet by sphere tracing: python hanim.py <hound> <anim> <out.png> [frames] [yaw] [ppu] [cols]"""
import sys, time
from hound_motion import *
from PIL import Image
name, an, dst = sys.argv[1:4]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 8; yaw = float(sys.argv[5]) if len(sys.argv) > 5 else 90; ppu = float(sys.argv[6]) if len(sys.argv) > 6 else 30; cols = int(sys.argv[7]) if len(sys.argv) > 7 else 4
parts, J, meta = BUILD[name](); rig = Rig(hound_joints(J)); A = all_motion(rig, meta); print("limits:", rig.check_limits(A) or "ok"); A = A[an]
ps = list(fit_all(parts).values())
with ThreadPoolExecutor(3) as ex: list(ex.map(lambda p: prep(p, .055), ps))
ims = []
for i in range(n):
    t = A["length"] * i / (n if A["loop"] else n - 1); pose, root = sample(A, t); W = rig.solve(pose, root)
    im = trace(ps, W, yaw, 8, ppu, (0, .6, 2.6), int(10.5 * ppu), int(6.8 * ppu), True, A.get("groundSpeed", 0) * t); ims.append(im)
rows = [np.concatenate(ims[i:i + cols] + [np.zeros_like(ims[0])] * (cols - len(ims[i:i + cols])), 1) for i in range(0, n, cols)]
Image.fromarray((np.concatenate(rows, 0) * 255).astype(np.uint8)).save(dst); print(dst)
