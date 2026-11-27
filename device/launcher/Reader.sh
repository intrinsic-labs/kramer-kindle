#!/bin/sh
# Name: Reader
# Author: klinux
# Library entry for the Reader touch app (Hacker News, pages saved from the Mac).
setsid sh /mnt/us/klinux/device/launcher/webapp.sh reader 8380 >/tmp/klinux-reader-launch.log 2>&1 </dev/null &
