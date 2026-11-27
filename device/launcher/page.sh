#!/bin/sh
# Sourced by webapp.sh or helpers.sh close-pages under the global page-switch lock.
# webapp.sh also holds its own app lock; other app locks are taken here.
page_pid() { pgrep -f "mesquite -l net[.]klinux[.]$1 " | sort -n; }
page_identity() {
  page=$(page_pid "$1")
  set -- $page
  [ "$#" = 1 ] || return 1
  echo "$page:$(started "$page")"
}
page_fail() {
  say "switch blocked: $*"
  # One short line: the launcher's footer is a single line, as narrow as 472 px in some looks.
  echo "$*" >/tmp/klinux-launch-error
  return 1
}
page_end() {
  other_lock=""
  if [ "$1" != "$NAME" ]; then
    other_lock=/tmp/klinux-launch-$1
    lock_take "$other_lock" switch 50 || return 1
  fi
  sh "$KL/device/power/helpers.sh" end "$1" launcher
  ended=$?
  [ -z "$other_lock" ] || lock_give "$other_lock"
  [ "$ended" = 0 ] || return 1
  [ -z "$(page_pid "$1")" ] || return 1
  say "page closed $1"
}
page_switch() {
  rm -f /tmp/klinux-launch-error
  # Include helpers: retained helper can still own a write even if its page has disappeared.
  candidates=$( { sh "$KL/device/power/helpers.sh" pages
    for f in "$ROOT"/tmp/relay-*.name; do
      [ -f "$f" ] || continue
      port=${f##*/relay-}; port=${port%.name}
      [ -n "$(sh "$KL/device/power/helpers.sh" holder "$port")" ] && cat "$f"
    done; } | sort -u)
  for other in $candidates; do
    [ "$other" = home ] || [ "$other" = "$NAME" ] && continue
    # A retained, already-shut helper needs no page closure or signal.
    if app_retain_helper "$other" && [ -z "$(page_pid "$other")" ]; then
      opened=0
      for p in $(sh "$KL/device/power/helpers.sh" ports "$other"); do
        grep -q '^open' "$ROOT/tmp/relay-$p.want" 2>/dev/null && opened=1
      done
      [ "$opened" = 1 ] || continue
    fi
    page_end "$other" || { if [ "$other" = loom ]; then page_fail "Loom is busy: open it and press Stop"; else page_fail "$other is still closing. Try again"; fi; return 1; }
  done
}
page_prepare() {
  PAGE_BORN=/tmp/klinux-page-born-$$
  touch "$PAGE_BORN"
  page_switch || return 1
  PAGE_STAMP=/tmp/klinux-page-$NAME
  current=$(page_identity "$NAME")
  if [ -n "$current" ] && [ "$current" = "$(cat "$PAGE_STAMP" 2>/dev/null)" ] &&
     { { [ "$NAME" = loom ] && [ -e /tmp/klinux-awake.d/busy ]; } || [ ! -e "$DEPLOYED" ] || [ "$(stat -c %Y "$PAGE_STAMP")" -gt "$(stat -c %Y "$DEPLOYED")" ]; }; then
    PAGE_REUSED=1
    say "page reused $NAME pid=${current%%:*}"
  else
    page_end "$NAME" || { page_fail "$NAME is still closing. Try again"; return 1; }
    rm -rf "/var/local/mesquite/$APP_ID" 2>/dev/null
    say "page cold $NAME"
  fi
}
page_started() {
  current=$(page_identity "$NAME")
  [ -n "$current" ] || return 1
  # Only a new page gets a new age; opening it must never hide an intervening deploy.
  [ "$current" = "$(cat "$PAGE_STAMP" 2>/dev/null)" ] || { echo "$current" >"$PAGE_STAMP"; touch -r "$PAGE_BORN" "$PAGE_STAMP"; }
  rm -f "$PAGE_BORN"
}
