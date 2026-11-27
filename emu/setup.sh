#!/bin/bash
# Installs and builds everything the emulation needs, from a clean Mac. Idempotent:
# re-running skips what exists. Touches only the `kpub` Colima profile.
set -eu
. "$(dirname "$0")/lib.sh"

need() { command -v "$1" >/dev/null 2>&1 || { command -v brew >/dev/null || { echo "Homebrew is needed to install $1: https://brew.sh" >&2; exit 1; }; echo "installing $1"; brew install "$1"; }; }
need colima
need docker

ensure_vm

# Apple cores run no 32-bit ARM, so armv7 binaries go through qemu-user: register it once.
if ! d run --rm --platform linux/arm/v7 "$DEVICE_BASE" true >/dev/null 2>&1; then
  if ! d image inspect "$DEVICE_BASE" >/dev/null 2>&1; then
    rootfs=$(find_rootfs) || rootfs=$(download_rootfs) || exit 1
    echo "importing $rootfs"
    d import --platform linux/arm/v7 "$rootfs" "$DEVICE_BASE" >/dev/null
  fi
  if ! d run --rm --platform linux/arm/v7 "$DEVICE_BASE" true >/dev/null 2>&1; then
    echo "registering qemu-arm"
    d run --privileged --rm tonistiigi/binfmt --install arm >/dev/null
  fi
fi

# One heavy build at a time.
# Docker's layer cache makes an unchanged rebuild take seconds, and a changed render.py is picked up.
d build --platform linux/arm/v7 -t "$BROWSER_IMAGE" "$EMU/browser" >/dev/null
d build --platform linux/arm64 -t "$SERVE_IMAGE" "$EMU/serve" >/dev/null
# The device image is cheap and holds the stubs, so it is always rebuilt (cached when unchanged).
d build --platform linux/arm/v7 --build-arg BASE="$DEVICE_BASE" -t "$DEVICE_IMAGE" "$EMU/device"

echo "ready: $BROWSER_IMAGE, $SERVE_IMAGE and $DEVICE_IMAGE on kpub (stop the VM with: emu/stop.sh)"
