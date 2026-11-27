/* Doom's pad: where things are, for layout.c, the drag area and the STRAFE toggle. */
#ifndef LAYOUT_H
#define LAYOUT_H
#include "pad.h"
#define PAD_STRAFE 0xFD      /* not a game key: STRAFE was pressed (the toggle is the game's, see strafe.c) */
/* The drag area: exactly where the old eight-way pad was (three 156 px keys and their gaps). */
#define DRAG_AREA_X 16
#define DRAG_AREA_Y 925
#define DRAG_AREA_W 484
#define DRAG_AREA_H 484
const Button *layout_strafe(void);
#endif
