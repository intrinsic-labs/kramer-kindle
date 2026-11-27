#!/bin/sh
# Builds llama-completion, llama-server and llama-bench for the Kindle into dist/llm/, then removes the build image.
# Uses plain `docker build` + `docker cp` so it works without buildx.
set -e
cd "$(dirname "$0")/.."
IMAGE=kindle-llama-build
mkdir -p dist/llm
docker build --target build -t "$IMAGE" -f llm/Dockerfile llm
CID=$(docker create "$IMAGE")
for b in llama-completion llama-server llama-bench; do docker cp "$CID:/src/build/bin/$b" "dist/llm/$b"; done
docker rm "$CID" >/dev/null
docker rmi "$IMAGE" >/dev/null
file dist/llm/llama-completion
