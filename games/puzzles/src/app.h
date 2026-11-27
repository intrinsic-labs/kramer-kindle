/* The pages and how one leads to another: the chooser, a puzzle's how-to,
   its play page and its TYPE page. Told the time and the finger; draws through
   screen.h. No device code of its own (main.c has that). */
#ifndef APP_H
#define APP_H
#include "touch.h"
enum { PAGE_CHOOSER, PAGE_HELP, PAGE_PLAY, PAGE_TYPES };
int app_open(long now);                          /* the chooser; 0 when ready */
void app_contact(long now, const Contact *c);
void app_tick(long now);
long app_rest(long now);                         /* ms until app_tick is next due, -1 when nothing waits */
void app_leave(void);                            /* keeps a game in play */
int app_page(void);
#endif
