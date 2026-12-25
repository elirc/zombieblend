#!/bin/bash
# usage: run-blender.sh <timeout-seconds> <script.py> <log-file> [script args...]
# Runs the Microsoft Store build of Blender with no window. One run at a time (RAM is tight);
# others wait their turn. On timeout it stops only the Blender it started.
# Render previews with CYCLES on the CPU: EEVEE and WORKBENCH hang on this PC.
here=$(cd "$(dirname "$0")" && pwd)
limit=$1; script=$(cygpath -aw "$2"); log=$(cygpath -aw "$3"); shift 3
lock="${TMPDIR:-/tmp}/robloxxombie-blender.lock"; waited=$SECONDS
until mkdir "$lock" 2>/dev/null; do
  owner=$(cat "$lock/pid" 2>/dev/null)
  if [ -n "$owner" ] && ! kill -0 "$owner" 2>/dev/null; then rm -f "$lock/pid"; rmdir "$lock" 2>/dev/null; continue; fi
  [ $((SECONDS - waited)) -ge 300 ] && { echo "BUSY: another Blender run held the lock for 300s"; exit 75; }
  sleep 1
done
echo $$ > "$lock/pid"; trap 'rm -f "$lock/pid"; rmdir "$lock" 2>/dev/null' EXIT
start=$SECONDS
"$LOCALAPPDATA/Microsoft/WindowsApps/blender-launcher.exe" --background --factory-startup --threads "${BLENDER_THREADS:-6}" \
  --python "$(cygpath -aw "$here/blender_wrap.py")" -- "$script" "$log" "$@" >/dev/null 2>&1 &
pid=$!; win=$(cat /proc/$pid/winpid 2>/dev/null)
while kill -0 $pid 2>/dev/null; do
  if [ $((SECONDS - start)) -ge "$limit" ]; then
    taskkill //T //F //PID "$win" >/dev/null 2>&1; echo "TIMEOUT after ${limit}s, see $log"; exit 124
  fi
  sleep 0.3
done
wait $pid; code=$?; echo "exit $code in $((SECONDS - start))s, log $log"; exit $code
