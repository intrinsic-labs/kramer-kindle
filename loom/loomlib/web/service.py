"""The page's requests, turned into Session calls. Generating runs on its own
thread: the page shows the words as they come, can move about the tree
meanwhile, and can stop it. Every change bumps `version`, which a waiting
page request (wait) is answered on."""
from __future__ import annotations

import threading
import time
from typing import Optional

from .. import busy, config, models, notes, opening, params, store
from ..engines import EngineError
from ..session import Session
from . import modelcard, notices, state

MOVES = ("parent", "child", "next", "prev")
WHILE_WRITING = MOVES + ("jump", "star", "set", "reset", "dismiss")   # what may be done while branches are being added
SAID_EVERY = 1.5          # seconds between showings of unfinished text: each is an e-ink redraw
IDLE_CLOSE = 600          # the local model is put down after this long unused, to give its memory back


class Service:
    def __init__(self, session: Session):
        self.session = session
        self.retiring = False
        self.resting = False
        self.busy: Optional[dict] = None
        self.status = config.problem or session.note      # a settings file or tree that could not be read, said once
        self.notice: Optional[dict] = None     # an error waiting to be read and dismissed
        self.version = 1
        self._changed = threading.Condition()
        self._used = time.time()
        threading.Thread(target=self._put_down_when_idle, daemon=True).start()

    def retire(self) -> bool:
        with self.session.lock:
            if self.busy:
                return False
            self.retiring = True
            return True

    def resume(self) -> None:
        with self.session.lock:
            self.retiring = False

    def begin(self) -> None:
        """Once the page can be answered: the model starts loading, and OpenRouter's list is read if it is the one in use."""
        self.session.engine.ready()
        if self.session.settings["engine"] == "openrouter" and models.has_key(self.session.settings):
            models.catalog().warm()

    # reading
    def reader(self) -> dict:
        with self.session.lock:
            return state.reader(self.session, self.busy, self.status, self.version, self.notice)

    def wait(self, have: int, seconds: float = 25) -> dict:
        """The state once it is no longer version `have` (or after `seconds`)."""
        with self._changed:
            self._changed.wait_for(lambda: self.version != have, seconds)
        return self.reader()

    def tree_map(self) -> list:
        with self.session.lock:
            return state.tree_map(self.session)

    def trees(self) -> list:
        return state.trees(self.session, store.names())

    def notes(self) -> dict:
        return {"rows": notes.listing()}

    def model_list(self, group: str = "") -> dict:
        try:
            return state.models(self.session.settings, group)
        except EngineError as err:
            return {"rows": [], "note": "", "notice": notices.of(err)}

    def model_card(self, model: str) -> dict:
        try:
            found = modelcard.card(self.session.settings, model)
        except EngineError as err:
            return {"notice": notices.of(err)}
        return found or {"notice": notices.plain("Unknown model", "OpenRouter's list has no %s now." % (model or "such model"))}

    def settings(self) -> dict:
        return state.settings(self.session)

    def below(self) -> dict:
        """What Delete would take with it: the part shown and how many under it."""
        with self.session.lock:
            node = self.session.tree.current
            return {"id": node.id, "below": sum(1 for _ in node.walk()) - 1, "is_root": node.parent is None}

    def system(self) -> dict:
        return state.system(self.session)

    # changing
    def _bump(self) -> None:
        with self._changed:
            self.version += 1
            self._changed.notify_all()

    def _open(self, name: str) -> None:
        old = self.session
        old.flush()                          # the place in the tree being left is kept
        self.session = Session(name, old.engine, old.settings)
        if self.session.note:
            self.status = self.session.note

    def do(self, action: str, body: dict) -> dict:
        self._used = time.time()
        if self.session.settings["engine"] == "openrouter":
            busy.touch()                    # someone is here: wake the radio before they press Generate
        session = self.session               # one session for the whole request: "open" replaces it
        refused = False
        if action == "cancel":
            session.cancel()
        elif action == "rest":
            self.rest()
        else:
            with session.lock:
                if self.retiring or self.resting:
                    self.status, refused = "The loom is closing. Open it again.", True
                elif self.busy and action not in WHILE_WRITING:      # asked under the lock: Generate sets it there
                    self.status, refused = "Still writing: Stop first.", True
                elif session is self.session:
                    if not self.busy:
                        self.status = ""
                    refused = self._act(action, body) is True
        self._bump()
        return dict(self.reader(), refused=refused)     # refused: nothing was done; the page keeps what was typed

    def _act(self, action: str, body: dict) -> Optional[bool]:
        """Does what the page asked; True when it could not and said why in the status."""
        s = self.session
        if action == "title":
            self.status = s.rename(body.get("text", "") if isinstance(body.get("text"), str) else "")
            return bool(self.status)
        if action in MOVES:
            s.move(action)
        elif action == "dismiss":
            self.notice = None
        elif action == "star":
            s.star()
        elif action == "delete" and body.get("id") in (None, s.tree.current.id):    # only the part the page asked about
            s.delete()
        elif action == "write":
            s.write(body.get("text", ""))
        elif action == "edit":
            s.edit(body.get("text", ""))
        elif action == "jump":
            node = s.tree.find(body.get("id", ""))
            if node is not None:
                s.jump(node)
        elif action == "set" and body.get("key") in params.BY_KEY:
            s.adjust(body["key"], bool(body.get("up")))
        elif action == "reset":
            s.reset()
        elif action == "style":
            models.style(s, str(body.get("to")))
        elif action == "effort" and body.get("to") in models.efforts(s.settings):
            models.effort(s, body["to"])
        elif action == "system":
            models.system(s, bool(body.get("on")), body.get("text") if isinstance(body.get("text"), str) else None)
        elif action == "open" and body.get("name") in store.names():
            self._open(body["name"])
        elif action == "new" and body.get("text", "").strip():
            self._start(body["text"])
        elif action == "from_note":
            self._from_note(body.get("id"))
        elif action == "model" and body.get("id"):
            try:
                models.choose(s, body["id"])
            except EngineError as err:
                self.notice = notices.of(err)
        elif action == "generate":
            self.busy = {"done": 0, "total": int(s.settings["branches"]), "text": "", "at": s.tree.current.id}
            threading.Thread(target=self._generate, args=(s,), daemon=True).start()

    def _start(self, text: str, named: str = "") -> None:
        self._open(store.fresh_name(named or text))
        self.session.write(text)

    def _from_note(self, name) -> None:
        """A new tree whose opening is a copy of a note's words. Only a plain file name of a note in the notes folder is taken."""
        try:
            text = notes.read(name)
        except notes.NoteError as err:
            self.status = str(err)
            return
        whole, (text, cut) = text, opening.fit(text)
        if not text.strip():
            self.status = "That note is empty."
            return
        self._start(text, whole)       # named from the note's beginning, even when only its end is kept
        if cut:
            self.status = "Long note: kept its last %d characters. The note is unchanged." % len(text)

    def _generate(self, session: Session) -> None:
        said = [0.0]

        def progress(done: int, total: int, text: str) -> None:
            if not self.busy:
                return
            finished = done != self.busy["done"]
            if not finished and time.time() - said[0] < SAID_EVERY:
                return
            said[0] = time.time()
            self.busy = dict(self.busy, done=done, total=total, text=text)
            self._bump()
        try:
            with busy.working():
                made = session.generate(progress)
            if not made and not session.cancelled:
                self.notice = notices.plain("Nothing came back", "The model returned no text. Generate again, or try "
                                            "another model or other settings.")
        except EngineError as err:
            self.notice = notices.of(err)
        except Exception as err:               # a fault of ours: said, not swallowed with the thread
            self.notice = notices.plain("Loom fault", "The loom tripped: %s." % (err or type(err).__name__))
        finally:
            self.busy = None
            self._used = time.time()
            self._bump()

    def _put_down_when_idle(self) -> None:
        while True:
            time.sleep(60)
            if not self.busy and time.time() - self._used > IDLE_CLOSE:
                self.session.engine.close()

    def rest(self) -> None:
        """Put down an idle model; home must never cancel generation."""
        session = self.session
        with session.lock:
            if self.busy:
                return
            # Fence Generate until the asynchronous unload finishes, without
            # blocking the HTTP reply or ordinary reads on model teardown.
            if self.resting:
                return
            self.resting = True
            session.flush()
            def put_down():
                try:
                    session.engine.close()
                finally:
                    with session.lock:
                        self.resting = False
            threading.Thread(target=put_down, daemon=True).start()

    def close(self) -> None:
        self.session.cancel()
        self.session.engine.close()
        self.session.flush()

    def leave(self) -> None:
        """The helper is being stopped: the model process is ended at once, without waiting for
        whatever holds it, and the place in the tree written unless a request is in the way."""
        self.session.engine.drop()
        if self.session.lock.acquire(timeout=2):
            try:
                self.session.flush()
            finally:
                self.session.lock.release()
