"""Reads a book's text pages into chapters of blocks. A block is a paragraph,
a line of poetry or a heading; its items are runs of text tagged with the
verse they belong to, verse numbers, and footnote and cross-reference marks.

The ePub marks a verse's start with an id vBBCCCVVV (on the paragraph or on
the verse number) and a chapter's with a chapter number; text before the first
mark of a paragraph continues the verse before it. Headings and psalm titles
carry no verse: each belongs to the chapter of the verse that follows it."""
from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple

VID = re.compile(r"^v(\d\d)(\d\d\d)(\d\d\d)$")
SPACE = re.compile(r"[ \t\r\n]+")

# A paragraph's class in the ePub -> its kind on the Kindle ("s": space above).
TITLES = {"heading": "h", "psalm-title": "pt", "psalm-book": "pb", "psalm-acrostic-title": "pa",
          "speaker": "sp", "textual-note": "tn"}
PARAS = {"normal": "p", "no-indent": "n", "line": "l", "line-indent": "l2", "line-indent2": "l3",
         "line-group": "l s", "line-group-after-heading": "l", "line-space": "p s",
         "no-indent-line-space": "n s", "declares": "dc", "psalm-doxology": "dx"}
STYLES = {"smallcap": "sc", "selah": "sl", "divine-name": "dn"}
SKIPPED = ("book-name", "crossref", "footnote", "verse-num", "chapter-num")

Item = tuple      # ("t", text, chapter, verse, style) | ("vn", c, v) | ("f", key, c, v) | ("x", key, c, v)


class Block:
    def __init__(self, kind: str, title: bool):
        self.kind, self.title, self.items = kind, title, []      # type: str, bool, List[Item]

    def chapters(self) -> List[int]:
        return [it[2] if it[0] == "t" else it[1] if it[0] == "vn" else it[2] for it in self.items]


class TextParser(HTMLParser):
    def __init__(self, book: int):
        super().__init__(convert_charrefs=True)
        self.book = book
        self.c, self.v = 0, 0                 # the verse being read
        self.block: Optional[Block] = None
        self.spans: List[str] = []            # classes of the open spans
        self.number = ""                      # the digits of a verse or chapter number being read
        self.in_h2 = False
        self.blocks: List[Block] = []

    # -- where we are
    def _at(self, ident: str) -> None:
        m = VID.match(ident or "")
        if m and int(m.group(1)) == self.book:
            self.c, self.v = int(m.group(2)), int(m.group(3))

    def _skipping(self) -> bool:
        return any(s in SKIPPED for s in self.spans)

    def _add(self, item: Item) -> None:
        if self.block is not None:
            self.block.items.append(item)

    # -- the parser's calls
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").strip()
        if tag == "h2":
            self.in_h2 = True
        elif tag == "p":
            self._end_block()
            self._at(a.get("id", ""))
            self.block = Block(TITLES.get(cls) or PARAS.get(cls, "p"), cls in TITLES)
        elif tag == "span":
            self._at(a.get("id", ""))
            self.spans.append(cls)
            if cls in ("verse-num", "chapter-num"):
                self.number = ""
        elif tag == "a" and self.spans:
            href = a.get("href") or ""
            key = href.split("#", 1)[1] if "#" in href else ""
            if self.spans[-1] == "footnote" and key:
                self._add(("f", key, self.c, self.v))
            elif self.spans[-1] == "crossref" and key:
                self._add(("x", key, self.c, self.v))

    def handle_endtag(self, tag):
        if tag == "h2":
            self.in_h2 = False
        elif tag == "p":
            self._end_block()
        elif tag == "span" and self.spans:
            cls = self.spans.pop()
            digits = self.number.strip()
            if cls == "chapter-num" and digits.isdigit():
                self.c, self.v = int(digits), 1
                self._add(("vn", self.c, 1))
            elif cls == "verse-num" and digits.isdigit():
                self.v = int(digits)
                self._add(("vn", self.c, self.v))

    def handle_data(self, data):
        if self.in_h2 or self.block is None:
            return
        if self.spans and self.spans[-1] in ("verse-num", "chapter-num"):
            self.number += data
            return
        if self._skipping():
            return
        style = ""
        for s in reversed(self.spans):
            if s in STYLES:
                style = STYLES[s]
                break
        text = SPACE.sub(" ", data)
        if text:
            self._add(("t", text, self.c, self.v, style))

    def _end_block(self) -> None:
        if self.block is not None and self.block.items:
            self.blocks.append(self.block)
        self.block = None

    def close(self):
        super().close()
        self._end_block()


def chapters(book: int, pages: List[str]) -> Dict[int, List[Block]]:
    """{chapter: [Block]} for one book's text pages, in order."""
    parser = TextParser(book)
    for page in pages:
        parser.feed(page)
    parser.close()
    out: Dict[int, List[Block]] = {}
    waiting: List[Block] = []           # headings, until the chapter of the verse after them is known
    for block in parser.blocks:
        if block.title:
            waiting.append(block)
            continue
        for chapter, part in _split(block):
            if chapter <= 0:
                continue
            out.setdefault(chapter, []).extend(waiting)
            waiting = []
            out[chapter].append(part)
    if waiting and out:
        out[max(out)].extend(waiting)
    for blocks in out.values():
        for block in blocks:
            _trim(block)
    return out


def _split(block: Block) -> List[Tuple[int, Block]]:
    """A paragraph that runs over a chapter's start is cut there."""
    parts: List[Tuple[int, Block]] = []
    for item, chapter in zip(block.items, block.chapters()):
        if not parts or parts[-1][0] != chapter:
            parts.append((chapter, Block(block.kind, False)))
        parts[-1][1].items.append(item)
    return parts


def _trim(block: Block) -> None:
    """No space at a block's ends or straight after a verse number."""
    items = block.items
    lead = True                          # nothing but numbers and marks since the block or verse began
    for i, it in enumerate(items):
        if it[0] == "vn":
            lead = True
        elif it[0] == "t":
            if lead:
                items[i] = ("t", it[1].lstrip()) + it[2:]
            lead = lead and not items[i][1]
    for i in range(len(items) - 1, -1, -1):
        if items[i][0] == "t":
            items[i] = ("t", items[i][1].rstrip()) + items[i][2:]
            break
    block.items = [it for it in items if it[0] != "t" or it[1]]
