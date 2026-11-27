"""The Kindle's Notes app: python3 -m notes [--dev]. Plain-text notes kept on
the Kindle, written with its on-screen keyboard or a Bluetooth one, and backed
up to the Mac when asked. The page talks only to this process."""
from __future__ import annotations

import os
import sys

from relay.httpd import App

from . import config, routes
from .backup import Backup
from .library import Library
from .prefs import Prefs


def build(dev: bool = False) -> App:
    app = App(os.path.join(os.path.dirname(__file__), "static"), dev)
    routes.mount(app, Library(config.NOTES), Prefs(config.PREFS), Backup(config.NOTES, config.KEY, config.MAC, config.BACKUP_SSH))
    return app


if __name__ == "__main__":
    dev = "--dev" in sys.argv
    print("notes on http://127.0.0.1:%d%s" % (config.PORT, " (dev)" if dev else ""), flush=True)
    build(dev).serve(config.PORT)
