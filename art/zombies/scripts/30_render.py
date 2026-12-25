"""Previews from the exported GLB files.  args: <job> ...   job = variant:view[,view] | lineup | heads"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zlib_common import *
from zstage import *
for job in sys.argv[2:]:
    t = time.time()
    v_, _, views = job.partition(":")
    if v_ == "lineup":
        lineup(out("previews", "lineup.png"))
    elif v_ == "lineup4":
        lineup(out("previews", "lineup_with_strongman.png"), VARIANTS + ["strongman"])
    elif v_ == "heads":
        heads(out("previews", "heads.png"))
    else:
        for view in views.split(","):
            single(v_, view, out("previews", "%s_%s.png" % (v_, view)))
    print(job, round(time.time() - t, 1), "s")
