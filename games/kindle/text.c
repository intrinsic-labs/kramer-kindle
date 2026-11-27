#include "text.h"
#include "font.h"
#include <string.h>

/* size is the type's whole height; a capital is 0.7 of it, over six steps
   between its seven rows of dots. Strokes are a little under a step wide. */
#define CAP 0.70f
#define WEIGHT 0.95f
#define ADVANCE 6           /* steps from one letter to the next */

static float step(float size) { return size * CAP / 6; }
static float weight(float size) { float w = step(size) * WEIGHT; return w < 2 ? 2 : w; }

float text_cap(float size) { return 6 * step(size) + weight(size); }

float text_width(float size, const char *words) {
  int n = (int)strlen(words);
  return n ? (n * ADVANCE - 2) * step(size) + weight(size) : 0;
}

/* Neighbouring dots are joined; a diagonal only where no square corner
   already turns it, so curves stay round and crossings do not thicken. */
static void letter(const Pen *p, char c, float left, float top, float u, float w, unsigned char grey) {
  for (int r = 0; r < FONT_ROWS; r++)
    for (int i = 0; i < FONT_W; i++) {
      if (!font_dot(c, i, r)) continue;
      float x = left + w / 2 + i * u, y = top + w / 2 + r * u;
      int right = font_dot(c, i + 1, r), down = font_dot(c, i, r + 1), lonely = 1;
      if (right) raster_stroke(p, x, y, x + u, y, w, 1, grey);
      if (down) raster_stroke(p, x, y, x, y + u, w, 1, grey);
      if (font_dot(c, i + 1, r + 1) && !right && !down) raster_stroke(p, x, y, x + u, y + u, w, 1, grey);
      if (font_dot(c, i - 1, r + 1) && !font_dot(c, i - 1, r) && !down) raster_stroke(p, x, y, x - u, y + u, w, 1, grey);
      for (int dy = -1; dy <= 1; dy++)
        for (int dx = -1; dx <= 1; dx++) if ((dx || dy) && font_dot(c, i + dx, r + dy)) lonely = 0;
      if (lonely) raster_stroke(p, x, y, x, y, w * 1.3f, 1, grey);
    }
}

void text_draw(const Pen *p, float x, float y, float size, int align, unsigned char grey, const char *words) {
  float u = step(size), w = weight(size), width = text_width(size, words);
  float left = x - ((align & 3) == TEXT_CENTRE ? width / 2 : (align & 3) == TEXT_RIGHT ? width : 0);
  float top = align & TEXT_MIDDLE ? y - text_cap(size) / 2 : y - text_cap(size);
  for (const char *c = words; *c; c++, left += ADVANCE * u) if (*c != ' ') letter(p, *c, left, top, u, w, grey);
  if (!(align & TEXT_HOLLOW) || w < 5) return;
  left -= (float)strlen(words) * ADVANCE * u;
  float edge = w / 4 < 1.5f ? 1.5f : w / 4;    /* the inner strokes keep to the same dots, narrower */
  for (const char *c = words; *c; c++, left += ADVANCE * u)
    if (*c != ' ') letter(p, *c, left + edge, top + edge, u, w - 2 * edge, 255);
}
