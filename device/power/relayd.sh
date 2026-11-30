#!/bin/sh
# Manages the shared Python helper daemon (apps/relay/daemon.py on 127.0.0.1:8376).
# Keeps one warm Python interpreter inside Alpine so opening a touch app skips
# the 2-3s Python cold start.
# Usage: relayd.sh start | call <path> | pid
D="$(dirname "$0")/.."; . "$D/env.sh"
PORT=8376
PIDF="$ROOT/tmp/klinux-relayd.pid"
KEYF="$ROOT/tmp/klinux-relayd.key"
PYC=/var/cache/klinux-pyc

call_body() {
  key=$(cat "$KEYF" 2>/dev/null)
  [ -n "$key" ] || return 1
  resp=$(printf 'GET %s HTTP/1.0\r\nHost: 127.0.0.1\r\nX-Relay-Key: %s\r\n\r\n' "$1" "$key" | nc 127.0.0.1 "$PORT" 2>/dev/null) || return 1
  case "$resp" in
    'HTTP/1.'*' 200 '*) printf '%s' "$resp"; return 0 ;;
    *) return 1 ;;
  esac
}

call() {
  call_body "$1" >/dev/null
}

case "$1" in
  pid)
    cat "$PIDF" 2>/dev/null
    ;;
  call)
    call "$2"
    ;;
  start)
    if health=$(call_body /api/health); then
      case "$health" in
        *'"stale": true'*)
          # Daemon predates the latest deploy: restart it if no apps are currently hosted.
          case "$health" in
            *'"apps": {}'*)
              old=$(cat "$PIDF" 2>/dev/null)
              [ -n "$old" ] && kill "$old" 2>/dev/null && usleep 200000
              rm -f "$PIDF" "$KEYF"
              ;;
            *) exit 0 ;;
          esac ;;
        *) exit 0 ;;
      esac
    fi
    sh "$D/mount.sh" >/dev/null 2>&1 || exit 1
    APPS_DIR=/mnt/us/klinux/apps
    [ -d "$ROOT/mnt/base-us/klinux/apps" ] && APPS_DIR=/mnt/base-us/klinux/apps
    setsid sh "$D/enter.sh" /bin/sh -c "cd $APPS_DIR && PYTHONPYCACHEPREFIX=$PYC exec python3 -m relay.daemon" \
      >/tmp/klinux-relayd.log 2>&1 </dev/null &
    i=0
    while [ $i -lt 40 ]; do
      call /api/health && exit 0
      usleep 100000; i=$((i + 1))
    done
    exit 1
    ;;
  *)
    echo "usage: $0 start | call <path> | pid" >&2; exit 2
    ;;
esac
