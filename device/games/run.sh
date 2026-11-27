#!/bin/sh
# Runs one native touch game (games/) from its folder: run.sh <folder> <command...>
# One game at a time, since each takes the touch panel and the screen: the
# lock below is a directory holding this runner's pid, made before anything
# else, so two quick taps start one game. The Kindle stays awake while it
# runs, and sleeps normally again however it ends, unless the terminal, a
# transfer or the loom still hold it. The game puts back the picture it
# found, which from the library is the launcher's empty page, so the home
# screen is asked to show itself after, and to draw itself again (the
# window system does not know the game drew over it). Start it with setsid (the library
# entries do), so the library's script runner going away does not take it.
LOCK=/tmp/klinux-game.lock
G=$1; shift

runner() { cat "$LOCK/pid" 2>/dev/null; }
alive() { [ -n "$1" ] && tr '\0' ' ' <"/proc/$1/cmdline" 2>/dev/null | grep -q 'games/run[.]sh'; }
# A lock whose runner is gone (killed hard) is taken over, unless its game
# plays on without it; one with no pid yet is given a second to get one.
if ! mkdir "$LOCK" 2>/dev/null; then
  p=$(runner); [ -n "$p" ] || { sleep 1; p=$(runner); }
  alive "$p" && exit 0
  pidof doom snake puzzles >/dev/null && exit 0
  mv "$LOCK" "$LOCK.$$" 2>/dev/null && rm -rf "$LOCK.$$"
  mkdir "$LOCK" 2>/dev/null || exit 0
fi
echo $$ >"$LOCK/pid"
sh /mnt/us/klinux/device/power/helpers.sh close-pages || { rm -rf "$LOCK"; exit 1; }
pidof doom snake puzzles >/dev/null && { rm -rf "$LOCK"; exit 0; }   # one started by hand

exec >/tmp/klinux-game.log 2>&1 </dev/null
cd "$G" || { rm -rf "$LOCK"; exit 1; }
# The shared hold (power/awake.sh) when it is installed: it counts every holder and
# gives the sleep block back only when the last is gone. Without it, the older way:
# set it here, and leave it set while the terminal, a transfer or the loom hold it.
SHARED=/mnt/us/klinux/device/power/awake.sh
others() {
  pgrep -f "power/idle[.]sh" >/dev/null && return 0
  for f in /tmp/klinux-hold.pid /tmp/klinux-busy.pid; do
    p=$(cat "$f" 2>/dev/null); [ -n "$p" ] && kill -0 "$p" 2>/dev/null && return 0
  done
  return 1
}
awake() {
  if [ -f "$SHARED" ]; then
    if [ "$1" = 1 ]; then sh "$SHARED" take game $$; else sh "$SHARED" give game $$; fi
  elif [ "$1" = 1 ]; then lipc-set-prop com.lab126.powerd preventScreenSaver 1
  else others || lipc-set-prop com.lab126.powerd preventScreenSaver 0; fi
}
# Afterwards: back to the launcher (device/home) when it is switched on, else Amazon's home screen.
after() {
  trap '' TERM HUP INT
  awake 0
  touch /tmp/klinux-repaint      # the launcher draws itself again over what the game put back (device/home/control.sh)
  if [ -f /mnt/us/klinux/home-launcher ] && [ -f /mnt/us/klinux/device/home/show.sh ]; then sh /mnt/us/klinux/device/home/show.sh
  else lipc-set-prop com.lab126.appmgrd start app://com.lab126.booklet.home; fi
  rm -rf "$LOCK"
}
trap 'kill "$pid" 2>/dev/null; wait "$pid"; after; exit 0' TERM HUP INT
awake 1
HOME="$G" "$@" &
pid=$!
wait "$pid"
echo "ended with $?"
after
