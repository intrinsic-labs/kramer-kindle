/* Every puzzle played on the Mac through the real pages onto a fake
   screen: from the chooser, a new game, some taps (and keys where it has a
   keypad, a hold and a drag), then SOLVE; PNGs of each, and of the chooser
   and some TYPE pages. Also checks the game is the same after leaving and
   coming back, and counts what each tap would send to the glass.
   Usage: shots <folder for the PNGs>; run from a scratch folder (saves). */
#include "app.h"
#include "catalogue.h"
#include "chooser.h"
#include "chrome.h"
#include "drive.h"
#include "geometry.h"
#include "help.h"
#include "play.h"
#include "screen.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static const char *dir;
static int chooser_page;
static long taps, pixels, refreshes, most_pixels;
static double busy_s;

static void shot(int i, const char *what) {
  char name[128];
  snprintf(name, sizeof name, "%02d-%s-%s", i, CATALOGUE[i].file, what);
  drive_shot(dir, name);
}

static void open_puzzle(int i) {
  Rect r;
  int want = chooser_where(i, &r);
  while (chooser_page < want) { Rect b = {COL_W, QUIT_Y, COL_W, ROW_H}; drive_press(b); chooser_page++; }
  while (chooser_page > want) { Rect b = {0, QUIT_Y, COL_W, ROW_H}; drive_press(b); chooser_page--; }
  drive_press(r);
  if (app_page() != PAGE_HELP) { fprintf(stderr, "%s did not open on its how-to\n", CATALOGUE[i].file); exit(1); }
}

/* Every page of the how-to, then PLAY. */
static void read_and_play(int i, int shots) {
  char name[32];
  if (help_pages() < 1) { fprintf(stderr, "%s has no how-to text\n", CATALOGUE[i].file); exit(1); }
  for (int p = 0; p < help_pages(); p++) {
    if (p) drive_press(help_page_button(1));
    drive_check(CATALOGUE[i].file);
    snprintf(name, sizeof name, "0-help-%d", p + 1);
    if (shots) shot(i, name);
  }
  drive_press(help_play_button());
  if (app_page() != PAGE_PLAY) { fprintf(stderr, "%s: PLAY did not lead to the puzzle\n", CATALOGUE[i].file); exit(1); }
}

/* One tap, measured: the work done and what it sends. */
static void measured_tap(int x, int y) {
  ScreenCount a = screen_count(), b;
  struct timespec t0, t1;
  clock_gettime(CLOCK_MONOTONIC, &t0);
  drive_tap(x, y);
  clock_gettime(CLOCK_MONOTONIC, &t1);
  busy_s += (double)(t1.tv_sec - t0.tv_sec) + (t1.tv_nsec - t0.tv_nsec) / 1e9;
  b = screen_count();
  taps++; pixels += b.pixels - a.pixels; refreshes += (b.fast + b.grey) - (a.fast + a.grey);
  if (b.pixels - a.pixels > most_pixels) most_pixels = b.pixels - a.pixels;
}

static void play_some(int i) {
  Rect at = play_board(), key = play_button(DO_KEY);
  static const int SPOTS[][2] = {{1, 1}, {3, 1}, {5, 2}, {2, 4}, {4, 5}, {6, 6}};
  for (int s = 0; s < 6; s++) {
    measured_tap(at.x + at.w * SPOTS[s][0] / 8, at.y + at.h * SPOTS[s][1] / 8);
    if (!rect_empty(key)) drive_press(play_button(DO_KEY + s % 3));
    drive_check(CATALOGUE[i].file);
  }
  if (!strcmp(CATALOGUE[i].file, "mines")) {       /* the hold's ring, seen while the finger is still down */
    drive_down(at.x + at.w * 3 / 8, at.y + at.h * 3 / 8);
    drive_wait(700);
    drive_check(CATALOGUE[i].file);
    shot(i, "2-holding");
    /* Cleaning waits for the lift; a still finger must not leave a due-now
       deadline that play_tick cannot serve, spinning the native loop. */
    Canvas *canvas = screen_canvas();
    unsigned char before = canvas->px[0];
    for (int j = 0; j < CLEAN_AFTER; j++) {
      canvas->px[0] ^= 255;
      screen_changed((Rect){0, 0, 1, 1});
      screen_push();
    }
    assert(canvas->px[0] == before && screen_partials() >= CLEAN_AFTER);
    drive_wait(QUIET_MS + 1);
    assert(app_rest(drive_now) == -1);
    drive_up(at.x + at.w * 3 / 8, at.y + at.h * 3 / 8);
  } else drive_hold(at.x + at.w * 3 / 8, at.y + at.h * 3 / 8);
  drive_drag(at.x + at.w / 8, at.y + at.h * 7 / 8, at.x + at.w * 3 / 8, at.y + at.h * 7 / 8, 6);
  drive_check(CATALOGUE[i].file);
}

/* The game as it would be saved: the same before leaving and after coming back. */
typedef struct { char *p; size_t n; } Bytes;
static void put(void *ctx, const void *buf, int len) {
  Bytes *b = ctx;
  b->p = realloc(b->p, b->n + (size_t)len);
  memcpy(b->p + b->n, buf, (size_t)len);
  b->n += (size_t)len;
}
static Bytes saved(void) { Bytes b = {0, 0}; midend_serialise(play_midend(), put, &b); return b; }

int main(int argc, char **argv) {
  int only = argc > 2 ? catalogue_find(argv[2]) : -1;
  dir = argc > 1 ? argv[1] : ".";
  system("rm -rf saves");
  if (app_open(drive_now) < 0) return 1;
  drive_shot(dir, "00-chooser");
  for (int i = 0; i < CATALOGUE_COUNT; i++) {
    if (only >= 0 && i != only) continue;
    open_puzzle(i);
    read_and_play(i, 1);
    drive_check(CATALOGUE[i].file);
    shot(i, "1-new");
    play_some(i);
    shot(i, "2-played");
    if (CATALOGUE[i].g->can_solve) { drive_press(play_button(DO_SOLVE)); drive_check(CATALOGUE[i].file); shot(i, "3-solved"); }
    Bytes before = saved();
    drive_press(play_button(DO_BACK));
    open_puzzle(i);                                    /* it opens on its how-to again */
    read_and_play(i, 0);
    drive_check(CATALOGUE[i].file);
    Bytes after = saved();
    int same = before.n == after.n && !memcmp(before.p, after.p, before.n);
    free(before.p); free(after.p);
    printf("%-12s %s\n", CATALOGUE[i].file, same ? "kept and restored" : "NOT THE SAME AFTER RESTORE");
    if (!strcmp(CATALOGUE[i].file, "solo") || !strcmp(CATALOGUE[i].file, "loopy") || !strcmp(CATALOGUE[i].file, "mines")) {
      drive_press(play_button(DO_TYPE));
      shot(i, "4-types");
      drive_press((Rect){0, QUIT_Y, COL_W, ROW_H});     /* the TYPE page's BACK */
    }
    drive_press(play_button(DO_BACK));
  }
  drive_shot(dir, "99-chooser-in-play");
  ScreenCount c = screen_count();
  printf("taps %ld: %.0f pixels and %.2f refreshes sent a tap (most %ld pixels), %.1f ms of work a tap on this Mac\n",
         taps, (double)pixels / taps, (double)refreshes / taps, most_pixels, busy_s * 1000 / taps);
  printf("refreshes all told: fast %d, grey %d, clean %d, full %d\n", c.fast, c.grey, c.clean, c.full);
  return 0;
}
