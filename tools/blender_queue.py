"""Queue runner for Blender jobs. Call it through blender-queue.sh.

Two slots: slot 1 is shared with run-blender.sh, slot 2 opens only when there is memory to spare.
Runs Blender below normal priority so Studio and the browser stay responsive.
exit 0 ok, 3 Python error, 124 timeout, 75 no slot within the wait limit (try again), 74 disk nearly full (stop).
"""
import ctypes, os, shutil, subprocess, sys, time

shell_pid, lock_root, limit, script, log = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5]
args = sys.argv[6:]
here = os.path.dirname(os.path.abspath(__file__))
SLOTS = [("robloxxombie-blender.lock", 2.4), ("robloxxombie-blender-2.lock", 3.2)]   # name, GB that must be free
MAX_WAIT = float(os.environ.get("BLENDER_WAIT", "420"))
THREADS = os.environ.get("BLENDER_THREADS", "5")


class Mem(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in "tp ap tf af tv av ax".split()]


def free_gb():
    m = Mem(); m.size = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ap / 2**30


def owner_dead(lock):
    """The owner is an MSYS process id, so ask bash. Only called now and then."""
    try:
        pid = open(os.path.join(lock, "pid")).read().strip()
    except OSError:
        return False
    return pid.isdigit() and subprocess.run([os.environ["QUEUE_BASH"], "-c", "kill -0 " + pid], capture_output=True).returncode != 0


def release(lock):
    for f in (os.remove, os.path.join(lock, "pid")), (os.rmdir, lock):
        try: f[0](f[1])
        except OSError: pass


def take():
    for name, need in SLOTS:
        lock = os.path.join(lock_root, name)
        if free_gb() < need: continue
        try: os.mkdir(lock)
        except OSError: continue
        with open(os.path.join(lock, "pid"), "w", newline="\n") as f: f.write(shell_pid + "\n")
        return lock


if shutil.disk_usage(here).free < 20 * 2**30:
    print("DISK: under 20 GB free, not starting"); sys.exit(74)

t0 = time.time(); checked = t0; lock = take()
while lock is None:
    if time.time() - t0 > MAX_WAIT:
        print("BUSY: no slot in %.0fs, %.1f GB free" % (MAX_WAIT, free_gb())); sys.exit(75)
    if time.time() - checked > 45:
        checked = time.time()
        for name, _ in SLOTS:
            p = os.path.join(lock_root, name)
            if os.path.isdir(p) and owner_dead(p): release(p)
    time.sleep(2); lock = take()

if os.path.exists(log): os.remove(log)   # so an old SCRIPT_OK is never mistaken for this run
queued = time.time() - t0; start = time.time(); code = 1
try:
    exe = os.path.join(os.environ["LOCALAPPDATA"], "Microsoft", "WindowsApps", "blender-launcher.exe")
    p = subprocess.Popen([exe, "--background", "--factory-startup", "--threads", THREADS, "--python", os.path.join(here, "blender_wrap.py"),
                          "--", script, log] + args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x4000)
    try:
        code = p.wait(timeout=limit)
        print("exit %d in %.0fs (queued %.0fs, slot %s), log %s" % (code, time.time() - start, queued, "2" if "-2" in lock else "1", log))
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        done = os.path.exists(log) and open(log, encoding="utf-8", errors="replace").read().rstrip().endswith("SCRIPT_OK")
        code = 0 if done else 124
        print(("exit 0, script finished but Blender was slow to close, stopped at %.0fs, log %s" if done else "TIMEOUT after %.0fs, see %s") % (limit, log))
finally:
    release(lock)
sys.exit(code)
