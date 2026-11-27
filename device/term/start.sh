#!/bin/sh
# Opens a full-screen xterm on the Kindle's display, attached to the shared
# tmux session "main" inside the Alpine chroot.
# Usage: start.sh [font_size] [orientation: U|R|L|D]
# Env: BORDER (pixels, default 4), SESSION (tmux session, default main), CMD (run instead of a shell; the
# terminal closes when it exits).
D="$(dirname "$0")/.."; . "$D/env.sh"
FONT_SIZE=${1:-9}
ORIENT=${2:-R}
# awesome only shows windows whose title follows its L:/N:/ID:/PC:/O: scheme.
# PC:N hides the Kindle status and search bars; O: is the allowed orientation.
ID=net.klinux.term
TITLE="L:A_N:application_ID:${ID}_PC:N_O:${ORIENT}"
pkill -f "xterm -T L:A_N:application_ID:${ID}" 2>/dev/null
exec sh "$D/enter.sh" /usr/bin/env DISPLAY=:0 LANG=C.UTF-8 TERM=xterm-256color \
  xterm -T "$TITLE" -xrm 'XTerm*allowTitleOps: false' \
    -fa 'DejaVu Sans Mono' -fs "$FONT_SIZE" -bg white -fg black \
    +bc +sb -b "${BORDER:-4}" -u8 \
    -e tmux new-session -A -s "${SESSION:-main}" $CMD
