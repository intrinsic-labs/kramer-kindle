/* The TYPE page: the puzzle's presets (upstream's preset menu, which may
   hold submenus) as a paged list, the one in play marked. */
#ifndef PRESETS_H
#define PRESETS_H
#include "puzzles.h"
#include "touch.h"
enum { PRESETS_STAY, PRESETS_BACK, PRESETS_CHOSEN };
void presets_open(void);
int presets_contact(long now, const Contact *c);
const char *presets_title(struct preset_menu *menu, int id);   /* the preset's name, 0 when none has that id */
#endif
