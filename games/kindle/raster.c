#include "raster.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

#define MOST_EDGES 64           /* crossings on one row of a polygon; puzzles draw far fewer */

/* Pixels x0..x1-1 of row y, clipped, in the ink. */
static void span(const Pen *p, int y, int x0, int x1, const Ink *k) {
  const Rect c = p->clip;
  if (y < c.y || y >= c.y + c.h) return;
  if (x0 < c.x) x0 = c.x;
  if (x1 > c.x + c.w) x1 = c.x + c.w;
  if (x1 <= x0) return;
  unsigned char *row = p->c->px + (size_t)y * p->c->w;
  if (!k->pattern) { memset(row + x0, k->grey, (size_t)(x1 - x0)); return; }
  for (int x = x0; x < x1; x++) row[x] = ink_at(k, x, y);
}

/* The pixels whose centres lie in [a, b). */
static int first_in(float a) { return (int)ceilf(a - 0.5f); }

void raster_rect(const Pen *p, Rect r, const Ink *k) {
  Rect in = rect_and(r, p->clip);
  for (int y = in.y; y < in.y + in.h; y++) span(p, y, in.x, in.x + in.w, k);
}

static int by_x(const void *a, const void *b) {
  float d = *(const float *)a - *(const float *)b;
  return (d > 0) - (d < 0);
}

void raster_polygon(const Pen *p, const float *xy, int n, const Ink *k) {
  float top = 1e9f, bottom = -1e9f, cross[MOST_EDGES];
  if (n < 3) return;
  for (int i = 0; i < n; i++) {
    if (xy[2 * i + 1] < top) top = xy[2 * i + 1];
    if (xy[2 * i + 1] > bottom) bottom = xy[2 * i + 1];
  }
  int y0 = first_in(top), y1 = first_in(bottom);
  if (y0 < p->clip.y) y0 = p->clip.y;
  if (y1 > p->clip.y + p->clip.h) y1 = p->clip.y + p->clip.h;
  for (int y = y0; y < y1; y++) {
    float yc = y + 0.5f;
    int m = 0;
    for (int i = 0; i < n && m < MOST_EDGES; i++) {
      float ax = xy[2 * i], ay = xy[2 * i + 1], bx = xy[2 * ((i + 1) % n)], by = xy[2 * ((i + 1) % n) + 1];
      if ((ay <= yc && yc < by) || (by <= yc && yc < ay)) cross[m++] = ax + (yc - ay) * (bx - ax) / (by - ay);
    }
    qsort(cross, (size_t)m, sizeof *cross, by_x);
    for (int i = 0; i + 1 < m; i += 2) span(p, y, first_in(cross[i]), first_in(cross[i + 1]), k);
  }
}

/* The row's run inside a circle: 0 when the row misses it. */
static int chord(float cx, float cy, float r, int y, int *x0, int *x1) {
  float dy = y + 0.5f - cy;
  if (r <= 0 || fabsf(dy) >= r) return 0;
  float half = sqrtf(r * r - dy * dy);
  *x0 = first_in(cx - half); *x1 = first_in(cx + half);
  return *x1 > *x0;
}

void raster_disc(const Pen *p, float cx, float cy, float r, const Ink *k) {
  int x0, x1;
  for (int y = first_in(cy - r); y < first_in(cy + r) + 1; y++)
    if (chord(cx, cy, r, y, &x0, &x1)) span(p, y, x0, x1, k);
}

void raster_ring(const Pen *p, float cx, float cy, float r, float width, unsigned char grey) {
  Ink k = ink_solid(grey);
  int x0, x1, i0, i1;
  for (int y = first_in(cy - r); y < first_in(cy + r) + 1; y++) {
    if (!chord(cx, cy, r, y, &x0, &x1)) continue;
    if (!chord(cx, cy, r - width, y, &i0, &i1)) { span(p, y, x0, x1, &k); continue; }
    span(p, y, x0, i0, &k); span(p, y, i1, x1, &k);
  }
}

/* A band width wide along the segment, with half-discs on the ends when round. */
void raster_stroke(const Pen *p, float x1, float y1, float x2, float y2, float width, int round, unsigned char grey) {
  Ink k = ink_solid(grey);
  float dx = x2 - x1, dy = y2 - y1, len = sqrtf(dx * dx + dy * dy), h = width / 2;
  if (len < 1e-3f) { raster_disc(p, x1, y1, h, &k); return; }
  float nx = -dy / len * h, ny = dx / len * h;
  float quad[8] = {x1 + nx, y1 + ny, x2 + nx, y2 + ny, x2 - nx, y2 - ny, x1 - nx, y1 - ny};
  raster_polygon(p, quad, 4, &k);
  if (round) { raster_disc(p, x1, y1, h, &k); raster_disc(p, x2, y2, h, &k); }
}
