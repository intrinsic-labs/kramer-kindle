/* Hand-set greys, by puzzle and colour number (upstream's COL_ order at
   the pinned commit; a new upstream means checking these again). The
   usual reasons: a colour that only tints (gone, or a light grey), an
   error colour (outlined letters, or a grey that differs from black), and
   colours that tell pieces apart (greys far apart, then patterns). */
#include "palette_fixes.h"

#define SOLID(g) {g, g, PAT_NONE, 0}
#define HOLLOW(g) {g, g, PAT_NONE, 1}
#define PATTERN(g, ink, p) {g, ink, p, 0}
#define ONE(puzzle, c, ink) {puzzle, c, c, ink}

const InkFix PALETTE_FIXES[] = {
  /* letters in error drawn as outlines */
  ONE("keen", 4, HOLLOW(0)),
  ONE("solo", 0, SOLID(255)),
  ONE("solo", 6, HOLLOW(0)),
  ONE("towers", 4, HOLLOW(0)),
  ONE("unequal", 4, HOLLOW(0)),

  /* guess: an empty hole is light; ten pegs told apart by grey and pattern */
  ONE("guess", 5, SOLID(221)),
  ONE("guess", 6, SOLID(0)),
  ONE("guess", 7, PATTERN(255, 0, PAT_DIAG)),
  ONE("guess", 8, PATTERN(255, 0, PAT_DOTS)),
  ONE("guess", 9, SOLID(119)),
  ONE("guess", 10, PATTERN(255, 0, PAT_CROSS)),
  ONE("guess", 11, PATTERN(255, 0, PAT_ROWS)),
  ONE("guess", 12, PATTERN(255, 0, PAT_COLS)),
  ONE("guess", 13, PATTERN(119, 255, PAT_DIAG)),
  ONE("guess", 14, PATTERN(255, 0, PAT_CHECK)),
  ONE("guess", 15, PATTERN(119, 255, PAT_DOTS)),
  ONE("guess", 16, SOLID(0)),
  ONE("guess", 17, SOLID(255)),

  /* light up: lit squares a light grey under white bulbs */
  ONE("lightup", 4, SOLID(204)),

  /* loopy: a line ruled out is gone; a mistake is a mid grey */
  ONE("loopy", 4, SOLID(119)),
  ONE("loopy", 6, SOLID(255)),

  /* map: four region colours, two greys and two patterns */
  ONE("map", 2, SOLID(187)),
  ONE("map", 3, PATTERN(255, 0, PAT_DIAG)),
  ONE("map", 4, SOLID(85)),
  ONE("map", 5, PATTERN(255, 0, PAT_DOTS)),
  ONE("map", 6, SOLID(0)),
  ONE("map", 7, SOLID(255)),

  /* mines: hidden squares grey and raised, open ones white, all numbers black */
  ONE("mines", 0, SOLID(204)),
  ONE("mines", 1, SOLID(255)),
  {"mines", 2, 14, SOLID(0)},
  ONE("mines", 15, SOLID(119)),
  {"mines", 16, 19, SOLID(0)},
  ONE("mines", 20, SOLID(255)),
  ONE("mines", 21, SOLID(119)),
  ONE("mines", 22, HOLLOW(0)),

  /* mosaic: finished clues grey, readable on black and on white */
  ONE("mosaic", 5, SOLID(153)),

  /* net and netslide: wires with power are grey inside a black edge */
  ONE("net", 5, SOLID(170)),
  ONE("netslide", 5, SOLID(170)),
  ONE("netslide", 7, SOLID(170)),

  /* palisade: an undecided edge is grey, one ruled out is gone */
  ONE("palisade", 3, SOLID(187)),
  ONE("palisade", 4, SOLID(255)),

  /* same game: nine colours */
  ONE("samegame", 1, SOLID(34)),
  ONE("samegame", 2, SOLID(136)),
  ONE("samegame", 3, PATTERN(255, 0, PAT_DIAG)),
  ONE("samegame", 4, SOLID(204)),
  ONE("samegame", 5, PATTERN(255, 0, PAT_DOTS)),
  ONE("samegame", 6, PATTERN(136, 0, PAT_CROSS)),
  ONE("samegame", 7, SOLID(85)),
  ONE("samegame", 8, PATTERN(255, 0, PAT_CHECK)),
  ONE("samegame", 9, PATTERN(204, 0, PAT_ROWS)),

  /* signpost: chains are told apart by their letters, so one light grey;
     linked arrows and numbers dimmed to a grey that still reads */
  ONE("signpost", 8, SOLID(153)),
  ONE("signpost", 10, SOLID(0)),
  ONE("signpost", 11, SOLID(85)),
  {"signpost", 13, 27, SOLID(221)},
  {"signpost", 28, 43, SOLID(85)},
  {"signpost", 44, 59, SOLID(153)},
  {"signpost", 60, 75, SOLID(255)},

  /* slant: no shading behind a filled square */
  ONE("slant", 7, SOLID(255)),

  /* tents: grass a light grey, tents dark, a tent in error crossed */
  ONE("tents", 2, SOLID(221)),
  ONE("tents", 5, SOLID(51)),
  ONE("tents", 6, PATTERN(204, 0, PAT_CROSS)),
  ONE("tents", 7, HOLLOW(0)),

  /* tracks: errors a mid grey, behind a clue a light grey */
  ONE("tracks", 7, SOLID(119)),
  ONE("tracks", 10, SOLID(119)),
  ONE("tracks", 12, SOLID(204)),
};
const int PALETTE_FIX_COUNT = sizeof PALETTE_FIXES / sizeof PALETTE_FIXES[0];
