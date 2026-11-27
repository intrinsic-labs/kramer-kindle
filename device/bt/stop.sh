#!/bin/sh
# Removal only. Match the package path, never all Python/ARM loader processes.
set -eu
case "$1" in
  mapper) base=/mnt/us/kindle-button-mapper; job=kindle-button-mapper; app=com.lzampier.mappermanager ;;
  hid) base=/mnt/us/kindle_hid_passthrough; job=hid-passthrough; app=com.lzampier.btmanager ;;
  *) exit 2 ;;
esac
lipc-set-prop com.lab126.appmgrd stop "app://$app" 2>/dev/null || true
if initctl status "$job" 2>/dev/null | grep -q running; then initctl stop "$job"; fi
for pid in $(pgrep -f "[/]mnt/us/${base##*/}/" || true); do
    case "$pid" in ''|*[!0-9]*) exit 1 ;; esac
    # Check again immediately before signalling, with NUL argv boundaries.
    cmd=$(tr '\000' '\n' <"/proc/$pid/cmdline") || exit 1
    case "$cmd" in "$base/"*) ;; *) exit 1 ;; esac
    kill -TERM "$pid"
    n=0
    while kill -0 "$pid" 2>/dev/null; do
        n=$((n + 1)); [ "$n" -le 20 ] || exit 1
        sleep 1
    done
done
if pgrep -f "[/]mnt/us/${base##*/}/" >/dev/null; then exit 1; fi
