#!/bin/sh
# Keeps the launcher as the place the Kindle comes back to. Apps of ours return
# to it themselves; this catches the rest (BT Manager, a crashed
# app): when Amazon's home or nothing at all is in front on two looks four
# seconds apart, the launcher is shown. The library's script runner stays in
# front under a game, the terminal (xterm or kterm) and while one of
# our apps starts, so it counts only when nothing of ours is alive behind it,
# and only after half a minute.
# It looks every ten seconds, every four while something may need doing. A
# launcher that does not come forward is asked for again after a minute, then
# every five minutes, and after five tries not until it has been in front
# again: a broken launcher must not flash the screen forever.
# One copy at a time. It leaves the screen alone while Books or Settings is
# asked for (marks.sh), unless Amazon's framework has stayed down for a minute
# under the mark, and ends when the launcher is switched off
# (klinux/home-launcher removed).
PID=/tmp/klinux-home-watch.pid
[ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null && exit 0
echo $$ >"$PID"
D="$(dirname "$0")"; . "$D/marks.sh"
RUNNER=tech.hackerdude.shell_integration.launcher
ours() {      # something of ours alive behind the script runner
  pidof doom snake puzzles kterm xterm >/dev/null && return 0
  pgrep -f "device/session[.]sh" >/dev/null || pgrep -f "games/run[.]sh" >/dev/null || pgrep -f "launcher/webapp[.]sh" >/dev/null
}
period=15; away=0; was=""; stale=0; fails=0; pending=0; wait=0; tick=0
while [ -f /mnt/us/klinux/home-launcher ]; do
  sleep $period
  [ $wait -gt 0 ] && wait=$((wait - period))
  [ -f /mnt/us/klinux/home-launcher ] || break
  # Repair chevron and bt-mapper once a minute (also run on show.sh, boot.sh and radio toggles).
  if [ $((tick % 4)) -eq 0 ]; then
    sh "$D/chevron/chevron.sh" on
    sh "$D/../bt/mapper.sh" sync
  fi
  tick=$((tick + 1))
  app=$(front)
  case "$app" in net.klinux.*) fails=0; pending=0; wait=0 ;; esac
  if [ -f "$SETTINGS" ]; then      # Settings has been in front, then Amazon's home: the mark has done its work
    case "$app" in
      com.lab126.booklet.settings) echo seen >"$SETTINGS" ;;
      com.lab126.KPPMainApp|com.lab126.booklet.home) [ "$(cat "$SETTINGS" 2>/dev/null)" = seen ] && rm -f "$SETTINGS" ;;
    esac
  fi
  if amazon_asked; then
    if leaning || initctl status framework 2>/dev/null | grep -q start/; then stale=0; else stale=$((stale + period)); fi
    [ $stale -lt 60 ] && { away=0; was=""; period=10; continue; }
  else
    stale=0
  fi
  case "$app" in
    com.lab126.KPPMainApp|com.lab126.booklet.home|"") kind=amazon; limit=5 ;;
    "$RUNNER") if ours; then kind=""; else kind=runner; limit=32; fi ;;
    *) kind="" ;;
  esac
  if [ -z "$kind" ]; then away=0
  elif [ "$kind" != "$was" ] || [ $away -eq 0 ]; then away=1
  else away=$((away + period)); fi
  was=$kind
  if [ -n "$kind" ] && [ $away -ge $limit ]; then
    # Shown last time and not in front since: that try failed.
    [ $pending = 1 ] && { pending=0; fails=$((fails + 1)); if [ $fails -eq 1 ]; then wait=60; else wait=300; fi; }
    if [ $wait -le 0 ] && [ $fails -lt 5 ]; then away=0; was=""; pending=1; sh "$D/show.sh"; fi
  fi
  period=15
  [ $away -gt 0 ] && period=4
  { [ $wait -gt 0 ] || [ $fails -ge 5 ]; } && period=15
done
sh "$D/chevron/chevron.sh" off
rm -f "$PID"
