"""The notes: plain-text files in one folder on the Kindle's storage, with one
level of folders. A note's id is its path there (`Ideas/Loom.md`). Its file is
named after its title (the first line), so saving a note whose title changed
renames it and answers with the new id. Deleting moves a note to `.trash`;
nothing here removes a note's words for good."""
from __future__ import annotations

import os
import threading
import time
from typing import List, Optional

from . import tags
from .names import TRASH, clean, file_title, safe_folder, safe_id, title

LINE = 140
BIGGEST = 2 * 1024 * 1024


class NoteError(Exception):
    pass


class Library:
    def __init__(self, root: str):
        self.root = root
        self.one = threading.Lock()
        self._seen: dict = {}       # path -> (mtime, size, summary), so the list doesn't reread every file
        self._made: dict = {}       # a page's token for a new note -> its id, so a repeated "new" is not a second note
        os.makedirs(root, exist_ok=True)      # here and nowhere else: a write finding it gone must fail, not make a new one
        self._sweep()

    def _sweep(self) -> None:
        """Half-written files (`.part`) left by a power cut or a full disk; the note they were meant for is untouched."""
        for folder in [""] + sorted(n for n in os.listdir(self.root) if os.path.isdir(os.path.join(self.root, n))):
            here = os.path.join(self.root, folder)
            for name in os.listdir(here):
                if name.endswith(".part") and os.path.isfile(os.path.join(here, name)):
                    try:
                        os.remove(os.path.join(here, name))
                    except OSError:
                        pass

    def _need_root(self) -> None:
        if not os.path.isdir(self.root):
            raise NoteError("The notes folder is not there (is the Kindle's storage connected to a computer?). Nothing was written.")

    # -- paths --
    def _path(self, note_id: str) -> str:
        safe = safe_id(note_id)
        if not safe:
            raise NoteError("That is not a note.")
        return os.path.join(self.root, *safe.split("/"))

    def _dir(self, folder: str) -> str:
        if not folder:
            return self.root
        if not safe_folder(folder):
            raise NoteError("That is not a folder name.")
        return os.path.join(self.root, folder)

    def _free(self, folder: str, name: str, keep: str = "") -> str:
        """An id in that folder for that title that no other note has (FAT ignores case)."""
        here = self._dir(folder)
        taken = {n.lower() for n in os.listdir(here)} if os.path.isdir(here) else set()
        taken.discard(os.path.basename(keep).lower())
        n, base = 1, clean(name)
        while True:
            file = "%s%s.md" % (base, "" if n == 1 else " %d" % n)
            if file.lower() not in taken:
                return (folder + "/" if folder else "") + file
            n += 1

    # -- reading --
    def folders(self) -> List[str]:
        return sorted((n for n in os.listdir(self.root)
                       if not n.startswith(".") and os.path.isdir(os.path.join(self.root, n)) and safe_folder(n)), key=str.lower)

    def _summary(self, note_id: str) -> Optional[dict]:
        path = os.path.join(self.root, *note_id.split("/"))
        try:
            stat = os.stat(path)
        except OSError:
            return None
        held = self._seen.get(path)
        if held and held[0] == stat.st_mtime and held[1] == stat.st_size:
            return held[2]
        text = self._text(path)
        body = [l.strip() for l in text.split("\n") if l.strip()]
        summary = {"id": note_id, "title": title(text) or "Untitled", "line": body[1][:LINE] if len(body) > 1 else "",
                   "folder": note_id.split("/")[0] if "/" in note_id else "", "tags": tags.find(text),
                   "at": int(stat.st_mtime), "words": len(text.split()), "low": text.lower()}
        self._seen[path] = (stat.st_mtime, stat.st_size, summary)
        return summary

    @staticmethod
    def _text(path: str) -> str:
        with open(path, "rb") as f:
            return f.read(BIGGEST).decode("utf-8", errors="replace").replace("\r\n", "\n")

    def _ids(self) -> List[str]:
        out = []
        for folder in [""] + self.folders():
            here = self._dir(folder)
            out.extend((folder + "/" if folder else "") + n for n in os.listdir(here)
                       if n.endswith(".md") and not n.startswith(".") and os.path.isfile(os.path.join(here, n)))
        return [i for i in out if safe_id(i)]

    def _all(self) -> List[dict]:
        """Every note's summary: one pass over the folder, and the cache forgets files that are gone or renamed."""
        ids = self._ids()
        found = [s for s in (self._summary(i) for i in ids) if s]
        live = {os.path.join(self.root, *i.split("/")) for i in ids}
        for path in [p for p in self._seen if p not in live]:
            del self._seen[path]
        return found

    def notes(self, folder: Optional[str] = None, tag: str = "", q: str = "") -> List[dict]:
        """Newest first. folder=None is every note; '' is the notes in no folder."""
        found = self._all()
        if folder is not None:
            found = [s for s in found if s["folder"] == folder]
        if tag:
            found = [s for s in found if tags.has(s["tags"], tag)]
        for word in q.lower().split():
            found = [s for s in found if word in s["low"]]
        found.sort(key=lambda s: -s["at"])
        return [{k: v for k, v in s.items() if k != "low"} for s in found]

    def tags(self, found: Optional[List[dict]] = None) -> List[dict]:
        count: dict = {}
        for s in (self._all() if found is None else found):
            for tag in s.get("tags", []):
                key = tag.lower()
                count[key] = (count.get(key, (tag, 0))[0], count.get(key, (tag, 0))[1] + 1)
        return [{"tag": tag, "count": n} for tag, n in sorted(count.values(), key=lambda t: t[0].lower())]

    def shelves(self) -> dict:
        """The menu's counts, from one pass over the notes."""
        every = self._all()
        folders = self.folders()
        return {"all": len(every), "loose": len([n for n in every if not n["folder"]]),
                "folders": [{"name": f, "count": len([n for n in every if n["folder"] == f])} for f in folders],
                "tags": self.tags(every)}

    def read(self, note_id: str) -> dict:
        """A note to edit. One that is too big, or is not UTF-8, is refused: the page would hold a cut or altered
        copy and saving it would write that over the file. (Line endings: see _crlf.)"""
        path = self._path(note_id)
        if not os.path.isfile(path):
            raise NoteError("That note is not here any more.")
        if os.path.getsize(path) > BIGGEST:
            raise NoteError("This note is bigger than 2 MB. Notes does not open it, so it can't be cut short; it is still in the folder.")
        with open(path, "rb") as f:
            raw = f.read()
        try:
            text = raw.decode("utf-8").replace("\r\n", "\n")
        except UnicodeDecodeError:
            raise NoteError("This file is not plain UTF-8 text. Notes does not open it, so it can't be altered; it is still in the folder.")
        return {"id": safe_id(note_id), "text": text, "at": int(os.stat(path).st_mtime)}

    @staticmethod
    def _crlf(path: str) -> bool:
        """A note that was written with Windows line endings keeps them when it is saved."""
        try:
            with open(path, "rb") as f:
                return b"\r\n" in f.read(8192)
        except OSError:
            return False

    # -- writing --
    @staticmethod
    def _put(path: str, text: str, crlf: bool = False) -> None:
        """Whole or not at all: the words go to a .part file first, and a failure (a full disk) takes it away again."""
        try:
            with open(path + ".part", "w", encoding="utf-8", newline="\r\n" if crlf else "\n") as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            os.replace(path + ".part", path)
        except BaseException:
            try:
                os.remove(path + ".part")
            except OSError:
                pass
            raise

    def new(self, folder: str = "", text: str = "", token: str = "") -> dict:
        """token: the page's own name for this note, so a "new" sent again (its answer was lost) writes the
        words into the note the first one made instead of making a second."""
        token = str(token or "")[:40]
        if token and token in self._made and os.path.isfile(self._path(self._made[token])):
            return self.save(self._made[token], text)
        with self.one:
            self._need_root()
            os.makedirs(self._dir(folder), exist_ok=True)
            note_id = self._free(folder, file_title(text) or time.strftime("Note %Y-%m-%d %H.%M"))
            self._put(self._path(note_id), text)
            if token:
                if len(self._made) > 50:
                    self._made.clear()
                self._made[token] = note_id
            return {"id": note_id}

    def save(self, note_id: str, text: str) -> dict:
        """Writes the words, and renames the file when the title changed. A note that
        was deleted or moved meanwhile is written again where it was: words are never dropped."""
        if len(text.encode("utf-8")) > BIGGEST:
            raise NoteError("This note is too long to save here (2 MB).")
        with self.one:
            self._need_root()
            path = self._path(note_id)
            folder = note_id.split("/")[0] if "/" in note_id else ""
            if os.path.isfile(path) and os.path.getsize(path) > BIGGEST:
                raise NoteError("That file is bigger than 2 MB: Notes does not write over it.")
            os.makedirs(self._dir(folder), exist_ok=True)
            self._put(path, text, self._crlf(path))
            named = file_title(text)
            wanted = self._free(folder, named, keep=note_id) if named else note_id
            before = safe_id(note_id)
            if wanted.lower() != before.lower():
                os.replace(path, self._path(wanted))
                self._seen.pop(path, None)
                note_id = wanted
                for token in [t for t, i in self._made.items() if i == before]:
                    self._made[token] = note_id
            return {"id": safe_id(note_id), "saved": int(time.time())}

    def move(self, note_id: str, folder: str) -> dict:
        with self.one:
            path = self._path(note_id)
            if not os.path.isfile(path):
                raise NoteError("That note is not here any more.")
            self._need_root()
            os.makedirs(self._dir(folder), exist_ok=True)
            same = (note_id.split("/")[0] if "/" in note_id else "") == folder
            moved = self._free(folder, os.path.basename(path)[:-3], keep=note_id if same else "")
            os.replace(path, self._path(moved))
            self._seen.pop(path, None)
            return {"id": moved}

    def delete(self, note_id: str) -> dict:
        """To .trash, under a name that says when: it still reaches the Mac's backup."""
        with self.one:
            path = self._path(note_id)
            if not os.path.isfile(path):
                return {"deleted": False}
            self._need_root()
            os.makedirs(os.path.join(self.root, TRASH), exist_ok=True)
            stamp, n = time.strftime("%Y%m%d-%H%M%S"), 1
            while True:      # two notes trashed in one second must not take each other's place
                name = "%s%s %s" % (stamp, "" if n == 1 else " %d" % n, os.path.basename(path))
                if not os.path.exists(os.path.join(self.root, TRASH, name)):
                    break
                n += 1
            os.replace(path, os.path.join(self.root, TRASH, name))
            self._seen.pop(path, None)
            return {"deleted": True}

    def add_folder(self, name: str) -> dict:
        made = clean(name, "")
        if not made or made.startswith("."):
            raise NoteError("A folder needs a name.")
        with self.one:
            self._need_root()
            if made.lower() in (f.lower() for f in self.folders()):
                raise NoteError("There is already a folder called %s." % made)
            os.makedirs(os.path.join(self.root, made))
            return {"folder": made}

    def remove_folder(self, name: str) -> dict:
        """Only an empty folder. What is left in it that is not a note (dot files, half-written .part files) goes with it."""
        with self.one:
            here = self._dir(name)
            if not name or not os.path.isdir(here):
                raise NoteError("That folder is not here.")
            left = os.listdir(here)
            if [n for n in left if not n.startswith(".") and not n.endswith(".part")]:
                raise NoteError("Move or delete its notes first: only an empty folder can be removed.")
            for n in left:
                os.remove(os.path.join(here, n))
            os.rmdir(here)
            return {"removed": name}
