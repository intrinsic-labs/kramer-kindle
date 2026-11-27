#!/bin/sh
# Creates the ext4 image and unpacks the Alpine minirootfs into it.
# Usage: mkimage.sh <size_mb> <minirootfs.tar.gz>
set -e
. "$(dirname "$0")/env.sh"
SIZE_MB=${1:?size in MB}; TARBALL=${2:?minirootfs tarball}
[ -e "$IMG" ] && { echo "refusing to overwrite $IMG"; exit 1; }
echo "creating ${SIZE_MB} MB image at $IMG"
dd if=/dev/zero of="$IMG" bs=1M count="$SIZE_MB"
mkfs.ext4 -F -L klinux "$IMG"
mkdir -p "$ROOT"
mount -o loop,noatime -t ext4 "$IMG" "$ROOT"
tar -xzf "$TARBALL" -C "$ROOT"
umount "$ROOT"
echo "image ready"
