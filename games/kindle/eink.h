/* The Kindle's e-ink screen for a game: the 8-bit framebuffer to draw in,
   boxes and words, and the refreshes (fast black-and-white, clean, full). */
#ifndef EINK_H
#define EINK_H
#ifndef SCREEN_W
#define SCREEN_W 1072
#endif
#ifndef SCREEN_H
#define SCREEN_H 1448
#endif
#define EINK_STATUS_H 104    /* Kindle clock/status area, also watched by keep.c */
#define BLACK 0
#define WHITE 255

int eink_open(void);                                   /* 0 when ready; keeps what was showing */
void eink_close(void);                                 /* puts it back */
unsigned char *eink_at(int x, int y);                  /* the pixel's byte; a row runs on from it (not watched) */
unsigned char *eink_mine(int y);                       /* the game's own copy of a row (keep.c), until the next call */
void eink_rows(int top, int end, void (*made)(int y, unsigned char *row));   /* rows top..end-1 drawn with eink_at: made() draws one again */
void eink_fill(int x, int y, int w, int h, unsigned char shade);
void eink_box(int x, int y, int w, int h, int thick);  /* a black outline */
void eink_put(int x, int y, int w, int h, const unsigned char *from, int from_stride);   /* a picture's patch, grey bytes */
void eink_words(int x, int y, const char *words);      /* black, in a band 32 px high from y (text.c's font) */
int eink_words_w(const char *words);
int eink_words_h(void);
/* The refreshes give the update's marker, 0 when it was not sent. */
unsigned eink_fast(int x, int y, int w, int h);        /* A2: black and white, quick */
unsigned eink_clean(int x, int y, int w, int h);       /* slower, leaves no ghost: for rubbing out */
unsigned eink_grey(int x, int y, int w, int h);        /* GL16: greys kept, no flash; between the two */
void eink_wait(unsigned marker);                       /* until that refresh has finished on the glass */
void eink_full(void);                                  /* the whole screen, flashing, waited for */
int eink_moved(void);                                  /* 1 once the screen is no longer the shape it opened in */
void eink_watch(int top);                              /* from this row down, what the calls above drew is kept on the screen */
int eink_keep(void);                                   /* puts back what the Kindle painted over; call often; -1: leave */
long eink_rest(void);                                  /* ms until eink_keep has something to do: sleep no longer */
#endif
