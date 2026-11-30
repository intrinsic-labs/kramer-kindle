#!/bin/sh
# Started by the terminal and by every touch app; one copy runs. It looks once
# a minute whether anything of ours is in use: one of our apps in front (not the
# launcher, net.klinux.home: that is where everything closes to), the terminal
# (xterm, kterm), a game, or an app still starting (webapp.sh's launch lock).
# After three minutes of nothing it stops Tailscale (unless kept up on purpose:
# net/always.sh) and lets anything that held the Kindle awake for a holder now
# gone fall away (power/awake.sh; a hold set by someone else is not touched).
# The touch apps' helpers stay warm for KLINUX_WARM_MIN minutes (default 60) so
# that opening an app again skips starting Python (webapp.sh); then they are
# stopped too (except retained helpers); it stays available while a page is retained, for
# external-launch cleanup. While a helper's app is open it looks every two
# seconds (else every twenty). Going home retains the last page without a timer; hidden helpers are
# shut (closing hooks run), trimmed or stopped independently. Guarded cleanup remains
# for external launches. Once a minute dead awake holds are dropped; the keyboard
# service is left alone. Battery levels go to battery.log every ten minutes.
D="$(dirname "$0")/.."; . "$D/env.sh"; . "$D/lock.sh"
PID=/tmp/klinux-keeper.pid
LOG=/mnt/us/klinux/battery.log
QUIET=3
WARM=${KLINUX_WARM_MIN:-60}      # an hour, at most two warm helpers (helpers.sh trim)
ONE=/tmp/klinux-keeper.lock     # one copy (../lock.sh); a copy starting over keeps it (exec: the same process)
case "$(readlink "$ONE" 2>/dev/null)" in "$LOCK_ME "*) ;; *) lock_take "$ONE" keeper || exit 0 ;; esac
echo $$ > "$PID"     # for power/busy.sh

launching() {    # a launch in progress: its app is not in front yet (the scriptlet runner is)
  for l in /tmp/klinux-launch-*; do
    [ "$(lock_role "$l")" = launch ] && return 0
  done
  return 1
}
in_use() {
  launching && return 0
  [ -e /tmp/klinux-awake.d/busy ] && return 0
  for f in "$ROOT"/tmp/relay-*.writing; do
    port=${f##*/relay-}; port=${port%.writing}
    writing=$(cat "$f" 2>/dev/null)
    [ -n "$writing" ] && [ "$writing" = "$(sh "$D/power/helpers.sh" holder "$port")" ] && return 0
  done
  pidof kterm doom snake puzzles xterm >/dev/null && return 0
  pgrep -f "xterm -T L:A_N:application_ID:net[.]klinux" >/dev/null && return 0
  case "$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)" in
    net.klinux.home) [ -s /tmp/klinux-shell-app ] && return 0; return 1 ;;
    net.klinux.*) return 0 ;;
  esac
  return 1
}

note() {
  echo "$(date '+%Y-%m-%d %H:%M') $(lipc-get-prop com.lab126.powerd battLevel 2>/dev/null)% $1" >> "$LOG"
  [ "$(wc -l < "$LOG")" -gt 2000 ] && { tail -1000 "$LOG" > "$LOG.new" && mv "$LOG.new" "$LOG"; }
  return 0
}
quiet() {
  [ -f /mnt/us/klinux/tailnet-always ] || sh "$D/net/tailscale.sh" stop   # kept up when he asked (net/always.sh)
  rm -f "$ROOT/tmp/stay-awake"
  sh "$D/power/awake.sh" check
}

up() { cut -d. -f1 /proc/uptime; }
open_any() { grep -qs '^open' "$ROOT"/tmp/relay-*.want; }

note start
unused=0; quieted=0; next=$(( $(up) + 60 )); notes=0; last_front=""
while [ "$unused" -lt "$WARM" ] || [ -n "$(sh "$D/power/helpers.sh" pages | sed '/^home$/d')" ]; do
  if open_any; then sleep 3; else sleep 30; fi
  front=$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)
  due=0; [ "$(up)" -ge "$next" ] && due=1
  if [ "$front" != "$last_front" ] || [ "$due" = 1 ]; then
    sh "$D/power/helpers.sh" follow "$front"
    last_front=$front
  fi
  [ "$due" = 1 ] || continue
  next=$(( $(up) + 60 ))      # once a minute, on uptime
  sh "$D/power/awake.sh" check
  if in_use; then unused=0; quieted=0; else unused=$((unused + 1)); fi
  [ "$unused" -ge "$QUIET" ] && [ "$quieted" = 0 ] && { quiet; quieted=1; }
  [ "$unused" -eq "$WARM" ] && sh "$D/power/helpers.sh" stop-all
  notes=$((notes + 1)); [ $((notes % 10)) -eq 0 ] && note
done
# The helpers are stopped while this copy is still the keeper, so a launch now
# does not start a second keeper; each is stopped under its app's launch lock, and
# one whose app is on the screen again is left (power/helpers.sh). Then a last look:
# anything of ours in use, and this copy starts over (the same pid) instead of exiting.
[ "$quieted" = 1 ] || quiet
sh "$D/power/helpers.sh" stop-all
sh "$D/power/awake.sh" check
in_use && exec sh "$0"
rm -f "$PID"; lock_give "$ONE"
launching && lock_take "$ONE" keeper && exec sh "$0"     # a launch that came in between found this copy still here
note stop
