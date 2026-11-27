"""The routes that are not shelf screens: Saved, reading marks, saving,
removing, fetching from the Mac."""
from __future__ import annotations

import datetime as dt

from relay.httpd import App
from relay.shelf import Shelf
from relay.upstream import UpstreamError

from .errors import ReadError
from .feed import Feed
from .ids import HN_ITEM, article_id, is_id, is_web_url
from .pull import Pull
from .screens import article_key
from .state import State
from .store import Saved, now_iso


def day(stamp: float) -> str:
    d = dt.datetime.fromtimestamp(stamp)
    return "%s %d" % (d.strftime("%b"), d.day)


def mount(app: App, saved: Saved, state: State, shelf: Shelf, feed: Feed, pull: Pull) -> None:
    def known(query: dict) -> str:
        if not is_id(query.get("id", "")):
            raise UpstreamError("Not a saved page.", 400)
        return query["id"]

    @app.get("/api/saved")
    def listing(query):
        listed = saved.list()
        state.prune({it["id"] for it in listed})
        items = []
        for it in listed:
            mark = state.of(it["id"])
            items.append({"id": it["id"], "title": it["title"], "site": it["site"], "day": day(it["when"]),
                          "from": it["from"], "unread": not mark.get("read"), "page": int(mark.get("page") or 0)})
        return {"items": items, "pull": pull.configured()}

    @app.get("/api/has")
    def has(query):
        return {"saved": saved.has(query.get("id", ""))}

    @app.get("/api/read")
    def read(query):
        """A saved page; opening it marks it read and says which page to resume on."""
        found = saved.get(known(query))
        if found is None:
            raise UpstreamError("That page is no longer saved.", 404)
        page = state.opened(found["id"])
        return dict({k: found[k] for k in ("id", "url", "title", "site", "blocks", "from")},
                    page=page, block=state.of(found["id"]).get("block"), sig=state.of(found["id"]).get("sig"))

    @app.post("/api/refresh")
    def refresh(query, body):
        """Reads a saved page again from its address, so a page saved before tables were kept gets them. Nothing is
        written unless the new reading has text and at least half of the old: a page that has since gone, moved
        behind a login or shrunk to a stub leaves the saved copy alone."""
        found = saved.get(known(body))
        if found is None:
            raise UpstreamError("That page is no longer saved.", 404)
        if not is_web_url(found["url"]):
            raise UpstreamError("This page has no web address to read again.", 422)
        try:
            fresh = feed.read(found["url"])
        except ReadError as err:
            raise UpstreamError(str(err), 422)
        size = lambda blocks: sum(len(b.get("t", "")) for b in blocks)
        if not fresh["blocks"] or size(fresh["blocks"]) * 2 < size(found["blocks"]):
            raise UpstreamError("The page reads differently now, so the saved copy was kept as it was.", 422)
        saved.replace_blocks(found["id"], fresh["blocks"])
        return {"id": found["id"], "blocks": fresh["blocks"]}

    @app.post("/api/position")
    def position(query, body):
        if is_id(body.get("id")) and isinstance(body.get("page"), int):
            block = body.get("block")
            sig = body.get("sig")
            state.at_page(body["id"], body["page"], block if isinstance(block, int) else None, sig if isinstance(sig, str) else None)
        return {}

    @app.post("/api/save")
    def save(query, body):
        url, hn = body.get("url") or "", str(body.get("hn") or "")
        key = article_key({"url": url, "hn": hn})
        aid = article_id(url or HN_ITEM % hn)
        if saved.has(aid):
            return {"id": aid, "already": True}
        data = shelf.peek("article:" + key)             # the copy being read
        if not data or data.get("failed"):
            data = feed.article(url, hn)
        if data.get("failed") or not data.get("blocks"):
            raise UpstreamError(data.get("failed") or "There is nothing to save here.", 422)
        saved.add({"id": aid, "url": data["url"], "title": data["title"], "site": data["site"],
                   "saved": now_iso(), "from": "news", "blocks": data["blocks"]})
        return {"id": aid, "already": False}

    @app.post("/api/remove")
    def remove(query, body):
        found = body.get("id")
        if is_id(found):
            saved.remove(found)
            state.forget(found)
        return {}

    @app.post("/api/pull")
    def fetch(query, body):
        done = pull.run()
        return {"fetched": done.fetched, "message": done.message}
