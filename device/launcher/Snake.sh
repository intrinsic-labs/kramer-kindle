#!/bin/sh
# Name: Snake
# Author: klinux
# DontUseFBInk
#
# Library entry (scriptlet) for Snake (games/snake): the field on the screen,
# a touch pad under it, no keyboard needed. The Kindle stays awake while it
# runs; QUIT on the pad (on lifting the finger) or the power button closes it, and so do ten minutes without a touch. The best score stays beside it.
setsid sh /mnt/us/klinux/device/games/run.sh /mnt/us/klinux/games/snake ./snake >/dev/null 2>&1 </dev/null &
