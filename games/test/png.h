/* A grey picture to a PNG file, for looking at frames on the Mac. */
#ifndef PNG_H
#define PNG_H
int png_write(const char *path, const unsigned char *grey, int w, int h, int stride);
#endif
