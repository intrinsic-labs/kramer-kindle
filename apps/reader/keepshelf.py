"""The shelf as the Reader keeps it: a read article is not fetched again just
because it was opened a minute later (its text does not change, and a fetch and
an extraction are slow and cost battery), and the copies held in memory are
bounded (the files on disk stay, and are read back when asked for)."""
from __future__ import annotations

import time

from relay.shelf import Shelf

ARTICLE_SETTLE = 12 * 3600       # as long as the shelf keeps a copy; a copy that failed is tried again as before
HELD_MOST = 24


class KeepShelf(Shelf):
    def get(self, key, now, later, fresh=False, ahead=False):
        if not fresh and key.startswith("article:"):
            entry = self._find(key)
            if entry and not (entry["data"] or {}).get("failed") and time.time() - entry["at"] < ARTICLE_SETTLE:
                return entry, False
        return super().get(key, now, later, fresh, ahead)

    def _store(self, key, entry, tick):
        kept = super()._store(key, entry, tick)
        with self._changed:
            extra = len(self._held) - HELD_MOST
            for old in (sorted(self._held, key=lambda k: self._held[k]["at"])[:extra] if extra > 0 else []):
                if old != key and old not in self._busy:
                    del self._held[old]
        return kept
