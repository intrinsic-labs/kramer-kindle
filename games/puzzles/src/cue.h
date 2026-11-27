/* The sign that a finger held still long enough to be a right click: a
   black ring round it, taken away when the finger lifts. Drawn over the
   puzzle with what was under it kept, so the puzzle never sees it: hide
   it before the puzzle draws again. */
#ifndef CUE_H
#define CUE_H
#include "canvas.h"
void cue_show(int x, int y, Rect inside);   /* kept inside that rectangle */
void cue_hide(void);                        /* puts back what was under it; nothing when none is shown */
#endif
