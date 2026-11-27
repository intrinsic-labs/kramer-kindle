/* The canvas onto the glass. Drawing marks what it changed; a push sends
   only the pixels that really differ from what the glass shows, each
   changed rectangle its own refresh: the quick black-and-white one where
   it holds only black and white (before and after), else the grey one
   without a flash. A new page is the whole screen, flashing. */
#ifndef SCREEN_PUSH_H
#define SCREEN_PUSH_H
#include "canvas.h"
typedef struct { int fast, grey, clean, full; long pixels; } ScreenCount;   /* refreshes sent, all told */

int screen_open(void);              /* 0 when ready: a white canvas */
Canvas *screen_canvas(void);
void screen_changed(Rect r);        /* drawn here since the last push */
void screen_push(void);
void screen_full(void);             /* the whole canvas, flashing, waited for */
void screen_clean(Rect r);          /* pushed, then cleaned of ghosts: slower, no flash */
int screen_partials(void);          /* fast and grey refreshes since the last clean or full one */
ScreenCount screen_count(void);
#endif
