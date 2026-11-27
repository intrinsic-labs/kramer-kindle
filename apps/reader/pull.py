"""Fetch what the Mac has queued for this Kindle.

If the key file exists, ssh to the Mac with it (BatchMode, so it never asks
anything). The Mac's end is a forced command (bin/kindle-utility, which hands `reading` to bin/kindle-outbox) that answers
with a tar of its outbox. Each member is accepted only if it is a plain file
named <12 hex>.json; then `folder.json` (the ids in the Mac's bookmark folders) trims what the bookmarks dropped (mirror.py), and `sent <ids>` tells the Mac it can delete them. With no
key file, nothing happens. READER_PULL_SSH replaces the ssh command in tests."""
from __future__ import annotations

import io
import json
import os
import shlex
import subprocess
import tarfile
import threading
from typing import List, NamedTuple

from .ids import is_id
from .mirror import mirror
from .state import State
from .store import Saved, now_iso

MAX_TAR = 40 * 1024 * 1024
MAX_FILE = 4 * 1024 * 1024
FIELDS = ("id", "url", "title", "site", "saved", "blocks")


class Pulled(NamedTuple):
    fetched: int
    message: str


class Unpacked(NamedTuple):
    articles: dict        # {id: article}
    folder: object        # the parsed folder.json, or None


def unpack(tar_bytes: bytes) -> Unpacked:
    """What is safe in the tar: members named exactly <12 hex>.json (articles) or folder.json; the rest is ignored."""
    found: dict = {}
    folder = None
    try:
        tar = tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:")
    except tarfile.TarError:
        return Unpacked(found, folder)
    with tar:
        for member in tar:
            name = member.name
            if not (member.isreg() and name.endswith(".json") and (is_id(name[:-5]) or name == "folder.json") and member.size <= MAX_FILE):
                continue
            try:
                data = json.loads(tar.extractfile(member).read().decode("utf-8"))
            except (ValueError, OSError):
                continue
            if name == "folder.json":
                folder = data
            elif isinstance(data, dict) and isinstance(data.get("blocks"), list) and isinstance(data.get("url"), str):
                found[name[:-5]] = {"id": name[:-5], "url": data["url"], "title": str(data.get("title") or "Untitled"),
                                    "site": str(data.get("site") or ""), "saved": str(data.get("saved") or now_iso()),
                                    "from": data.get("from") if data.get("from") in ("safari", "brave", "manual") else "manual",
                                    "blocks": data["blocks"]}
    return Unpacked(found, folder)


class Pull:
    def __init__(self, saved: Saved, state: State, key: str, mac: str, command: str = ""):
        self.state = state
        self.saved, self.key, self.mac, self.command = saved, key, mac, command
        self._lock = threading.Lock()

    def configured(self) -> bool:
        return os.path.isfile(self.key)

    def _ssh(self, *words: str) -> List[str]:
        if self.command:
            return shlex.split(self.command) + list(words)
        return ["ssh", "-i", self.key, "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "ConnectTimeout=10",
                "-o", "ServerAliveInterval=10", self.mac] + list(words)

    def run(self) -> Pulled:
        if not self.configured():
            return Pulled(0, "Fetching from the Mac is not set up on this Kindle yet.")
        if not self._lock.acquire(blocking=False):
            return Pulled(0, "Already fetching.")
        try:
            return self._fetch()
        finally:
            self._lock.release()

    def _fetch(self) -> Pulled:
        try:
            done = subprocess.run(self._ssh("reading"), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90)
        except (OSError, subprocess.TimeoutExpired):
            return Pulled(0, "Couldn't reach the Mac.")
        if done.returncode != 0 or len(done.stdout) > MAX_TAR:
            return Pulled(0, "Couldn't reach the Mac.")
        stored, have = 0, []
        packed = unpack(done.stdout)
        removed = mirror(self.saved, self.state, packed.folder)
        for article_id, article in packed.articles.items():
            if self.saved.add(article):
                stored += 1
            have.append(article_id)
        if have:
            try:
                subprocess.run(self._ssh("reading", "sent", *have), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=60)
            except (OSError, subprocess.TimeoutExpired):
                pass                      # the Mac will offer them again; adding is skipped for what is here
        said = ["Fetched %d new page%s." % (stored, "" if stored == 1 else "s")] if stored else []
        if removed:
            said.append("Removed %d (no longer bookmarked)." % removed)
        return Pulled(stored, " ".join(said) or "Nothing new on the Mac.")

    def in_background(self, after: float = 0) -> None:
        """A pull on its own thread, `after` seconds from now (ssh's key exchange is heavy on this CPU: not at launch)."""
        if self.configured():
            timer = threading.Timer(after, self.run)
            timer.daemon = True
            timer.start()
