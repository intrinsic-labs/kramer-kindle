"""Where the Mac keeps the queue, and how it reaches the Kindle."""
from __future__ import annotations

import os

HOME = os.path.expanduser("~")
OUTBOX = os.environ.get("KINDLE_OUTBOX", os.path.join(HOME, ".local/share/kindle-reader/outbox"))
# bin/k, or a stand-in for tests. It runs a command on the Kindle as root.
SSH = os.environ.get("KINDLE_SSH", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../bin/k"))
# The saved directory inside the Kindle's Alpine chroot (the app's ~/.local/share/reader/saved).
SAVED = os.environ.get("KINDLE_SAVED_DIR", "/var/tmp/alpine/root/.local/share/reader/saved")
SEND_TIMEOUT = 25
