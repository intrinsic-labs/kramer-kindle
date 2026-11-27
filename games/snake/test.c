/* The rules checked on the Mac: cc -Isrc -o /tmp/snake-test test.c src/snake.c && /tmp/snake-test */
#include "snake.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
  Snake s;
  snake_new(&s, 7);
  assert(s.length == 3 && !s.dead);
  Cell head = snake_at(&s, 0);
  s.food = (Cell){head.x + 1, head.y};
  Step a = snake_step(&s);
  assert(a.moved && a.ate && s.length == 4 && s.score == 1);
  snake_turn(&s, LEFT);                       /* straight back: refused */
  assert(s.waiting == 0);
  snake_turn(&s, UP); snake_turn(&s, LEFT);   /* a U-turn in two taps */
  assert(s.waiting == 2);
  s.food = (Cell){0, 0};
  snake_step(&s); snake_step(&s);
  assert(s.way == LEFT && !s.dead);
  snake_new(&s, 7);
  s.food = (Cell){0, 0};
  for (int i = 0; i < COLS; i++) snake_step(&s);
  assert(s.dead);                             /* the wall */
  Step none = snake_step(&s);
  assert(!none.moved);
  puts("ok");
  return 0;
}
