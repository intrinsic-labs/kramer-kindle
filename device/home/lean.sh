#!/bin/sh
# Stops Amazon's home screen (kppmainapp) and the Java framework behind it,
# once the launcher is really on the screen: never leaves the Kindle with
# neither. Both are stopped cleanly through upstart, so nothing restarts
# them; a reboot or amazon.sh brings them back. Power, Wi-Fi, the sleep
# screen and the status bar are other services and keep running. The sleep
# button needs one answer from the framework, which button.sh then gives.
# Only in lean mode with the launcher switched on (deleting klinux/home-launcher
# over USB stops it too); one copy at a time. It holds the leaning mark while
# it stops things and looks again before each stop whether Books or Settings
# was asked for meanwhile; amazon.sh waits for the mark (marks.sh).
D="$(dirname "$0")"; . "$D/marks.sh"
[ -f /mnt/us/klinux/home-launcher ] && [ -f /mnt/us/klinux/home-lean ] || exit 0
[ -f "$NOLEAN" ] && exit 0
leaning && exit 0
echo $$ >"$LEANING"
done_leaning() { [ "$(cat "$LEANING" 2>/dev/null)" = "$$" ] && rm -f "$LEANING"; }
trap done_leaning EXIT
trap 'exit 1' TERM INT HUP
n=0
while [ "$(front)" != net.klinux.home ]; do
  n=$((n + 1)); [ $n -gt 20 ] && exit 1
  sleep 1
done
amazon_asked && exit 0
initctl status kppmainapp | grep -q running && stop kppmainapp
amazon_asked && exit 0
framework_up && stop framework
framework_up && exit 0          # still running: it keeps its own name, and the button works
sh "$D/button.sh" alive && exit 0
sh "$D/button.sh" on
done_leaning
# The stand-in tries for ten seconds to take the name. Without it the sleep
# button would do nothing, so after a second try the framework comes back for
# the rest of this boot instead (the launcher is put back in front by watch.sh).
for try in 1 2; do
  sleep 15
  sh "$D/button.sh" alive && exit 0
  amazon_asked && exit 0
  [ $try = 1 ] && sh "$D/button.sh" on
done
touch "$NOLEAN"
start framework >/dev/null 2>&1
exit 0
