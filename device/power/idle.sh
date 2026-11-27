#!/bin/sh
# Runs beside the terminal. The Kindle may not sleep while someone is typing,
# and Wi-Fi power saving stays off so SSH echoes quickly (power/awake.sh holds
# both); after TERM_IDLE seconds (default 600) without a key both are given
# back, so a terminal left open sleeps like a book. The next key takes them again.
# `awake on` in the terminal (the file below) holds them through a long job.
# A key is noticed as a change in tmux's last-activity time, and the idle time
# is counted on the Kindle's uptime: a clock set back cannot keep it awake.
D="$(dirname "$0")/.."; . "$D/env.sh"
IDLE=${TERM_IDLE:-600}
HOLD="$ROOT/tmp/stay-awake"
awake() { sh "$D/power/awake.sh" "$1" idle $$; }
up() { cut -d. -f1 /proc/uptime; }
trap 'awake give; rm -f "$HOLD"; exit 0' TERM INT

last_key() {   # when a key last reached any tmux client (tmux's own clock; only its changes count)
  chroot "$ROOT" /usr/bin/tmux list-clients -F '#{client_activity}' 2>/dev/null | sort -n | tail -1
}

seen=$(last_key); moved=$(up)      # opening the terminal counts as a key
while :; do
  key=$(last_key)
  [ "$key" != "$seen" ] && { seen=$key; moved=$(up); }
  if [ -e "$HOLD" ] || [ $(( $(up) - moved )) -lt "$IDLE" ]; then awake take; else awake give; fi
  sleep 20 &
  wait $!
done
