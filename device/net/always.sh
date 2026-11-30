#!/bin/sh
# Keeps the Kindle on the tailnet whenever Wi-Fi is connected, for as long as
# /mnt/us/klinux/tailnet-always exists (bin/kindle-tailnet on|off on the Mac).
# Started at boot by klinux-tailnet.conf; one copy runs. It looks once a
# minute and starts Tailscale (and the key-only SSH server with it) if it is
# not running; the keeper leaves Tailscale alone while the file is there.
# Asleep, the Kindle is off Wi-Fi and so off the tailnet, as before.
D="$(dirname "$0")/.."; . "$D/env.sh"
. "$D/home/apps.generated.sh"
FLAG=/mnt/us/klinux/tailnet-always
SMART=/mnt/us/klinux/tailnet-smart
PID=/tmp/klinux-tailnet.pid
old=$(cat "$PID" 2>/dev/null)
[ -n "$old" ] && kill -0 "$old" 2>/dev/null && exit 0
echo $$ > "$PID"

net_needed() {
  # Keep Tailscale up if an SSH session is active or a networked app is in front.
  netstat -tn 2>/dev/null | grep -q ':2222 .*ESTABLISHED' && return 0
  active=$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)
  case "$active" in
    net.klinux.home|tech.hackerdude.shell_integration.launcher)
      # ShellHost keeps Home in front while a hosted app is open.
      app_tailnet_on_open "$(cat /tmp/klinux-shell-app 2>/dev/null)" && return 0 ;;
    net.klinux.*) app_tailnet_on_open "${active#net.klinux.}" && return 0 ;;
  esac
  return 1
}

sync_net() {
  if [ -d "$ROOT/etc" ] && is_mounted "$ROOT/tmp/.X11-unix"; then
    cmp -s /etc/resolv.conf "$ROOT/etc/resolv.conf" 2>/dev/null || cp /etc/resolv.conf "$ROOT/etc/resolv.conf" 2>/dev/null
  fi
  if [ -f "$SMART" ] && ! net_needed; then
    return 0
  fi
  if [ "$(lipc-get-prop com.lab126.wifid cmState 2>/dev/null)" = CONNECTED ] && ! pgrep -x tailscaled >/dev/null; then
    sh "$D/net/tailscale.sh" start >/dev/null 2>&1
  fi
}

# Wake immediately on outOfScreenSaver instead of waiting for the periodic poll.
(
  lipc-wait-event -m com.lab126.powerd outOfScreenSaver 2>/dev/null |
  while read -r ev rest; do
    [ -f "$FLAG" ] || break
    sync_net
    sleep 3
    sync_net
  done
) >/dev/null 2>&1 &
WAKE_PID=$!
trap 'kill "$WAKE_PID" 2>/dev/null; rm -f "$PID"' EXIT TERM INT

offline_ticks=0
while [ -f "$FLAG" ]; do
  if [ -f "$SMART" ]; then
    if net_needed; then
      offline_ticks=0
      sync_net
    else
      offline_ticks=$((offline_ticks + 1))
      [ "$offline_ticks" -ge 3 ] && pgrep -x tailscaled >/dev/null && sh "$D/net/tailscale.sh" stop >/dev/null 2>&1
    fi
  else
    offline_ticks=0
    sync_net
  fi
  sleep 120
done
