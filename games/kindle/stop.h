/* Ways out of a game besides QUIT on its pad: a signal, the power button,
   ten minutes with no finger on the glass, and a watchdog that ends a game
   which stopped running, so the Kindle is never left with its touch panel
   taken and nothing to tap, nor kept awake by a game nobody is playing. */
#ifndef STOP_H
#define STOP_H
void stop_open(void);     /* call first: signals only ask, the watchdog starts */
int stop_asked(void);     /* a signal came, the power button was pressed, or no finger for too long */
int stop_fds(int *fd, int most);   /* the power-button devices, to wake a sleeping game: how many */
void stop_touched(void);  /* a finger came down or moved: the idle time starts again */
void stop_alive(void);    /* call each time round the game's loop */
void stop_busy(int s);    /* a long piece of work ahead (making a puzzle): the watchdog waits s seconds, once */
void stop_close(void);
#endif
