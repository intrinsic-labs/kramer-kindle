"""The Notes app's notes, read-only: Markdown files directly in one folder
(`NOTES_DIR`, `/mnt/us/notes` on the Kindle, as apps/notes/config.py has it).
The loom copies a note's words in to start a tree; it never writes, renames or
removes a note. Titles and order are the Notes app's (apps/notes/names.py and
library.py): the title is the first line with words, Markdown marks off; newest
first by modified time. Notes in Notes' own sub-folders are not offered."""
from __future__ import annotations

import os
import re
from typing import List

FOLDER = os.environ.get("NOTES_DIR", "/mnt/us/notes")
BIGGEST = 2 * 1024 * 1024        # what Notes itself reads of a note
LINE = 140                       # characters of the opening shown beside a title
HEAD = 8192                      # what the list reads of each note: enough for its title and first lines
BAD = re.compile(r'[\\/:*?"<>|\x00-\x1f]')     # what Notes cannot have in a file name


class NoteError(Exception):
    pass


def title(text: str) -> str:
    """A note's title, as Notes shows it: its first line with words, exactly as written, less an old
    note's leading "# " (apps/notes/names.py title)."""
    for line in str(text or "").split("\n"):
        words = line.strip()
        if words:
            return re.sub(r"^#\s+", "", words)[:120]
    return ""


def plain(name) -> bool:
    """Only a plain file name of a note: no folders, no dots at the front, nothing Notes would not name a file."""
    name = str(name or "")
    return bool(name) and name.endswith(".md") and not name.startswith(".") and name == name.strip() \
        and not BAD.search(name) and name not in (".md",)


def _path(name: str) -> str:
    if not plain(name):
        raise NoteError("That is not a note.")
    path = os.path.join(FOLDER, name)
    if os.path.islink(path) or not os.path.isfile(path):
        raise NoteError("That note is not here any more.")
    return path


def _text(path: str, most: int = BIGGEST) -> str:
    with open(path, "rb") as f:
        return f.read(most).decode("utf-8", errors="replace").replace("\r\n", "\n")


def listing() -> List[dict]:
    """Newest first: [{id, title, line}]. No folder, or no notes in it, is an empty list."""
    try:
        names = os.listdir(FOLDER)
    except OSError:
        return []
    found = []
    for name in names:
        try:
            path = _path(name)
            at = int(os.stat(path).st_mtime)
            text = _text(path, HEAD)
        except (NoteError, OSError):
            continue
        body = [l.strip() for l in text.split("\n") if l.strip()]
        found.append((at, {"id": name, "title": title(text) or "Untitled", "line": " ".join(body[1:4])[:LINE]}))
    found.sort(key=lambda f: (-f[0], f[1]["id"].lower()))
    return [row for _, row in found]


def read(name: str) -> str:
    """A note's words exactly as written (line ends made \\n, as Notes does)."""
    try:
        return _text(_path(name))
    except OSError:
        raise NoteError("That note could not be read.")
