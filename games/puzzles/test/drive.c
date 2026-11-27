#include "drive.h"
#include "app.h"
#include "eink.h"
#include "png.h"
#include "screen.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern unsigned char fake_fb[];
long drive_now = 1000000;

static void contact(int what, int x, int y) {
  Contact c = {what, x, y};
  app_contact(drive_now, &c);
  app_tick(drive_now);
}

/* Settles what is due (a hold, a cleaning) the way main.c would. */
static void wait_ms(long ms) {
  long end = drive_now + ms;
  while (drive_now < end) {
    long rest = app_rest(drive_now);
    if (rest < 0 || drive_now + rest > end) { drive_now = end; break; }
    drive_now += rest > 0 ? rest : 1;
    app_tick(drive_now);
  }
  app_tick(drive_now);
}

void drive_tap(int x, int y) { contact(CONTACT_DOWN, x, y); wait_ms(90); contact(CONTACT_UP, x, y); wait_ms(300); }
void drive_hold(int x, int y) { drive_down(x, y); drive_wait(700); drive_up(x, y); }
void drive_down(int x, int y) { contact(CONTACT_DOWN, x, y); }
void drive_wait(long ms) { wait_ms(ms); }
void drive_up(int x, int y) { contact(CONTACT_UP, x, y); wait_ms(300); }
void drive_press(Rect r) { drive_tap(r.x + r.w / 2, r.y + r.h / 2); }

void drive_drag(int x0, int y0, int x1, int y1, int steps) {
  contact(CONTACT_DOWN, x0, y0);
  for (int i = 1; i <= steps; i++) { wait_ms(40); contact(CONTACT_MOVE, x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); }
  wait_ms(40);
  contact(CONTACT_UP, x1, y1);
  wait_ms(300);
}

void drive_check(const char *where) {
  const unsigned char *c = screen_canvas()->px;
  for (int y = 0; y < SCREEN_H; y++)
    if (memcmp(fake_fb + (size_t)y * SCREEN_W, c + (size_t)y * SCREEN_W, SCREEN_W)) {
      fprintf(stderr, "%s: the glass missed a change on row %d\n", where, y);
      exit(1);
    }
}

void drive_shot(const char *dir, const char *name) {
  char path[512];
  snprintf(path, sizeof path, "%s/%s.png", dir, name);
  png_write(path, fake_fb, SCREEN_W, SCREEN_H, SCREEN_W);
}
