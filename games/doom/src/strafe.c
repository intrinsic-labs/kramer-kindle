#include "strafe.h"
#include "eink.h"
#include "layout.h"
#include <stdlib.h>

#define MOST_W 256

/* Drawn as every button is, then, for on, black and white swapped: the stroke
   font only draws black, and its letters are pure black and white. */
void strafe_draw(int on) {
  const Button *b = layout_strafe();
  static unsigned char flipped[MOST_W * 128];
  if (!b || b->w > MOST_W || b->h > 128) return;
  eink_fill(b->x, b->y, b->w, b->h, WHITE);
  eink_box(b->x, b->y, b->w, b->h, 4);
  eink_words(b->x + (b->w - eink_words_w(b->label)) / 2, b->y + (b->h - eink_words_h()) / 2, b->label);
  if (on) {
    for (int row = 0; row < b->h; row++)
      for (int col = 0; col < b->w; col++) flipped[row * MOST_W + col] = (unsigned char)(255 - eink_mine(b->y + row)[b->x + col]);
    eink_put(b->x, b->y, b->w, b->h, flipped, MOST_W);
  }
  eink_fast(b->x, b->y, b->w, b->h);
}
