"""Writes the built text: <out>/text/<CODE>/<chapter>.json and
<out>/text/index.json. Built in a fresh folder beside it and swapped in whole,
so a failed build never leaves half a Bible."""
from __future__ import annotations

import json
import os
import shutil
from typing import Dict


def dump(data) -> bytes:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def write(out: str, chapters: Dict[str, Dict[int, dict]], index: dict) -> Dict[str, int]:
    """chapters: {code: {n: chapter}}. Returns {'files': n, 'bytes': n}."""
    final = os.path.join(out, "text")
    work = final + ".new"
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    files = size = 0
    for code, numbers in chapters.items():
        os.makedirs(os.path.join(work, code))
        for n, data in numbers.items():
            body = dump(data)
            with open(os.path.join(work, code, "%d.json" % n), "wb") as f:
                f.write(body)
            files, size = files + 1, size + len(body)
    body = dump(index)
    with open(os.path.join(work, "index.json"), "wb") as f:
        f.write(body)
    old = final + ".old"
    shutil.rmtree(old, ignore_errors=True)
    if os.path.isdir(final):
        os.rename(final, old)
    os.rename(work, final)
    shutil.rmtree(old, ignore_errors=True)
    return {"files": files + 1, "bytes": size + len(body)}
