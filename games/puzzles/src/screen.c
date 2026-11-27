#include "screen.h"
#include "eink.h"
#include <stdlib.h>
#include <string.h>

#define MOST 24                    /* rectangles kept apart; more and they become one */

static Canvas canvas;
static unsigned char *shown;       /* what the glass holds */
static Rect dirty[MOST];
static int ndirty, partials;
static unsigned waiting[MOST + 1];
static int nwaiting;
static ScreenCount count;

int screen_open(void) {
  if (canvas_open(&canvas, SCREEN_W, SCREEN_H) < 0 || !(shown = malloc((size_t)SCREEN_W * SCREEN_H))) return -1;
  memset(shown, 255, (size_t)SCREEN_W * SCREEN_H);
  return 0;
}

Canvas *screen_canvas(void) { return &canvas; }
int screen_partials(void) { return partials; }
ScreenCount screen_count(void) { return count; }

static int touches(Rect a, Rect b) {
  return a.x <= b.x + b.w && b.x <= a.x + a.w && a.y <= b.y + b.h && b.y <= a.y + a.h;
}

/* Overlapping or touching rectangles are one; past MOST, all are one. */
void screen_changed(Rect r) {
  r = rect_and(r, (Rect){0, 0, SCREEN_W, SCREEN_H});
  if (rect_empty(r)) return;
  for (int i = 0; i < ndirty; i++)
    if (touches(dirty[i], r)) { r = rect_or(r, dirty[i]); dirty[i] = dirty[--ndirty]; i = -1; }
  if (ndirty == MOST) { for (int i = 0; i < ndirty; i++) r = rect_or(r, dirty[i]); ndirty = 0; }
  dirty[ndirty++] = r;
}

static void wait_all(void) {
  for (int i = 0; i < nwaiting; i++) eink_wait(waiting[i]);
  nwaiting = 0;
}

/* The part of r that differs from the glass; empty when none does. */
static Rect differs(Rect r) {
  int x0 = r.x + r.w, x1 = r.x - 1, y0 = -1, y1 = -1;
  for (int y = r.y; y < r.y + r.h; y++) {
    const unsigned char *a = canvas.px + (size_t)y * SCREEN_W, *b = shown + (size_t)y * SCREEN_W;
    int l = r.x, h = r.x + r.w - 1;
    while (l <= h && a[l] == b[l]) l++;
    if (l > h) continue;
    while (a[h] == b[h]) h--;
    if (y0 < 0) y0 = y;
    y1 = y;
    if (l < x0) x0 = l;
    if (h > x1) x1 = h;
  }
  if (y0 < 0) return (Rect){0, 0, 0, 0};
  return (Rect){x0, y0, x1 - x0 + 1, y1 - y0 + 1};
}

static int only_black_and_white(Rect r) {
  for (int y = r.y; y < r.y + r.h; y++) {
    const unsigned char *a = canvas.px + (size_t)y * SCREEN_W + r.x, *b = shown + (size_t)y * SCREEN_W + r.x;
    for (int x = 0; x < r.w; x++)
      if ((a[x] != 0 && a[x] != 255) || (b[x] != 0 && b[x] != 255)) return 0;
  }
  return 1;
}

static void put(Rect r) {
  eink_put(r.x, r.y, r.w, r.h, canvas.px + (size_t)r.y * SCREEN_W + r.x, SCREEN_W);
  for (int y = r.y; y < r.y + r.h; y++) memcpy(shown + (size_t)y * SCREEN_W + r.x, canvas.px + (size_t)y * SCREEN_W + r.x, (size_t)r.w);
  count.pixels += (long)r.w * r.h;
}

void screen_push(void) {
  Rect send[MOST];
  int n = 0, bw[MOST];
  for (int i = 0; i < ndirty; i++) {
    Rect r = differs(dirty[i]);
    if (!rect_empty(r)) { bw[n] = only_black_and_white(r); send[n++] = r; }
  }
  ndirty = 0;
  if (!n) return;
  wait_all();                      /* the last refreshes finish before new pixels go under them */
  for (int i = 0; i < n; i++) {
    put(send[i]);
    waiting[nwaiting++] = bw[i] ? eink_fast(send[i].x, send[i].y, send[i].w, send[i].h) : eink_grey(send[i].x, send[i].y, send[i].w, send[i].h);
    if (bw[i]) count.fast++; else count.grey++;
    partials++;
  }
}

void screen_full(void) {
  ndirty = 0;
  wait_all();
  put((Rect){0, 0, SCREEN_W, SCREEN_H});
  eink_full();
  count.full++;
  partials = 0;
}

void screen_clean(Rect r) {
  screen_changed(r);
  screen_push();
  wait_all();
  r = rect_and(r, (Rect){0, 0, SCREEN_W, SCREEN_H});
  if (rect_empty(r)) return;
  waiting[nwaiting++] = eink_clean(r.x, r.y, r.w, r.h);
  count.clean++;
  partials = 0;
}
