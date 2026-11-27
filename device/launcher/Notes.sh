#!/bin/sh
# Name: Notes
# Author: klinux
# Library entry for the Notes touch app (Markdown notes kept on this Kindle).
NET=no setsid sh /mnt/us/klinux/device/launcher/webapp.sh notes 8381 >/tmp/klinux-notes-launch.log 2>&1 </dev/null &
