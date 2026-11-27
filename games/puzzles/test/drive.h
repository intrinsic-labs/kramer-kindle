/* Fingers for the tests: taps, holds and drags fed to the pages as the
   panel would, on a clock the tests move; and the check that the glass
   (the fake framebuffer) always ends up showing the canvas. */
#ifndef DRIVE_H
#define DRIVE_H
#include "canvas.h"
extern long drive_now;
void drive_tap(int x, int y);
void drive_hold(int x, int y);                         /* still for longer than a hold */
void drive_down(int x, int y);                         /* a hold in parts, to look during it */
void drive_wait(long ms);
void drive_up(int x, int y);
void drive_drag(int x0, int y0, int x1, int y1, int steps);
void drive_press(Rect r);                              /* a tap in the middle of r */
void drive_check(const char *where);                   /* exits when the glass missed a change */
void drive_shot(const char *dir, const char *name);
#endif
