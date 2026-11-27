"""The whole build: every book of the ePub into chapters, checked against the
canon (66 books, each with its chapters, verses numbered from 1 without gaps)."""
from __future__ import annotations

import time
from typing import Dict, List, Tuple

from .. import canon
from . import notes, render, text
from .epub import Epub

CODES = [b[0] for b in canon.BOOKS]


def convert(path: str) -> Tuple[Dict[str, Dict[int, dict]], dict, List[str]]:
    """(chapters by book, index, problems). A problem is a book or chapter that
    does not match the canon; the caller decides whether that stops the build.
    Verse numbers a translation leaves out (the ESV footnotes 16 of them) are
    not problems: they are listed in the index as "omitted"."""
    epub = Epub(path)
    problems: List[str] = []
    omitted: List[str] = []
    books: Dict[str, Dict[int, dict]] = {}
    index_books = []
    numbers = epub.books()
    if numbers != list(range(1, 67)):
        problems.append("books found: %d (expected the 66, numbered 1-66)" % len(numbers))
    for n in numbers:
        if not 1 <= n <= len(CODES):
            continue
        code, name, short, want = canon.BOOKS[n - 1]
        feet = notes.footnotes(epub.pages(n, "footnotes"))
        refs = notes.crossrefs(epub.pages(n, "crossrefs"), CODES)
        chapters = text.chapters(n, epub.pages(n, "text"))
        books[code] = {c: render.chapter(code, c, blocks, feet, refs) for c, blocks in sorted(chapters.items())}
        if sorted(chapters) != list(range(1, want + 1)):
            problems.append("%s: chapters %s, expected 1-%d" % (code, _span(sorted(chapters)), want))
        verses = []
        for c, data in sorted(books[code].items()):
            gaps = _gaps(data["html"], data["n"])
            omitted.extend("%s.%d.%d" % (code, c, v) for v in gaps)
            verses.append(data["n"])
        index_books.append({"b": code, "name": name, "short": short, "chapters": len(chapters), "verses": verses})
    index = {"books": index_books, "built": int(time.time()),
             "chapters": sum(len(b) for b in books.values()),
             "verses": sum(sum(b["verses"]) for b in index_books) - len(omitted), "omitted": omitted}
    return books, index, problems


def _gaps(html: str, last: int) -> List[int]:
    return [v for v in range(1, last + 1) if '<span class="v%d">' % v not in html]


def _span(numbers: List[int]) -> str:
    return "%d-%d (%d)" % (numbers[0], numbers[-1], len(numbers)) if numbers else "none"
