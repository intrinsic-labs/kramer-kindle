"""The queue of article files waiting for the Kindle: <id>.json each, in the
same shape the Kindle's Saved uses."""
from __future__ import annotations

import os
from typing import List

from .. import jsonfile
from ..ids import is_id
from ..store import now_iso


class Outbox:
    def __init__(self, directory: str):
        self.dir = directory

    def path(self, article_id: str) -> str:
        return os.path.join(self.dir, article_id + ".json")

    def put(self, article_id: str, article: dict, origin: str = "manual") -> None:
        if not os.path.exists(self.path(article_id)):
            jsonfile.write(self.path(article_id), {"id": article_id, "url": article["url"], "title": article["title"],
                                                   "site": article["site"], "saved": now_iso(), "from": origin, "blocks": article["blocks"]}, 0o600)

    def pending(self) -> List[str]:
        try:
            names = os.listdir(self.dir)
        except OSError:
            return []
        return sorted(n[:-5] for n in names if n.endswith(".json") and is_id(n[:-5]))

    def read(self, article_id: str) -> dict:
        return jsonfile.read(self.path(article_id), {})

    def drop(self, article_id: str) -> None:
        try:
            os.remove(self.path(article_id))
        except OSError:
            pass
