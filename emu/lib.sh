# Sourced by setup.sh, shot.sh and run-device.sh. Everything talks to the kpub Colima
# profile's socket directly. `colima start|stop` rewrite the global docker context in
# ~/.docker, which other sessions on this Mac use, so colima always runs with
# DOCKER_CONFIG pointed at a throwaway folder (see colima_kpub) and docker never
# goes through a named context.
EMU="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
REPO="$(cd "$EMU/.." && pwd)"
PROFILE=kpub
SOCK=${KPUB_SOCK:-$HOME/.colima/$PROFILE/docker.sock}
BROWSER_IMAGE=kpub-browser
SERVE_IMAGE=kpub-serve
DEVICE_BASE=kpub-alpine:3.24.4-armv7
DEVICE_IMAGE=kpub-device
ROOTFS_NAME=alpine-minirootfs-3.24.4-armv7.tar.gz
ROOTFS_URL=https://dl-cdn.alpinelinux.org/alpine/v3.24/releases/armv7/$ROOTFS_NAME
# Pinned: matches the published .sha256 beside the download. A changed file fails loudly.
ROOTFS_SHA256=2054061dafea7fe4cd38015701ee77119e780dd0382d0c32fad56986fe31b699

d() { env -u DOCKER_CONTEXT DOCKER_HOST="unix://$SOCK" docker "$@"; }

# colima with a private DOCKER_CONFIG: its context edits land in a folder that is deleted.
colima_kpub() {
  _cfg=$(mktemp -d); _rc=0
  DOCKER_CONFIG=$_cfg colima "$@" || _rc=$?
  [ -n "${KPUB_KEEP_CFG:-}" ] && ls -A "$_cfg" >&2
  rm -rf "$_cfg"; return $_rc
}

# The rootfs tarball is gitignored (dist/). Order: $KPUB_ROOTFS, this checkout's dist/,
# then the main checkout's dist/ when this is a git worktree (skipped with KPUB_NO_MAIN_DIST=1).
find_rootfs() {
  [ -n "${KPUB_ROOTFS:-}" ] && [ -f "$KPUB_ROOTFS" ] && { echo "$KPUB_ROOTFS"; return 0; }
  [ -f "$REPO/dist/$ROOTFS_NAME" ] && { echo "$REPO/dist/$ROOTFS_NAME"; return 0; }
  [ -n "${KPUB_NO_MAIN_DIST:-}" ] && return 1
  common=$(git -C "$REPO" rev-parse --git-common-dir 2>/dev/null) && {
    main=$(cd "$REPO" && cd "$common/.." && pwd)
    [ -f "$main/dist/$ROOTFS_NAME" ] && { echo "$main/dist/$ROOTFS_NAME"; return 0; }
  }
  return 1
}

# Start the profile if needed. The global docker context is never touched.
ensure_vm() {
  colima status -p "$PROFILE" >/dev/null 2>&1 || colima_kpub start -p "$PROFILE" --arch aarch64 --cpu 2 --memory 3 >&2 || return 1
  ensure_qemu_arm
}

# armv7 containers need qemu-arm registered in the VM, and that is lost when the VM restarts.
ensure_qemu_arm() {
  d image inspect "$DEVICE_BASE" >/dev/null 2>&1 || return 0     # setup.sh imports it and registers qemu itself
  d run --rm --platform linux/arm/v7 "$DEVICE_BASE" true >/dev/null 2>&1 \
    || d run --privileged --rm tonistiigi/binfmt --install arm >/dev/null 2>&1 || true
}

sha256_of() { shasum -a 256 "$1" | cut -d' ' -f1; }

# Downloads the rootfs into $REPO/dist/ (gitignored) and checks it against the pinned hash.
download_rootfs() {
  mkdir -p "$REPO/dist"
  tmp=$(mktemp "$REPO/dist/.rootfs.XXXXXX")
  echo "downloading $ROOTFS_URL" >&2
  curl -fsSL "$ROOTFS_URL" -o "$tmp" || { rm -f "$tmp"; echo "download failed" >&2; return 1; }
  got=$(sha256_of "$tmp")
  if [ "$got" != "$ROOTFS_SHA256" ]; then
    rm -f "$tmp"; echo "sha256 mismatch for $ROOTFS_NAME: got $got, pinned $ROOTFS_SHA256" >&2; return 1
  fi
  mv "$tmp" "$REPO/dist/$ROOTFS_NAME"
  echo "$REPO/dist/$ROOTFS_NAME"
}
