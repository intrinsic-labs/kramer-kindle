#!/bin/sh
# Name: Puzzles
# Author: klinux
# DontUseFBInk
#
# Library entry (scriptlet) for Simon Tatham's Portable Puzzle Collection
# (games/puzzles): forty logic puzzles by touch. A page of names to choose
# from, then the puzzle with NEW, RESTART, UNDO, REDO, SOLVE, TYPE and a keypad
# where the puzzle takes numbers; a long press is the right button. The
# Kindle stays awake while it runs; QUIT (on lifting the finger), the power
# button and ten minutes without a touch close it, and each puzzle in play is
# kept to go on with next time.
setsid sh /mnt/us/klinux/device/games/run.sh /mnt/us/klinux/games/puzzles ./puzzles >/dev/null 2>&1 </dev/null &
