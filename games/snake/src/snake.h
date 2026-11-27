/* Snake's rules, nothing about the screen: a snake on a grid that grows when
   it eats and dies on a wall or on itself. */
#ifndef SNAKE_H
#define SNAKE_H
#define COLS 22
#define ROWS 20
#define CELLS (COLS * ROWS)

typedef struct { signed char x, y; } Cell;
typedef enum { UP, RIGHT, DOWN, LEFT } Way;

typedef struct {
  Cell body[CELLS];      /* a ring: head at body[first], tail `length` behind it */
  int first, length;
  Way way, asked[2];     /* turns waiting, so two quick taps make a U-turn */
  int waiting;
  Cell food;
  int dead, score;
  unsigned seed;
} Snake;

typedef struct { int moved, ate; Cell head, left; } Step;   /* what one step changed */

void snake_new(Snake *s, unsigned seed);
void snake_turn(Snake *s, Way way);
Step snake_step(Snake *s);
Cell snake_at(const Snake *s, int back);   /* 0 is the head */
#endif
