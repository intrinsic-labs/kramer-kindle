/* A grey picture in memory (one byte a pixel, 0 black to 255 white) and the
   rectangles everything else measures with. The whole screen is one. */
#ifndef CANVAS_H
#define CANVAS_H
typedef struct { unsigned char *px; int w, h; } Canvas;
typedef struct { int x, y, w, h; } Rect;

int canvas_open(Canvas *c, int w, int h);              /* 0 when ready, white */
void canvas_close(Canvas *c);
Rect rect_and(Rect a, Rect b);                          /* the overlap; w or h 0 when none */
Rect rect_or(Rect a, Rect b);                           /* the smallest round both; an empty one is ignored */
int rect_empty(Rect r);
int rect_has(Rect r, int x, int y);
#endif
