#!/bin/sh
D="$(dirname "$0")"; . "$D/action.sh"
front=$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)
action=$(card_action "$front")
case "$action" in
  key)
    # Recheck immediately before entering Alpine: discard an already stale tap.
    if [ "$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)" != "$front" ]; then
      sh "$D/log.sh" "tap activeApp=$front action=$action stale=yes target=unchecked focused=no"
      exit 0
    fi
    result=$(sh /mnt/us/klinux/device/enter.sh sh /mnt/us/klinux/device/home/chevron/focus.sh "$front")
    status=$?
    [ -n "$result" ] || result="target=unavailable focused=no"
    sh "$D/log.sh" "tap activeApp=$front action=$action $result status=$status"
    ;;
  stock)
    sh "$D/log.sh" "tap activeApp=$front action=$action target=unused focused=no"
    sh "$D/open-card.sh"
    ;;
esac
