#!/bin/sh
# Unmounts everything mount.sh set up, innermost first.
. "$(dirname "$0")/env.sh"
for d in tmp/.X11-unix mnt/us dev/pts dev sys proc ""; do
  is_mounted "${ROOT}${d:+/$d}" && umount "${ROOT}${d:+/$d}"
done
exit 0
