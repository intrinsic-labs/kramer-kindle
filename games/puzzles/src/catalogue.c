#include "catalogue.h"
#include <string.h>

#define PUZZLE(x, mark) {&x, #x, mark},
const Puzzle CATALOGUE[] = {
#include "puzzle-list.h"
};
#undef PUZZLE
const int CATALOGUE_COUNT = sizeof CATALOGUE / sizeof CATALOGUE[0];

int catalogue_find(const char *file) {
  for (int i = 0; i < CATALOGUE_COUNT; i++) if (!strcmp(CATALOGUE[i].file, file)) return i;
  return -1;
}
