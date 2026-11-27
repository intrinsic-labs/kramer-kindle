#!/bin/sh
# Name: Minesweeper
# Author: klinux
# Library entry for Minesweeper (apps/mines): a page alone, no helper and no network.
NET=no setsid sh /mnt/us/klinux/device/launcher/webapp.sh mines >/tmp/klinux-mines-launch.log 2>&1 </dev/null &
