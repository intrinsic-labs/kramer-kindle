#!/bin/sh
# Host checks for screen repair deadlines and Doom's changed picture rows.
set -eu
cd "$(dirname "$0")/../.."
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
CC=${CC:-cc}
FLAGS="-std=c11 -D_DEFAULT_SOURCE -Wall -Wextra -Werror -fsanitize=address,undefined -Igames/kindle -Igames/doom/src"
$CC $FLAGS games/test/keep.c -o "$WORK/keep"
"$WORK/keep"
$CC $FLAGS games/test/picture.c games/doom/src/picture.c -lm -o "$WORK/picture"
"$WORK/picture"
if [ "$(uname -s)" = Linux ]; then
  $CC $FLAGS games/test/touch.c -o "$WORK/touch"
  "$WORK/touch"
else
  echo "touch wait check skipped: requires Linux input headers (runs in CI)"
fi
