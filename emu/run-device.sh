#!/bin/bash
# Runs a device shell script in the armv7 Alpine container (qemu-user), repo mounted
# read-only at /klinux, with stubs for lipc-*, eips, fbink, initctl and wl that log.
# Usage: emu/run-device.sh [-n] <script (repo-relative)> [args]    (-n: only sh -n)
# Env passed through: STUB_LIPC="svc prop value;..." seeds lipc-get-prop answers.
# Output: the script's own output, then the stub call log.
set -eu
. "$(dirname "$0")/lib.sh"
syntax=0; [ "${1:-}" = "-n" ] && { syntax=1; shift; }
[ $# -ge 1 ] || { sed -n 2,6p "$0" >&2; exit 2; }
script=$1; shift
ensure_vm
d image inspect "$DEVICE_IMAGE" >/dev/null 2>&1 || { echo "run emu/setup.sh first" >&2; exit 1; }
cmd='rm -f /tmp/stub-calls.log; s=$1; shift
if [ "$SYNTAX" = 1 ]; then sh -n "/klinux/$s" && echo "syntax ok: $s"; exit; fi
timeout 60 sh "/klinux/$s" "$@"; rc=$?
echo "--- exit $rc; stub calls:"; cat /tmp/stub-calls.log 2>/dev/null || echo "(none)"; exit $rc'
d run --rm --platform linux/arm/v7 -v "$REPO:/klinux:ro" -e SYNTAX=$syntax -e STUB_LIPC="${STUB_LIPC:-}" \
  "$DEVICE_IMAGE" sh -c "$cmd" sh "$script" "$@"
