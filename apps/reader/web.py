"""Fetching a web page or a JSON answer: size cap, timeouts, gzip, redirects,
charset left to the caller. The User-Agent is generic on purpose."""
from __future__ import annotations

import json
import re
import socket
import time
import zlib
from typing import NamedTuple

from .errors import ReadError

USER_AGENT = "Mozilla/5.0 (X11; Linux) AppleWebKit/537.36 (KHTML, like Gecko) Reader/1.0"
PAGE_CAP = 2 * 1024 * 1024
HTML = "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5"


class Fetched(NamedTuple):
    body: bytes
    url: str          # after redirects
    type: str         # the media type alone, lower case
    charset: str      # from the header, or ""
    cut: bool         # the page was longer than the cap


class _LazyOpener:
    """Defer importing urllib.request/ssl/email until the first actual web fetch."""

    def __init__(self):
        self._real = None

    def open(self, req, timeout=15):
        if self._real is None:
            import urllib.request

            class _Redirects(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, req, fp, code, msg, headers, newurl):
                    if not re.match(r"https?://", newurl, re.I):
                        raise ReadError("This link sends the reader somewhere it can't open (%s)." % newurl[:60])
                    return super().redirect_request(req, fp, code, msg, headers, newurl)

            self._real = urllib.request.build_opener(_Redirects)
        return self._real.open(req, timeout=timeout)


_OPENER = _LazyOpener()


def _unzip(raw: bytes, cap: int) -> bytes:
    try:
        return zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(raw, cap)
    except zlib.error:
        raise ReadError("The page came back garbled (bad compression).")


def fetch(url: str, cap: int = PAGE_CAP, accept: str = HTML, timeout: int = 15, deadline: int = 40) -> Fetched:
    import urllib.error
    import urllib.request
    if not re.match(r"https?://[^\s/]+", url or "", re.I):
        raise ReadError("That is not a web address I can open: %s" % (url or "(none)")[:80])
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept,
                                                "Accept-Encoding": "gzip", "Accept-Language": "en"})
    started = time.monotonic()
    try:
        with _OPENER.open(req, timeout=timeout) as reply:
            chunks, size = [], 0
            while size <= cap:
                if time.monotonic() - started > deadline:
                    raise ReadError("The site took too long to send the page.", transient=True)
                chunk = reply.read(min(65536, cap + 1 - size))
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
            raw = b"".join(chunks)
            header = reply.headers
            final = reply.geturl()
    except urllib.error.HTTPError as err:
        raise ReadError("The site answered %d %s." % (err.code, err.reason or ""), transient=err.code >= 500 or err.code in (408, 425, 429))
    except urllib.error.URLError as err:
        raise ReadError("Couldn't reach the site (%s)." % (getattr(err, "reason", None) or err), transient=True)
    except (socket.timeout, TimeoutError):
        raise ReadError("The site took too long to answer.", transient=True)
    except OSError as err:
        raise ReadError("Couldn't load the page (%s)." % (err or type(err).__name__), transient=True)
    cut = len(raw) > cap
    raw = raw[:cap]
    if (header.get("Content-Encoding") or "").lower() == "gzip":
        raw = _unzip(raw, cap)
    kind, _, params = (header.get("Content-Type") or "").partition(";")
    charset = re.search(r"charset=\"?([\w.:-]+)", params, re.I)
    return Fetched(raw, final, kind.strip().lower(), charset.group(1) if charset else "", cut)


def fetch_json(url: str, cap: int = 12 * 1024 * 1024):
    page = fetch(url, cap=cap, accept="application/json")
    try:
        return json.loads(page.body.decode("utf-8"))
    except ValueError:
        raise ReadError("The answer from %s was not understood." % url.split("/")[2])
