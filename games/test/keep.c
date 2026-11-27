/* Screen repair and sleep deadlines with a fake clock and framebuffer. */
#include "eink.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

static long clock_ms = 100000;
static unsigned char glass[SCREEN_W * SCREEN_H], own[SCREEN_W * SCREEN_H];
static int repairs, moved, fail_refresh;

static int test_clock(clockid_t id, struct timespec *t) {
  (void)id;
  t->tv_sec = clock_ms / 1000;
  t->tv_nsec = clock_ms % 1000 * 1000000;
  return 0;
}
#define clock_gettime test_clock
#include "../kindle/keep.c"
#undef clock_gettime

unsigned char *eink_at(int x, int y) { return glass + y * SCREEN_W + x; }
unsigned char *eink_mine(int y) { return own + y * SCREEN_W; }
int eink_moved(void) { return moved; }
unsigned eink_clean(int x, int y, int w, int h) {
  assert(x == 0 && w == SCREEN_W && y >= 0 && y + h <= SCREEN_H);
  repairs++;
  return !fail_refresh;
}

static void next_look(void) {
  long rest = eink_rest();
  assert(rest > 0 && rest <= 2000);
  clock_ms += rest;
  assert(eink_keep() == 0);
}

int main(void) {
  memset(own, 255, sizeof own);
  memcpy(glass, own, sizeof glass);
  assert(eink_rest() == 0);
  eink_watch(0);
  assert(eink_keep() == 0);
  assert(eink_rest() == 500);
  for (int i = 0; i < 40; i++) next_look();
  assert(eink_rest() == 2000 && repairs == 0);

  /* A popup is observed once, then repaired after painting has settled. */
  memset(glass, 0, sizeof glass);
  next_look();
  assert(repairs == 0 && eink_rest() == 500);
  fail_refresh = 1;
  next_look();
  assert(repairs == 1 && !memcmp(glass, own, sizeof glass));
  fail_refresh = 0;
  next_look();
  assert(repairs == 2);                  /* a failed refresh is retried */

  /* Rotating samples must eventually see a narrow mark near the edge. */
  for (int y = 1200; y < 1232; y++) memset(eink_at(1008, y), 0, 64);
  for (int i = 0; i < 70 && memcmp(glass, own, sizeof glass); i++) next_look();
  assert(!memcmp(glass, own, sizeof glass));

  moved = 1;
  clock_ms += eink_rest();
  assert(eink_keep() == -1 && eink_rest() == 0);
  puts("screen repair and idle deadlines passed");
  return 0;
}
