#!/bin/sh
# Installs everything the chroot needs on top of the Alpine minirootfs and
# copies the rootfs/ overlay in. Safe to re-run.
# Tip: stop the Bluetooth keyboard service first; it shares the radio with
# Wi-Fi and makes downloads stall.
set -e
D="$(dirname "$0")"; . "$D/env.sh"
sh "$D/enter.sh" apk add --no-progress \
  tmux xterm xprop xdotool font-dejavu ncurses-terminfo-base \
  bluez bluez-deprecated python3 \
  tailscale openssh-client-default \
  neovim git htop \
  tcc tcc-dev tcc-libs-static musl-dev \
  mandoc man-pages mandoc-apropos tmux-doc busybox-doc openssh-doc \
  w3m newsboat
# Not from apk: the tldr pages (tldr-pages.en.zip, common/ and linux/) are
# unpacked into /usr/share/tldr; rootfs/usr/local/bin/tldr reads them.
cp -r "$BASE/rootfs/." "$ROOT/"
chmod 700 "$ROOT/root/.ssh"; chmod 600 "$ROOT/root/.ssh/config"
chmod +x "$ROOT"/usr/local/bin/*
# Alpine's armv7 tcc looks for the C start-up files and the dynamic loader
# under other names; point those at the real ones.
sh "$D/enter.sh" /bin/sh -c '
  mkdir -p /usr/lib/arm-linux-gnu
  for f in crt1.o crti.o crtn.o Scrt1.o; do ln -sf /usr/lib/$f /usr/lib/arm-linux-gnu/$f; done
  ln -sf /lib/ld-musl-armhf.so.1 /lib/ld-musl-arm.so.1'
