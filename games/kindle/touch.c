#include "touch.h"
#include "eink.h"
#include "pad.h"
#include "stop.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <poll.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

#define FINGERS 16          /* the most slots asked about; the panel says how many it has */
#define SHORTEST_MS 70      /* a tap is held at least this long, so a game tick sees it */
#define WAITING 64
#define BUTTONS_MOST 4      /* power-button devices woken by (stop.c has as many) */

static int fd = -1, slot, slots = FINGERS, quit, max_x = SCREEN_W - 1, max_y = SCREEN_H - 1;
/* stale: down when the game opened (the tap that started it), ignored until lifted.
   on_quit: on QUIT at the last report; lifting it there leaves the game. */
static struct { int down, id, x, y, stale, on_quit, fresh; long landed; } finger[FINGERS];   /* fresh: landed since the last report was read */
static long landings;       /* counts fingers landing, to tell the newest */
static unsigned char held[256];
static long since[256];
static struct { unsigned char key, pressed; } queue[WAITING];
static int head, tail;
#define CONTACTS 64
static Contact contacts[CONTACTS];
static int c_head, c_tail, pointer = -1, pointer_id, pointer_x, pointer_y, following;   /* following: a game takes contacts */

static long now_ms(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000L + t.tv_nsec / 1000000L;
}

static int has_touch(int f) {
  unsigned long bits[(ABS_MAX + 8 * sizeof(long)) / (8 * sizeof(long))] = {0};
  if (ioctl(f, EVIOCGBIT(EV_ABS, sizeof bits), bits) < 0) return 0;
  return (bits[ABS_MT_POSITION_X / (8 * sizeof(long))] >> (ABS_MT_POSITION_X % (8 * sizeof(long)))) & 1;
}

static void lands(int i, int id) {   /* a slot's tracking id: -1 when no finger is in it */
  if (id != finger[i].id) { finger[i].stale = 0; finger[i].landed = ++landings; finger[i].fresh = id >= 0; }
  finger[i].id = id;
  finger[i].down = id >= 0;
}

/* The panel only reports a position that changed, so a finger landing where
   the last one lifted says nothing new: start from what the panel remembers. */
static void where(unsigned code) {
  struct { unsigned code; int value[FINGERS]; } ask;
  ask.code = code;
  for (int i = 0; i < FINGERS; i++) ask.value[i] = -1;   /* slots the panel does not have stay empty */
  if (ioctl(fd, EVIOCGMTSLOTS(sizeof ask), &ask) < 0) return;
  for (int i = 0; i < slots; i++) {
    if (code == ABS_MT_POSITION_X) finger[i].x = ask.value[i];
    else if (code == ABS_MT_POSITION_Y) finger[i].y = ask.value[i];
    else lands(i, ask.value[i]);
  }
}

/* The whole of what the panel holds now: at the start, and after it says it dropped events. */
static void recall(void) {
  struct input_absinfo a;
  where(ABS_MT_POSITION_X); where(ABS_MT_POSITION_Y); where(ABS_MT_TRACKING_ID);
  if (ioctl(fd, EVIOCGABS(ABS_MT_SLOT), &a) == 0) slot = a.value;
}

int touch_open(void) {
  char path[32];
  struct input_absinfo a;
  for (int i = 0; i < 10 && fd < 0; i++) {
    snprintf(path, sizeof path, "/dev/input/event%d", i);
    int f = open(path, O_RDONLY | O_NONBLOCK);
    if (f >= 0 && has_touch(f)) fd = f; else if (f >= 0) close(f);
  }
  if (fd < 0) return -1;
  if (ioctl(fd, EVIOCGABS(ABS_MT_POSITION_X), &a) == 0 && a.maximum > 0) max_x = a.maximum;
  if (ioctl(fd, EVIOCGABS(ABS_MT_POSITION_Y), &a) == 0 && a.maximum > 0) max_y = a.maximum;
  if (ioctl(fd, EVIOCGABS(ABS_MT_SLOT), &a) == 0 && a.maximum >= 0 && a.maximum < FINGERS) slots = a.maximum + 1;
  if (ioctl(fd, EVIOCGRAB, 1) < 0) { close(fd); fd = -1; return -1; }   /* another game has the panel */
  for (int i = 0; i < FINGERS; i++) finger[i].id = -1;
  recall();
  for (int i = 0; i < slots; i++) finger[i].stale = finger[i].down;
  return 0;
}

static void say(unsigned char key, int pressed) {
  int next = (tail + 1) % WAITING;
  if (next == head) return;
  queue[tail].key = key; queue[tail].pressed = pressed; tail = next;
}

static int is_quit(const Button *b) { return b && (b->keys[0] == PAD_QUIT || b->keys[1] == PAD_QUIT); }

/* The drag finger: the first to land inside the region a game sets (touch_drag_region),
   until it lifts. It is not a button: settle leaves it out, wherever it wanders. */
static int region[4], drag_slot = -1, drag_id, drag_x0, drag_y0;
static int drag_seen, missed, missed_x0, missed_y0, missed_x, missed_y;   /* a drag finger that came and went before the game looked */

static int screen_x(int i) { return finger[i].x * (SCREEN_W - 1) / max_x; }
static int screen_y(int i) { return finger[i].y * (SCREEN_H - 1) / max_y; }

static void drag_update(void) {
  if (drag_slot >= 0 && !(finger[drag_slot].down && finger[drag_slot].id == drag_id)) {
    if (!drag_seen) { missed = 1; missed_x0 = drag_x0; missed_y0 = drag_y0; missed_x = screen_x(drag_slot); missed_y = screen_y(drag_slot); }
    drag_slot = -1;
  }
  for (int i = 0; i < slots; i++) {
    int x, y;
    if (!finger[i].fresh) continue;
    finger[i].fresh = 0;              /* a landing is judged once, at the report it came in */
    x = screen_x(i); y = screen_y(i);
    if (drag_slot >= 0 || !finger[i].down || finger[i].stale || region[2] <= 0) continue;
    if (x < region[0] || y < region[1] || x >= region[0] + region[2] || y >= region[1] + region[3]) continue;
    drag_slot = i; drag_id = finger[i].id; drag_x0 = x; drag_y0 = y; drag_seen = 0;
  }
}

/* What the fingers hold now against what the game was last told. QUIT is
   left to the lift, so a finger sliding across it does not end the game. */
static void settle(void) {
  unsigned char want[256] = {0};
  long now = now_ms();
  for (int i = 0; i < slots; i++) {
    const Button *b = finger[i].down && !finger[i].stale && i != drag_slot
      ? pad_at(finger[i].x * (SCREEN_W - 1) / max_x, finger[i].y * (SCREEN_H - 1) / max_y) : 0;
    if (finger[i].on_quit && !finger[i].down) quit = 1;
    finger[i].on_quit = is_quit(b);
    if (!b) continue;
    for (int k = 0; k < 2; k++) if (b->keys[k] && b->keys[k] != PAD_QUIT) want[b->keys[k]] = 1;
  }
  for (int k = 1; k < 256; k++) {
    if (want[k] && !held[k]) { held[k] = 1; since[k] = now; say(k, 1); }
    else if (!want[k] && held[k] && now - since[k] >= SHORTEST_MS) { held[k] = 0; say(k, 0); }
  }
}

static void contact(int what, int x, int y) {
  if (!following) return;   /* nobody would take them, and touch_wait would never sleep */
  int last = (c_tail + CONTACTS - 1) % CONTACTS, next = (c_tail + 1) % CONTACTS;
  if (what == CONTACT_MOVE && c_head != c_tail && contacts[last].what == CONTACT_MOVE) { contacts[last].x = x; contacts[last].y = y; return; }
  if (next == c_head) return;
  contacts[c_tail] = (Contact){what, x, y}; c_tail = next;
}

/* The pointer finger at the end of a report: lifted, moved, or a new one landed. */
static void follow(void) {
  if (pointer >= 0 && !(finger[pointer].down && finger[pointer].id == pointer_id)) { contact(CONTACT_UP, pointer_x, pointer_y); pointer = -1; }
  if (pointer < 0) {
    for (int i = 0; i < slots && pointer < 0; i++)
      if (finger[i].down && !finger[i].stale) { pointer = i; pointer_id = finger[i].id; pointer_x = -1; }
    if (pointer < 0) return;
  }
  int x = finger[pointer].x * (SCREEN_W - 1) / max_x, y = finger[pointer].y * (SCREEN_H - 1) / max_y;
  if (pointer_x < 0) contact(CONTACT_DOWN, x, y);
  else if (x != pointer_x || y != pointer_y) contact(CONTACT_MOVE, x, y);
  pointer_x = x; pointer_y = y;
}

/* Each report is settled as it is read, so a tap that landed and lifted
   while the game was busy is still a press. A panel that went away quits. */
static void read_panel(void) {
  struct input_event e;
  ssize_t got;
  while (fd >= 0 && (got = read(fd, &e, sizeof e)) == sizeof e) {
    if (e.type == EV_SYN && e.code == SYN_DROPPED) recall();
    if (e.type == EV_SYN) { drag_update(); settle(); follow(); }
    if (e.type != EV_ABS) continue;
    stop_touched();
    if (e.code == ABS_MT_SLOT) slot = e.value;
    if (slot < 0 || slot >= slots) continue;
    if (e.code == ABS_MT_TRACKING_ID) lands(slot, e.value);
    if (e.code == ABS_MT_POSITION_X) finger[slot].x = e.value;
    if (e.code == ABS_MT_POSITION_Y) finger[slot].y = e.value;
  }
  if (fd >= 0 && (got == 0 || (got < 0 && errno != EAGAIN && errno != EINTR))) quit = 1;
}

int touch_key(int *pressed, unsigned char *key) {
  read_panel(); settle();
  if (head == tail) return 0;
  *key = queue[head].key; *pressed = queue[head].pressed;
  head = (head + 1) % WAITING;
  return 1;
}

int touch_contact(Contact *c) {
  following = 1;
  read_panel();
  if (c_head == c_tail) return 0;
  *c = contacts[c_head];
  c_head = (c_head + 1) % CONTACTS;
  return 1;
}

/* For a game steered by where a finger is, not by buttons; a finger
   still down from before the game opened is not one of them. */

int touch_fingers(int *x, int *y, int most) {
  int n = 0, order[FINGERS];
  read_panel();
  for (int i = 0; i < slots; i++) {
    if (!finger[i].down || finger[i].stale) continue;
    int at = n++;
    while (at > 0 && finger[order[at - 1]].landed < finger[i].landed) { order[at] = order[at - 1]; at--; }
    order[at] = i;
  }
  if (n > most) n = most;
  for (int k = 0; k < n; k++) {
    x[k] = finger[order[k]].x * (SCREEN_W - 1) / max_x;
    y[k] = finger[order[k]].y * (SCREEN_H - 1) / max_y;
  }
  return n;
}

void touch_drag_region(int x, int y, int w, int h) {
  region[0] = x; region[1] = y; region[2] = w; region[3] = h;
}

int touch_drag(Drag *d) {
  read_panel();
  if (drag_slot < 0) return 0;
  d->x0 = drag_x0; d->y0 = drag_y0;
  d->x = screen_x(drag_slot); d->y = screen_y(drag_slot);
  drag_seen = 1;
  return 1;
}

int touch_drag_missed(Drag *d) {
  if (!missed) return 0;
  missed = 0;
  d->x0 = missed_x0; d->y0 = missed_y0; d->x = missed_x; d->y = missed_y;
  return 1;
}

/* The power button wakes it too, so a game need not wake on a beat to look
   at the button: it sleeps until there is work (eink_rest) or a finger. */
void touch_wait_for(int ms, int also) {
  settle();                       /* rendering may have outlasted a short tap's release */
  struct pollfd p[2 + BUTTONS_MOST] = {{fd, POLLIN, 0}, {also, POLLIN, 0}};
  int power[BUTTONS_MOST], n = stop_fds(power, BUTTONS_MOST);
  if (head != tail || c_head != c_tail) return;
  /* A short tap's release may still be owed by settle(). Wake for it before
     a second tap on the same key can be mistaken for the first hold. */
  long now = now_ms();
  for (int k = 1; k < 256; k++) {
    long rest = since[k] + SHORTEST_MS - now;
    if (held[k] && rest > 0 && (ms < 0 || rest < ms)) ms = (int)rest;
  }
  for (int i = 0; i < n; i++) p[2 + i] = (struct pollfd){power[i], POLLIN, 0};
  if (poll(p, 2 + n, ms) > 0 && (p[0].revents & (POLLERR | POLLHUP | POLLNVAL))) quit = 1;
}

void touch_wait(int ms) { touch_wait_for(ms, -1); }

int touch_quit(void) { return quit || stop_asked(); }

int touch_fd(void) { return fd; }

void touch_close(void) {
  if (fd >= 0) { ioctl(fd, EVIOCGRAB, 0); close(fd); fd = -1; }
  if (quit) fprintf(stderr, "ended by QUIT\n");
}
