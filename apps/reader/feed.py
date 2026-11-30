"""What the Kindle's three web screens read: the front page, a thread, an
article. One object, so tests and the app can swap the sources."""
from __future__ import annotations

from . import hnviews
from .errors import ReadError
from .extract.meta import host
from .hn import HackerNews
from .ids import article_id


def _default_read(url: str) -> dict:
    from . import articles
    return articles.read(url)


class Feed:
    def __init__(self, hn: HackerNews = None, read=None):
        self.hn, self.read = hn or HackerNews(), read or _default_read

    def news(self) -> dict:
        return hnviews.news(self.hn.front_page())

    def comments(self, item_id: str) -> dict:
        return hnviews.comments(self.hn.item(item_id), item_id)

    def article(self, url: str, item_id: str = "") -> dict:
        """Always an answer: {"id", "url", "title", "site", "blocks"}, plus "failed" (a sentence) when there is nothing to read."""
        if not url:
            return hnviews.post_text(self.hn.item(item_id), item_id)
        try:
            return dict(self.read(url), id=article_id(url), hn=item_id)
        except ReadError as err:
            return {"id": article_id(url), "url": url, "title": "", "site": host(url), "blocks": [], "failed": str(err), "hn": item_id}
