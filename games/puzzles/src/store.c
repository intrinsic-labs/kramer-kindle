#include "store.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define LARGEST (4 << 20)     /* a save bigger than this is not one of ours */

typedef struct { char *text; size_t len, size; int failed; } Text;

static void path_of(char *path, size_t n, const char *name, const char *ending) {
  snprintf(path, n, "%s/%s.sav%s", STORE_DIR, name, ending);
}

static void add(void *ctx, const void *buf, int len) {
  Text *t = ctx;
  if (t->failed || len <= 0) return;
  if (t->len + (size_t)len > t->size) {
    size_t size = (t->size ? t->size * 2 : 4096) + (size_t)len;
    char *more = realloc(t->text, size);
    if (!more) { t->failed = 1; return; }
    t->text = more; t->size = size;
  }
  memcpy(t->text + t->len, buf, (size_t)len);
  t->len += (size_t)len;
}

/* The whole save is made in memory first, so a failure leaves the old file. */
int store_write(const char *name, midend *me) {
  char path[256], tmp[256];
  Text t = {0};
  FILE *f;
  int bad;
  midend_serialise(me, add, &t);
  if (t.failed || !t.len) { free(t.text); return -1; }
  mkdir(STORE_DIR, 0755);
  path_of(path, sizeof path, name, ""); path_of(tmp, sizeof tmp, name, ".new");
  if (!(f = fopen(tmp, "wb"))) { free(t.text); return -1; }
  bad = fwrite(t.text, 1, t.len, f) != t.len;
  bad |= fflush(f) != 0 || fsync(fileno(f)) != 0;
  bad |= fclose(f) != 0;
  free(t.text);
  if (bad || rename(tmp, path) != 0) { unlink(tmp); return -1; }
  return 0;
}

typedef struct { const char *at, *end; } Reading;

static bool take(void *ctx, void *buf, int len) {
  Reading *r = ctx;
  if (len < 0 || (size_t)(r->end - r->at) < (size_t)len) return false;
  memcpy(buf, r->at, (size_t)len);
  r->at += len;
  return true;
}

int store_read(const char *name, midend *me) {
  char path[256];
  FILE *f;
  long len;
  char *text;
  path_of(path, sizeof path, name, "");
  if (!(f = fopen(path, "rb"))) return -1;
  if (fseek(f, 0, SEEK_END) != 0 || (len = ftell(f)) <= 0 || len > LARGEST || fseek(f, 0, SEEK_SET) != 0 ||
      !(text = malloc((size_t)len))) { fclose(f); return -1; }
  int ok = fread(text, 1, (size_t)len, f) == (size_t)len;
  fclose(f);
  Reading r = {text, text + len};
  const char *err = ok ? midend_deserialise(me, take, &r) : "short read";
  free(text);
  if (err) fprintf(stderr, "puzzles: %s not loaded: %s\n", path, err);
  return err ? -1 : 0;
}

int store_has(const char *name) {
  char path[256];
  path_of(path, sizeof path, name, "");
  return access(path, R_OK) == 0;
}
