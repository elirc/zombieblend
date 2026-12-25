"""Publishes finished work to GitHub. Needs Python 3.14 (py -3.14), because .blend files are packed with zstd.

  python tools/publish.py              finished creatures, kit, sheets and docs that have not changed for 10 minutes
  python tools/publish.py --all        everything, including game scripts, whatever its age
  python tools/publish.py --game PATH  also copies that Roblox place file to game/zombie.rbxl
  python tools/publish.py --watch 300  repeats the first form every 300 seconds until something needs attention

A creature counts as finished when it has a .blend, a .glb with its JSON, and a hero picture.
Before each commit the new files are scanned. A private email address, a key, an unexpected file type or a very large
file stops the script with exit code 2, and nothing from that folder is committed. Exit code 1: git or the network failed.
Blender writes this PC's folder paths into every .blend; they are taken out first (tools/clean_blend.py).
"""
import argparse, glob, os, re, shutil, subprocess, sys, time

import clean_blend

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUIET = 600
MAX_MB = 90
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
SKIP_DIRS = {"versions", "draft", "logs", "__pycache__"}
TYPES = {".blend", ".glb", ".json", ".png", ".py", ".js", ".sh", ".md", ".luau", ".txt", ".rbxl", ".gitignore", ".gitattributes"}
SECRETS = [re.compile(p) for p in (
    rb"gh[pousr]_[A-Za-z0-9]{30,}", rb"github_pat_[A-Za-z0-9_]{30,}", rb"sk-[A-Za-z0-9_-]{24,}", rb"AKIA[0-9A-Z]{16}",
    rb"-----BEGIN [A-Z ]*PRIVATE KEY", rb"_\|WARNING:-DO-NOT-SHARE", rb"[A-Za-z0-9._%+-]+@(?:gmail|outlook|hotmail|yahoo|icloud)\.com")]


class Blocked(Exception):
    pass


def git(*args, check=True):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise RuntimeError("git %s: %s" % (args[0], (r.stderr or r.stdout).strip()[-600:]))
    return r.stdout.strip()


def newest(path):
    full = os.path.join(ROOT, path)
    if os.path.isfile(full):
        return os.path.getmtime(full)
    latest = 0
    for base, dirs, files in os.walk(full):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            try:
                latest = max(latest, os.path.getmtime(os.path.join(base, f)))
            except OSError:
                return time.time()  # changing right now
    return latest


def title(slug):
    return " ".join(w.capitalize() for w in slug.split("-"))


def creatures():
    for kind, label in (("hounds", "demon dog"), ("bosses", "boss")):
        for folder in sorted(glob.glob(os.path.join(ROOT, "art", kind, "[0-9][0-9]-*", "*", ""))):
            has = lambda p: glob.glob(os.path.join(folder, p))
            if has("blend/*.blend") and has("glb/*.glb") and has("glb/*.json") and has("previews/hero.png"):
                rel = os.path.relpath(folder, ROOT).replace("\\", "/")
                wave, name = rel.split("/")[2:4]
                yield [rel], "%s, %s %s" % (title(name), title(wave[3:]), label)


def gallery():
    path = os.path.join(ROOT, "README.md")
    text = open(path, encoding="utf-8").read()
    parts = []
    for sheet in sorted(glob.glob(os.path.join(ROOT, "art", "sheets", "[0-9][0-9]-*.png"))):
        name = os.path.splitext(os.path.basename(sheet))[0]
        if not name.endswith("_silhouettes"):
            parts.append("### %s\n\n![The %s dogs and bosses](art/sheets/%s.png)\n" % (title(name[3:]), title(name[3:]), name))
    new = re.sub(r"(<!-- gallery:start -->\n).*?(<!-- gallery:end -->)", lambda m: m[1] + "\n".join(parts) + m[2], text, flags=re.S)
    if new != text:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)


def scan(paths):
    names = [n for n in git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR", "--", *paths).split("\0") if n]
    own = subprocess.run(["git", "config", "--global", "user.email"], capture_output=True).stdout.strip()
    for n in names:
        full = os.path.join(ROOT, n)
        kind = os.path.splitext(n)[1].lower() or os.path.basename(n)
        if kind not in TYPES:
            raise Blocked("%s: unexpected file type" % n)
        if os.path.getsize(full) > MAX_MB * 1048576:
            raise Blocked("%s: larger than %d MB" % (n, MAX_MB))
        data = open(full, "rb").read()
        if kind == ".blend":
            data = clean_blend.unpack(data)
            if clean_blend.HOME.search(data):
                raise Blocked("%s: still contains a folder path from this PC" % n)
        if own and b"noreply" not in own and own.lower() in data.lower():
            raise Blocked("%s: contains the owner's email address" % n)
        if any(p.search(data) for p in SECRETS):
            raise Blocked("%s: contains something that looks like a key or an email address" % n)
    return len(names)


def commit(paths, what, quiet):
    paths = [p for p in paths if os.path.exists(os.path.join(ROOT, p))]
    if not paths or (quiet and time.time() - max(newest(p) for p in paths) < QUIET):
        return False
    if not git("status", "--porcelain", "--", *paths):
        return False
    for n in git("ls-files", "-m", "-o", "-z", "--exclude-standard", "--", *paths).split("\0"):
        if n.endswith(".blend") and os.path.exists(os.path.join(ROOT, n)):
            try:
                clean_blend.clean(os.path.join(ROOT, n))
            except ValueError as e:
                raise Blocked(str(e))
    known = bool(git("ls-files", "--", *paths))
    git("add", "-A", "--", *paths)
    try:
        scan(paths)
    except Blocked:
        git("reset", "-q", "--", *paths, check=False)
        raise
    if not git("diff", "--cached", "--name-only", "--", *paths):
        return False
    git("commit", "-q", "-m", ("Update " if known else "Add ") + what + TRAILER, "--", *paths)
    print(time.strftime("%H:%M"), "committed", what, flush=True)
    return True


def publish(everything=False, place=None):
    if git("rev-parse", "--abbrev-ref", "HEAD", check=False) not in ("main", "HEAD", ""):
        raise RuntimeError("not on the main branch")
    if place:
        os.makedirs(os.path.join(ROOT, "game"), exist_ok=True)
        shutil.copy2(place, os.path.join(ROOT, "game", "zombie.rbxl"))
    quiet, changed = not everything, False
    jobs = []
    if everything:
        jobs += [([".gitignore", ".gitattributes", "docs", "tools"], "project docs and tools"), (["src"], "game scripts")]
    if everything or place:
        jobs += [(["game"], "Roblox place file")]
    if everything:
        first = lambda *p: ["%s/%s" % (p[0], d) for d in ("REPORT.md", "blend", "glb", "previews", "scripts", "textures")]
        jobs += [(first("art/zombies"), "zombies"), (first("art/hounds"), "first demon dogs"),
                 (["art/bosses/humanoid"], "Ottokar the Unbroken, boss"), (["art/bosses/machine"], "The Grand Cacophony, boss"),
                 (first("art/weapons"), "weapons"), (first("art/props"), "props")]
    jobs += list(creatures())
    for paths, what in jobs:
        changed |= commit(paths, what, quiet)
    changed |= commit(["art/kit"], "creature toolkit", True)
    changed |= commit(["art/kit-next"], "next creature toolkit", True)
    changed |= commit(["docs", "tools"], "project docs and tools", quiet)
    if changed:
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "catalogue_assets.py")], cwd=ROOT, capture_output=True)
    gallery()
    commit(["art/sheets"], "creature overview sheets", quiet)
    commit(["README.md", "art/CATALOGUE.md"], "README and catalogue", False)
    head = git("rev-parse", "HEAD")
    if git("ls-remote", "origin", "refs/heads/main").split("\t")[0] != head:
        git("push", "-q", "-u", "origin", "main")
        if git("ls-remote", "origin", "refs/heads/main").split("\t")[0] != head:
            raise RuntimeError("the push finished, but GitHub does not have the latest commit")
        print(time.strftime("%H:%M"), "pushed", head[:7], flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--all", action="store_true")
    a.add_argument("--game")
    a.add_argument("--watch", type=int)
    o = a.parse_args()
    fails = 0
    while True:
        try:
            publish(o.all, o.game)
            fails = 0
        except Blocked as e:
            print("BLOCKED", e, flush=True)
            return 2
        except (RuntimeError, OSError) as e:
            fails += 1
            print(time.strftime("%H:%M"), "FAILED", e, flush=True)
            if not o.watch or fails >= 4:
                return 1
        if not o.watch:
            return 0
        time.sleep(o.watch)


if __name__ == "__main__":
    sys.exit(main())
