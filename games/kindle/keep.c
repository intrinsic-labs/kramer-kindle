/* Putting back what the Kindle paints over a running game (its clock, a
   launch finishing, the launcher's empty window), from the game's own copy. */
#include "eink.h"
#include <string.h>
#include <time.h>

/* Reading the framebuffer back is slow on this Kindle (about half a
   millisecond a row, and worse through the device file), so a look reads few
   rows: every FINE-th where the Kindle's own bar and clock are drawn, every
   COARSE-th below. Which rows moves on by one after each clean look, so a
   thin strip between them is found within COARSE looks. */
#define BAR_H 104
#define FINE 8
#define COARSE 32
#define LOOK_MS 1000      /* how often it looks */
#define EAGER_MS 500      /* while something is wrong, and just after opening */
#define OPENING_MS 10000
#define STREAK 3          /* repairs in a row before it looks less often: 2, 4, 8, then 16 s */
#define SHAPE_MS 1000     /* how often the screen's shape is checked */

static int watch_top = SCREEN_H, gone, phase, streak, lost, owed_first = -1, owed_last;
static long looked, opened, shaped;

static int differs(int y) { return memcmp(eink_mine(y), eink_at(0, y), SCREEN_W) != 0; }
static int gap(int y) { return y < BAR_H ? FINE : COARSE; }
static int sampled(int y) { return (y + phase) % gap(y) == 0; }

void eink_watch(int top) { watch_top = top; }

/* Something that keeps painting (a spinner under the game) is not answered
   with a refresh every second for ever. */
static long pause_ms(long now) {
  int over = streak - STREAK + 1;
  if (over > 0) return LOOK_MS << (over < 4 ? over : 4);
  return gone || now - opened < OPENING_MS ? EAGER_MS : LOOK_MS;
}

/* Looked at once a second, twice while something is wrong or the game has
   just opened; put back on the second look, which reads the same rows, so the
   Kindle has finished painting first. */
int eink_keep(void) {
  struct timespec t;
  int first = -1, last = -1;
  clock_gettime(CLOCK_MONOTONIC, &t);
  long now = t.tv_sec * 1000L + t.tv_nsec / 1000000L;
  if (!opened) opened = now;
  if (lost) return -1;
  if (now - shaped >= SHAPE_MS) { shaped = now; if ((lost = eink_moved())) return -1; }
  if (watch_top >= SCREEN_H || now - looked < pause_ms(now)) return 0;
  looked = now;
  for (int y = watch_top; y < SCREEN_H; y++)
    if (sampled(y) && differs(y)) { if (first < 0) first = y; last = y; }
  if (first < 0) {
    gone = 0; streak = 0; phase = (phase + 1) % COARSE;
    if (owed_first >= 0 && eink_clean(0, owed_first, SCREEN_W, owed_last - owed_first + 1)) owed_first = -1;
    return 0;
  }
  if (++gone < 2) return 0;
  gone = 0; streak++;
  first = first - COARSE + 1 < watch_top ? watch_top : first - COARSE + 1;      /* the rows between the ones read */
  last = last + COARSE - 1 >= SCREEN_H ? SCREEN_H - 1 : last + COARSE - 1;
  for (int y = first; y <= last; y++) memcpy(eink_at(0, y), eink_mine(y), SCREEN_W);
  if (!eink_clean(0, first, SCREEN_W, last - first + 1)) { owed_first = first; owed_last = last; }   /* asked again next look */
  return 0;
}
