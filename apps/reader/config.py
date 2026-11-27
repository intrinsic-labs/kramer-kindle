"""Where things live, from the environment, with the Kindle's defaults."""
from __future__ import annotations

import os

PORT = 8380
HOME = os.path.expanduser("~")
CACHE = os.environ.get("READER_CACHE", os.path.join(HOME, ".cache/reader"))
SAVED = os.environ.get("READER_SAVED", os.path.join(HOME, ".local/share/reader/saved"))
STATE = os.environ.get("READER_STATE", os.path.join(HOME, ".local/share/reader/state.json"))
PULL_KEY = os.environ.get("READER_KEY", "/root/.ssh/utility")
MAC = os.environ.get("READER_MAC", "")
PULL_AFTER = int(os.environ.get("READER_PULL_AFTER", "60"))   # seconds after launch before the first pull from the Mac
PULL_SSH = os.environ.get("READER_PULL_SSH", "")      # a stand-in for ssh, for tests
