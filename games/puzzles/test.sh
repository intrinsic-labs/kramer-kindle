#!/bin/sh
# The puzzles' checks on the Mac, no Kindle: every puzzle played through the
# real pages onto a fake screen (test/shots.c: PNGs, the save kept and
# restored, the glass never missing a change, what a tap sends), then random
# fingers on every puzzle under the address and undefined-behaviour
# sanitizers (test/fuzz.c, TOUCHES each, default 400; known upstream
# undefined behaviour is listed in test/ubsan.supp).
#   games/puzzles/test.sh [folder for the PNGs]     (default /tmp/puzzles-shots)
set -e
cd "$(dirname "$0")"
HERE=$(pwd)
OUT=${1:-/tmp/puzzles-shots}
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
CC=${CC:-cc}
SAN="-fsanitize=address,undefined"
FLAGS="-std=c11 -g -D_DEFAULT_SOURCE -DCOMBINED -Isrc -I../kindle -Iupstream -Istb -I../test"
APP="$(ls src/*.c | grep -v -e '/main.c$' -e '/layout.c$') ../kindle/canvas.c ../kindle/font.c ../kindle/ink.c ../kindle/raster.c ../kindle/text.c"
UPSTREAM=$(ls upstream/*.c)
TEST="test/drive.c test/fake_eink.c test/fake_stop.c ../test/png.c"
# upstream is compiled as it comes, without warnings; ours with all of them
build() {   # build <name> <main> <extra flags>
  mkdir -p "$WORK/$1"
  for f in $UPSTREAM; do $CC $FLAGS $3 -w -c "$f" -o "$WORK/$1/$(basename "$f" .c).o" & done; wait
  $CC $FLAGS $3 -Wall -Wextra -Werror -o "$WORK/$1/run" "$2" $APP $TEST "$WORK/$1"/*.o -lm -lz
}
build shots test/shots.c "-O1"
build fuzz test/fuzz.c "-O1 $SAN"
# Upstream does not use our screen geometry; reuse its sanitized objects.
build_help() {
  mkdir -p "$WORK/help-$1"
  $CC $FLAGS -O1 $SAN $2 -Wall -Wextra -Werror -o "$WORK/help-$1/run" test/help.c $APP $TEST "$WORK/fuzz"/*.o -lm -lz
}
build_help portrait ""
build_help landscape "-DSCREEN_W=1448 -DSCREEN_H=1072"
mkdir -p "$OUT"
# the pages' how-to texts and font sit beside the binary, as on the Kindle
mkdir "$WORK/s" "$WORK/f"
sh help/make.sh "$WORK/s/help"
HELP_OUT="$WORK/s/help" python3 -B -m unittest discover -s help -p 'test_*.py'
for d in s f; do [ $d = s ] || cp -R "$WORK/s/help" "$WORK/$d/help"; cp ../../apps/kit/fonts/Cardo-Regular.ttf "$WORK/$d/"; done
help_failed=0
for shape in portrait landscape; do
  mkdir -p "$OUT/help-$shape"
  (cd "$WORK/s" && "$WORK/help-$shape/run" "$OUT/help-$shape") || help_failed=1
done
[ "$help_failed" = 0 ] || exit 1
(cd "$WORK/s" && "$WORK/shots/run" "$OUT" $PUZZLE)
(cd "$WORK/f" && UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1:suppressions=$HERE/test/ubsan.supp" "$WORK/fuzz/run" "${TOUCHES:-400}" "${SEED:-1}" $PUZZLE)
