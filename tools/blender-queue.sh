#!/bin/bash
# usage: blender-queue.sh <timeout-seconds> <script.py> <log-file> [script args...]
# Same arguments, log and exit codes as run-blender.sh, but with two slots and memory checks. See blender_queue.py.
here=${BASH_SOURCE[0]%/*}
export QUEUE_BASH=$(cygpath -w "$BASH")
limit=$1; script=$(cygpath -aw "$2"); log=$(cygpath -aw "$3"); shift 3
python "$(cygpath -aw "$here/blender_queue.py")" "$$" "$(cygpath -w "${TMPDIR:-/tmp}")" "$limit" "$script" "$log" "$@"
