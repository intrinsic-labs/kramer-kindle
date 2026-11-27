"""The main screen: the story so far, with the current part in bold."""
from __future__ import annotations

import curses

from ..tree import Tree
from .wrap import wrap


def draw(win, tree: Tree, title: str, engine_name: str, settings: dict, scroll: int, status: str) -> int:
    """Draws the reader and returns the largest useful scroll value."""
    height, width = win.getmaxyx()
    win.erase()
    node = tree.current
    head = "%s  depth %d  %s" % (title, node.depth, engine_name)
    win.addnstr(0, 0, head, width - 1, curses.A_REVERSE)
    win.addnstr(0, min(len(head), width - 1), " " * width, max(0, width - 1 - len(head)), curses.A_REVERSE)

    before = tree.text_before()
    lines = wrap(before + node.text, width - 1)
    room = height - 3
    top_max = max(0, len(lines) - room)
    top = max(0, top_max - scroll)
    for row, (offset, line) in enumerate(lines[top:top + room]):
        split = max(0, min(len(line), len(before) - offset))
        win.addnstr(1 + row, 0, line[:split], width - 1)
        win.addnstr(1 + row, split, line[split:], width - 1 - split, curses.A_BOLD)

    sibs = tree.siblings()
    kids = len(node.children)
    where = "%d/%d" % (tree.position() + 1, len(sibs))
    tail = ("%d below" % kids) if kids else "end of branch"
    star = " *" if node.starred else ""
    info = "%s%s  %s  x%d %dtok" % (where, star, tail, settings["branches"], settings["tokens"])
    win.addnstr(height - 2, 0, status or info, width - 1, curses.A_BOLD if status else 0)
    hint = "g gen  w write  e edit  arrows  [ ] length  m map  ? keys"
    win.addnstr(height - 1, 0, hint, width - 1, curses.A_REVERSE)
    win.refresh()
    return top_max
