#!/bin/sh
# Name: Freedoom
# Author: klinux
# DontUseFBInk
#
# Library entry for Freedoom Phase 1 (the free game data for the Doom engine, BSD-3-Clause; bin/put-freedoom
# sends it): Doom's own binary (games/doom) with -iwad. It runs from its own folder, since the engine keeps
# its settings and saves in the folder it runs from, so nothing is shared with Doom or Freedoom 2. -mb 16
# gives the engine a 16 MB heap (its default is 6) for the larger levels; bin/put-freedoom seeds default.cfg to lift vanilla's savegame size limit. The pad, saving and QUIT are Doom's (Doom.sh).
setsid sh /mnt/us/klinux/device/games/run.sh /mnt/us/klinux/games/freedoom/phase1 /mnt/us/klinux/games/doom/doom -iwad /mnt/us/klinux/games/freedoom/freedoom1.wad -mb 16 >/dev/null 2>&1 </dev/null &
