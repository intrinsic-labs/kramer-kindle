"""What has been read, and where: {"<id>": {"read": true, "page": 3, "block": 41, "sig": "960x1100 cardo m"}} in one
file next to the saved articles (which are never rewritten)."""
from __future__ import annotations

import threading

from . import jsonfile


class State:
    def __init__(self, path: str):
        self.path, self._lock = path, threading.Lock()

    def _all(self) -> dict:
        data = jsonfile.read(self.path, {})
        return data if isinstance(data, dict) else {}

    def of(self, article_id: str) -> dict:
        entry = self._all().get(article_id)
        return entry if isinstance(entry, dict) else {}

    def opened(self, article_id: str) -> int:
        """Marks it read; returns the page to resume on."""
        with self._lock:
            data = self._all()
            entry = data.get(article_id) if isinstance(data.get(article_id), dict) else {}
            if not entry.get("read"):
                data[article_id] = dict(entry, read=True, page=int(entry.get("page") or 0))
                jsonfile.write(self.path, data)
            return int(entry.get("page") or 0)

    def at_page(self, article_id: str, page: int, block: int | None = None, sig: str | None = None) -> None:
        """The page, and the block it starts on: the page number changes with
        the page size (full page or not), the block does not. sig says what the
        page was drawn at (its box, face and size): drawn the same again, the
        page number is exact; a page that starts inside a long block is
        otherwise found by the block, up to a page early."""
        with self._lock:
            data = self._all()
            entry = dict(data.get(article_id) or {}, read=True, page=max(0, int(page)))
            entry.pop("block", None)
            entry.pop("sig", None)
            if block is not None:
                entry["block"] = max(0, int(block))
            if sig:
                entry["sig"] = str(sig)[:60]
            data[article_id] = entry
            jsonfile.write(self.path, data)

    def forget(self, article_id: str) -> None:
        with self._lock:
            data = self._all()
            if data.pop(article_id, None) is not None:
                jsonfile.write(self.path, data)

    def prune(self, keep) -> None:
        """Drops marks for articles that are gone (removed here, or by the bookmark mirror), so a page that returns starts unread."""
        with self._lock:
            data = self._all()
            gone = [i for i in data if i not in keep]
            for i in gone:
                del data[i]
            if gone:
                jsonfile.write(self.path, data)
