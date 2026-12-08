#!/bin/sh
# Amazon's side of the Kindle: its home screen, library and store (the Books
# tile), or with "settings" its settings screen (the control strip's button).
# In lean mode that side is stopped, so this starts it first, which takes
# about two minutes (a line on the screen says so). It stays up until reboot:
# repeated stop/start can crash Amazon's framework. A mark in /tmp (marks.sh)
# keeps the launcher from taking the screen back: after Books until "Home" in
# the Kindle's library (launcher/Home.sh), after Settings until Amazon's home
# comes forward. If Amazon's side does not come, the launcher is shown again
# rather than nothing. Runs detached: the library's script runner reports an
# error for a script that keeps it waiting.
[ "$2" = go ] || { setsid sh "$0" "${1:-home}" go >/dev/null 2>&1 </dev/null & exit 0; }
D="$(dirname "$0")"; . "$D/marks.sh"
WANT=app://com.lab126.booklet.home; WORDS="Starting the Kindle library"; MARK=$BOOKS
[ "$1" = settings ] && { WANT=app://com.lab126.booklet.settings; WORDS="Starting Kindle settings"; MARK=$SETTINGS; }
touch "$NOLEAN" "$MARK"
back() {      # Amazon's side did not come: the launcher (and in lean mode the sleep button's stand-in)
  rm -f "$MARK"
  framework_coming || sh "$D/button.sh" on   # still stopping is fine: the stand-in retries for the name
  exec sh "$D/show.sh"
}
n=0   # lean.sh may be stopping Amazon's side this moment: it sees the mark and finishes first
while leaning && [ $n -lt 120 ]; do sleep 1; n=$((n + 1)); done
if framework_up; then
  initctl status kppmainapp | grep -q running || start kppmainapp >/dev/null 2>&1   # stopped by a lean.sh that met the mark half-way
  lipc-set-prop com.lab126.appmgrd start "$WANT"
  exit 0
fi
sleep 4   # after the script runner has painted its empty page
/mnt/us/libkh/bin/fbink -q -c -f -m -y 20 -S 3 "$WORDS" >/dev/null 2>&1
/mnt/us/libkh/bin/fbink -q -m -y 34 -S 2 "about two minutes" >/dev/null 2>&1
/bin/sh "$D/button.sh" off   # the framework takes its own name back
# Upstart may still be tearing down the old Java process after stop returned.
# Never start across that transition; a stuck stop returns to Home instead.
# A framework already starting (at boot, or for another tap) is just waited for.
n=0
until initctl status framework 2>/dev/null | grep -q stop/waiting; do
  framework_coming && break
  [ $n -lt 60 ] || back
  sleep 1; n=$((n + 1))
done
framework_coming || start framework
n=0   # kppmainapp starts by itself once the framework is ready, and takes the screen
while [ $n -lt 180 ] && [ "$(front)" != com.lab126.KPPMainApp ]; do sleep 3; n=$((n + 3)); done
framework_up || back
[ $n -lt 180 ] && [ "$1" != settings ] && exit 0
[ "$1" = settings ] && sleep 6
lipc-set-prop com.lab126.appmgrd start "$WANT"
n=0   # something of Amazon's must be in front by now
while [ $n -lt 30 ]; do
  case "$(front)" in com.lab126.*) exit 0 ;; esac
  sleep 3; n=$((n + 3))
done
back
