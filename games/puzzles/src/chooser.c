#include "chooser.h"
#include "catalogue.h"
#include "geometry.h"
#include "screen.h"
#include "store.h"
#include "text.h"
#include "ui.h"
#include <stdio.h>

#define COLS 2
#define ROWS 10
#define PER_PAGE (COLS * ROWS)
enum { C_PREV = -2, C_NEXT = -3, C_NONE = -1 };

static int page, pressed = C_NONE;

static int pages(void) { return (CATALOGUE_COUNT + PER_PAGE - 1) / PER_PAGE; }
static Rect cell(int i) {
  int h = (QUIT_Y - HEAD_H) / ROWS;
  return ui_cell((Rect){(i % COLS) * (SCREEN_W / COLS), HEAD_H + (i / COLS) * h, SCREEN_W / COLS, h}, GAP * 2);
}
static Rect bottom(int col) { return ui_cell((Rect){col * COL_W, QUIT_Y, col == 3 ? QUIT_W : COL_W, ROW_H}, GAP); }

/* A kept game shows as a black corner (a folded page). */
static void draw(void) {
  char label[32];
  ui_clear((Rect){0, 0, SCREEN_W, SCREEN_H});
  ui_words((Rect){GAP * 2, 0, SCREEN_W - GAP * 4, HEAD_H}, TITLE, TEXT_LEFT, 0, "PUZZLES");
  snprintf(label, sizeof label, "%d/%d", page + 1, pages());
  ui_words((Rect){GAP * 2, 0, SCREEN_W - GAP * 4, HEAD_H}, 40, TEXT_RIGHT, 0, label);
  for (int i = 0; i < PER_PAGE && page * PER_PAGE + i < CATALOGUE_COUNT; i++) {
    const Puzzle *p = &CATALOGUE[page * PER_PAGE + i];
    Button b = {cell(i), p->g->name, 0, 0};
    ui_button(&b);
    if (store_has(p->file)) ui_corner(cell(i), 36);
  }
  Button prev = {bottom(0), "< PAGE", 0, page == 0}, next = {bottom(1), "PAGE >", 0, page >= pages() - 1};
  Button quit = {bottom(3), "QUIT", 0, 0};
  ui_button(&prev); ui_button(&next); ui_button(&quit);
  screen_full();
}

void chooser_open(void) { draw(); }

int chooser_where(int puzzle, Rect *r) { *r = cell(puzzle % PER_PAGE); return puzzle / PER_PAGE; }

static int hit(int x, int y) {
  if (rect_has(bottom(0), x, y)) return page > 0 ? C_PREV : C_NONE;
  if (rect_has(bottom(1), x, y)) return page < pages() - 1 ? C_NEXT : C_NONE;
  for (int i = 0; i < PER_PAGE && page * PER_PAGE + i < CATALOGUE_COUNT; i++) if (rect_has(cell(i), x, y)) return page * PER_PAGE + i;
  return C_NONE;
}

int chooser_contact(long now, const Contact *c) {
  int was;
  (void)now;
  if (c->what == CONTACT_DOWN) { pressed = hit(c->x, c->y); return -1; }
  if (c->what != CONTACT_UP) return -1;
  was = pressed; pressed = C_NONE;
  if (was == C_NONE || hit(c->x, c->y) != was) return -1;
  if (was == C_PREV || was == C_NEXT) { page += was == C_NEXT ? 1 : -1; draw(); return -1; }
  return was;
}
