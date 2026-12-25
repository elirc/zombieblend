#!/bin/bash
# Creature kit.  usage: kit.sh <command> <asset folder> [options]     commands: new look anim precheck build render verify motion clips reclip all lineup swatches
# See README.md.  Blender is only ever started through tools/blender-queue.sh.
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export KIT_BASH=$(cygpath -w "$BASH") PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8
args=(); for a in "$@"; do case "$a" in /[a-zA-Z]/*) a=$(cygpath -aw "$a");; esac; args+=("$a"); done
exec python "$(cygpath -aw "$here/lib/cli.py")" "${args[@]}"
