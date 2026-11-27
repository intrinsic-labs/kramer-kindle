#include "presets.h"
#include "geometry.h"
#include "play.h"
#include "screen.h"
#include "text.h"
#include "ui.h"
#include <stdio.h>

#define ROWS 10
#define DEPTH 4                 /* submenus within submenus */
enum { P_BACK = -2, P_PREV = -3, P_NEXT = -4, P_NONE = -1 };

static struct preset_menu *trail[DEPTH];
static int depth, page, pressed = P_NONE;

static struct preset_menu *menu(void) { return trail[depth]; }
static int pages(void) { int n = menu()->n_entries; return n ? (n + ROWS - 1) / ROWS : 1; }
static Rect row_at(int i) { return ui_cell((Rect){0, HEAD_H + i * ROW_H, SCREEN_W, ROW_H}, GAP * 2); }
static Rect bottom(int col) { return ui_cell((Rect){col * COL_W, QUIT_Y, col == 3 ? QUIT_W : COL_W, ROW_H}, GAP); }

const char *presets_title(struct preset_menu *m, int id) {
  for (int i = 0; m && i < m->n_entries; i++) {
    const char *t;
    if (m->entries[i].id == id && m->entries[i].params) return m->entries[i].title;
    if (m->entries[i].submenu && (t = presets_title(m->entries[i].submenu, id))) return t;
  }
  return 0;
}

static int holds(struct preset_menu *m, int id) {
  for (int i = 0; m && i < m->n_entries; i++)
    if (m->entries[i].id == id || (m->entries[i].submenu && holds(m->entries[i].submenu, id))) return 1;
  return 0;
}

static void draw(void) {
  char head[96], label[96];
  int current = midend_which_preset(play_midend());
  ui_clear((Rect){0, 0, SCREEN_W, SCREEN_H});
  snprintf(head, sizeof head, "%s: TYPE", play_game()->name);
  ui_words((Rect){GAP * 2, 0, SCREEN_W - GAP * 4, HEAD_H}, TITLE, TEXT_LEFT, 0, head);
  if (pages() > 1) {
    snprintf(label, sizeof label, "%d/%d", page + 1, pages());
    ui_words((Rect){GAP * 2, 0, SCREEN_W - GAP * 4, HEAD_H}, 40, TEXT_RIGHT, 0, label);
  }
  for (int i = 0; i < ROWS && page * ROWS + i < menu()->n_entries; i++) {
    struct preset_menu_entry *e = &menu()->entries[page * ROWS + i];
    snprintf(label, sizeof label, "%s%s", e->title, e->submenu ? "  >" : "");
    Button b = {row_at(i), label, e->submenu ? holds(e->submenu, current) : e->id == current, 0};
    ui_button(&b);
  }
  Button back = {bottom(0), "BACK", 0, 0}, prev = {bottom(1), "< PAGE", 0, page == 0}, next = {bottom(2), "PAGE >", 0, page >= pages() - 1};
  Button quit = {bottom(3), "QUIT", 0, 0};
  ui_button(&back); ui_button(&prev); ui_button(&next); ui_button(&quit);
  screen_full();
}

void presets_open(void) {
  trail[0] = midend_get_presets(play_midend(), 0);
  depth = 0; page = 0;
  for (int i = 0; i < trail[0]->n_entries; i++)        /* open on the page holding the one in play */
    if (holds(trail[0]->entries[i].submenu, midend_which_preset(play_midend())) || trail[0]->entries[i].id == midend_which_preset(play_midend())) page = i / ROWS;
  draw();
}

static int hit(int x, int y) {
  if (rect_has(bottom(0), x, y)) return P_BACK;
  if (rect_has(bottom(1), x, y)) return page > 0 ? P_PREV : P_NONE;
  if (rect_has(bottom(2), x, y)) return page < pages() - 1 ? P_NEXT : P_NONE;
  for (int i = 0; i < ROWS && page * ROWS + i < menu()->n_entries; i++) if (rect_has(row_at(i), x, y)) return page * ROWS + i;
  return P_NONE;
}

int presets_contact(long now, const Contact *c) {
  int was;
  (void)now;
  if (c->what == CONTACT_DOWN) { pressed = hit(c->x, c->y); return PRESETS_STAY; }
  if (c->what != CONTACT_UP) return PRESETS_STAY;
  was = pressed; pressed = P_NONE;
  if (was == P_NONE || hit(c->x, c->y) != was) return PRESETS_STAY;
  if (was == P_BACK) { if (!depth) return PRESETS_BACK; depth--; page = 0; draw(); return PRESETS_STAY; }
  if (was == P_PREV || was == P_NEXT) { page += was == P_NEXT ? 1 : -1; draw(); return PRESETS_STAY; }
  struct preset_menu_entry *e = &menu()->entries[was];
  if (e->submenu) { if (depth + 1 < DEPTH) { trail[++depth] = e->submenu; page = 0; draw(); } return PRESETS_STAY; }
  play_choose(e->params);
  return PRESETS_CHOSEN;
}
