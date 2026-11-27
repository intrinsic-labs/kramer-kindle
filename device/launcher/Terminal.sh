#!/bin/sh
# Name: Terminal
# Author: klinux
# DontUseFBInk
#
# Library entry (scriptlet) that opens the Linux terminal. Lives in
# /mnt/us/documents; all logic is in klinux/device/session.sh.
setsid sh /mnt/us/klinux/device/session.sh >/tmp/klinux-session.log 2>&1 </dev/null &
