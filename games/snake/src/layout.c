/* Snake's pad: the four ways across the bottom, NEW and QUIT beside them. */
#include "pad.h"

const Button PAD[] = {
  {8, 1056, 288, 384, "LEFT", {'l', 0}},
  {304, 1056, 288, 188, "UP", {'u', 0}},
  {304, 1252, 288, 188, "DOWN", {'d', 0}},
  {600, 1056, 288, 384, "RIGHT", {'r', 0}},
  {896, 1056, 168, 188, "NEW", {'n', 0}},
  {896, 1252, 168, 188, "QUIT", {PAD_QUIT, 0}},
};
const int PAD_COUNT = sizeof PAD / sizeof PAD[0];
const int PAD_TOP = 1048;
