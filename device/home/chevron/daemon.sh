#!/bin/sh
# The dots and their taps: dots.py draws the dots in Alpine and prints "tap" for each
# touch on them; each tap runs open.sh here, outside Alpine, where lipc is.
# It also hides the dots for the sleep screen, which they would otherwise sit on top of
# (Asher, 27 Nov), and shows them again on waking. If the power events stop, dots.py
# reads the end of its input and quits, and the launcher's watcher starts all of it again.
# chevron.sh starts this with setsid and stops it by its process group.
D="$(dirname "$0")"
. "$D/sleep.sh"
sh "$D/log.sh" 'daemon start'
trap 'sh "$D/log.sh" "daemon exit status=$?"' EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
sleep_commands |
{
  trap 'sh "$D/log.sh" "dots.py exit signal=TERM"; exit 143' TERM
  sh /mnt/us/klinux/device/enter.sh sh -c 'DISPLAY=:0 exec python3 -u /mnt/us/klinux/device/home/chevron/dots.py'
  status=$?
  sh "$D/log.sh" "dots.py exit status=$status"
  # Without the dots this daemon is only a power-event reader that would stay alive and
  # keep the watcher from restarting it. End its whole process group instead: the group
  # chevron.sh's setsid made, whose ID is this daemon's PID ($$). Run any other way, there
  # is no such group and nothing outside the daemon is signalled.
  trap - TERM; kill -TERM -$$ 2>/dev/null
} |
while read -r line; do
  [ "$line" = tap ] && sh "$D/open.sh" </dev/null >/dev/null 2>&1 &
done
