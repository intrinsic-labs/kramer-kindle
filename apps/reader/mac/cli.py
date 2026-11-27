"""bin/kindle-save [url ...]: take new bookmarks from the Kindle folders, fetch and
extract the given pages, queue them, and send the queue to the Kindle if it is
awake. One plain line per article."""
from __future__ import annotations

import json
import sys

from .. import articles
from ..errors import ReadError
from ..ids import article_id, is_web_url
from . import bookmarks, config, kindle
from .outbox import Outbox
from .seen import Seen
from .sweep import sweep


def queue(box: Outbox, urls) -> int:
    """Fetches each URL into the outbox. Returns how many could not be read."""
    failed = 0
    for url in urls:
        if not is_web_url(url):
            print("%s - not a web address" % url)
            failed += 1
            continue
        try:
            page = articles.read(url)
        except ReadError as err:
            print("%s - could not be read: %s" % (url, err))
            failed += 1
            continue
        box.put(article_id(url), page, "manual")
        Seen().add(article_id(url), "manual")             # a bookmark of the same page is not sent again
    return failed


def flush(box: Outbox) -> bool:
    """Sends the queue; one line each. Stops trying after the first failure (the Kindle is asleep)."""
    reachable = True
    for item in box.pending():
        article = box.read(item)
        title = article.get("title") or item
        if reachable and kindle.send(item, json.dumps(article, ensure_ascii=False).encode("utf-8")):
            box.drop(item)
            print("%s - sent" % title)
        else:
            reachable = False
            print("%s - queued" % title)
    return reachable


def main(argv) -> int:
    box = Outbox(config.OUTBOX)
    found = bookmarks.sources()
    sweep(box, Seen(), found)                # new pages in the bookmark folders named Kindle
    failed = queue(box, argv)
    if flush(box):
        gone = kindle.mirror(bookmarks.folder_ids(found))     # the folders are the truth: what left them leaves the Kindle
        if gone:
            print("Removed from the Kindle (no longer bookmarked): %d" % gone)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
