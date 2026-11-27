#!/bin/sh
# The Kindle's three radio switches for the launcher's controls (control.sh), through
# the same lipc properties Amazon's own quick settings use, so lean mode loses nothing:
#   radios.sh set wifi|bt|plane 0|1   switch one
#   radios.sh json                    how all three stand, read now: ,"wifi":N,"bt":N,"plane":N
# Airplane is com.lab126.cmd wirelessEnable 0 (Amazon's quick_actions_items.js reads
# airplane as wirelessEnable == 0). Wi-Fi alone is com.lab126.wifid enable; it is on only
# while airplane is off too, and turning it on turns airplane off, as on the stock Kindle.
# Bluetooth is com.lab126.btfd: BTenable is a write-only string taking "1:1" or "0:1"
# (the form the Kindle modding notes give, confirmed on this Kindle; a bare 1 is refused
# as InvalidArg); BTstate reads 1 while it is on, 0 while off. Only short reads and those writes here:
# never triggerBTscan or ListDiscovered, which have hung btfd.
# Airplane on, or Wi-Fi off, cuts SSH and the tailnet: Asher's only link to the Kindle.
cmd() { lipc-get-prop com.lab126.cmd wirelessEnable 2>/dev/null; }
case "$1" in
  set)
    [ "$3" = 0 ] || [ "$3" = 1 ] || exit 1
    case "$2" in
      wifi)  if [ "$3" = 1 ]; then
               [ "$(cmd)" = 1 ] || lipc-set-prop com.lab126.cmd wirelessEnable 1
             fi
             lipc-set-prop com.lab126.wifid enable "$3" ;;
      bt)    # btfd answers at once and BTstate follows about 2 s later (measured 2026-11-17):
             # wait up to 3 s for it, so the answer shows the switch, inside the page's 5 s.
             lipc-set-prop -s com.lab126.btfd BTenable "$3:1" || exit 1
             for i in 1 2 3; do
               [ "$(lipc-get-prop com.lab126.btfd BTstate 2>/dev/null)" = "$3" ] && break
               sleep 1
             done
             sh "$(dirname "$0")/../bt/mapper.sh" sync ;;
      plane) lipc-set-prop com.lab126.cmd wirelessEnable $((1 - $3)) ;;
      *)     exit 1 ;;
    esac ;;
  json)
    wireless=$(cmd)
    [ "$wireless" = 0 ] && plane=1 || plane=0
    [ "$wireless" = 1 ] && [ "$(lipc-get-prop com.lab126.wifid enable 2>/dev/null)" = 1 ] && wifi=1 || wifi=0
    bt=$(lipc-get-prop com.lab126.btfd BTstate 2>/dev/null)
    case "$bt" in ''|0|*[!0-9]*) bt=0 ;; *) bt=1 ;; esac
    printf ',"wifi":%s,"bt":%s,"plane":%s' "$wifi" "$bt" "$plane" ;;
  *) exit 1 ;;
esac
