#include "stb_truetype.h"
#include "ttf.h"
#include <stdio.h>
#include <stdlib.h>

#define MOST_GLYPH 256       /* a glyph's bitmap is at most this many pixels either way */

static stbtt_fontinfo font;
static unsigned char *data;

int ttf_open(const char *path) {
  FILE *f = fopen(path, "rb");
  long n;
  if (!f) return -1;
  if (fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) <= 0 || fseek(f, 0, SEEK_SET) != 0) { fclose(f); return -1; }
  free(data);
  data = malloc((size_t)n);
  if (!data || fread(data, 1, (size_t)n, f) != (size_t)n) { fclose(f); free(data); data = 0; return -1; }
  fclose(f);
  if (!stbtt_InitFont(&font, data, stbtt_GetFontOffsetForIndex(data, 0))) { free(data); data = 0; return -1; }
  return 0;
}

void ttf_close(void) { free(data); data = 0; }
int ttf_ready(void) { return data != 0; }

/* The next code point of UTF-8; a byte that is not valid on its own is taken as itself. */
static int next(const char **s, const char *end) {
  const unsigned char *p = (const unsigned char *)*s;
  int c = *p, n = c >= 0xF0 ? 3 : c >= 0xE0 ? 2 : c >= 0xC0 ? 1 : 0;
  if (*s + n >= end) n = 0;
  if (n) {
    c &= 0x3F >> n;
    for (int i = 1; i <= n; i++) c = (c << 6) | (p[i] & 0x3F);
  }
  *s += n + 1;
  return c;
}

static float scale(float px) { return stbtt_ScaleForMappingEmToPixels(&font, px); }

float ttf_ascent(float px) {
  int a, d, g;
  if (!data) return px;
  stbtt_GetFontVMetrics(&font, &a, &d, &g);
  return a * scale(px);
}

float ttf_height(float px) {
  int a, d, g;
  if (!data) return px;
  stbtt_GetFontVMetrics(&font, &a, &d, &g);
  return (a - d) * scale(px);
}

float ttf_width(float px, const char *s, int len) {
  const char *end = s + len;
  float sc = scale(px), w = 0;
  if (!data) return 0;
  while (s < end) {
    int adv, lsb;
    stbtt_GetCodepointHMetrics(&font, next(&s, end), &adv, &lsb);
    w += adv * sc;
  }
  return w;
}

void ttf_draw(const Pen *p, float x, float baseline, float px, const char *s, int len) {
  const char *end = s + len;
  float sc = scale(px);
  static unsigned char bits[MOST_GLYPH * MOST_GLYPH];
  if (!data) return;
  while (s < end) {
    int cp = next(&s, end), adv, lsb, x0, y0, x1, y1;
    float fx = x - (int)x;
    stbtt_GetCodepointHMetrics(&font, cp, &adv, &lsb);
    stbtt_GetCodepointBitmapBoxSubpixel(&font, cp, sc, sc, fx, 0, &x0, &y0, &x1, &y1);
    if (x1 > x0 && y1 > y0 && x1 - x0 <= MOST_GLYPH && y1 - y0 <= MOST_GLYPH) {
      int w = x1 - x0, h = y1 - y0, left = (int)x + x0, top = (int)baseline + y0;
      stbtt_MakeCodepointBitmapSubpixel(&font, bits, w, h, MOST_GLYPH, sc, sc, fx, 0, cp);
      for (int row = 0; row < h; row++) {
        int yy = top + row;
        if (yy < p->clip.y || yy >= p->clip.y + p->clip.h) continue;
        for (int col = 0; col < w; col++) {
          int xx = left + col, a = bits[row * MOST_GLYPH + col];
          unsigned char *d;
          if (!a || xx < p->clip.x || xx >= p->clip.x + p->clip.w) continue;
          d = p->c->px + (size_t)yy * p->c->w + xx;
          *d = (unsigned char)(*d * (255 - a) / 255);
        }
      }
    }
    x += adv * sc;
  }
}
