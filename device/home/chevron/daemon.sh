#!/bin/sh
# The dots and their taps: dots.py draws the dots in Alpine and prints "tap" for each
# touch on them; each tap runs open.sh here, outside Alpine, where lipc is.
# It also hides the dots for the sleep screen, which they would otherwise sit on top of
# (Asher, 27 Nov), and shows them again on waking. If the power events stop, dots.py
# reads the end of its input and quits, and the launcher's watcher starts all of it again.
# chevron.sh starts this with setsid and stops it by its process group.
D="$(dirname "$0")"
. "$D/sleep.sh"
sleep_commands |
sh /mnt/us/klinux/device/enter.sh sh -c 'DISPLAY=:0 exec python3 -u /mnt/us/klinux/device/home/chevron/dots.py' |
while read -r line; do
  [ "$line" = tap ] && sh "$D/open.sh" </dev/null >/dev/null 2>&1 &
done
