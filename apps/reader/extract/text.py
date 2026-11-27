"""Text fit for the Kindle page: whitespace collapsed, marks its fonts lack
replaced or dropped, long paragraphs cut into pieces that fit a screen."""
from __future__ import annotations

import re
from typing import List

PIECE = 420      # characters; about nine lines on the page
MARKS = {"✅": "✓", "✔": "✓", "❌": "×", "⚠": "!", "→": "->", "←": "<-", "—": "-", "―": "-", "\u2010": "-", "\u2011": "-", "\u2012": "-",
         "☐": "[ ]", "☑": "[x]", " ": " ", " ": " ", " ": " ", " ": " ", " ": " "}
GAPS = dict.fromkeys(list(range(0x200B, 0x2010)) + [0xFEFF, 0xAD, 0x2028, 0x2029])
KEEP = "–‘’‚“”„…•′″€™✓×"


def _drawable(c: str) -> bool:
    o = ord(c)
    return (o >= 32 and o < 0x2000) or c in KEEP or 0x3000 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF


def _clean(text: str) -> str:
    for mark, word in MARKS.items():
        text = text.replace(mark, word)
    return "".join(c for c in text.translate(GAPS) if c == "\t" or c == "\n" or _drawable(c))


def plain(text) -> str:
    return re.sub(r"\s+", " ", _clean(str(text or ""))).strip()


def code_line(text: str, width: int = 300) -> str:
    return _clean(text.expandtabs(4)).replace("\n", " ").rstrip()[:width]


def pieces(text: str) -> List[str]:
    out, rest = [], text
    while len(rest) > PIECE:
        cut = max(rest.rfind(". ", 0, PIECE), rest.rfind("; ", 0, PIECE))
        cut = cut + 1 if cut > PIECE // 3 else rest.rfind(" ", 0, PIECE)
        cut = cut if cut > 0 else PIECE
        out.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    return out + ([rest] if rest else [])
