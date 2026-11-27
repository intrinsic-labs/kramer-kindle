/* Snake on the e-ink screen: the score line, the field and its squares. Only
   the squares that changed are refreshed. */
#ifndef BOARD_H
#define BOARD_H
#include "snake.h"
void board_draw(const Snake *s, int best);            /* everything, before pad_draw */
void board_step(const Snake *s, Step step);           /* after a step */
void board_say(const Snake *s, int best, const char *note);   /* the line over the field */
#endif
