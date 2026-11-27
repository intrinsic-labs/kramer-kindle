#include "eink.h"
#include "text.h"
#include <math.h>
#include <fbink.h>
#include <linux/fb.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>

static int fd = -1, moved;
static FBInkConfig base, fast, full, clean, grey;
static FBInkState st;
static struct fb_var_screeninfo opened;   /* the screen's shape when the game began */
static unsigned char *before;             /* what the Kindle was showing */
static unsigned char *fb;
static unsigned char *mine;               /* what the game drew, to put back when the Kindle paints over it */
static size_t stride;

unsigned char *eink_at(int x, int y) { return fb + (size_t)y * stride + x; }
static void (*make)(int y, unsigned char *row);   /* rows the game makes again when asked, instead of a copy */
static int make_top, make_end;

/* A game that redraws much of the screen many times a second (Doom) would
   spend more keeping its copy than drawing: it says how to make those rows
   again instead, and draws them straight to the framebuffer. */
void eink_rows(int top, int end, void (*made)(int y, unsigned char *row)) { make = made; make_top = top; make_end = end; }

unsigned char *eink_mine(int y) {
  static unsigned char row[SCREEN_W];
  if (make && y >= make_top && y < make_end) { make(y, row); return row; }
  return mine + (size_t)y * SCREEN_W;
}

int eink_open(void) {
  size_t len;
  base.is_quiet = true; base.no_viewport = true; base.no_refresh = true;
  if ((fd = fbink_open()) < 0 || fbink_init(fd, &base) < 0) return -1;
  fbink_get_state(&base, &st);
  if (st.bpp != 8 || st.screen_width != SCREEN_W || st.screen_height != SCREEN_H) return -1;
  if (!(fb = fbink_get_fb_pointer(fd, &len)) || ioctl(fd, FBIOGET_VSCREENINFO, &opened) < 0) return -1;
  stride = st.scanline_stride;
  if (len < ((size_t)opened.yoffset + SCREEN_H) * stride) { fprintf(stderr, "framebuffer smaller than the screen\n"); return -1; }
  fb += opened.yoffset * stride + opened.xoffset;
  fast = base; fast.no_refresh = false; fast.wfm_mode = WFM_A2;
  full = base; full.no_refresh = false; full.wfm_mode = WFM_GC16; full.is_flashing = true;
  clean = full; clean.is_flashing = false;
  grey = clean; grey.wfm_mode = WFM_GL16;
  before = malloc((size_t)SCREEN_W * SCREEN_H);
  mine = malloc((size_t)SCREEN_W * SCREEN_H);
  if (!before || !mine) return -1;
  for (int y = 0; y < SCREEN_H; y++) memcpy(before + (size_t)y * SCREEN_W, eink_at(0, y), SCREEN_W);
  memcpy(mine, before, (size_t)SCREEN_W * SCREEN_H);
  return 0;
}

/* Everything drawn goes into `mine` as well, the game's own copy of the
   screen: what the Kindle paints over it is put back from there (keep.c),
   never learnt from the framebuffer, which the home screen may already own. */
static int clip(int *x, int *y, int *w, int *h) {
  if (*x < 0) { *w += *x; *x = 0; }
  if (*y < 0) { *h += *y; *y = 0; }
  if (*x + *w > SCREEN_W) *w = SCREEN_W - *x;
  if (*y + *h > SCREEN_H) *h = SCREEN_H - *y;
  return *w > 0 && *h > 0;
}

void eink_fill(int x, int y, int w, int h, unsigned char shade) {
  if (!clip(&x, &y, &w, &h)) return;
  for (int row = y; row < y + h; row++) {
    memset(mine + (size_t)row * SCREEN_W + x, shade, w);
    memset(eink_at(x, row), shade, w);
  }
}

void eink_put(int x, int y, int w, int h, const unsigned char *from, int from_stride) {
  int x0 = x, y0 = y;
  if (!clip(&x, &y, &w, &h)) return;
  from += (size_t)(y - y0) * from_stride + (x - x0);
  for (int row = 0; row < h; row++, from += from_stride) {
    memcpy(mine + (size_t)(y + row) * SCREEN_W + x, from, w);
    memcpy(eink_at(x, y + row), from, w);
  }
}

void eink_box(int x, int y, int w, int h, int thick) {
  eink_fill(x, y, w, thick, BLACK); eink_fill(x, y + h - thick, w, thick, BLACK);
  eink_fill(x, y, thick, h, BLACK); eink_fill(x + w - thick, y, thick, h, BLACK);
}

/* Words in the stroke font (text.c), drawn into the game's own copy and then
   copied to the framebuffer, which is never read back: whatever else paints
   the screen meanwhile (the launcher closing behind a game) stays out of the
   game's copy, and keep.c puts the words back over it. */
#define WORDS_H 32      /* the band a line of words takes */
#define WORDS_SIZE 34   /* type size: capitals about 28 px, as FBInk's font was */

void eink_words(int x, int y, const char *words) {
  Canvas screen = {mine, SCREEN_W, SCREEN_H};
  int w = eink_words_w(words), h = WORDS_H, px = x, py = y;
  if (!words[0] || !clip(&px, &py, &w, &h)) return;
  Pen pen = {&screen, {px, py, w, h}};
  text_draw(&pen, x, y + WORDS_H / 2.0f, WORDS_SIZE, TEXT_LEFT | TEXT_MIDDLE, BLACK, words);
  for (int row = py; row < py + h; row++) memcpy(eink_at(px, row), mine + (size_t)row * SCREEN_W + px, w);
}

int eink_words_w(const char *words) { return (int)ceilf(text_width(WORDS_SIZE, words)) + 1; }
int eink_words_h(void) { return WORDS_H; }

static unsigned refresh(int x, int y, int w, int h, const FBInkConfig *how) {
  if (moved || fbink_refresh(fd, y, x, w, h, how) < 0) return 0;
  return fbink_get_last_marker();
}

unsigned eink_fast(int x, int y, int w, int h) { return refresh(x, y, w, h, &fast); }
unsigned eink_clean(int x, int y, int w, int h) { return refresh(x, y, w, h, &clean); }
unsigned eink_grey(int x, int y, int w, int h) { return refresh(x, y, w, h, &grey); }

/* Some Kindles' wait can time out (FBInk knows which); there it is skipped,
   and so it is from the first wait that fails, which FBInk would otherwise
   report to the log on every picture. */
void eink_wait(unsigned marker) {
  static int failed;
  if (!marker || failed || st.unreliable_wait_for || moved) return;
  if (fbink_wait_for_complete(fd, marker) < 0) { failed = 1; fprintf(stderr, "waiting for the screen failed; not waiting again\n"); }
}

void eink_full(void) { eink_wait(refresh(0, 0, SCREEN_W, SCREEN_H, &full)); }

/* The Kindle may turn the screen (the launcher's sideways look) under a
   game: drawing on would shear, so the game is told to leave and its
   pictures are no longer put on a screen of another shape. */
int eink_moved(void) {
  struct fb_var_screeninfo v;
  if (moved || fd < 0 || ioctl(fd, FBIOGET_VSCREENINFO, &v) < 0) return moved;
  if (v.xres != opened.xres || v.yres != opened.yres || v.rotate != opened.rotate ||
      v.bits_per_pixel != opened.bits_per_pixel || v.xoffset != opened.xoffset || v.yoffset != opened.yoffset) {
    fprintf(stderr, "screen changed shape (%ux%u turned %u), leaving\n", v.xres, v.yres, v.rotate);
    moved = 1;
  }
  return moved;
}

/* Puts back what was showing, without the black flash: from the library
   that is the launcher's own page, which the Kindle then shows itself over. */
void eink_close(void) {
  if (fd < 0) return;
  if (before && !moved) {
    for (int y = 0; y < SCREEN_H; y++) memcpy(eink_at(0, y), before + (size_t)y * SCREEN_W, SCREEN_W);
    eink_wait(eink_clean(0, 0, SCREEN_W, SCREEN_H));
  }
  free(before); before = 0;
  free(mine); mine = 0;
  fbink_close(fd);
  fd = -1;
}
