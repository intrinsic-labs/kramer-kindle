#!/bin/sh
# Makes the puzzles' how-to texts: fetches the manual (puzzles.but) from
# upstream at the commit vendor.sh pins, keeps it in dist/ (ignored by git)
# so later builds need no network, and extracts each puzzle's rules with
# extract.py, adding the touch notes (reword.py).
#   games/puzzles/help/make.sh <folder for the .txt files>
set -e
cd "$(dirname "$0")"
OUT=${1:?usage: make.sh <folder for the .txt files>}
PIN=$(sed -n 's/^PIN=\([0-9a-f]*\).*/\1/p' ../vendor.sh)
[ -n "$PIN" ] || { echo "no PIN in vendor.sh" >&2; exit 1; }
REPO=https://git.tartarus.org/simon/puzzles.git
KEEP=../../../dist/puzzles
BUT=$KEEP/manual-$PIN.but
if [ ! -s "$BUT" ]; then
  mkdir -p "$KEEP"
  WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
  git clone -q --filter=blob:none --no-checkout "$REPO" "$WORK/puzzles"
  git -C "$WORK/puzzles" show "$PIN:puzzles.but" >"$WORK/puzzles.but"
  [ -s "$WORK/puzzles.but" ] || { echo "could not read puzzles.but at $PIN" >&2; exit 1; }
  mv "$WORK/puzzles.but" "$BUT"
fi
python3 -B extract.py "$BUT" "$OUT"
