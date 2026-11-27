/* A game's touch pad: buttons below the picture, each holding down one or two
   keys. The game gives the layout (PAD, PAD_COUNT, PAD_TOP); this draws it
   and finds the button under a finger. Screen pixels, upright. */
#ifndef PAD_H
#define PAD_H
#define PAD_QUIT 0xFE       /* not a game key: leaves the game */

typedef struct {
  short x, y, w, h;
  const char *label;
  unsigned char keys[2];
} Button;

extern const Button PAD[];
extern const int PAD_COUNT;
extern const int PAD_TOP;   /* everything from this row down is the pad's */

const Button *pad_at(int x, int y);
void pad_draw(void);        /* the whole screen refreshed with it */
#endif
