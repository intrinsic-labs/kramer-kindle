#include "cue.h"
#include "raster.h"
#include "screen.h"
#include <string.h>

#define R 64           /* the ring's outer radius */
#define SIDE (2 * R + 2)

static unsigned char under[SIDE * SIDE];
static Rect at;
static int shown;

void cue_show(int x, int y, Rect inside) {
  Canvas *c = screen_canvas();
  cue_hide();
  at = rect_and((Rect){x - R - 1, y - R - 1, SIDE, SIDE}, inside);
  if (rect_empty(at)) return;
  for (int row = 0; row < at.h; row++) memcpy(under + row * SIDE, c->px + (size_t)(at.y + row) * c->w + at.x, (size_t)at.w);
  Pen p = {c, at};
  raster_ring(&p, x, y, R, 12, 0);
  raster_ring(&p, x, y, R - 12, 4, 255);
  raster_ring(&p, x, y, R + 1, 1, 255);
  screen_changed(at);
  shown = 1;
}

void cue_hide(void) {
  Canvas *c = screen_canvas();
  if (!shown) return;
  for (int row = 0; row < at.h; row++) memcpy(c->px + (size_t)(at.y + row) * c->w + at.x, under + row * SIDE, (size_t)at.w);
  screen_changed(at);
  shown = 0;
}
