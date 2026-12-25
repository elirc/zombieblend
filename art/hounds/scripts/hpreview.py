"""DEV ONLY: python hpreview.py <hound> <out.png> <view,view> [piece,piece|all] [ppu]   views: front side back tq tq2 low top"""
import sys, time
from hound_sculpt import *
from PIL import Image
VIEWS = {"front": (0, 6), "side": (90, 4), "back": (180, 8), "tq": (-38, 14), "tq2": (40, 14), "low": (-28, -4), "top": (0, 60)}
name, dst, views = sys.argv[1:4]; only = sys.argv[4] if len(sys.argv) > 4 else "all"; ppu = float(sys.argv[5]) if len(sys.argv) > 5 else 62
t0 = time.time(); parts, J, meta = BUILD[name](); ps = [p for n, p in parts.items() if only == "all" or n in only.split(",")]
fit_all({p.name: p for p in ps}); print("fit", round(time.time() - t0, 1))
with ThreadPoolExecutor(3) as ex: list(ex.map(lambda p: prep(p, max(.028, 1.7 / ppu)), ps))
lo, hi = np.min([p.lo for p in ps], 0), np.max([p.hi for p in ps], 0); print("grids", round(time.time() - t0, 1), "bounds", lo.round(2), hi.round(2))
c = (lo + hi) / 2; ims = []
for q in views.split(","):
    y, pi = VIEWS[q]; w = abs(np.cos(np.radians(y))) * (hi - lo)[0] + abs(np.sin(np.radians(y))) * (hi - lo)[1] + .5
    ims.append(trace(ps, None, y, pi, ppu, c, int(w * ppu), int(((hi - lo)[2] + .9) * ppu), only == "all"))
h = max(i.shape[0] for i in ims); im = np.concatenate(ims, 1); Image.fromarray((im * 255).astype(np.uint8)).save(dst); print(dst, im.shape, round(time.time() - t0, 1), "s")
