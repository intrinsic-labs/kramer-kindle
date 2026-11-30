#!/bin/sh
# The touch apps' helpers (python3 -m <app> in the Alpine image, one per port).
# Each writes /tmp/relay-<port>.pid in the image once it holds its port; the
# launcher touches that file at each open, so its time is when the app was
# last opened, and writes the app's name beside it (.name) and what the helper
# is to do (.want: "open <launch>" or "shut"; relay/httpd.py). A helper is
# always found by the port it listens on, never by a pid file alone: a file can
# outlive its helper, and its number be reused.
# Everything here that changes a helper takes its app's launch lock first
# (/tmp/klinux-launch-<name>, ../lock.sh) and looks again under it, so it never
# crosses a launch of that app.
# Usage: helpers.sh holder <port>   the pid listening on 127.0.0.1:<port>, if any
#        helpers.sh stop <port>     stops that helper and waits for the port to be free
#                                   (the launcher, which holds the lock already)
#        helpers.sh trim <port>     keeps <port>'s helper and the one opened last
#                                   before it; stops the rest (memory: 491 MB in all)
#        helpers.sh stop-all        stops every helper whose app is not on the screen
#        helpers.sh follow <app>    shuts hidden helpers; the launcher retains its
#                                   last page. Other apps and external native apps
#                                   trigger guarded cleanup as a fallback.
D="$(dirname "$0")/.."; . "$D/env.sh"; . "$D/lock.sh"
. "$D/home/apps.generated.sh"
if [ -n "${KLINUX_WARM_HELPERS:-}" ]; then
  WARM=$KLINUX_WARM_HELPERS
else
  _mem=$(awk '/^MemAvailable:/ {print $2; exit}' "${KLINUX_PROC_ROOT:-/proc}/meminfo" 2>/dev/null)
  if [ "${_mem:-0}" -ge 204800 ] 2>/dev/null; then WARM=5
  elif [ "${_mem:-0}" -ge 143360 ] 2>/dev/null; then WARM=3
  else WARM=2
  fi
fi

holder() {
  netstat -ltnp 2>/dev/null | awk -v at="127.0.0.1:$1" '$4 == at { split($7, p, "/"); print p[1]; exit }'
}
stop() {
  if [ -z "$(holder "$1")" ] && alive "$(cat "$ROOT/tmp/relay-$1.starting" 2>/dev/null)"; then return 1; fi
  pid=$(holder "$1")
  [ -z "$pid" ] || [ "$pid" = "$(cat "$ROOT/tmp/relay-$1.pid" 2>/dev/null)" ] || return 1
  identity=$(started "$pid")
  # retained helper outlives its page and any pending Mac write. Never stop it here.
  if app_retain_helper "$(name_of "$1")" && [ -n "$pid" ]; then
    grep -q '^open' "$ROOT/tmp/relay-$1.want" 2>/dev/null && tell "$1" shut
    return 0
  fi
  if [ -n "$pid" ] && [ "$(name_of "$1")" = loom ]; then
    if [ "$(cat "$ROOT/tmp/relay-$1.guard" 2>/dev/null)" = "$pid" ]; then
      # A failed retire remains distinguishable from an open helper on resume.
      echo retire >"$ROOT/tmp/relay-$1.want"
      # Keep a late acknowledgement: retrying must not throw it away.
      if [ "$(cat "$ROOT/tmp/relay-$1.safe" 2>/dev/null)" != "$pid" ]; then
        kill -USR1 "$pid" 2>/dev/null || return 1
        i=0
        while [ $i -lt 20 ] && [ "$(cat "$ROOT/tmp/relay-$1.safe" 2>/dev/null)" != "$pid" ]; do usleep 100000; i=$((i + 1)); done
      fi
      [ "$(cat "$ROOT/tmp/relay-$1.safe" 2>/dev/null)" = "$pid" ] || return 1
    else
      # Legacy Loom has no retirement handler. Its generation hold is authoritative.
      [ ! -e /tmp/klinux-awake.d/busy ] || return 1
    fi
  fi
  [ "$(holder "$1")" = "$pid" ] || return 1
  if [ -n "$pid" ] && [ -f "$D/power/relayd.sh" ] && [ "$pid" = "$(cat "$ROOT/tmp/klinux-relayd.pid" 2>/dev/null)" ]; then
    # Shared daemon: only ever stop this app's port via its control channel, never kill the daemon process.
    sh "$D/power/relayd.sh" call "/api/stop?port=$1" >/dev/null 2>&1
    rm -f "$ROOT/tmp/relay-$1.pid" "$ROOT/tmp/relay-$1.want" "$ROOT/tmp/relay-$1.safe" "$ROOT/tmp/relay-$1.guard"
    [ -z "$(holder "$1")" ]
    return $?
  fi
  rm -f "$ROOT/tmp/relay-$1.pid" "$ROOT/tmp/relay-$1.want" "$ROOT/tmp/relay-$1.safe" "$ROOT/tmp/relay-$1.guard"
  [ -n "$pid" ] || return 0
  [ "$(started "$pid")" = "$identity" ] || return 1
  [ "$(holder "$1")" = "$pid" ] || return 1
  kill "$pid" 2>/dev/null
  i=0   # gone in a tenth of a second or so; still there after 5 s (busy on a slow request): killed outright
  while [ $i -lt 100 ] && [ -n "$(holder "$1")" ]; do usleep 50000; i=$((i + 1)); done
  [ -n "$(holder "$1")" ] || return 0
  [ "$(holder "$1")" = "$pid" ] && [ "$(started "$pid")" = "$identity" ] || return 1
  kill -9 "$pid" 2>/dev/null
  i=0
  while [ $i -lt 20 ] && [ -n "$(holder "$1")" ]; do usleep 100000; i=$((i + 1)); done
  [ -z "$(holder "$1")" ]
}
port_of() { p=${1##*/relay-}; echo "${p%%.*}"; }
name_of() { cat "$ROOT/tmp/relay-$1.name" 2>/dev/null; }
front() { lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null; }
# with <port> <fn...>: runs fn under the port's app lock; skipped if a launch (or another
# change) of that app is under way. A helper with no .name (started by older code) has no lock.
with() {
  w=$1; shift
  nm=$(name_of "$w")
  [ -n "$nm" ] || { "$@"; return; }
  L=/tmp/klinux-launch-$nm
  lock_take "$L" keeper 20 || return 0
  "$@"; r=$?
  lock_give "$L"
  return $r
}
tell() {     # tell <port> <want>: written whole, then the helper is woken to read it
  echo "$2" >"$ROOT/tmp/relay-$1.want.part" && mv -f "$ROOT/tmp/relay-$1.want.part" "$ROOT/tmp/relay-$1.want"
  [ "$(name_of "$1")" = loom ] && return 0
  pid=$(holder "$1")
  if [ -n "$pid" ] && [ -f "$D/power/relayd.sh" ] && [ "$pid" = "$(cat "$ROOT/tmp/klinux-relayd.pid" 2>/dev/null)" ]; then
    sh "$D/power/relayd.sh" call "/api/signal?port=$1" >/dev/null 2>&1
    return 0
  fi
  [ -n "$pid" ] && [ "$pid" = "$(cat "$ROOT/tmp/relay-$1.pid" 2>/dev/null)" ] && kill -USR1 "$pid" 2>/dev/null
}
effective_front() {
  f=$(front)
  if [ "$f" = net.klinux.home ]; then
    sa=$(cat /tmp/klinux-shell-app 2>/dev/null)
    [ -n "$sa" ] && echo "net.klinux.$sa" && return
  fi
  echo "$f"
}
# These run under the lock and look again: the app may have been opened since the look that chose it.
retire() {   # retire <port>: stopped unless its app is the one on the screen
  [ "$(effective_front)" = "net.klinux.$(name_of "$1")" ] && return 0
  stop "$1"
}
rank() {     # rank <port>: how many helpers were opened after this one
  k=0
  for f in $(ls -t "$ROOT"/tmp/relay-*.pid 2>/dev/null); do
    [ "$(port_of "$f")" = "$1" ] && { echo $k; return; }
    k=$((k + 1))
  done
  echo $k
}
past() {     # past <port> <kept port>: stopped only if still past the newest WARM (the kept one counted in)
  r=$(rank "$1"); [ "$(rank "$2")" -gt "$r" ] && r=$((r + 1))
  [ "$r" -lt "$WARM" ] && return 0
  retire "$1"
}
shut() {     # shut <port> <front>: still open and its app still off the screen
  grep -q '^open' "$ROOT/tmp/relay-$1.want" 2>/dev/null || return 0
  [ "$(front)" = "$2" ] || return 0
  tell "$1" shut
}
# Closing: an app is done with once the launcher or another of ours is in front, since every
# Close goes to the launcher. Pages and helpers are found by what runs, not by files alone.
ours() { case "$1" in net.klinux.*) return 0 ;; esac; return 1; }
pages() { for p in $(pgrep mesquite); do { tr '\0' ' ' <"/proc/$p/cmdline"; echo; } 2>/dev/null | sed -n 's/.*mesquite -l net[.]klinux[.]\([a-z0-9]*\) .*/\1/p'; done; }
ports_of() { for f in "$ROOT"/tmp/relay-*.name; do [ -e "$f" ] && [ "$(cat "$f" 2>/dev/null)" = "$1" ] && port_of "$f"; done; }
end() {      # end <name> <front|launcher>: close page, shut retained helper or stop ordinary helper
  [ "$2" = launcher ] || [ "$(front)" = "$2" ] || return 1
  # Drain/fence the helper before closing its page. A refusal leaves the page intact.
  for p in $(ports_of "$1"); do stop "$p" || return 1; done
  if pgrep -f "mesquite -l net[.]klinux[.]$1 " >/dev/null; then
    lipc-set-prop com.lab126.appmgrd stop "app://net.klinux.$1" 2>/dev/null
    n=0; while [ $n -lt 100 ] && pgrep -f "mesquite -l net[.]klinux[.]$1 " >/dev/null; do usleep 50000; n=$((n + 1)); done
    pgrep -f "mesquite -l net[.]klinux[.]$1 " >/dev/null && return 1
  fi
  rm -rf "/var/local/mesquite/net.klinux.$1" 2>/dev/null
  rm -f "/tmp/klinux-page-$1"
  app_retain_helper "$1" || for p in $(ports_of "$1"); do rm -f "$ROOT/tmp/relay-$p.name"; done
  return 0

}
close_others() {    # close_others <front>: every app of ours beyond the warm page limit
  warm_keep=0
  case "$1" in
    net.klinux.home|net.klinux.loom) ;;
    net.klinux.*)
      if [ -f "$D/power/warm-limit.sh" ]; then
        wl=$(sh "$D/power/warm-limit.sh" 2>/dev/null)
        [ "${wl:-1}" -gt 1 ] 2>/dev/null && warm_keep=$((wl - 1))
      fi ;;
  esac
  kept_warm=0
  raw=$( { pages; for f in "$ROOT"/tmp/relay-*.name; do [ -e "$f" ] && [ -n "$(holder "$(port_of "$f")")" ] && cat "$f"; done; } | sort -u)
  ordered=$(for nm in $raw; do
    ts=$(stat -c %Y "/tmp/klinux-page-$nm" 2>/dev/null || echo 0)
    echo "$ts $nm"
  done | sort -rn | awk '{print $2}')
  for nm in $ordered; do
    [ "$nm" = home ] || [ "net.klinux.$nm" = "$1" ] && continue
    if [ "$warm_keep" -gt 0 ] && [ "$kept_warm" -lt "$warm_keep" ] && [ "$nm" != loom ] && pgrep -f "mesquite -l net[.]klinux[.]$nm " >/dev/null; then
      kept_warm=$((kept_warm + 1))
      continue
    fi
    # Busy generation cannot retire. Do not hold the switch lock for repeated
    # two-second handshakes; reconsider once its busy hold has gone away.
    [ "$nm" != loom ] || [ ! -e /tmp/klinux-awake.d/busy ] || continue
    L=/tmp/klinux-launch-$nm
    lock_take "$L" keeper 20 || continue      # being launched: left to the launch
    end "$nm" "$1" || echo "$(cut -d' ' -f1 /proc/uptime) cleanup blocked: $nm unfinished or page still alive" >>/tmp/klinux-page.log
    lock_give "$L"
  done
}
again() {    # again <port>: still shut, its page in front again
  grep -q '^shut' "$ROOT/tmp/relay-$1.want" 2>/dev/null || return 0
  tell "$1" "open keeper.$(cut -d' ' -f1 /proc/uptime)"
}

case "$1" in
  ports) ports_of "$2" ;;
  pages) pages ;;
  end) end "$2" "$3" ;;
  close-pages)
    KL=/mnt/us/klinux; NAME=external
    say() { echo "$(cut -d' ' -f1 /proc/uptime) external: $*" >>/tmp/klinux-page.log; }
    . "$KL/device/launcher/page.sh"
    lock_take /tmp/klinux-page-switch native 100 || { page_fail "Another app is still closing. Try again"; exit 1; }
    trap 'lock_give /tmp/klinux-page-switch' EXIT
    page_switch ;;
  holder) holder "$2" ;;
  stop) stop "$2" ;;
  trim)
    for f in $(ls -t "$ROOT"/tmp/relay-*.pid 2>/dev/null); do
      p=$(port_of "$f")
      [ "$p" -gt 0 ] 2>/dev/null || continue
      [ "$p" = "$2" ] || with "$p" past "$p" "$2"
    done ;;
  stop-all)
    for f in "$ROOT"/tmp/relay-*.pid; do
      [ -e "$f" ] || continue
      p=$(port_of "$f")
      [ "$p" -gt 0 ] 2>/dev/null || continue
      with "$p" retire "$p"
    done ;;
  follow)
    lock_take /tmp/klinux-page-switch keeper || exit 0
    trap 'lock_give /tmp/klinux-page-switch' EXIT
    [ -n "$2" ] || exit 0       # no answer is no news: nothing is changed on it
    # The launcher retains the last page indefinitely. Other entry points still clean up.
    case "$2" in
      com.lab126.screensaver) ;;
      net.klinux.home)
        pidof doom snake puzzles kterm xterm >/dev/null && close_others "$2" ;;
      net.klinux.*) close_others "$2" ;;
      *) pidof doom snake puzzles kterm xterm >/dev/null && close_others "$2" ;;
    esac
    shell_app=$(cat /tmp/klinux-shell-app 2>/dev/null)
    for f in "$ROOT"/tmp/relay-*.want; do
      [ -e "$f" ] || continue
      p=$(port_of "$f"); nm=$(name_of "$p")
      [ -n "$nm" ] || continue
      case "$(cat "$f" 2>/dev/null)" in
        open*)
          if [ "$2" = "net.klinux.$nm" ] || { [ "$2" = "net.klinux.home" ] && [ "$nm" = "$shell_app" ]; }; then
            :
          else
            with "$p" shut "$p" "$2"
          fi ;;
        shut*) [ "$2" = "net.klinux.$nm" ] && pgrep -f "mesquite -l net[.]klinux[.]$nm" >/dev/null && with "$p" again "$p" ;;
      esac
    done
    true ;;
  *) echo "usage: $0 holder|stop|trim <port> | stop-all | follow <activeApp>"; exit 1 ;;
esac
