/* The puzzles on offer: upstream's game structures, in the chooser's order. */
#ifndef CATALOGUE_H
#define CATALOGUE_H
#include "puzzles.h"
typedef struct {
  const game *g;
  const char *file;     /* upstream's short name: the save file's name */
  int mark;             /* the right button does something: MARK is offered */
} Puzzle;
extern const Puzzle CATALOGUE[];
extern const int CATALOGUE_COUNT;
int catalogue_find(const char *file);   /* its index, -1 when it is not one of ours */
#endif
