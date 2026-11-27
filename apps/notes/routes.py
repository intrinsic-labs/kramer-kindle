"""The page's routes: the lists, one note, the writes, how it looks, the backup."""
from __future__ import annotations

from relay import keyboard, turn
from relay.httpd import App
from relay.upstream import UpstreamError

from . import config, reading
from .backup import Backup
from .library import Library, NoteError
from .prefs import Prefs


def mount(app: App, library: Library, prefs: Prefs, backup: Backup) -> None:
    def guarded(fn):
        def run(*args):
            try:
                return fn(*args)
            except NoteError as err:
                raise UpstreamError(str(err), 400)
        return run

    @app.get("/api/notes")
    @guarded
    def notes(query):
        folder = query.get("folder")
        return {"notes": library.notes(None if folder is None else folder, query.get("tag", ""), query.get("q", "")),
                "folders": library.folders()}

    @app.get("/api/shelves")
    @guarded
    def shelves(query):
        return dict(library.shelves(), backup=prefs.read().get("backup"))

    @app.get("/api/note")
    @guarded
    def note(query):
        return library.read(query.get("id", ""))

    @app.get("/api/read")
    @guarded
    def read(query):
        return {"blocks": reading.blocks(library.read(query.get("id", ""))["text"])}

    @app.post("/api/new")
    @guarded
    def new(query, body):
        return library.new(str(body.get("folder") or ""), str(body.get("text") or ""), str(body.get("token") or ""))

    @app.post("/api/save")
    @guarded
    def save(query, body):
        return library.save(str(body.get("id") or ""), str(body.get("text") or ""))

    @app.post("/api/move")
    @guarded
    def move(query, body):
        return library.move(str(body.get("id") or ""), str(body.get("folder") or ""))

    @app.post("/api/delete")
    @guarded
    def delete(query, body):
        return library.delete(str(body.get("id") or ""))

    @app.post("/api/folder")
    @guarded
    def folder(query, body):
        if body.get("remove"):
            return library.remove_folder(str(body.get("name") or ""))
        return library.add_folder(str(body.get("name") or ""))

    @app.get("/api/prefs")
    def kept(query):
        return prefs.read()

    @app.post("/api/prefs")
    def keep(query, body):
        return prefs.keep(body)

    @app.get("/api/keyboard")
    def keys(query):
        return {"connected": keyboard.here()}

    @app.post("/api/turn")
    def turned(query, body):
        return turn.turn(config.APP, body.get("to"))

    @app.post("/api/backup")
    def back_up(query, body):
        done = backup.run()
        if done.get("sent"):
            prefs.keep({"backup": done["at"]}, names=("backup",))
        return done
