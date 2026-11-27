"""The three read screens that come from the web, each served from the shelf
(relay/screen.py): shown from the last copy at once, refreshed behind."""
from __future__ import annotations

from types import SimpleNamespace

from relay.screen import Screen
from relay.shelf import Shelf
from relay.upstream import UpstreamError

from .feed import Feed
from .ids import article_id, is_web_url


def item_id(query: dict) -> str:
    found = str(query.get("hn") or "")
    if not found.isdigit():
        raise UpstreamError("That is not a Hacker News story.", 400)
    return found


def article_key(query: dict) -> str:
    url = query.get("url") or ""
    if not url:
        return "hn" + item_id(query)
    if not is_web_url(url):
        raise UpstreamError("That is not a web address.", 400)
    return article_id(url)


class Keeper:
    """The feed as the shelf's own fetches see it: a page that can't be read
    right now does not replace a copy that could."""

    def __init__(self, feed: Feed, shelf: Shelf):
        self.feed, self.shelf = feed, shelf

    def article(self, url: str, hn: str) -> dict:
        data = self.feed.article(url, hn)
        if data.get("failed"):
            held = self.shelf.peek("article:" + article_key({"url": url, "hn": hn}))
            if held and not held.get("failed"):
                raise UpstreamError(data["failed"])
        return data


def build(shelf: Shelf, feed: Feed) -> SimpleNamespace:
    keeper = Keeper(feed, shelf)
    return SimpleNamespace(
        news=Screen(shelf, "news", lambda link, q: link.news(), feed, feed),
        comments=Screen(shelf, "comments", lambda link, q: link.comments(item_id(q)), feed, feed, key_of=item_id),
        article=Screen(shelf, "article", lambda link, q: link.article(q.get("url") or "", q.get("hn") or ""),
                       feed, keeper, key_of=article_key))
