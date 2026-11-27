/* The first page: every puzzle by name, a page of them at a time, those
   with a game kept marked. */
#ifndef CHOOSER_H
#define CHOOSER_H
#include "canvas.h"
#include "touch.h"
void chooser_open(void);
int chooser_contact(long now, const Contact *c);   /* the puzzle chosen, -1 while none */
int chooser_where(int puzzle, Rect *r);            /* its page, and where it is on it (for tests) */
#endif
