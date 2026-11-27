#!/bin/sh
# Holds the Kindle awake with Wi-Fi power saving off for a file transfer, so
# the radio does not doze and the device does not sleep mid-upload. It gives
# both back by itself after the time given, so a dropped connection cannot
# leave it on (a sleep block left on drains the battery). The time is counted
# on the Kindle's uptime, so a clock set back does not stretch it.
# Usage: hold.sh <seconds>   start, or start over, a hold (at most an hour)
#        hold.sh off         give it back now
#        hold.sh 180 activity | off activity   an app activity lease (control.sh /typing)
# bin/kindle-hold sends this file on its own (a deploy holds before the rest
# has landed), so it finds power/awake.sh by its full path, and does without
# it on a Kindle that does not have it yet.
# The composer owns a separate, expiring hold; it can never cancel a transfer.
NAME=hold
if [ "$1" = --run ]; then NAME=${3:-hold}; else NAME=${2:-hold}; fi
case "$NAME" in *[!a-zA-Z0-9_]*|'') exit 2 ;; esac
PID=/tmp/klinux-hold.pid
[ "$NAME" = hold ] || PID=/tmp/klinux-$NAME-hold.pid
ME="$0"
A=/mnt/us/klinux/device/power/awake.sh
awake() {
  if [ -f "$A" ]; then sh "$A" "$@"; return; fi
  [ "$NAME" != hold ] && return 1   # never use the legacy global fallback for composer activity
  case "$1" in       # before awake.sh has landed: marked as its own, so awake.sh gives it back later
    take) lipc-set-prop com.lab126.powerd preventScreenSaver 1; touch /tmp/klinux-awake.on
          [ "$(wl -i wlan0 PM 2>/dev/null)" = "0" ] || { wl -i wlan0 PM 0 2>/dev/null; touch /tmp/klinux-awake.radio; } ;;
    give) wl -i wlan0 PM 2 2>/dev/null; lipc-set-prop com.lab126.powerd preventScreenSaver 0; rm -f /tmp/klinux-awake.on /tmp/klinux-awake.radio ;;
  esac
}
up() { cut -d. -f1 /proc/uptime; }
# Serialize the starter, release and worker, including the first PID publication.
# This file also travels alone (bin/kindle-hold), so the tiny lock is self-contained.
LOCK="$PID.lock"
lock() {
  while ! ln -s "$$" "$LOCK" 2>/dev/null; do
    [ "$(readlink "$LOCK" 2>/dev/null)" = "$$" ] && return 0
    owner=$(readlink "$LOCK" 2>/dev/null)
    if [ -n "$owner" ] && ! kill -0 "$owner" 2>/dev/null; then
      if mkdir "$LOCK.clear" 2>/dev/null; then
        [ "$(readlink "$LOCK" 2>/dev/null)" = "$owner" ] && rm -f "$LOCK"
        rmdir "$LOCK.clear"
      fi
    else sleep 1; fi
  done
}
unlock() { [ "$(readlink "$LOCK" 2>/dev/null)" = "$$" ] && rm -f "$LOCK"; }
mine() { [ "$(cat "$PID" 2>/dev/null)" = "$$" ]; }
stop_old() {
  old=$(cat "$PID" 2>/dev/null)
  rm -f "$PID"
  [ -n "$old" ] && kill "$old" 2>/dev/null
}
finish() {
  lock
  # Always give back our own token, even after replacement. awake.sh checks its owner.
  if [ -f "$A" ] || mine; then awake give "$NAME" $$; fi
  mine && rm -f "$PID"
  unlock
}
case "$1" in
  off) lock; stop_old; awake give "$NAME"; unlock ;;
  --run)
    trap finish EXIT
    trap 'exit 0' TERM INT HUP
    end=$(( $(up) + $2 ))
    while [ "$(up)" -lt "$end" ]; do
      lock
      if ! mine; then unlock; break; fi
      awake take "$NAME" $$
      unlock
      sleep 10 &
      wait $!
    done ;;
  *)
    secs=${1:-300}; [ "$secs" -gt 3600 ] 2>/dev/null && secs=3600
    lock
    stop_old
    setsid sh "$ME" --run "$secs" "$NAME" >/dev/null 2>&1 </dev/null &
    echo $! >"$PID"
    unlock
    echo "held for ${secs}s" ;;
esac
