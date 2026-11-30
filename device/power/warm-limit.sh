#!/bin/sh
# Prints how many non-Home web-app mesquite pages may stay warm at once.
# Keeps up to 2 when MemAvailable >= 140 MB so switching between two active
# hosted apps is instant; drops back to 1 under memory pressure.
limit=${KLINUX_WARM_PAGES:-2}
[ "$limit" -le 1 ] 2>/dev/null && { echo 1; exit 0; }
avail=$(awk '/^MemAvailable:/ { print $2; exit }' /proc/meminfo 2>/dev/null)
if [ -n "$avail" ] && [ "$avail" -ge 140000 ] 2>/dev/null; then
  echo "$limit"
else
  echo 1
fi
