/* Where an upstream puzzle at the pinned commit needs the front end to
   step around it, and why. Kept here, apart, so a new upstream can be
   checked against this list and the quirks dropped as they are fixed. */
#ifndef QUIRKS_H
#define QUIRKS_H
/* 1 when the drags of a press the puzzle did not use must not be sent. Train Tracks: a press off the grid followed by
   a drag along that edge makes tracks.c (copy_and_apply_drag) read and
   write outside its grid. */
int quirk_drop_unused_press(const char *puzzle);
#endif
