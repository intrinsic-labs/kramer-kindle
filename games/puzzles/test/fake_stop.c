/* The watchdog's calls, on the Mac: nothing to watch. */
#include "stop.h"
void stop_alive(void) {}
void stop_busy(int s) { (void)s; }
