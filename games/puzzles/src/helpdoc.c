#include "helpdoc.h"
#include "ttf.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define INDENT 44            /* a bullet's text, from the edge */
#define PARA_GAP 16
#define HEAD_GAP 30

typedef struct { int y, page, height, width; HelpDoc *d; int cap; } Flow;

static int add(Flow *f, int start, int len, int kind, int x, int size) {
  HelpDoc *d = f->d;
  int lead = (int)(size * HELP_LEAD + 0.5f);
  if (d->lines == f->cap) {
    HelpLine *grown;
    f->cap = f->cap ? f->cap * 2 : 128;
    if (!(grown = realloc(d->line, (size_t)f->cap * sizeof *grown))) return -1;
    d->line = grown;
  }
  if (f->y + lead > f->height) { f->page++; f->y = 0; }
  d->line[d->lines++] = (HelpLine){start, len, kind, x,
    f->y + (int)((lead - ttf_height((float)size)) / 2 + ttf_ascent((float)size) + 0.5f), size, f->page};
  f->y += lead;
  return 0;
}

/* One block of words set in lines no wider than `room`, from `x`. */
static int set(Flow *f, int start, int len, int first, int rest, int x, int size) {
  const char *t = f->d->text;
  int i = start, end = start + len, room = f->width - x;
  while (i < end) {
    int line_end = i, at = i, took = 0;
    for (;;) {
      int w_end = at;
      while (w_end < end && t[w_end] != ' ') w_end++;
      if (w_end == at) break;
      if (took && ttf_width((float)size, t + i, w_end - i) > room) break;
      line_end = w_end; took = 1;
      at = w_end;
      while (at < end && t[at] == ' ') at++;
      if (at >= end) break;
    }
    if (add(f, i, line_end - i, i == start ? first : rest, x, size) < 0) return -1;
    i = at > line_end ? at : line_end;
    while (i < end && t[i] == ' ') i++;
  }
  return 0;
}

static int block(Flow *f, int start, int len) {
  const char *t = f->d->text + start;
  int first = f->d->lines == 0 && f->y == 0;
  if (len > 3 && !strncmp(t, "## ", 3)) {
    int lead = (int)(HELP_HEAD * HELP_LEAD);
    if (!first) f->y += HEAD_GAP;
    if (f->y + 3 * lead > f->height) { f->page++; f->y = 0; }     /* a heading keeps two lines with it */
    return set(f, start + 3, len - 3, LINE_HEADING, LINE_HEADING, 0, HELP_HEAD);
  }
  if (!first) f->y += PARA_GAP;
  if (len > 2 && !strncmp(t, "- ", 2)) return set(f, start + 2, len - 2, LINE_BULLET_FIRST, LINE_BULLET, INDENT, HELP_BODY);
  return set(f, start, len, LINE_BODY, LINE_BODY, 0, HELP_BODY);
}

static char *slurp(const char *path) {
  FILE *fp = fopen(path, "rb");
  long n;
  char *s;
  if (!fp) return 0;
  if (fseek(fp, 0, SEEK_END) != 0 || (n = ftell(fp)) < 0 || n > 1 << 20 || fseek(fp, 0, SEEK_SET) != 0) { fclose(fp); return 0; }
  s = malloc((size_t)n + 1);
  if (!s || fread(s, 1, (size_t)n, fp) != (size_t)n) { fclose(fp); free(s); return 0; }
  fclose(fp);
  s[n] = 0;
  return s;
}

/* Each non-empty line of the file is a block: the title, a heading, a bullet or a paragraph. */
int helpdoc_load(HelpDoc *d, const char *path, int width, int height) {
  Flow f = {0, 0, height, width, d, 0};
  char *t;
  size_t n, i = 0;
  memset(d, 0, sizeof *d);
  if (!(t = slurp(path))) return -1;
  d->text = t;
  n = strlen(t);
  while (i < n) {
    size_t e;
    while (i < n && t[i] == '\n') i++;
    for (e = i; e < n && t[e] != '\n'; e++) {}
    if (e > i) {
      if (!strncmp(t + i, "# ", 2)) snprintf(d->title, sizeof d->title, "%.*s", (int)(e - i - 2), t + i + 2);
      else if (block(&f, (int)i, (int)(e - i)) < 0) { helpdoc_free(d); return -1; }
    }
    i = e;
  }
  d->pages = f.page + 1;
  return 0;
}

void helpdoc_free(HelpDoc *d) {
  free(d->text); free(d->line);
  memset(d, 0, sizeof *d);
}
