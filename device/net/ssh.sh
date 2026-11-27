#!/bin/sh
# SSH into the Kindle from anywhere on the tailnet, without Jobman open.
# Jobman's dropbear (key-only, same host keys and authorised key) listens on
# the Kindle's loopback only; `tailscale serve` forwards tailnet port 2222 to
# it. The serve rule is kept in tailscaled's state, so it is set once:
#   tailscale serve --bg --tcp 2222 tcp://127.0.0.1:2222
# Usage: ssh.sh [stop]
J=/mnt/us/jobman
PORT=2222
listening() { netstat -ltn 2>/dev/null | grep -q "127.0.0.1:$PORT "; }
if [ "$1" = stop ]; then
  for p in $(pidof dropbearmulti); do
    grep -q "127.0.0.1:$PORT" "/proc/$p/cmdline" 2>/dev/null && kill "$p"
  done
  exit 0
fi
[ -x "$J/bin/dropbearmulti" ] || exit 0
listening || "$J/bin/dropbearmulti" dropbear -s -p "127.0.0.1:$PORT" \
  -r "$J/ssh/etc/dropbear/dropbear_ed25519_host_key" </dev/null >/dev/null 2>&1
