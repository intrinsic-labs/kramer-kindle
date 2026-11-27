#!/bin/sh
# Builds dist/doom/doom, dist/snake/snake, and dist/puzzles/puzzles for the Kindle (and the puzzles'
# how-to texts and font beside it, dist/puzzles/help and Cardo-Regular.ttf), then removes the
# build image (KEEP_IMAGE=1 keeps it for the next build).
set -e
cd "$(dirname "$0")/.."
IMAGE=kindle-games-build
mkdir -p dist/doom dist/snake dist/puzzles
docker build --target build -t "$IMAGE" -f games/Dockerfile games
CID=$(docker create "$IMAGE")
docker cp "$CID:/doom.bin" dist/doom/doom
docker cp "$CID:/snake.bin" dist/snake/snake
docker cp "$CID:/puzzles.bin" dist/puzzles/puzzles
docker rm "$CID" >/dev/null
# The how-to texts come from the manual, with Cardo (the shared serif) to set them in.
rm -rf dist/puzzles/help
games/puzzles/help/make.sh "$PWD/dist/puzzles/help"
cp apps/kit/fonts/Cardo-Regular.ttf dist/puzzles/Cardo-Regular.ttf
[ -n "$KEEP_IMAGE" ] || docker rmi "$IMAGE" >/dev/null
file dist/doom/doom dist/snake/snake dist/puzzles/puzzles
