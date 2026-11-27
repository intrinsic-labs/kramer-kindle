/* A puzzle's colours made into e-ink greys (ink.h). Each is first its
   lightness against the puzzle's background, which becomes white; colours
   that would then look alike get patterns; palette_fixes.c sets out the
   puzzles where that is not enough, colour by colour. */
#ifndef PALETTE_H
#define PALETTE_H
#include "ink.h"
void palette_map(const char *puzzle, const float *rgb, int n, Ink *out);   /* puzzle: upstream's short name */
#endif
