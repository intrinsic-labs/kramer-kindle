/* The drag pad as Doom hears it. Asked once each time the game looks for
   keys (which it does every tic, so the mouse is told every tic: Doom forgets
   a mouse event the moment it has used it). In play the finger is Doom's mouse;
   in a menu, or any screen that is not the game, it steps with arrow keys. */
#ifndef DRAG_PAD_H
#define DRAG_PAD_H
#include <stdint.h>
void drag_start(void);                              /* the pad's area, STRAFE off */
void drag_tic(uint32_t now_ms);
int drag_key(int *pressed, unsigned char *key);     /* the arrow-key steps drag_tic made */
void drag_strafe_toggle(void);                      /* STRAFE tapped: redraws the button */
#endif
