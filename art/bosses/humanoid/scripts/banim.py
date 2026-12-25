"""DEV ONLY contact sheets by sphere tracing: python banim.py <out prefix> <anim:frames:yaw>[,...] [ppu] [cols]"""
import sys
from boss_motion import *
from PIL import Image
dst, jobs = sys.argv[1:3]; ppu = float(sys.argv[3]) if len(sys.argv) > 3 else 16; cols = int(sys.argv[4]) if len(sys.argv) > 4 else 4
parts, J_, meta = boss(); rig = Rig(boss_joints()); AA = all_motion(rig); print("limits:", rig.check_limits(AA) or "ok"); ps = list(fit_all(parts).values())
with ThreadPoolExecutor(3) as ex: list(ex.map(lambda p: prep(p, .10), ps))
for j in jobs.split(","):
    an, n, yaw = j.split(":"); n = int(n); A = AA[an]; ims = []
    for i in range(n):
        t = A["length"] * i / (n if A["loop"] else n - 1); pose, root = sample(A, t); W = rig.solve(pose, root); ims.append(trace(ps, W, float(yaw), 8, ppu, (0, 1.0, 6.0), int(18 * ppu), int(15 * ppu), True, A.get("groundSpeed", 0) * t))
    rows = [np.concatenate(ims[i:i + cols] + [np.zeros_like(ims[0])] * (cols - len(ims[i:i + cols])), 1) for i in range(0, n, cols)]; f = dst + "_" + an + ".png"; Image.fromarray((np.concatenate(rows, 0) * 255).astype(np.uint8)).save(f); print(f)
