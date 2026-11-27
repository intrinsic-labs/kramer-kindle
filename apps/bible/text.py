"""The built text on this Kindle (bin/bible-build, bin/bible-put): one JSON
file per chapter, handed to the page as it is, never parsed here except for
the few words a list of highlights shows."""
from __future__ import annotations

import json
import os
from typing import Optional

from . import refs
from .plain import verse_text


class Text:
    def __init__(self, root: str):
        self.root = root

    def installed(self) -> bool:
        return os.path.isfile(os.path.join(self.root, "index.json"))

    def raw(self, code: str, chapter: int) -> Optional[bytes]:
        """The chapter's file as stored, or None (no such chapter, or no text yet)."""
        if not refs.check(code, chapter):
            return None
        try:
            with open(os.path.join(self.root, code, "%d.json" % chapter), "rb") as f:
                return f.read()
        except OSError:
            return None

    def chapter(self, code: str, chapter: int) -> Optional[dict]:
        body = self.raw(code, chapter)
        try:
            return json.loads(body) if body else None
        except ValueError:
            return None

    def words(self, code: str, chapter: int, verse: int, most: int = 160) -> str:
        """The verse as plain words, cut at `most` characters."""
        data = self.chapter(code, chapter)
        words = verse_text(data["html"], verse) if data else ""
        return words if len(words) <= most else words[:most].rsplit(" ", 1)[0] + "…"
