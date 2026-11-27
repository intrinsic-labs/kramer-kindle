"""The page's routes: the state it opens with, a chapter, the place, the
marks, the two bookmarks, a held finger and the settings. Nothing here reaches past this Kindle."""
from __future__ import annotations

from relay.httpd import App, Blob
from relay.upstream import UpstreamError

from . import canon
from .kept import Kept
from .marks import MarkError, Marks
from .place import Place
from .text import Text

NO_TEXT = ("The Bible text is not on this Kindle yet. On the Mac: bin/bible-build <epub> <folder>, "
           "then bin/bible-put <folder>.")


POLL = 20      # seconds a hold poll waits before it answers empty and is asked again


def mount(app: App, text: Text, marks: Marks, place: Place, kept: Kept, panel=None) -> None:
    @app.get("/api/state")
    def state(query):
        out = place.read()
        out["marks"] = marks.all()
        out["text"] = text.installed()
        return out

    @app.get("/api/chapter")
    def chapter(query):
        try:
            body = text.raw(query.get("b", ""), int(query.get("c", "0")))
        except ValueError:
            body = None
        if body is None:
            raise UpstreamError(NO_TEXT if not text.installed() else "There is no such chapter.", 404)
        return Blob(body, "application/json; charset=utf-8")

    @app.post("/api/place")
    def go(query, body):
        try:
            kept_now = place.go(str(body.get("at") or ""), bool(body.get("jump")))
        except ValueError:
            raise UpstreamError("That place is not in the Bible.", 400)
        kept.moved(kept_now["at"])
        return {"at": kept_now["at"], "recent": kept_now["recent"]}

    @app.get("/api/hold")
    def hold(query):
        """Long poll: a finger held or dragged on the panel while it waited (panel.py)."""
        return panel.wait(POLL) if panel else {}

    @app.post("/api/bookmark")
    def bookmark(query, body):
        try:
            kept_now = place.bookmark(int(body.get("n") or 0), str(body.get("at") or ""))
        except ValueError:
            raise UpstreamError("That is not a bookmark or a verse.", 400)
        kept.changed()
        return {"bookmarks": kept_now["bookmarks"]}

    @app.post("/api/mark")
    def mark(query, body):
        h = body.get("h")
        n = body.get("n")
        try:
            all_marks = marks.set(str(body.get("r") or ""), None if h is None else bool(h), None if n is None else str(n))
        except MarkError as err:
            raise UpstreamError(str(err), 400)
        kept.changed()
        return {"marks": all_marks}

    @app.get("/api/marks")
    def listed(query):
        out = marks.listed()
        for m in out:
            m["ref"] = canon.ref(m["b"], m["c"], m["v"])
            m["words"] = text.words(m["b"], m["c"], m["v"])
        return {"marks": out}

    @app.post("/api/prefs")
    def prefer(query, body):
        prefs = place.prefer(body)["prefs"]
        kept.changed()
        return {"prefs": prefs}
