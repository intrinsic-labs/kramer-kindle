#include "chrome.h"
#include "geometry.h"
#include "text.h"
#include <stdio.h>

#define MARK_W 220

static const char *const BAR[8] = {"BACK", "NEW", "RESTART", "TYPE", "UNDO", "REDO", "SOLVE", "QUIT"};

void chrome_place(Chrome *c, int has_status, const char *const *keys, int nkeys, int has_mark) {
  int rows = (nkeys + KEYS_A_ROW - 1) / KEYS_A_ROW, keys_y, status_y;
  if (nkeys > MOST_KEYS) nkeys = MOST_KEYS;
  c->head = (Rect){0, 0, SCREEN_W, HEAD_H};
  for (int i = 0; i < 8; i++)
    c->bar[i] = (Button){ui_cell((Rect){(i % 4) * COL_W, BAR_Y + (i / 4) * ROW_H, i % 4 == 3 ? SCREEN_W - 3 * COL_W : COL_W, ROW_H}, GAP), BAR[i], 0, 0};
  keys_y = BAR_Y - rows * KEY_H;
  c->keys = (Rect){0, keys_y, SCREEN_W, rows * KEY_H};
  c->nkeys = nkeys;
  for (int i = 0; i < nkeys; i++) {
    int row = i / KEYS_A_ROW, in_row = row == rows - 1 ? nkeys - row * KEYS_A_ROW : KEYS_A_ROW, at = i % KEYS_A_ROW;
    int w = SCREEN_W / in_row;
    c->key[i] = (Button){ui_cell((Rect){at * w, keys_y + row * KEY_H, at == in_row - 1 ? SCREEN_W - at * w : w, KEY_H}, GAP), keys[i], 0, 0};
  }
  status_y = keys_y - STATUS_H;
  c->status = (Rect){GAP * 2, status_y, SCREEN_W - GAP * 4, STATUS_H};
  c->has_status = has_status;
  c->area = (Rect){GAP, HEAD_H + GAP, SCREEN_W - 2 * GAP, status_y - HEAD_H - 2 * GAP};
  c->has_mark = has_mark;
  c->mark = (Button){ui_cell((Rect){SCREEN_W - MARK_W, 0, MARK_W, HEAD_H}, GAP), "MARK", 0, 0};
}

void chrome_head(const Chrome *c) {
  Rect words = {GAP * 2, 0, (c->has_mark ? SCREEN_W - MARK_W : SCREEN_W) - GAP * 4, HEAD_H};
  ui_clear(c->head);
  ui_words(words, TITLE, TEXT_LEFT, 0, c->title);
  if (c->has_mark) ui_button(&c->mark);
}

/* The puzzle's own words on the left, SOLVED or LOST on the right. */
void chrome_status(const Chrome *c) {
  Rect left = c->status;
  ui_clear(c->status);
  if (c->verdict[0]) {
    ui_words(c->status, 40, TEXT_RIGHT, 0, c->verdict);
    left.w -= (int)text_width(40, c->verdict) + GAP * 3;
  }
  if (c->has_status) ui_words(left, 36, TEXT_LEFT, 0, c->status_words);
}

void chrome_draw(const Chrome *c) {
  chrome_head(c);
  chrome_status(c);
  for (int i = 0; i < c->nkeys; i++) ui_button(&c->key[i]);
  for (int i = 0; i < 8; i++) ui_button(&c->bar[i]);
}

int chrome_hit(const Chrome *c, int x, int y) {
  for (int i = 0; i < 8; i++) if (rect_has(c->bar[i].r, x, y)) return DO_BACK + i;
  for (int i = 0; i < c->nkeys; i++) if (rect_has(c->key[i].r, x, y)) return DO_KEY + i;
  if (c->has_mark && rect_has(c->mark.r, x, y)) return DO_MARK;
  return DO_NOTHING;
}
