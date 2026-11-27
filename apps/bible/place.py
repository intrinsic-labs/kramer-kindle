"""Where he is reading, the places he jumped between, and how the text looks:
place.json beside the marks. Written on every page turn, so it is small.

  {"at": "JHN.3.16", "recent": ["PSA.23.1", ...], "bookmarks": ["ROM.8.28", null],
   "prefs": {"size": "m", "face": "cardo", "xr": false, "vn": true}}

`vn` is whether the verse numbers show; a bookmark is a verse or null (not set)."""
from __future__ import annotations

import threading
from typing import List

from . import jsonfile, refs

START = "GEN.1.1"
RECENT = 8
BOOKMARKS = 2
CHOICES = {"size": ("s", "m", "l", "xl"), "face": ("cardo", "bookerly"), "xr": (False, True), "vn": (False, True)}
FLAGS = ("xr", "vn")
DEFAULTS = {"size": "m", "face": "cardo", "xr": False, "vn": True}


class Place:
    def __init__(self, path: str):
        self.path, self.one = path, threading.Lock()

    def read(self) -> dict:
        kept = jsonfile.read(self.path, {})
        kept = kept if isinstance(kept, dict) else {}
        prefs = dict(DEFAULTS)
        for name, value in (kept.get("prefs") or {}).items():
            if name in CHOICES and value in CHOICES[name]:
                prefs[name] = value
        recent = [r for r in kept.get("recent") or [] if refs.parse(r)][:RECENT]
        saved = list(kept.get("bookmarks") or [])[:BOOKMARKS]
        saved = [r if isinstance(r, str) and refs.parse(r) else None for r in saved]
        saved += [None] * (BOOKMARKS - len(saved))
        return {"at": kept.get("at") if refs.parse(kept.get("at")) else START, "recent": recent,
                "bookmarks": saved, "prefs": prefs}

    def go(self, ref: str, jump: bool = False) -> dict:
        """He is at `ref` now. A jump (from the book grid, a list, a cross-reference)
        puts the place he left and the one he went to at the top of the recent ones."""
        place = refs.parse(ref)
        if not place:
            raise ValueError("not a verse: %r" % (ref,))
        with self.one:
            kept = self.read()
            if jump:
                kept["recent"] = _recent([refs.name(place), kept["at"]] + kept["recent"])
            kept["at"] = refs.name(place)
            jsonfile.write(self.path, kept)
            return kept

    def prefer(self, body: dict) -> dict:
        with self.one:
            kept = self.read()
            for name, allowed in CHOICES.items():
                value = bool(body[name]) if name in FLAGS and name in body else body.get(name)
                if name in body and value in allowed:
                    kept["prefs"][name] = value
            jsonfile.write(self.path, kept)
            return kept

    def bookmark(self, slot: int, ref: str) -> dict:
        """Bookmark number `slot` (1 or 2) is now at `ref`; an empty `ref` clears it."""
        if slot not in range(1, BOOKMARKS + 1):
            raise ValueError("no such bookmark: %r" % (slot,))
        place = refs.parse(ref) if ref else None
        if ref and not place:
            raise ValueError("not a verse: %r" % (ref,))
        with self.one:
            kept = self.read()
            kept["bookmarks"][slot - 1] = refs.name(place) if place else None
            jsonfile.write(self.path, kept)
            return kept


def _recent(places: List[str]) -> List[str]:
    """One entry per chapter, newest first."""
    out, seen = [], set()
    for ref in places:
        chapter = ref.rsplit(".", 1)[0]
        if chapter not in seen:
            seen.add(chapter)
            out.append(ref)
    return out[:RECENT]
