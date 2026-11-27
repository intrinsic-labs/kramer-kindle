/* The drag pad's mapping checked on the Mac:
   cc -Isrc -o /tmp/steer-test test.c src/steer.c -lm && /tmp/steer-test */
#include "steer.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static Steer s;
static int fwd, across;

static void tic(int down, int x0, int y0, int x, int y, int strafe, int tics) {
  steer_move(&s, tics, down, x0, y0, x, y, strafe, &fwd, &across);
}

int main(void) {
  /* a tap, or a wobble inside the dead zone, does nothing */
  steer_reset(&s);
  tic(1, 200, 1000, 200, 1000, 0, 1);
  assert(fwd == 0 && across == 0);
  tic(1, 200, 1000, 200 + STEER_DEAD, 1000 - STEER_DEAD, 0, 5);
  assert(fwd == 0 && across == 0);

  /* up is forward, down backward, in proportion, to the limit at the reach */
  steer_reset(&s);
  tic(1, 200, 1000, 200, 1000 - STEER_DEAD - 85, 0, 1);
  assert(fwd == STEER_WALK / 2);
  tic(1, 200, 1000, 200, 1000 - STEER_REACH, 0, 1);
  assert(fwd == STEER_WALK);
  tic(1, 200, 1000, 200, 1000 + STEER_REACH, 0, 1);
  assert(fwd == -STEER_WALK);

  /* past the reach the centre follows, so coming back is only as far as the reach */
  steer_reset(&s);
  tic(1, 200, 1000, 200, 700, 0, 1);                    /* 300 up: the centre moves up to 100 below the finger */
  assert(fwd == STEER_WALK);
  tic(1, 200, 1000, 200, 800, 0, 1);                    /* finger back 100: now 100 from the centre, half-ish */
  assert(fwd < STEER_WALK && fwd > 0);

  /* the turn eases in over several tics towards its target and out again, never past it */
  steer_reset(&s);
  int last = 0;
  for (int i = 0; i < 30; i++) {
    tic(1, 200, 1000, 200 + STEER_REACH, 1000, 0, 1);
    assert(across >= last && across <= STEER_TURN);
    last = across;
  }
  assert(last == STEER_TURN);
  tic(1, 200, 1000, 200 + STEER_REACH, 1000, 0, 1);
  tic(0, 0, 0, 0, 0, 0, 1);                              /* lifted: forward stops at once, the turn dies away */
  assert(fwd == 0 && across > 0 && across < STEER_TURN);
  for (int i = 0; i < 40; i++) tic(0, 0, 0, 0, 0, 0, 1);
  assert(across == 0);

  /* the sign: left of the centre turns left */
  steer_reset(&s);
  for (int i = 0; i < 30; i++) tic(1, 500, 1000, 500 - STEER_REACH, 1000, 0, 1);
  assert(across == -STEER_TURN);

  /* the ease follows the clock: three tics in one call go as far as three calls */
  Steer a, b;
  steer_reset(&a); steer_reset(&b);
  int fa, ca, fb, cb;
  steer_move(&a, 3, 1, 0, 0, STEER_REACH, 0, 0, &fa, &ca);
  for (int i = 0; i < 3; i++) steer_move(&b, 1, 1, 0, 0, STEER_REACH, 0, 0, &fb, &cb);
  assert(abs(ca - cb) <= 1);
  steer_move(&a, 0, 1, 0, 0, STEER_REACH, 0, 0, &fa, &ca);   /* no time passed: no change */
  assert(abs(ca - cb) <= 1);

  /* STRAFE: the same drag is a sidestep within Doom's limit; switching starts the ease afresh */
  steer_reset(&s);
  for (int i = 0; i < 30; i++) tic(1, 200, 1000, 200 + STEER_REACH, 1000, 0, 1);
  assert(across == STEER_TURN);
  tic(1, 200, 1000, 200 + STEER_REACH, 1000, 1, 1);
  assert(across > 0 && across < STEER_SIDE);
  for (int i = 0; i < 30; i++) tic(1, 200, 1000, 200 + STEER_REACH, 1000, 1, 1);
  assert(across == STEER_SIDE && across * 2 <= 50);

  /* menus: a step for every STEP px of lean, the centre moving on with it */
  steer_reset(&s);
  assert(steer_step(&s, 1, 200, 1000, 200, 1000 - STEER_STEP + 1) == STEP_NONE);
  assert(steer_step(&s, 1, 200, 1000, 200, 1000 - STEER_STEP) == STEP_UP);
  assert(steer_step(&s, 1, 200, 1000, 200, 1000 - STEER_STEP) == STEP_NONE);
  assert(steer_step(&s, 1, 200, 1000, 200, 1000 - 2 * STEER_STEP) == STEP_UP);
  /* the centre is now two steps up: (200, 860) */
  assert(steer_step(&s, 1, 200, 1000, 200 + STEER_STEP, 860) == STEP_RIGHT);
  assert(steer_step(&s, 1, 200, 1000, 200 + STEER_STEP, 860 + STEER_STEP) == STEP_DOWN);
  assert(steer_step(&s, 0, 0, 0, 0, 0) == STEP_NONE);
  assert(steer_step(&s, 1, 700, 900, 700 - STEER_STEP, 900) == STEP_LEFT);   /* a new finger: a new centre */

  puts("steer ok");
  return 0;
}
