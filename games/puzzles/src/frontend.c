/* What upstream's shared code calls in the front end: randomness, the
   timer (board.c's flag, which play.c answers), the default background
   and a fatal error. */
#include "board.h"
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

void get_random_seed(void **randseed, int *randseedsize) {
  struct timespec *t = snew(struct timespec);
  clock_gettime(CLOCK_REALTIME, t);
  *randseed = t;
  *randseedsize = sizeof *t;
}
void activate_timer(frontend *fe) { fe->timer = 1; }
void deactivate_timer(frontend *fe) { fe->timer = 0; }
void frontend_default_colour(frontend *fe, float *output) { (void)fe; output[0] = output[1] = output[2] = 0.8f; }
void fatal(const char *fmt, ...) {
  va_list ap;
  va_start(ap, fmt);
  fprintf(stderr, "puzzles: ");
  vfprintf(stderr, fmt, ap);
  fputc('\n', stderr);
  va_end(ap);
  exit(1);
}
