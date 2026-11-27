/* The pad as a D-pad, and as a drag, told apart; checked on the Mac:
   cc -Wall -Wextra -Isrc -o /tmp/hold-test test_hold.c src/hold.c && /tmp/hold-test */
#include "hold.h"
#include <assert.h>
#include <stdio.h>

static const HoldPad pad = {16, 925, 484, 484};
#define CX (16 + 242)
#define CY (925 + 242)
#define FAR 200            /* well clear of the centre circle */
#define U HOLD_UP
#define D HOLD_DOWN
#define L HOLD_LEFT
#define R HOLD_RIGHT

static Hold h;
static int drag;

/* one look, as drag_tic makes it; (x0, y0) landed, (x, y) is now */
static int look(long now, int down, int x0, int y0, int x, int y) { return hold_step(&h, now, down, x0, y0, x, y, &pad, &drag); }

int main(void) {
  /* the eight sectors, by the landing point's angle from the centre (the screen's y runs down) */
  assert(hold_zone(&pad, CX, CY - FAR) == U);
  assert(hold_zone(&pad, CX, CY + FAR) == D);
  assert(hold_zone(&pad, CX - FAR, CY) == L);
  assert(hold_zone(&pad, CX + FAR, CY) == R);
  assert(hold_zone(&pad, CX - FAR, CY - FAR) == (U | L));
  assert(hold_zone(&pad, CX + FAR, CY - FAR) == (U | R));
  assert(hold_zone(&pad, CX - FAR, CY + FAR) == (D | L));
  assert(hold_zone(&pad, CX + FAR, CY + FAR) == (D | R));
  /* the cuts sit at 22.5 degrees: just inside the up sector is up alone, just outside is up-right */
  assert(hold_zone(&pad, CX + 80, CY - 200) == U);       /* 21.8 degrees off up */
  assert(hold_zone(&pad, CX + 90, CY - 200) == (U | R)); /* 24.2 degrees */
  assert(hold_zone(&pad, CX + 200, CY - 80) == R);
  assert(hold_zone(&pad, CX + 200, CY - 90) == (U | R));
  /* no part of the pad is dead: every corner and edge asks for something */
  assert(hold_zone(&pad, pad.x, pad.y) == (U | L));
  assert(hold_zone(&pad, pad.x + pad.w - 1, pad.y + pad.h - 1) == (D | R));

  /* the centre circle (12% of the short side, 58 px) has no angle: forward */
  assert(hold_zone(&pad, CX, CY) == U);
  assert(hold_zone(&pad, CX - 40, CY + 40) == U);        /* 57 px out, bottom-left, still the circle */
  assert(hold_zone(&pad, CX - 60, CY) == L);             /* just outside it */

  /* a hold: the keys stay down for as long as the finger does, never dragging */
  hold_reset(&h);
  for (long t = 100; t < 200; t += 3) { assert(look(t, 1, CX - FAR, CY, CX - FAR, CY) == L); assert(!drag); }
  assert(look(200, 1, CX - FAR, CY, CX - FAR + STEER_DEAD, CY - STEER_DEAD) == L && !drag);   /* a wobble inside the dead zone */
  assert(look(203, 0, 0, 0, 0, 0) == HOLD_NONE && !drag);                                     /* lifted long after: stops */

  /* a diagonal holds both keys */
  hold_reset(&h);
  assert(look(100, 1, CX - FAR, CY - FAR, CX - FAR, CY - FAR) == (U | L) && !drag);
  assert(look(150, 1, CX - FAR, CY - FAR, CX - FAR, CY - FAR) == (U | L));

  /* a hold that becomes a drag: the keys go at that look, and the drag has the rest of the touch */
  hold_reset(&h);
  assert(look(100, 1, CX, CY - FAR, CX, CY - FAR) == U && !drag);
  assert(look(103, 1, CX, CY - FAR, CX + STEER_DEAD + 1, CY - FAR) == HOLD_NONE && drag);
  assert(look(106, 1, CX, CY - FAR, CX, CY - FAR) == HOLD_NONE && drag);                    /* back in the dead zone: still a drag */
  assert(look(109, 1, CX, CY - FAR, CX, CY - FAR - STEER_DEAD - 1) == HOLD_NONE && drag);   /* the dead zone is per axis */
  assert(look(112, 0, 0, 0, 0, 0) == HOLD_NONE && !drag);
  assert(look(115, 1, CX + FAR, CY, CX + FAR, CY) == R && !drag);                           /* the next finger starts afresh */

  /* a short tap that was seen: lifted at once, it is kept on to HOLD_MIN, through the bursts */
  hold_reset(&h);
  assert(look(100, 1, CX, CY + FAR, CX, CY + FAR) == D);                /* a burst: three ticcmds see the key down */
  assert(look(100, 0, 0, 0, 0, 0) == D);                               /* lifted in the same burst: still on */
  assert(look(102, 0, 0, 0, 0, 0) == D);
  assert(look(100 + HOLD_MIN, 0, 0, 0, 0, 0) == HOLD_NONE);            /* the next burst lets go */

  /* a short tap that went unseen (the game was busy): the tap alone steps the same way */
  hold_reset(&h);
  hold_tap(&h, 200, CX + FAR, CY + FAR, CX + FAR + 3, CY + FAR, &pad);
  assert(look(200, 0, 0, 0, 0, 0) == (D | R));
  assert(look(200 + HOLD_MIN - 1, 0, 0, 0, 0, 0) == (D | R));
  assert(look(200 + HOLD_MIN, 0, 0, 0, 0, 0) == HOLD_NONE);

  /* an unseen flick past the dead zone steps nothing */
  hold_reset(&h);
  hold_tap(&h, 300, CX - FAR, CY, CX - FAR + STEER_DEAD + 1, CY, &pad);
  assert(look(300, 0, 0, 0, 0, 0) == HOLD_NONE);

  /* a new finger straight after a tap takes over from it */
  hold_reset(&h);
  hold_tap(&h, 400, CX - FAR, CY, CX - FAR, CY, &pad);
  assert(look(401, 1, CX + FAR, CY, CX + FAR, CY) == R);

  puts("hold ok");
  return 0;
}
