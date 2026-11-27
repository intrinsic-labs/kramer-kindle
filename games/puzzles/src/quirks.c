#include "quirks.h"
#include <string.h>

int quirk_drop_unused_press(const char *puzzle) { return !strcmp(puzzle, "tracks"); }
