"""HTML to a small tree, with html.parser. Scripts, styles and the like never
get in; <title> and <meta> are kept aside. Sloppy markup (unclosed <p> and
<li>, stray end tags) is tolerated; nesting is capped so a hostile page can't
blow the stack."""
from __future__ import annotations

from html.parser import HTMLParser
from typing import Dict, List, Optional

VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())
SKIPPED = frozenset("script style noscript template svg iframe canvas audio video object select textarea button dialog".split())
CLOSES_P = frozenset("p div ul ol dl li h1 h2 h3 h4 h5 h6 pre table blockquote section article aside header footer nav form hr figure".split())
MAX_DEPTH = 150


class Node:
    __slots__ = ("tag", "attrs", "kids", "parent", "depth", "tlen", "llen")

    def __init__(self, tag: str, attrs: dict, parent: Optional["Node"]):
        self.tag, self.attrs, self.kids, self.parent = tag, attrs, [], parent
        self.depth = parent.depth + 1 if parent else 0
        self.tlen = self.llen = 0


class Doc:
    def __init__(self):
        self.root = Node("#root", {}, None)
        self.body: Optional[Node] = None
        self.title = ""
        self.meta: Dict[str, str] = {}


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.doc = Doc()
        self.cur = self.doc.root
        self.skip, self.skip_depth = "", 0
        self.in_title = False
        self.title_parts: List[str] = []

    def _imply(self, tag: str) -> None:
        """Close what this start tag closes by HTML's own rules (the common ones)."""
        if tag == "p" or tag in CLOSES_P:
            if self.cur.tag == "p":
                self.cur = self.cur.parent
        stops = {"li": ("ul", "ol", "menu"), "dt": ("dl",), "dd": ("dl",), "td": ("tr", "table"), "th": ("tr", "table"), "tr": ("table",)}
        closes = {"li": ("li",), "dt": ("dt", "dd"), "dd": ("dt", "dd"), "td": ("td", "th"), "th": ("td", "th"), "tr": ("tr",)}
        if tag in stops:
            n = self.cur
            while n is not None and n.tag not in stops[tag]:
                if n.tag in closes[tag]:
                    self.cur = n.parent
                    break
                n = n.parent

    def handle_starttag(self, tag, attrs):
        if self.skip:
            if tag == self.skip and tag not in VOID:
                self.skip_depth += 1
            return
        if tag in SKIPPED:
            if tag not in VOID:
                self.skip, self.skip_depth = tag, 1
            return
        if tag == "title":
            self.in_title = True
            return
        if tag == "meta":
            a = dict(attrs)
            key = a.get("property") or a.get("name") or ""
            if key and a.get("content") is not None:
                self.doc.meta.setdefault(key.lower(), a["content"])
            if a.get("charset"):
                self.doc.meta.setdefault("charset", a["charset"])
            return
        self._imply(tag)
        node = Node(tag, {k: (v or "") for k, v in attrs}, self.cur)
        self.cur.kids.append(node)
        if tag not in VOID and node.depth < MAX_DEPTH:
            self.cur = node
        if tag == "body" and self.doc.body is None:
            self.doc.body = node

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip:
                self.skip_depth -= 1
                if self.skip_depth <= 0:
                    self.skip = ""
            return
        if tag == "title":
            self.in_title = False
            return
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_title:
            self.title_parts.append(data)
        elif data:
            self.cur.kids.append(data)


def parse(text: str) -> Doc:
    builder = _Builder()
    builder.feed(text)
    builder.close()
    doc = builder.doc
    doc.title = " ".join("".join(builder.title_parts).split())
    return doc


def measure(node: Node) -> None:
    """tlen: characters of text below; llen: how many of them are links."""
    node.tlen = node.llen = 0
    for kid in node.kids:
        if isinstance(kid, str):
            node.tlen += len(kid.strip())
        else:
            measure(kid)
            node.tlen += kid.tlen
            node.llen += kid.llen
    if node.tag == "a":
        node.llen = node.tlen


def elements(node: Node):
    for kid in node.kids:
        if not isinstance(kid, str):
            yield kid
            for deeper in elements(kid):
                yield deeper
