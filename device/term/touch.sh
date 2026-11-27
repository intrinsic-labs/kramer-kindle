#!/bin/sh
# The terminal for fingers: kterm (its own on-screen keyboard, upright) on the
# same tmux session the keyboard terminal uses. Two fingers on the terminal
# open kterm's menu, which has Quit. Installed by bin/put-kterm on the Mac.
# Usage: touch.sh [font_size]
# Env: SESSION (tmux session, default main), CMD (run instead of a shell),
# TOUCH_LAYOUT (a keyboard from term/layouts instead of kterm's),
# TOUCH_ORIENT (U|R|L, default U), TOUCH_BAR=off (no tmux status line).
D="$(dirname "$0")/.."; . "$D/env.sh"
K=/mnt/us/extensions/kterm
[ -x "$K/bin/kterm" ] || { echo "kterm is not installed: run bin/put-kterm on the Mac"; exit 1; }
DPI=$(sed -n 's/.*DPI.*(\([0-9]\+\), [0-9]\+).*/\1/p' /var/log/Xorg.0.log 2>/dev/null | head -1)
LAYOUT=$K/layouts/keyboard.xml
[ "${DPI:-0}" -gt 200 ] && LAYOUT=$K/layouts/keyboard-200dpi.xml
[ "${DPI:-0}" -gt 290 ] && LAYOUT=$K/layouts/keyboard-300dpi.xml
[ -n "$TOUCH_LAYOUT" ] && LAYOUT=$D/term/layouts/$TOUCH_LAYOUT.xml
[ "$TOUCH_BAR" = off ] && CMD="$CMD ; set status off"
export DISPLAY=:0 TERM=xterm TERMINFO=$K/vte/terminfo
exec "$K/bin/kterm" -l "$LAYOUT" -k 1 -o "${TOUCH_ORIENT:-U}" -s "${1:-8}" \
  -e "sh $D/enter.sh /usr/bin/env LANG=C.UTF-8 TERM=xterm-256color tmux new-session -A -s ${SESSION:-main} $CMD"
