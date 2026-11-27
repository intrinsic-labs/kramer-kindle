"""What this Kindle remembers about how Notes looks (font, size, which way up)
and where he was. Kept by the helper: the Kindle clears a web app's own
storage each time the app is opened."""
from __future__ import annotations

import json
import os
import threading

NAMES = ("font", "size", "turn", "count", "last", "keys")


class Prefs:
    def __init__(self, path: str):
        self.path, self.one = path, threading.Lock()

    def read(self) -> dict:
        try:
            with open(self.path, encoding="utf-8") as f:
                kept = json.load(f)
            return kept if isinstance(kept, dict) else {}
        except (OSError, ValueError):
            return {}

    def keep(self, body: dict, names=NAMES) -> dict:
        """What the page may set is NAMES; the helper notes its own facts (the last backup) by name."""
        with self.one:
            kept = self.read()
            for name in names:
                if name in body and len(json.dumps(body[name])) <= 400:
                    kept[name] = body[name]
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + ".new", "w", encoding="utf-8") as f:
                json.dump(kept, f)
            os.replace(self.path + ".new", self.path)
            return kept
