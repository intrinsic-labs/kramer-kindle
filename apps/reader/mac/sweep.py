"""Take the new bookmarks from the Kindle folders into the outbox, the way
`kindle-save <url>` would. A page that can't be read for good (not an article, a
PDF, a 404) is recorded as seen with the reason, so it is reported once and not retried forever; one
the site or network failed on is tried again on later sweeps, three times in all, then treated the same. A
bookmark that has left its folder is forgotten (so bookmarking it again sends
it again) and, if still waiting in the outbox, dropped from it."""
from __future__ import annotations

import fcntl
import os
import sys
import time
from typing import Callable, Dict, List, Optional

from .. import articles
from ..errors import ReadError
from ..ids import article_id
from . import bookmarks
from .outbox import Outbox
from .seen import Seen


def sweep(box: Outbox, seen: Seen, found: Dict[str, Optional[List[str]]] = None, read: Callable = articles.read,
          limit: int = None, seconds: float = None, say: Callable = print) -> int:
    """`found` is bookmarks.sources(). Returns how many bookmarks were looked at; `limit` and `seconds` leave the rest for the next call."""
    found = bookmarks.sources() if found is None else found
    lock_path = seen.path + ".lock"
    os.makedirs(os.path.dirname(lock_path), mode=0o700, exist_ok=True)
    started, done = time.monotonic(), 0
    with open(lock_path, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return 0                                   # another sweep is running
        ids = bookmarks.folder_ids(found)
        seen.forget_gone(ids)
        for item in box.pending():
            origin = box.read(item).get("from")
            if origin in ids and ids[origin] is not None and not any(item in (v or ()) for v in ids.values()):
                box.drop(item)                         # unbookmarked (in every browser) before it was ever sent
        for url, origin in bookmarks.tagged(found):
            item = article_id(url)
            if seen.has(item) or item in box.pending():
                continue
            if (limit is not None and done >= limit) or (seconds is not None and time.monotonic() - started > seconds):
                break
            done += 1
            try:
                box.put(item, read(url), origin)
            except ReadError as err:
                if err.transient and not seen.failed(item, str(err)):
                    say("%s - could not be read just now (%s); it will be tried again." % (url, err))
                    continue                           # not seen: the next sweep asks again, up to three times
                say("%s - bookmarked for the Kindle but could not be read: %s" % (url, err))
                seen.add(item, origin, why=str(err))
                continue
            seen.add(item, origin)
    return done


def quietly(box: Outbox, limit: int, seconds: float) -> Optional[dict]:
    """For the Kindle's pull: never prints to stdout (that is the tar), never fails the pull.
    Returns what the Kindle should mirror (bookmarks.folder_ids), or None if that could not be worked out."""
    err = lambda line: print(line, file=sys.stderr)
    try:
        found = bookmarks.sources(err)
        sweep(box, Seen(), found, limit=limit, seconds=seconds, say=err)
        return bookmarks.folder_ids(found)
    except Exception as why:
        err("bookmark sweep failed: %s" % why)
        return None
