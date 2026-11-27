#!/bin/sh
# Gate the optional third-party mapper, not the Bluetooth keyboard service.
[ "$1" = sync ] || exit 2
[ -f /etc/upstart/kindle-button-mapper.conf ] || exit 0
[ ! -e /mnt/us/klinux/disable-button-mapper ] || exit 0
exec >/dev/null 2>&1
D="$(dirname "$0")"
. "$D/../lock.sh"
# Radio requests, boot and the watcher can overlap. Skip a busy pass; the
# watcher retries. Keep the state read and counter reset inside the same lock.
LOCK=/tmp/klinux-bt-mapper.lock
lock_take "$LOCK" bt-mapper || exit 0
trap 'lock_give "$LOCK"' EXIT
bt=$(lipc-get-prop com.lab126.btfd BTstate) || exit 0
case "$bt" in 0|1) ;; *) exit 0 ;; esac
job=kindle-button-mapper
state=$(initctl status "$job") || exit 0
case "$bt:$state" in
  "1:$job stop/waiting")
    # The binary's stable-run reset is unknown. Our deliberate radio cycles
    # must not exhaust the job's three-attempt boot guard.
    printf '0\n' >/mnt/us/kindle-button-mapper/boot_attempts || exit 0
    initctl start "$job"
    ;;
  "0:$job start/"*) initctl stop "$job" ;;
esac
exit 0
