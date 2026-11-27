"""The pages already taken from the bookmarks, by article id, so a page is
sent once. {"<id>": {"at": time, "from": "safari" | "brave" | "manual"}}.
An id is forgotten when its bookmark leaves its browser's Kindle folder (and
that browser's file can be read), so bookmarking it again sends it again."""
from __future__ import annotations

import os
from typing import Dict, List, Optional

from .. import jsonfile
from ..store import now_iso

PATH = os.environ.get("KINDLE_SEEN", os.path.expanduser("~/.local/share/kindle-reader/seen.json"))


class Seen:
    def __init__(self, path: str = None):
        self.path = path or PATH

    def _all(self) -> dict:
        data = jsonfile.read(self.path, {})
        return data if isinstance(data, dict) else {}

    def has(self, article_id: str) -> bool:
        return article_id in self._all()

    def add(self, article_id: str, origin: str = "manual", why: str = "") -> None:
        """`why` says what stopped a page that could not be read (kept for whoever looks at the file)."""
        data = self._all()
        if article_id not in data:
            data[article_id] = dict({"at": now_iso(), "from": origin}, **({"why": why} if why else {}))
            jsonfile.write(self.path, data)
        self._untry(article_id)

    @property
    def _tries_path(self) -> str:
        return self.path + ".tries"

    def _untry(self, article_id: str) -> None:
        tries = jsonfile.read(self._tries_path, {})
        if isinstance(tries, dict) and tries.pop(article_id, None) is not None:
            jsonfile.write(self._tries_path, tries)

    def failed(self, article_id: str, why: str, limit: int = 3) -> bool:
        """A page that could not be read for now (the site or the network): counted, and tried again on a later
        sweep. True once `limit` tries are used up; the caller then marks it seen, with the reason."""
        tries = jsonfile.read(self._tries_path, {})
        tries = tries if isinstance(tries, dict) else {}
        count = int((tries.get(article_id) or {}).get("tries") or 0) + 1
        tries[article_id] = {"tries": count, "why": why, "at": now_iso()}
        jsonfile.write(self._tries_path, tries)
        return count >= limit

    def forget_gone(self, ids: Dict[str, Optional[List[str]]]) -> List[str]:
        """Drops bookmark ids whose browser can be read and no longer lists them. A browser that can't be read keeps its ids."""
        data = self._all()
        listed = {i for v in ids.values() for i in (v or [])}      # a page still in the other browser's folder stays seen
        gone = [i for i, v in data.items() if isinstance(v, dict) and v.get("from") in ids
                and ids[v["from"]] is not None and i not in listed]
        for i in gone:
            del data[i]
        if gone:
            jsonfile.write(self.path, data)
        tries = jsonfile.read(self._tries_path, {})
        if isinstance(tries, dict) and all(v is not None for v in ids.values()):
            dropped = [i for i in tries if i not in listed]
            for i in dropped:
                del tries[i]
            if dropped:
                jsonfile.write(self._tries_path, tries)
        return gone
