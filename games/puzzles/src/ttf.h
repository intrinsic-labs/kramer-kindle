/* One TrueType font (Cardo, for the how-to pages) drawn anti-aliased onto a
   canvas, through stb_truetype (public domain, ../stb). Text is UTF-8.
   Black ink on whatever grey is already there: the glyph's coverage darkens it. */
#ifndef TTF_H
#define TTF_H
#include "raster.h"
int ttf_open(const char *path);                                    /* 0 when the font was read */
void ttf_close(void);
int ttf_ready(void);
float ttf_width(float px, const char *utf8, int len);              /* px: the em height in pixels */
float ttf_ascent(float px);                                        /* baseline down from the top of the line box */
float ttf_height(float px);                                        /* ascent + descent: the natural line height */
void ttf_draw(const Pen *p, float x, float baseline, float px, const char *utf8, int len);
#endif
