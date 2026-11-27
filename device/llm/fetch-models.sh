#!/bin/sh
# Downloads the small base models the loom can run, straight from Hugging Face
# onto the Kindle (a 100 MB file over SSH from the Mac takes far longer), and
# keeps each only if its checksum is the published one. A download that was cut
# off is picked up where it stopped. The loom lists every .gguf in this folder.
# Usage: fetch-models.sh [name ...]      with no name: all of them
DIR=/mnt/us/klinux/models
mkdir -p "$DIR"; cd "$DIR" || exit 1
# name | sha256 | url
LIST='falcon-h1-tiny-90m-base-q4_k_m.gguf|a8586a5d0e326344b21c5db478fe41b0781057522cf58ad31e009f68b8303103|https://huggingface.co/mradermacher/Falcon-H1-Tiny-90M-Base-GGUF/resolve/main/Falcon-H1-Tiny-90M-Base.Q4_K_M.gguf
rwkv7-g1d-0.1b-q4_k_m.gguf|a30999e127b30b7924ed1a547cdf749bb45552a9f64ff5a24de207cfe9cd065a|https://huggingface.co/shoumenchougou/RWKV7-G1d-0.1B-GGUF/resolve/main/rwkv7-g1d-0.1b-Q4_K_M-better_quantization-20260326.gguf'
echo "$LIST" | while IFS='|' read -r name sum url; do
  case " $* " in "  "|*" $name "*) ;; *) continue ;; esac
  [ -e "$name" ] && { echo "$name: already here"; continue; }
  right() { [ -e "$name.part" ] && [ "$(sha256sum "$name.part" | cut -d' ' -f1)" = "$sum" ]; }
  if ! right; then      # a part already whole would only be refused by the server
    curl -sfL -C - -o "$name.part" "$url" || { echo "$name: download stopped; run this again to go on"; continue; }
  fi
  if right; then
    mv "$name.part" "$name"; echo "$name: here"
  else
    rm -f "$name.part"; echo "$name: checksum differs, removed"
  fi
done
