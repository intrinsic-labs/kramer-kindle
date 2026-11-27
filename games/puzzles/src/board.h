/* A puzzle's picture on the screen: upstream's drawing API (the
   drawing_api its mid-end calls) drawn into the screen's canvas, scaled up
   by a whole number, in greys from palette.c. Areas the puzzle reports
   changed go to screen.c to be sent to the glass. */
#ifndef BOARD_H
#define BOARD_H
#include "canvas.h"
#include "ink.h"
#include "puzzles.h"

#define BOARD_SCALE 2       /* screen pixels to a puzzle pixel: 1-pixel lines are 2 on a 300 ppi screen */

struct frontend {
  Canvas *canvas;
  Rect area;               /* where the puzzle may draw, screen pixels */
  Rect at;                 /* where it is drawn: its own size, scaled, centred in area */
  Rect clip;               /* screen pixels, inside at */
  Ink *inks;
  int ninks;
  int timer;               /* the mid-end asked for timer calls */
  char status[256];        /* the puzzle's status line */
  int status_new;          /* changed since status_seen() */
};
typedef struct frontend Board;

extern const drawing_api BOARD_API;
void board_place(Board *b, int w, int h);              /* the puzzle's size in its own pixels: centred in area */
void board_inks(Board *b, const char *puzzle, const float *rgb, int n);
void board_close(Board *b);
#endif
