#include "board.h"
#include "eink.h"
#include <stdio.h>

#define SIZE 48
#define LEFT_X 8
#define TOP_Y 72
#define LINE_Y 20

static void square(Cell c, int what) {   /* 0 empty, 1 snake, 2 food */
  int x = LEFT_X + c.x * SIZE, y = TOP_Y + c.y * SIZE;
  if (c.x < 0) return;
  eink_fill(x, y, SIZE, SIZE, WHITE);
  if (what == 1) eink_fill(x + 2, y + 2, SIZE - 4, SIZE - 4, BLACK);
  if (what == 2) { eink_fill(x + 8, y + 8, SIZE - 16, SIZE - 16, BLACK); eink_fill(x + 18, y + 18, SIZE - 36, SIZE - 36, WHITE); }
}

static void rub(Cell c) { if (c.x >= 0) eink_clean(LEFT_X + c.x * SIZE, TOP_Y + c.y * SIZE, SIZE, SIZE); }
static void show(Cell c) { if (c.x >= 0) eink_fast(LEFT_X + c.x * SIZE, TOP_Y + c.y * SIZE, SIZE, SIZE); }

static void line(const Snake *s, int best, const char *note) {
  char words[40];
  snprintf(words, sizeof words, "SNAKE %d  BEST %d  %s", s->score, best, note);
  eink_fill(0, 0, SCREEN_W, TOP_Y - 8, WHITE);
  eink_words(LEFT_X + 4, LINE_Y, words);
}

void board_say(const Snake *s, int best, const char *note) {
  line(s, best, note);
  eink_clean(0, 0, SCREEN_W, TOP_Y - 8);
}

void board_draw(const Snake *s, int best) {
  eink_fill(0, 0, SCREEN_W, TOP_Y + ROWS * SIZE + 16, WHITE);
  eink_box(LEFT_X - 4, TOP_Y - 4, COLS * SIZE + 8, ROWS * SIZE + 8, 4);
  for (int i = 0; i < s->length; i++) square(snake_at(s, i), 1);
  square(s->food, 2);
  line(s, best, "TAP A WAY");
}

void board_step(const Snake *s, Step step) {
  if (!step.moved) return;
  if (!step.ate) { square(step.left, 0); rub(step.left); }
  square(step.head, 1); show(step.head);
  if (step.ate) { square(s->food, 2); show(s->food); }
}
