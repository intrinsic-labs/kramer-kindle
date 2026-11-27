#!/bin/sh
# The one place the Kindle is kept awake (no sleep) with its Wi-Fi radio out of
# power saving. Each holder (power/idle.sh for the terminal, hold.sh for a
# transfer, busy.sh while the loom writes, games/run.sh for a game) keeps a file
# in the folder below naming its process (pid and start time, so a pid reused
# by another process holds nothing); while one of those processes lives, both
# are held. Each is given back only if it was set here: a sleep block or radio
# setting already in place when the first holder came is left as it was. One
# copy runs at a time (../lock.sh), so a take and a give can't cross.
# One holder has no process: STAY, Asher's STAY AWAKE switch on the launcher's
# controls (home/control.sh). It holds until he turns it off; the persistent
# mark restores it at boot. No other holder's give or the keeper's check drops it.
# Usage: awake.sh take <name> [pid]   hold, or hold on (again puts power saving off, which
#                                     something on the Kindle turns back on now and then)
#        awake.sh give <name> [pid]   let go (with a pid: only if the file still names it)
#        awake.sh check               look again: dead holders are dropped (the keeper, every look)
#        awake.sh take stay | give stay  Asher's switch on or off
. "$(dirname "$0")/../lock.sh"
DIR=/tmp/klinux-awake.d
SET=/tmp/klinux-awake.on      # we set the sleep block, so we are the ones to clear it
RADIO=/tmp/klinux-awake.radio # the same for Wi-Fi power saving
LOCK=/tmp/klinux-awake.lock
STAY=stay                     # Asher's switch: a holder with no process
KEPT=/mnt/us/klinux/stay-awake # survives /tmp being cleared at restart
mkdir -p "$DIR"
lock_take "$LOCK" awake 100 || exit 1
trap 'lock_give "$LOCK"' EXIT

case "$1" in
  take) if [ "$2" = "$STAY" ]; then
          touch "$KEPT" || exit 1
          echo switch >"$DIR/$STAY"
        else p=${3:-$PPID}; [ -n "$2" ] && echo "$p $(started "$p")" >"$DIR/$2"; fi ;;
  give) [ -n "$2" ] && { [ -z "$3" ] || [ "$(cut -d' ' -f1 "$DIR/$2" 2>/dev/null)" = "$3" ]; } && {
          if [ "$2" = "$STAY" ]; then rm -f "$KEPT" || exit 1; fi
          rm -f "$DIR/$2"
        } ;;
esac
held=0
for f in "$DIR"/*; do
  [ -f "$f" ] || continue
  if [ "${f##*/}" = "$STAY" ] || alive "$(cat "$f" 2>/dev/null)"; then held=1; else rm -f "$f"; fi
done
block=$(lipc-get-prop com.lab126.powerd preventScreenSaver 2>/dev/null)
pm=$(wl -i wlan0 PM 2>/dev/null)
if [ "$held" = 1 ]; then
  # Looked at every time, not trusted to the marker: something else may have cleared it meanwhile.
  if [ "$block" != 1 ]; then lipc-set-prop com.lab126.powerd preventScreenSaver 1; touch "$SET"; fi
  if [ -n "$pm" ] && [ "$pm" != 0 ]; then wl -i wlan0 PM 0 2>/dev/null; touch "$RADIO"; fi
else
  [ -f "$SET" ] && { [ "$block" = 1 ] && lipc-set-prop com.lab126.powerd preventScreenSaver 0; rm -f "$SET"; }
  [ -f "$RADIO" ] && { [ "$pm" = 0 ] && wl -i wlan0 PM 2 2>/dev/null; rm -f "$RADIO"; }
fi
exit 0
