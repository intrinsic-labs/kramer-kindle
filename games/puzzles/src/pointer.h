/* One finger as upstream's mouse: a tap is a left click where it landed;
   moving more than a little drags with the left button; staying still for
   HOLD_MS is the right button instead (and its drag). With `swapped` (the
   MARK toggle) the two buttons change places. Nothing is sent until it is
   clear which it is, so a press always reaches the puzzle whole. */
#ifndef POINTER_H
#define POINTER_H
#define HOLD_MS 500
#define SLOP 28                  /* screen pixels a finger may wander and still be a tap or a hold */

typedef void (*Mouse)(void *ctx, int x, int y, int button);   /* upstream's LEFT_BUTTON, RIGHT_DRAG ... */
typedef struct {
  int state;                     /* POINTER_IDLE ... */
  int x0, y0;                    /* where it landed */
  long t0;
  int swapped;
  Mouse mouse;
  void *ctx;
} Pointer;
enum { POINTER_IDLE, POINTER_WAITING, POINTER_LEFT, POINTER_RIGHT };

void pointer_down(Pointer *p, long now, int x, int y);
void pointer_move(Pointer *p, long now, int x, int y);
void pointer_up(Pointer *p, long now, int x, int y);
int pointer_tick(Pointer *p, long now);       /* 1 when it has just become a hold */
long pointer_due(const Pointer *p, long now); /* ms until a hold would be decided, -1 when none is waiting */
int pointer_button(const Pointer *p);         /* the button held now (LEFT_BUTTON or RIGHT_BUTTON), 0 when none */
#endif
