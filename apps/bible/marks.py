"""His highlights and notes: one plain JSON file on the Kindle's storage
(marks.json beside the text, never inside it), written whole on every change.

  {"marks": {"JHN.3.16": {"h": true, "n": "his note", "at": 1763200000}}}

A verse with neither a highlight nor a note has no entry."""
from __future__ import annotations

import threading
import time
from typing import Dict, List, Optional

from . import canon, jsonfile, refs

NOTE_MOST = 4000


class MarkError(Exception):
    pass


class Marks:
    def __init__(self, path: str):
        self.path, self.one = path, threading.Lock()

    def all(self) -> Dict[str, dict]:
        kept = jsonfile.read(self.path, {})
        marks = kept.get("marks") if isinstance(kept, dict) else None
        return {k: v for k, v in (marks or {}).items() if refs.parse(k) and isinstance(v, dict)}

    def set(self, ref: str, highlight: Optional[bool] = None, note: Optional[str] = None) -> Dict[str, dict]:
        """Changes what is given (None: left as it is) and returns every mark."""
        place = refs.parse(ref)
        if not place:
            raise MarkError("That verse is not in the Bible.")
        if note is not None and len(note) > NOTE_MOST:
            raise MarkError("That note is too long (%d characters at most)." % NOTE_MOST)
        key = refs.name(place)
        with self.one:
            marks = self.all()
            mark = dict(marks.get(key) or {})
            if highlight is not None:
                mark["h"] = bool(highlight)
            if note is not None:
                mark["n"] = note.strip()
            if not mark.get("h"):
                mark.pop("h", None)
            if not mark.get("n"):
                mark.pop("n", None)
            mark.pop("at", None)
            if mark:
                mark["at"] = int(time.time())
                marks[key] = mark
            else:
                marks.pop(key, None)
            jsonfile.write(self.path, {"marks": marks}, indent=1)
            return marks

    def listed(self) -> List[dict]:
        """Every mark in Bible order: [{r, b, c, v, h, n}]."""
        out = []
        for key, mark in self.all().items():
            b, c, v = refs.parse(key)
            out.append({"r": key, "b": b, "c": c, "v": v, "h": bool(mark.get("h")), "n": mark.get("n", "")})
        out.sort(key=lambda m: (canon.CODES[m["b"]], m["c"], m["v"]))
        return out
