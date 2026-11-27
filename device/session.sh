#!/bin/sh
# One terminal session: Tailscale up (behind it), sleep blocked and
# Wi-Fi power saving off while keys are coming (power/idle.sh), then the terminal
# in the foreground until it exits (tmux detach or last shell closed).
# Env: MODE (keys|touch; by default touch when no keyboard is connected),
# FONT_SIZE (default 9), ORIENT (U|R|L|D, default R); SESSION and CMD are
# passed on to term/start.sh.
D="$(dirname "$0")"; . "$D/env.sh"
# Bluetooth is never turned on from here: searching for a keyboard takes much of
# the one CPU core and knocks Wi-Fi over (README). BT Manager turns it on and
# off; a keyboard already connected through it is simply used.
say() { echo "$(cut -d' ' -f1 /proc/uptime) $*"; }      # into /tmp/klinux-session.log
say open
sh "$D/power/helpers.sh" close-pages || exit 1
sh "$D/power/keeper.sh" >/dev/null 2>&1 </dev/null &
sh "$D/power/idle.sh" &
IDLE=$!
# Tailscale behind the terminal, at a lower priority: the terminal does not wait for it.
NICE=""; command -v nice >/dev/null 2>&1 && NICE="nice -n 10"
$NICE sh "$D/net/tailscale.sh" start >/dev/null 2>&1 </dev/null &
# With no keyboard connected the landscape xterm cannot be typed in or left, so
# the terminal opens upright with an on-screen keyboard instead. MODE=keys|touch
# picks one outright. A keyboard connected in BT Manager is already listed.
keyboard() { grep '^N: Name=' /proc/bus/input/devices | grep -viqE 'powerkey|-power|goodix|gt9xx|accel|hall'; }
[ -n "$MODE" ] || { if keyboard; then MODE=keys; else MODE=touch; fi; }
say "terminal ($MODE)"
if [ "$MODE" = touch ] && [ -x /mnt/us/extensions/kterm/bin/kterm ]; then
  sh "$D/term/touch.sh" "${TOUCH_FONT_SIZE:-8}"
else
  sh "$D/term/start.sh" "${FONT_SIZE:-9}" "${ORIENT:-R}"
fi
kill "$IDLE" 2>/dev/null
[ -f /mnt/us/klinux/home-launcher ] && sh "$D/home/show.sh" >/dev/null 2>&1      # back to the launcher, when it is in use
