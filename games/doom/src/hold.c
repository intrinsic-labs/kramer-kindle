#include "hold.h"
#include <stdlib.h>

void hold_reset(Hold *h) { h->active = h->dragging = h->keys = 0; h->since = 0; }

/* Eight sectors, cut at 22.5 degrees either side of each axis (tan 22.5 = 0.4142). Up the screen is forward. */
int hold_zone(const HoldPad *pad, int x0, int y0) {
  int dx = x0 - (pad->x + pad->w / 2), dy = y0 - (pad->y + pad->h / 2);
  int ax = abs(dx), ay = abs(dy), short_side = pad->w < pad->h ? pad->w : pad->h;
  int r = short_side * HOLD_CENTRE_PCT / 100, keys = 0;
  if (dx * dx + dy * dy <= r * r) return HOLD_UP;
  if (ay * 1000 > ax * 414) keys |= dy < 0 ? HOLD_UP : HOLD_DOWN;
  if (ax * 1000 > ay * 414) keys |= dx < 0 ? HOLD_LEFT : HOLD_RIGHT;
  return keys;
}

/* The same test as steer.c's dead zone, on each axis: nothing there means nothing. */
static int past_dead(int x0, int y0, int x, int y) { return abs(x - x0) > STEER_DEAD || abs(y - y0) > STEER_DEAD; }

int hold_step(Hold *h, long now, int down, int x0, int y0, int x, int y, const HoldPad *pad, int *drag) {
  *drag = 0;
  if (!down) {
    h->active = h->dragging = 0;
    if (h->keys && now - h->since >= HOLD_MIN) h->keys = HOLD_NONE;   /* a short touch is held on to the minimum */
    return h->keys;
  }
  if (!h->active) { h->active = 1; h->dragging = 0; h->keys = hold_zone(pad, x0, y0); h->since = now; }
  if (!h->dragging && past_dead(x0, y0, x, y)) { h->dragging = 1; h->keys = HOLD_NONE; }   /* for good, even if the finger comes back */
  *drag = h->dragging;
  return h->keys;
}

void hold_tap(Hold *h, long now, int x0, int y0, int x, int y, const HoldPad *pad) {
  h->active = h->dragging = 0;
  h->keys = past_dead(x0, y0, x, y) ? HOLD_NONE : hold_zone(pad, x0, y0);
  h->since = now;
}
