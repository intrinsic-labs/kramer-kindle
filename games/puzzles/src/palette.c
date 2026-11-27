#include "palette.h"
#include "palette_fixes.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

#define LEVEL 17           /* one step of the screen's 16 greys */
#define ALIKE 0.25f        /* colours further apart than this should not look the same */

static float lightness(const float *c) { return 0.299f * c[0] + 0.587f * c[1] + 0.114f * c[2]; }

static float apart(const float *a, const float *b) {
  return sqrtf((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2]));
}

/* Lighter than the background is white too: the bevels and glints of a
   colour screen are flat on paper. */
static unsigned char grey_of(const float *c, float ground) {
  float v = ground > 0 ? lightness(c) / ground : lightness(c);
  if (v > 1) v = 1;
  return (unsigned char)(lrintf(v * 15) * LEVEL);
}

static const unsigned char SPARE[] = {PAT_DIAG, PAT_DOTS, PAT_BACK, PAT_CROSS, PAT_ROWS, PAT_COLS, PAT_CHECK};

void palette_map(const char *puzzle, const float *rgb, int n, Ink *out) {
  float ground = lightness(rgb);
  int spare = 0;
  for (int i = 0; i < n; i++) out[i] = ink_solid(i ? grey_of(rgb + 3 * i, ground) : 255);
  for (int i = 1; i < n; i++)
    for (int j = 1; j < i; j++) {
      if (out[j].pattern || abs(out[i].grey - out[j].grey) > LEVEL || apart(rgb + 3 * i, rgb + 3 * j) < ALIKE) continue;
      out[i].pattern = SPARE[spare++ % (int)sizeof SPARE];
      out[i].ink = out[i].grey >= 136 ? 0 : 255;
      break;
    }
  for (int f = 0; f < PALETTE_FIX_COUNT; f++)
    if (!strcmp(PALETTE_FIXES[f].puzzle, puzzle))
      for (int c = PALETTE_FIXES[f].first; c <= PALETTE_FIXES[f].last && c < n; c++) out[c] = PALETTE_FIXES[f].ink;
}
