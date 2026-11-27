# Sourced. Locks for the scripts that must not overlap (one app's launch and
# the keeper acting on its helper, two awake.sh at once, two mounts). A lock is
# a symlink whose target names its owner: the pid, the pid's start time and a
# role. Making it is one step, so it is never seen without its owner. A lock
# whose owner is gone, or whose pid now belongs to another process (same pid,
# another start time), is taken over; a live owner's lock never is.
#   lock_take <path> <role> [tenths]   0 once taken; waits up to tenths/10 s (default none)
#   lock_give <path>                   lets go of a lock this shell holds
#   lock_role <path>                   the role of the live owner, if any
#   alive "<pid> <start>"              that very process is still running
started() { sed 's/^.*) //' "/proc/$1/stat" 2>/dev/null | cut -d' ' -f20; }   # field 22 of stat: after the name
alive() { set -- $1; [ -n "$1" ] && [ -n "$2" ] && [ "$(started "$1")" = "$2" ]; }
LOCK_ME="$$ $(started $$)"

lock_role() {
  o=$(readlink "$1" 2>/dev/null) || return 0
  alive "$o" && { set -- $o; echo "$3"; }
}
lock_take() {
  t=0
  [ -d "$1" ] && [ ! -L "$1" ] && rm -rf "$1"      # a lock folder left by older code: ln would make its link inside
  while :; do
    ln -s "$LOCK_ME $2" "$1" 2>/dev/null && return 0
    o=$(readlink "$1" 2>/dev/null)
    if [ -n "$o" ] && ! alive "$o"; then
      # Left by an owner that is gone. Cleared under a second lock, and only if it is still that
      # one: two waiters clearing at once could otherwise remove the lock the first just took.
      if mkdir "$1.clear" 2>/dev/null; then
        [ "$(readlink "$1" 2>/dev/null)" = "$o" ] && rm -f "$1"
        rmdir "$1.clear"
        continue
      fi
      [ -d "$1.clear" ] && [ "$t" -ge 20 ] && rmdir "$1.clear" 2>/dev/null    # its clearer died within those few steps
    fi
    [ "$t" -lt "${3:-0}" ] || return 1
    t=$((t + 1)); usleep 100000
  done
}
lock_give() {
  o=$(readlink "$1" 2>/dev/null) || return 0
  case "$o" in "$LOCK_ME "*) rm -f "$1" ;; esac
}
