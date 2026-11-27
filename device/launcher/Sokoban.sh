#!/bin/sh
# Name: Sokoban
# Author: klinux
# Library entry for Sokoban (apps/sokoban): a page alone, no helper and no network.
NET=no setsid sh /mnt/us/klinux/device/launcher/webapp.sh sokoban >/tmp/klinux-sokoban-launch.log 2>&1 </dev/null &
