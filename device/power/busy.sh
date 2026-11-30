#!/bin/sh
# Runs beside the loom. While the loom says it is working (it touches the file
# below every 20 s: loomlib/busy.py) the Kindle may not sleep and its Wi-Fi radio
# stays out of power saving (power/awake.sh), so a long local generation is not
# cut off by the screensaver and a request to OpenRouter does not wait on a
# dozing radio. A minute after the last touch both are given back. A touch is
# noticed as a change of the file's time and the minute counted on the
# Kindle's uptime, so a clock set back or forward changes nothing.
# It also keeps the Alpine image's DNS settings the same as the Kindle's: they
# are copied in when the image is mounted, and a Kindle that has since joined
# another network (home, then a phone hotspot) left every lookup failing.
# Leaves when the keeper does (power/keeper.sh). Looks every 5 s while it
# holds, every 15 s while it does not.
D="$(dirname "$0")/.."; . "$D/env.sh"
FLAG="$ROOT/tmp/klinux-busy"
PID=/tmp/klinux-busy.pid
FRESH=60
old=$(cat "$PID" 2>/dev/null)
[ -n "$old" ] && kill -0 "$old" 2>/dev/null && exit 0
echo $$ > "$PID"

awake() { sh "$D/power/awake.sh" "$1" busy $$; }
up() { cut -d. -f1 /proc/uptime; }
trap 'awake give; rm -f "$PID"; exit 0' TERM INT

seen=$(date -r "$FLAG" +%s 2>/dev/null); touched=-$FRESH; held=0
while kill -0 "$(cat /tmp/klinux-keeper.pid 2>/dev/null)" 2>/dev/null; do
  cmp -s /etc/resolv.conf "$ROOT/etc/resolv.conf" || cp /etc/resolv.conf "$ROOT/etc/resolv.conf"
  now=$(date -r "$FLAG" +%s 2>/dev/null)
  [ -n "$now" ] && [ "$now" != "$seen" ] && { seen=$now; touched=$(up); }
  if [ $(( $(up) - touched )) -lt "$FRESH" ]; then
    awake take; held=1          # again each look: something turns power saving back on now and then
  elif [ "$held" = 1 ]; then
    awake give; held=0
  fi
  if [ "$held" = 1 ]; then
    sleep 5 &
  else
    pgrep -f "loom --touch" >/dev/null || pgrep -f "mesquite -l net[.]klinux[.]loom" >/dev/null || break
    sleep 15 &
  fi
  wait $!
done
awake give
rm -f "$PID"
