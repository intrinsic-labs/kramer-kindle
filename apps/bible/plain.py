"""A verse's words from a built chapter's HTML (build/render.py): the text in
its <span class="vN"> runs, without the verse number and the marks."""
from __future__ import annotations

import re
from html.parser import HTMLParser

SPACE = re.compile(r"\s+")


class _Words(HTMLParser):
    def __init__(self, verse: int):
        super().__init__(convert_charrefs=True)
        self.want = "v%d" % verse
        self.depth = 0          # open spans since the verse's run began (0: not in it)
        self.skip = 0           # inside a verse number or a mark
        self.out = []
        self.lines = 0

    def handle_starttag(self, tag, attrs):
        if self.depth:
            if tag == "span":
                self.depth += 1
            elif tag in ("b", "sup"):
                self.skip += 1
        elif tag == "span" and dict(attrs).get("class") == self.want:
            self.depth = 1
            if self.lines:
                self.out.append(" ")
            self.lines += 1

    def handle_endtag(self, tag):
        if not self.depth:
            return
        if tag == "span":
            self.depth -= 1
        elif tag in ("b", "sup") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if self.depth and not self.skip:
            self.out.append(data)


def verse_text(html: str, verse: int) -> str:
    p = _Words(verse)
    p.feed(html)
    p.close()
    return SPACE.sub(" ", "".join(p.out)).strip()
