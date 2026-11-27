"""The saved articles: one file per article, <id>.json, in a directory.

    {"id", "url", "title", "site", "saved" (ISO time), "blocks", "from"}

"from" says how it got here: "news" (saved on the Kindle from Hacker News),
"manual" (kindle-save <url>; also what a file without one counts as),
"safari" or "brave" (a bookmark in that browser's Kindle folder, which then
decides whether the article stays: see mirror.py).

A file is never rewritten once it exists, except by replace_blocks (Refresh, asked for by hand). Anything that lands in the directory
with a name of 12 hex characters and .json (a page the Mac sent, a file copied
in by hand) is simply in the list; files that don't parse are left alone and
not shown."""
from __future__ import annotations

import datetime as dt
import os
from typing import List, Optional

from . import jsonfile
from .heads import Heads
from .ids import is_id


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def when(text, fallback: float) -> float:
    try:
        parsed = dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
        return (parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)).timestamp()
    except ValueError:
        return fallback


class Saved:
    def __init__(self, directory: str):
        self.dir = directory
        self._heads = Heads(directory)  # the list's lines, so it doesn't re-read every article (not even after a restart)

    def _path(self, article_id: str) -> str:
        return os.path.join(self.dir, article_id + ".json")

    def has(self, article_id: str) -> bool:
        return is_id(article_id) and os.path.isfile(self._path(article_id))

    def get(self, article_id: str) -> Optional[dict]:
        if not is_id(article_id):
            return None
        data = jsonfile.read(self._path(article_id))
        if not isinstance(data, dict) or not isinstance(data.get("blocks"), list):
            return None
        stamp = os.path.getmtime(self._path(article_id))
        return {"id": article_id, "url": str(data.get("url") or ""), "title": str(data.get("title") or "Untitled"),
                "site": str(data.get("site") or ""), "saved": str(data.get("saved") or ""), "blocks": data["blocks"], "from": str(data.get("from") or "manual"),
                "when": when(data.get("saved"), stamp)}

    def _summary(self, article_id: str) -> Optional[dict]:
        try:
            st = os.stat(self._path(article_id))
        except OSError:
            return None
        stamp = (st.st_mtime_ns, st.st_size)
        known, head = self._heads.find(article_id, stamp)
        if known:
            return head
        full = self.get(article_id)
        head = None if full is None else {k: full[k] for k in ("id", "title", "site", "saved", "when", "from")}
        self._heads.put(article_id, stamp, head)
        return head

    def list(self) -> List[dict]:
        """Newest first."""
        try:
            names = os.listdir(self.dir)
        except OSError:
            return []
        ids = [n[:-5] for n in names if n.endswith(".json") and is_id(n[:-5])]
        found = [self._summary(i) for i in ids]
        self._heads.save(set(ids))
        return sorted((f for f in found if f), key=lambda f: f["when"], reverse=True)

    def add(self, article: dict) -> bool:
        """False if it was already saved (and is left as it is)."""
        if self.has(article["id"]):
            return False
        jsonfile.write(self._path(article["id"]), dict({k: article[k] for k in ("id", "url", "title", "site", "saved", "blocks")}, **{"from": article.get("from") or "manual"}), 0o644)
        return True

    def replace_blocks(self, article_id: str, blocks: list) -> bool:
        """The one rewrite: an article read again (Refresh in the Aa sheet) gets its new blocks; everything else about
        it (id, url, title, when it was saved, where it came from) stays. False if it is not saved."""
        found = self.get(article_id)
        if found is None:
            return False
        jsonfile.write(self._path(article_id), dict({k: found[k] for k in ("id", "url", "title", "site", "saved", "from")}, blocks=blocks), 0o644)
        return True

    def remove(self, article_id: str) -> None:
        if is_id(article_id):
            try:
                os.remove(self._path(article_id))
            except OSError:
                pass
            self._heads.forget(article_id)
