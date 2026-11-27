"""One chapter as the Kindle draws it: a string of HTML made only of our own
tags with every word escaped, so the page sets it in one go, plus its
footnotes and cross-references in the order their marks appear.

  <p class="KIND"><span class="v16"><b class="vn">16</b>words <sup class="f">1</sup></span></p>

A verse's words are in <span class="vN"> (one or more, as it runs over lines);
footnote marks are <sup class="f"> numbered from 1 in the chapter, cross-reference
letters <sup class="x">, the n-th mark matching the n-th entry of "f" / "x"."""
from __future__ import annotations

from html import escape
from typing import Dict, List

from .text import Block


def esc(text: str) -> str:
    return escape(text, quote=True)


def chapter(code: str, number: int, blocks: List[Block], notes: Dict[str, str], refs: Dict[str, list]) -> dict:
    html: List[str] = []
    feet: List[list] = []      # [verse, note html]
    xs: List[list] = []        # [verse, letter, parts]
    verses = 0
    for block in blocks:
        html.append('<p class="%s">' % block.kind)
        open_verse = 0
        for it in block.items:
            verse = 0 if block.title else (it[3] if it[0] in ("t", "f", "x") else it[2])
            if verse != open_verse:
                if open_verse:
                    html.append("</span>")
                if verse:
                    html.append('<span class="v%d">' % verse)
                open_verse = verse
            kind = it[0]
            if kind == "t":
                text = esc(it[1])
                html.append('<span class="%s">%s</span>' % (it[4], text) if it[4] else text)
            elif kind == "vn":
                verses = max(verses, it[2])
                html.append('<b class="vn">%d</b>' % it[2])
            elif kind == "f" and it[1] in notes:
                feet.append([it[3], notes[it[1]]])
                html.append('<sup class="f">%d</sup>' % len(feet))
            elif kind == "x" and refs.get(it[1]):
                xs.append([it[3], it[1].rsplit(".", 1)[-1], refs[it[1]]])
                html.append('<sup class="x">%s</sup>' % esc(xs[-1][1]))
        if open_verse:
            html.append("</span>")
        html.append("</p>")
    return {"b": code, "c": number, "n": verses, "html": "".join(html), "f": feet, "x": xs}
