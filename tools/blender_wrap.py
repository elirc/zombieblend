# Runs a Blender script with its output and errors sent to a log file,
# because the Microsoft Store launcher discards stdout.
import os, runpy, sys, traceback
args = sys.argv[sys.argv.index("--") + 1:]
script, log = args[0], args[1]
sys.argv = [script, "--"] + args[2:]
code = 0
with open(log, "w", encoding="utf-8", buffering=1) as f:
    sys.stdout = sys.stderr = f
    try:
        runpy.run_path(script, run_name="__main__")
        print("SCRIPT_OK")
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    except BaseException:
        traceback.print_exc()
        code = 3
    f.flush()
os._exit(code)
