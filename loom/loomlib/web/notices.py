"""An error as the page shows it: a box with a heading and the words, which
stays until it is dismissed. Each has a number, so the page can tell a new one
from the one it is already showing."""
from __future__ import annotations

import itertools

from ..engines import EngineError

_count = itertools.count(1)


def plain(title: str, text: str) -> dict:
    return {"n": next(_count), "title": title, "text": text}


def of(err: EngineError) -> dict:
    return plain(err.title or "Could not write", str(err))
