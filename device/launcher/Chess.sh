#!/bin/sh
# Name: Chess
# Author: klinux
# Library entry for Chess (apps/chess): a page alone, no helper and no network.
NET=no setsid sh /mnt/us/klinux/device/launcher/webapp.sh chess >/tmp/klinux-chess-launch.log 2>&1 </dev/null &
