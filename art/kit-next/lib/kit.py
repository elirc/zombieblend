"""Everything an asset script needs:  from kit import *
Sculpting (sdf), paints (paint), rigs (rig), Creature, the modules mesh, shapes, motion and styles, and Python's math."""
import math
from creature import *
import mesh, shapes, motion, styles
from motion import curve as key, bump, ease, tracks, bake


VERSION = "waves 7 to 10"                                                                       # change it when the kit changes; it is written into every JSON
KIT = os.path.dirname(os.path.abspath(__file__))


def fingerprint():
    """Short hash of the kit's own files, so a model can be matched with the copy of the kit that made it (art/kit-versions)."""
    import hashlib
    return hashlib.sha1(b"".join(open(os.path.join(KIT, d, n), "rb").read().replace(b"\r\n", b"\n") for d in ("", "styles") for n in sorted(os.listdir(os.path.join(KIT, d))) if n.endswith(".py"))).hexdigest()[:10]


def sources(folder):
    """Every script this creature is made from: all .py files in scripts/, and the modules it imported from outside the kit (helpers shared by a wave).  -> {file name: path}"""
    d = os.path.join(folder, "scripts"); out = {n: os.path.join(d, n) for n in sorted(os.listdir(d)) if n.endswith(".py")} if os.path.isdir(d) else {}; art = os.path.dirname(os.path.dirname(KIT)); low = lambda p: os.path.normcase(os.path.abspath(p))
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if f and f.endswith(".py") and low(f).startswith(low(art) + os.sep) and not low(f).startswith(low(KIT) + os.sep): out.setdefault(os.path.basename(f), os.path.abspath(f))
    return out


def snapshot(folder):
    """blend/source/: the scripts that built the model that is in glb/ now.  scripts/ may already have moved on when that model is put aside."""
    import shutil
    d = os.path.join(folder, "blend", "source"); os.makedirs(d, exist_ok=True); src = sources(folder)
    for n in os.listdir(d):
        if n.endswith(".py") and n not in src: os.remove(os.path.join(d, n))
    for n, p in src.items(): shutil.copy2(p, os.path.join(d, n))
    open(os.path.join(d, "KIT.txt"), "w", newline="\n").write("kit %s, fingerprint %s\n" % (VERSION, fingerprint()))


def load_asset(folder):
    """Runs <folder>/scripts/sculpt.py and returns its creature."""
    import importlib.util
    p = os.path.join(folder, "scripts", "sculpt.py"); assert os.path.isfile(p), "there is no %s" % p; d = os.path.dirname(p)
    [sys.path.append(q) for q in (d, os.path.dirname(os.path.abspath(folder))) if q not in sys.path]      # helpers beside the script, and modules shared by the wave
    s = importlib.util.spec_from_file_location("asset_sculpt", p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); cr = m.make(); assert isinstance(cr, Creature), "make() in sculpt.py must return the Creature"; cr.id = os.path.basename(os.path.normpath(folder)); return cr


def facts(cr, V):
    """Sizes and rule problems from the finished vertices {mesh: (n, 3) in Blender axes}."""
    A = np.concatenate(list(V.values())); lo, hi = A.min(0), A.max(0); S = hi - lo; bad = []; sh = None
    if abs(lo[2]) > .02: bad.append("lowest point is at z = %.3f, it must be 0 (sculpt feet a little below 0 and they are cut flat; move meshes by hand)" % lo[2])
    if cr.kind == "dog":
        y = [cr.rig.at(l["up"])[1] for l in cr.rig.legs if "Front" in l["name"]] or [cr.rig.size["chest_y"]]; g = max(cr.pieces["Chest"].groups, key=lambda q: q.area); z = np.arange(g.hi[2] + .1, 0, -.02, dtype=F); sh = 0.0; a, b = CLASS[cr.size]      # top of the largest chest shape above the front legs: spikes and riders do not count
        for d in (-.06, 0, .06): i = np.nonzero(g.sdf(np.stack([z * 0, z * 0 + F(np.mean(y) + d * cr.rig.H), z], 1)) < 0)[0]; sh = max(sh, float(z[i[0]]) if len(i) else 0.0)
        if not a - .1 <= sh <= b + .1: bad.append("shoulder height %.2f is outside class %s (%g to %g)" % (sh, cr.size, a, b))
        if cr.size != "XL" and (S[0] > 3.5 or hi[2] > 6.5): bad.append("%.2f wide, %.2f tall: size %s must fit 3.5 x 6.5%s" % (S[0], hi[2], cr.size, " (make the rig width %.2f times what it is now, or trim what sticks out)" % (3.46 / S[0]) if S[0] > 3.5 else ""))
    else:
        if S[0] > 9: bad.append("%.2f wide, the limit for bosses is 9" % S[0])
        if not 9 <= hi[2] <= 14: bad.append("%.2f tall, bosses are 9 to 14" % hi[2])
        if not any(cr.piece(n).weak for n in cr.names()): bad.append("no weak spot: add a Weak_<name> part")
    if abs(lo[0] + hi[0]) > .16 * S[0]: bad.append("note: not centred on x = 0 (%.2f to %.2f); fine if one side carries something" % (lo[0], hi[0]))
    if not cr.asym: bad.append("no orientation feature: Creature(..., asym=\"...\") must name something that is only on one side")
    return lo, hi, sh, bad


def record(cr, V, tris, anims, bad, extra):
    """The JSON sidecar."""
    r4 = lambda a: [round(float(x), 4) + 0.0 for x in a]; lo, hi, sh, _ = facts(cr, V); S = hi - lo; rig = cr.rig; info = {}
    for n in cr.names():
        p = cr.piece(n); a, b = V[n].min(0), V[n].max(0); c, s = (a + b) / 2, b - a; info[n] = dict(role=p.role, ridesOn=cr.on(n), breakable=p.role == "armor", weakSpot=bool(p.weak), glow=bool(p.glow), triangles=tris[n], min=r4(a), max=r4(b), centerRoblox=r4((c[0], c[2], -c[1])), sizeRoblox=r4((s[0], s[2], s[1])))
        if p.note: info[n]["note"] = p.note
    s = cr.style; hexs = lambda a: "#%02x%02x%02x" % tuple(int(round(float(x) * 255)) for x in np.clip(a, 0, 1)); g = s.pal.get("mid", "#ff9a2e")
    return dict(asset=cr.id, title=cr.title, kind=cr.kind, style=s.name, sizeClass=cr.size, shoulderHeight=None if sh is None else round(sh, 2), **extra, kit=dict(version=VERSION, fingerprint=fingerprint()), units="1 unit = 1 stud", axes="Blender: +Z up, faces +Y, left = -X. Roblox = (x, z, -y), so it faces -Z.",
                totalTriangles=sum(tris.values()), overallSizeRoblox=r4((S[0], S[2], S[1])), boundsMinBlender=r4(lo), boundsMaxBlender=r4(hi), texture=dict(file="embedded in the GLB", size=[cr.tex, cr.tex], kind="atlas, base colour only, shared by every mesh"), glowColorSRGB=g if isinstance(g, str) else hexs(g), orientationCheck=cr.asym, notes=cr.notes, problems=bad,
                weakSpots=[n for n in info if info[n]["weakSpot"]], feet=[l["part"] for l in rig.legs], **({"alsoStands": [p for p in rig.stands if p in rig.parts]} if getattr(rig, "stands", None) else {}), wheels=[dict(part=w["part"], joint=w["joint"], radius=round(float(w["radius"]), 4)) for w in rig.wheels], heads=[rig.j[h["head"]]["part"] for h in rig.heads if h["head"]], mayTouch=[list(p) for p in cr.touches], meshes=info,
                joints=[dict(name=n, parent=rig.j[n]["parent"], part=rig.j[n]["part"], position=r4(rig.j[n]["pos"]), limitsDegrees={k: list(map(float, a)) for k, a in rig.j[n]["limits"].items()}, overlapRadius=round(rig.j[n]["r"], 3), open=bool(rig.j[n]["open"]), swings=bool(rig.j[n]["dangle"])) for n in rig.order],
                playback=dict(angles="degrees, CFrame.Angles(rx, ry, rz) order (R = Rx * Ry * Rz), Roblox axes, relative to the rest pose (every part at identity)", formula="world(part) = world(parent part) * CFrame.new(joint) * CFrame.Angles(rx, ry, rz) * CFrame.new(-joint); joint = joints[].position, in the asset's own space (origin on the ground at the centre)",
                              root="root.position (studs) and root.rotation (degrees) go into the first joint, on top of the creature's movement", interpolation="linear between the entries of times (seconds)", riders="meshes whose ridesOn is another part copy that part's CFrame", speed="walk: planted feet move back at groundSpeed studs/s, so play at rate = actualSpeed / groundSpeed"),
                preview={k: a for k, a in cr.hero.items()}, animations=anims)


def write_json(js, path):
    """Readable JSON: indented, but number lists stay on one line."""
    import json, re
    s = json.dumps(js, indent=1); s = re.sub(r"\[\s+((?:-?[\d.e-]+,?\s*)+)\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)).strip() + "]", s); s = re.sub(r"\[\s+(\[[^\[\]]*\](?:,\s+\[[^\[\]]*\])*)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)) + "]", s); json.loads(s); open(path, "w", encoding="utf-8", newline="\n").write(s)


def keep_version(folder, name):
    """Copies the current model, its hero picture and every script that built it to versions/vN before anything replaces them.  Never overwrites a version."""
    import shutil
    if not os.path.isfile(os.path.join(folder, "glb", name + ".glb")): return
    base = os.path.join(folder, "versions"); n = 1
    while os.path.exists(os.path.join(base, "v%d" % n)): n += 1
    d = os.path.join(base, "v%d" % n); os.makedirs(os.path.join(d, "scripts"))
    for p in ("glb/%s.glb" % name, "glb/%s.json" % name, "blend/%s.blend" % name, "previews/hero.png"):
        q = os.path.join(folder, p)
        if os.path.isfile(q): shutil.copy2(q, d)
    src = os.path.join(folder, "blend", "source"); own = os.path.isfile(os.path.join(src, "sculpt.py")); files = {q: os.path.join(src, q) for q in os.listdir(src)} if own else sources(folder)
    for q, p in files.items(): shutil.copy2(p, os.path.join(d, "scripts", q))
    if not own: open(os.path.join(d, "scripts", "KIT.txt"), "w", newline="\n").write("These are the scripts as they were when this version was put aside.  The model came from an older kit that did not keep its own copy, so they may be newer than the model.\n")
    print("kept the previous model in versions/v%d with %d scripts%s" % (n, len([q for q in files if q.endswith(".py")]), "" if own else " (as they are now: the older build did not keep its own)"))
