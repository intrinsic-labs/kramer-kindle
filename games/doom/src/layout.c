/* Doom's pad: menu keys, weapons, STRAFE, the drag area, FIRE and OPEN. */
#include "layout.h"
#include "doomkeys.h"

#define TOP(i, label, key) {6 + (i) * 178, 700, 170, 90, label, {key, 0}}

const Button PAD[] = {
  TOP(0, "ESC", KEY_ESCAPE), TOP(1, "ENTER", KEY_ENTER), TOP(2, "YES", 'y'), TOP(3, "MAP", KEY_TAB),
  TOP(4, "STRAFE", PAD_STRAFE), TOP(5, "QUIT", PAD_QUIT),
  {6, 805, 144, 90, "1", {'1', 0}}, {158, 805, 144, 90, "2", {'2', 0}}, {310, 805, 144, 90, "3", {'3', 0}},
  {462, 805, 144, 90, "4", {'4', 0}}, {614, 805, 144, 90, "5", {'5', 0}}, {766, 805, 144, 90, "6", {'6', 0}},
  {918, 805, 144, 90, "7", {'7', 0}},
  {DRAG_AREA_X, DRAG_AREA_Y, DRAG_AREA_W, DRAG_AREA_H, "DRAG OR HOLD", {0, 0}},      /* no keys: drawn here, read as a drag (steer.c) or a D-pad (hold.c) */
  {560, 925, 496, 300, "FIRE", {KEY_FIRE, 0}},
  {560, 1253, 496, 156, "OPEN", {KEY_USE, 0}},
};
const int PAD_COUNT = sizeof PAD / sizeof PAD[0];
const int PAD_TOP = 684;

const Button *layout_strafe(void) {
  for (int i = 0; i < PAD_COUNT; i++) if (PAD[i].keys[0] == PAD_STRAFE) return &PAD[i];
  return 0;
}
