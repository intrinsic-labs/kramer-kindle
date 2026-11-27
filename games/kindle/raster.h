/* Shapes onto a canvas in screen pixels, inside a clip, without blending:
   every pixel is either left alone or set to the ink, which keeps e-ink
   greys exact and black-and-white areas black and white. Shapes are
   sampled at pixel centres, so a pixel (x, y) covers x to x + 1. */
#ifndef RASTER_H
#define RASTER_H
#include "canvas.h"
#include "ink.h"
typedef struct { Canvas *c; Rect clip; } Pen;   /* clip inside the canvas */

void raster_rect(const Pen *p, Rect r, const Ink *k);
void raster_polygon(const Pen *p, const float *xy, int n, const Ink *k);    /* filled, even-odd */
void raster_disc(const Pen *p, float cx, float cy, float r, const Ink *k);
void raster_ring(const Pen *p, float cx, float cy, float r, float width, unsigned char grey);  /* inside r, width thick */
void raster_stroke(const Pen *p, float x1, float y1, float x2, float y2, float width, int round, unsigned char grey);
#endif
