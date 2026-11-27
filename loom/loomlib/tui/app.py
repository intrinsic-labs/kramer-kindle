"""The keyboard loom: reads a key, does the thing, redraws once."""
from __future__ import annotations

import curses

from .. import config, params
from ..engines import EngineError
from ..session import Session
from . import editor, keys, reader, treemap


class App:
    def __init__(self, win, session: Session):
        self.win, self.session = win, session
        self.scroll = 0
        self.status = config.problem or session.note     # a settings file or tree that could not be read
        self.scroll_max = 0

    # each action returns False to quit
    def run(self) -> None:
        curses.curs_set(0)
        self.win.keypad(True)
        while True:
            self.draw()
            self.status = ""
            action = keys.action_for(self.win.get_wch())
            if action == "quit":
                return
            if action:
                getattr(self, "do_" + action)()

    def draw(self) -> None:
        s = self.session
        self.scroll_max = reader.draw(self.win, s.tree, s.name, s.engine.name, s.settings,
                                      self.scroll, self.status)

    def _moved(self, moved: bool, otherwise: str) -> None:
        self.scroll = 0
        if not moved:
            self.status = otherwise

    def do_parent(self): self._moved(self.session.move("parent"), "this is the beginning")
    def do_child(self): self._moved(self.session.move("child"), "end of branch: g to generate, w to write")
    def do_next(self): self._moved(self.session.move("next"), "no alternatives here")
    def do_prev(self): self._moved(self.session.move("prev"), "no alternatives here")

    def do_page_up(self): self.scroll = min(self.scroll_max, self.scroll + self._page())
    def do_page_down(self): self.scroll = max(0, self.scroll - self._page())
    def _page(self) -> int: return max(1, self.win.getmaxyx()[0] - 5)

    def do_generate(self) -> None:
        def progress(done: int, total: int, text: str) -> None:
            said = " ".join(text.split())[-40:]
            self.status = "writing %d of %d (Ctrl-C stops) %s" % (min(done + 1, total), total, said)
            self.draw()
        try:
            made = self.session.generate(progress)
            self.status = "" if made else "the model returned nothing"
        except KeyboardInterrupt:
            self.session.cancel()
            self.status = "stopped"
        except EngineError as err:
            self.status = "%s: %s" % (err.title, err) if err.title else str(err)
        self.scroll = 0

    def do_write(self) -> None:
        text = editor.edit("", self.session.tree.text_through()[-600:])
        self.status = "" if self.session.write(text) else "nothing written"
        self.win.clear()

    def do_edit(self) -> None:
        self.session.edit(editor.edit(self.session.tree.current.text))
        self.win.clear()

    def do_star(self) -> None:
        self.status = "starred" if self.session.star() else "unstarred"

    def do_delete(self) -> None:
        node = self.session.tree.current
        if node.parent is None:
            self.status = "the first part cannot be deleted; e edits it"
            return
        self.status = "delete this part and %d below it?  y / n" % (sum(1 for _ in node.walk()) - 1)
        self.draw()
        self.status = "deleted" if self.win.get_wch() == "y" and self.session.delete() else "kept"

    def do_map(self) -> None:
        picked = treemap.choose(self.win, self.session.tree)
        if picked is not None:
            self.session.jump(picked)
        self.scroll = 0

    def _knob(self, knob: str, up: bool, unit: str) -> None:
        self.session.adjust(knob, up)
        self.status = "%s %s" % (params.BY_KEY[knob].shown(self.session.settings[knob]), unit)

    def do_more(self): self._knob("branches", True, "branches per generate")
    def do_fewer(self): self._knob("branches", False, "branches per generate")
    def do_longer(self): self._knob("tokens", True, "tokens per branch")
    def do_shorter(self): self._knob("tokens", False, "tokens per branch")

    def do_hotter(self): self._knob("temperature", True, "temperature")
    def do_cooler(self): self._knob("temperature", False, "temperature")

    def do_redraw(self) -> None:
        self.win.clear()

    def do_help(self) -> None:
        height, width = self.win.getmaxyx()
        self.win.erase()
        self.win.addnstr(0, 0, "Keys".ljust(width - 1), width - 1, curses.A_REVERSE)
        for row, line in enumerate(keys.help_lines()[:height - 2]):
            self.win.addnstr(1 + row, 0, line, width - 1)
        self.win.addnstr(height - 1, 0, "any key to go back".ljust(width - 1), width - 1, curses.A_REVERSE)
        self.win.refresh()
        self.win.get_wch()


def main(session: Session) -> None:
    curses.wrapper(lambda win: App(win, session).run())
