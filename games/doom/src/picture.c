#include "picture.h"
#include "eink.h"
#include "pace.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

static unsigned char bright[256];
static unsigned char gray[320 * 200], shown[320 * 200];   /* this picture, and the one on the glass */
static int sent, fast_since_clean;
static unsigned marker;                                    /* the last refresh of the picture */
static uint32_t changed;
static short across[SCREEN_W], down[GAME_H];

/* Ordered dither, 8x8. */
static const unsigned char BAYER[8][8] = {
  {0, 32, 8, 40, 2, 34, 10, 42}, {48, 16, 56, 24, 50, 18, 58, 26}, {12, 44, 4, 36, 14, 46, 6, 38},
  {60, 28, 52, 20, 62, 30, 54, 22}, {3, 35, 11, 43, 1, 33, 9, 41}, {51, 19, 59, 27, 49, 17, 57, 25},
  {15, 47, 7, 39, 13, 45, 5, 37}, {63, 31, 55, 23, 61, 29, 53, 21}};

void picture_open(void) {
  const char *g = getenv("DOOM_GAMMA"), *c = getenv("DOOM_CONTRAST");
  double gamma = g ? atof(g) : 0.6, contrast = c ? atof(c) : 1.7;   /* Doom is dark and flat for e-ink */
  for (int i = 0; i < 256; i++) {
    double v = (pow(i / 255.0, gamma) - 0.45) * contrast + 0.45;
    bright[i] = (unsigned char)(255.0 * (v < 0 ? 0 : v > 1 ? 1 : v) + 0.5);
  }
  for (int x = 0; x < SCREEN_W; x++) across[x] = x * 320 / SCREEN_W;
  for (int y = 0; y < GAME_H; y++) down[y] = y * 200 / GAME_H;
  eink_fill(0, 0, SCREEN_W, GAME_H + 14, BLACK);
}

/* A picture left still (paused, the map) is refreshed once more, slowly,
   rubbing out what the fast refreshes left behind on the glass. */
static void still(uint32_t now) {
  if (fast_since_clean < CLEAN_AFTER || now - changed < STILL_MS) return;
  eink_wait(marker);
  marker = eink_clean(0, 0, SCREEN_W, GAME_H);
  fast_since_clean = 0;
}

void picture_frame(const uint32_t *rgb, int w, int h, uint32_t now) {
  if (w != 320 || h != 200) return;
  for (int i = 0; i < 320 * 200; i++) {
    uint32_t p = rgb[i];
    gray[i] = bright[(((p >> 16) & 255) * 77 + ((p >> 8) & 255) * 150 + (p & 255) * 29) >> 8];
  }
  if (sent && !memcmp(gray, shown, sizeof gray)) { still(now); return; }
  memcpy(shown, gray, sizeof gray);
  sent = 1; changed = now;
  if (WAIT_FOR_GLASS) eink_wait(marker);
  for (int y = 0; y < GAME_H; y++) {
    const unsigned char *row = gray + down[y] * 320, *limit = BAYER[y & 7];
    unsigned char *out = eink_at(0, y);
    for (int x = 0; x < SCREEN_W; x++) out[x] = row[across[x]] > limit[x & 7] * 4 + 2 ? 255 : 0;
  }
  marker = eink_fast(0, 0, SCREEN_W, GAME_H);
  fast_since_clean++;
}
