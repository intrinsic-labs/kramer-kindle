/* Doom's picture on the top of the e-ink screen: 320x200 stretched to
   1072x670, dithered to black and white, shown with the fast refresh. A
   picture the same as the last one is not sent again (pace.h), and of one
   that changed only the rows that changed are drawn and refreshed. */
#ifndef PICTURE_H
#define PICTURE_H
#include <stdint.h>
#define GAME_H 670
void picture_open(void);
void picture_frame(const uint32_t *rgb, int w, int h, uint32_t now_ms);   /* 0x00RRGGBB */
#endif
