#include "play.h"
#include "board.h"
#include "catalogue.h"
#include "chrome.h"
#include "cue.h"
#include "eink.h"
#include "pointer.h"
#include "presets.h"
#include "quirks.h"
#include "screen.h"
#include "stop.h"
#include "store.h"
#include "text.h"
#include <stdio.h>
#include <string.h>

#define S BOARD_SCALE

static midend *me;
static const Puzzle *puzzle;
static Board board;
static Chrome chrome;
static Pointer pointer;
static key_label *keys;
static int nkeys, pressed = DO_NOTHING, on_board, verdict;
static long last_time, last_touch;

static int down_to(int a, int b) { return a >= 0 ? a / b : -((-a + b - 1) / b); }

/* A press the puzzle did not use takes its drags with it, where the
   puzzle needs that (quirks.h). The lift is still sent: without it the
   mid-end makes one up at the next press. */
static void mouse(void *ctx, int x, int y, int button) {
  static int unused;
  int got;
  (void)ctx;
  cue_hide();
  if (unused && IS_MOUSE_DRAG(button)) return;
  got = midend_process_key(me, down_to(x - board.at.x, S), down_to(y - board.at.y, S), button);
  if (IS_MOUSE_DOWN(button)) unused = got == PKR_UNUSED && quirk_drop_unused_press(puzzle->file);
}

/* Moves land at once and flashes are over before anything is shown. A timed
   puzzle's clock (Mines) is told the real time that passed. */
static void settle(long now) {
  float passed = (float)(now - last_time) / 1000.0f;
  last_time = now;
  midend_stop_anim(me);
  if (board.timer && passed > 0) midend_timer(me, passed);
  for (int i = 0; i < 20 && board.timer && !(puzzle->g->is_timed && midend_status(me) == 0); i++) midend_timer(me, 10.0f);
}

static void words_of(char *out, size_t n) {
  struct preset_menu *menu = midend_get_presets(me, 0);   /* first: it fills the list which_preset reads */
  const char *type = presets_title(menu, midend_which_preset(me));
  size_t name = strlen(puzzle->g->name);
  if (type && !strncmp(type, puzzle->g->name, name) && type[name] == ':') snprintf(out, n, "%s", type);  /* Unequal's own */
  else snprintf(out, n, "%s: %s", puzzle->g->name, type ? type : "custom");
}

/* The buttons and words that follow the game: drawn again only when they change. */
static void follow(void) {
  int status = midend_status(me), undo = !midend_can_undo(me), redo = !midend_can_redo(me);
  if (chrome.bar[DO_UNDO].off != undo) { chrome.bar[DO_UNDO].off = undo; ui_button(&chrome.bar[DO_UNDO]); }
  if (chrome.bar[DO_REDO].off != redo) { chrome.bar[DO_REDO].off = redo; ui_button(&chrome.bar[DO_REDO]); }
  if (board.status_new || status != verdict) {
    snprintf(chrome.status_words, sizeof chrome.status_words, "%s", board.status);
    snprintf(chrome.verdict, sizeof chrome.verdict, "%s", status > 0 ? "SOLVED" : status < 0 ? "LOST" : "");
    board.status_new = 0;
    chrome_status(&chrome);
  }
  if (status != verdict && status != 0) { verdict = status; screen_clean(board.at); }   /* a finished puzzle, clean */
  verdict = status;
}

static void after(long now) {
  settle(now);
  follow();
  screen_push();
}

static void lay_out(void) {
  const char *labels[MOST_KEYS];
  free_keys(keys, nkeys);
  keys = midend_request_keys(me, &nkeys);
  if (nkeys > MOST_KEYS) nkeys = MOST_KEYS;
  for (int i = 0; i < nkeys; i++) labels[i] = keys[i].label;
  chrome_place(&chrome, midend_wants_statusbar(me), labels, nkeys, puzzle->mark);
  chrome.bar[DO_SOLVE].off = !puzzle->g->can_solve;
  chrome.mark.on = pointer.swapped;
  board.area = chrome.area;
}

/* The page from scratch: sized for the puzzle as it now is, then flashed. */
static void draw_page(void) {
  int w = board.area.w / S, h = board.area.h / S;
  ui_clear((Rect){0, 0, SCREEN_W, SCREEN_H});
  midend_size(me, &w, &h, true, 1.0);
  board_place(&board, w, h);
  words_of(chrome.title, sizeof chrome.title);
  chrome.bar[DO_UNDO].off = !midend_can_undo(me);
  chrome.bar[DO_REDO].off = !midend_can_redo(me);
  verdict = midend_status(me);
  snprintf(chrome.verdict, sizeof chrome.verdict, "%s", verdict > 0 ? "SOLVED" : verdict < 0 ? "LOST" : "");
  chrome_draw(&chrome);
  midend_force_redraw(me);
  settle(last_time);
  snprintf(chrome.status_words, sizeof chrome.status_words, "%s", board.status);
  board.status_new = 0;
  chrome_status(&chrome);
  screen_full();
}

/* Making a puzzle can take a while on the Kindle: say so first. */
static void new_game(void) {
  Rect note = {board.area.x + board.area.w / 6, board.area.y + board.area.h / 2 - 90, board.area.w * 2 / 3, 180};
  Button b = {note, "MAKING A PUZZLE...", 0, 0};
  ui_button(&b);
  screen_push();
  stop_busy(MAKING_S);
  midend_new_game(me);
  stop_alive();
}

int play_open(int which, long now) {
  int n;
  puzzle = &CATALOGUE[which];
  memset(&board, 0, sizeof board);
  board.canvas = screen_canvas();
  memset(&pointer, 0, sizeof pointer);
  pointer.mouse = mouse;
  last_time = last_touch = now;
  if (!(me = midend_new(&board, puzzle->g, &BOARD_API, &board))) return -1;
  float *rgb = midend_colours(me, &n);
  board_inks(&board, puzzle->file, rgb, n);
  sfree(rgb);
  lay_out();
  if (store_read(puzzle->file, me) != 0) {
    ui_clear((Rect){0, 0, SCREEN_W, SCREEN_H});
    screen_full();
    new_game();
  }
  lay_out();               /* a kept game may be another size of puzzle, with other keys */
  draw_page();
  return 0;
}

void play_close(void) {
  if (!me) return;
  cue_hide();
  if (store_write(puzzle->file, me) != 0) fprintf(stderr, "puzzles: could not keep %s\n", puzzle->file);
  free_keys(keys, nkeys); keys = 0; nkeys = 0;
  midend_free(me); me = 0;
  board_close(&board);
}

void play_redraw(void) { lay_out(); draw_page(); }

void play_choose(game_params *params) {
  midend_set_params(me, params);
  new_game();
  lay_out();
  draw_page();
}

static int act(long now, int what) {
  switch (what) {
    case DO_BACK: return PLAY_BACK;
    case DO_TYPE: return PLAY_TYPES;
    case DO_NEW: new_game(); lay_out(); draw_page(); return PLAY_STAY;
    case DO_RESTART: midend_restart_game(me); break;
    case DO_UNDO: midend_process_key(me, 0, 0, UI_UNDO); break;
    case DO_REDO: midend_process_key(me, 0, 0, UI_REDO); break;
    case DO_SOLVE: {
      const char *err = midend_solve(me);
      if (err) { snprintf(chrome.status_words, sizeof chrome.status_words, "%s", err); chrome_status(&chrome); }
      break;
    }
    case DO_MARK:
      pointer.swapped = chrome.mark.on = !chrome.mark.on;
      ui_button(&chrome.mark);
      break;
    default:
      if (what >= DO_KEY && what < DO_KEY + nkeys) midend_process_key(me, 0, 0, keys[what - DO_KEY].button);
  }
  after(now);
  return PLAY_STAY;
}

/* On the puzzle, the finger is its mouse; elsewhere a button acts when the
   finger lifts from the one it landed on. */
int play_contact(long now, const Contact *c) {
  last_touch = now;
  if (c->what == CONTACT_DOWN) {
    on_board = rect_has(board.area, c->x, c->y);
    if (on_board) pointer_down(&pointer, now, c->x, c->y);
    else pressed = chrome_hit(&chrome, c->x, c->y);
  } else if (on_board) {
    if (c->what == CONTACT_MOVE) pointer_move(&pointer, now, c->x, c->y);
    else { pointer_up(&pointer, now, c->x, c->y); cue_hide(); on_board = 0; }
    after(now);
  } else if (c->what == CONTACT_UP) {
    int was = pressed;
    pressed = DO_NOTHING;
    if (was != DO_NOTHING && was != DO_QUIT && chrome_hit(&chrome, c->x, c->y) == was) return act(now, was);
  }
  return PLAY_STAY;
}

void play_tick(long now) {
  if (on_board && pointer_tick(&pointer, now)) {
    settle(now);
    follow();
    cue_show(pointer.x0, pointer.y0, board.area);
    screen_push();
    return;
  }
  if (!on_board && screen_partials() >= CLEAN_AFTER && now - last_touch >= QUIET_MS) screen_clean(board.at);
}

long play_rest(long now) {
  long due = on_board ? pointer_due(&pointer, now) : -1;
  if (due >= 0) return due;
  if (!on_board && screen_partials() >= CLEAN_AFTER) return now - last_touch >= QUIET_MS ? 0 : QUIET_MS - (now - last_touch);
  return -1;
}

midend *play_midend(void) { return me; }
Rect play_board(void) { return board.at; }
Rect play_button(int what) {
  if (what >= DO_BACK && what <= DO_QUIT) return chrome.bar[what - DO_BACK].r;
  if (what == DO_MARK && chrome.has_mark) return chrome.mark.r;
  if (what >= DO_KEY && what < DO_KEY + chrome.nkeys) return chrome.key[what - DO_KEY].r;
  return (Rect){0, 0, 0, 0};
}
const game *play_game(void) { return puzzle->g; }
