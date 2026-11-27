#include "steer.h"
#include <math.h>
#include <stdlib.h>

void steer_reset(Steer *s) { s->active = 0; s->across = 0; }

/* The lean along one axis: the centre is pulled along when the finger is past the reach. */
static int lean(int *centre, int at) {
  int off = at - *centre;
  if (off > STEER_REACH) { *centre = at - STEER_REACH; off = STEER_REACH; }
  else if (off < -STEER_REACH) { *centre = at + STEER_REACH; off = -STEER_REACH; }
  return off;
}

/* -1..1: nothing inside the dead zone, then rising to full at the reach. */
static float amount(int off) {
  int a = abs(off);
  float v = a <= STEER_DEAD ? 0 : (float)(a - STEER_DEAD) / (STEER_REACH - STEER_DEAD);
  return off < 0 ? -v : v;
}

void steer_move(Steer *s, int tics, int down, int x0, int y0, int x, int y, int strafe, int *forward, int *across) {
  float fwd = 0, side = 0, target, shaped;
  if (!down) s->active = 0;
  else {
    if (!s->active) { s->active = 1; s->ox = x0; s->oy = y0; }
    side = amount(lean(&s->ox, x));
    fwd = -amount(lean(&s->oy, y));          /* up the screen is forward */
  }
  if (strafe != s->strafing) { s->strafing = strafe; s->across = 0; }   /* turn units are not strafe units */
  shaped = side * (0.4f + 0.6f * fabsf(side));                           /* fine near the centre, quick at the edge */
  target = shaped * (strafe ? STEER_SIDE : STEER_TURN);
  if (tics > 0) s->across += (target - s->across) * (1 - powf(1 - STEER_EASE, (float)tics));
  *forward = (int)lrintf(fwd * STEER_WALK);
  *across = (int)lrintf(s->across);
}

int steer_step(Steer *s, int down, int x0, int y0, int x, int y) {
  int dx, dy;
  if (!down) { s->active = 0; return STEP_NONE; }
  if (!s->active) { s->active = 1; s->ox = x0; s->oy = y0; }
  dx = x - s->ox; dy = y - s->oy;
  if (abs(dy) >= abs(dx) && abs(dy) >= STEER_STEP) { s->oy += dy < 0 ? -STEER_STEP : STEER_STEP; return dy < 0 ? STEP_UP : STEP_DOWN; }
  if (abs(dx) >= STEER_STEP) { s->ox += dx < 0 ? -STEER_STEP : STEER_STEP; return dx < 0 ? STEP_LEFT : STEP_RIGHT; }
  return STEP_NONE;
}
