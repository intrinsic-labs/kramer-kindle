"""Where things live, from the environment, with the Kindle's defaults. The
text and his own marks are apart: a new build of the text never touches them."""
from __future__ import annotations

import os

PORT = 8383
APP = "net.klinux.bible"
HOME = "/mnt/us/bible"                  # on the Kindle's own storage: plain files over USB too
TEXT = os.environ.get("BIBLE_TEXT", os.path.join(HOME, "text"))          # built by bin/bible-build
DATA = os.environ.get("BIBLE_DATA", HOME)                                # marks.json, place.json
STATIC = os.path.join(os.path.dirname(__file__), "static")
PANEL = os.environ.get("BIBLE_PANEL", "/dev/input/event2")      # the touch panel, read only (panel.py)
