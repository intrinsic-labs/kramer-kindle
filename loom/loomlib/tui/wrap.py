"""Word-wrapping that remembers where each line came from in the text, so the
screen can show the current node in bold and the story before it plain."""
from __future__ import annotations

from typing import List, Tuple

Line = Tuple[int, str]  # (offset of the line's first character, the line)


def wrap(text: str, width: int) -> List[Line]:
    lines: List[Line] = []
    offset = 0
    for paragraph in text.split("\n"):
        start = 0
        while len(paragraph) - start > width:
            cut = paragraph.rfind(" ", start, start + width + 1)
            if cut <= start:
                cut = start + width          # one very long word: split it
                lines.append((offset + start, paragraph[start:cut]))
                start = cut
            else:
                lines.append((offset + start, paragraph[start:cut]))
                start = cut + 1              # the space itself is dropped
        lines.append((offset + start, paragraph[start:]))
        offset += len(paragraph) + 1
    return lines
