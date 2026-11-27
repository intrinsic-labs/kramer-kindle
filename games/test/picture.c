/* Doom's partial refreshes and the rows recreated for screen repair. */
#include "eink.h"
#include "picture.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static unsigned char glass[SCREEN_W * SCREEN_H], row[SCREEN_W];
static uint32_t rgb[320 * 200];
static void (*remake)(int, unsigned char *);
static int frames, top, height;

unsigned char *eink_at(int x, int y) { return glass + y * SCREEN_W + x; }
void eink_fill(int x, int y, int w, int h, unsigned char shade) {
  for (int i = y; i < y + h; i++) memset(eink_at(x, i), shade, w);
}
void eink_rows(int first, int end, void (*made)(int, unsigned char *)) {
  assert(first == 0 && end == GAME_H);
  remake = made;
}
unsigned eink_fast(int x, int y, int w, int h) {
  assert(x == 0 && w == SCREEN_W && y >= 0 && h > 0 && y + h <= GAME_H);
  frames++; top = y; height = h;
  return frames;
}
unsigned eink_clean(int x, int y, int w, int h) {
  (void)x; (void)y; (void)w; (void)h;
  return 1;
}
void eink_wait(unsigned marker) { (void)marker; }

int main(void) {
  picture_open();
  assert(remake);
  remake(0, row);
  for (int x = 0; x < SCREEN_W; x++) assert(row[x] == BLACK);
  picture_frame(rgb, 320, 200, 1000);
  assert(frames == 1 && top == 0 && height == GAME_H);
  picture_frame(rgb, 320, 200, 1100);
  assert(frames == 1);

  /* One source row changes: only its stretched rows go to the panel. */
  for (int x = 0; x < 320; x++) rgb[100 * 320 + x] = 0xffffff;
  picture_frame(rgb, 320, 200, 1200);
  assert(frames == 2 && top == 335 && height == 4);
  for (int y = 0; y < GAME_H; y++) {
    remake(y, row);
    assert(!memcmp(row, eink_at(0, y), SCREEN_W));
  }
  memset(eink_at(0, top), 0, SCREEN_W);  /* another window paints over it */
  remake(top, row);
  for (int x = 0; x < SCREEN_W; x++) assert(row[x] == WHITE);
  picture_frame(rgb, 320, 200, 1300);
  assert(frames == 2);                 /* repair uses remake, not a new frame */
  puts("Doom changed rows and repair picture passed");
  return 0;
}
