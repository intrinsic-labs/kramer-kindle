/* The e-ink calls the puzzles make, on the Mac: a framebuffer in memory,
   every refresh counted instead of sent. */
#include "eink.h"
#include <string.h>

unsigned char fake_fb[SCREEN_W * SCREEN_H];
long fake_fast, fake_grey, fake_clean, fake_full;
static unsigned marker;

void eink_put(int x, int y, int w, int h, const unsigned char *from, int from_stride) {
  for (int row = 0; row < h; row++) memcpy(fake_fb + (size_t)(y + row) * SCREEN_W + x, from + (size_t)row * from_stride, (size_t)w);
}
unsigned eink_fast(int x, int y, int w, int h) { (void)x; (void)y; (void)w; (void)h; fake_fast++; return ++marker; }
unsigned eink_grey(int x, int y, int w, int h) { (void)x; (void)y; (void)w; (void)h; fake_grey++; return ++marker; }
unsigned eink_clean(int x, int y, int w, int h) { (void)x; (void)y; (void)w; (void)h; fake_clean++; return ++marker; }
void eink_wait(unsigned m) { (void)m; }
void eink_full(void) { fake_full++; }
