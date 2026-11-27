"""The map: every node as one indented line. Enter jumps to it."""
from __future__ import annotations

import curses
from typing import List, Optional

from ..tree import Node, Tree


def _label(node: Node, tree: Tree, width: int) -> str:
    mark = ">" if node is tree.current else ("*" if node.starred else " ")
    lead = ". " * node.depth + mark + " "
    count = (" [%d]" % len(node.children)) if node.children else ""
    text = " ".join(node.text.split()) or "(empty)"
    room = max(4, width - len(lead) - len(count))
    return lead + (text if len(text) <= room else text[:room - 3] + "...") + count


def choose(win, tree: Tree) -> Optional[Node]:
    """Shows the map and returns the node picked, or None if it was closed."""
    nodes: List[Node] = list(tree.root.walk())
    at = nodes.index(tree.current)
    while True:
        height, width = win.getmaxyx()
        room = height - 2
        top = max(0, min(at - room // 2, len(nodes) - room))
        win.erase()
        win.addnstr(0, 0, ("Map  %d nodes" % len(nodes)).ljust(width - 1), width - 1, curses.A_REVERSE)
        for row, node in enumerate(nodes[top:top + room]):
            attr = curses.A_REVERSE if top + row == at else (curses.A_BOLD if node is tree.current else 0)
            win.addnstr(1 + row, 0, _label(node, tree, width - 1), width - 1, attr)
        win.addnstr(height - 1, 0, "Up/Down move  Enter jump  m or q close".ljust(width - 1), width - 1,
                    curses.A_REVERSE)
        win.refresh()
        key = win.get_wch()
        name = key if isinstance(key, str) else curses.keyname(key).decode()
        if name in ("KEY_UP", "k"):
            at = max(0, at - 1)
        elif name in ("KEY_DOWN", "j"):
            at = min(len(nodes) - 1, at + 1)
        elif name == "KEY_PPAGE":
            at = max(0, at - room)
        elif name == "KEY_NPAGE":
            at = min(len(nodes) - 1, at + room)
        elif name in ("\n", "\r", "KEY_RIGHT", "l"):
            return nodes[at]
        elif name in ("m", "q", "\x1b", "KEY_LEFT", "h"):
            return None
