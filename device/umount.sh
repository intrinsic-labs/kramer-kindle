#!/bin/sh
# Unmount every descendant, deepest first, including unexpected bind mounts.
set -eu
. "$(dirname "$0")/env.sh"
failed=0
for path in $(awk -v root="$ROOT" '$2 == root || index($2, root "/") == 1 {print $2}' /proc/mounts | sort -r); do
  if ! umount "$path"; then
    echo "umount.sh: unmount failed: $path" >&2
    failed=1
  fi
done
if awk -v root="$ROOT" '$2 == root || index($2, root "/") == 1 {found=1} END {exit !found}' /proc/mounts; then
  echo 'umount.sh: Alpine mounts remain; do not delete the image' >&2
  failed=1
fi
exit "$failed"
