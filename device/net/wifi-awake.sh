#!/bin/sh
# Keeps Wi-Fi power saving off for as long as this script runs, then puts it
# back. With power saving on (the Kindle's default, PM 2) the radio dozes
# between beacons and an SSH keystroke takes about a second to echo; with it
# off, about 0.2 s. Something on the Kindle (powerd or the Bluetooth bring-up)
# switches it back on within a minute or two, hence the loop.
# Costs battery, so it only runs while the terminal is open.
trap 'wl -i wlan0 PM 2 2>/dev/null; exit 0' TERM INT
while :; do
  [ "$(wl -i wlan0 PM 2>/dev/null)" = "0" ] || wl -i wlan0 PM 0 2>/dev/null
  sleep 10 &
  wait $!
done
