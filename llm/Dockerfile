# Cross-compiles a static llama.cpp text-completion CLI (llama-completion; the newer llama-cli needs the server build) for the Kindle PW4 (i.MX6SL: one
# Cortex-A9 core, NEON + VFPv3, no FMA). A native container with an armhf
# cross toolchain is used because this Docker install has no armv7 emulation,
# and building on the Kindle itself would exhaust its 490 MB of RAM.
FROM debian:trixie-slim AS build
ARG LLAMA_TAG=v0.9.0
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates git cmake make g++-arm-linux-gnueabihf \
 && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch ${LLAMA_TAG} https://github.com/ggml-org/llama.cpp /src
WORKDIR /src
ENV KFLAGS="-mcpu=cortex-a9 -mfpu=neon-vfpv3 -mfloat-abi=hard"
RUN cmake -B build -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=armv7l \
      -DCMAKE_C_COMPILER=arm-linux-gnueabihf-gcc \
      -DCMAKE_CXX_COMPILER=arm-linux-gnueabihf-g++ \
      -DCMAKE_C_FLAGS="$KFLAGS" -DCMAKE_CXX_FLAGS="$KFLAGS" \
      -DCMAKE_EXE_LINKER_FLAGS="-static" \
      -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF \
      -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
      -DLLAMA_BUILD_SERVER=ON -DGGML_LLAMAFILE=OFF \
 && cmake --build build --target llama-completion llama-server llama-bench -j"$(nproc)" \
 && arm-linux-gnueabihf-strip build/bin/llama-completion build/bin/llama-server build/bin/llama-bench
