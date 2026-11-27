#!/bin/sh
# Which way up the launcher's window is, and with it which sleep-screen
# pictures show (screensaver/side.sh).
#   turn.sh 0|1   upright or on its side, kept in klinux/home-side (the
#                 panel's ROTATE, through control.sh)
#   turn.sh kept  the kept side, once for each copy of the launcher (show.sh):
#                 nothing when it is upright, which is how a copy starts
# The window manager turns a window whose title ends _O:R (README, "awesome
# only shows windows with a structured title"); xprop lives in the Alpine
# image, so the image is mounted for it. A copy is marked turned only when the
# window was found with its new title, so a miss is tried again next time.
D="$(dirname "$0")"
SIDE=/mnt/us/klinux/home-side
DONE=/tmp/klinux-home-turned      # the pid of the launcher copy that has the kept side
copy() { pgrep -f "mesquite -l net[.]klinux[.]home" | head -1; }
case "$1" in
  kept)
    [ "$(cat "$SIDE" 2>/dev/null)" = 1 ] || exit 0
    n=0   # its window is there once the launcher is in front
    while [ "$(lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null)" != net.klinux.home ]; do
      n=$((n + 1)); [ $n -gt 20 ] && exit 1
      sleep 1
    done
    p=$(copy); [ -n "$p" ] && [ "$(cat "$DONE" 2>/dev/null)" = "$p" ] && exit 0
    to=1 ;;
  0|1) to=$1; echo "$to" >"$SIDE" ;;
  *) exit 2 ;;
esac
t="L:A_N:application_PC:T_ID:net.klinux.home"; want=$t; [ "$to" = 1 ] && want="${t}_O:R"
if /bin/sh "$D/../enter.sh" sh -c "export DISPLAY=:0; for from in $t ${t}_O:R; do xprop -name \$from -f _NET_WM_NAME 8u -set _NET_WM_NAME $want; xprop -name \$from -f WM_NAME 8s -set WM_NAME $want; done; xprop -name $want WM_NAME" 2>/dev/null | grep -q =; then
  copy >"$DONE"
else
  rm -f "$DONE"
fi
/bin/sh "$D/../screensaver/side.sh" "$to" >/dev/null 2>&1
exit 0
