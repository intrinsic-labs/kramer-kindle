/* What a puzzle's colour becomes on e-ink: a grey, or a grey crossed by a
   pattern in a second grey (where two colours would otherwise look alike).
   Areas take the pattern; lines and letters take the plain grey. The
   pattern is fixed to the screen, so neighbouring areas line up. */
#ifndef INK_H
#define INK_H
typedef enum {
  PAT_NONE,
  PAT_DIAG,        /* lines falling to the right */
  PAT_BACK,        /* lines falling to the left */
  PAT_CROSS,       /* both */
  PAT_DOTS,
  PAT_ROWS,        /* level lines */
  PAT_COLS,        /* upright lines */
  PAT_CHECK,       /* a fine checkerboard */
  PAT_COUNT
} Pattern;

typedef struct {
  unsigned char grey;      /* the area's ground */
  unsigned char ink;       /* the pattern's lines, and lines and letters in this colour */
  unsigned char pattern;   /* a Pattern */
  unsigned char hollow;    /* letters drawn as outlines: a second kind of text in the same grey */
} Ink;

int ink_on(int pattern, int x, int y);             /* 1 where the pattern's lines fall */
static inline unsigned char ink_at(const Ink *k, int x, int y) {
  return k->pattern && ink_on(k->pattern, x, y) ? k->ink : k->grey;
}
Ink ink_solid(unsigned char grey);
Ink ink_patterned(unsigned char grey, unsigned char ink, int pattern);
#endif
