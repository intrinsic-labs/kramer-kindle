/* Fingers on the glass turned into key presses, several at once. The
   panel is taken for the game alone, so the Kindle's own screens under it do
   not see the taps; closing the game gives it back. A finger already down
   when the game opens is ignored until it lifts, and QUIT acts on the lift. */
#ifndef TOUCH_H
#define TOUCH_H
int touch_open(void);                               /* 0 when ready */
int touch_key(int *pressed, unsigned char *key);    /* 1 while there is one to hand over */
void touch_wait(int ms);                            /* sleeps until a finger moves, the power button, or the time is up */
void touch_wait_for(int ms, int fd);                /* the same, or until fd can be read (-1: none) */
int touch_fingers(int *x, int *y, int most);        /* where the fingers are now, screen pixels, the last to land first */
int touch_quit(void);                               /* QUIT was tapped, or a way out in stop.h */

/* For a game that follows one finger as a pointer (a mouse without
   buttons): the first finger to land, until it lifts, as it went, in
   order, so a tap made while the game was busy is still a tap. Moves in a
   row are merged into the latest; other fingers are not reported. They
   are kept only from the first call, so games that never ask lose nothing. */
enum { CONTACT_DOWN, CONTACT_MOVE, CONTACT_UP };
typedef struct { int what, x, y; } Contact;          /* screen pixels */
int touch_contact(Contact *c);                      /* 1 while there is one to hand over */
/* For a game with a drag area (a trackpad): the first finger to land inside
   the region, until it lifts, however far it moves; it presses no button. Other
   fingers go on working the buttons, so one may hold FIRE while this one drags,
   and the reverse. A game that sets no region sees no change. */
typedef struct { int x0, y0, x, y; } Drag;           /* where it landed and where it is, screen pixels */
void touch_drag_region(int x, int y, int w, int h);
int touch_drag(Drag *d);                            /* 1 while a drag finger is down */
/* A drag finger that landed and lifted between two touch_drag calls (a quick tap) is never
   seen by it: this says so, once, with where it landed and where it lifted. */
int touch_drag_missed(Drag *d);
int touch_fd(void);                                 /* the panel, for a game that waits on more than it (poll) */
void touch_close(void);
#endif
