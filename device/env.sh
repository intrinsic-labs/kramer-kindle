# Shared paths for the device-side scripts. Sourced, not executed.
# The image lives on the raw FAT mount when available: loop-mounting through
# the FUSE layer (/mnt/us) is slower.
if [ -d /mnt/base-us ]; then STORE=/mnt/base-us; else STORE=/mnt/us; fi
BASE=$STORE/klinux
IMG=$BASE/alpine.img
ROOT=/var/tmp/alpine
is_mounted() { grep -q " $1 " /proc/mounts; }
