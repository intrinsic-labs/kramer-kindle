/* Playing one puzzle: upstream's mid-end, its picture (board.c), the page
   round it (chrome.c) and the finger as its mouse (pointer.c). Moves and
   flashes are taken straight to their end, so the glass is only asked to
   show where a move lands. Each puzzle's game is kept (store.c) when the
   page is left and taken up again when it opens. */
#ifndef PLAY_H
#define PLAY_H
#include "canvas.h"
#include "puzzles.h"
#include "touch.h"

enum { PLAY_STAY, PLAY_BACK, PLAY_TYPES };      /* where a touch leads */
#define MAKING_S 600                            /* the watchdog's patience while a puzzle is made */
#define CLEAN_AFTER 40                          /* quick refreshes before the puzzle is cleaned of ghosts */
#define QUIET_MS 1500                           /* ... once fingers have been off this long */

int play_open(int puzzle, long now);            /* its page, the kept game or a new one; 0 when ready */
void play_close(void);                          /* keeps the game */
int play_contact(long now, const Contact *c);   /* a PLAY_ */
void play_tick(long now);                       /* the hold becoming a right click, cleaning */
long play_rest(long now);                       /* ms until play_tick is next due */
void play_redraw(void);                         /* the whole page again, after another page was over it */
void play_choose(game_params *params);          /* a new game of another type (presets.c) */
midend *play_midend(void);
Rect play_board(void);                          /* where the puzzle is drawn */
Rect play_button(int what);                      /* a chrome.h DO_ button, empty when there is none */
const game *play_game(void);
#endif
