"""JSON for trees, read and written without recursion. A tree on disk nests one
object per part, so a long story is thousands of objects deep: deeper than
Python's own json goes (its writer stops near 500 parts, its reader depends on
the thread's stack). Values that are not objects or lists are still json's."""
from __future__ import annotations

import json
import re
from typing import Any, Iterator

_SPACE = re.compile(r"[ \t\n\r]*")
_scalar = json.JSONDecoder().raw_decode
_write = json.JSONEncoder(ensure_ascii=False).encode


def pieces(value: Any) -> Iterator[str]:
    """The text of `value` as json.dumps would write it (", " and ": "), a piece at a time."""
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, _Text):
            yield item.text
        elif isinstance(item, dict):
            yield "{"
            stack.append(_Text("}"))
            entries = list(item.items())
            for at in range(len(entries) - 1, -1, -1):
                key, inner = entries[at]
                stack.append(inner)
                stack.append(_Text((", " if at else "") + _write(str(key)) + ": "))
        elif isinstance(item, (list, tuple)):
            yield "["
            stack.append(_Text("]"))
            for at in range(len(item) - 1, -1, -1):
                stack.append(item[at])
                if at:
                    stack.append(_Text(", "))
        else:
            yield _write(item)


class _Text:
    __slots__ = ("text",)

    def __init__(self, text: str):
        self.text = text


def loads(text: str) -> Any:
    """json.loads, with no limit on nesting. Raises ValueError on text that is not JSON."""
    stack: list = []          # [container, key waiting for its value]
    out, done, at, end = None, False, 0, len(text)

    def put(value) -> None:
        nonlocal out, done
        if not stack:
            if done:
                raise ValueError("more than one value")
            out, done = value, True
        elif isinstance(stack[-1][0], list):
            stack[-1][0].append(value)
        else:
            if stack[-1][1] is None:
                raise ValueError("a value where a name belongs")
            stack[-1][0][stack[-1][1]] = value
            stack[-1][1] = None

    while True:
        at = _SPACE.match(text, at).end()
        if at >= end:
            break
        c = text[at]
        if c in "{[":
            made: Any = {} if c == "{" else []
            put(made)
            stack.append([made, None])
            at += 1
        elif c in "}]":
            if not stack or isinstance(stack[-1][0], dict) != (c == "}"):
                raise ValueError("unbalanced %s at %d" % (c, at))
            stack.pop()
            at += 1
        elif c in ",:":
            at += 1
        elif stack and isinstance(stack[-1][0], dict) and stack[-1][1] is None:
            if c != '"':
                raise ValueError("a name expected at %d" % at)
            stack[-1][1], at = _scalar(text, at)
        else:
            value, at = _scalar(text, at)
            put(value)
    if stack or not done:
        raise ValueError("the text ends before the JSON does")
    return out
