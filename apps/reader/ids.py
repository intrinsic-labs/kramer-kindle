"""An article's id: 12 hex characters of the SHA-1 of its URL, so the same
link saved from the Kindle or the Mac is the same file."""
from __future__ import annotations

import hashlib
import re

_ID = re.compile(r"[0-9a-f]{12}\Z")
HN_ITEM = "https://news.ycombinator.com/item?id=%s"


def article_id(url: str) -> str:
    return hashlib.sha1(url.strip().encode("utf-8")).hexdigest()[:12]


def is_id(text) -> bool:
    return isinstance(text, str) and _ID.match(text) is not None


def is_web_url(text) -> bool:
    return isinstance(text, str) and re.match(r"https?://[^\s/]+", text) is not None
