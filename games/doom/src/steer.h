/* A finger dragging on the pad becomes Doom's mouse: the point where it
   landed is the centre, like a trackpad. Up and down set how fast to walk
   (full speed at REACH px), left and right how fast to turn, or to strafe
   when STRAFE is on. Nothing within DEAD px of the centre does anything, so
   a plain tap is quiet. Past REACH the centre follows the finger, so it is
   never far to come back. The turn eases towards where the finger is, a
   little each tic, because the picture reaches the glass only about twelve
   times a second and a raw jump would be a lurch. In the menus the same drag
   steps through them: each STEP px is an arrow key.
   No Doom or device code here: kindle.c turns the numbers into events. */
#ifndef STEER_H
#define STEER_H
#define STEER_DEAD 30        /* px around the landing point that mean nothing */
#define STEER_REACH 200      /* px of lean for full speed */
#define STEER_TURN 90        /* mouse units a tic at full lean: 8 angle units each, about 130 degrees a second */
#define STEER_WALK 50        /* forward at full lean: Doom's own limit, a run */
#define STEER_SIDE 25        /* mouse units of strafe at full lean (Doom doubles them to its limit of 50) */
#define STEER_EASE 0.3f      /* how much of the way to the target the turn goes each tic */
#define STEER_STEP 70        /* px of lean for a menu step */

typedef struct { int active, ox, oy, strafing; float across; } Steer;
enum { STEP_NONE, STEP_UP, STEP_DOWN, STEP_LEFT, STEP_RIGHT };

/* One tic of moving. `tics` have passed since the last call (the ease keeps up
   with the clock, not the calls); (x0, y0) is where the finger landed, (x, y)
   where it is; down is 0 when no finger is dragging. forward: -50..50, up
   positive; across: positive to the right, turning, or strafing when `strafe`. */
void steer_move(Steer *s, int tics, int down, int x0, int y0, int x, int y, int strafe, int *forward, int *across);

/* In a menu: STEP_ up, down, left or right once the finger has leaned STEP px
   that way, the centre moving on by a step, else STEP_NONE. Call until it says none. */
int steer_step(Steer *s, int down, int x0, int y0, int x, int y);

void steer_reset(Steer *s);   /* forget the finger: the next one lands afresh */
#endif
