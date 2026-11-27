r"""GFM pipe tables, read from lines of text. A table is a header row, a delimiter row of the same width
(`| --- | :-: |`) and the rows under it; anything else with a `|` in it is text. Pipes split cells even
inside backticks; only `\|` is a literal pipe. Pure: lines in, a table block and how many lines it took out."""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from .text import plain

MAX_ROWS = 80
DELIM = re.compile(r"^:?-+:?$")


def split_row(line: str) -> List[str]:
    """The cells of one row. Outer pipes are optional; `\\|` stays in its cell as `|`."""
    line = line.strip()
    cells, cur, i = [], [], 0
    while i < len(line):
        c = line[i]
        if c == "\\" and line[i + 1:i + 2] == "|":
            cur.append("|")
            i += 2
            continue
        if c == "|":
            cells.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    cells.append("".join(cur))
    if line.startswith("|"):
        cells = cells[1:]
    if len(cells) > 0 and line.endswith("|") and not line.endswith("\\|"):
        cells = cells[:-1]
    return [c.strip() for c in cells]


def _aligns(cells: List[str]) -> Optional[List[str]]:
    if not cells or not all(DELIM.match(c) for c in cells):
        return None
    return ["center" if c.startswith(":") and c.endswith(":") else "right" if c.endswith(":") else "left" for c in cells]


def read_table(lines: List[str], at: int, inline=plain) -> Optional[Tuple[dict, int]]:
    """The table that starts at lines[at], and the index of the first line after it; None if none starts there."""
    if at + 1 >= len(lines) or "|" not in lines[at] or "-" not in lines[at + 1]:
        return None
    head = split_row(lines[at])
    align = _aligns(split_row(lines[at + 1]))
    if align is None or len(align) != len(head) or len(head) < 2:
        return None
    rows, i = [], at + 2
    while i < len(lines) and lines[i].strip() and "|" in lines[i] and len(rows) < MAX_ROWS:
        cells = split_row(lines[i])[:len(head)]
        rows.append([inline(c) for c in cells] + [""] * (len(head) - len(cells)))
        i += 1
    if not rows:
        return None
    head = [inline(c) for c in head]
    flat = " ".join(c for row in [head] + rows for c in row if c)
    return {"k": "table", "t": flat, "head": head, "rows": rows, "align": align}, i
