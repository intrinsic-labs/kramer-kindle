"""A data table, read out of the tree: a header row (or none) and the rows under it,
every row padded to the same number of cells. A table that only lays a page out
(one row, one column, a cell that holds paragraphs of text, another table inside)
is not one: read_table says None and the walker reads it as running text."""
from __future__ import annotations

from typing import Callable, List, Optional

from .text import plain
from .tree import Node

MAX_ROWS = 80
MAX_CELL = 600          # a cell longer than this is a column of prose, not a datum
CELLS = ("td", "th")
GROUPS = ("thead", "tbody", "tfoot")


def _rows(node: Node, out: List[Node]) -> bool:
    """The <tr>s of this table, in order. False if another table, or a preformatted cell, is inside."""
    for kid in node.kids:
        if isinstance(kid, str):
            continue
        if kid.tag == "tr":
            out.append(kid)
            if _nested(kid):
                return False
        elif kid.tag in GROUPS:
            if not _rows(kid, out):
                return False
        elif kid.tag == "table":
            return False
    return True


def _nested(node: Node) -> bool:
    for kid in node.kids:
        if not isinstance(kid, str) and (kid.tag in ("table", "pre") or _nested(kid)):
            return True
    return False


def read_table(node: Node, text_of: Callable[[Node], str]) -> Optional[dict]:
    trs: List[Node] = []
    if not _rows(node, trs):
        return None
    grid, heads = [], []
    for tr in trs:
        cells = [k for k in tr.kids if not isinstance(k, str) and k.tag in CELLS]
        if not cells:
            continue
        row = [plain(text_of(c)) for c in cells]
        if any(row):
            grid.append(row)
            heads.append(all(c.tag == "th" for c in cells))
    width = max((len(r) for r in grid), default=0)
    if width < 2 or len(grid) < 2 or any(len(c) > MAX_CELL for r in grid for c in r):
        return None
    head = grid.pop(0) if heads[0] else []
    rows = [r + [""] * (width - len(r)) for r in grid][:MAX_ROWS]
    return {"head": head + [""] * (width - len(head)) if head else [], "rows": rows}
