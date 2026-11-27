"""Which element holds the article: the biggest <article>, else <main>, else
the element whose paragraphs add up to the most (the readability idea)."""
from __future__ import annotations

from typing import Optional

from .tree import Doc, Node, elements

PARAGRAPHS = frozenset(("p", "pre", "blockquote"))
INLINE = frozenset("a b i em strong span u small sup sub code abbr cite q mark font".split())


def _linkless(node: Node) -> float:
    return 1.0 - (node.llen / node.tlen if node.tlen else 1.0)


def _densest(root: Node) -> Optional[Node]:
    score: dict = {}
    for p in elements(root):
        if p.tag in PARAGRAPHS and p.tlen >= 25 and p.parent is not None:
            points = 1 + min(p.tlen // 100, 3)
            score[id(p.parent)] = [p.parent, score.get(id(p.parent), [None, 0])[1] + points]
            gp = p.parent.parent
            if gp is not None:
                score[id(gp)] = [gp, score.get(id(gp), [None, 0])[1] + points / 2.0]
    best, best_score = None, 0.0
    for node, points in score.values():
        if node.tag in INLINE:
            continue
        points *= _linkless(node)
        if points > best_score:
            best, best_score = node, points
    return best


def choose(doc: Doc) -> Node:
    root = doc.body or doc.root
    pool = list(elements(root))
    articles = [n for n in pool if n.tag == "article" and n.tlen]
    mains = [n for n in pool if (n.tag == "main" or n.attrs.get("role") == "main") and n.tlen]
    picked = max(articles, key=lambda n: n.tlen) if articles else None
    main = max(mains, key=lambda n: n.tlen) if mains else None
    if picked and main and picked.tlen < main.tlen * 0.5:
        picked = main
    picked = picked or main
    if picked is None or picked.tlen < 200:
        found = _densest(root)
        if found is not None and (picked is None or found.tlen > picked.tlen * 3):
            picked = found
    return picked or root
