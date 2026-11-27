#!/bin/sh
# Name: Bible
# Author: klinux
# Library entry for the Bible touch app (text from bin/bible-build, marks kept in /mnt/us/bible).
NET=no setsid sh /mnt/us/klinux/device/launcher/webapp.sh bible 8383 >/tmp/klinux-bible-launch.log 2>&1 </dev/null &
