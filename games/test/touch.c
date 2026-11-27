/* Linux input headers, fake clock/poll: exercise the real touch wait path. */
#include <assert.h>
#include <poll.h>
#include <stdio.h>
#include <time.h>

static int slept, polls;
static long clock_ms = 1000;
static int test_clock(clockid_t id, struct timespec *t) {
  (void)id;
  t->tv_sec = clock_ms / 1000;
  t->tv_nsec = clock_ms % 1000 * 1000000;
  return 0;
}
static int test_poll(struct pollfd *p, nfds_t n, int ms) {
  assert(n == 3 && p[0].fd == -1 && p[2].fd == 42);
  assert(p[0].events == POLLIN && p[2].events == POLLIN);
  polls++; slept = ms;
  return 0;
}
#define clock_gettime test_clock
#define poll test_poll
#include "../kindle/touch.c"
#undef poll
#undef clock_gettime

int stop_fds(int *fds, int most) { assert(most >= 1); fds[0] = 42; return 1; }
int stop_asked(void) { return 0; }
void stop_touched(void) {}
const Button *pad_at(int x, int y) { (void)x; (void)y; return 0; }

int main(void) {
  touch_wait(2000);
  assert(slept == 2000);                /* idle keeps the long sleep */
  held['x'] = 1; since['x'] = clock_ms;
  touch_wait(286);
  assert(slept == SHORTEST_MS);
  clock_ms += 30;
  touch_wait(-1);
  assert(slept == 40);
  touch_wait(10);
  assert(slept == 10);                  /* an earlier game deadline wins */
  clock_ms += 40;
  int was = polls;
  touch_wait(2000);
  assert(!held['x'] && head != tail);   /* wait itself settles an overdue release */
  assert(polls == was);                /* queued release is handled immediately */
  head = tail;
  touch_wait(2000);
  assert(slept == 2000);
  puts("touch wait: power fds, idle sleep and short-tap release passed");
  return 0;
}
