"""Hacker News, read only, from two public APIs that need no key.

Algolia's HN API (hn.algolia.com/api/v1) answers a whole screen in one request:
the front page with points and comment counts (`search?tags=front_page`), a
whole comment tree (`items/<id>`). The official Firebase API gives one request
per story or comment, which is too many round trips for this Kindle. Algolia
does not return the front page in HN's order, nor comments in HN's ranking, so
one small Firebase request each fixes the order (`topstories`, `item/<id>`'s
kids); if that request fails, Algolia's own order stands."""
from __future__ import annotations

import threading
from typing import List, Tuple

from relay.upstream import UpstreamError

from . import web
from .errors import ReadError

ALGOLIA = "https://hn.algolia.com/api/v1"
FIREBASE = "https://hacker-news.firebaseio.com/v0"
FIELDS = "title,url,points,num_comments,author,created_at_i,story_text,objectID"


def _get(url: str, cap: int = 12 * 1024 * 1024):
    try:
        return web.fetch_json(url, cap)
    except ReadError as err:
        raise UpstreamError("Can't reach Hacker News. %s" % err)


def _order(url: str) -> list:
    try:
        found = web.fetch_json(url, 1024 * 1024)
    except ReadError:
        return []
    return found if isinstance(found, list) else (found or {}).get("kids") or []


def _together(url: str, order_url: str) -> Tuple[object, list]:
    """The answer and the order to put it in, asked at the same time: each is a new TLS handshake, seconds on this CPU."""
    found: list = []
    ask = threading.Thread(target=lambda: found.append(_order(order_url)), daemon=True)
    ask.start()
    try:
        answer = _get(url)
    finally:
        ask.join()
    return answer, found[0] if found else []


class HackerNews:
    def front_page(self) -> List[dict]:
        found, order = _together("%s/search?tags=front_page&hitsPerPage=30&attributesToRetrieve=%s&attributesToHighlight=" % (ALGOLIA, FIELDS),
                                 FIREBASE + "/topstories.json")
        hits = found.get("hits") or []
        rank = {str(i): n for n, i in enumerate(order)}
        return sorted(hits, key=lambda h: rank.get(str(h.get("objectID")), 1000))

    def item(self, item_id: str) -> dict:
        tree, order = _together("%s/items/%s" % (ALGOLIA, item_id), "%s/item/%s.json" % (FIREBASE, item_id))
        rank = {i: n for n, i in enumerate(order)}
        if rank and isinstance(tree.get("children"), list):
            tree["children"].sort(key=lambda c: rank.get(c.get("id"), 10000 + (c.get("id") or 0) % 1000))
        return tree
