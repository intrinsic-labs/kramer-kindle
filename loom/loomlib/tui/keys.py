"""Every key, in one place: the app dispatches from this table and the help
screen is printed from it, so the two cannot drift apart."""
from __future__ import annotations

import curses

# (keys, action, what the help screen says)
BINDINGS = [
    (("g", " "), "generate", "generate continuations"),
    (("w",), "write", "write the next part yourself (opens the editor)"),
    (("e",), "edit", "edit this part (opens the editor)"),
    (("KEY_LEFT", "h"), "parent", "back to the part before"),
    (("KEY_RIGHT", "l", "\n"), "child", "on to the next part"),
    (("KEY_DOWN", "j"), "next", "next alternative"),
    (("KEY_UP", "k"), "prev", "previous alternative"),
    (("s",), "star", "star / unstar this part"),
    (("m",), "map", "map of the whole tree"),
    (("d",), "delete", "delete this part and all under it"),
    (("KEY_PPAGE", "b"), "page_up", "scroll the text up"),
    (("KEY_NPAGE", "f"), "page_down", "scroll the text down"),
    (("+",), "more", "one more continuation per generate"),
    (("-",), "fewer", "one fewer"),
    (("]",), "longer", "longer branches"),
    (("[",), "shorter", "shorter branches"),
    (("}",), "hotter", "temperature up (the other settings: loom --set)"),
    (("{",), "cooler", "temperature down"),
    (("r",), "redraw", "redraw the screen (clears e-ink ghosts)"),
    (("?",), "help", "this list"),
    (("q",), "quit", "quit (everything is already saved)"),
]

LABELS = {"KEY_LEFT": "Left", "KEY_RIGHT": "Right", "KEY_UP": "Up", "KEY_DOWN": "Down",
          "KEY_PPAGE": "PgUp", "KEY_NPAGE": "PgDn", "\n": "Enter", " ": "Space"}

_BY_KEY = {key: action for keys, action, _ in BINDINGS for key in keys}


def name(code) -> str:
    """curses gives a str for characters and a KEY_ name for the rest."""
    if isinstance(code, str):
        return "\n" if code == "\r" else code
    return curses.keyname(code).decode()


def action_for(code) -> str:
    return _BY_KEY.get(name(code), "")


def help_lines() -> list:
    return ["%-14s %s" % (" ".join(LABELS.get(k, k) for k in keys), text) for keys, _, text in BINDINGS]
