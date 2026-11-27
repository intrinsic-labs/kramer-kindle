#!/bin/sh
# Only the shipped kit pages understand F9; native/unknown apps use pillow.
. "${KLINUX_REGISTRY:-/mnt/us/klinux/device/home/apps.generated.sh}"
card_action() {
  [ "$1" = net.klinux.home ] && { echo key; return; }
  if app_kit_card "${1#net.klinux.}" && [ "$1" != "${1#net.klinux.}" ]; then echo key; else echo stock; fi
}
