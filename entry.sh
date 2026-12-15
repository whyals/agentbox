#!/bin/sh
set -eu
grep -Eq '^Seccomp:[[:space:]]+2$' /proc/self/status || exit 125
exec python -I -B /bootstrap.py
