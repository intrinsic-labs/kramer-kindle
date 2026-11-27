"""The chosen element to blocks: h (heading), p, li, code, table (p and li may say "more": true when the next block goes on with the same paragraph). Inline markup is
flattened; block tags end the current run of text. A table that is data (see
tables.py) stays one block: {"k": "table", "t": its words in one line, "head": [cells], "rows": [[cells]]}."""
from __future__ import annotations

from typing import List

from .tables import read_table
from .text import code_line, pieces, plain
from .tree import Node

HEADINGS = frozenset(("h1", "h2", "h3", "h4", "h5", "h6"))
BLOCKS = frozenset("""p div section article main header ul ol li dl dt dd table thead tbody tfoot tr td th
  blockquote figure figcaption address details summary hr body center fieldset caption""".split())
NOISE = frozenset(("share", "tweet", "facebook", "twitter", "linkedin", "email", "print", "advertisement", "subscribe",
                   "sign in", "menu", "skip to content", "reddit", "copy link", "read more", "listen", "comments"))
MAX_BLOCKS = 1500
MAX_CHARS = 150000
MAX_CODE_LINES = 80
CUT = "[The reader stops here: the page is longer than it keeps.]"


class _Walker:
    def __init__(self):
        self.out: List[dict] = []
        self.parts: List[str] = []
        self.links = 0
        self.in_link = 0
        self.kind = ["p"]
        self.chars = 0
        self.full = False

    def _add(self, kind: str, text: str, **more) -> None:
        if self.full:
            return
        if len(self.out) >= MAX_BLOCKS or self.chars >= MAX_CHARS:
            self.full = True
            self.out.append({"k": "p", "t": CUT})
            return
        self.out.append(dict({"k": kind, "t": text}, **more))
        self.chars += len(text)

    def flush(self) -> None:
        text, links = plain("".join(self.parts)), self.links
        self.parts, self.links = [], 0
        if not text or not any(c.isalnum() for c in text) or text.lower().strip(" .:|") in NOISE:
            return
        if self.kind[-1] == "p" and len(text) < 60 and links > 0.8 * len(text):
            return                                  # a lone link: "Share", "Next post"
        parts = pieces(text)
        for n, piece in enumerate(parts):
            if not (self.out and self.out[-1].get("k") == self.kind[-1] and self.out[-1]["t"] == piece):
                # "more": the paragraph goes on in the next block, so no paragraph space between them
                self._add(self.kind[-1], piece, **({"more": True} if n < len(parts) - 1 else {}))

    def code(self, node: Node) -> None:
        lines = _text_of(node).split("\n")
        lines = [code_line(line) for line in lines]
        while lines and not lines[-1]:
            lines.pop()
        while lines and not lines[0]:
            lines.pop(0)
        kept, gap = [], False
        for line in lines:
            if line or not gap:
                kept.append(line)
            gap = not line
        for line in kept[:MAX_CODE_LINES]:
            self._add("code", line)
        if len(kept) > MAX_CODE_LINES:
            self._add("code", "...")

    def table(self, node: Node) -> bool:
        """True when the table became a block; False leaves it to be read as running text (a layout table)."""
        found = read_table(node, _text_of)
        if found is None:
            return False
        self.flush()
        flat = " ".join(c for row in ([found["head"]] if found["head"] else []) + found["rows"] for c in row if c)
        self._add("table", flat, head=found["head"], rows=found["rows"])
        return True

    def walk(self, node: Node) -> None:
        broke = False                 # the last thing here was a <br>: a second one is a paragraph break
        for kid in node.kids:
            if isinstance(kid, str):
                if kid.strip():
                    broke = False
                self.parts.append(kid)
                if self.in_link:
                    self.links += len(kid.strip())
                continue
            tag = kid.tag
            if tag != "br":
                broke = False
            if tag in HEADINGS:
                self.flush()
                self.kind.append("h")
                self.walk(kid)
                self.flush()
                self.kind.pop()
            elif tag == "pre":
                self.flush()
                self.code(kid)
            elif tag == "br":
                if broke:
                    self.flush()
                self.parts.append(" ")
                broke = True
                continue
            elif tag == "li":
                self.flush()
                self.kind.append("li")
                self.walk(kid)
                self.flush()
                self.kind.pop()
            elif tag == "table" and self.table(kid):
                pass
            elif tag in BLOCKS:
                self.flush()
                self.walk(kid)
                self.flush()
            elif tag == "a":
                self.in_link += 1
                self.walk(kid)
                self.in_link -= 1
            else:
                self.walk(kid)


def _text_of(node: Node) -> str:
    out: List[str] = []
    for kid in node.kids:
        if isinstance(kid, str):
            out.append(kid)
        elif kid.tag == "br":
            out.append("\n")
        else:
            inner = _text_of(kid)
            out.append(inner + ("\n" if kid.tag in ("div", "p", "tr", "li") and not inner.endswith("\n") else ""))
    return "".join(out)


def to_blocks(root: Node) -> List[dict]:
    walker = _Walker()
    walker.walk(root)
    walker.flush()
    return walker.out
