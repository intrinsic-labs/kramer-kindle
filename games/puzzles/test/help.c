/* Real help pages at host-selected dimensions, with a simulated clock.
   Check the untouched canvas before adding the overlay to each PNG. */
#include "catalogue.h"
#include "drive.h"
#include "geometry.h"
#include "help.h"
#include "screen.h"
#include "text.h"
#include "ttf.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern unsigned char fake_fb[];

static int capture(const char *dir, const char *name) {
  Canvas *c = screen_canvas();
  int first = SCREEN_H;
  for (int y = 0; y < QUIT_Y && first == SCREEN_H; y++)
    for (int x = 0; x < SCREEN_W; x++)
      if (c->px[(size_t)y * SCREEN_W + x] != WHITE) { first = y; break; }
  drive_check(name);
  /* Draw on the fake glass only: the simulated status overlay must not
     hide a layout failure in the game's own canvas. */
  Canvas glass = {fake_fb, SCREEN_W, SCREEN_H};
  Pen bar = {&glass, {0, 0, SCREEN_W, EINK_STATUS_H}};
  text_draw(&bar, 48, EINK_STATUS_H / 2, 40, TEXT_LEFT | TEXT_MIDDLE, BLACK, "12:34");
  drive_shot(dir, name);
  if (first < EINK_STATUS_H || first == SCREEN_H) {
    fprintf(stderr, "%s: first help ink at %d, status area ends at %d\n", name, first, EINK_STATUS_H);
    return 1;
  }
  /* Leave clear space between the final text row and the button bar. */
  for (int y = QUIT_Y - 24; y < QUIT_Y; y++)
    for (int x = 0; x < SCREEN_W; x++)
      if (c->px[(size_t)y * SCREEN_W + x] != WHITE) {
        fprintf(stderr, "%s: help ink reaches the bottom bar at %d\n", name, y);
        return 1;
      }
  return 0;
}

static void next_page(void) {
  Rect r = help_page_button(1);
  Contact c = {CONTACT_DOWN, r.x + r.w / 2, r.y + r.h / 2};
  help_contact(0, &c);
  c.what = CONTACT_UP;
  help_contact(1, &c);
}

int main(int argc, char **argv) {
  int failed = 0;
  if (argc != 2 || screen_open() < 0) return 1;
  help_start();
  for (int i = 0; i < CATALOGUE_COUNT; i++) {
    help_open(i);
    if (help_pages() < 1) return 1;
    for (int p = 0; p < help_pages(); p++) {
      char name[128];
      if (p) next_page();
      snprintf(name, sizeof name, "%02d-%s-help-%d", i, CATALOGUE[i].file, p + 1);
      failed |= capture(argv[1], name);
    }
    help_close();
  }
  /* Both missing-document and missing-font fallbacks share the inset. */
  if (rename("help", "help-away")) return 1;
  help_open(0);
  failed |= capture(argv[1], "missing-document");
  help_close();
  if (rename("help-away", "help")) return 1;
  ttf_close();
  help_open(0);
  failed |= capture(argv[1], "missing-font");
  help_close();
  printf("help %dx%d: all pages and fallbacks %s\n", SCREEN_W, SCREEN_H, failed ? "FAILED" : "clear of bars");
  return failed;
}
