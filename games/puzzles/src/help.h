/* A puzzle's how-to-play page, shown each time it is opened from the
   chooser: Simon Tatham's rules for it and how fingers do what the manual
   says with a mouse (help/<puzzle>.txt, made at build time by
   ../help/make.sh), set in Cardo (ttf.h) over one or more pages. One tap on
   PLAY goes on to the puzzle. Nothing is remembered between opens. */
#ifndef HELP_H
#define HELP_H
#include "touch.h"
#include "canvas.h"
#define HELP_DIR "help"
#define HELP_FONT "Cardo-Regular.ttf"
enum { HELP_STAY, HELP_PLAY, HELP_BACK };        /* where a touch leads */

void help_start(void);                           /* once: reads the font (the page copes if it is not there) */
void help_open(int puzzle);                      /* lays out and draws its page */
int help_contact(long now, const Contact *c);    /* a HELP_ */
void help_close(void);
int help_pages(void);                            /* 0 when no text was found */
Rect help_play_button(void);                     /* for the tests */
Rect help_page_button(int next);                 /* ... likewise: the next page's (1) or the previous page's (0) */
#endif
