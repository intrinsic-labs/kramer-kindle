"""Words for a tree's first part that come from outside, kept to what a model
can use. The loom's longest context is the top rung of params.CONTEXT; words
before the last of that never reach a model, so a longer text is not carried
whole into the tree (and the page's every poll): its last stretch is, cut at a
line or word start. Whoever it came from is untouched."""
from __future__ import annotations

from typing import Tuple

from . import params

LONGEST = max(params.CONTEXT)


def fit(text: str) -> Tuple[str, bool]:
    """(the text to start with, whether it was cut)."""
    if len(text) <= LONGEST:
        return text, False
    tail = text[-LONGEST:]
    for mark in ("\n", " "):
        at = tail.find(mark)
        if 0 <= at < LONGEST // 4:
            return tail[at + 1:], True
    return tail, True
