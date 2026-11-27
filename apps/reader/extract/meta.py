"""The page's title and the site it is from."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from .text import plain
from .tree import Doc

SEPARATORS = (" | ", " - ", " – ", " — ", " · ", " :: ", " « ", " » ")


def host(url: str) -> str:
    name = (urlsplit(url).hostname or "").lower()
    return name[4:] if name.startswith("www.") else name


def site_of(doc: Doc, url: str) -> str:
    return plain(doc.meta.get("og:site_name") or "") or host(url)


def _unbranded(title: str, site: str) -> str:
    """"Headline | Site" and "Site - Headline": the site is on screen already."""
    low = site.lower()
    for sep in SEPARATORS:
        head, found, tail = title.rpartition(sep)
        if found and head and tail and (tail.lower() in low or low in tail.lower()):
            return head.strip()
        first, found, rest = title.partition(sep)
        if found and rest and first.lower() == low:
            return rest.strip()
    return title


def title_of(doc: Doc, url: str, site: str) -> str:
    title = plain(doc.meta.get("og:title") or doc.meta.get("twitter:title") or "") or plain(doc.title)
    return _unbranded(title, site) or host(url) or "Untitled"


def same(a: str, b: str) -> bool:
    flat = lambda s: re.sub(r"\W+", "", s.lower())
    return bool(flat(a)) and flat(a) == flat(b)
