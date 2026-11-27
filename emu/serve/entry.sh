#!/bin/sh
# In the sidecar. Usage: entry.sh <app|static-folder>. Listens on 127.0.0.1:$PORT until stopped.
# notes and reader run their helper from a copy of apps/ (the helper writes key.js and
# pid files; the repo is mounted read-only); other apps are plain static files.
set -e
target=$1
if [ -d "/repo/apps/$target/static" ]; then app=$target; dir=/repo/apps/$target/static
elif [ -d "/repo/$target" ]; then app=; dir=/repo/$target
else echo "no such app or folder: $target" >&2; exit 2; fi
mkdir -p /work && cp -R /repo/apps /work/apps && cd /work/apps
export NOTES_DIR=$(mktemp -d) NOTES_PREFS=/tmp/notes-prefs.json NOTES_BACKUP_SSH=true \
       READER_CACHE=$(mktemp -d) READER_SAVED=$(mktemp -d) READER_STATE=/tmp/reader-state.json \
       READER_PULL_SSH=true READER_PULL_AFTER=100000
case "$app" in
  notes)  echo 8381 > /tmp/port; exec python3 -m notes --dev ;;
  reader) echo 8380 > /tmp/port; exec python3 -m reader --dev ;;
  *)      echo 8090 > /tmp/port; exec python3 -m http.server 8090 --bind 127.0.0.1 -d "$dir" ;;
esac
