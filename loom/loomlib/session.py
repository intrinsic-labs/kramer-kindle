"""What a person does with a loom, whichever screen they do it from. Every
change to the words is saved straight away, so a dead battery never costs a
branch. Only moving about is saved a little later (PLACE_KEPT_AFTER): an arrow
tap does not rewrite the whole tree, and a loom stopped before then reopens
one place back, with every word."""
from __future__ import annotations

import os
import threading
from typing import Callable, List, Optional

from . import config, params, store
from .engines import EngineError
from .tree import AI, PROMPT, Node, Tree


PLACE_KEPT_AFTER = 5      # seconds after the last move that the place in the tree is written


class Session:
    def __init__(self, name: str, engine, settings: dict):
        self.name = name
        self.path = store.path_for(name)
        self.note = ""                    # said once on screen: why this is not the tree that was asked for
        try:
            self.tree: Tree = store.load(self.path)
        except store.Unreadable as err:
            self.tree = Tree()
            aside = str(err)
            if not aside:                 # it could not even be moved: the new one goes under another name
                self.name = store.fresh_name(name)
                self.path = store.path_for(self.name)
            self.note = "%s could not be read%s; this is a fresh tree." % (
                name, ": it is kept as %s" % os.path.basename(aside) if aside else "")
        self.engine = engine
        self.settings = settings
        self._cancelled = False
        self.lock = threading.RLock()     # held around every change to the tree, by whoever makes it
        self._place_moved = False
        self._timer: Optional[threading.Timer] = None

    def save(self) -> None:
        with self.lock:
            store.save(self.tree, self.path)
            self._place_moved = False

    def flush(self) -> None:
        """Writes the place in the tree if it moved since the last save."""
        with self.lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            if self._place_moved:
                self.save()

    def _moved(self) -> None:
        with self.lock:
            self._place_moved = True
            if self._timer is None:
                self._timer = threading.Timer(PLACE_KEPT_AFTER, self.flush)
                self._timer.daemon = True
                self._timer.start()

    def rename(self, title: str) -> str:
        """Gives the loom a new title, which is its file's name. "" when done (or unchanged), else why not."""
        new = store.clean_title(title)
        if not new:
            return "A title needs a name."
        with self.lock:
            if new == self.name:
                return ""
            try:
                self.flush()                       # the place in the tree goes into the file before it moves
                self.path = store.rename(self.path, new)
            except store.Taken:
                return "Another loom is already called %s." % new
            except OSError:
                return "The loom could not be renamed."
            self.name = new
        return ""

    def use(self, engine) -> None:
        """Changes which model writes from here on."""
        old, self.engine = self.engine, engine
        old.cancel()
        if type(engine) is not type(old):  # a model held in memory is given back when another kind takes over,
            threading.Thread(target=old.close, daemon=True).start()     # behind the screen: nothing waits on it

    # moving (the place is kept too, so the loom reopens where it was left)
    def move(self, how: str) -> bool:
        tree = self.tree
        moved = {"parent": tree.to_parent, "child": tree.to_child,
                 "next": lambda: tree.to_sibling(1), "prev": lambda: tree.to_sibling(-1)}[how]()
        if moved:
            self._moved()
        return moved

    def jump(self, node: Node) -> None:
        for step in self.tree.path(node):
            self.tree.go(step)
        self._moved()

    # writing
    def write(self, text: str) -> Optional[Node]:
        if not text:
            return None
        node = self.tree.go(self.tree.add_child(text, PROMPT))
        self.save()
        return node

    def edit(self, text: str) -> None:
        self.tree.current.text = text
        self.save()

    def star(self) -> bool:
        node = self.tree.current
        node.starred = not node.starred
        self.save()
        return node.starred

    def delete(self) -> bool:
        done = self.tree.delete()
        if done:
            self.save()
        return done

    def adjust(self, knob: str, up: bool) -> float:
        """Turns a knob one step and remembers it for next time."""
        turned = params.BY_KEY[knob].turned(self.settings.get(knob), up)
        self.settings[knob] = turned
        config.save(self.settings)
        return turned

    def reset(self) -> None:
        """Every sampler setting back to where the loom starts them."""
        for knob in params.KNOBS:
            if knob.sampler:
                self.settings[knob.key] = knob.default
        config.save(self.settings)

    # generating
    def prompt(self) -> str:
        """The tail of the story, at most `context_chars` long. The window
        starts on a fixed step rather than sliding one character at a time, so
        consecutive prompts share a beginning and the engine's cache can skip it."""
        text, limit = self.tree.text_through(), int(self.settings["context_chars"])
        if len(text) <= limit:
            return text
        step = max(1, limit // 2)
        return text[-(-(len(text) - limit) // step) * step:]

    def generate(self, progress: Callable[[int, int, str], None] = lambda done, total, text: None) -> List[Node]:
        """Adds `branches` continuations under the current node. The reader is
        moved to the first as soon as it exists, so it can be read while the
        rest are written; progress(done, total, text so far) is called as the
        work goes. Stops early, keeping what it has, if cancelled."""
        parent, prompt, total = self.tree.current, self.prompt(), int(self.settings["branches"])
        if not prompt.strip():
            raise EngineError("nothing to continue yet: w writes the opening")
        self.flush()
        made: List[Node] = []
        self._cancelled = False
        progress(0, total, "")
        writing = self.engine.branches(prompt, total, int(self.settings["tokens"]), params.sampling(self.settings),
                                       lambda i, text: progress(len(made), total, text))
        for text in writing:
            if self._cancelled:
                break
            if text.strip():
                with self.lock:
                    made.append(self.tree.add_child(text, AI, parent))
                    if len(made) == 1 and self.tree.current is parent:
                        self.tree.go(made[0])
                    self.save()
            progress(len(made), total, "")
        return made

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    def cancel(self) -> None:
        self._cancelled = True
        self.engine.cancel()
