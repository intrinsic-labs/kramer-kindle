#include "app.h"
#include "chooser.h"
#include "help.h"
#include "play.h"
#include "presets.h"
#include "screen.h"
#include <stdio.h>

static int page = PAGE_CHOOSER, chosen = -1;      /* chosen: the puzzle whose how-to is showing */

int app_open(long now) {
  (void)now;
  if (screen_open() < 0) return -1;
  page = PAGE_CHOOSER;
  help_start();
  chooser_open();
  return 0;
}

void app_contact(long now, const Contact *c) {
  int to;
  switch (page) {
    case PAGE_CHOOSER:
      if ((to = chooser_contact(now, c)) < 0) break;
      chosen = to; page = PAGE_HELP; help_open(to);       /* every open starts with its how-to */
      break;
    case PAGE_HELP:
      to = help_contact(now, c);
      if (to == HELP_BACK) { help_close(); page = PAGE_CHOOSER; chooser_open(); }
      else if (to == HELP_PLAY) {
        help_close();
        if (play_open(chosen, now) == 0) page = PAGE_PLAY;
        else { fprintf(stderr, "puzzles: could not open puzzle %d\n", chosen); page = PAGE_CHOOSER; chooser_open(); }
      }
      break;
    case PAGE_PLAY:
      to = play_contact(now, c);
      if (to == PLAY_BACK) { play_close(); page = PAGE_CHOOSER; chooser_open(); }
      else if (to == PLAY_TYPES) { page = PAGE_TYPES; presets_open(); }
      break;
    case PAGE_TYPES:
      to = presets_contact(now, c);
      if (to == PRESETS_CHOSEN) page = PAGE_PLAY;
      else if (to == PRESETS_BACK) { page = PAGE_PLAY; play_redraw(); }
      break;
  }
}

void app_tick(long now) { if (page == PAGE_PLAY) play_tick(now); }
long app_rest(long now) { return page == PAGE_PLAY ? play_rest(now) : -1; }
void app_leave(void) { if (page == PAGE_PLAY || page == PAGE_TYPES) play_close(); }
int app_page(void) { return page; }
