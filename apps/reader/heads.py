"""What the Saved list shows of each article (title, site, date, source), kept in
one small file beside the articles, so opening the list does not read and parse
every article again after each launch. An entry is trusted only while the
article's modification time and size are what they were when it was made."""
from __future__ import annotations

import os

from . import jsonfile

NAME = ".heads.json"           # not 12 hex characters: never taken for an article


class Heads:
    def __init__(self, directory: str):
        self.path = os.path.join(directory, NAME)
        self.held: dict = {}       # id -> ((mtime_ns, size), summary or None)
        self.dirty = False
        raw = jsonfile.read(self.path, {})
        for key, entry in (raw.items() if isinstance(raw, dict) else ()):
            if isinstance(entry, list) and len(entry) == 3 and isinstance(entry[2], (dict, type(None))):
                self.held[key] = ((entry[0], entry[1]), entry[2])

    def find(self, article_id: str, stamp: tuple):
        """(known, summary): known is False when there is no entry for this version of the file."""
        entry = self.held.get(article_id)
        if entry and entry[0] == stamp:
            return True, entry[1]
        return False, None

    def put(self, article_id: str, stamp: tuple, summary) -> None:
        self.held[article_id] = (stamp, summary)
        self.dirty = True

    def forget(self, article_id: str) -> None:
        if self.held.pop(article_id, None) is not None:
            self.dirty = True

    def save(self, present) -> None:
        """Written only when something changed; entries of files that are gone are dropped."""
        for gone in [k for k in self.held if k not in present]:
            del self.held[gone]
            self.dirty = True
        if self.dirty:
            try:
                jsonfile.write(self.path, {k: [s[0], s[1], v] for k, (s, v) in self.held.items()})
                self.dirty = False
            except OSError:
                pass
