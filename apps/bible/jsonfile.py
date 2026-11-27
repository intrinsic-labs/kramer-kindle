"""Small JSON files written whole or not at all: a new copy beside the old,
flushed to the card, then put in its place."""
from __future__ import annotations

import json
import os


def write(path: str, data, indent=None) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    part = path + ".part"
    with open(part, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.flush()
        os.fsync(f.fileno())
    os.replace(part, path)


def read(path: str, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default
