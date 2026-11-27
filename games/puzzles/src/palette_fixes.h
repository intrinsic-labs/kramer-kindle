/* Colours set by hand, for puzzles whose meaning the general rule loses. */
#ifndef PALETTE_FIXES_H
#define PALETTE_FIXES_H
#include "ink.h"
typedef struct {
  const char *puzzle;     /* upstream's short name */
  int first, last;        /* the puzzle's own colour numbers (its COL_ enum), first to last */
  Ink ink;
} InkFix;
extern const InkFix PALETTE_FIXES[];
extern const int PALETTE_FIX_COUNT;
#endif
