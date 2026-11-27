#!/bin/sh
# Sent by kindle-uninstall, never installed or run by the read-only dry run.
# Stop launchers before their children, then refuse deletion if anything survives.
set -eu
KL=/mnt/us/klinux
R=/var/tmp/alpine
[ ! -e /tmp/klinux-awake.d/busy ] || { echo 'Generation is busy' >&2; exit 1; }
# Close pages through appmgr, allowing helpers to settle before stopping them.
for p in /proc/[0-9]*; do
  cmd=$(tr '\000' ' ' < "$p/cmdline" 2>/dev/null) || continue
  case "$cmd" in
    *'mesquite -l net.klinux.'*)
      name=$(printf '%s' "$cmd" | sed -n 's/.*mesquite -l \(net\.klinux\.[a-z0-9]*\) .*/\1/p')
      [ -z "$name" ] || lipc-set-prop com.lab126.appmgrd stop "app://$name"
      ;;
  esac
done
# Loom's own retirement protocol fences generation and acknowledges settled writes.
if [ -f "$R/tmp/relay-8377.pid" ]; then
  sh "$KL/device/power/helpers.sh" stop 8377
fi
sleep 3
for f in "$R"/tmp/relay-*.writing; do
  [ ! -e "$f" ] || { echo 'An app is still writing' >&2; exit 1; }
done
# Match executable roots, never a process name or a pidfile alone. Exclude this
# SSH shell (script comes on stdin) and all Jobman services except our listener.
owns() {
  proc=$1
  root=$(readlink "$proc/root" 2>/dev/null || true)
  exe=$(readlink "$proc/exe" 2>/dev/null || true)
  cmd=$(tr '\000' ' ' < "$proc/cmdline" 2>/dev/null) || return 1
  case "$root" in "$R"|"$R/"*) return 0 ;; esac
  case "$exe" in /mnt/us/klinux/*|/mnt/base-us/klinux/*|/mnt/us/extensions/kterm/*) return 0 ;; esac
  case "$cmd" in
    sh\ /mnt/us/klinux/device/*|/bin/sh\ /mnt/us/klinux/device/*|*'mesquite -l net.klinux.'*|*'dropbear -s -p 127.0.0.1:2222'*) return 0 ;;
  esac
  return 1
}
# SIGTERM only. Never force-kill an app with pending data.
for proc in /proc/[0-9]*; do
  [ "${proc##*/}" != "$$" ] || continue
  if owns "$proc"; then
    identity=$(cat "$proc/stat" 2>/dev/null | sed 's/^.*) //' | cut -d' ' -f20)
    owns "$proc" || continue
    [ "$identity" = "$(cat "$proc/stat" 2>/dev/null | sed 's/^.*) //' | cut -d' ' -f20)" ] || exit 1
    kill -TERM "${proc##*/}"
  fi
done
sleep 5
for proc in /proc/[0-9]*; do
  [ "${proc##*/}" != "$$" ] || continue
  if owns "$proc"; then echo 'A project process remains; uninstall stopped' >&2; exit 1; fi
done
