"""bin/bible-build <epub> <outdir>: builds, says what it made, and stops
with an error (writing nothing) if the ePub does not match the canon."""
from __future__ import annotations

import sys

from .convert import convert
from .epub import EpubError
from .write import write


def main(argv) -> int:
    force = "--force" in argv
    args = [a for a in argv if a != "--force"]
    if len(args) != 2:
        print("usage: bible-build <epub> <outdir> [--force]", file=sys.stderr)
        return 2
    try:
        books, index, problems = convert(args[0])
    except EpubError as err:
        print("bible-build: %s" % err, file=sys.stderr)
        return 1
    for p in problems:
        print("problem: %s" % p, file=sys.stderr)
    if problems and not force:
        print("bible-build: nothing written (--force writes anyway)", file=sys.stderr)
        return 1
    done = write(args[1], books, index)
    print("%d books, %d chapters, %d verses (%d verse numbers left out by the text: %s): %d files, %.1f MB in %s/text" % (
        len(books), index["chapters"], index["verses"], len(index["omitted"]), " ".join(index["omitted"]) or "none",
        done["files"], done["bytes"] / 1e6, args[1]))
    return 0
