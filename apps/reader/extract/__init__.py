"""Readable text from a web page (or a markdown file). HTML bytes and a URL in; out comes
{"title", "site", "blocks": [{"k": "h"|"p"|"li"|"code", "t": text}]}.
Pure standard library, so the same code runs on the Kindle and on the Mac.
Try it: python3 -m reader.extract <url>"""
from __future__ import annotations

import re

from ..errors import ReadError
from urllib.parse import urlsplit

from . import blocks as _blocks, markdown, meta, pick, prune, tree

MIN_CHARS = 100
TEXT_TYPES = ("text/plain", "text/markdown", "text/x-markdown")


def is_markdown(raw: bytes, url: str, kind: str) -> bool:
    """Text that is not HTML: served as plain text or markdown, or a .md address that is not a web page."""
    if raw.lstrip()[:1] == b"<" and re.search(rb"<(html|body|article|p|div)\b", raw[:4096], re.I):
        return False
    return kind in TEXT_TYPES or urlsplit(url).path.lower().endswith((".md", ".markdown"))


def decode(raw: bytes, header_charset: str = "") -> str:
    """The header's charset, else a BOM, else the page's own <meta>, else UTF-8, else Windows-1252."""
    if raw[:3] == b"\xef\xbb\xbf":
        return raw[3:].decode("utf-8", "replace")
    found = header_charset or ""
    if not found:
        m = re.search(rb"<meta[^>]+charset=[\"']?\s*([\w.:-]+)", raw[:4096], re.I)
        found = m.group(1).decode("ascii", "ignore") if m else ""
    for name in (found, "utf-8", "cp1252"):
        if not name:
            continue
        try:
            return raw.decode(name, "strict" if name != "cp1252" else "replace")
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", "replace")


def extract(raw: bytes, url: str, charset: str = "", min_chars: int = MIN_CHARS, kind: str = "") -> dict:
    """Raises ReadError (with a sentence for the screen) when there is no article to read."""
    if raw[:5] == b"%PDF-":
        raise ReadError("This is a PDF. The reader can't open PDFs yet.")
    if is_markdown(raw, url, kind):
        blocks = markdown.to_blocks(decode(raw, charset))
        site = meta.host(url)
        title = markdown.title_of(blocks, url) or (urlsplit(url).path.rsplit("/", 1)[-1] or site)
    else:
        doc = tree.parse(decode(raw, charset))
        prune.prune(doc.root)
        found = pick.choose(doc)
        site = meta.site_of(doc, url)
        title = meta.title_of(doc, url, site)
        blocks = _blocks.to_blocks(found)
    if blocks and blocks[0]["k"] == "h" and meta.same(blocks[0]["t"], title):
        blocks.pop(0)                         # the title is already the screen's heading
    if sum(len(b["t"]) for b in blocks) < min_chars:
        raise ReadError("There is no article text on this page that the reader can find. "
                        "It may be drawn by scripts, or sit behind a login.")
    return {"title": title, "site": site, "blocks": blocks}
