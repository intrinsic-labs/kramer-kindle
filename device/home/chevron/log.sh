#!/bin/sh
# Separate process: the existing PID/start-time lock serializes concurrent writers.
D="$(dirname "$0")"
. "$D/../../lock.sh"
LOG=/mnt/us/klinux/log/chevron.log
mkdir -p "$(dirname "$LOG")" || exit 0
lock_take /tmp/chevron-log.lock chevron-log 10 || exit 0
trap 'lock_give /tmp/chevron-log.lock' EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
size=0
[ ! -f "$LOG" ] || size=$(wc -c <"$LOG")
[ "$size" -lt 65536 ] || mv -f "$LOG" "$LOG.1"
read -r uptime rest </proc/uptime
# Only callers' state/dispatch metadata; flatten service output to one line.
message=$(printf '%s' "$*" | tr '\r\n' '  ' | cut -c1-512)
printf '%s %s\n' "$uptime" "$message" >>"$LOG"
