#include "board.h"
#include "palette.h"
#include "raster.h"
#include "screen.h"
#include "text.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define S BOARD_SCALE

struct blitter { int w, h, x, y; unsigned char *px; };   /* screen pixels */

static Board *of(drawing *dr) { return GET_HANDLE_AS_TYPE(dr, Board); }
static Pen pen(Board *b) { return (Pen){b->canvas, b->clip}; }
static const Ink *ink(Board *b, int colour) {
  static const Ink black = {0, 0, PAT_NONE, 0};
  return colour >= 0 && colour < b->ninks ? &b->inks[colour] : &black;
}
/* A puzzle pixel's centre, and its square, on the screen. */
static float cx(Board *b, float x) { return b->at.x + (x + 0.5f) * S; }
static float cy(Board *b, float y) { return b->at.y + (y + 0.5f) * S; }
static Rect square(Board *b, int x, int y, int w, int h) { return (Rect){b->at.x + x * S, b->at.y + y * S, w * S, h * S}; }

/* Every shape marks what it may have touched, a little generously: the
   screen then sends only what really changed, and a game that draws
   outside its own draw_update (or a glyph wider than upstream's) still
   reaches the glass. */
static void drawn(Board *b, float x0, float y0, float x1, float y1) {
  int l = (int)floorf(fminf(x0, x1)) - 2, t = (int)floorf(fminf(y0, y1)) - 2;
  int r = (int)ceilf(fmaxf(x0, x1)) + 2, d = (int)ceilf(fmaxf(y0, y1)) + 2;
  screen_changed(rect_and((Rect){l, t, r - l, d - t}, b->clip));
}

void board_place(Board *b, int w, int h) {
  b->at = (Rect){b->area.x + (b->area.w - w * S) / 2, b->area.y + (b->area.h - h * S) / 2, w * S, h * S};
  b->clip = rect_and(b->at, b->area);
}

void board_inks(Board *b, const char *puzzle, const float *rgb, int n) {
  free(b->inks);
  b->inks = malloc(sizeof *b->inks * (size_t)(n > 0 ? n : 1));
  b->ninks = b->inks ? n : 0;
  if (b->inks) palette_map(puzzle, rgb, n, b->inks);
}

void board_close(Board *b) { free(b->inks); b->inks = 0; b->ninks = 0; }

static void b_draw_text(drawing *dr, int x, int y, int fonttype, int fontsize, int align, int colour, const char *text) {
  Board *b = of(dr);
  Pen p = pen(b);
  const Ink *k = ink(b, colour);
  int a = (align & ALIGN_HCENTRE ? TEXT_CENTRE : align & ALIGN_HRIGHT ? TEXT_RIGHT : TEXT_LEFT) |
          (align & ALIGN_VCENTRE ? TEXT_MIDDLE : TEXT_BASELINE) | (k->hollow ? TEXT_HOLLOW : 0);
  (void)fonttype;
  float size = (float)fontsize * S, w = text_width(size, text);
  text_draw(&p, cx(b, x), cy(b, y), size, a, k->grey, text);
  drawn(b, cx(b, x) - w - size, cy(b, y) - size * 1.5f, cx(b, x) + w + size, cy(b, y) + size * 1.5f);
}

static void b_draw_rect(drawing *dr, int x, int y, int w, int h, int colour) {
  Board *b = of(dr);
  Pen p = pen(b);
  raster_rect(&p, square(b, x, y, w, h), ink(b, colour));
  screen_changed(rect_and(square(b, x, y, w, h), b->clip));
}

/* Level and upright lines are exact; others are a band one puzzle pixel wide. */
static void line(Board *b, int x1, int y1, int x2, int y2, unsigned char grey) {
  Pen p = pen(b);
  Ink k = ink_solid(grey);
  if (x1 == x2 || y1 == y2) {
    int x = x1 < x2 ? x1 : x2, y = y1 < y2 ? y1 : y2;
    raster_rect(&p, square(b, x, y, abs(x2 - x1) + 1, abs(y2 - y1) + 1), &k);
  } else raster_stroke(&p, cx(b, x1), cy(b, y1), cx(b, x2), cy(b, y2), S, 1, grey);
  drawn(b, fminf(cx(b, x1), cx(b, x2)) - S, fminf(cy(b, y1), cy(b, y2)) - S, fmaxf(cx(b, x1), cx(b, x2)) + S, fmaxf(cy(b, y1), cy(b, y2)) + S);
}

static void b_draw_line(drawing *dr, int x1, int y1, int x2, int y2, int colour) {
  line(of(dr), x1, y1, x2, y2, ink(of(dr), colour)->grey);
}

static void b_draw_polygon(drawing *dr, const int *coords, int npoints, int fillcolour, int outlinecolour) {
  Board *b = of(dr);
  Pen p = pen(b);
  float *xy = malloc(sizeof *xy * 2 * (size_t)npoints);
  if (!xy) return;
  for (int i = 0; i < npoints; i++) { xy[2 * i] = cx(b, coords[2 * i]); xy[2 * i + 1] = cy(b, coords[2 * i + 1]); }
  if (fillcolour >= 0) raster_polygon(&p, xy, npoints, ink(b, fillcolour));
  float l = xy[0], t = xy[1], r = xy[0], d = xy[1];
  for (int i = 1; i < npoints; i++) {
    l = fminf(l, xy[2 * i]); r = fmaxf(r, xy[2 * i]);
    t = fminf(t, xy[2 * i + 1]); d = fmaxf(d, xy[2 * i + 1]);
  }
  drawn(b, l - S, t - S, r + S, d + S);
  free(xy);
  for (int i = 0; i < npoints; i++) {
    int j = (i + 1) % npoints;
    line(b, coords[2 * i], coords[2 * i + 1], coords[2 * j], coords[2 * j + 1], ink(b, outlinecolour)->grey);
  }
}

/* Upstream's circle reaches from cx - radius + 1 to cx + radius - 1. */
static void b_draw_circle(drawing *dr, int x, int y, int radius, int fillcolour, int outlinecolour) {
  Board *b = of(dr);
  Pen p = pen(b);
  float r = (radius - 0.5f) * S;
  if (r < S / 2.0f) r = S / 2.0f;
  if (fillcolour >= 0) raster_disc(&p, cx(b, x), cy(b, y), r, ink(b, fillcolour));
  raster_ring(&p, cx(b, x), cy(b, y), r, S, ink(b, outlinecolour)->grey);
  drawn(b, cx(b, x) - r, cy(b, y) - r, cx(b, x) + r, cy(b, y) + r);
}

/* Thick lines are given in continuous coordinates: a pixel x covers x to x + 1. */
static void b_draw_thick_line(drawing *dr, float thickness, float x1, float y1, float x2, float y2, int colour) {
  Board *b = of(dr);
  Pen p = pen(b);
  raster_stroke(&p, b->at.x + x1 * S, b->at.y + y1 * S, b->at.x + x2 * S, b->at.y + y2 * S, thickness * S, 0, ink(b, colour)->grey);
  float t = thickness * S;
  drawn(b, b->at.x + fminf(x1, x2) * S - t, b->at.y + fminf(y1, y2) * S - t, b->at.x + fmaxf(x1, x2) * S + t, b->at.y + fmaxf(y1, y2) * S + t);
}

static void b_draw_update(drawing *dr, int x, int y, int w, int h) {
  Board *b = of(dr);
  screen_changed(rect_and(square(b, x, y, w, h), b->at));
}

static void b_clip(drawing *dr, int x, int y, int w, int h) {
  Board *b = of(dr);
  b->clip = rect_and(rect_and(square(b, x, y, w, h), b->at), b->area);
}

static void b_unclip(drawing *dr) { Board *b = of(dr); b->clip = rect_and(b->at, b->area); }

/* The screen is pushed after each mid-end call, not per frame. */
static void b_frame(drawing *dr) { (void)dr; }

static void b_status_bar(drawing *dr, const char *text) {
  Board *b = of(dr);
  snprintf(b->status, sizeof b->status, "%s", text);
  b->status_new = 1;
}

static blitter *b_blitter_new(drawing *dr, int w, int h) {
  blitter *bl = calloc(1, sizeof *bl);
  (void)dr;
  if (!bl) return 0;
  bl->w = w * S; bl->h = h * S;
  if (!(bl->px = malloc((size_t)bl->w * bl->h))) { free(bl); return 0; }
  return bl;
}

static void b_blitter_free(drawing *dr, blitter *bl) { (void)dr; if (bl) { free(bl->px); free(bl); } }

/* Copied between the blitter and the screen, inside the puzzle's own area. */
static void blit(Board *b, blitter *bl, int to_screen) {
  Rect r = rect_and((Rect){bl->x, bl->y, bl->w, bl->h}, b->at);
  for (int y = r.y; y < r.y + r.h; y++) {
    unsigned char *screen = b->canvas->px + (size_t)y * b->canvas->w + r.x;
    unsigned char *mine = bl->px + (size_t)(y - bl->y) * bl->w + (r.x - bl->x);
    if (to_screen) memcpy(screen, mine, (size_t)r.w); else memcpy(mine, screen, (size_t)r.w);
  }
  if (to_screen) screen_changed(r);
}

static void b_blitter_save(drawing *dr, blitter *bl, int x, int y) {
  Board *b = of(dr);
  if (!bl) return;
  bl->x = b->at.x + x * S; bl->y = b->at.y + y * S;
  blit(b, bl, 0);
}

static void b_blitter_load(drawing *dr, blitter *bl, int x, int y) {
  Board *b = of(dr);
  if (!bl) return;
  bl->x = b->at.x + x * S; bl->y = b->at.y + y * S;
  blit(b, bl, 1);
}

const drawing_api BOARD_API = {
  1,
  b_draw_text, b_draw_rect, b_draw_line, b_draw_polygon, b_draw_circle, b_draw_update, b_clip, b_unclip,
  b_frame, b_frame,                    /* start_draw, end_draw */
  b_status_bar, b_blitter_new, b_blitter_free, b_blitter_save, b_blitter_load,
  NULL, NULL, NULL, NULL, NULL, NULL,  /* printing */
  NULL, NULL,                          /* line_width, line_dotted: printing */
  NULL,                                /* text_fallback: ASCII, upstream picks the plain spelling */
  b_draw_thick_line,
};
