#!/bin/sh
# Keeps the Kindle on the tailnet whenever Wi-Fi is connected, for as long as
# /mnt/us/klinux/tailnet-always exists (bin/kindle-tailnet on|off on the Mac).
# Started at boot by klinux-tailnet.conf; one copy runs. It looks once a
# minute and starts Tailscale (and the key-only SSH server with it) if it is
# not running; the keeper leaves Tailscale alone while the file is there.
# Asleep, the Kindle is off Wi-Fi and so off the tailnet, as before.
D="$(dirname "$0")/.."
FLAG=/mnt/us/klinux/tailnet-always
PID=/tmp/klinux-tailnet.pid
old=$(cat "$PID" 2>/dev/null)
[ -n "$old" ] && kill -0 "$old" 2>/dev/null && exit 0
echo $$ > "$PID"
while [ -f "$FLAG" ]; do
  if [ "$(lipc-get-prop com.lab126.wifid cmState 2>/dev/null)" = CONNECTED ] && ! pgrep -x tailscaled >/dev/null; then
    sh "$D/net/tailscale.sh" start >/dev/null 2>&1
  fi
  sleep 60
done
rm -f "$PID"
