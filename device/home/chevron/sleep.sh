#!/bin/sh
# Sourced by daemon.sh; stdout contains only dots.py visibility commands.
sleep_command() {
  case "$1" in
    goingToScreenSaver) echo hide ;;
    outOfScreenSaver) echo show ;;
  esac
}
power_command() {
  state=$(lipc-get-prop com.lab126.powerd state 2>/dev/null)
  case "$state" in active) command=show ;; *) command=hide ;; esac
  sh "$D/log.sh" "powerd check=$1 state=$state command=$command"
  echo "$command"
}
sleep_events() (
  # Startup only: twelve checks over a minute, never an ongoing idle poll.
  # Feed ticks and LIPC events to ONE reader so a late timer cannot write show
  # after a sleep event. Every tick reads powerd afresh and fails closed;
  # after active or either sleep/wake event, the event path owns visibility.
  retry=
  if [ "$1" != active ]; then
    ( n=0; while [ "$n" -lt 12 ]; do
        sleep 5; echo boot-recheck; n=$((n + 1))
      done ) &
    retry=$!
  fi
  trap '[ -z "$retry" ] || kill "$retry" 2>/dev/null' EXIT
  trap 'exit 143' TERM
  lipc-wait-event -m com.lab126.powerd goingToScreenSaver,outOfScreenSaver
)
sleep_commands() {
  power_command initial
  pending=yes
  [ "$state" != active ] || pending=no
  sleep_events "$state" |
  while read -r event rest; do
    case "$event" in
      boot-recheck)
        if [ "$pending" = yes ]; then
          power_command recheck
          [ "$state" != active ] || pending=no
        fi
        ;;
      *)
        command=$(sleep_command "$event")
        if [ -n "$command" ]; then
          # Sleep/wake events supersede boot recovery, even during transitions.
          pending=no
          sh "$D/log.sh" "powerd event=$event command=$command"
          echo "$command"
        fi
        ;;
    esac
  done
}
