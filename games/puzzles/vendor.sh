#!/bin/sh
# Puts Simon Tatham's Portable Puzzle Collection (MIT, see upstream/LICENCE)
# into games/puzzles/upstream at the pinned commit, unmodified: the puzzles
# in src/puzzle-list.h, the shared code they need and the licence, nothing
# else. Change PIN, run this, then build and look at every puzzle again
# (test.sh). The clone is made in its own empty folder and removed after.
#   games/puzzles/vendor.sh
set -e
cd "$(dirname "$0")"
REPO=https://git.tartarus.org/simon/puzzles.git
PIN=616da16f25da428ccda805536209095bd062676e    # 2026-09-22, "Mines: add a user preference for question marks."
CORE="combi divvy draw-poly drawing dsf findloop grid hat latin laydomino loopgen malloc matching midend misc
      penrose penrose-legacy random sort spectre tdq tree234 version printing"
HEADERS="puzzles.h grid.h hat.h hat-internal.h hat-tables.h latin.h loopgen.h matching.h penrose.h
         penrose-internal.h penrose-legacy.h spectre.h spectre-internal.h spectre-tables-auto.h
         spectre-tables-manual.h tree234.h version.h"
GAMES=$(sed -n 's/^PUZZLE(\([a-z]*\), [01])$/\1/p' src/puzzle-list.h)
[ -n "$GAMES" ] || { echo "no puzzles found in src/puzzle-list.h" >&2; exit 1; }
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
mkdir "$WORK/clone"
git clone -q "$REPO" "$WORK/clone/puzzles"
git -C "$WORK/clone/puzzles" checkout -q "$PIN"
rm -rf upstream; mkdir upstream
for f in LICENCE README $HEADERS; do cp "$WORK/clone/puzzles/$f" upstream/; done
for f in $CORE $GAMES; do cp "$WORK/clone/puzzles/$f.c" upstream/; done
echo "vendored $(echo $GAMES | wc -w | tr -d ' ') puzzles at $PIN"
