"""What the page draws before the helper is up: two small scripts in the
page's own folder (a Kindle app can only load files from there), rewritten as
he reads. The launcher shows the page at once; it reads these and opens on the
page he left, while this helper is still starting.

  kept-text.js   var BIBLE_KEPT = {state, chapters: {"JHN.3": {...}, "JHN.2", "JHN.4"}}
                 rewritten when the chapter, a mark or a setting changes
  kept-place.js  var BIBLE_AT = {at: "JHN.3.16"}     rewritten on every page turn

Copies only: place.json and marks.json are what is kept."""
from __future__ import annotations

import json
import os
import threading
from typing import Callable, Optional

from . import refs
from .text import Text

TEXT_FILE, PLACE_FILE = "kept-text.js", "kept-place.js"


def _script(name: str, body: str) -> str:
    # U+2028/2029 end a line inside an old engine's string literal
    return "var %s = %s;\n" % (name, body.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def _put(path: str, text: str) -> None:
    part = path + ".part"
    with open(part, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(part, path)


class Kept:
    def __init__(self, folder: str, text: Text, state: Callable[[], dict]):
        self.folder, self.text, self.state = folder, text, state
        self.one = threading.Lock()
        self.chapter: Optional[str] = None      # the chapter kept-text.js was last written for

    def warm(self) -> None:
        """Refresh kept files on startup only if no page turn has already written them."""
        with self.one:
            if self.chapter is not None:
                return
            at = self.state()["at"]
            _put(os.path.join(self.folder, PLACE_FILE), _script("BIBLE_AT", json.dumps({"at": at})))
            self._text(at)

    def moved(self, at: str) -> None:
        """A page turn: the place always, the text only when the chapter changed."""
        with self.one:
            _put(os.path.join(self.folder, PLACE_FILE), _script("BIBLE_AT", json.dumps({"at": at})))
            if at.rsplit(".", 1)[0] != self.chapter:
                self._text(at)

    def changed(self) -> None:
        """A mark or a setting changed: the text file again, for the same place."""
        with self.one:
            self._text(self.state()["at"])

    def _text(self, at: str) -> None:
        place = refs.parse(at)
        if not place:
            return
        code, chapter, _ = place
        parts = []
        for spot in ((code, chapter), refs.step(code, chapter, -1), refs.step(code, chapter, 1)):
            body = self.text.raw(*spot) if spot else None
            if body:
                parts.append('"%s.%d":%s' % (spot[0], spot[1], body.decode("utf-8")))
        state = json.dumps(self.state(), ensure_ascii=False)
        _put(os.path.join(self.folder, TEXT_FILE),
             _script("BIBLE_KEPT", '{"state":%s,"chapters":{%s}}' % (state, ",".join(parts))))
        self.chapter = "%s.%d" % (code, chapter)
