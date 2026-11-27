/* Each puzzle's game in progress, kept in the game's folder between runs
   as upstream's own save format (midend_serialise), one file a puzzle.
   Written whole beside the old file, flushed, then renamed over it. */
#ifndef STORE_H
#define STORE_H
#include "puzzles.h"
#define STORE_DIR "saves"
int store_write(const char *name, midend *me);   /* 0 on success */
int store_read(const char *name, midend *me);    /* 0 when a game was there and loaded */
int store_has(const char *name);
#endif
