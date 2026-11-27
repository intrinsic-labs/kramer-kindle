/* The letters: each a 5-wide, 9-high dot matrix (capitals and digits in
   the top 7 rows, descenders below), which text.c draws as strokes joining
   neighbouring dots, so it scales smoothly to any size. Printable ASCII. */
#ifndef FONT_H
#define FONT_H
#define FONT_W 5
#define FONT_ROWS 9
int font_dot(char c, int col, int row);   /* 1 where the letter has a dot; unknown letters are '?' */
#endif
