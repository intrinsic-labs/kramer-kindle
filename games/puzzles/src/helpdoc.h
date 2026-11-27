/* A puzzle's how-to text (help/<puzzle>.txt, made by help/extract.py) set in
   lines and pages for the font in ttf.h. Format, one block a line: "# Title",
   "## Heading", "- bullet", or a paragraph; blank lines are ignored.
   Nothing here draws: help.c does, from the lines. */
#ifndef HELPDOC_H
#define HELPDOC_H
enum { LINE_BODY, LINE_BULLET_FIRST, LINE_BULLET, LINE_HEADING };
typedef struct {
  int start, len;           /* in text */
  int kind;
  int x, y;                 /* the line's left edge and baseline, in the page's text area */
  int size;                 /* type size in pixels */
  int page;
} HelpLine;
typedef struct {
  char *text;
  char title[96];
  HelpLine *line;
  int lines, pages;
} HelpDoc;
#define HELP_BODY 36        /* type sizes, in pixels */
#define HELP_HEAD 42
#define HELP_LEAD 1.36f     /* line height as a multiple of the size */

/* Reads and lays out the file for text `width` wide and `height` high a page; 0 when it was there. */
int helpdoc_load(HelpDoc *d, const char *path, int width, int height);
void helpdoc_free(HelpDoc *d);
#endif
