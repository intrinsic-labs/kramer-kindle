#include "stop.h"
#include <fcntl.h>
#include <linux/input.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

#define BUTTONS 4
#define HUNG_S 30
#define IDLE_S 600           /* no finger this long ends the game; GAME_IDLE_S changes it */

static volatile sig_atomic_t asked;
static int button[BUTTONS], buttons;
static long idle_s = IDLE_S, touched;
static const char *why;      /* what ended the game, for the log */

static void ask(int sig) { (void)sig; asked = 1; }

static long now_s(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec;
}

static int has_power_key(int f) {
  unsigned long bits[(KEY_MAX + 8 * sizeof(long)) / (8 * sizeof(long))] = {0};
  if (ioctl(f, EVIOCGBIT(EV_KEY, sizeof bits), bits) < 0) return 0;
  return (bits[KEY_POWER / (8 * sizeof(long))] >> (KEY_POWER % (8 * sizeof(long)))) & 1;
}

/* Which devices say they have a power key goes to the log (run.sh sends it
   to /tmp/klinux-game.log): the Kindle's power service may be the only one
   that hears the button, and then it does not end a game. */
void stop_open(void) {
  char path[32], name[64];
  const char *idle = getenv("GAME_IDLE_S");
  if (idle && atol(idle) > 0) idle_s = atol(idle);
  signal(SIGTERM, ask); signal(SIGINT, ask); signal(SIGHUP, ask);
  alarm(HUNG_S);                       /* not caught: a hung game is ended, which frees the panel */
  touched = now_s();
  for (int i = 0; i < 10 && buttons < BUTTONS; i++) {
    snprintf(path, sizeof path, "/dev/input/event%d", i);
    int f = open(path, O_RDONLY | O_NONBLOCK);
    if (f < 0) continue;
    if (!has_power_key(f)) { close(f); continue; }
    if (ioctl(f, EVIOCGNAME(sizeof name), name) < 0) snprintf(name, sizeof name, "?");
    name[sizeof name - 1] = 0;
    fprintf(stderr, "power key: %s (%s)\n", path, name);
    button[buttons++] = f;
  }
  if (!buttons) fprintf(stderr, "power key: no input device has one\n");
}

int stop_asked(void) {
  struct input_event e;
  for (int i = 0; i < buttons; i++)
    while (read(button[i], &e, sizeof e) == sizeof e)
      if (e.type == EV_KEY && e.code == KEY_POWER && e.value == 1 && !why) why = "the power button";
  if (asked && !why) why = "a signal";
  if (!why && now_s() - touched >= idle_s) why = "no touch for a while";
  return why != 0;
}

int stop_fds(int *fd, int most) {
  int n = 0;
  for (int i = 0; i < buttons && n < most; i++) fd[n++] = button[i];
  return n;
}

void stop_touched(void) { touched = now_s(); }

void stop_alive(void) { alarm(HUNG_S); }

void stop_busy(int s) { alarm(s > HUNG_S ? (unsigned)s : HUNG_S); }

void stop_close(void) {
  for (int i = 0; i < buttons; i++) close(button[i]);
  buttons = 0;
  if (why) fprintf(stderr, "ended by %s\n", why);
}
