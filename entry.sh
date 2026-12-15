#!/bin/sh
set -eu
grep -Eq '^Seccomp:[[:space:]]+2$' /proc/self/status || exit 125
rc=0
python -I -B /bootstrap.py || rc=$?
if [ "$rc" -eq 137 ] && grep -qsE '^oom_kill [1-9][0-9]*$' /sys/fs/cgroup/memory.events; then
    exit 124
fi
if [ "$rc" -eq 124 ]; then
    exit 1
fi
exit "$rc"
