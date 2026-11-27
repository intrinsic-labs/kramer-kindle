#!/bin/sh
# Runs a command (default: login shell) inside the Alpine chroot.
set -e
D="$(dirname "$0")"; . "$D/env.sh"; sh "$D/mount.sh"
[ $# -eq 0 ] && set -- /bin/sh -l
exec chroot "$ROOT" /usr/bin/env -i HOME=/root TERM="${TERM:-xterm}" \
  PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin /bin/sh -c '
    set -a
    [ ! -f /mnt/us/klinux/config/device.env ] || . /mnt/us/klinux/config/device.env
    set +a
    exec "$@"
  ' sh "$@"
