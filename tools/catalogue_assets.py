"""Lists every finished model under art/ in art/CATALOGUE.md and reports any that lack a .blend, .glb or preview.
usage: python tools/catalogue_assets.py"""
import os, time
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art"); rows = []; missing = []
SKIP = {"versions", "logs", "scripts", "kit", "kit-next", "kit-versions", "sheets"}
for d, sub, files in os.walk(root):
    sub[:] = [x for x in sub if x not in SKIP]
    if os.path.basename(d) != "glb": continue
    base = os.path.dirname(d); rel = os.path.relpath(base, root).replace("\\", "/")
    prev = os.path.join(base, "previews"); pics = sorted(os.listdir(prev)) if os.path.isdir(prev) else []
    for f in sorted(files):
        if not f.endswith(".glb"): continue
        name = f[:-4]; g = os.path.join(d, f)
        blend = os.path.isfile(os.path.join(base, "blend", name + ".blend"))
        own = [p for p in pics if p.startswith(name.replace("zombie_", ""))or p.startswith(name)] or ([p for p in pics if p == "hero.png"])
        pic = next((p for k in ("hero", "tq", "threequarter") for p in own if k in p), own[0] if own else None)
        kept = len(os.listdir(os.path.join(base, "versions"))) if os.path.isdir(os.path.join(base, "versions")) else 0
        lacks = [w for w, ok in ((".blend", blend), ("preview", pic)) if not ok]
        if lacks: missing.append("%s/%s: no %s" % (rel, name, " or ".join(lacks)))
        rows.append((rel, name, os.path.getsize(g) // 1024, time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(g))), pic, kept))
rows.sort()
with open(os.path.join(root, "CATALOGUE.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write("# Blender assets\n\n%d models. Made by `tools/catalogue_assets.py`, so don't edit this by hand.\n\n| Folder | Model | KB | Saved | Preview | Older versions |\n|---|---|---|---|---|---|\n" % len(rows))
    for rel, n, kb, t, pic, kept in rows:
        f.write("| %s | [%s](%s/glb/%s.glb) | %d | %s | %s | %d |\n" % (rel, n, rel, n, kb, t, "[picture](%s/previews/%s)" % (rel, pic) if pic else "none", kept))
print(len(rows), "models listed"); print("\n".join(missing) if missing else "every model has its .blend, .glb and a preview")
