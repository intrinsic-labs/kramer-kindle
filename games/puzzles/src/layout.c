/* The one button the shared touch code (../kindle/touch.c) watches: QUIT,
   bottom right on every page, which leaves on the finger's lift. The rest
   of each page is read from the pointer finger (touch_contact). */
#include "geometry.h"
#include "pad.h"

const Button PAD[] = {
  {QUIT_X, QUIT_Y, QUIT_W, QUIT_H, "QUIT", {PAD_QUIT, 0}},
};
const int PAD_COUNT = sizeof PAD / sizeof PAD[0];
const int PAD_TOP = QUIT_Y;
