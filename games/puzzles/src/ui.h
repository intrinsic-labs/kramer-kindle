/* The pages' furniture, drawn into the screen's canvas and marked for the
   next push: buttons, words, cleared areas. */
#ifndef UI_H
#define UI_H
#include "canvas.h"
typedef struct {
  Rect r;
  const char *label;
  int on;             /* set: black with white letters (a toggle that is on, the current choice) */
  int off;            /* nothing to do now: grey */
} Button;

void ui_clear(Rect r);
void ui_button(const Button *b);
void ui_words(Rect r, float size, int align, unsigned char grey, const char *words);  /* align: text.h, set in r */
void ui_corner(Rect r, int size);                                                  /* a black triangle in r's top right corner */
Rect ui_cell(Rect r, int gap);                                                     /* r less a gap all round */
#endif
