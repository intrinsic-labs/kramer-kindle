"""Writing and editing happen in the person's own editor, not in a text box
of ours: on the Kindle that is Neovim, already set up for e-ink."""
from __future__ import annotations

import curses
import os
import subprocess
import tempfile


def edit(text: str = "", context: str = "") -> str:
    """Opens the editor on `text` and returns what was saved. `context`, the
    story so far, is shown above a marker line and thrown away afterwards."""
    marker = "----- write below this line -----"
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        if context:
            f.write(context.rstrip("\n") + "\n" + marker + "\n")
        f.write(text)
    curses.def_prog_mode()
    curses.endwin()
    try:
        editor = os.environ.get("EDITOR") or "nvim"
        subprocess.call([editor, "+", f.name] if context else [editor, f.name])
        with open(f.name, encoding="utf-8") as saved:
            result = saved.read()
    finally:
        os.unlink(f.name)
        curses.reset_prog_mode()
    if context and marker in result:
        result = result.split(marker, 1)[1].lstrip("\n")
    return result.rstrip("\n")
