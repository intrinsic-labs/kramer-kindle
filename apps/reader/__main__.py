"""The Kindle's Reader app: python3 -m reader [--dev]. Hacker News (front page,
articles, comments) and pages saved from the Mac. The page talks only to this
process; web screens come from the shelf (relay/shelf.py)."""
from __future__ import annotations

import os
import sys
import threading

from relay.httpd import App
from relay.shelf import NOW

from . import actions, config, screens
from .feed import Feed
from .keepshelf import KeepShelf
from .pull import Pull
from .state import State
from .store import Saved


def build(dev: bool = False) -> App:
    app = App(os.path.join(os.path.dirname(__file__), "static"), dev)
    shelf, feed = KeepShelf(config.CACHE), Feed()
    saved, state = Saved(config.SAVED), State(config.STATE)
    pull = Pull(saved, state, config.PULL_KEY, config.MAC, config.PULL_SSH)
    shown = screens.build(shelf, feed)
    for screen in vars(shown).values():
        screen.mount(app)
    actions.mount(app, saved, state, shelf, feed, pull)
    # Defer startup HN refresh so binding :8380 and first paint don't contend on the single CPU core.
    warm_news = threading.Timer(1.5, lambda: shelf.refresh(shown.news.key({}), shown.news.later({}), NOW))
    warm_news.daemon = True
    warm_news.start()
    app.on_dispose(lambda: (warm_news.cancel(), shelf.close()))
    pull.in_background(config.PULL_AFTER)     # not while the first screen is being drawn
    return app


if __name__ == "__main__":
    dev = "--dev" in sys.argv
    print("reader on http://127.0.0.1:%d%s" % (config.PORT, " (dev)" if dev else ""), flush=True)
    build(dev).serve(config.PORT)
