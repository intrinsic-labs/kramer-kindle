#include "snake.h"

static unsigned roll(Snake *s) { s->seed = s->seed * 1103515245u + 12345u; return (s->seed >> 16) & 0x7fff; }

Cell snake_at(const Snake *s, int back) { return s->body[(s->first - back + CELLS) % CELLS]; }

static int on_snake(const Snake *s, Cell c, int skip_tail) {
  for (int i = 0; i < s->length - skip_tail; i++) {
    Cell b = snake_at(s, i);
    if (b.x == c.x && b.y == c.y) return 1;
  }
  return 0;
}

static void feed(Snake *s) {
  if (s->length >= CELLS) { s->food.x = s->food.y = -1; return; }
  do { s->food.x = roll(s) % COLS; s->food.y = roll(s) % ROWS; } while (on_snake(s, s->food, 0));
}

void snake_new(Snake *s, unsigned seed) {
  *s = (Snake){.first = 2, .length = 3, .way = RIGHT, .seed = seed ? seed : 1};
  for (int i = 0; i < 3; i++) s->body[i] = (Cell){COLS / 2 - 3 + i, ROWS / 2};
  feed(s);
}

void snake_turn(Snake *s, Way way) {
  Way last = s->waiting ? s->asked[s->waiting - 1] : s->way;
  if (way == last || (way + 2) % 4 == last || s->waiting == 2) return;   /* no reversing into itself */
  s->asked[s->waiting++] = way;
}

Step snake_step(Snake *s) {
  static const Cell MOVE[4] = {{0, -1}, {1, 0}, {0, 1}, {-1, 0}};
  Step out = {0};
  if (s->dead) return out;
  if (s->waiting) { s->way = s->asked[0]; s->asked[0] = s->asked[1]; s->waiting--; }
  Cell head = snake_at(s, 0);
  head.x += MOVE[s->way].x; head.y += MOVE[s->way].y;
  out.ate = head.x == s->food.x && head.y == s->food.y;
  if (head.x < 0 || head.y < 0 || head.x >= COLS || head.y >= ROWS || on_snake(s, head, !out.ate)) { s->dead = 1; return out; }
  out.left = snake_at(s, s->length - 1);
  s->first = (s->first + 1) % CELLS;
  s->body[s->first] = head;
  out.moved = 1; out.head = head;
  if (out.ate) { s->length++; s->score++; feed(s); }
  return out;
}
