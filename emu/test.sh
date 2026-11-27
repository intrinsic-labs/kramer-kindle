#!/bin/bash
# Checks the wrappers against shell stand-ins for docker and colima (no VM, no images):
# a failing renderer, the --js result on stdout, a non-ASCII result, a stopped VM, and that
# colima never sees the real docker config and docker never gets a --context.
# Run: emu/test.sh. (The renderer's own UTF-8 handling needs the real thing: see README.)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/bin"
cat > "$T/bin/docker" <<'SH'
#!/bin/sh
echo "$*" >> "$T/docker.log"
[ -n "${DOCKER_HOST:-}" ] || { echo "stub: DOCKER_HOST unset" >&2; exit 99; }
[ -z "${DOCKER_CONTEXT:-}" ] || { echo "stub: DOCKER_CONTEXT leaked" >&2; exit 99; }
case " $* " in *" --context "*) echo "stub: --context passed" >&2; exit 99 ;; esac
case "$1" in
  image) [ -f "$T/vm-up" ] ;;
  run)
    case " $* " in *" kpub-device "*) echo "DEVICE-RAN"; exit 0 ;; esac
    for a in "$@"; do case "$a" in *:/out) dir=${a%:/out} ;; /out/*) base=${a#/out/} ;; esac; done
    echo "QSslSocket: noise" >&2
    case "$MODE" in
      fail) echo "load failed: x" >&2; exit 4 ;;
      js) echo png > "$dir/$base"; echo "js result: Home" ;;
      unicode) echo png > "$dir/$base"; printf 'js result: \303\234n\303\257c\303\270d\303\251 \342\234\223\n' ;;
      nopng) : ;;
      *) echo png > "$dir/$base" ;;
    esac ;;
esac
SH
cat > "$T/bin/colima" <<'SH'
#!/bin/sh
echo "$1 DOCKER_CONFIG=${DOCKER_CONFIG:-}" >> "$T/colima.log"
case "$1" in
  status) [ -f "$T/vm-up" ] ;;
  start) touch "$T/vm-up"; echo ctx > "$DOCKER_CONFIG/stub-context" ;;
  stop) rm -f "$T/vm-up" ;;
esac
SH
chmod +x "$T/bin/"*
export T PATH="$T/bin:$PATH" DOCKER_CONTEXT=poison
fails=0
check() { if [ "$2" = ok ]; then echo "ok   $1"; else echo "FAIL $1: $2"; fails=$((fails+1)); fi; }
shot() { MODE=$1 "$HERE/shot.sh" http://stub/ "$T/out.png" "${@:2}" >"$T/stdout" 2>"$T/stderr"; echo $? > "$T/rc"; }
up() { touch "$T/vm-up"; }

up; echo stale > "$T/out.png"; shot fail
[ "$(cat "$T/rc")" != 0 ] && ! grep -q '^wrote' "$T/stderr" && [ ! -e "$T/out.png" ] \
  && check "renderer failure: non-zero, no 'wrote', stale PNG gone" ok || check "renderer failure" "rc=$(cat "$T/rc") $(cat "$T/stderr")"

up; echo stale > "$T/out.png"; shot nopng
[ "$(cat "$T/rc")" != 0 ] && [ ! -e "$T/out.png" ] && check "exit 0 but no PNG: non-zero" ok || check "no PNG" "rc=$(cat "$T/rc")"

up; shot js --js x
[ "$(cat "$T/rc")" = 0 ] && [ "$(cat "$T/stdout")" = "js result: Home" ] && ! grep -q 'js result' "$T/stderr" \
  && grep -q '^wrote' "$T/stderr" && ! grep -q QSslSocket "$T/stderr" \
  && check "--js result on stdout only, logs on stderr" ok || check "js result" "stdout=[$(cat "$T/stdout")]"

up; shot unicode --js x
[ "$(cat "$T/stdout")" = "js result: Ünïcødé ✓" ] && check "non-ASCII result passes through" ok || check "unicode" "[$(cat "$T/stdout")]"

rm -f "$T/vm-up" "$T/colima.log"; shot ok
[ "$(cat "$T/rc")" = 0 ] && grep -q '^start' "$T/colima.log" && grep -q '^wrote' "$T/stderr" \
  && check "shot.sh starts a stopped VM before checking images" ok || check "shot stopped VM" "rc=$(cat "$T/rc") $(cat "$T/stderr")"

rm -f "$T/vm-up" "$T/colima.log"
out=$("$HERE/run-device.sh" device/power/awake.sh 2>&1); rc=$?
[ $rc = 0 ] && grep -q '^start' "$T/colima.log" && echo "$out" | grep -q DEVICE-RAN \
  && check "run-device.sh starts a stopped VM before checking images" ok || check "device stopped VM" "rc=$rc $out"

grep -q "^start DOCKER_CONFIG=/" "$T/colima.log" && ! grep -q "DOCKER_CONFIG=$HOME/.docker" "$T/colima.log" \
  && check "colima start runs with a private DOCKER_CONFIG" ok || check "DOCKER_CONFIG" "$(cat "$T/colima.log")"
"$HERE/stop.sh" >/dev/null 2>&1; grep -q "^stop DOCKER_CONFIG=/" "$T/colima.log" \
  && check "stop.sh uses a private DOCKER_CONFIG" ok || check "stop" "$(cat "$T/colima.log")"

[ $fails = 0 ] && echo "all passed" || { echo "$fails failed"; exit 1; }
