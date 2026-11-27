/* Words in the stroke font (font.h) at any size, set against a point the
   way upstream's draw_text means it. All letters are the same width. */
#ifndef TEXT_H
#define TEXT_H
#include "raster.h"
enum {
  TEXT_LEFT = 0, TEXT_CENTRE = 1, TEXT_RIGHT = 2,     /* across */
  TEXT_BASELINE = 0, TEXT_MIDDLE = 4,                 /* up and down: the capitals' middle */
  TEXT_HOLLOW = 8                                     /* outlined letters, white inside */
};
float text_width(float size, const char *words);
float text_cap(float size);                           /* how tall a capital stands */
void text_draw(const Pen *p, float x, float y, float size, int align, unsigned char grey, const char *words);
#endif
