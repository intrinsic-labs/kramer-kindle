#include "drag.h"
#include "doomkeys.h"
#include "doomstat.h"
#include "d_event.h"
#include "hold.h"
#include "layout.h"
#include "m_controls.h"
#include "pace.h"
#include "steer.h"
#include "strafe.h"
#include "touch.h"

#define MOST 16        /* a menu call can queue four presses; a release is never dropped for want of room */

static Steer steer;
static Hold hold;
static int steering;    /* the arrow keys held as a D-pad now (HOLD_ mask) */
static const HoldPad pad = {DRAG_AREA_X, DRAG_AREA_Y, DRAG_AREA_W, DRAG_AREA_H};
static int strafe, in_menu = -1, buttons, last_tic = -1;
static struct { unsigned char key, pressed; } queue[MOST];
static int head, tail;

void drag_start(void) {
  touch_drag_region(DRAG_AREA_X, DRAG_AREA_Y, DRAG_AREA_W, DRAG_AREA_H);
  strafe_draw(strafe = 0);
}

void drag_strafe_toggle(void) { strafe_draw(strafe = !strafe); }

static void say(unsigned char key, int pressed) {
  int next = (tail + 1) % MOST;
  if (next == head) return;
  queue[tail].key = key; queue[tail].pressed = pressed; tail = next;
}

int drag_key(int *pressed, unsigned char *key) {
  if (head == tail) return 0;
  *key = queue[head].key; *pressed = queue[head].pressed;
  head = (head + 1) % MOST;
  return 1;
}

static void post(int buttons_held, int across, int forward) {
  event_t e = {ev_mouse, buttons_held, across, forward, 0};
  D_PostEvent(&e);
}

static void press(unsigned char key) { say(key, 1); say(key, 0); }

/* The D-pad is arrow keys held down, as on the old pad, so Doom ramps the turn up as it did. Releases go first. */
static void keys_to(int keys) {
  static const struct { int bit; unsigned char key; } map[] = {{HOLD_UP, KEY_UPARROW}, {HOLD_DOWN, KEY_DOWNARROW}, {HOLD_LEFT, KEY_LEFTARROW}, {HOLD_RIGHT, KEY_RIGHTARROW}};
  for (int i = 0; i < 4; i++) if ((steering & map[i].bit) && !(keys & map[i].bit)) say(map[i].key, 0);
  for (int i = 0; i < 4; i++) if (!(steering & map[i].bit) && (keys & map[i].bit)) say(map[i].key, 1);
  steering = keys;
}

void drag_tic(uint32_t now_ms) {
  Drag d = {0, 0, 0, 0}, quick = {0, 0, 0, 0};
  int tic = (int)((uint64_t)now_ms * TIC_HZ / 1000), tics = last_tic < 0 ? 0 : tic - last_tic, down = touch_drag(&d);
  int menu = menuactive || gamestate != GS_LEVEL, forward = 0, across = 0, dragging = 0, tapped = touch_drag_missed(&quick), turn, held = strafe ? 1 << mousebstrafe : 0;
  last_tic = tic;
  if (menu != in_menu) { in_menu = menu; keys_to(HOLD_NONE); hold_reset(&hold); steer_reset(&steer); if (down) { d.x0 = d.x; d.y0 = d.y; } }   /* a new centre where the finger is */
  if (menu) {
    keys_to(HOLD_NONE);
    for (int k, n = 0; n < 4 && (k = steer_step(&steer, down, d.x0, d.y0, d.x, d.y)); n++)
      press(k == STEP_UP ? KEY_UPARROW : k == STEP_DOWN ? KEY_DOWNARROW : k == STEP_LEFT ? KEY_LEFTARROW : KEY_RIGHTARROW);
    return;
  }
  if (tapped && !down) hold_tap(&hold, tic, quick.x0, quick.y0, quick.x, quick.y, &pad);
  turn = hold_step(&hold, tic, down, d.x0, d.y0, d.x, d.y, &pad, &dragging);
  keys_to(turn);                                  /* the release goes first: before the drag's own mouse */
  steer_move(&steer, tics, dragging, d.x0, d.y0, d.x, d.y, strafe, &forward, &across);
  if (forward || across || held != buttons) post(held, across, forward);   /* quiet when still, but the strafe button is told when it changes */
  buttons = held;
}
