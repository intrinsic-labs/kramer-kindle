#!/bin/sh
# side.sh 0|1: which sleep-screen pictures show. The Kindle always draws its
# sleep screen upright, so while the launcher is on its side (1) the set that
# was saved turned a quarter (/var/local/screensavers-wide, made by
# bin/kindle-wallpapers) is mounted over the stock folder in place of the
# upright one. Does nothing without his own pictures, or without a turned set.
own=/var/local/screensavers; stock=/usr/share/blanket/screensaver
[ -s "$own/bg_ss00.png" ] || exit 0
want=$own; [ "$1" = 1 ] && [ -s "$own-wide/bg_ss00.png" ] && want=$own-wide
[ "$(cat /tmp/klinux-sleepside 2>/dev/null)" = "$want" ] && grep -q " $stock " /proc/mounts && exit 0
while grep -q " $stock " /proc/mounts; do umount "$stock" || exit 1; done
mount -o bind "$want" "$stock" && echo "$want" > /tmp/klinux-sleepside
