#!/bin/sh
# In the renderer. Usage: entry.sh <URL> <out.png> [render.py options]
# stdout is only the --js result. Wheezy's xvfb-run folds the command's stderr into its
# stdout, so render.py's stderr goes to a file inside and is replayed on stderr here.
url=$1; out=$2; shift 2
raw=/tmp/raw.png
rc=0
xvfb-run -a -s "-screen 0 1600x1600x24" sh -c 'python /emu/render.py "$@" 2>/tmp/render.err' sh "$url" "$raw" "$@" || rc=$?
cat /tmp/render.err >&2 2>/dev/null
[ $rc = 0 ] || exit $rc
# The Kindle shows 16 grays: Gray colourspace, 4 bits.
convert "$raw" -colorspace Gray -depth 4 "$out"
