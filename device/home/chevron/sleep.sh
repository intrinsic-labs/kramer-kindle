#!/bin/sh
# Sourced by daemon.sh. sleep_commands prints "hide" when the Kindle goes to its sleep
# screen and "show" when it leaves it, one line each, for dots.py; "hide" first if the
# sleep screen is already up when it starts.
sleep_command() {      # sleep_command <powerd event>: the line for dots.py, if any
  case "$1" in
    goingToScreenSaver) echo hide ;;
    outOfScreenSaver) echo show ;;
  esac
}
sleep_commands() {
  case "$(lipc-get-prop com.lab126.powerd state 2>/dev/null)" in
    active) echo show ;;
    *) echo hide ;;       # fail closed while asleep or powerd is unavailable
  esac
  lipc-wait-event -m com.lab126.powerd goingToScreenSaver,outOfScreenSaver |
  while read -r event rest; do sleep_command "$event"; done
}
