"""Putting one article file into the Kindle's saved directory, through bin/k."""
from __future__ import annotations

import shlex
import subprocess

from ..ids import is_id
from . import config


def send(article_id: str, data: bytes) -> bool:
    """True only when the Kindle says the file is there. Any failure (asleep,
    unreachable, slow) is False and nothing is assumed."""
    if not is_id(article_id):
        return False
    d = config.SAVED
    script = ("umask 022; mkdir -p {d} && cat > {d}/{i}.json.part && "
              "if [ -e {d}/{i}.json ]; then rm -f {d}/{i}.json.part; else mv {d}/{i}.json.part {d}/{i}.json; fi && "
              "[ -s {d}/{i}.json ] && echo stored {i}").format(d=d, i=article_id)
    try:
        done = subprocess.run(shlex.split(config.SSH) + [script], input=data, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=config.SEND_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return done.returncode == 0 and ("stored " + article_id) in done.stdout.decode("utf-8", "replace").split("\n")


def mirror(ids: dict) -> int:
    """Deletes from the Kindle's saved directory every article that came from a browser's Kindle folder
    and is no longer in it. A browser whose list is None (unreadable) deletes nothing; manual and news
    articles, and files without a source, are never touched. Returns how many went (0 if unreachable)."""
    parts = []
    every = " ".join(sorted({i for listed in ids.values() for i in (listed or []) if is_id(i)}))     # a page either browser still lists stays
    for source, listed in sorted(ids.items()):
        if listed is not None and source in ("safari", "brave"):
            parts.append((source, every))
    if not parts:
        return 0
    script = "cd %s 2>/dev/null || exit 0\n" % config.SAVED
    for source, keep in parts:
        script += ('for f in *.json; do [ -f "$f" ] || continue; id=${f%%.json}\n'
                   '  case $id in *[!0-9a-f]*) continue;; ????????????) ;; *) continue;; esac\n'
                   '  case " %s " in *" $id "*) continue;; esac\n'
                   '  grep -q \'"from": "%s"\' "$f" && rm -f "$f" && echo removed $id\n'
                   'done\n') % (keep, source)
    try:
        done = subprocess.run(shlex.split(config.SSH) + [script], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=config.SEND_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return 0
    return sum(1 for line in done.stdout.decode("utf-8", "replace").split("\n") if line.startswith("removed "))
