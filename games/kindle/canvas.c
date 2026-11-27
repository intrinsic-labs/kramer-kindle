#include "canvas.h"
#include <stdlib.h>
#include <string.h>

int canvas_open(Canvas *c, int w, int h) {
  c->w = w; c->h = h;
  if (!(c->px = malloc((size_t)w * h))) return -1;
  memset(c->px, 255, (size_t)w * h);
  return 0;
}

void canvas_close(Canvas *c) { free(c->px); c->px = 0; }

int rect_empty(Rect r) { return r.w <= 0 || r.h <= 0; }

int rect_has(Rect r, int x, int y) { return x >= r.x && y >= r.y && x < r.x + r.w && y < r.y + r.h; }

Rect rect_and(Rect a, Rect b) {
  int x0 = a.x > b.x ? a.x : b.x, y0 = a.y > b.y ? a.y : b.y;
  int x1 = a.x + a.w < b.x + b.w ? a.x + a.w : b.x + b.w, y1 = a.y + a.h < b.y + b.h ? a.y + a.h : b.y + b.h;
  if (x1 <= x0 || y1 <= y0) return (Rect){x0, y0, 0, 0};
  return (Rect){x0, y0, x1 - x0, y1 - y0};
}

Rect rect_or(Rect a, Rect b) {
  if (rect_empty(a)) return b;
  if (rect_empty(b)) return a;
  int x0 = a.x < b.x ? a.x : b.x, y0 = a.y < b.y ? a.y : b.y;
  int x1 = a.x + a.w > b.x + b.w ? a.x + a.w : b.x + b.w, y1 = a.y + a.h > b.y + b.h ? a.y + a.h : b.y + b.h;
  return (Rect){x0, y0, x1 - x0, y1 - y0};
}
