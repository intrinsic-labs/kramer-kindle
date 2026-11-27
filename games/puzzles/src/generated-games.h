/* What upstream's puzzles.h includes in a COMBINED build to declare each
   game structure (GAME(x)); here, the puzzles of puzzle-list.h. */
#define PUZZLE(x, mark) GAME(x)
#include "puzzle-list.h"
#undef PUZZLE
