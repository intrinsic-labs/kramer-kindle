#include "ink.h"

/* Spacing chosen to read on a 300 ppi screen at arm's length: lines 2 px
   wide every 9, dots 3 px every 8. */
int ink_on(int pattern, int x, int y) {
  switch (pattern) {
    case PAT_DIAG: return (x - y + 9000) % 9 < 2;
    case PAT_BACK: return (x + y) % 9 < 2;
    case PAT_CROSS: return (x - y + 9000) % 9 < 2 || (x + y) % 9 < 2;
    case PAT_DOTS: return x % 8 < 3 && y % 8 < 3;
    case PAT_ROWS: return y % 9 < 2;
    case PAT_COLS: return x % 9 < 2;
    case PAT_CHECK: return ((x >> 1) + (y >> 1)) & 1;
    default: return 0;
  }
}

Ink ink_solid(unsigned char grey) { return (Ink){grey, grey, PAT_NONE, 0}; }
Ink ink_patterned(unsigned char grey, unsigned char ink, int pattern) { return (Ink){grey, ink, (unsigned char)pattern, 0}; }
