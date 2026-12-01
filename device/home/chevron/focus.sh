#!/bin/sh
# Runs inside Alpine. Pass the app ID as data, never interpolated shell source.
export DISPLAY=:0
pattern=$(printf '%s' "$1" | sed 's/[][\.^$*+?(){}|]/\\&/g')
window=$(xdotool search --name "(^|:)T_ID:${pattern}$" 2>/dev/null | head -n 1)
if [ -z "$window" ]; then
  echo 'target=missing focused=no key=fallback'
  xdotool key F9
elif timeout 3 xdotool windowfocus --sync "$window" &&
     [ "$(xdotool getwindowfocus -f)" = "$window" ]; then
  echo 'target=found focused=yes key=sent'
  xdotool key F9
else
  # A destroyed/unfocusable window must not send F9 into an unrelated app.
  echo 'target=found focused=no key=skipped'
  exit 1
fi
