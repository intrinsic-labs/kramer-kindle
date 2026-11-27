#!/bin/sh
# Name: Home
# Author: klinux
# Library entry that shows the klinux launcher (apps/home): the way back to it
# from Amazon's own home screen and library.
setsid sh /mnt/us/klinux/device/home/show.sh >/tmp/klinux-home.log 2>&1 </dev/null &
