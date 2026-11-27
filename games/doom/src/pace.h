/* How often Doom's picture goes to the glass, and when it is cleaned: the
   numbers here change how it moves and looks on the panel, so they are kept
   together. The picture itself (gamma, contrast, dither) is picture.c's. */
#ifndef PACE_H
#define PACE_H
#define TIC_HZ 35           /* Doom's game tics a second */
#define FRAME_TICS 3        /* a picture every 3 tics: 86 ms, about 12 a second. DOOM_FRAME_MS
                               changes it, to the nearest whole tic (114 gives 4 tics) */
#define WAIT_FOR_GLASS 1    /* a picture waits until the last one has finished on the glass,
                               so refreshes never queue up behind each other */
#define STILL_MS 3000       /* a picture unchanged this long ... */
#define CLEAN_AFTER 30      /* ... after at least this many fast refreshes is refreshed once
                               more, slowly, rubbing out what the fast ones left behind */
#endif
