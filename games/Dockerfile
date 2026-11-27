# Cross-compiles the native touch games into static armhf binaries for the
# Paperwhite 4: Doom (doomgeneric, GPL-2.0, with the Kindle layer in doom/src),
# Snake (snake/src), Simon Tatham's puzzles (puzzles/upstream, MIT,
# vendored unmodified, with puzzles/src).
# All draw through FBInk (GPL-3.0) and share kindle/ (screen, words, pad, touch,
# and the stroke font, canvas, raster and ink). Same toolchain as llm/Dockerfile.
FROM debian:trixie-slim AS build
ARG FBINK_TAG=v1.25.0
ARG DOOM_REV=e257a09527062bfb986b6e5e0780839b6cbd5b71
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates git make gcc-arm-linux-gnueabihf libc6-dev-armhf-cross \
 && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --recurse-submodules --shallow-submodules --branch ${FBINK_TAG} https://github.com/NiLuJe/FBInk /fbink \
 && git clone https://github.com/ozkl/doomgeneric /doom && git -C /doom checkout -q ${DOOM_REV}
ENV KFLAGS="-O2 -mcpu=cortex-a9 -mfpu=neon-vfpv3 -mfloat-abi=hard"
RUN make -C /fbink staticlib KINDLE=1 MINIMAL=1 BITMAP=1 DRAW=1 CROSS_TC=arm-linux-gnueabihf -j"$(nproc)"
COPY kindle /src/kindle
COPY snake/src /src/snake
RUN arm-linux-gnueabihf-gcc $KFLAGS -Wall -static -D_DEFAULT_SOURCE -I/src/kindle -I/fbink -o /snake.bin \
      /src/snake/*.c /src/kindle/*.c /fbink/Release/libfbink.a -lm \
 && arm-linux-gnueabihf-strip /snake.bin
COPY puzzles/upstream /src/puzzles/upstream
COPY puzzles/src /src/puzzles/src
COPY puzzles/stb /src/puzzles/stb
RUN arm-linux-gnueabihf-gcc $KFLAGS -w -static -std=c11 -D_DEFAULT_SOURCE -DCOMBINED \
      -I/src/puzzles/src -I/src/puzzles/upstream -I/src/puzzles/stb -I/src/kindle -I/fbink -o /puzzles.bin \
      /src/puzzles/upstream/*.c /src/puzzles/src/*.c /src/kindle/*.c /fbink/Release/libfbink.a -lm \
 && arm-linux-gnueabihf-strip /puzzles.bin
COPY doom/src /src/doom
WORKDIR /doom/doomgeneric
# The pad has no letters, and Doom will not save under an empty name: an empty slot is
# named for him ("SAVE 1"), so ESC, Save Game, a slot and ENTER twice saves.
RUN sed -i 's|savegamestrings\[choice\]\[0\] = 0;|M_snprintf(savegamestrings[choice], SAVESTRINGSIZE, "SAVE %d", choice + 1);|' m_menu.c \
 && grep -q 'SAVE %d' m_menu.c
RUN arm-linux-gnueabihf-gcc $KFLAGS -w -static -DDOOMGENERIC_RESX=320 -DDOOMGENERIC_RESY=200 -DNORMALUNIX -DLINUX -D_DEFAULT_SOURCE \
      -I. -I/src/kindle -I/fbink -o /doom.bin \
      $(ls *.c | grep -v -E '^doomgeneric_|sdl|allegro') /src/doom/*.c /src/kindle/*.c \
      /fbink/Release/libfbink.a -lm \
 && arm-linux-gnueabihf-strip /doom.bin
