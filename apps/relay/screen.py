"""One read-only screen served from the shelf, with the reply protocol every
touch app's page understands: the screen's fields plus `stamp` and `stale`.

  GET /api/<name>                      the held copy at once (stale=true when a newer one is on its way)
  GET /api/<name>?fresh=1              asks the Mac first
  GET /api/<name>?wait=1&have=<stamp>  blocks until a copy differs from <stamp>, else {"same": true}
  GET /api/<name>?ahead=1              a read ahead (Kit.warm): one not held is fetched on `behind`

`site` is what the page's own request waits on; `behind` is a second
connection for the shelf's background fetches, so those never hold a tap up.
make(link, query) builds the screen's fields from one of them.
"""
from __future__ import annotations

from typing import Callable

from .shelf import Shelf


class Screen:
    def __init__(self, shelf: Shelf, name: str, make: Callable, site, behind, key_of: Callable = lambda query: "",
                 prepare: Callable = lambda query, fresh: query, guard: Callable = lambda fetch: fetch):
        """prepare(query, fresh) fills in what the key must name (a default date);
        guard(fetch) wraps background fetches."""
        self.shelf, self.name, self.make, self.site, self.behind = shelf, name, make, site, behind
        self.key_of, self.prepare, self.guard = key_of, prepare, guard

    def key(self, query: dict) -> str:
        return self.name + ":" + self.key_of(query)

    def later(self, query: dict) -> Callable:
        return self.guard(lambda: self.make(self.behind, query))

    def reply(self, query: dict) -> dict:
        fresh = bool(query.get("fresh"))
        query = self.prepare(query, fresh)
        key = self.key(query)
        if query.get("wait"):
            entry, stale = self.shelf.wait(key, query.get("have", "")), False
            if entry is None:
                return {"same": True}
        else:
            link = self.behind if query.get("ahead") else self.site     # a read ahead never holds a tap up
            entry, stale = self.shelf.get(key, lambda: self.make(link, query), self.later(query), fresh, bool(query.get("ahead")))
        return dict(entry["data"], stamp=entry["stamp"], stale=stale)

    def mount(self, app) -> "Screen":
        app.get("/api/" + self.name)(self.reply)
        return self
