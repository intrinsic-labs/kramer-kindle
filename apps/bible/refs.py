"""A place in the Bible as the page and the files name it: "JHN.3.16" (book
code, chapter, verse), checked against the canon; and the chapters either side
of one, across the books."""
from __future__ import annotations

from typing import Optional, Tuple

from . import canon

Ref = Tuple[str, int, int]


def parse(text) -> Optional[Ref]:
    parts = str(text or "").split(".")
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        return None
    return check(parts[0], int(parts[1]), int(parts[2]))


def check(code, chapter, verse=1) -> Optional[Ref]:
    try:
        chapter, verse = int(chapter), int(verse)
    except (TypeError, ValueError):
        return None
    if not 1 <= chapter <= canon.chapters(str(code)) or not 1 <= verse <= 200:
        return None
    return str(code), chapter, verse


def name(ref: Ref) -> str:
    return "%s.%d.%d" % ref


def step(code: str, chapter: int, by: int) -> Optional[Tuple[str, int]]:
    """The chapter `by` (1 or -1) from this one, into the next or last book; None past either end."""
    i = canon.CODES[code]
    chapter += by
    if chapter < 1:
        if i == 0:
            return None
        i -= 1
        chapter = canon.BOOKS[i][3]
    elif chapter > canon.BOOKS[i][3]:
        if i == len(canon.BOOKS) - 1:
            return None
        i, chapter = i + 1, 1
    return canon.BOOKS[i][0], chapter
