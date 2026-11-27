"""Which copy of a key the shelf keeps, judged by when its read began.

Every read of a key (the page's own, the worker's, a copy loaded from disk) takes a tick of one clock as it begins. A
drop or a kept copy marks the key: a drop with the tick it lands at, a kept copy with the tick its read began at. A copy
is kept only if its read began after the key's mark: after the last drop, and after the read whose copy is held,
whichever of overlapping reads finishes first.

A mark matters only to a read already out when it was made: a read that begins later takes a later tick. So a key's
mark is kept only while a read of it is out, and forgotten with the last; the marks stay as few as the reads out,
however many keys pass through in a day. The clock never goes back, so a forgotten mark can't be mistaken for an old one.

Not locked: the shelf calls it under its own lock.
"""
from __future__ import annotations

import itertools


class Marks:
    def __init__(self):
        self._clock = itertools.count(1)
        self._out: dict = {}     # key -> reads of it out now
        self._mark: dict = {}    # key -> tick of its last drop or kept copy, only while a read of it is out

    def begin(self, key: str) -> int:
        self._out[key] = self._out.get(key, 0) + 1
        return next(self._clock)

    def end(self, key: str) -> None:
        left = self._out.pop(key) - 1
        if left:
            self._out[key] = left
        else:
            self._mark.pop(key, None)

    def current(self, key: str, tick: int) -> bool:
        """Whether a read begun at `tick` began after the key's last drop and after the read whose copy is held."""
        return self._mark.get(key, 0) < tick

    def kept(self, key: str, tick: int) -> None:
        if key in self._out:
            self._mark[key] = tick

    def dropped(self, key: str) -> None:
        if key in self._out:
            self._mark[key] = next(self._clock)
