#!/bin/sh
# Name: 2048
# Author: klinux
# Library entry for 2048 (apps/game2048): a page alone, no helper and no network.
# Its folder is not named 2048: the app id net.klinux.<folder> is a LIPC (D-Bus)
# name, whose parts may not start with a digit, and mesquite cannot take it.
NET=no setsid sh /mnt/us/klinux/device/launcher/webapp.sh game2048 >/tmp/klinux-game2048-launch.log 2>&1 </dev/null &
