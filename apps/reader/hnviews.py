"""Hacker News answers cut down to what each Kindle screen draws. Ages are
sent as times ("at", seconds) and worked out by the page, so a copy from the
shelf never shows a stale "3h"."""
from __future__ import annotations

from typing import List

from .extract import extract
from .extract.meta import host
from .errors import ReadError
from .ids import HN_ITEM, article_id

MAX_COMMENTS = 250
MAX_COMMENT_CHARS = 1500
MAX_BLOCKS = 1200
MAX_DEPTH = 5            # the page indents no further than this


def story(hit: dict) -> dict:
    url = hit.get("url") or ""
    return {"id": str(hit.get("objectID")), "title": hit.get("title") or "(untitled)", "url": url,
            "site": host(url) if url else "", "points": hit.get("points") or 0,
            "comments": hit.get("num_comments") or 0, "by": hit.get("author") or "", "at": hit.get("created_at_i") or 0,
            "aid": article_id(url) if url else ""}


def news(hits: List[dict]) -> dict:
    return {"stories": [story(h) for h in hits]}


def post_text(item: dict, item_id: str) -> dict:
    """A story with no link (Ask HN, Tell HN): its own text is the article."""
    url = HN_ITEM % item_id
    title = item.get("title") or "Hacker News"
    html = item.get("text") or item.get("story_text") or ""
    base = {"id": article_id(url), "url": url, "title": title, "site": "Hacker News", "hn": item_id}
    try:
        page = extract(("<p>%s</p>" % html).encode("utf-8"), url, "utf-8", min_chars=1)
    except ReadError:
        return dict(base, blocks=[], failed="This post has no text of its own. Its comments are the interesting part.")
    return dict(base, blocks=page["blocks"])


def _clip(blocks: List[dict]) -> List[dict]:
    out, used = [], 0
    for b in blocks:
        used += len(b["t"])
        if used > MAX_COMMENT_CHARS:
            out.append({"k": "p", "t": "[...]"})
            break
        out.append(b)
    return out


def comments(tree: dict, item_id: str) -> dict:
    """The thread in reading order, each comment as one or more blocks:
    {"d": depth, "by", "at", "head": true on the first block, "k", "t"}."""
    blocks: List[dict] = []
    count = shown = 0
    stack = [(c, 0) for c in reversed(tree.get("children") or [])]
    while stack:
        node, depth = stack.pop()
        count += 1
        kids = [(c, depth + 1) for c in reversed(node.get("children") or [])]
        body = node.get("text")
        if body and shown < MAX_COMMENTS and len(blocks) < MAX_BLOCKS:
            try:
                parts = _clip(extract(("<p>%s</p>" % body).encode("utf-8"), HN_ITEM % item_id, "utf-8", min_chars=1)["blocks"])
            except ReadError:
                parts = []
            for n, part in enumerate(parts):
                blocks.append({"d": min(depth, MAX_DEPTH), "by": node.get("author") or "?", "at": node.get("created_at_i") or 0,
                               "head": n == 0, "k": part["k"] if part["k"] in ("li", "code") else "p", "t": part["t"]})
            shown += bool(parts)
        stack.extend(kids)
    url = tree.get("url") or ""
    return {"id": item_id, "title": tree.get("title") or "", "by": tree.get("author") or "", "points": tree.get("points") or 0,
            "at": tree.get("created_at_i") or 0, "url": url, "site": host(url) if url else "",
            "count": count, "shown": shown, "blocks": blocks}
