"""Tags are written in the note, as in Bear: #idea, #work/kindle. A heading's
`# ` is not one (a tag has no space after the #), and nothing inside a code
block or a web address is."""
from __future__ import annotations

import re
from typing import List

TAG = re.compile(r"(?<![\w#&/])#([A-Za-z][\w-]*(?:/[\w-]+)*)")
FENCE = re.compile(r"```.*?(```|\Z)", re.S)
CODE = re.compile(r"`[^`\n]*`")


def find(text: str) -> List[str]:
    bare = CODE.sub(" ", FENCE.sub(" ", str(text or "")))
    seen, out = set(), []
    for tag in TAG.findall(bare):
        if tag.lower() not in seen:
            seen.add(tag.lower())
            out.append(tag)
    return out


def has(found: List[str], wanted: str) -> bool:
    """A note tagged work/kindle is also under work."""
    wanted = wanted.lower()
    return any(t.lower() == wanted or t.lower().startswith(wanted + "/") for t in found)
