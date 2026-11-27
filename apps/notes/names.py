"""File and folder names the Kindle's storage (FAT) can hold, made from what
he typed: a note's file is its title, a folder's name is as he wrote it."""
from __future__ import annotations

import re

BAD = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
LONGEST = 60
TRASH = ".trash"


def clean(text: str, otherwise: str = "Untitled") -> str:
    name = re.sub(r"\s+", " ", BAD.sub(" ", str(text or ""))).strip(" .")[:LONGEST].strip(" .")
    return name or otherwise


def title(text: str) -> str:
    """What a note is called on screen: its first line with words, exactly as written. Only an old
    note's leading "# " is left off (display only; the stored text is never touched). "##", "**",
    "- [ ]" and the rest show as the characters they are."""
    for line in str(text or "").split("\n"):
        words = line.strip()
        if words:
            return re.sub(r"^#\s+", "", words)[:120]
    return ""


def file_title(text: str) -> str:
    """What a note's file is called: the first line with words, less the marks older notes carry, so
    saving an old note never renames its file."""
    for line in str(text or "").split("\n"):
        words = re.sub(r"^#{1,6}\s+", "", line.strip())
        words = re.sub(r"(\*\*|__|`)", "", words).strip()
        if words:
            return words[:120]
    return ""


def safe_id(note_id) -> str:
    """`Folder/Title.md` or `Title.md`, each part a name `clean` could have made; '' when it is not."""
    parts = str(note_id or "").split("/")
    if not 1 <= len(parts) <= 2 or not parts[-1].endswith(".md"):
        return ""
    for part in parts:
        if not part or part.startswith(".") or BAD.search(part) or part != part.strip():
            return ""
    return "/".join(parts)


def safe_folder(name) -> str:
    name = str(name or "")
    return name if name and name == clean(name, "") and not name.startswith(".") else ""
