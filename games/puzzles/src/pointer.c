#include "pointer.h"
#include "puzzles.h"
#include <stdlib.h>

static int first(const Pointer *p) { return p->swapped ? RIGHT_BUTTON : LEFT_BUTTON; }
static int second(const Pointer *p) { return p->swapped ? LEFT_BUTTON : RIGHT_BUTTON; }
static int drag_of(int button) { return button == LEFT_BUTTON ? LEFT_DRAG : RIGHT_DRAG; }
static int release_of(int button) { return button == LEFT_BUTTON ? LEFT_RELEASE : RIGHT_RELEASE; }

int pointer_button(const Pointer *p) {
  return p->state == POINTER_LEFT ? first(p) : p->state == POINTER_RIGHT ? second(p) : 0;
}

void pointer_down(Pointer *p, long now, int x, int y) {
  int held = pointer_button(p);
  if (held) p->mouse(p->ctx, p->x0, p->y0, release_of(held));   /* a lift that was never seen */
  p->state = POINTER_WAITING; p->x0 = x; p->y0 = y; p->t0 = now;
}

void pointer_move(Pointer *p, long now, int x, int y) {
  (void)now;
  if (p->state == POINTER_WAITING) {
    if (abs(x - p->x0) <= SLOP && abs(y - p->y0) <= SLOP) return;
    p->state = POINTER_LEFT;
    p->mouse(p->ctx, p->x0, p->y0, first(p));
  }
  if (p->state == POINTER_LEFT || p->state == POINTER_RIGHT) p->mouse(p->ctx, x, y, drag_of(pointer_button(p)));
}

void pointer_up(Pointer *p, long now, int x, int y) {
  (void)now;
  if (p->state == POINTER_WAITING) {
    p->mouse(p->ctx, p->x0, p->y0, first(p));
    p->mouse(p->ctx, p->x0, p->y0, release_of(first(p)));
  } else if (p->state != POINTER_IDLE) {
    p->mouse(p->ctx, x, y, release_of(pointer_button(p)));
  }
  p->state = POINTER_IDLE;
}

int pointer_tick(Pointer *p, long now) {
  if (p->state != POINTER_WAITING || now - p->t0 < HOLD_MS) return 0;
  p->state = POINTER_RIGHT;
  p->mouse(p->ctx, p->x0, p->y0, second(p));
  return 1;
}

long pointer_due(const Pointer *p, long now) {
  if (p->state != POINTER_WAITING) return -1;
  return p->t0 + HOLD_MS - now > 0 ? p->t0 + HOLD_MS - now : 0;
}
