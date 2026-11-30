"""The Kindle's Bible app: python3 -m bible [--dev]. Reads the text built on
the Mac and keeps his place, highlights and notes as plain files. No network:
the page talks only to this process, and this process only to its files
and to the touch panel, which it reads to tell a held finger (panel.py)."""
from __future__ import annotations

import os
import sys
import threading

from relay.httpd import App
from relay.panel import Panel

from . import config, routes
from .kept import Kept
from .marks import Marks
from .place import Place
from .text import Text


def build(dev: bool = False) -> App:
    app = App(config.STATIC, dev)
    text, marks, place = Text(config.TEXT), Marks(os.path.join(config.DATA, "marks.json")), Place(os.path.join(config.DATA, "place.json"))

    def state() -> dict:
        out = place.read()
        out["marks"] = marks.all()
        return out

    kept = Kept(config.STATIC, text, state)
    panel = Panel(config.PANEL)
    routes.mount(app, text, marks, place, kept, panel)
    if not dev:
        panel.start()      # a desktop has no Kindle panel
        app.on_dispose(panel.stop)
    # Refresh kept-*.js after bind so cold start doesn't block on FUSE FAT writes;
    # warm() reads place inside kept.one and skips if a page turn already ran.
    def warm_kept():
        try:
            kept.warm()
        except OSError:
            pass
    threading.Thread(target=warm_kept, daemon=True).start()
    return app


if __name__ == "__main__":
    dev = "--dev" in sys.argv
    print("bible on http://127.0.0.1:%d%s" % (config.PORT, " (dev)" if dev else ""), flush=True)
    build(dev).serve(config.PORT)
