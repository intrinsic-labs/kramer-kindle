"""The bookmark folders decide what the Kindle holds from them. The Mac sends
the ids currently in each browser's Kindle folder ("folder.json"); an article
that came from that browser and is listed in neither goes, with its read mark (one still in
the other browser's folder stays). A
browser whose list is null (its file could not be read) deletes nothing, and
so does a folder list that is missing or malformed. Articles from "manual" and
"news" are never touched."""
from __future__ import annotations

from typing import Optional

from .ids import is_id
from .state import State
from .store import Saved

SOURCES = ("safari", "brave")


def clean(folder) -> Optional[dict]:
    """The folder.json content as {"safari": set | None, "brave": set | None}, or None if it is not that."""
    if not isinstance(folder, dict):
        return None
    out = {}
    for source in SOURCES:
        listed = folder.get(source)
        if listed is None:
            out[source] = None
        elif isinstance(listed, list) and all(is_id(i) for i in listed):
            out[source] = set(listed)
        else:
            return None
    return out


def mirror(saved: Saved, state: State, folder) -> int:
    kept = clean(folder)
    if kept is None:
        return 0
    removed = 0
    anywhere = set().union(*(v for v in kept.values() if v))      # a page the other browser still lists stays, with its mark and place
    for item in saved.list():
        listed = kept.get(item.get("from"))
        if listed is not None and item["id"] not in anywhere:
            saved.remove(item["id"])
            state.forget(item["id"])
            removed += 1
    return removed
