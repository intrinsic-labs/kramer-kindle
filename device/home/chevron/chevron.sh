#!/bin/sh
# Hides the chevron and keeps the dots (daemon.sh) in its place; the launcher's watcher
# calls `on` every pass, which also repairs both after a chrome or X restart.
D="$(dirname "$0")"; RUN=/tmp/chevron; PID=$RUN/daemon.pid
mkdir -p "$RUN"
. "$D/../../lock.sh"
daemon_alive() {
  [ -f "$PID" ] || return 1
  held=$(cat "$PID")
  case "$held" in ''|*[!0-9]*) return 1 ;; esac
  kill -0 "$held" 2>/dev/null && grep -q 'chevron/daemon[.]sh' "/proc/$held/cmdline" 2>/dev/null
}
# Reuse the device's owner/start-time lock, including stale-lock recovery.
lock_take "$RUN/lock" chevron 20 || exit 1
trap 'lock_give "$RUN/lock"' EXIT
case "$1" in
  on)
    # A queued Home return must not re-enable chrome after launcher off.
    [ -f /mnt/us/klinux/home-launcher ] || exit 0
    # The write-only pill property has no event to watch. Comparing process IDs
    # every launcher-watch pass is cheap; a new daemon always hides it again.
    chrome=$(pidof statusbar pillowd KPPMainApp 2>/dev/null)
    if ! daemon_alive || [ -z "$chrome" ] || [ "$chrome" != "$(cat "$RUN/chrome" 2>/dev/null)" ]; then
      lipc-set-prop -i com.lab126.chromebar configurePill 0 || exit 1
      printf '%s\n' "$chrome" >"$RUN/chrome"
    fi
    if ! daemon_alive; then
      setsid sh "$D/daemon.sh" >"$RUN/daemon.out" 2>&1 </dev/null &
      echo $! >"$PID"
      # Do not release the command lock before setsid has exec'd the daemon.
      n=0
      until daemon_alive; do
        n=$((n + 1)); [ "$n" -lt 20 ] || { rm -f "$PID"; exit 1; }
        usleep 100000
      done
    fi
    ;;
  off)
    if daemon_alive; then
      # Its own process group (setsid): the shell, the dots and any tap in progress.
      pid=$(cat "$PID"); kill -TERM "-$pid"
      n=0
      while kill -0 "$pid" 2>/dev/null; do
        n=$((n + 1)); [ "$n" -lt 20 ] || exit 1
        usleep 100000
      done
    fi
    rm -f "$PID" "$RUN/chrome"
    lipc-set-prop -i com.lab126.chromebar configurePill 1
    ;;
  status) daemon_alive && echo 'daemon running' || echo 'daemon off' ;;
  *) echo 'usage: chevron.sh on|off|status' >&2; exit 2 ;;
esac
