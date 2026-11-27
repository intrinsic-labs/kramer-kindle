#include "pad.h"
#include "eink.h"

const Button *pad_at(int x, int y) {
  for (int i = 0; i < PAD_COUNT; i++) {
    const Button *b = &PAD[i];
    if (x >= b->x && x < b->x + b->w && y >= b->y && y < b->y + b->h) return b;
  }
  return 0;
}

void pad_draw(void) {
  eink_fill(0, PAD_TOP, SCREEN_W, SCREEN_H - PAD_TOP, WHITE);
  for (int i = 0; i < PAD_COUNT; i++) {
    const Button *b = &PAD[i];
    eink_box(b->x, b->y, b->w, b->h, 4);
    eink_words(b->x + (b->w - eink_words_w(b->label)) / 2, b->y + (b->h - eink_words_h()) / 2, b->label);
  }
  eink_full();
}
