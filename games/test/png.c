#include "png.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>

static void be32(unsigned char *p, unsigned long v) { p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = v; }

static void chunk(FILE *f, const char *type, const unsigned char *data, unsigned long len) {
  unsigned char head[8], tail[4];
  be32(head, len); memcpy(head + 4, type, 4);
  unsigned long crc = crc32(crc32(0, (const Bytef *)type, 4), data, (uInt)len);
  be32(tail, crc);
  fwrite(head, 1, 8, f); fwrite(data, 1, len, f); fwrite(tail, 1, 4, f);
}

int png_write(const char *path, const unsigned char *grey, int w, int h, int stride) {
  static const unsigned char SIG[8] = {137, 80, 78, 71, 13, 10, 26, 10};
  unsigned char ihdr[13] = {0};
  size_t raw_len = (size_t)(w + 1) * h;
  unsigned char *raw = malloc(raw_len);
  uLongf zlen = compressBound(raw_len);
  unsigned char *z = malloc(zlen);
  FILE *f = fopen(path, "wb");
  if (!raw || !z || !f) return -1;
  for (int y = 0; y < h; y++) { raw[(size_t)y * (w + 1)] = 0; memcpy(raw + (size_t)y * (w + 1) + 1, grey + (size_t)y * stride, (size_t)w); }
  compress2(z, &zlen, raw, raw_len, 9);
  be32(ihdr, w); be32(ihdr + 4, h); ihdr[8] = 8; ihdr[9] = 0;
  fwrite(SIG, 1, 8, f);
  chunk(f, "IHDR", ihdr, 13);
  chunk(f, "IDAT", z, zlen);
  chunk(f, "IEND", 0, 0);
  fclose(f); free(raw); free(z);
  return 0;
}
