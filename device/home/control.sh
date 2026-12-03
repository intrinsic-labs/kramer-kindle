#!/bin/sh
# One request from the launcher's control strip (apps/home/static/controls.js),
# run by controls.sh for each connection: does what the path says, then
# answers with how things stand (and a sum of the page's own files, so a
# page older than its files reloads). /shell-open also answers with the app's
# static-file sum so Home can replace an old warm iframe. Paths: /state, /frontlight?to=0|1, /light?to=N, /dark?to=0|1,
# /wifi?to=0|1, /bt?to=0|1, /plane?to=0|1, /turn?to=0|1, /awake?to=0|1. Loopback only;
# it changes the light, the display's inverted mode, the radios (radios.sh), which way up the
# launcher's own window is (turn.sh, which also picks the sleep-screen
# pictures) and STAY AWAKE (Asher's sleep block, power/awake.sh's STAY holder),
# and launches allowlisted touch-app entries through /open?app=<name>.
# /switch closes retained pages through the same gate before a runner entry.
CR=$(printf '\r')
read -r line
# The rest of the request is read to its blank line: closing with it unread
# resets the connection, and the page never sees the answer.
while read -r head; do [ -z "${head%"$CR"}" ] && break; done
path=${line#* }; path=${path%% *}
# Other controls need no app registry (and keep working independently of it).
case "$path" in
  /open?app=*|/resume?app=*|/shell-open?app=*|/shell-close?app=*) . "$(dirname "$0")/apps.generated.sh" ;;
esac
to=$(printf '%s' "$path" | sed -n 's/.*[?&]to=\([0-9]*\).*/\1/p')
# Composer activity uses its own timed hold. No switch or transfer hold is touched.
case "$path" in
  /prefs|'/prefs?icons=0'|'/prefs?icons=1')
    prefs=/mnt/us/klinux/prefs
    case "$path" in
      '/prefs?icons='*)
        mkdir -p "$prefs" || exit 1
        # Atomic replacement: a reader never sees a partially written setting.
        value=${path##*=}
        tmp="$prefs/icons.$$"
        printf '%s\n' "$value" >"$tmp" && mv "$tmp" "$prefs/icons" || exit 1 ;;
    esac
    icons=$(cat "$prefs/icons" 2>/dev/null)
    [ "$icons" = 1 ] || icons=0
    body="{\"icons\":$icons}"
    printf 'HTTP/1.0 200 OK\r\nContent-Type: application/json\r\nContent-Length: %s\r\nAccess-Control-Allow-Origin: *\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n%s' "${#body}" "$body"
    exit 0 ;;
  /typing?to=1|/typing?to=0)
    if [ "$path" = '/typing?to=1' ]; then
      sh "$(dirname "$0")/../power/hold.sh" 180 activity >/dev/null 2>&1
    else
      sh "$(dirname "$0")/../power/hold.sh" off activity >/dev/null 2>&1
    fi
    printf 'HTTP/1.0 200 OK\r\nContent-Type: application/json\r\nContent-Length: 11\r\nConnection: close\r\n\r\n{"ok":true}'
    exit 0 ;;
  /switch)
    if sh /mnt/us/klinux/device/power/helpers.sh close-pages >/dev/null 2>&1; then
      status='200 OK'; body=''
    else
      status='409 Conflict'
      body=$(cat /tmp/klinux-launch-error 2>/dev/null | tr -cd 'a-zA-Z0-9 .,:')
    fi
    printf 'HTTP/1.0 %s\r\nContent-Type: text/plain\r\nContent-Length: %s\r\nAccess-Control-Allow-Origin: *\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n%s' "$status" "${#body}" "$body"
    exit 0 ;;
  /resume?app=*)
    app=${path#*/resume?app=}
    app_lookup "$app" || app=
    [ -z "$app" ] || sh /mnt/us/klinux/device/launcher/webapp.sh "$app" "$port" "" resume >>"/tmp/klinux-$app-launch.log" 2>&1
    printf 'HTTP/1.0 200 OK\r\nContent-Type: application/json\r\nContent-Length: 2\r\nAccess-Control-Allow-Origin: *\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n{}'
    exit 0 ;;
  /shell-open?app=*)
    app=${path#*/shell-open?app=}
    app_lookup "$app" || entry=
    # key.js and build.js are written by helpers, not by a deploy.
    app_sum=
    if [ -n "$entry" ] && [ "$app" != loom ]; then
      app_sum=$(find "/mnt/us/klinux/apps/$app/static" -type f ! -name key.js ! -name key.js.part ! -name build.js ! -name build.js.part ! -name 'kept-*.js' 2>/dev/null |
        sort | xargs stat -c '%n:%s:%Y' 2>/dev/null | md5sum | cut -c1-32)      # one stat for all (static names have no spaces)
    fi
    mem=$(awk '/^MemAvailable:/ {print $2; exit}' "${KLINUX_PROC_ROOT:-/proc}/meminfo" 2>/dev/null)
    wlim=2
    if [ "${mem:-0}" -ge 204800 ] 2>/dev/null; then wlim=5
    elif [ "${mem:-0}" -ge 143360 ] 2>/dev/null; then wlim=3
    elif [ "${mem:-0}" -ge 97280 ] 2>/dev/null; then wlim=2
    elif [ "${mem:-0}" -gt 0 ] 2>/dev/null; then wlim=1
    fi
    if [ -z "$entry" ] || [ "$app" = loom ]; then
      status='400 Bad Request'; body='{"ok":false}'
    elif [ -z "$port" ]; then
      echo "$app" >/tmp/klinux-shell-app
      status='200 OK'; body="{\"ok\":true,\"warmLimit\":$wlim,\"sum\":\"$app_sum\"}"
    else
      D="$(dirname "$0")/.."; . "$D/env.sh"; . "$D/lock.sh"
      status='503 Service Unavailable'; body='{"ok":false}'
      if lock_take /tmp/klinux-page-switch launch 30; then
        if sh "$D/power/relayd.sh" start >/dev/null 2>&1; then
          # Publish shell marker BEFORE open intent and remove stale key.js so
          # helpers.sh follow never shuts it and key.js proves fresh reopen completed.
          echo "$app" >/tmp/klinux-shell-app
          echo "$app" >"$ROOT/tmp/relay-$port.name"
          ready=0
          if app_retain_helper "$app" && [ -f "$ROOT/tmp/relay-$port.pid" ] && [ -e "$ROOT/var/lib/klinux/deployed" ] &&
             [ ! "$ROOT/tmp/relay-$port.pid" -nt "$ROOT/var/lib/klinux/deployed" ]; then
            sh "$D/power/relayd.sh" call "/api/replace?app=$app&port=$port&log=/tmp/klinux-$app-launch.log" >/dev/null 2>&1 && ready=1
          else
            rm -f "/mnt/us/klinux/apps/$app/static/key.js"
            echo "open shell.$(cut -d' ' -f1 /proc/uptime)" >"$ROOT/tmp/relay-$port.want.part" && mv -f "$ROOT/tmp/relay-$port.want.part" "$ROOT/tmp/relay-$port.want"
            sh "$D/power/relayd.sh" call "/api/start?app=$app&port=$port&log=/tmp/klinux-$app-launch.log" >/dev/null 2>&1 && ready=1
          fi
          if [ "$ready" = 1 ]; then
            i=0
            while [ $i -lt 40 ] && [ ! -f "/mnt/us/klinux/apps/$app/static/key.js" ]; do usleep 50000; i=$((i + 1)); done
            if [ -f "/mnt/us/klinux/apps/$app/static/key.js" ]; then
              touch "$ROOT/tmp/relay-$port.pid" 2>/dev/null
              status='200 OK'; body="{\"ok\":true,\"warmLimit\":$wlim,\"sum\":\"$app_sum\"}"
            else
              rm -f /tmp/klinux-shell-app
            fi
          else
            rm -f /tmp/klinux-shell-app
          fi
        fi
        lock_give /tmp/klinux-page-switch
      fi
      if [ "$status" = '200 OK' ]; then
        sh "$D/power/keeper.sh" >/dev/null 2>&1 </dev/null &
        sh "$D/power/helpers.sh" trim "$port" >/dev/null 2>&1 </dev/null &
        if app_tailnet_on_open "$app"; then
          sh "$D/net/tailscale.sh" start >/dev/null 2>&1 </dev/null &
        fi
      fi
    fi
    printf 'HTTP/1.0 %s\r\nContent-Type: application/json\r\nContent-Length: %s\r\nAccess-Control-Allow-Origin: *\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n%s' "$status" "${#body}" "$body"
    exit 0 ;;
  /shell-close?app=*)
    app=${path#*/shell-close?app=}
    app_lookup "$app" || entry=
    D="$(dirname "$0")/.."; . "$D/env.sh"; . "$D/lock.sh"
    if lock_take /tmp/klinux-page-switch launch 30; then
      [ "$(cat /tmp/klinux-shell-app 2>/dev/null)" = "$app" ] && rm -f /tmp/klinux-shell-app
      if [ -n "$entry" ] && [ -n "$port" ]; then
        echo shut >"$ROOT/tmp/relay-$port.want.part" && mv -f "$ROOT/tmp/relay-$port.want.part" "$ROOT/tmp/relay-$port.want"
        sh "$D/power/relayd.sh" call "/api/signal?port=$port" >/dev/null 2>&1
      fi
      lock_give /tmp/klinux-page-switch
    fi
    printf 'HTTP/1.0 200 OK\r\nContent-Type: application/json\r\nContent-Length: 11\r\nAccess-Control-Allow-Origin: *\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n{"ok":true}'
    exit 0 ;;
  /open?app=*)
    app=${path#*/open?app=}
    app_lookup "$app" || entry=
    if [ -n "$entry" ]; then
      setsid sh "/mnt/us/klinux/device/launcher/$entry" >/dev/null 2>&1 </dev/null &
      status='200 OK'
    else
      status='400 Bad Request'
    fi
    # Opening is an acknowledgment only: no radio/state reads or one-shot messages.
    printf 'HTTP/1.0 %s\r\nContent-Type: application/json\r\nContent-Length: 2\r\nAccess-Control-Allow-Origin: *\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n{}' "$status"
    exit 0 ;;
esac
max=$(lipc-get-prop com.lab126.powerd flMaxIntensity 2>/dev/null); max=${max:-24}
# Observe brightness set outside Home too, before an off request can erase it.
lastfile=/mnt/us/klinux/home-light
remember() {
  case "$1" in ''|*[!0-9]*) return ;; esac
  if [ "$1" -gt 0 ] && [ "$1" -le "$max" ]; then
    old=$(cat "$lastfile" 2>/dev/null)
    if [ "$old" != "$1" ]; then
      printf '%s\n' "$1" >"$lastfile.$$" && mv "$lastfile.$$" "$lastfile"
    fi
  fi
}
remember "$(lipc-get-prop com.lab126.powerd flIntensity 2>/dev/null)"
last=$(cat "$lastfile" 2>/dev/null)
case "$last" in ''|*[!0-9]*) last=12 ;; esac
[ "$last" -gt 0 ] && [ "$last" -le "$max" ] || last=$max
case "$path" in
  /frontlight?*)
    [ "$to" = 0 ] && lipc-set-prop com.lab126.powerd flIntensity 0
    [ "$to" = 1 ] && lipc-set-prop com.lab126.powerd flIntensity "$last" ;;
  /light*) [ -n "$to" ] && [ "$to" -le "$max" ] && lipc-set-prop com.lab126.powerd flIntensity "$to" ;;
  /dark*)  # The power service sets the light to 0 when the display's mode changes
           # (it logs "new flintensity=0"), so the light is put back afterwards.
           was=$(lipc-get-prop com.lab126.powerd flIntensity 2>/dev/null)
           [ "$to" = 1 ] && lipc-set-prop com.lab126.winmgr epdcMode Y8INV
           [ "$to" = 0 ] && lipc-set-prop com.lab126.winmgr epdcMode Y8
           sleep 1
           [ -n "$was" ] && lipc-set-prop com.lab126.powerd flIntensity "$was" ;;
  /turn*)  [ "$to" = 1 ] || [ "$to" = 0 ] && /bin/sh "$(dirname "$0")/turn.sh" "$to" >/dev/null 2>&1 ;;
  /wifi*)  sh "$(dirname "$0")/radios.sh" set wifi "$to" ;;
  /bt*)    sh "$(dirname "$0")/radios.sh" set bt "$to" ;;
  /plane*) sh "$(dirname "$0")/radios.sh" set plane "$to" ;;
  /awake*) [ "$to" = 1 ] && sh "$(dirname "$0")/../power/awake.sh" take stay
           [ "$to" = 0 ] && sh "$(dirname "$0")/../power/awake.sh" give stay ;;
esac
light=$(lipc-get-prop com.lab126.powerd flIntensity 2>/dev/null || echo 0)
remember "$light"
[ "$light" -gt 0 ] && last=$light
# STAY AWAKE is on only while his switch holds and the Kindle really is kept from sleeping, both read now.
[ -f /tmp/klinux-awake.d/stay ] && [ "$(lipc-get-prop com.lab126.powerd preventScreenSaver 2>/dev/null)" = 1 ] && awake=1 || awake=0
[ "$(lipc-get-prop com.lab126.winmgr epdcMode 2>/dev/null)" = Y8INV ] && dark=1 || dark=0
side=$(cat /mnt/us/klinux/home-side 2>/dev/null)      # none before a side was first kept: the page then turns itself
case "$side" in 0|1) side=",\"side\":$side" ;; *) side="" ;; esac
# A sum of the launcher's files: a page that started with other files reloads itself (static/fresh.js).
page=$(stat -c '%n:%s:%Y' /mnt/us/klinux/apps/home/static/* 2>/dev/null | md5sum | cut -c1-32)
# A native game ended since the last answer (device/games/run.sh): the page draws itself again, once (static/repaint.js).
repaint=""; rm /tmp/klinux-repaint 2>/dev/null && repaint=',"repaint":1'
case "$path" in
  /resume*|/open*) error="" ;;  # app recovery cannot consume a message meant for the launcher
  *) error=$(cat /tmp/klinux-launch-error 2>/dev/null | tr -cd 'a-zA-Z0-9 .,:' )
     rm -f /tmp/klinux-launch-error ;;
esac
body="{\"launchError\":\"$error\",\"light\":$light,\"lastLight\":$last,\"max\":$max,\"dark\":$dark$(sh "$(dirname "$0")/radios.sh" json),\"awake\":$awake$side$repaint,\"page\":\"$page\"}"
printf 'HTTP/1.0 200 OK\r\nContent-Type: application/json\r\nContent-Length: %s\r\nAccess-Control-Allow-Origin: *\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n%s' "${#body}" "$body"
