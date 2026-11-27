/* Snake on a Kindle Paperwhite, for fingers: the field on the e-ink screen
   (board.c), the rules (snake.c), the pad under it (layout.c, ../kindle). */
#include "board.h"
#include "eink.h"
#include "pad.h"
#include "snake.h"
#include "stop.h"
#include "touch.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

#define LOOK_MS 250     /* the longest it sleeps: the power button and screen are looked at between */

static Snake snake;
static int best, going;

static long now_ms(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000L + t.tv_nsec / 1000000L;
}

static void leave(void) { stop_alive(); touch_close(); eink_close(); stop_close(); }

static void keep_best(void) {
  FILE *f;
  if (snake.score <= best) return;
  best = snake.score;
  if ((f = fopen("best", "w"))) { fprintf(f, "%d\n", best); fclose(f); }
}

static void fresh(void) {
  snake_new(&snake, (unsigned)now_ms());
  going = 0;
  board_draw(&snake, best);
  pad_draw();
}

static void pressed(unsigned char key) {
  static const char WAYS[] = "urdl";
  if (key == 'n') { fresh(); return; }
  for (int i = 0; i < 4; i++)
    if (key == WAYS[i] && !snake.dead) {
      if (!going) { going = 1; if (i != LEFT) snake.way = (Way)i; board_say(&snake, best, ""); }
      else snake_turn(&snake, (Way)i);
    }
}

int main(void) {
  FILE *f = fopen("best", "r");
  const char *slow = getenv("SNAKE_STEP_MS");
  long first = slow ? atol(slow) : 300, next = 0;
  if (f) { if (fscanf(f, "%d", &best) != 1) best = 0; fclose(f); }
  stop_open();
  if (touch_open() < 0) { fprintf(stderr, "snake: no touch panel, or another game has it\n"); return 1; }
  if (eink_open() < 0) { fprintf(stderr, "snake: this screen is not a 1072x1448 8-bit Kindle\n"); return 1; }
  atexit(leave);                                  /* only now is there a screen to put back */
  eink_watch(0);
  fresh();
  for (;;) {
    int down; unsigned char key;
    long rest;
    while (touch_key(&down, &key)) if (down) pressed(key);
    if (touch_quit() || eink_keep() < 0) return 0;
    stop_alive();
    if (going && !snake.dead && now_ms() >= next) {
      long step = first - snake.score * 6;        /* quicker as it grows */
      Step change = snake_step(&snake);
      board_step(&snake, change);
      if (change.ate) board_say(&snake, best, "");
      if (snake.dead) { keep_best(); board_say(&snake, best, "OUCH. NEW?"); }
      next = now_ms() + (step < 140 ? 140 : step);
    }
    rest = going && !snake.dead ? next - now_ms() : LOOK_MS;   /* asleep until the next step, a finger, or a look round */
    touch_wait(rest < 1 ? 1 : rest > LOOK_MS ? LOOK_MS : rest);
  }
}
