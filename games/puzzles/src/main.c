/* Simon Tatham's puzzles on a Kindle Paperwhite: the panel and the screen
   taken (../kindle), the pages (app.c), and the ways out. However it ends,
   the puzzle in play is kept to go on with. */
#include "app.h"
#include "eink.h"
#include "stop.h"
#include "touch.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define LOOK_MS 250     /* the longest it sleeps: the power button and screen are looked at between */

static long now_ms(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000L + t.tv_nsec / 1000000L;
}

static void leave(void) { stop_alive(); touch_close(); eink_close(); stop_close(); }

int main(void) {
  stop_open();
  if (touch_open() < 0) { fprintf(stderr, "puzzles: no touch panel, or another game has it\n"); return 1; }
  if (eink_open() < 0) { fprintf(stderr, "puzzles: this screen is not a 1072x1448 8-bit Kindle\n"); return 1; }
  atexit(leave);                                  /* only now is there a screen to put back */
  eink_watch(0);
  if (app_open(now_ms()) < 0) { fprintf(stderr, "puzzles: out of memory\n"); return 1; }
  for (;;) {
    Contact c;
    while (touch_contact(&c)) app_contact(now_ms(), &c);
    if (touch_quit() || eink_keep() < 0) { app_leave(); return 0; }
    stop_alive();
    app_tick(now_ms());
    long rest = app_rest(now_ms());
    touch_wait(rest < 0 || rest > LOOK_MS ? LOOK_MS : rest);
  }
}
