"""The kit's commands.  Use them through kit.sh; see README.md."""
import argparse, json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

NEW = '''"""%(title)s"""
from kit import *


def make():
    rig = %(rig)s
    cr = Creature("%(title)s", rig, "%(style)s", asym="TODO: what is only on one side, and which side")
    # sculpt here: cr.add(part, shape, paint), cr.pair("*FrontPaw", shape, paint), cr.add("Glow_Eyes", ..., on="Head")
    cr.fill()                                   # plain flesh for every part you have not sculpted yet
    return cr
'''
RIG = dict(dog="quadruped(shoulder=4.2)", twohead='RIGS["twohead"](shoulder=4.2)', humanoid="humanoid(height=11.5)", skirt="skirt(height=11.5)", multileg="multileg(height=11.5, legs=6)")


def queue(folder, steps, what="hero,side,motion", limit=None):
    """Runs lib/bl_main.py in Blender through tools/blender-queue.sh.  -> exit code"""
    tools = os.path.join(HERE, "..", "..", "..", "tools", "blender-queue.sh"); log = os.path.join(folder, "logs", steps.replace("+", "_") + ".log"); os.makedirs(os.path.dirname(log), exist_ok=True); tmp = tempfile.mkdtemp(prefix="mm_kit_"); bash = os.environ.get("KIT_BASH") or "bash"; limit = limit or (600 if "+" in steps else 420)
    r = subprocess.run([bash, tools.replace("\\", "/"), str(limit), os.path.join(HERE, "bl_main.py"), log, folder, steps, what, tmp]); show = ("BUILT", "TIMES", "PROBLEM", "NOTE", "RENDERED", "   note", "kept", "Traceback", "  File", "AssertionError")
    if os.path.isfile(log):
        L = open(log, encoding="utf-8", errors="replace").read().splitlines(); print("\n".join("   " + x for x in L if x.startswith(show) or "Error" in x))
    if r.returncode == 75: print("no Blender slot was free: run the same command again")
    if r.returncode == 74: print("the disk is nearly full: stop and report")
    m = os.path.join(tmp, "strip.json")
    if r.returncode == 0 and os.path.isfile(m):
        from PIL import Image, ImageDraw
        fs = json.load(open(m)); ims = [Image.open(f).convert("RGB") for f, _ in fs]; w, h = ims[0].size; n = 6; out = Image.new("RGB", (w * n, h * -(-len(ims) // n)))
        for i, (im, (_, t)) in enumerate(zip(ims, fs)): ImageDraw.Draw(im).text((7, 5), t, fill=(235, 235, 235)); out.paste(im, (w * (i % n), h * (i // n)))
        out.save(os.path.join(folder, "previews", "motion.png"))
    if r.returncode == 0 and "render" in steps: import check; check.stamp(folder, what.split(","))
    import shutil; shutil.rmtree(tmp, ignore_errors=True); return r.returncode


def silhouette(folder, path=None, size=(840, 520)):
    """previews/silhouette.png: the exported model as a black shape, side view and hero view."""
    import check, view
    from kit import Rig, C_BR, F, np
    from motion import sample, hero_pose
    _, g, j = check.paths(folder); ms, _, _ = check.read_glb(g); js = json.load(open(j, encoding="utf-8")); rig = Rig("x", 1, [dict(name=q["name"], parent=q["parent"], part=q["part"], pos=q["position"], limits=q["limitsDegrees"]) for q in js["joints"]])

    def posed(pose, root):
        W = rig.solve(pose, root); V, T, k = [], [], 0
        for n, m in ms.items(): M = C_BR.T @ W[js["meshes"][n]["ridesOn"]] @ C_BR; V.append(m[0] @ M[:3, :3].T + M[:3, 3]); T.append(m[1] + k); k += len(m[0])
        V = np.concatenate(V).astype(F); return V, np.concatenate(T), V, V, V[:, 0]
    h = js["preview"]; c, t = hero_pose(h, js["animations"]); w = (size[0] // 2, size[1]); a = [view.shoot(posed({}, ((0, 0, 0), (0, 0, 0))), 90, 2, w, flat=True, ss=3), view.shoot(posed(*sample(js["animations"][c], t)), h.get("yaw", -35), h.get("pitch", 6), w, flat=True, ss=3)]; path = path if path is not None else os.path.join(folder, "previews", "silhouette.png")
    if path:
        print("   wrote", view.sheet(a, 2, path))
        if os.path.basename(path) == "silhouette.png": check.stamp(folder, ["silhouette"])
    return a


def clip_sheet(folder, names=None, yaw=70, path=None, pitch=9, more=False):
    """previews/clips.png: every clip played on the exported GLB with its own texture.  more=True: the same from the front and from below, in previews/draft."""
    import check, view
    d = view.Model(folder); draft = os.path.join(folder, "previews", "draft"); path = path or os.path.join(folder, "previews", "clips.png"); view.anim_sheet(None, d.js["animations"], path, names, yaw=yaw, d=d, pitch=pitch); print("   wrote", path)
    for n, y, p in (("clips_front.png", 0, 4), ("clips_below.png", 30, -35)) if more else (): print("   wrote", view.anim_sheet(None, d.js["animations"], os.path.join(draft, n), names, 6, y, d, p))
    if os.path.basename(path) == "clips.png": check.stamp(folder, ["clips"])


def older(folder):
    """Says which model is still there after a stop."""
    import check
    n, g, _ = check.paths(folder)
    if os.path.isfile(g): print("NOTHING WAS BUILT.  glb/%s.glb and everything in previews/ are still the ones from %s and do not show your changes." % (n, time.strftime("%d %b %H:%M", time.localtime(os.path.getmtime(g)))))
    else: print("NOTHING WAS BUILT.")


def main():
    p = argparse.ArgumentParser(prog="kit.sh"); s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("new", help="start an asset folder"); q.add_argument("folder"); q.add_argument("rig", help="%s, or a starting rig of the style" % " ".join(RIG)); q.add_argument("--style", default="waxworks"); q.add_argument("--title")
    for n, h in (("look", "painted views from every side without Blender"), ("anim", "every clip as a strip of poses"), ("precheck", "size, triangle and motion checks before Blender"), ("build", "sculpt, paint and export in Blender"), ("verify", "check the exported GLB and JSON"), ("motion", "play every clip on the GLB and check it"), ("render", "the previews of the exported GLB"), ("clips", "every clip on the exported GLB, without Blender"), ("reclip", "new clips on the finished GLB, no rebuild"), ("all", "precheck, build, render, verify, motion")):
        q = s.add_parser(n, help=h); q.add_argument("folder")
        if n == "look": q.add_argument("--parts", help="only these meshes, comma separated, with finer paint"); q.add_argument("--yaw", type=float, help="one more view: 0 front, 90 right side, 180 back"); q.add_argument("--pitch", type=float, help="and its height: negative looks up from below")
        if n == "anim": q.add_argument("clips", nargs="*"); q.add_argument("--yaw", type=float, default=90); q.add_argument("--pitch", type=float, default=9, help="negative looks up from below")
        if n == "clips": q.add_argument("clips", nargs="*", help="only these (written to previews/draft)"); q.add_argument("--yaw", type=float, default=70); q.add_argument("--pitch", type=float, default=9, help="negative looks up from below")
        if n in ("render", "all"): q.add_argument("--only", help="some of: hero side motion silhouette clips front back left.  Without it: the first five, and any of the last three that already exist")
        if n == "all": q.add_argument("--force", action="store_true", help="build even if the precheck finds problems")
        if n in ("build", "render", "all"): q.add_argument("--limit", type=int, help="seconds Blender may take")
    q = s.add_parser("lineup", help="silhouettes of many finished assets side by side"); q.add_argument("out"); q.add_argument("folders", nargs="+")
    q = s.add_parser("swatches", help="surface recipes on a ball"); q.add_argument("out"); q.add_argument("names", nargs="*", help="styles, recipes, or a recipe of one style such as ink.paper; nothing = every recipe")
    a = p.parse_args(); t0 = time.time(); done = lambda: print("%s took %.0f s" % (a.cmd, time.time() - t0))
    if a.cmd == "new":
        import styles; from paint import STYLES
        STYLES[a.style]; rigs = {**RIG, **{n: "styles.%s.%s" % (a.style, c) for n, c in getattr(getattr(styles, a.style), "START", {}).items()}}; assert a.rig in rigs, "there is no rig %s for the %s style; it can start from %s" % (a.rig, a.style, " ".join(rigs))
        f = os.path.abspath(a.folder); [os.makedirs(os.path.join(f, d), exist_ok=True) for d in ("scripts", "logs", "blend", "glb", "previews")]; g = os.path.join(f, "scripts", "sculpt.py")
        if os.path.exists(g): print("already there, left alone:", g); return 1
        open(g, "w", newline="\n").write(NEW % dict(title=a.title or os.path.basename(f).replace("-", " ").title(), rig=rigs[a.rig], style=a.style)); print("created", g); return 0
    if a.cmd == "lineup":
        import view, numpy as np
        rows = [view.label(np.concatenate(silhouette(os.path.abspath(f), "", (420, 260)), 1), os.path.basename(os.path.normpath(f))) for f in a.folders]; print("   wrote", view.sheet(rows, 4, os.path.abspath(a.out))); done(); return 0
    if a.cmd == "swatches": import swatches; print("   wrote", swatches.board(os.path.abspath(a.out), a.names)); done(); return 0
    f = os.path.abspath(a.folder); draft = lambda n: os.path.join(f, "previews", "draft", n)

    def prepared(only=None): import kit; return kit.load_asset(f).prepare(only=only)
    if a.cmd == "look":
        import view
        only = a.parts.split(",") if a.parts else None; cr = prepared(only); miss = [n for n in only or [] if n not in cr.rough]; assert not miss, "no mesh called %s; this creature has %s" % (", ".join(miss), ", ".join(cr.pieces)); print("   wrote", view.look(cr, draft("look.png"), only, None if only else cr.final_clips(), pitch=a.pitch, yaw=a.yaw)); done(); return 0
    if a.cmd == "anim": import view; cr = prepared(); A = cr.final_clips(); print("   " + ", ".join("%s %.1f s" % (n, x["length"]) for n, x in A.items())); print("   wrote", view.anim_sheet(cr, A, draft("anim.png"), a.clips or None, yaw=a.yaw, pitch=a.pitch)); done(); return 0
    if a.cmd == "precheck": import check; bad = check.precheck(prepared()); print("PRECHECK", "%d problems" % len(bad) if bad else "PASS"); done(); return 1 if bad else 0
    if a.cmd == "reclip":
        import check, kit
        n, g, j = check.paths(f); ms, _, _ = check.read_glb(g); js = json.load(open(j, encoding="utf-8")); cr = kit.load_asset(f); old = {q["name"]: q["position"] for q in js["joints"]}
        if {k: [round(x, 3) for x in cr.rig.j[k]["pos"]] for k in cr.rig.order} != {k: [round(x, 3) for x in v_] for k, v_ in old.items()}: print("the joints changed since the last build: run build instead"); return 1
        kit.keep_version(f, n); kit.set_hull(cr.rig, {m: (js["meshes"][m]["ridesOn"], ms[m][0]) for m in ms}, {m: ms[m][1] for m in ms}); js["animations"] = cr.final_clips(); js["preview"] = cr.hero; js["mayTouch"] = [list(q) for q in cr.touches]; js["problems"] = [b for b in js["problems"] if " reaches " not in b] + cr.rig.check_limits(js["animations"]); [q.update(limitsDegrees={k: list(map(float, x)) for k, x in cr.rig.j[q["name"]]["limits"].items()}) for q in js["joints"]]; js["kit"] = dict(version=kit.VERSION, fingerprint=kit.fingerprint(), clipsOnly=True); kit.write_json(js, j); kit.snapshot(f); [print("   NOTE", b) for b in getattr(cr, "hit_notes", [])]; bad = check.motion_file(f); print("hero.png, silhouette.png, motion.png and clips.png still show the old clips: run render"); done(); return 1 if bad else 0
    code = 0
    if a.cmd == "all":
        import check
        bad = check.precheck(prepared()); print("PRECHECK", "%d problems" % len(bad) if bad else "PASS")
        if bad and not a.force: print("fix these first, or add --force"); older(f); done(); return 1
    if a.cmd == "clips": clip_sheet(f, a.clips or None, a.yaw, draft("clips.png") if a.clips or a.yaw != 70 or a.pitch != 9 else None, a.pitch, not a.clips and a.yaw == 70 and a.pitch == 9); done(); return 0
    here = [w for w in ("front", "back", "left") if os.path.isfile(os.path.join(f, "previews", w + ".png"))]; what = ["hero", "side", "motion", "silhouette", "clips"] + here
    if getattr(a, "only", None): what = [w for w in a.only.replace(" ", ",").split(",") if w]
    bl = ",".join(w for w in what if w not in ("silhouette", "clips"))
    if a.cmd == "build" or a.cmd == "all" or a.cmd == "render" and bl:
        steps = dict(build="build", render="render", all="build+render" if bl else "build")[a.cmd]; code = queue(f, steps, bl or "hero", a.limit)
        if code: older(f) if "build" in steps else None; done(); return code
    if a.cmd in ("render", "all") and "silhouette" in what: silhouette(f)
    if a.cmd in ("render", "all") and "clips" in what: clip_sheet(f, more=True)
    if a.cmd in ("build", "render"):
        import check
        miss, old, _ = check.stale(f)
        if miss or old: print("PREVIEWS OUT OF DATE OR MISSING: %s.  Run: kit.sh render %s" % (", ".join(n + ".png" for n in old + miss), a.folder))
    if a.cmd in ("verify", "all"): import check; code = code or int(bool(check.verify(f)))
    if a.cmd in ("motion", "all"): import check; code = int(bool(check.motion_file(f))) or code
    if a.cmd == "build": import check; code = int(bool(json.load(open(check.paths(f)[2], encoding="utf-8"))["problems"] and [b for b in json.load(open(check.paths(f)[2], encoding="utf-8"))["problems"] if not b.startswith("note")]))
    done(); return code


def run():
    try: return main()
    except FileNotFoundError as e:
        if not str(e.filename).endswith((".glb", ".json")): raise
        print("there is no", e.filename, "- run build (or all) first"); return 1
    except Exception as e:                      # show the line of the asset's own script, not the kit's insides
        import traceback
        own = [q for q in traceback.extract_tb(e.__traceback__) if q.filename.endswith("sculpt.py")]
        if not isinstance(e, AssertionError) or not str(e): traceback.print_exc()
        for q in own: print("%s line %d: %s" % (q.filename, q.lineno, (q.line or "")[:160]))
        print("ERROR", e if str(e) else type(e).__name__); return 1


if __name__ == "__main__": sys.exit(run())
