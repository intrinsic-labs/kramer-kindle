"""Markdown (or plain text) to blocks, for a page served as text/plain or text/markdown, or a .md address.
Not a renderer: headings, paragraphs, lists, fenced code, quotes and GFM pipe tables become the same blocks
the HTML walker makes (see blocks.py); inline marks are flattened to their words."""
from __future__ import annotations

import re
from typing import List, Optional

from .pipes import read_table
from .text import code_line, pieces, plain

MAX_BLOCKS = 1500
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
ITEM = re.compile(r"^\s*(?:[-*+]|\d{1,9}[.)])\s+(.*)$")
FENCE = re.compile(r"^\s*(```|~~~)")
RULE = re.compile(r"^ {0,3}([-*_])(?:\s*\1){2,}\s*$")


def inline(text: str) -> str:
    """Links, images, emphasis and code spans down to their words."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"`+([^`]*)`+", r"\1", text)
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)
    text = re.sub(r"(?<![\w*])([*_])(?=\S)(.+?)(?<=\S)\1(?![\w*])", r"\2", text)
    text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|])", r"\1", text)
    return plain(text)


def _para(out: List[dict], kind: str, text: str) -> None:
    text = inline(text)
    if not text or not any(c.isalnum() for c in text):
        return
    parts = pieces(text)
    for n, piece in enumerate(parts):
        out.append(dict({"k": kind, "t": piece}, **({"more": True} if n < len(parts) - 1 else {})))


def to_blocks(text: str) -> List[dict]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: List[dict] = []
    run: List[str] = []
    i = 0

    def flush(kind: str = "p") -> None:
        if run:
            _para(out, kind, " ".join(s.strip() for s in run))
            del run[:]

    while i < len(lines) and len(out) < MAX_BLOCKS:
        line = lines[i]
        fence = FENCE.match(line)
        heading = HEADING.match(line)
        item = ITEM.match(line)
        if fence:
            flush()
            i += 1
            while i < len(lines) and not lines[i].lstrip().startswith(fence.group(1)):
                out.append({"k": "code", "t": code_line(lines[i])})
                i += 1
            i += 1
            while out and out[-1]["k"] == "code" and not out[-1]["t"]:
                out.pop()
            continue
        found = read_table(lines, i, inline)
        if found:
            flush()
            out.append(found[0])
            i = found[1]
            continue
        if heading:
            flush()
            _para(out, "h", heading.group(2))
        elif not line.strip() or RULE.match(line):
            flush()
        elif item:
            flush()
            _para(out, "li", item.group(1))
        else:
            run.append(re.sub(r"^\s*>\s?", "", line))
        i += 1
    flush()
    return out


def title_of(blocks: List[dict], url: str) -> Optional[str]:
    """The first heading, which the screen then shows as the title instead of in the text."""
    return blocks[0]["t"] if blocks and blocks[0]["k"] == "h" else None
