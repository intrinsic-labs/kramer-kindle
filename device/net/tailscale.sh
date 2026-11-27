#!/bin/sh
# Runs Tailscale inside the Alpine chroot.
# The Kindle kernel has no TUN device, so tailscaled runs in userspace
# networking mode: inbound connections (incl. Tailscale SSH) work directly;
# outbound ones go through `tailscale nc` or the proxy on :1055 (SOCKS5 and
# HTTP CONNECT on the same port).
# Usage: tailscale.sh start|stop|status|up [extra `tailscale up` args]
D="$(dirname "$0")/.."; . "$D/env.sh"
in_chroot() { sh "$D/enter.sh" "$@"; }
case "$1" in
  start)
    sh "$D/net/ssh.sh"        # the key-only SSH server the tailnet forward reaches
    pgrep -x tailscaled >/dev/null && { echo "tailscaled already running"; exit 0; }
    in_chroot /bin/sh -c 'mkdir -p /var/lib/tailscale /run/tailscale /var/log
      setsid tailscaled --tun=userspace-networking --socks5-server=localhost:1055 \
        --outbound-http-proxy-listen=localhost:1055 \
        --statedir=/var/lib/tailscale --socket=/run/tailscale/tailscaled.sock \
        >/var/log/tailscaled.log 2>&1 </dev/null &'
    ;;
  stop)   pkill -x tailscaled ;;
  status) in_chroot tailscale status ;;
  up)     shift; in_chroot tailscale up --hostname=kindle --ssh "$@" ;;
  *)      echo "usage: $0 start|stop|status|up"; exit 1 ;;
esac
