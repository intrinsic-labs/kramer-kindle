"""Trees on disk, as JSON in the shape Janus's loom uses (root / children /
selected_node_id), so a tree written here opens there and the other way round."""
from __future__ import annotations

import os
import re
import time
from typing import List

from . import deepjson
from .tree import AI, PROMPT, Node, Tree

HOME = os.environ.get("LOOM_HOME") or os.path.expanduser("~/looms")


def path_for(name: str) -> str:
    return name if name.endswith(".json") or os.sep in name else os.path.join(HOME, name + ".json")


def names() -> List[str]:
    if not os.path.isdir(HOME):
        return []
    files = [f for f in os.listdir(HOME) if f.endswith(".json")]
    files.sort(key=lambda f: os.path.getmtime(os.path.join(HOME, f)), reverse=True)
    return [f[:-5] for f in files]


def fresh_name(opening: str) -> str:
    """A name for a new tree, from its first words: "The lighthouse keeper had"
    becomes the-lighthouse-keeper-had, with -2, -3... if that is taken."""
    words = re.findall(r"[a-z0-9]+", opening.lower())[:4]
    base = "-".join(words)[:40] or "untitled"
    taken, name, n = set(names()), base, 1
    while name in taken:
        n += 1
        name = "%s-%d" % (base, n)
    return name


TITLE_MAX = 60


def clean_title(text: str) -> str:
    """A loom's title as a file name: whitespace tidied, characters a file name cannot hold dropped,
    no leading dot (it would hide the file), at most TITLE_MAX long. "" when nothing is left."""
    kept = re.sub(r'[\x00-\x1f\x7f/\\:*?"<>|]', "", text or "")
    return " ".join(kept.split()).lstrip(".").strip()[:TITLE_MAX].strip()


class Taken(Exception):
    """Another loom already has the name asked for."""


def rename(path: str, name: str) -> str:
    """Moves the tree at `path` to `name` (already clean) in the same folder and returns the new path.
    Never replaces another loom: a name that differs only in case counts as taken. A tree that has not
    been saved yet has no file to move; the name is still checked, so the first save cannot land on another loom."""
    folder, mine = os.path.dirname(path) or ".", os.path.basename(path)
    target = os.path.join(folder, name + ".json")
    wanted = (name + ".json").lower()
    if os.path.isdir(folder) and any(f != mine and f.lower() == wanted for f in os.listdir(folder)):
        raise Taken(name)
    if not os.path.exists(path):
        return target
    try:
        os.link(path, target)               # refuses if the target exists: nothing is ever overwritten
    except FileExistsError as err:
        raise Taken(name) from err
    except OSError:                          # no hard links here: the check above is all there is
        os.rename(path, target)
        return target
    os.unlink(path)
    return target


def _dump(root: Node) -> dict:
    """The nested shape, built from the leaves up: no recursion, however deep the tree."""
    made: dict = {}
    for node, _ in reversed(list(root.outline())):        # every child is made before its parent
        made[node] = {
            "id": node.id,
            "text": node.text,
            "parent_id": node.parent.id if node.parent else None,
            "bookmark": node.starred,
            "meta": {"source": node.source, "creation_timestamp": node.created},
            "children": [made.pop(c) for c in node.children],
        }
    return made[root]


def _node(data: dict) -> Node:
    meta = data.get("meta") or {}
    created = meta.get("creation_timestamp")
    return Node(str(data.get("text") or ""), AI if meta.get("source") == AI else PROMPT, data.get("id"),
                bool(data.get("bookmark")), created if isinstance(created, (int, float)) else None)


def _load(data: dict) -> Node:
    root = _node(data)
    stack = [(child, root) for child in reversed(data.get("children") or [])]
    while stack:
        child, parent = stack.pop()
        node = parent.add(_node(child))
        stack.extend((c, node) for c in reversed(child.get("children") or []))
    return root


class Unreadable(Exception):
    """A tree file that is not a tree: str() says where it was put aside."""


def save(tree: Tree, path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for piece in deepjson.pieces({"root": _dump(tree.root), "selected_node_id": tree.current.id}):
            f.write(piece)
    os.replace(tmp, path)  # never leave a half-written tree behind


def load(path: str) -> Tree:
    """The tree in `path`, or a new one if there is none. A file that cannot be
    read as a tree is moved aside (NAME.json.bad) and Unreadable raised."""
    if not os.path.exists(path):
        return Tree()
    try:
        with open(path, encoding="utf-8") as f:
            data = deepjson.loads(f.read())
        tree = Tree(_load(data["root"]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        raise Unreadable(set_aside(path)) from err
    selected = tree.find(data.get("selected_node_id") or "")
    if selected is not None:
        for node in tree.path(selected):
            tree.go(node)
    return tree


def set_aside(path: str) -> str:
    """Moves a file that could not be read out of the way, keeping it whole; the name it now has ("" if it stayed)."""
    aside = path + ".bad"
    if os.path.exists(aside):
        aside = "%s.%d.bad" % (path, time.time())
    try:
        os.replace(path, aside)
        return aside
    except OSError:
        return ""
