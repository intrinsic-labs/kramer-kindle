"""The tree itself: nodes of text, and moving around them. No I/O here."""
from __future__ import annotations

import time
import uuid
from typing import Iterator, List, Optional, Tuple

PROMPT, AI = "prompt", "AI"


class Node:
    def __init__(self, text: str = "", source: str = PROMPT, node_id: Optional[str] = None,
                 starred: bool = False, created: Optional[float] = None):
        self.id = node_id or uuid.uuid4().hex[:12]
        self.text = text
        self.source = source
        self.starred = starred
        self.created = created if created is not None else time.time()
        self.parent: Optional[Node] = None
        self.children: List[Node] = []
        self.last_child: Optional[Node] = None  # where "go to child" returns to

    def add(self, child: "Node") -> "Node":
        child.parent = self
        self.children.append(child)
        return child

    @property
    def depth(self) -> int:
        n, node = 0, self.parent
        while node is not None:          # counted, not recursed: a story can be thousands of parts deep
            n, node = n + 1, node.parent
        return n

    def walk(self) -> Iterator["Node"]:
        """This node and everything under it, in reading order."""
        for node, _ in self.outline():
            yield node

    def outline(self) -> Iterator[Tuple["Node", int]]:
        """(node, depth below this one), in reading order, without recursion."""
        stack = [(self, 0)]
        while stack:
            node, depth = stack.pop()
            yield node, depth
            stack.extend((child, depth + 1) for child in reversed(node.children))


class Tree:
    def __init__(self, root: Optional[Node] = None, current: Optional[Node] = None):
        self.root = root or Node()
        self.current = current or self.root

    # reading -------------------------------------------------------------
    def path(self, node: Optional[Node] = None) -> List[Node]:
        node = node or self.current
        out = []
        while node is not None:
            out.append(node)
            node = node.parent
        return out[::-1]

    def text_before(self, node: Optional[Node] = None) -> str:
        return "".join(n.text for n in self.path(node)[:-1])

    def text_through(self, node: Optional[Node] = None) -> str:
        return "".join(n.text for n in self.path(node))

    def siblings(self, node: Optional[Node] = None) -> List[Node]:
        node = node or self.current
        return node.parent.children if node.parent else [node]

    def position(self, node: Optional[Node] = None) -> int:
        node = node or self.current
        return self.siblings(node).index(node)

    def find(self, node_id: str) -> Optional[Node]:
        return next((n for n in self.root.walk() if n.id == node_id), None)

    def count(self) -> int:
        return sum(1 for _ in self.root.walk())

    # moving --------------------------------------------------------------
    def go(self, node: Node) -> Node:
        if node.parent is not None:
            node.parent.last_child = node
        self.current = node
        return node

    def to_parent(self) -> bool:
        if self.current.parent is None:
            return False
        self.go(self.current.parent)
        return True

    def to_child(self) -> bool:
        node = self.current
        if not node.children:
            return False
        target = node.last_child if node.last_child in node.children else node.children[0]
        self.go(target)
        return True

    def to_sibling(self, step: int) -> bool:
        sibs = self.siblings()
        if len(sibs) < 2:
            return False
        self.go(sibs[(self.position() + step) % len(sibs)])
        return True

    # changing ------------------------------------------------------------
    def add_child(self, text: str, source: str = PROMPT, parent: Optional[Node] = None) -> Node:
        return (parent or self.current).add(Node(text, source))

    def delete(self, node: Optional[Node] = None) -> bool:
        """Removes a node and everything under it. The root stays."""
        node = node or self.current
        parent = node.parent
        if parent is None:
            return False
        at = parent.children.index(node)
        parent.children.remove(node)
        if parent.last_child is node:
            parent.last_child = None
        inside = any(n is self.current for n in node.walk())
        if inside:
            self.go(parent.children[min(at, len(parent.children) - 1)] if parent.children else parent)
        return True
