#!/bin/sh
# Name: Doom
# Author: klinux
# DontUseFBInk
#
# Library entry (scriptlet) for Doom (games/doom): the picture on the top of
# the screen, a touch pad under it, no keyboard needed. The Kindle stays awake
# while it runs; QUIT on the pad (on lifting the finger) or the power button closes it, and so do ten minutes without a touch. Saves and settings stay beside it: ESC, Save Game, a slot, ENTER twice (an empty slot is named SAVE n, since the pad has no letters); Load Game brings one back.
setsid sh /mnt/us/klinux/device/games/run.sh /mnt/us/klinux/games/doom ./doom -iwad doom1.wad >/dev/null 2>&1 </dev/null &
