#!/bin/sh
# Name: Loom
# Author: klinux
# Uses the same serialized page and helper lifecycle as every touch app.
setsid sh /mnt/us/klinux/device/launcher/webapp.sh loom 8377 >/tmp/klinux-loom-launch.log 2>&1 </dev/null &
