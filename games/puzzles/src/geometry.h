/* Where things are on the 1072 x 1448 portrait screen, in screen pixels.
   Every page has QUIT in the same place, bottom right (layout.c). */
#ifndef GEOMETRY_H
#define GEOMETRY_H
#include "eink.h"
#define HEAD_H 96                     /* the title along the top */
#define ROW_H 112                     /* a row of buttons */
#define BAR_Y (SCREEN_H - 2 * ROW_H)  /* the play page's two rows of buttons */
#define COL_W (SCREEN_W / 4)
#define QUIT_X (3 * COL_W)
#define QUIT_Y (SCREEN_H - ROW_H)
#define QUIT_W (SCREEN_W - QUIT_X)
#define QUIT_H ROW_H
#define STATUS_H 64                   /* the puzzle's status line */
#define KEY_H 104                     /* a row of the keypad */
#define KEYS_A_ROW 10
#define GAP 8                         /* between buttons, and round the puzzle */
#define LABEL 44                      /* type size on buttons */
#define TITLE 48
#endif
