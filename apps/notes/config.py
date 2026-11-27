"""Where things live, from the environment, with the Kindle's defaults."""
from __future__ import annotations

import os

PORT = 8381
APP = "net.klinux.notes"
HOME = os.path.expanduser("~")
# On the Kindle's own storage, so the notes are plain files over USB too.
NOTES = os.environ.get("NOTES_DIR", "/mnt/us/notes")
PREFS = os.environ.get("NOTES_PREFS", os.path.join(HOME, ".config/notes/prefs.json"))
KEY = os.environ.get("NOTES_KEY", "/root/.ssh/utility")
MAC = os.environ.get("NOTES_MAC", "")
BACKUP_SSH = os.environ.get("NOTES_BACKUP_SSH", "")      # a stand-in for ssh, for tests
