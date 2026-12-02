#!/bin/sh
# Mounts the Alpine image plus the host filesystems the chroot needs. Idempotent.
# Already mounted (every launch but the first after a boot), it only brings the
# image's DNS settings up to date: a launch runs this twice (helper, Tailscale).
# Mounting is done by one copy at a time: a launch starts the helper and
# Tailscale together, and two copies mounting at once would fail one of them.
set -e
. "$(dirname "$0")/env.sh"
# Before Wi-Fi connects, /etc/resolv.conf links to a file that is not there yet. DNS is
# then left for the next launch to bring up to date, never a reason to fail the mount:
# the chevron dots start at boot through here (2 Dec, dots missing after a reboot).
dns() { [ -e /etc/resolv.conf ] || return 0; cmp -s /etc/resolv.conf "$ROOT/etc/resolv.conf" || cp /etc/resolv.conf "$ROOT/etc/resolv.conf"; }
if is_mounted "$ROOT/tmp/.X11-unix"; then dns; exit 0; fi      # the last of the mounts below

# A copy still mounting is never cut in on: this one waits up to a minute for it
# and then gives up. A lock left by a copy that died is taken over (lock.sh).
. "$(dirname "$0")/lock.sh"
LOCK=/tmp/klinux-mount.lock
lock_take "$LOCK" mount 600 || { echo "mount.sh: another copy is still mounting" >&2; exit 1; }
trap 'lock_give "$LOCK"' EXIT
if is_mounted "$ROOT/tmp/.X11-unix"; then dns; exit 0; fi      # the copy waited for did it all

mkdir -p "$ROOT"
is_mounted "$ROOT" || mount -o loop,noatime -t ext4 "$IMG" "$ROOT"
for d in dev dev/pts proc sys; do
  is_mounted "$ROOT/$d" || mount -o bind "/$d" "$ROOT/$d"
done
mkdir -p "$ROOT/mnt/us"
is_mounted "$ROOT/mnt/us" || mount -o bind /mnt/us "$ROOT/mnt/us"
if [ -d /mnt/base-us ]; then
  mkdir -p "$ROOT/mnt/base-us"
  is_mounted "$ROOT/mnt/base-us" || mount -o bind /mnt/base-us "$ROOT/mnt/base-us"
fi
# The Kindle's X server socket, so chroot programs can draw on the e-ink screen.
mkdir -p "$ROOT/tmp/.X11-unix"
is_mounted "$ROOT/tmp/.X11-unix" || mount -o bind /tmp/.X11-unix "$ROOT/tmp/.X11-unix"
dns
# Share the Kindle's time zone with the chroot.
[ -e /etc/localtime ] && cp -L /etc/localtime "$ROOT/etc/localtime"
