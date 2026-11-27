/* Random fingers on every puzzle, for the sanitizers: taps, holds and
   drags anywhere on the page, the buttons and keys, new games, types,
   leaving and coming back. A crash or a sanitizer report is a failure.
   Usage: fuzz [touches a puzzle, default 400] [seed] [puzzle] */
#include "app.h"
#include "catalogue.h"
#include "chooser.h"
#include "chrome.h"
#include "drive.h"
#include "geometry.h"
#include "eink.h"
#include "help.h"
#include "play.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int chooser_page;

static void open_puzzle(int i) {
  Rect r;
  int want = chooser_where(i, &r);
  while (chooser_page < want) { drive_press((Rect){COL_W, QUIT_Y, COL_W, ROW_H}); chooser_page++; }
  while (chooser_page > want) { drive_press((Rect){0, QUIT_Y, COL_W, ROW_H}); chooser_page--; }
  drive_press(r);
  if (app_page() == PAGE_HELP) {                    /* a few taps on the how-to, anywhere, then PLAY */
    for (int k = 0; k < 4; k++) {
      if (rand() % 3) drive_press(help_page_button(1));
      else drive_tap(rand() % SCREEN_W, rand() % BAR_Y);
    }
    if (app_page() == PAGE_HELP) drive_press(help_play_button());
  }
}

static int any(int n) { return rand() % n; }

/* Somewhere on the puzzle most of the time, anywhere else now and then. */
static void somewhere(int *x, int *y) {
  Rect at = play_board();
  if (any(5)) { *x = at.x - 20 + any(at.w + 40); *y = at.y - 20 + any(at.h + 40); }
  else { *x = any(SCREEN_W); *y = any(BAR_Y); }   /* the buttons are pressed on purpose below; QUIT never */
}

static void touch_once(int i) {
  int x, y, x2, y2, what = any(100);
  somewhere(&x, &y);
  if (what < 50) drive_tap(x, y);
  else if (what < 62) drive_hold(x, y);
  else if (what < 80) { somewhere(&x2, &y2); drive_drag(x, y, x2, y2, 1 + any(8)); }
  else if (what < 90) { Rect k = play_button(DO_KEY + any(10)); if (!rect_empty(k)) drive_press(k); }
  else if (what < 93) drive_press(play_button(DO_UNDO));
  else if (what < 95) drive_press(play_button(DO_REDO));
  else if (what < 96) drive_press(play_button(DO_MARK));
  else if (what < 97) drive_press(play_button(DO_RESTART));
  else if (what < 98 && CATALOGUE[i].g->can_solve) drive_press(play_button(DO_SOLVE));
  else if (what < 99) {                          /* the TYPE page: one of the first few rows */
    drive_press(play_button(DO_TYPE));
    drive_tap(SCREEN_W / 2, HEAD_H + ROW_H / 2 + any(3) * ROW_H);
    if (app_page() == PAGE_TYPES) drive_press((Rect){0, QUIT_Y, COL_W, ROW_H});
    if (app_page() == PAGE_TYPES) drive_press((Rect){0, QUIT_Y, COL_W, ROW_H});
  } else { drive_press(play_button(DO_BACK)); open_puzzle(i); }
}

int main(int argc, char **argv) {
  int touches = argc > 1 ? atoi(argv[1]) : 400, only = argc > 3 ? catalogue_find(argv[3]) : -1;
  srand(argc > 2 ? (unsigned)atoi(argv[2]) : 1);
  system("rm -rf saves");
  if (app_open(drive_now) < 0) return 1;
  for (int i = 0; i < CATALOGUE_COUNT; i++) {
    if (only >= 0 && i != only) continue;
    open_puzzle(i);
    for (int t = 0; t < touches; t++) {
      touch_once(i);
      if (app_page() != PAGE_PLAY) { fprintf(stderr, "%s: lost the play page\n", CATALOGUE[i].file); return 1; }
    }
    drive_check(CATALOGUE[i].file);
    drive_press(play_button(DO_BACK));
    printf("%-12s %d touches\n", CATALOGUE[i].file, touches);
    fflush(stdout);
  }
  app_leave();
  return 0;
}
