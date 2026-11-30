#!/bin/sh
# Opens one of the touch apps in klinux/apps: registers its page as a Kindle
# app, shows it, and starts its local helper inside the Alpine image behind it,
# or keeps the one already running.
# Usage: webapp.sh <name> <port> [first screen]     e.g. webapp.sh reader 8380
#        webapp.sh <name>                          a page with no helper (Minesweeper)
# Each step is noted with the Kindle's uptime on stdout (the library entry's
# /tmp/klinux-<name>-launch.log); the helper notes when it is ready in /tmp/klinux-<name>.log.
NAME="$1"; PORT="$2"; START="$3"
APP_ID="net.klinux.$NAME"
[ "$NAME" = notes ] && NET=no
KL=/mnt/us/klinux
. "$KL/device/home/apps.generated.sh"
# Only installed apps open: files left from an app dropped from the registry must not run unprotected.
if ! app_lookup "$NAME"; then
  echo "$NAME is not installed" >/tmp/klinux-launch-error
  echo "$NAME: not in the app registry; not opened"
  exit 1
fi
APP_DIR="$KL/apps/$NAME/static"
[ "$NAME" = loom ] && APP_DIR="$KL/loom/loomlib/web/static"
ROOT=/var/tmp/alpine
PYC=/var/cache/klinux-pyc           # in the image: the code sits on FAT, where no .pyc is kept
DEPLOYED="$ROOT/var/lib/klinux/deployed"     # touched by bin/deploy
say() {
  line="$(cut -d' ' -f1 /proc/uptime) $NAME: $*"
  echo "$line"
  echo "$line" >>/tmp/klinux-page.log
}
if [ "$4" = resume ]; then say "resume $NAME"; else say "open $NAME"; fi
# Apps declaring an activity lease use the host controls helper, also when opened from Books.
app_activity_lease "$NAME" && sh "$KL/device/home/controls.sh"

# One launch of an app at a time: a second tap while it opens does nothing. The
# same lock is taken by the keeper whenever it shuts, reopens or stops this
# app's helper (power/helpers.sh), for a moment: a launch waits for that.
. "$KL/device/lock.sh"
SWITCH=/tmp/klinux-page-switch
LOCK=/tmp/klinux-launch-$NAME
n=0
# Waits up to 10 s for the switch; KL_SWITCH_WAIT (tenths) is only for tests on slow machines.
until lock_take "$SWITCH" "launch:$NAME"; do
  if [ "$(lock_role "$SWITCH")" = "launch:$NAME" ]; then say "already opening"; exit 0; fi
  n=$((n + 1))
  if [ "$n" -ge "${KL_SWITCH_WAIT:-100}" ]; then
    say "switch blocked: another launch or cleanup is still running"
    echo "Cannot open $NAME: another launch or cleanup is still running. Try again." >/tmp/klinux-launch-error
    exit 1
  fi
  usleep 100000
done
LOCK=/tmp/klinux-launch-$NAME
n=0
until lock_take "$LOCK" launch; do
  role=$(lock_role "$LOCK")
  [ "$role" = launch ] && { say "already opening"; lock_give "$SWITCH"; exit 0; }
  n=$((n + 1))
  if [ "$n" -ge 50 ]; then
    say "lock held by ${role:-?} for 5 s"
    echo "Cannot open $NAME: its helper is still being cleaned up. Try again." >/tmp/klinux-launch-error
    lock_give "$SWITCH"; exit 1
  fi
  usleep 100000
done
trap 'lock_give "$LOCK"; lock_give "$SWITCH"; rm -f "/tmp/klinux-page-born-$$"' EXIT
trap 'exit 1' INT TERM
# The child owns this identity until bind; a focus cannot launch a second Python.
STARTING="$ROOT/tmp/relay-$PORT.starting"
if [ -n "$PORT" ] && [ -z "$(sh "$KL/device/power/helpers.sh" holder "$PORT")" ] &&
   alive "$(cat "$STARTING" 2>/dev/null)"; then
  say "helper already starting"
  exit 0
fi
rm -f "$STARTING"
# Focus/ongo must not rotate an open helper's key or repeat launch side effects.
if [ "$4" = resume ]; then
  [ "$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)" = "$APP_ID" ] || exit 0
  [ -n "$PORT" ] || exit 0
  held=$(sh "$KL/device/power/helpers.sh" holder "$PORT")
  if [ -n "$held" ]; then
    [ "$held" = "$(cat "$ROOT/tmp/relay-$PORT.pid" 2>/dev/null)" ] || exit 1
    if { [ "$NAME" != loom ] && [ ! -f "$APP_DIR/key.js" ]; } || grep -Eq '^(shut|retire)' "$ROOT/tmp/relay-$PORT.want" 2>/dev/null; then
      if [ "$NAME" = loom ]; then
        [ "$(cat "$ROOT/tmp/relay-$PORT.guard" 2>/dev/null)" != "$held" ] || kill -USR2 "$held" 2>/dev/null
        echo "open resume.$$" >"$ROOT/tmp/relay-$PORT.want"
      else
        echo "open resume.$$" >"$ROOT/tmp/relay-$PORT.want.part"
        mv -f "$ROOT/tmp/relay-$PORT.want.part" "$ROOT/tmp/relay-$PORT.want"
        if [ -f "$KL/device/power/relayd.sh" ] && [ "$held" = "$(cat "$ROOT/tmp/klinux-relayd.pid" 2>/dev/null)" ]; then
          sh "$KL/device/power/relayd.sh" call "/api/signal?port=$PORT" >/dev/null 2>&1
        else
          kill -USR1 "$held" 2>/dev/null
        fi
      fi
    fi
    exit 0
  fi
fi
# Fast path for warm reopen from Home: when this app's page and helper are
# already warm and current, skip mount/sqlite/page_switch/netstat and bring it
# straight to the front.
if [ "$4" != resume ] && [ -z "$START" ] && [ "$NAME" != loom ] && [ -f "/tmp/klinux-reg-$APP_ID" ] && [ -f "/tmp/klinux-page-$NAME" ]; then
  . "$KL/device/launcher/page.sh"
  fast_cur=$(page_identity "$NAME")
  if [ -n "$fast_cur" ] && [ "$fast_cur" = "$(cat "/tmp/klinux-page-$NAME" 2>/dev/null)" ] &&
     { [ ! -e "$DEPLOYED" ] || [ "$(stat -c %Y "/tmp/klinux-page-$NAME")" -gt "$(stat -c %Y "$DEPLOYED")" ]; }; then
    fast_ok=1
    if [ -n "$PORT" ]; then
      fast_pid=$(cat "$ROOT/tmp/relay-$PORT.pid" 2>/dev/null)
      if [ -n "$fast_pid" ] && kill -0 "$fast_pid" 2>/dev/null &&
         { [ ! -e "$DEPLOYED" ] || [ "$ROOT/tmp/relay-$PORT.pid" -nt "$DEPLOYED" ]; } &&
         [ -f "$APP_DIR/key.js" ] && grep -q '^open' "$ROOT/tmp/relay-$PORT.want" 2>/dev/null; then
        :
      else
        fast_ok=0
      fi
    fi
    if [ "$fast_ok" = 1 ] && [ "$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)" = net.klinux.home ]; then
      say "fast warm reopen $NAME pid=${fast_cur%%:*}"
      lipc-set-prop com.lab126.appmgrd start "app://$APP_ID"
      n=0
      while [ $n -lt 100 ]; do
        [ "$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)" = "$APP_ID" ] && { say "page in front"; exit 0; }
        usleep 50000; n=$((n + 1))
      done
    fi
  fi
fi
# The keeper counts this launch as in use (the lock above) and stops it all once the app is closed.
sh "$KL/device/mount.sh" >/dev/null 2>&1 || exit 1
sh "$KL/device/power/keeper.sh" >/dev/null 2>&1 </dev/null &

REG_MARK="/tmp/klinux-reg-$APP_ID"
if [ ! -f "$REG_MARK" ]; then
  CMD="/usr/bin/mesquite -l $APP_ID -c file://$APP_DIR/"
  have=$(sqlite3 /var/local/appreg.db "SELECT (SELECT count(*) > 0 FROM associations WHERE handlerId='$APP_ID' AND contentId='GL:$APP_ID') || '|' ||
    (SELECT group_concat(name || '=' || value, '|') FROM (SELECT name, value FROM properties
      WHERE handlerId='$APP_ID' AND name IN ('command', 'lipcId', 'supportedOrientation') ORDER BY name));" </dev/null 2>/dev/null)
  if [ "$have" = "1|command=$CMD|lipcId=$APP_ID|supportedOrientation=U" ]; then
    touch "$REG_MARK" 2>/dev/null
  elif sqlite3 /var/local/appreg.db <<SQL
INSERT OR IGNORE INTO interfaces (interface) VALUES ('application');
INSERT OR IGNORE INTO handlerIds (handlerId) VALUES ('$APP_ID');
INSERT OR IGNORE INTO associations (handlerId, interface, contentId, defaultAssoc)
    VALUES ('$APP_ID', 'application', 'GL:$APP_ID', 0);
INSERT OR REPLACE INTO properties (handlerId, name, value) VALUES ('$APP_ID', 'lipcId', '$APP_ID');
INSERT OR REPLACE INTO properties (handlerId, name, value)
    VALUES ('$APP_ID', 'command', '$CMD');
INSERT OR REPLACE INTO properties (handlerId, name, value) VALUES ('$APP_ID', 'supportedOrientation', 'U');
SQL
  then
    touch "$REG_MARK" 2>/dev/null
  else
    exit 1
  fi
fi
say registered

. "$KL/device/launcher/page.sh"
# A show hook may arrive after the user has already left. It must not steal focus.
if [ "$4" = resume ] && [ "$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)" != "$APP_ID" ]; then exit 0; fi
page_prepare || exit 1

# The helper: kept if the one on the port is the one this app started after the
# last deploy (its pid file names it and is newer than the stamp), else a fresh
# one. $NAME is replaced only on its own open, after a fresh key proves writes quiet. An open helper keeps its key;
# reopening a shut helper writes a new key (SIGUSR1: $NAME locks first). The keeper
# shuts it whenever the app leaves the screen (power/helpers.sh follow).
# The helper is told through its .want file (relay/httpd.py): "open <this launch>".
KEPT=""
if [ -n "$PORT" ]; then
  PIDF="$ROOT/tmp/relay-$PORT.pid"
  WANT="$ROOT/tmp/relay-$PORT.want"
  HELD=$(sh "$KL/device/power/helpers.sh" holder "$PORT")
  if [ -n "$HELD" ] && [ "$HELD" != "$(cat "$PIDF" 2>/dev/null)" ]; then
    page_fail "$NAME cannot start: its port is taken"; exit 1
  fi
  echo "$NAME" >"$ROOT/tmp/relay-$PORT.name"
  RETAINED_OLD=0
  if app_retain_helper "$NAME" && [ -n "$HELD" ] && [ -e "$DEPLOYED" ] && [ ! "$PIDF" -nt "$DEPLOYED" ]; then
    RETAINED_OLD=1
    # A prior pending write may have kept old Python behind a newer page. Close
    # that page too before proving quiet, so it cannot submit a new user write.
    page_end "$NAME" || { page_fail "$NAME is still closing. Try again"; exit 1; }
    PAGE_REUSED=0
  fi
  if [ -n "$HELD" ] && [ "$RETAINED_OLD" = 0 ] && { [ "$NAME" = loom ] || [ -f "$APP_DIR/key.js" ]; } &&
     { app_retain_helper "$NAME" || [ "$PIDF" -nt "$DEPLOYED" ]; } &&
     grep -q '^open' "$WANT" 2>/dev/null; then
    KEPT=$HELD
    say "helper already open ($KEPT)"
  else
    echo "open $$.$(cut -d' ' -f1 /proc/uptime)" >"$WANT.part" && mv -f "$WANT.part" "$WANT"
    [ "$NAME" = loom ] || rm -f "$APP_DIR/key.js"
    DAEMON_PID=""
    [ -f "$KL/device/power/relayd.sh" ] && DAEMON_PID=$(cat "$ROOT/tmp/klinux-relayd.pid" 2>/dev/null)
    if [ "$NAME" != loom ] && [ -n "$HELD" ] &&
       { app_retain_helper "$NAME" || { [ -z "$START" ] && [ "$PIDF" -nt "$DEPLOYED" ]; }; }; then
      if [ -n "$DAEMON_PID" ] && [ "$HELD" = "$DAEMON_PID" ]; then
        if sh "$KL/device/power/relayd.sh" call "/api/signal?port=$PORT" >/dev/null 2>&1; then
          KEPT=$HELD
          app_retain_helper "$NAME" || touch "$PIDF"
          say "helper kept ($KEPT)"
        fi
      elif kill -USR1 "$HELD" 2>/dev/null; then
        KEPT=$HELD
        app_retain_helper "$NAME" || touch "$PIDF"
        say "helper kept ($KEPT)"
      fi
    fi
  fi
fi

show() {
  # From the launcher (net.klinux.home, or the scriptlet runner it opens apps through), straight
  # to the app. From Amazon's home screen it is asked for first, as before.
  now=$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)
  say "in front: $now"
  case "$now" in
    net.klinux.home|"$APP_ID") ;;
    tech.hackerdude.shell_integration.launcher) [ -f "$KL/home-launcher" ] || { lipc-set-prop com.lab126.appmgrd start "app://com.lab126.booklet.home"; sleep 1; } ;;
    *) lipc-set-prop com.lab126.appmgrd start "app://com.lab126.booklet.home"; sleep 1 ;;
  esac
  show_start=$(cut -d' ' -f1 /proc/uptime)
  lipc-set-prop com.lab126.appmgrd start "app://$APP_ID"
  # Count elapsed uptime, including slow appmgr calls; a queued start gets one
  # re-ask beyond the runner's flash timeout, never a stream of duplicate starts.
  reasked=0
  while :; do
    elapsed=$(awk -v start="$show_start" '{print $1 - start}' /proc/uptime)
    awk -v elapsed="$elapsed" 'BEGIN {exit !(elapsed >= 15)}' && break
    front=$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)
    [ "$front" = "$APP_ID" ] && { say "page in front"; return; }      # in front counts even when the read itself ran past the cap
    elapsed=$(awk -v start="$show_start" '{print $1 - start}' /proc/uptime)
    if [ "$reasked" = 0 ] && awk -v elapsed="$elapsed" 'BEGIN {exit !(elapsed >= 6)}'; then
      reasked=1
      say "start re-asked"
      lipc-set-prop com.lab126.appmgrd start "app://$APP_ID"
    fi
    usleep 50000
  done
  say "page not in front after 15 s"
  return 1
}


if [ -n "$PORT" ]; then
  if [ "$NAME" = loom ] && [ -n "$HELD" ] && { [ "$PIDF" -nt "$DEPLOYED" ] || [ -e /tmp/klinux-awake.d/busy ]; }; then
    KEPT=$HELD
    [ "$(cat "$ROOT/tmp/relay-$PORT.guard" 2>/dev/null)" != "$HELD" ] || kill -USR2 "$HELD" 2>/dev/null
  fi
  if [ -n "$KEPT" ] && [ "$NAME" != loom ]; then
    n=0   # its new key, normally within a tenth of a second; none in 3 s: replaced below
    while [ $n -lt 30 ] && [ ! -f "$APP_DIR/key.js" ]; do usleep 100000; n=$((n + 1)); done
    if [ -f "$APP_DIR/key.js" ]; then say "kept helper keyed"; elif app_retain_helper "$NAME"; then say "$NAME write settling; page will wait for key"; else say "kept helper did not answer"; KEPT=""; fi
  fi
  if app_retain_helper "$NAME" && [ -n "$HELD" ]; then
    KEPT=$HELD
    if [ "$RETAINED_OLD" = 1 ] && [ -f "$APP_DIR/key.js" ]; then
      # page_prepare closed the obsolete page. USR1's fresh key proves even a
      # legacy helper has drained user writes. stop is deliberately a $NAME no-op.
      identity=$(started "$HELD")
      [ "$(sh "$KL/device/power/helpers.sh" holder "$PORT")" = "$HELD" ] &&
        alive "$HELD $identity" || { page_fail "$NAME is restarting. Try again"; exit 1; }
      if [ -n "$DAEMON_PID" ] && [ "$HELD" = "$DAEMON_PID" ]; then
        sh "$KL/device/power/relayd.sh" call "/api/stop?port=$PORT" >/dev/null 2>&1 || exit 1
      else
        kill "$HELD" 2>/dev/null || exit 1
      fi
      n=0
      while [ -n "$(sh "$KL/device/power/helpers.sh" holder "$PORT")" ]; do
        n=$((n + 1)); [ "$n" -lt 50 ] || { page_fail "$NAME is still closing. Try again"; exit 1; }
        usleep 100000
      done
      rm -f "$PIDF" "$APP_DIR/key.js"
      KEPT=""
      say "old $NAME helper drained and replaced"
    fi
  fi
  if [ -z "$KEPT" ]; then
    if [ -n "$HELD" ] || alive "$(cat "$STARTING" 2>/dev/null)"; then
      sh "$KL/device/power/helpers.sh" stop "$PORT" || { page_fail "$NAME is still working. Try again soon"; exit 1; }
    else
      rm -f "$PIDF" "$WANT" "$ROOT/tmp/relay-$PORT.safe" "$ROOT/tmp/relay-$PORT.guard"
    fi
    say "port free"
    # stop took the .want file with the old helper: said again, or the keeper would
    # never shut this one when the app leaves the screen
    echo "open $$.$(cut -d' ' -f1 /proc/uptime)" >"$WANT.part" && mv -f "$WANT.part" "$WANT"
    if [ "$NAME" = loom ]; then
      setsid sh "$KL/device/enter.sh" /usr/local/bin/loom --touch >/tmp/loom-touch.log 2>&1 </dev/null &
      child=$!
      echo "$child $(started "$child")" >"$STARTING"
      say "helper started"
    elif [ -f "$KL/device/power/relayd.sh" ] && sh "$KL/device/power/relayd.sh" call "/api/start?app=$NAME&port=$PORT&start=$START&log=/tmp/klinux-$NAME.log"; then
      say "helper started (daemon)"
    else
      APPS_DIR=/mnt/us/klinux/apps
      [ -d "$ROOT/mnt/base-us/klinux/apps" ] && APPS_DIR=/mnt/base-us/klinux/apps
      setsid sh "$KL/device/enter.sh" /bin/sh -c "cd $APPS_DIR && RELAY_START=$START PYTHONPYCACHEPREFIX=$PYC exec python3 -m $NAME" \
        >"/tmp/klinux-$NAME.log" 2>&1 </dev/null &
      child=$!
      echo "$child $(started "$child")" >"$STARTING"
      say "helper started"
    fi
  fi
  sh "$KL/device/power/helpers.sh" trim "$PORT" >/dev/null 2>&1 </dev/null &      # at most two kept warm
fi

# These apps read from the Mac over the tailnet; Tailscale starts after the
# helper and behind the page, so it does not hold either up. NET=no is for an
# app that works without it (Notes: its helper starts Tailscale only for a backup).
if [ "$NET" != "no" ]; then
  NICE=""; command -v nice >/dev/null 2>&1 && NICE="nice -n 10"
  $NICE sh "$KL/device/net/tailscale.sh" start >/dev/null 2>&1 </dev/null &
fi

# A Bluetooth keyboard types into these apps too, when BT Manager has Bluetooth on
# and the keyboard is connected. Nothing here turns Bluetooth on (README).
if [ "$NAME" = loom ]; then
  setsid sh "$KL/device/power/busy.sh" >/dev/null 2>&1 </dev/null &
fi
if [ "$4" != resume ] || [ "$PAGE_REUSED" != 1 ]; then show || exit 1; fi
page_started
