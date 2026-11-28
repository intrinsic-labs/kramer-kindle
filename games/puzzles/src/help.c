#include "help.h"
#include "catalogue.h"
#include "geometry.h"
#include "helpdoc.h"
#include "raster.h"
#include "screen.h"
#include "text.h"
#include "ttf.h"
#include "ui.h"
#include <stdio.h>
#include <string.h>

#define MARGIN 48
#define TOP (EINK_STATUS_H + 150)   /* text below the clock and help header */
#define FOOT 28                    /* ... and ends this far above the buttons */
#define TITLE_PX 66
#define RULE_Y (EINK_STATUS_H + 114)

enum { H_NONE = -1, H_PREV, H_NEXT, H_PLAY };

static HelpDoc doc;
static int open_puzzle = -1, page, pressed = H_NONE, have;

void help_start(void) { ttf_open(HELP_FONT); }

static Rect cell(int col) { return ui_cell((Rect){col * COL_W, QUIT_Y, col == 3 ? QUIT_W : COL_W, ROW_H}, GAP); }
Rect help_play_button(void) { return cell(2); }
Rect help_page_button(int next) { return cell(next ? 1 : 0); }
int help_pages(void) { return have ? doc.pages : 0; }

static Pen whole(void) { Canvas *c = screen_canvas(); return (Pen){c, {0, 0, c->w, c->h}}; }

static void rule(Pen *p, int y, int h) {
  Ink black = ink_solid(0);
  raster_rect(p, (Rect){MARGIN, y, SCREEN_W - 2 * MARGIN, h}, &black);
}

static void line(Pen *p, const HelpLine *l) {
  float baseline = (float)(TOP + l->y);
  if (l->kind == LINE_BULLET_FIRST) ttf_draw(p, (float)MARGIN, baseline, (float)l->size, "\xE2\x80\xA2", 3);
  ttf_draw(p, (float)(MARGIN + l->x), baseline, (float)l->size, doc.text + l->start, l->len);
  if (l->kind == LINE_HEADING) rule(p, TOP + l->y + 12, 2);
}

static void buttons(void) {
  Button a = {cell(0), page ? "< PAGE" : "BACK", 0, 0}, b = {cell(1), "PAGE >", 0, page >= (have ? doc.pages : 1) - 1};
  Button go = {cell(2), "PLAY", 0, 0}, quit = {cell(3), "QUIT", 0, 0};
  ui_button(&a); ui_button(&b); ui_button(&go); ui_button(&quit);
}

static void draw(void) {
  Pen p = whole();
  char count[16];
  const char *title = have && doc.title[0] ? doc.title : CATALOGUE[open_puzzle].g->name;
  ui_clear((Rect){0, 0, SCREEN_W, SCREEN_H});
  p.clip = (Rect){0, EINK_STATUS_H, SCREEN_W, QUIT_Y - EINK_STATUS_H};
  if (ttf_ready()) {
    ttf_draw(&p, (float)MARGIN, EINK_STATUS_H + ttf_ascent(TITLE_PX) + 6, TITLE_PX, title, (int)strlen(title));
    if (have && doc.pages > 1) {
      float w;
      snprintf(count, sizeof count, "%d / %d", page + 1, doc.pages);
      w = ttf_width(34, count, (int)strlen(count));
      ttf_draw(&p, SCREEN_W - MARGIN - w, EINK_STATUS_H + 78, 34, count, (int)strlen(count));
    }
    rule(&p, RULE_Y, 3);
    if (have) {
      Pen body = p;
      body.clip = (Rect){0, TOP - 10, SCREEN_W, QUIT_Y - FOOT - TOP + 10};
      for (int i = 0; i < doc.lines; i++) if (doc.line[i].page == page) line(&body, &doc.line[i]);
    } else {
      const char *none = "The how-to for this puzzle is not installed.";
      ttf_draw(&p, (float)MARGIN, (float)TOP + 60, 40, none, (int)strlen(none));
    }
  } else {
    ui_words((Rect){MARGIN, TOP, SCREEN_W - 2 * MARGIN, 120}, 36, TEXT_LEFT, 0, "NO HOW-TO FONT INSTALLED");
  }
  buttons();
  screen_changed((Rect){0, 0, SCREEN_W, SCREEN_H});
  screen_full();
}

void help_open(int puzzle) {
  char path[128];
  help_close();
  open_puzzle = puzzle;
  page = 0;
  pressed = H_NONE;
  snprintf(path, sizeof path, "%s/%s.txt", HELP_DIR, CATALOGUE[puzzle].file);
  have = ttf_ready() && helpdoc_load(&doc, path, SCREEN_W - 2 * MARGIN, QUIT_Y - FOOT - TOP) == 0;
  draw();
}

void help_close(void) {
  if (have) helpdoc_free(&doc);
  have = 0;
  open_puzzle = -1;
}

static int hit(int x, int y) {
  if (rect_has(cell(0), x, y)) return H_PREV;
  if (rect_has(cell(1), x, y)) return H_NEXT;
  if (rect_has(cell(2), x, y)) return H_PLAY;
  return H_NONE;
}

int help_contact(long now, const Contact *c) {
  int was, pages = have ? doc.pages : 1;
  (void)now;
  if (c->what == CONTACT_DOWN) { pressed = hit(c->x, c->y); return HELP_STAY; }
  if (c->what != CONTACT_UP) return HELP_STAY;
  was = pressed; pressed = H_NONE;
  if (was == H_NONE || hit(c->x, c->y) != was) return HELP_STAY;
  if (was == H_PLAY) return HELP_PLAY;
  if (was == H_PREV && page == 0) return HELP_BACK;
  if (was == H_PREV) page--;
  else if (page < pages - 1) page++;
  else return HELP_STAY;
  draw();
  return HELP_STAY;
}
