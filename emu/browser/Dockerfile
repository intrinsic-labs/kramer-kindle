# The browser environment: QtWebKit 2.2 (Qt 4.8.2, WebKit 534.34) from Debian 7 "wheezy",
# the last distro that shipped Qt 4's own WebKit. armv7 under qemu-user (wheezy has no
# arm64). Driven by a small PySide script under Xvfb. It only renders: the apps' Python
# helpers run in a sidecar (../serve).
FROM debian/eol:wheezy
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      python-pyside.qtwebkit python-pyside.qtgui xvfb xauth ttf-dejavu-core \
      imagemagick ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY render.py entry.sh /emu/
RUN chmod +x /emu/entry.sh
ENTRYPOINT ["/emu/entry.sh"]
