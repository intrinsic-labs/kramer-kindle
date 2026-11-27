#!/bin/bash
# Renders an app's static folder (or a URL) in QtWebKit 2.3 at the Kindle's screen size.
# Usage: emu/shot.sh <app|folder|URL> <out.png> [--js "<snippet>"] [--landscape]
#        [--page-area] [--settle MS] [--kindle-stub]
# <app> is a folder under apps/ (home, notes, game2048, ...). notes and reader also
# start their Python helper. --page-area renders the 1072x1348 the page really gets
# under the status bar (1448x972 with --landscape) instead of the full 1072x1448 screen.
set -eu
. "$(dirname "$0")/lib.sh"
[ $# -ge 2 ] || { sed -n 2,7p "$0" >&2; exit 2; }
target=$1; out=$2; shift 2
w=1072; h=1448; land=0; area=0; rest=()
while [ $# -gt 0 ]; do
  case "$1" in
    --landscape) land=1 ;;
    --page-area) area=1 ;;
    --js|--settle) rest+=("$1" "$2"); shift ;;
    --kindle-stub) rest+=("$1") ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac; shift
done
[ $area = 1 ] && h=1348
[ $land = 1 ] && { if [ $area = 1 ]; then w=1448; h=972; else w=1448; h=1072; fi; }
ensure_vm
for i in "$BROWSER_IMAGE" "$SERVE_IMAGE"; do d image inspect "$i" >/dev/null 2>&1 || { echo "run emu/setup.sh first" >&2; exit 1; }; done
mkdir -p "$(dirname "$out")"; outdir=$(cd "$(dirname "$out")" && pwd); base=$(basename "$out")
net=()
case "$target" in
  http://*|https://*) url=$target ;;
  *)
    side=kpub-serve-$$
    d run -d --rm --name "$side" --platform linux/arm64 -v "$REPO:/repo:ro" "$SERVE_IMAGE" "$target" >/dev/null
    trap 'd rm -f "$side" >/dev/null 2>&1 || true' EXIT
    i=0; until d exec "$side" sh -c 'nc -z 127.0.0.1 "$(cat /tmp/port)"' >/dev/null 2>&1; do
      i=$((i+1)); d ps -q -f "name=$side" | grep -q . || { echo "server stopped:" >&2; d logs "$side" >&2; exit 3; }
      [ $i -gt 100 ] && { echo "server did not start" >&2; d logs "$side" >&2; exit 3; }; sleep 0.3; done
    url=http://127.0.0.1:$(d exec "$side" cat /tmp/port)/
    net=(--network "container:$side") ;;
esac
# A PNG from an earlier run must not pass for this one. The renderer's stdout (the --js
# result) goes to our stdout untouched; its stderr is filtered into ours afterwards.
rm -f "$outdir/$base"
errf=$(mktemp); rc=0
d run --rm --platform linux/arm/v7 ${net[@]+"${net[@]}"} -v "$outdir:/out" "$BROWSER_IMAGE" \
  "$url" "/out/$base" --width "$w" --height "$h" ${rest[@]+"${rest[@]}"} 2>"$errf" || rc=$?
sed '/^QSslSocket/d' "$errf" >&2; rm -f "$errf"
[ $rc = 0 ] || { echo "render failed (exit $rc)" >&2; rm -f "$outdir/$base"; exit "$rc"; }
[ -s "$outdir/$base" ] || { echo "render failed: no PNG written (the output folder must be under \$HOME: Colima shares only that with the VM, not /tmp)" >&2; exit 1; }
echo "wrote $out (${w}x${h}, 16 grays)" >&2
