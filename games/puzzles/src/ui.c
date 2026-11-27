#include "ui.h"
#include "geometry.h"
#include "raster.h"
#include "screen.h"
#include "text.h"
#include <stdio.h>
#include <string.h>

#define BORDER 4

static Pen whole(void) { Canvas *c = screen_canvas(); return (Pen){c, {0, 0, c->w, c->h}}; }

Rect ui_cell(Rect r, int gap) { return (Rect){r.x + gap / 2, r.y + gap / 2, r.w - gap, r.h - gap}; }

void ui_clear(Rect r) {
  Pen p = whole();
  Ink white = ink_solid(255);
  raster_rect(&p, r, &white);
  screen_changed(r);
}

/* Words too long for r are set smaller, down to two thirds, then cut short with "...". */
void ui_words(Rect r, float size, int align, unsigned char grey, const char *words) {
  Pen p = whole();
  char cut[256];
  float least = size * 2 / 3;
  float x = (align & 3) == TEXT_CENTRE ? r.x + r.w / 2.0f : (align & 3) == TEXT_RIGHT ? (float)(r.x + r.w) : (float)r.x;
  snprintf(cut, sizeof cut, "%s", words);
  while (size > least && text_width(size, cut) > r.w) size -= 2;
  for (size_t n = strlen(cut); n > 3 && text_width(size, cut) > r.w; n--) memcpy(cut + n - 4, "...", 4);
  p.clip = rect_and(p.clip, r);
  text_draw(&p, x, r.y + r.h / 2.0f, size, (align & ~TEXT_MIDDLE) | TEXT_MIDDLE, grey, cut);
  screen_changed(r);
}

/* A label too long for its button is set smaller until it fits. */
void ui_button(const Button *b) {
  Pen p = whole();
  unsigned char edge = b->off ? 170 : 0, ground = b->on ? 0 : 255, letters = b->on ? 255 : edge;
  Ink in = ink_solid(ground), rim = ink_solid(edge);
  float size = LABEL;
  raster_rect(&p, b->r, &rim);
  raster_rect(&p, (Rect){b->r.x + BORDER, b->r.y + BORDER, b->r.w - 2 * BORDER, b->r.h - 2 * BORDER}, &in);
  while (size > 20 && text_width(size, b->label) > b->r.w - 4 * BORDER) size -= 2;
  p.clip = rect_and(p.clip, b->r);
  text_draw(&p, b->r.x + b->r.w / 2.0f, b->r.y + b->r.h / 2.0f, size, TEXT_CENTRE | TEXT_MIDDLE, letters, b->label);
  screen_changed(b->r);
}

void ui_corner(Rect r, int size) {
  Pen p = whole();
  Ink black = ink_solid(0);
  float xy[] = {(float)(r.x + r.w - size), (float)r.y, (float)(r.x + r.w), (float)r.y, (float)(r.x + r.w), (float)(r.y + size)};
  raster_polygon(&p, xy, 3, &black);
  screen_changed((Rect){r.x + r.w - size, r.y, size, size});
}
