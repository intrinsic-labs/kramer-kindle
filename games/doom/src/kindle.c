/* Doom on a Kindle Paperwhite: doomgeneric's platform half. Picture on the
   e-ink screen (picture.c), keys and the drag pad from the touch panel (layout.c, drag.c, ../kindle), no sound. */
#include "doomgeneric.h"
#include "doomstat.h"
#include "drag.h"
#include "eink.h"
#include "i_system.h"
#include "layout.h"
#include "pace.h"
#include "pad.h"
#include "picture.h"
#include "stop.h"
#include "touch.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

static uint32_t frame_tics = FRAME_TICS;
static uint64_t due;         /* the tic the next picture is due at */

static void leave(void) { stop_alive(); touch_close(); eink_close(); stop_close(); }

/* Every way out (QUIT, the power button, a signal, no touch for a while, a
   screen turned under it) ends as Doom's own Quit Game does, so its settings
   are saved; I_Quit exits itself unless ENDOOM is switched off. The watchdog
   is wound first, so a save that hangs still ends the game. */
static void finish(void) {
  static int ending;
  stop_alive();
  if (!ending++) I_Quit();
  exit(0);
}

void DG_Init(void) {
  const char *every = getenv("DOOM_FRAME_MS");
  if (every && atoi(every) > 0) frame_tics = (uint32_t)(atoi(every) * TIC_HZ + 500) / 1000;
  if (frame_tics < 1) frame_tics = 1;
  stop_open();
  if (touch_open() < 0) { fprintf(stderr, "doom: no touch panel, or another game has it\n"); exit(1); }
  if (eink_open() < 0) { fprintf(stderr, "doom: this screen is not a 1072x1448 8-bit Kindle\n"); exit(1); }
  atexit(leave);                                  /* only now is there a screen to put back */
  eink_watch(0);
  picture_open();
  pad_draw();
  drag_start();
}

/* Nothing moves but the menu: Doom's own test for pausing under it. */
static int standing(void) {
  return paused || (menuactive && !demoplayback && !netgame && gamestate == GS_LEVEL);
}

/* Shows the picture, then sleeps until the next one is due, so Doom runs
   the tics in between at once and draws only what is shown, instead of
   drawing every tic and waiting a millisecond at a time. */
void DG_DrawFrame(void) {
  uint32_t now = DG_GetTicksMs();
  uint64_t tic = (uint64_t)now * TIC_HZ / 1000;
  if (touch_quit() || eink_keep() < 0) finish();
  stop_alive();
  picture_frame(DG_ScreenBuffer, DOOMGENERIC_RESX, DOOMGENERIC_RESY, now);
  int still = standing();
  uint32_t gap = still ? PAUSED_TICS : frame_tics;
  due += gap;
  if (due < tic || due > tic + gap) due = tic;   /* behind, or the clock went round: count from now */
  now = DG_GetTicksMs();
  uint64_t at = (due * 1000 + TIC_HZ - 1) / TIC_HZ;
  if (at > now && still) touch_wait((int)(at - now));
  else if (at > now) DG_SleepMs((uint32_t)(at - now));
}

void DG_SleepMs(uint32_t ms) { usleep(ms * 1000); }

uint32_t DG_GetTicksMs(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return (uint32_t)t.tv_sec * 1000u + (uint32_t)(t.tv_nsec / 1000000);
}

/* Asked every tic: the drag pad's mouse is told then (drag.c). STRAFE is the game's own toggle, not a key. */
int DG_GetKey(int *pressed, unsigned char *key) {
  drag_tic(DG_GetTicksMs());
  if (drag_key(pressed, key)) return 1;
  while (touch_key(pressed, key)) {
    if (*key != PAD_STRAFE) return 1;
    if (*pressed) drag_strafe_toggle();
  }
  return 0;
}
void DG_SetWindowTitle(const char *title) { (void)title; }

int main(int argc, char **argv) {
  doomgeneric_Create(argc, argv);
  for (;;) doomgeneric_Tick();
}
