/* A finger that goes down on the drag pad and stays within the dead zone is a
   D-pad, anywhere on the pad: the direction from the pad's centre to where it
   landed, in eight sectors of 45 degrees, is up (forward), down (back), left or
   right (turn), or two of them on a diagonal. The small circle at the centre has
   no direction and is forward. Once the finger moves past the dead zone the keys
   are let go and the drag (steer.h) has it for the rest of that touch. A key is
   held at least HOLD_MIN tics, one picture's worth, so a quick tap still steps. No Doom or device code here: drag.c turns it into arrow keys. */
#ifndef HOLD_H
#define HOLD_H
#include "pace.h"
#include "steer.h"
#define HOLD_MIN FRAME_TICS   /* a turn is held at least this many tics of the clock. Doom turns 1.76 degrees a tic at first
                                 (g_game.c: angleturn[2] = 320 of 65536 a turn, for the first SLOWTURNTICS = 6 tics), so
                                 3 tics is about 5 degrees, as the old pad's 70 ms minimum press (touch.c) gave */
#define HOLD_CENTRE_PCT 12    /* radius of the directionless centre, per cent of the pad's short side */
enum { HOLD_NONE = 0, HOLD_UP = 1, HOLD_DOWN = 2, HOLD_LEFT = 4, HOLD_RIGHT = 8 };   /* keys, as a mask */
typedef struct { int x, y, w, h; } HoldPad;                 /* the pad's area, screen pixels */
typedef struct { int active, dragging, keys; long since; } Hold;

/* The keys a landing point asks for (a mask), by its angle from the pad's centre. */
int hold_zone(const HoldPad *pad, int x0, int y0);

/* One look at the finger, `now` in tics of the clock (not Doom's own). down is 0 with no
   finger on the pad. Returns the keys to hold now (a mask of HOLD_UP, _DOWN, _LEFT, _RIGHT); *drag is 1
   while the finger is dragging, 0 when it is holding or lifted. */
int hold_step(Hold *h, long now, int down, int x0, int y0, int x, int y, const HoldPad *pad, int *drag);

/* A finger that landed and lifted before anyone looked: a tap. Steps if it stayed in the dead zone. */
void hold_tap(Hold *h, long now, int x0, int y0, int x, int y, const HoldPad *pad);

void hold_reset(Hold *h);
#endif
