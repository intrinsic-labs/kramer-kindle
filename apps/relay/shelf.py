"""The last copy of each screen, so the page can draw at once and catch up after.

A screen that is on the shelf is answered from it immediately, and one worker
thread fetches it again in the background; the page then waits on `wait()` and
redraws only if the new copy differs. Copies are also written to disk, so the
app opens with something to show, and are ignored once older than `keep`: a
Kindle that has been away from the Mac for a day shows nothing old. Each copy
carries the build that made it (`build`, relay/httpd.py build_of); one made by
another build is a view of another shape, and is dropped, never answered.

A drop retires what is still pending for its key: a fetch queued or in flight when the key was dropped is
discarded when it lands, never stored, unless the key was asked for again since (refresh, warm or put). A key
dropped because nothing will read it again (chatroutes.py's older catch-up marks) stays gone. That holds for every
read out when the drop lands: the page's own (get) answers the page but is not kept, and a copy being read from disk
is not held. So the shelf holds only keys still asked for.

Reads of one key that overlap keep the newest: a copy is kept only if its read began after the key's last drop and
after the read whose copy is held (relay/marks.py), whichever finishes first. A put is a read that has just begun.

A refresh asked for while the key's fetch is in flight joins that fetch. That is sound because every write drops its
keys: a refresh after a drop is not joined but asked again once the stale fetch lands. The worker's keeping, its
asking again and its letting go of the key are one step under the lock, so no refresh falls between them.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import queue
import threading
import time
from contextlib import contextmanager
from typing import Callable, Optional, Tuple

from .marks import Marks

NOW, SOON, LAST = 0, 1, 2      # the worker's order: what is on screen, what may be opened next, slow extras
AHEAD = 300      # a read ahead (a screen he may open next) of a copy younger than this is answered from it, not fetched again


class Shelf:
    def __init__(self, directory: str, keep: int = 7 * 24 * 3600, settle: int = 20, build: str = "", ahead: int = AHEAD):
        self.dir, self.keep, self.settle, self.build, self.ahead = directory, keep, settle, build, ahead
        os.makedirs(directory, mode=0o700, exist_ok=True)
        self._held: dict = {}
        self._marks = Marks()        # which read's copy is newest; only for keys with a read out
        self._busy: set = set()
        self._retired: set = set()   # keys dropped while a fetch of theirs was pending, and not asked for since: it is discarded
        self._queued: dict = {}      # key -> (rank, ticket) of its fetch still waiting in the queue; an older ticket is skipped
        self._changed = threading.Condition()
        self._disk = threading.Lock()
        self._dropping: dict = {}    # key -> count of in-flight drop() calls unlinking its disk file
        self._jobs: queue.PriorityQueue = queue.PriorityQueue()
        self._order = itertools.count()
        threading.Thread(target=self._work, daemon=True).start()

    def _file(self, key: str) -> str:
        return os.path.join(self.dir, hashlib.sha1(key.encode()).hexdigest()[:20] + ".json")

    def _prune(self) -> None:
        with self._disk:
            for name in os.listdir(self.dir):
                path = os.path.join(self.dir, name)
                try:
                    if time.time() - os.path.getmtime(path) > self.keep:
                        os.remove(path)
                except OSError:
                    pass

    def _find(self, key: str) -> Optional[dict]:
        entry = self._held.get(key)
        if entry is None:
            with self._changed:
                if self._dropping.get(key, 0) > 0:
                    return None
                tick = self._marks.begin(key)
            try:
                try:
                    with open(self._file(key), encoding="utf-8") as f:
                        entry = json.load(f)
                except (OSError, ValueError):
                    return None
                with self._changed:      # dropped while it was read: it stays gone; a newer copy kept: that one
                    if self._dropping.get(key, 0) > 0:
                        return None
                    entry = self._held.setdefault(key, entry) if self._marks.current(key, tick) else self._held.get(key)
                if entry is None:
                    return None
            finally:
                with self._changed:
                    self._marks.end(key)
        if entry.get("build", "") != self.build:      # kept by another build: another shape
            self._held.pop(key, None)
            return None
        return entry if time.time() - entry["at"] <= self.keep else None

    def peek(self, key: str):
        """The copy held now, if any, without asking for a newer one."""
        entry = self._find(key)
        return entry["data"] if entry else None

    def held(self, key: str) -> Optional[dict]:
        """The entry held now ({data, stamp, at, build}), if any, without asking for a newer one."""
        return self._find(key)

    @contextmanager
    def _reading(self, key: str):
        """A read of key out, from its tick until it ends however it ends."""
        with self._changed:
            tick = self._marks.begin(key)
        try:
            yield tick
        finally:
            with self._changed:
                self._marks.end(key)

    def put(self, key: str, data) -> dict:
        """Stores what a route just read. A background fetch of the same key that
        began earlier is from before it, and is not kept."""
        with self._reading(key) as tick:
            return self._answer(key, self._entry(data), tick)

    def _answer(self, key: str, entry: dict, tick: int) -> dict:
        """The entry for what a route read, its read begun at `tick`: kept unless the key was dropped since, or a read
        begun later has kept its own copy. Not kept, it still answers the read that asked."""
        with self._changed:
            kept = self._keep_mem(key, entry, tick)
            if kept is None:
                return entry
            self._retired.discard(key)
        self._write_disk(key, kept)
        return kept

    def _entry(self, data) -> dict:
        stamp = hashlib.sha1(json.dumps(data, sort_keys=True).encode()).hexdigest()[:12]
        return {"data": data, "stamp": stamp, "at": time.time(), "build": self.build}

    def _write_disk(self, key: str, entry: dict) -> None:
        """Persist entry outside self._changed so disk I/O never blocks readers or wait()."""
        payload = json.dumps(entry).encode("utf-8")
        target = self._file(key)
        part = "%s.%d.part" % (target, threading.get_ident())
        with self._disk:
            if self._held.get(key) is not entry:
                return
            try:
                fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "wb") as f:
                    f.write(payload)
                os.replace(part, target)
            except OSError:      # a full or missing cache folder costs the copy on disk, not the answer
                pass

    def _keep_mem(self, key: str, entry: dict, tick: int) -> Optional[dict]:
        """In-memory half of _store, called under self._changed."""
        if not self._marks.current(key, tick):
            return None
        self._marks.kept(key, tick)
        self._held[key] = entry
        self._changed.notify_all()
        return entry

    def _store(self, key: str, entry: dict, tick: int) -> Optional[dict]:
        """Keeps `entry`, its read begun at `tick`, only if that read is still the newest (relay/marks.py): the check
        and the keeping in memory are one step under the lock, so a write's drop() can't land between
        them and have a fetch from before it put back. None when it was not kept."""
        with self._changed:
            kept = self._keep_mem(key, entry, tick)
        if kept is not None:
            self._write_disk(key, kept)
        return kept

    def drop(self, *keys: str) -> None:
        """After a write, or once nothing will read them again: the next read of these waits for the Mac's answer,
        and a fetch of theirs still queued or in flight is discarded, unless the key is asked for again first."""
        with self._changed:
            for key in keys:
                self._marks.dropped(key)
                if key in self._busy:
                    self._retired.add(key)
                self._held.pop(key, None)
                self._dropping[key] = self._dropping.get(key, 0) + 1
        try:
            with self._disk:
                for key in keys:
                    if key not in self._held:
                        try:
                            os.remove(self._file(key))
                        except OSError:
                            pass
        finally:
            with self._changed:
                for key in keys:
                    n = self._dropping.get(key, 0) - 1
                    if n > 0:
                        self._dropping[key] = n
                    else:
                        self._dropping.pop(key, None)

    def get(self, key: str, now: Callable, later: Callable, fresh: bool = False, ahead: bool = False) -> Tuple[dict, bool]:
        """(entry, stale). Stale means a newer copy is being fetched: wait(). A read ahead (ahead) takes a copy only
        minutes old as it is, and fetches an older one again last, behind what is on screen and what may be opened next.
        A drop that lands while this read is out (a newer catch-up trimming its mark) leaves it answered, not kept."""
        with self._reading(key) as tick:
            entry = None if fresh else self._find(key)
            if entry is None and not fresh:
                entry = self._landing(key)        # already being fetched: don't ask the Mac twice
                if entry is not None:
                    return entry, False
            if entry is None:
                return self._answer(key, self._entry(now()), tick), False
        if time.time() - entry["at"] < (self.ahead if ahead else self.settle):
            return entry, False
        self.refresh(key, later, LAST if ahead else NOW)
        return entry, True

    def _landing(self, key: str, seconds: int = 8) -> Optional[dict]:
        end = time.time() + seconds
        with self._changed:
            while key in self._busy and time.time() < end:
                self._changed.wait(end - time.time())
        return self._find(key)

    def refresh(self, key: str, fetch: Callable, rank: int = SOON) -> None:
        """Fetches key again behind the page. Asked again sooner while the fetch still waits in the queue (a screen read
        ahead, then opened), it moves up: a ticket at the new rank, and the old one is skipped."""
        with self._changed:
            self._retired.discard(key)      # asked for: a fetch still pending from before a drop is wanted again
            if key in self._busy:
                queued = self._queued.get(key)
                if queued is None or rank >= queued[0]:
                    return
            self._busy.add(key)
            self._queue(key, fetch, rank)

    def _queue(self, key: str, fetch: Callable, rank: int) -> None:      # under the lock
        ticket = next(self._order)
        self._queued[key] = (rank, ticket)
        self._jobs.put((rank, ticket, key, fetch))

    def warm(self, key: str, fetch: Callable) -> None:
        """Fetches what isn't here yet, behind anything the page is waiting on."""
        if self._find(key) is None:
            self.refresh(key, fetch, SOON)

    def close(self) -> None:
        """Stop the background worker thread so a hosted app can be unloaded cleanly."""
        self._jobs.put((-1, -1, None, None))

    def _work(self) -> None:
        try:
            self._prune()
        except OSError:
            pass
        while True:
            rank, ticket, key, fetch = self._jobs.get()
            if key is None:
                return
            with self._changed:
                if self._queued.get(key, (None, None))[1] != ticket:      # moved up: fetched by its newer ticket
                    continue
                del self._queued[key]
                if key in self._retired:      # dropped while it waited, and not asked for since: not fetched at all
                    self._retired.discard(key)
                    self._busy.discard(key)
                    self._changed.notify_all()
                    continue
                tick = self._marks.begin(key)      # taken with the check: a drop after it is one this fetch is from before
            try:
                entry = self._entry(fetch())
            except Exception:      # unreachable Mac, a screen that no longer exists: the old copy stands
                entry = None
            kept = None
            with self._changed:
                # One step: keep the copy, ask again, or let the key go. A drop and a refresh landing after the fetch
                # are seen here, or come after the key is let go and fetch it anew; neither is lost between.
                # Dropped meanwhile and not replaced, this copy is from before the drop: asked for again since (a
                # write's drop, then a refresh), it is asked for once more; otherwise (retired) it is discarded.
                if entry is not None:
                    kept = self._keep_mem(key, entry, tick)
                if (entry is not None and kept is None
                        and key not in self._held and key not in self._retired):
                    self._queue(key, fetch, rank)
                else:
                    self._busy.discard(key)
                    self._retired.discard(key)
                self._marks.end(key)
                self._changed.notify_all()
            if kept is not None:
                self._write_disk(key, kept)

    def wait(self, key: str, have: str, seconds: int = 25) -> Optional[dict]:
        """The entry once it differs from `have`; None if the refresh ended
        (or the time ran out) without a change."""
        end = time.time() + seconds
        with self._changed:
            while True:
                entry = self._held.get(key)
                if entry and entry["stamp"] != have:
                    return entry
                left = end - time.time()
                if key not in self._busy or left <= 0:
                    return None
                self._changed.wait(left)
