#!/bin/sh
# Starts or ends the stand-in that keeps the sleep button working while
# Amazon's framework is stopped (kaf.lua says why). One copy at a time.
# "alive" answers whether it is running (lean.sh checks it took the name).
PID=/tmp/klinux-kaf.pid
alive() { [ -f $PID ] && kill -0 "$(cat $PID)" 2>/dev/null; }
case "$1" in
  on)    alive && exit 0
         setsid lua "$(dirname "$0")/kaf.lua" >/dev/null 2>&1 </dev/null &
         echo $! > $PID ;;
  off)   [ -f $PID ] && { p=$(cat $PID); pkill -P "$p" 2>/dev/null; kill "$p" 2>/dev/null; rm -f $PID; } ;;
  alive) alive; exit $? ;;
esac
exit 0
