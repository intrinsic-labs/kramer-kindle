/* The play page around the puzzle: its name and type along the top (with
   MARK where the right button means something), the status line, the
   keypad the puzzle asks for, and the two rows of buttons. Places them,
   draws them and says which was touched. */
#ifndef CHROME_H
#define CHROME_H
#include "ui.h"
#define MOST_KEYS 30

enum {                                   /* what a touch on the page asks for */
  DO_NOTHING = -1,
  DO_BACK, DO_NEW, DO_RESTART, DO_TYPE, DO_UNDO, DO_REDO, DO_SOLVE, DO_QUIT,
  DO_MARK,
  DO_KEY                                 /* DO_KEY + n: the keypad's nth key */
};

typedef struct {
  Rect head, area, status, keys;         /* area: the puzzle's */
  Button bar[8];                         /* in DO_ order */
  Button mark;
  int has_mark, has_status;
  Button key[MOST_KEYS];
  int nkeys;
  char title[96], status_words[256], verdict[16];
} Chrome;

void chrome_place(Chrome *c, int has_status, const char *const *keys, int nkeys, int has_mark);
void chrome_draw(const Chrome *c);       /* all but the puzzle */
void chrome_head(const Chrome *c);
void chrome_status(const Chrome *c);
int chrome_hit(const Chrome *c, int x, int y);
#endif
