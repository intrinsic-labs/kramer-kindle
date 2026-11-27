/* Putting back what the Kindle paints over a running game (its clock, a
   launch finishing, the launcher's empty window), from the game's own copy. */
#include "eink.h"
#include <string.h>
#include <time.h>

/* Reading the framebuffer back is slow on this Kindle, so a look reads
   little of it: every FINE-th row where the Kindle's own bar and clock are
   drawn, every COARSE-th below, and of each row one CHUNK in every
   BAR_SPREAD or SPREAD bytes, each row starting one chunk further on than
   the row above, so a few rows together cover the width. After each clean
   look the rows and the chunks move on by one, so narrow marks between the
   sampled chunks are eventually found too. */
#define BAR_H 104
#define FINE 8
#define COARSE 32
#define CHUNK 16          /* one load from the framebuffer */
#define BAR_SPREAD 128    /* the clock changes a digit at a time */
#define SPREAD 256
#define LOOK_MS 1000      /* how often it looks */
#define CALM 10           /* clean looks in a row before it looks only every CALM_MS */
#define CALM_MS 2000
#define EAGER_MS 500      /* while something is wrong, and just after opening */
#define OPENING_MS 10000
#define STREAK 3          /* repairs in a row before it looks less often: 2, 4, 8, then 16 s */
#define SHAPE_MS 2000     /* how often the screen's shape is checked */

static int watch_top = SCREEN_H, gone, phase, rounds, calm, streak, lost, owed_first = -1, owed_last;
static long looked, opened, shaped;

static int gap(int y) { return y < BAR_H ? FINE : COARSE; }
static int spread(int y) { return y < BAR_H ? BAR_SPREAD : SPREAD; }

/* The framebuffer is not cached, and with the Kindle idle its memory runs
   slow: a load from it cost about 40 us on the device, so whole rows (55 a
   look) took 50 to 100 ms a look, 5 to 10% of the CPU with the game standing
   still (2026-11-15). A chunk is read in one load (a vector, where memcpy
   would make four) and compared in cached memory. */
typedef unsigned char Chunk __attribute__((vector_size(CHUNK), aligned(1)));

static int differs(int y) {
  const unsigned char *glass = eink_at(0, y), *own = eink_mine(y);
  for (int x = (y / gap(y) + phase + rounds) % (spread(y) / CHUNK) * CHUNK; x + CHUNK <= SCREEN_W; x += spread(y)) {
    Chunk got = *(const volatile Chunk *)(glass + x);
    if (memcmp(&got, own + x, CHUNK)) return 1;
  }
  return 0;
}
static int sampled(int y) { return (y + phase) % gap(y) == 0; }

void eink_watch(int top) { watch_top = top; }

static long now_ms(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000L + t.tv_nsec / 1000000L;
}

/* Something that keeps painting (a spinner under the game) is not answered
   with a refresh every second for ever; a screen left alone a while is
   looked at less often, since every wake costs the battery. */
static long pause_ms(long now) {
  int over = streak - STREAK + 1;
  if (over > 0) return LOOK_MS << (over < 4 ? over : 4);
  if (gone || now - opened < OPENING_MS) return EAGER_MS;
  return calm >= CALM ? CALM_MS : LOOK_MS;
}

/* A game sleeps this long at most between calls, so it wakes only when
   there is a look or a shape check to make, not on a fixed beat. */
long eink_rest(void) {
  long now = now_ms(), rest = shaped + SHAPE_MS - now;
  if (!opened || lost) return 0;
  if (watch_top < SCREEN_H && looked + pause_ms(now) - now < rest) rest = looked + pause_ms(now) - now;
  return rest > 0 ? rest : 0;
}

/* Looked at once a second (every two once all has been well for a while),
   twice while something is wrong or the game has just opened; put back on
   the second look, which reads the same places, so the Kindle has finished
   painting first. */
int eink_keep(void) {
  int first = -1, last = -1;
  long now = now_ms();
  if (!opened) opened = now;
  if (lost) return -1;
  int look = watch_top < SCREEN_H && now - looked >= pause_ms(now);
  if (look || now - shaped >= SHAPE_MS) { shaped = now; if ((lost = eink_moved())) return -1; }   /* with a look: one wake */
  if (!look) return 0;
  looked = now;
  for (int y = watch_top; y < SCREEN_H; y++)
    if (sampled(y) && differs(y)) { if (first < 0) first = y; last = y; }
  if (first < 0) {
    gone = 0; streak = 0; phase = (phase + 1) % COARSE;
    if (!phase) rounds++;
    if (calm < CALM) calm++;
    if (owed_first >= 0 && eink_clean(0, owed_first, SCREEN_W, owed_last - owed_first + 1)) owed_first = -1;
    return 0;
  }
  calm = 0;
  if (++gone < 2) return 0;
  gone = 0; streak++;
  first = first - COARSE + 1 < watch_top ? watch_top : first - COARSE + 1;      /* the rows between the ones read */
  last = last + COARSE - 1 >= SCREEN_H ? SCREEN_H - 1 : last + COARSE - 1;
  for (int y = first; y <= last; y++) memcpy(eink_at(0, y), eink_mine(y), SCREEN_W);
  if (!eink_clean(0, first, SCREEN_W, last - first + 1)) { owed_first = first; owed_last = last; }   /* asked again next look */
  return 0;
}
