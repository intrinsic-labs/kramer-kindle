#!/bin/sh
D="$(dirname "$0")"; . "$D/action.sh"
front=$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)
case "$(card_action "$front")" in
  key)
    # Recheck immediately before entering Alpine: discard an already stale tap.
    [ "$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)" = "$front" ] || exit 0
    sh /mnt/us/klinux/device/enter.sh sh -c 'DISPLAY=:0 xdotool key F9'
    ;;
  stock) sh "$D/open-card.sh" ;;
esac
