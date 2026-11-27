"""A note as pages of plain words for the reading view: its title (the first line, larger by
position only) and then the rest as paragraphs, every character as it was written. The page
shows whole blocks and pages between them, so a long paragraph is cut at sentence ends."""
from __future__ import annotations

from typing import List

from .names import title

PIECE = 600


def _pieces(text: str) -> List[str]:
    out, rest = [], text
    while len(rest) > PIECE:
        cut = rest.rfind(". ", 0, PIECE)
        cut = cut + 1 if cut > PIECE // 3 else rest.rfind(" ", 0, PIECE)
        cut = cut if cut > 0 else PIECE
        out.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    return out + ([rest] if rest else [])


def blocks(text: str) -> List[dict]:
    """[{"k": "title"|"p", "x": plain text}]: the title, then a block per paragraph (lines kept)."""
    lines = str(text or "").replace("\r\n", "\n").split("\n")
    out: List[dict] = []
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first is None:
        return out
    out.append({"k": "title", "x": title(lines[first])})
    para: List[str] = []

    def flush() -> None:
        if para:
            for piece in _pieces("\n".join(para)):
                out.append({"k": "p", "x": piece})
        del para[:]

    for line in lines[first + 1:]:
        if line.strip():
            para.append(line.rstrip())
        else:
            flush()
    flush()
    return out
