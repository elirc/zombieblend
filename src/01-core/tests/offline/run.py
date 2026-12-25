"""Runs the offline tests against the real sources in src/01-core, without Studio.

  python run.py <path to luau.exe> [folder with the sources to test] [seed] [checks] [turns] [units]

checks: places and hit timing of zombies. turns: zombies, dogs and a boss together, with the example code from
REPORT.md. units: the test modules that need no engine. All three when none is named.
Needs the official Luau command-line tool (github.com/luau-lang/luau, any recent release).
"""
import pathlib, re, subprocess, sys, tempfile

here = pathlib.Path(__file__).resolve().parent
sources = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else here.parent.parent
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
wanted = sys.argv[4:] or ["units", "checks", "turns"]
read = lambda path: path.read_text(encoding="utf-8")
quote = lambda text: "[=====[\n" + text + "]=====]"

parts = ["local SOURCES = {}"]
for name in ("ZombieAI", "ZombieConfig", "PlayerStates", "HitTurns", "tests/HitTurns_Test", "tests/ZombiePlaces_Test"):
    if (sources / f"{name}.luau").exists():
        parts.append(f"SOURCES.{name.split('/')[-1]} = {quote(read(sources / (name + '.luau')))}")
example = re.search(r"```lua\n(.*?stepSlam.*?)```", read(here.parent.parent / "REPORT.md"), re.S)
parts.append(f"SOURCES.Example = {quote(example[1])}")
parts.append(f"local Engine = assert(loadstring({quote(read(here / 'engine.luau'))}, 'engine'))()")
for name in wanted:
    parts.append(f"assert(loadstring({quote(read(here / (name + '.luau')))}, '{name}'))()(Engine, SOURCES, {seed})")
with tempfile.TemporaryDirectory() as folder:
    script = pathlib.Path(folder) / "all.luau"
    script.write_text("\n".join(parts), encoding="utf-8", newline="\n")
    sys.exit(subprocess.run([sys.argv[1], str(script)]).returncode)
