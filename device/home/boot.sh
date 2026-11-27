#!/bin/sh
# Run by the boot job (klinux-home.conf) each time the Kindle's framework says
# it is ready: shows the launcher over Amazon's home screen and keeps it
# there, when he has asked for that (klinux/home-launcher; bin/kindle-home on
# the Mac). Deleting that file over USB puts the stock Kindle back.
D="$(dirname "$0")"; . "$D/marks.sh"
sh "$D/../bt/mapper.sh" sync
[ -f /mnt/us/klinux/home-launcher ] || exit 0
[ -f /mnt/us/klinux/stay-awake ] && sh "$D/../power/awake.sh" take stay
amazon_asked && exit 0          # the framework was started for Books or Settings, not by a boot
# Amazon's home must be up first, or it comes up over the launcher: it has to
# be in front on three looks two seconds apart (it was a flat ten seconds
# after it first showed). If it takes the screen back anyway, the watcher
# shows the launcher again a few seconds later.
n=0; up=0
while [ $n -lt 180 ] && [ $up -lt 3 ]; do
  [ "$(front)" = com.lab126.KPPMainApp ] && up=$((up + 1)) || up=0
  [ $up -lt 3 ] && { sleep 2; n=$((n + 2)); }
done
sh "$D/show.sh"
exec sh "$D/watch.sh"
